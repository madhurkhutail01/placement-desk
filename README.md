# Placement Desk

Which applications need attention today? Track a placement season on one computer, with no accounts or external services.

## Run locally

Use Python 3.10+ with SQLite support. No pip packages are required.
From the project directory run `py app.py` on Windows or `python3 app.py` on Linux and macOS.
Open **http://127.0.0.1:8000** in a modern browser on the same machine. Press Ctrl+C in the terminal to stop.

## Try it in two minutes

1. Add Cedar Analytics, Data Analyst, Interview, with today's date and a note to practise SQL joins.
2. Select **Due now**. The application is visible. Edit the stage to Offer. It leaves this view and the Offers total increases.
3. Turn off Due now and search for Cedar. Reload to check persistence. Edit to read notes or delete the record.

Totals refer to all records. Search, stage and due filters combine. Dates sort earliest first, with blank dates last. Offers and rejections are closed. Refresh after midnight or after changes in another tab.

## How it works

- [app.py](app.py) serves three static files and a JSON API. GET /api reads the list. POST /api accepts add, edit and delete actions.
- [static/desk.js](static/desk.js) handles dialog input, dates, counts and filtering. [HTML](static/index.html) and [CSS](static/style.css) define the responsive layout.
- [test_app.py](test_app.py) uses temporary databases and a local HTTP server. Run `py -m unittest -v` or `python3 -m unittest -v`.

## Scope

A single-user, AI-assisted learning project. The database is an unencrypted local file called applications.db. Keep it private and copy it while the server is stopped for backups. There is no authentication, cloud sync, notification service or undo. Keep the server on loopback. The Python server is for local use only.

A useful next feature would be a stage history table to measure time between applying and receiving an interview.
