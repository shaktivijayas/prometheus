from collections import deque

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel

app = FastAPI()
q = deque()

class Item(BaseModel):
    item: str

@app.post("/queue")
def push(i: Item):
    q.append(i.item)
    return {"size": len(q)}

@app.post("/queue/pop")
def pop():
    if not q:
        raise HTTPException(404, "empty")
    return {"item": q.popleft()}

@app.get("/queue")
def peek():
    return {"size": len(q), "next": q[0] if q else None}
