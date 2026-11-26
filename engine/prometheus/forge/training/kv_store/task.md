Write a FastAPI app in `app.py` (instance named `app`), a key-value store kept in memory:
- `PUT /kv/{key}` with JSON `{"value": <any JSON>}` stores it and returns `{"key": ..., "value": ...}`.
- `GET /kv/{key}` returns the same shape, or 404 if the key is missing.
- `DELETE /kv/{key}` returns 204 (404 if missing). `GET /kv` returns the sorted list of keys.
