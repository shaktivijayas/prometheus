from datetime import date

from fastapi import FastAPI
from pydantic import BaseModel

app = FastAPI()
events = []

class New(BaseModel):
    title: str
    date: date

@app.post("/events", status_code=201)
def add(n: New):
    e = {"id": len(events) + 1, "title": n.title, "date": n.date.isoformat()}
    events.append(e)
    return e

@app.get("/events")
def list_events(start: date | None = None, end: date | None = None):
    keep = [e for e in events if (start is None or e["date"] >= start.isoformat())
            and (end is None or e["date"] <= end.isoformat())]
    return sorted(keep, key=lambda e: e["date"])
