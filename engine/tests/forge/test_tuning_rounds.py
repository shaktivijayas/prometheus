from prometheus.forge import config
from prometheus.forge.tuning import rounds


def test_tuned_falls_back_to_small_without_a_round(tmp_path):
    assert rounds.latest(tmp_path) is None
    assert config.models(tmp_path)["tuned"] == config.models(tmp_path)["small"]
    rounds.add(tmp_path, {"round": 1, "tag": "forge-coder:1.5b-t1", "examples": 300, "eval_loss": 0.4, "created": "x"})
    assert config.models(tmp_path)["tuned"] == "forge-coder:1.5b-t1"
    rounds.add(tmp_path, {"round": 2, "tag": "forge-coder:1.5b-t2", "examples": 400, "eval_loss": 0.3, "created": "y"})
    assert rounds.latest(tmp_path)["round"] == 2 and config.models(tmp_path)["tuned"] == "forge-coder:1.5b-t2"
