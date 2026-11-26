Write a FastAPI app in `app.py` (instance named `app`) with `GET /split?total=<amount>&people=<int>&tip=<percent>`
returning `{"tip": ..., "grand_total": ..., "per_person": ...}`, each rounded to 2 decimals (`tip` defaults to 0).
`people` below 1 or a negative total gets 400.
