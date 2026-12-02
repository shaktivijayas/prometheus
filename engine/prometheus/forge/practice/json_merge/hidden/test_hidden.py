import copy

from merge import deep_merge


def test_nested_merge():
    a = {"x": 1, "n": {"p": 1, "q": 2}, "l": [1]}
    b = {"y": 2, "n": {"q": 3}, "l": [2, 3]}
    assert deep_merge(a, b) == {"x": 1, "y": 2, "n": {"p": 1, "q": 3}, "l": [2, 3]}


def test_three_levels_deep():
    assert deep_merge({"a": {"b": {"c": 1, "d": 2}}}, {"a": {"b": {"d": 3}}}) == {"a": {"b": {"c": 1, "d": 3}}}


def test_lists_replaced_not_joined():
    assert deep_merge({"l": [1, 2]}, {"l": [3]}) == {"l": [3]}


def test_value_from_b_replaces_dict():
    assert deep_merge({"n": {"p": 1}}, {"n": 5}) == {"n": 5}


def test_dict_from_b_replaces_value():
    assert deep_merge({"n": 5}, {"n": {"p": 1}}) == {"n": {"p": 1}}


def test_empty_inputs():
    assert deep_merge({}, {}) == {} and deep_merge({"a": 1}, {}) == {"a": 1}


def test_inputs_untouched():
    a, b = {"n": {"p": 1}, "l": [1]}, {"n": {"q": 2}, "l": [2]}
    ca, cb = copy.deepcopy(a), copy.deepcopy(b)
    deep_merge(a, b)
    assert a == ca and b == cb
