import random

from fastapi import FastAPI, HTTPException

app = FastAPI()

@app.get("/roll")
def roll(sides: int = 6, count: int = 1, seed: int | None = None):
    if sides < 2 or not 1 <= count <= 100:
        raise HTTPException(400, "bad sides or count")
    rng = random.Random(seed)
    rolls = [rng.randint(1, sides) for _ in range(count)]
    return {"rolls": rolls, "total": sum(rolls)}
