from fastapi import FastAPI, Response

app = FastAPI()
counts = {}

@app.post("/counters/{name}/inc")
def inc(name: str):
    counts[name] = counts.get(name, 0) + 1
    return {"name": name, "value": counts[name]}

@app.get("/counters/{name}")
def get(name: str):
    return {"name": name, "value": counts.get(name, 0)}

@app.delete("/counters/{name}", status_code=204)
def reset(name: str):
    counts.pop(name, None)
    return Response(status_code=204)
