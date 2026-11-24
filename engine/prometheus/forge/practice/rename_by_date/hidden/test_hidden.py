from renamer import new_name

def test_prefix():
    assert new_name("photo.jpg", "2024-03-05") == "2024-03-05_photo.jpg"

def test_time_ignored():
    assert new_name("a.png", "2024-03-05T10:20:00") == "2024-03-05_a.png"

def test_no_double_prefix():
    assert new_name("2024-03-05_photo.jpg", "2024-03-05") == "2024-03-05_photo.jpg"
