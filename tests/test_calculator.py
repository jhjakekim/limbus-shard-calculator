import json
from pathlib import Path
from datetime import date

from calculator import boxes_from_level_rewards, simulate, thursdays_between, daily_run_plan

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



def test_thursdays_between_inclusive_range():
    assert thursdays_between(date(2026, 12, 2), date(2026, 12, 17)) == [
        date(2026, 12, 3),
        date(2026, 12, 10),
        date(2026, 12, 17),
    ]


def test_thursdays_between_no_thursday():
    assert thursdays_between(date(2026, 12, 4), date(2026, 12, 9)) == []


def test_daily_run_plan_rounds_up_and_calculates_modules():
    result = daily_run_plan(10, date(2026, 12, 1), date(2026, 12, 4))
    assert result["exact_daily_runs"] == 2.5
    assert result["daily_runs"] == 3
    assert result["planned_total_runs"] == 12
    assert result["modules"] == 60
