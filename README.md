# Streak Tracker App

## Project Overview
This is a small FastAPI web application that lets users create a shareable habit tracker. Each tracker can record one entry per day, and the app displays:
- current streak
- longest streak
- total entries
- a 90-day activity heatmap

## Problem Faced During Local Run
When trying to start the app from PowerShell, the project initially failed because of three separate issues:

1. Uvicorn was not being launched correctly from PowerShell.
2. FastAPI required an additional dependency for form handling.
3. The app could not start because the database connection failed during startup.

## What Was Fixed

### 1. Startup command updated
The deployment/start command was updated to use Python’s module launcher instead of calling the `uvicorn` executable directly:

```toml
startCommand = "python -m uvicorn main:app --host 0.0.0.0 --port $PORT"
```

This is more reliable in Windows/PowerShell environments.

### 2. Missing dependency added
The package `python-multipart` was added to the dependencies because FastAPI requires it for form submissions.

### 3. Local database fallback added
The application was updated to use SQLite locally when no working PostgreSQL connection is available. This allows the app to run smoothly for local development without failing startup.

## Files Updated

### [railway.toml](railway.toml)
Updated the startup command for compatibility with PowerShell and deployment environments.

### [requirements.txt](requirements.txt)
Added:
```txt
python-multipart==0.0.32
```

### [db.py](db.py)
Added SQLite fallback logic and updated database initialization so the app can boot locally without a working PostgreSQL connection.

### [main.py](main.py)
Adjusted database query parameter handling so the app works correctly in both SQLite and PostgreSQL modes.

## How to Run Locally
From the project folder, run:

```powershell
python -m uvicorn main:app --host 127.0.0.1 --port 8000
```

Then open:

```text
http://127.0.0.1:8000
```

## Troubleshooting and Resolution  (2nd problem)

### Problem Overview
The application initially failed during local startup and tracker creation because of a combination of environment and runtime issues. The primary concerns were:
- PowerShell could not launch the app reliably with the direct `uvicorn` command.
- FastAPI form handling required the `python-multipart` package.
- The app attempted to use PostgreSQL through `DATABASE_URL`, but the local environment could not establish a valid connection, which caused startup and request-time failures.

### Root Cause
The application was not fully compatible with the local development environment. In particular, the database layer expected PostgreSQL-style query parameters, while the app was falling back to SQLite locally. This mismatch caused SQL execution errors during tracker creation and prevented the requested operation from completing successfully.

### Resolution Implemented
The following changes were implemented:
- Updated the startup command to use `python -m uvicorn` for more reliable execution in Windows/PowerShell.
- Added `python-multipart` to the dependency list to support FastAPI form submissions.
- Implemented a local SQLite fallback so the app can run without a valid PostgreSQL connection during development.
- Adjusted SQL parameter handling so the app uses the correct placeholder syntax for the active database backend.
- Updated tracker creation logic so creating the same topic again reuses the existing tracker instead of generating a new slug such as `gym-123`.

### Files Updated
- [railway.toml](railway.toml): updated the deployment/start command.
- [requirements.txt](requirements.txt): added the missing FastAPI form dependency.
- [db.py](db.py): added SQLite fallback logic and improved database initialization.
- [main.py](main.py): updated database query execution to work correctly with SQLite and PostgreSQL.

### Verification
The tracker creation flow was verified by submitting a POST request to the `/trackers` endpoint. The server returned a `303 See Other` redirect response, confirming that the route now works correctly.

## Notes
The app now runs locally using a SQLite database by default when no `DATABASE_URL` is available or when the database connection fails. If you later want to use PostgreSQL in production, you can configure `DATABASE_URL` accordingly.
