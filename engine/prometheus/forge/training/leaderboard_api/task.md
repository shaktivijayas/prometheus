Write a FastAPI app in `app.py` (instance named `app`) for a game leaderboard kept in memory:
- `POST /scores` with JSON `{"player": "...", "score": <int>}` keeps each player's best score and returns
  `{"player": ..., "best": ...}`.
- `GET /leaderboard?limit=10` returns `[{"player", "best"}, ...]` sorted by best descending, ties by player name.
