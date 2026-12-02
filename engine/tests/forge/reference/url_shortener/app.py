import secrets

from fastapi import FastAPI, HTTPException
from fastapi.responses import RedirectResponse
from pydantic import BaseModel

app = FastAPI()
URLS = {}


class Body(BaseModel):
    url: str


@app.post("/shorten")
def shorten(body: Body):
    code = secrets.token_urlsafe(5)
    URLS[code] = body.url
    return {"code": code}


@app.get("/{code}")
def go(code: str):
    if code not in URLS:
        raise HTTPException(404)
    return RedirectResponse(URLS[code], status_code=307)
