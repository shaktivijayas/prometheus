def summarize(text, client, max_words=50):
    if not text.strip():
        return ""
    answer = client.complete([
        {"role": "system", "content": "Summarise the user's text in a few short sentences."},
        {"role": "user", "content": text},
    ])
    return " ".join(answer.strip().split()[:max_words])
