import re

from fastapi import FastAPI
from pydantic import BaseModel

app = FastAPI()

class Body(BaseModel):
    text: str

@app.post("/stats")
def stats(b: Body):
    t = b.text
    runs = len(re.findall(r"[.!?]+", t))
    sentences = runs if runs else (1 if t.strip() else 0)
    return {"words": len(t.split()), "characters": len(re.sub(r"\s", "", t)), "sentences": sentences}
