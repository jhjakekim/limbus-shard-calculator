from __future__ import annotations

from datetime import date
from math import ceil
from typing import Any

XP_PER_LEVEL = 10
XP_PER_RUN = 30
MODULES_PER_RUN = 5
EXPECTED_SHARDS_PER_SELECTABLE_BOX = 2.0
SELECTABLE_BOXES_PER_RUN = 9
EXPECTED_SHARDS_PER_RUN = SELECTABLE_BOXES_PER_RUN * EXPECTED_SHARDS_PER_SELECTABLE_BOX  # 9 boxes × 2 expected shards
WEEKLY_BONUS_RUNS_BY_XP = {225: 1, 230: 2, 235: 2, 250: 3}

def _box_count(text: str | None) -> int:
    if not text:
        return 0
    total = 0
    for line in text.splitlines():
        if "자아 파편 선택 상자" not in line:
            continue
        import re
        match = re.search(r"×\s*(\d+)", line)
        if match:
            total += int(match.group(1))
    return total

def boxes_from_level_rewards(data: dict[str, Any], level: int, paid_pass: bool) -> int:
    """Return selectable shard boxes awarded at a newly reached pass level."""
    if level <= 120:
        row = data["levels_1_to_120"][level - 1]
        count = _box_count(row.get("free_reward", ""))
        if paid_pass:
            count += _box_count(row.get("paid_pass_reward", ""))
        return count
    repeat = data["repeat_reward_after_level_120"]
    count = _box_count(repeat.get("free_reward", ""))
    if paid_pass:
        count += _box_count(repeat.get("paid_pass_reward", ""))
    return count

def future_boxes(data: dict[str, Any], current_level: int, levels_gained: int, paid_pass: bool) -> int:
    return sum(
        boxes_from_level_rewards(data, level, paid_pass)
        for level in range(current_level + 1, current_level + levels_gained + 1)
    )

def simulate(
    data: dict[str, Any],
    current_level: int,
    current_level_xp: int,
    runs: int,
    weekly_bonus_xp: int,
    paid_pass: bool,
) -> dict[str, int | float]:
    total_xp = current_level_xp + runs * XP_PER_RUN + weekly_bonus_xp
    levels_gained = total_xp // XP_PER_LEVEL
    boxes = future_boxes(data, current_level, levels_gained, paid_pass)
    return {
        "total_xp": total_xp,
        "levels_gained": levels_gained,
        "future_boxes": boxes,
        "expected_future_shards": boxes * EXPECTED_SHARDS_PER_SELECTABLE_BOX,
    }

def required_runs(
    data: dict[str, Any],
    current_level: int,
    current_level_xp: int,
    owned_shards: int,
    owned_selectable_boxes: int,
    target_cost: int,
    weekly_bonus_xp: int,
    paid_pass: bool,
) -> int:
    """Minimum integer MD runs under expected-value shard-box conversion."""
    if owned_shards + owned_selectable_boxes * EXPECTED_SHARDS_PER_SELECTABLE_BOX >= target_cost:
        return 0
    low, high = 0, 1
    while True:
        result = simulate(data, current_level, current_level_xp, high, weekly_bonus_xp, paid_pass)
        total = owned_shards + (owned_selectable_boxes + result["future_boxes"]) * EXPECTED_SHARDS_PER_SELECTABLE_BOX
        if total >= target_cost:
            break
        high *= 2
        if high > 1_000_000:
            raise ValueError("필요 판수가 너무 큽니다. 입력값을 확인해 주세요.")
    while low < high:
        mid = (low + high) // 2
        result = simulate(data, current_level, current_level_xp, mid, weekly_bonus_xp, paid_pass)
        total = owned_shards + (owned_selectable_boxes + result["future_boxes"]) * EXPECTED_SHARDS_PER_SELECTABLE_BOX
        if total >= target_cost:
            high = mid
        else:
            low = mid + 1
    return low

def count_bonus_xp(entries: list[dict[str, Any]], start: date, end: date) -> int:
    total = 0
    for entry in entries:
        when = entry.get("사용일")
        xp = entry.get("XP", 0)
        if isinstance(when, date) and start <= when <= end:
            total += int(xp or 0)
    return total


def thursdays_between(start: date, end: date) -> list[date]:
    """Return every Thursday in the inclusive date range."""
    if end < start:
        return []
    days_until_thursday = (3 - start.weekday()) % 7
    first = start.fromordinal(start.toordinal() + days_until_thursday)
    result: list[date] = []
    current = first
    from datetime import timedelta
    while current <= end:
        result.append(current)
        current += timedelta(days=7)
    return result


def daily_run_plan(
    total_required_runs: int,
    start: date,
    end: date,
    weekly_bonus_uses: int = 0,
) -> dict[str, int | float]:
    """Round average daily runs up; include 6 modules for each weekly bonus use."""
    if end < start:
        raise ValueError("종료일은 시작일보다 빠를 수 없습니다.")
    days = (end - start).days + 1
    exact_daily = total_required_runs / days
    daily_runs = ceil(exact_daily)
    planned_total_runs = daily_runs * days
    return {
        "days": days,
        "exact_daily_runs": exact_daily,
        "daily_runs": daily_runs,
        "planned_total_runs": planned_total_runs,
        "mirror_dungeon_modules": planned_total_runs * MODULES_PER_RUN,
        "weekly_bonus_modules": weekly_bonus_uses * 6,
        "modules": planned_total_runs * MODULES_PER_RUN + weekly_bonus_uses * 6,
    }


def weekly_bonus_runs_from_xp(xp_values: list[int]) -> int:
    """Convert each week's bonus XP setting into its corresponding MD runs."""
    try:
        return sum(WEEKLY_BONUS_RUNS_BY_XP[int(xp)] for xp in xp_values)
    except KeyError as exc:
        raise ValueError(f"지원하지 않는 주간 추가 보상 XP입니다: {exc.args[0]}") from exc


def required_runs_from_shards(remaining_shards: int | float) -> int:
    """Calculate extra MD runs at 18 expected shards per run."""
    if remaining_shards <= 0:
        return 0
    return ceil(remaining_shards / EXPECTED_SHARDS_PER_RUN)
