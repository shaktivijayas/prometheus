Write a FastAPI app in `app.py` (instance named `app`) for notes kept in memory:
- `POST /notes` with JSON `{"text": "..."}` returns 201 and `{"id": <int>, "text": "..."}`.
- `GET /notes` returns all notes; `GET /notes?q=word` returns only notes containing the word, ignoring case.
