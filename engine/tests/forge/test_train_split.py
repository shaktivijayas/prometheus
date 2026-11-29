"""The eval split for tuning holds out whole tasks (pure Python: the training venv loads split.py by path)."""
from prometheus.forge.tuning.split import split_by_task, task_of


def test_task_of_handles_all_source_kinds():
    assert task_of("train:slugify:2") == "slugify"
    assert task_of("teacher:slugify:0") == "slugify"
    assert task_of("self:r2:slugify:5") == "slugify"
    assert task_of("real:T0001") == "real:T0001"


def _rows(tasks, per=3):
    return [{"source": f"train:{t}:{i}", "n": f"{t}{i}"} for t in tasks for i in range(per)]


def test_split_by_task_keeps_tasks_apart():
    rows = _rows([f"t{k}" for k in range(40)])
    train, ev = split_by_task(rows, 0.1, seed=0)
    tr, et = {task_of(r["source"]) for r in train}, {task_of(r["source"]) for r in ev}
    assert not tr & et and len(et) == 4 and len(train) + len(ev) == len(rows)


def test_split_by_task_single_task_still_has_eval():
    train, ev = split_by_task(_rows(["only"], per=5), 0.1, seed=0)
    assert train and ev and len(train) + len(ev) == 5
