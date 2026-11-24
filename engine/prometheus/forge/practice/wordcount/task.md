Write a Python module `wordcount.py` with two functions:
- `count_words(text) -> int`: the number of whitespace-separated words (0 for empty text).
- `top_words(text, n) -> list[tuple[str, int]]`: the n most common words as (word, count) pairs. Words are
  lowercased and stripped of punctuation. Sort by count (highest first), then alphabetically.
