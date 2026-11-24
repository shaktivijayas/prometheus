Write a Python module `bot.py` with a constant `SYSTEM` (a short system prompt for a friendly assistant) and
`reply(history, client) -> str`. `history` is a list of `{"role": ..., "content": ...}` messages. Call
`client.complete(messages)` exactly once, where `messages` is the system message `{"role": "system",
"content": SYSTEM}` followed by the history, and return the answer with surrounding whitespace removed. If the
answer is empty, return `"Sorry, I have no answer."`.
