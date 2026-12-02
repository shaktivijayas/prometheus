from renamer import new_name


def test_prefix():
    assert new_name("photo.jpg", "2024-03-05") == "2024-03-05_photo.jpg"


def test_time_ignored():
    assert new_name("a.png", "2024-03-05T10:20:00") == "2024-03-05_a.png"


def test_other_date_and_time():
    assert new_name("notes.txt", "2023-12-31T23:59:59") == "2023-12-31_notes.txt"


def test_no_double_prefix():
    assert new_name("2024-03-05_photo.jpg", "2024-03-05") == "2024-03-05_photo.jpg"


def test_no_double_prefix_when_time_given():
    assert new_name("2024-03-05_photo.jpg", "2024-03-05T08:00:00") == "2024-03-05_photo.jpg"


def test_different_date_prefix_still_prefixed():
    assert new_name("2024-01-01_a.jpg", "2024-03-05") == "2024-03-05_2024-01-01_a.jpg"
