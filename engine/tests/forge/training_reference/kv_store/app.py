from typing import Any

from fastapi import FastAPI, HTTPException, Response
from pydantic import BaseModel

app = FastAPI()
store = {}

class Val(BaseModel):
    value: Any

@app.put("/kv/{key}")
def put(key: str, v: Val):
    store[key] = v.value
    return {"key": key, "value": v.value}

@app.get("/kv")
def keys():
    return sorted(store)

@app.get("/kv/{key}")
def get(key: str):
    if key not in store:
        raise HTTPException(404, "missing")
    return {"key": key, "value": store[key]}

@app.delete("/kv/{key}", status_code=204)
def delete(key: str):
    if key not in store:
        raise HTTPException(404, "missing")
    del store[key]
    return Response(status_code=204)
