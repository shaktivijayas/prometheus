Write a FastAPI app in `app.py` (instance named `app`) with `POST /stats` taking JSON `{"text": "..."}` and
returning `{"words": ..., "characters": ..., "sentences": ...}`: words are whitespace-separated tokens, characters
count everything except whitespace, and sentences are the number of runs of `.`, `!` or `?` (at least 1 for
non-empty text without any; 0 for empty text).
