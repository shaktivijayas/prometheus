from fastapi import FastAPI, HTTPException, Query

app = FastAPI()
TO_K = {"C": lambda v: v + 273.15, "F": lambda v: (v - 32) * 5 / 9 + 273.15, "K": lambda v: v}
FROM_K = {"C": lambda k: k - 273.15, "F": lambda k: (k - 273.15) * 9 / 5 + 32, "K": lambda k: k}


@app.get("/convert")
def convert(value: float, from_: str = Query(alias="from"), to: str = "C"):
    if from_ not in TO_K or to not in FROM_K:
        raise HTTPException(400, "unknown unit")
    return {"result": FROM_K[to](TO_K[from_](value))}
