from fastapi import FastAPI, HTTPException
from pydantic import BaseModel

app = FastAPI()
polls = {}

class New(BaseModel):
    question: str
    options: list[str]

class Vote(BaseModel):
    option: str

@app.post("/polls", status_code=201)
def create(n: New):
    i = len(polls) + 1
    polls[i] = {"id": i, "question": n.question, "results": {o: 0 for o in n.options}}
    return polls[i]

@app.post("/polls/{poll_id}/vote")
def vote(poll_id: int, v: Vote):
    if poll_id not in polls:
        raise HTTPException(404, "no such poll")
    if v.option not in polls[poll_id]["results"]:
        raise HTTPException(400, "no such option")
    polls[poll_id]["results"][v.option] += 1
    return polls[poll_id]

@app.get("/polls/{poll_id}")
def get(poll_id: int):
    if poll_id not in polls:
        raise HTTPException(404, "no such poll")
    return polls[poll_id]
