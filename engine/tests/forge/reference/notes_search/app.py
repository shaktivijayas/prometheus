from fastapi import FastAPI
from pydantic import BaseModel

app = FastAPI()
NOTES = []


class Body(BaseModel):
    text: str


@app.post("/notes", status_code=201)
def create(body: Body):
    note = {"id": len(NOTES) + 1, "text": body.text}
    NOTES.append(note)
    return note


@app.get("/notes")
def list_notes(q: str | None = None):
    if not q:
        return NOTES
    return [n for n in NOTES if q.lower() in n["text"].lower()]
