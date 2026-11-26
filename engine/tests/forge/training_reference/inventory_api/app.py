from fastapi import FastAPI, HTTPException
from pydantic import BaseModel

app = FastAPI()
items = {}

class New(BaseModel):
    name: str
    qty: int

class Adjust(BaseModel):
    delta: int

@app.post("/items", status_code=201)
def create(n: New):
    i = len(items) + 1
    items[i] = {"id": i, "name": n.name, "qty": n.qty}
    return items[i]

@app.post("/items/{item_id}/adjust")
def adjust(item_id: int, a: Adjust):
    if item_id not in items:
        raise HTTPException(404, "no such item")
    if items[item_id]["qty"] + a.delta < 0:
        raise HTTPException(400, "not enough stock")
    items[item_id]["qty"] += a.delta
    return items[item_id]
