from contextlib import asynccontextmanager
from datetime import date, timedelta
from typing import List, Tuple

from fastapi import FastAPI, Form, HTTPException, Request
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from pydantic import BaseModel
from slugify import slugify
import secrets

from db import get_cursor, get_param_placeholder, init_db


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    yield


app = FastAPI(title="Streak Tracker", lifespan=lifespan)
app.mount("/static", StaticFiles(directory="static"), name="static")
templates = Jinja2Templates(directory="templates")


# ---- Streak calculation helpers ----

def compute_streaks(dates: List[date]) -> tuple[int, int, int]:
    """Return (current_streak, longest_streak, total_days)."""
    if not dates:
        return 0, 0, 0
    uniq = sorted(set(dates))
    total = len(uniq)

    today = date.today()
    yesterday = today - timedelta(days=1)

    # current streak: consecutive days ending today or yesterday
    current = 0
    check = today
    if today not in uniq:
        check = yesterday
    if check in uniq:
        while check in uniq:
            current += 1
            check -= timedelta(days=1)

    # longest streak
    longest = 1
    cur = 1
    for i in range(1, len(uniq)):
        if uniq[i] - uniq[i-1] == timedelta(days=1):
            cur += 1
            if cur > longest:
                longest = cur
        else:
            cur = 1

    return current, longest, total


def generate_heatmap(dates: List[date], days: int = 90) -> List[Tuple[str, int, bool]]:
    """Return list of (iso_date_str, count, is_today) for last N days (newest last)."""
    date_set = set(dates)
    today = date.today()
    start = today - timedelta(days=days - 1)
    out = []
    d = start
    while d <= today:
        iso = d.isoformat()
        cnt = 1 if d in date_set else 0
        out.append((iso, cnt, d == today))
        d += timedelta(days=1)
    return out


# ---- Routes ----

@app.get("/", response_class=HTMLResponse)
def index(request: Request):
    with get_cursor() as cur:
        cur.execute(f"SELECT slug, topic FROM trackers ORDER BY created_at DESC, topic ASC")
        trackers = [{"slug": row[0], "topic": row[1]} for row in cur.fetchall()]

    return templates.TemplateResponse("index.html", {"request": request, "trackers": trackers})


@app.post("/trackers")
def create_tracker(topic: str = Form(...)):
    """Create a new tracker, generate slug, redirect to tracker page."""
    base_slug = slugify(topic)[:48]
    slug = base_slug
    placeholder = get_param_placeholder()

    with get_cursor(commit=True) as cur:
        query = (
            f"SELECT slug FROM trackers "
            f"WHERE LOWER(slug) = LOWER({placeholder}) OR LOWER(topic) = LOWER({placeholder}) "
            f"ORDER BY CASE WHEN LOWER(slug) = LOWER({placeholder}) THEN 0 ELSE 1 END, created_at ASC LIMIT 1"
        )
        cur.execute(query, (slug, topic, slug))
        existing_tracker = cur.fetchone()
        if existing_tracker:
            return RedirectResponse(url=f"/u/{existing_tracker[0]}", status_code=303)

        cur.execute(
            f"INSERT INTO trackers (slug, topic) VALUES ({placeholder}, {placeholder})",
            (slug, topic)
        )

    return RedirectResponse(url=f"/u/{slug}", status_code=303)


@app.get("/u/{slug}", response_class=HTMLResponse)
def view_tracker(request: Request, slug: str):
    """Display tracker page with stats and heatmap."""
    placeholder = get_param_placeholder()
    with get_cursor() as cur:
        cur.execute(f"SELECT slug, topic, created_at FROM trackers WHERE slug = {placeholder}", (slug,))
        tracker = cur.fetchone()
        if not tracker:
            raise HTTPException(404, "Tracker not found")

        cur.execute(f"SELECT log_date FROM entries WHERE slug = {placeholder} ORDER BY log_date", (slug,))
        entries = [row[0] for row in cur.fetchall()]

    current_streak, longest_streak, total_days = compute_streaks(entries)
    today = date.today()
    can_log = today not in entries
    heatmap = generate_heatmap(entries)

    return templates.TemplateResponse("tracker.html", {
        "request": request,
        "slug": tracker[0],
        "topic": tracker[1],
        "created_at": tracker[2],
        "current_streak": current_streak,
        "longest_streak": longest_streak,
        "total_entries": total_days,
        "can_log": can_log,
        "heatmap": heatmap,
    })


@app.post("/u/{slug}/log")
def log_entry(slug: str):
    """Log today's entry for this tracker."""
    today = date.today()
    placeholder = get_param_placeholder()
    with get_cursor(commit=True) as cur:
        # verify tracker exists
        cur.execute(f"SELECT 1 FROM trackers WHERE slug = {placeholder}", (slug,))
        if not cur.fetchone():
            raise HTTPException(404, "Tracker not found")

        # try insert; ON CONFLICT ignores duplicate (unique constraint on slug+log_date)
        cur.execute(
            f"INSERT INTO entries (slug, log_date) VALUES ({placeholder}, {placeholder}) ON CONFLICT DO NOTHING",
            (slug, today)
        )

    return RedirectResponse(url=f"/u/{slug}", status_code=303)