Write a Python module `rag.py` with `retrieve(question, docs, k=2) -> list[int]`: indexes of the `k` docs sharing
the most distinct lowercase words with the question (ties by lower index; docs sharing nothing are left out), and
`answer(question, docs, client) -> str`, which calls `client.complete(messages)` once with a system message whose
content includes the retrieved docs' text, then the question as the user message, and returns the answer stripped.
