Write a FastAPI app in `app.py` (instance named `app`) with `GET /bmi?weight=<kg>&height=<m>` returning
`{"bmi": <rounded to 1 decimal>, "category": ...}` where category is "underweight" below 18.5, "normal" below 25,
"overweight" below 30, otherwise "obese". A weight or height that is not positive gets 400.
