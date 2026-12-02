from fastapi import FastAPI, HTTPException, Response
from pydantic import BaseModel

app = FastAPI()
TODOS = {}


class New(BaseModel):
    title: str


@app.post("/todos", status_code=201)
def create(body: New):
    tid = max(TODOS, default=0) + 1
    TODOS[tid] = {"id": tid, "title": body.title, "done": False}
    return TODOS[tid]


@app.get("/todos")
def list_all():
    return list(TODOS.values())


@app.delete("/todos/{tid}", status_code=204)
def delete(tid: int):
    if tid not in TODOS:
        raise HTTPException(404)
    del TODOS[tid]
    return Response(status_code=204)
