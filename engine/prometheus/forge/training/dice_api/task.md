Write a FastAPI app in `app.py` (instance named `app`) with `GET /roll?sides=6&count=1&seed=<optional int>`
returning `{"rolls": [...], "total": ...}`: `count` rolls of a die with `sides` faces (1..sides). With a seed, use
`random.Random(seed)` so the same seed gives the same rolls. `sides` below 2 or `count` outside 1..100 gets 400.
