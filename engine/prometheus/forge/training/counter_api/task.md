Write a FastAPI app in `app.py` (instance named `app`) for named counters kept in memory:
- `POST /counters/{name}/inc` adds 1 and returns `{"name": ..., "value": ...}`.
- `GET /counters/{name}` returns the same shape; a counter never incremented has value 0.
- `DELETE /counters/{name}` resets it and returns 204.
