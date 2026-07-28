# Streak Tracker

**Live demo:** https://streak-tracker-app-production.up.railway.app/

A tiny FastAPI app to track daily habits with streaks and a 90-day heatmap. Built for a take-home assignment.

## What it does
- Create a tracker for any habit (gym, reading, coding, whatever)
- Log once per day
- See current streak, longest streak, total days
- Visual 90-day heatmap (GitHub-style)

---

## Running locally

```bash
python -m uvicorn main:app --host 127.0.0.1 --port 8000
```

Then open http://127.0.0.1:8000

It uses SQLite by default (file `streak_tracker.db` in project root). No Postgres needed locally.

---

## Things I broke & fixed

### 1. Couldn't start the app on Windows/PowerShell
`uvicorn main:app` just didn't work reliably. Switched to `python -m uvicorn main:app` — works every time.

### 2. Forms didn't work
FastAPI needs `python-multipart` for `Form(...)` parameters. Added to requirements.txt.

### 3. Database connection failed on startup
The original code expected a real Postgres `DATABASE_URL`. Locally I don't have one. Added a SQLite fallback in `db.py` — if `DATABASE_URL` isn't set or connection fails, it silently uses a local SQLite file. Now `python -m uvicorn main:app` just works.

### 4. SQL parameter mismatch (SQLite vs Postgres)
Postgres uses `%s`, SQLite uses `?`. Added a helper `get_param_placeholder()` in `db.py` so the same queries work on both.

### 5. Duplicate trackers
Creating "gym" twice made "gym-1", "gym-2" etc. Fixed: now it checks if a tracker with that slug/topic already exists and reuses it.

---

## Deployment (Railway)

Push to main → Railway auto-deploys.

**Start command in `railway.toml`:**
```toml
startCommand = "python -m uvicorn main:app --host 0.0.0.0 --port $PORT"
```

### Mixed content / CSS not loading on HTTPS

**The problem:** After deploying to Railway (HTTPS), the stylesheet was blocked with "blocked: mixed content". The CSS file *existed* and loaded fine over HTTP, but the browser refused it because the page was HTTPS.

**Why:** Railway terminates TLS at their edge proxy. Inside the container, the app sees plain HTTP. `request.url_for('static', ...)` generates `http://...` URLs based on what the app sees. Browser loads page over HTTPS, sees HTTP stylesheet → blocks it.

**Quick fix (what I did):** Changed `base.html` to use a relative path:
```html
<!-- before -->
<link rel="stylesheet" href="{{ request.url_for('static', path='style.css') }}">

<!-- after -->
<link rel="stylesheet" href="/static/style.css">
```
Relative paths inherit the page's protocol. Zero config, works everywhere.

**Proper fix (if you want url_for to work):** Add `--proxy-headers` to the uvicorn command so Starlette trusts Railway's `X-Forwarded-Proto` header:
```toml
startCommand = "python -m uvicorn main:app --host 0.0.0.0 --port $PORT --proxy-headers"
```
Then `request.url.scheme` correctly returns `https` behind the proxy.

---

## Project structure

```
.
├── main.py          # FastAPI app, routes, streak logic
├── db.py            # Database layer (Postgres + SQLite fallback)
├── requirements.txt
├── railway.toml
├── templates/
│   ├── base.html
│   ├── index.html
│   └── tracker.html
└── static/
    └── style.css
```

---

## Tech stack
- FastAPI + Jinja2 templates
- SQLite (local) / PostgreSQL (production)
- Deployed on Railway

---

## License
MIT — do whatever.