Write a FastAPI app in `app.py` (instance named `app`) that shortens URLs, in memory:
- `POST /shorten` with JSON `{"url": "https://..."}` returns `{"code": "<short code>"}`.
- `GET /{code}` redirects to the original URL with status 307.
- An unknown code returns 404.
