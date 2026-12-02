import json
from pathlib import Path

from calculator import boxes_from_level_rewards, simulate

DATA = json.loads((Path(__file__).parent / "data" / "season8_rewards.json").read_text(encoding="utf-8"))

def test_selectable_boxes_only_not_general_boxes():
    assert boxes_from_level_rewards(DATA, 3, False) == 0
    assert boxes_from_level_rewards(DATA, 8, False) == 10

def test_paid_track_adds_selectable_boxes():
    assert boxes_from_level_rewards(DATA, 63, True) == 15

def test_repeat_reward_after_level_120():
    assert boxes_from_level_rewards(DATA, 121, False) == 1
    assert boxes_from_level_rewards(DATA, 121, True) == 3

def test_simulate_pass_xp():
    result = simulate(DATA, 120, 0, 1, 0, False)
    assert result["levels_gained"] == 3
    assert result["future_boxes"] == 3
