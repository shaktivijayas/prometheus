Write a FastAPI app in `app.py` (the FastAPI instance must be named `app`) for a to-do list kept in memory:
- `POST /todos` with JSON `{"title": "..."}` returns 201 and `{"id": <int>, "title": "...", "done": false}`.
- `GET /todos` returns the list of all to-dos.
- `DELETE /todos/{id}` returns 204; deleting an id that does not exist returns 404.
