from fastapi import FastAPI, HTTPException
from pydantic import BaseModel

app = FastAPI()
marks = []

class Mark(BaseModel):
    url: str
    tags: list[str] = []

@app.post("/bookmarks", status_code=201)
def add(m: Mark):
    if not m.url.startswith(("http://", "https://")):
        raise HTTPException(422, "url must be http or https")
    item = {"id": len(marks) + 1, "url": m.url, "tags": m.tags}
    marks.append(item)
    return item

@app.get("/bookmarks")
def list_marks(tag: str | None = None):
    return [m for m in marks if tag is None or tag in m["tags"]]
