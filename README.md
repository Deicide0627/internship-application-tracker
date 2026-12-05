# Internship Application Tracker

The dashboard shows counts by application status, supports searching by company
or role, combines status and follow-up filters, and lets you reschedule or clear
follow-up dates without changing the application status.

A single-user React, FastAPI, and SQLite application for recording internship applications and follow-up dates. Run it locally with Python 3.11+. The browser needs internet access to load the pinned React modules from esm.sh.

```sh
python -m pip install -r requirements.txt
python -m uvicorn app:app
python -m unittest -v
```

Open http://localhost:8000. Add a fictional application for Example Labs with the role Developer Intern and a follow-up date of 2027-01-06. Change its status to interview and select 2027-01-06 in the follow-up filter. Closing the application removes it from that view. API documentation is available at http://localhost:8000/docs.

The database defaults to `tracker.sqlite3`. Set `TRACKER_DB` to use a different file. Keep the server bound to localhost because the prototype has no user authentication.
