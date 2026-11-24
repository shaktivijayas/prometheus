import copy
from merge import deep_merge

def test_nested_merge():
    a = {"x": 1, "n": {"p": 1, "q": 2}, "l": [1]}
    b = {"y": 2, "n": {"q": 3}, "l": [2, 3]}
    assert deep_merge(a, b) == {"x": 1, "y": 2, "n": {"p": 1, "q": 3}, "l": [2, 3]}

def test_inputs_untouched():
    a, b = {"n": {"p": 1}}, {"n": {"q": 2}}
    ca, cb = copy.deepcopy(a), copy.deepcopy(b)
    deep_merge(a, b)
    assert a == ca and b == cb
