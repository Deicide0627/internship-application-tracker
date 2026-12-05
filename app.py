import os
import sqlite3
from contextlib import closing
from datetime import date
from pathlib import Path
from typing import Literal

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field

Status = Literal["applied", "interview", "offer", "closed"]
app = FastAPI()
ROOT = Path(__file__).resolve().parent


class Application(BaseModel):
    company: str = Field(min_length=1, max_length=120)
    role: str = Field(min_length=1, max_length=120)
    follow_up: date | None = None


class Update(BaseModel):
    status: Status | None = None
    follow_up: date | None = None


def connect():
    db = sqlite3.connect(os.environ.get("TRACKER_DB", str(ROOT / "tracker.sqlite3")))
    db.row_factory = sqlite3.Row
    db.execute("""CREATE TABLE IF NOT EXISTS applications (
        id INTEGER PRIMARY KEY, company TEXT NOT NULL, role TEXT NOT NULL,
        status TEXT NOT NULL DEFAULT 'applied', follow_up TEXT
    )""")
    return db


@app.get("/")
def home():
    return FileResponse(ROOT / "index.html")


@app.get("/api/applications")
def list_applications(due_by: date | None = None):
    query = "SELECT * FROM applications"
    args = ()
    if due_by:
        query += " WHERE follow_up <= ? AND status != 'closed'"
        args = (due_by.isoformat(),)
    with closing(connect()) as db:
        return [dict(row) for row in db.execute(query + " ORDER BY id DESC", args)]


@app.post("/api/applications", status_code=201)
def add_application(item: Application):
    company, role = item.company.strip(), item.role.strip()
    if not company or not role:
        raise HTTPException(422, "Company and role are required.")
    with closing(connect()) as db, db:
        created = db.execute(
            "INSERT INTO applications(company, role, follow_up) VALUES (?, ?, ?)",
            (company, role, item.follow_up.isoformat() if item.follow_up else None),
        )
        return dict(db.execute("SELECT * FROM applications WHERE id = ?", (created.lastrowid,)).fetchone())


@app.patch("/api/applications/{id}")
def update_application(id: int, item: Update):
    changes = item.model_fields_set
    if not changes or ("status" in changes and item.status is None):
        raise HTTPException(422, "Provide a valid status or follow-up date.")
    with closing(connect()) as db, db:
        assignments = []
        values = []
        if "status" in changes:
            assignments.append("status = ?")
            values.append(item.status)
        if "follow_up" in changes:
            assignments.append("follow_up = ?")
            values.append(item.follow_up.isoformat() if item.follow_up else None)
        updated = db.execute("UPDATE applications SET " + ", ".join(assignments) + " WHERE id = ?", (*values, id))
        if not updated.rowcount:
            raise HTTPException(404, "Application not found.")
        return dict(db.execute("SELECT * FROM applications WHERE id = ?", (id,)).fetchone())
