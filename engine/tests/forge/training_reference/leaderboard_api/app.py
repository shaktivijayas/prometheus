from fastapi import FastAPI
from pydantic import BaseModel

app = FastAPI()
best = {}

class Score(BaseModel):
    player: str
    score: int

@app.post("/scores")
def add(s: Score):
    best[s.player] = max(best.get(s.player, s.score), s.score)
    return {"player": s.player, "best": best[s.player]}

@app.get("/leaderboard")
def board(limit: int = 10):
    rows = sorted(best.items(), key=lambda kv: (-kv[1], kv[0]))[:limit]
    return [{"player": p, "best": b} for p, b in rows]
