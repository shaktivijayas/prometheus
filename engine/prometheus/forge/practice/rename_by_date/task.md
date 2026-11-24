Write a Python module `renamer.py` with `new_name(filename, date_iso) -> str` that prefixes a file name with its
date: `new_name("photo.jpg", "2024-03-05")` returns `"2024-03-05_photo.jpg"`. If `date_iso` includes a time
(`"2024-03-05T10:20:00"`), use only the date. A name that already starts with that date prefix is returned
unchanged.
