Write a FastAPI app in `app.py` (instance named `app`) for stock kept in memory:
- `POST /items` with JSON `{"name": "...", "qty": <int>}` returns 201 and `{"id": <int>, "name": ..., "qty": ...}`.
- `POST /items/{id}/adjust` with JSON `{"delta": <int>}` changes qty and returns the item; a result below 0 gets
  400 and leaves qty unchanged; an unknown id gets 404.
