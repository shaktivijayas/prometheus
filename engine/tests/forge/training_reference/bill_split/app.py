from fastapi import FastAPI, HTTPException

app = FastAPI()

@app.get("/split")
def split(total: float, people: int, tip: float = 0):
    if people < 1 or total < 0:
        raise HTTPException(400, "bad input")
    t = total * tip / 100
    return {"tip": round(t, 2), "grand_total": round(total + t, 2), "per_person": round((total + t) / people, 2)}
