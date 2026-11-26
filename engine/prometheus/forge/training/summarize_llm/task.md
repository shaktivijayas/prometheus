Write a Python module `summarize.py` with `summarize(text, client, max_words=50) -> str`. For empty or
whitespace-only text return `""` without calling the model. Otherwise call `client.complete(messages)` exactly once
with a system message asking for a short summary and a user message containing the text, then return the answer
stripped and cut to at most `max_words` words.
