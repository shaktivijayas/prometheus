Write a Python module `keywords.py` with `top_keywords(docs, index, n) -> list[str]`: the `n` words of
`docs[index]` with the highest tf-idf, where words are lowercase runs of letters, tf = count in the doc / words in
the doc, and idf = ln(number of docs / number of docs containing the word). Ties go alphabetically.
