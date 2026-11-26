Write a FastAPI app in `app.py` (instance named `app`) for bookmarks kept in memory:
- `POST /bookmarks` with JSON `{"url": "...", "tags": ["..."]}` returns 201 and `{"id": <int>, "url": ..., "tags": [...]}`.
  A url that does not start with `http://` or `https://` gets 422.
- `GET /bookmarks` returns all bookmarks; `GET /bookmarks?tag=x` only those tagged x.
