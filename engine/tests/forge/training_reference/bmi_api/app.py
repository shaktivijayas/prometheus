from fastapi import FastAPI, HTTPException

app = FastAPI()

@app.get("/bmi")
def bmi(weight: float, height: float):
    if weight <= 0 or height <= 0:
        raise HTTPException(400, "weight and height must be positive")
    b = weight / height ** 2
    cat = "underweight" if b < 18.5 else "normal" if b < 25 else "overweight" if b < 30 else "obese"
    return {"bmi": round(b, 1), "category": cat}
