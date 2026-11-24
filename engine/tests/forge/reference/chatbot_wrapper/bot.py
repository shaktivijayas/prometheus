SYSTEM = "You are a friendly, concise assistant."


def reply(history, client):
    answer = client.complete([{"role": "system", "content": SYSTEM}, *history]) or ""
    return answer.strip() or "Sorry, I have no answer."
