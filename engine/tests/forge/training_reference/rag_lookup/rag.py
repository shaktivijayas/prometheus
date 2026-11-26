import re

def _words(t):
    return set(re.findall(r"[a-z]+", t.lower()))

def retrieve(question, docs, k=2):
    q = _words(question)
    scored = [(len(q & _words(d)), i) for i, d in enumerate(docs)]
    return [i for n, i in sorted(scored, key=lambda s: (-s[0], s[1])) if n > 0][:k]

def answer(question, docs, client):
    context = "\n".join(docs[i] for i in retrieve(question, docs))
    msgs = [{"role": "system", "content": "Answer using only this context:\n" + context},
            {"role": "user", "content": question}]
    return client.complete(msgs).strip()
