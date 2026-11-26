Write a FastAPI app in `app.py` (instance named `app`) for calendar events kept in memory:
- `POST /events` with JSON `{"title": "...", "date": "YYYY-MM-DD"}` returns 201 and the event with an `id`;
  an invalid date gets 422.
- `GET /events?start=YYYY-MM-DD&end=YYYY-MM-DD` returns events whose date is within the range (inclusive; either
  bound optional), sorted by date.
