Write a FastAPI app in `app.py` (instance named `app`), a first-in-first-out queue kept in memory:
- `POST /queue` with JSON `{"item": "..."}` adds to the back and returns `{"size": ...}`.
- `POST /queue/pop` removes and returns `{"item": ...}` from the front, or 404 when the queue is empty.
- `GET /queue` returns `{"size": ..., "next": <front item or null>}`.
