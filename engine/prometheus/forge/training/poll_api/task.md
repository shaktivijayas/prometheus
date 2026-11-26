Write a FastAPI app in `app.py` (instance named `app`) for polls kept in memory:
- `POST /polls` with JSON `{"question": "...", "options": ["a", "b"]}` returns 201 and `{"id": <int>, ...}`.
- `POST /polls/{id}/vote` with JSON `{"option": "a"}` counts a vote; an option not in the poll gets 400.
- `GET /polls/{id}` returns `{"id", "question", "results": {option: votes}}` (every option listed); unknown id 404.
