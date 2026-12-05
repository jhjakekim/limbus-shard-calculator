"""Calculation API for the Limbus resource planner.

The existing Streamlit app is kept unchanged. This endpoint ports its current
shard-purchase calculation rules to the replacement web application.
"""
from __future__ import annotations

from datetime import date
from math import ceil
from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

app = FastAPI(title="Limbus Resource Planner API", version="0.2.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000"],
    allow_credentials=True,
    allow_methods=["GET", "POST"],
    allow_headers=["*"],
)

SINNERS = [
    "이상", "파우스트", "돈키호테", "료슈", "뫼르소", "홍루",
    "히스클리프", "이스마엘", "로쟈", "싱클레어", "오티스", "그레고르",
]
WEEKLY_BONUS_MODES = {
    "미수령": {"total_levels": 0.0, "claims": 0},
    "1회 몰아서": {"total_levels": 22.5, "claims": 1},
    "2회 분할 (2+1)": {"total_levels": 23.0, "claims": 2},
    "2회 분할 (1+2)": {"total_levels": 23.5, "claims": 2},
    "3회 각각": {"total_levels": 25.0, "claims": 3},
}
SHARDS_PER_SELECTABLE_BOX = 2
SHARDS_PER_RUN = 18
MODULES_PER_RUN = 5

# Cumulative selectable shard boxes from the Season 8 level 1-120 reward table.
# Paid pass owners receive both the free and paid reward tracks.
FREE_TRACK_BOXES_BY_LEVEL = [0,0,0,0,0,0,0,10,10,10,10,10,10,10,10,10,10,20,20,20,20,20,20,20,20,20,20,30,30,30,30,30,30,30,30,30,30,40,40,40,40,40,40,40,40,40,40,50,50,50,50,50,50,50,50,50,50,60,60,60,70,70,80,80,80,80,90,90,100,100,110,110,120,120,120,120,130,130,140,140,155,155,170,170,170,170,185,185,200,200,215,215,230,230,230,230,245,245,260,260,275,275,290,290,290,290,305,305,320,320,335,335,350,350,350,350,365,365,380,380]
PAID_TRACK_BOXES_BY_LEVEL = [0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,5,10,10,15,15,20,25,25,25,30,30,35,40,40,40,45,45,45,50,55,60,65,65,70,75,80,80,80,80,80,85,90,90,95,95,100,105,105,105,120,120,130,140,150,150,160,160,170,180,190,190,200,200,200,210,220,220,220]

def pass_selectable_boxes(pass_level: int, paid_pass: bool) -> int:
    level = max(0, pass_level)
    capped = min(level, 120)
    boxes = FREE_TRACK_BOXES_BY_LEVEL[capped - 1] if capped else 0
    if paid_pass and capped:
        boxes += PAID_TRACK_BOXES_BY_LEVEL[capped - 1]
    if level > 120:
        boxes += (level - 120) * (3 if paid_pass else 1)
    return boxes


class EgoChainRequest(BaseModel):
    target_sinner_shards: int = Field(default=0, ge=0)
    common_shards: int = Field(default=0, ge=0)
    other_sinner_shards: int = Field(default=0, ge=0)
    thread: int = Field(default=0, ge=0)


class TargetEntry(BaseModel):
    name: str = ""
    sinner: str
    kind: str


class WeeklyBonusEntry(BaseModel):
    date: date
    mode: str = "미수령"


class ShardPurchaseRequest(BaseModel):
    targets: list[TargetEntry] = Field(min_length=1)
    sinner_shards: dict[str, int] = Field(default_factory=dict)
    selectable_boxes: int = Field(default=0, ge=0)
    general_boxes: int = Field(default=0, ge=0)
    thread: int = Field(default=0, ge=0)
    common_shards: int = Field(default=0, ge=0)
    paid_pass: bool = False
    start_date: date
    end_date: date
    weekly_bonus: list[WeeklyBonusEntry] = Field(default_factory=list)


@app.get("/health")
def health():
    return {"status": "ok", "service": "limbus-resource-planner"}


@app.post("/resources/ego-chain-preview")
def ego_chain_preview(payload: EgoChainRequest):
    """Preview chain conversion: 1:1 for target/common, pairs for other shards/thread."""
    target = payload.target_sinner_shards
    common = payload.common_shards
    other = payload.other_sinner_shards // 2
    thread = payload.thread // 2
    return {
        "chain_from_target_shards": target,
        "chain_from_common_shards": common,
        "chain_from_other_shards": other,
        "chain_from_thread": thread,
        "total_chain": target + common + other + thread,
        "unused_other_shards": payload.other_sinner_shards % 2,
        "unused_thread": payload.thread % 2,
        "note": "2:1 conversion is counted in complete pairs only.",
    }


@app.post("/calculate/shard-purchase")
def calculate_shard_purchase(payload: ShardPurchaseRequest):
    """Calculate shard shortage, Mirror Dungeon runs, daily pace, and modules."""
    if payload.end_date < payload.start_date:
        raise HTTPException(status_code=422, detail="종료일은 시작일보다 빠를 수 없습니다.")

    for sinner, amount in payload.sinner_shards.items():
        if sinner not in SINNERS:
            raise HTTPException(status_code=422, detail=f"지원하지 않는 수감자입니다: {sinner}")
        if amount < 0:
            raise HTTPException(status_code=422, detail="보유 파편은 0 이상이어야 합니다.")

    target_cost = 0
    target_sinners = set()
    for target in payload.targets:
        if target.sinner not in SINNERS:
            raise HTTPException(status_code=422, detail=f"지원하지 않는 수감자입니다: {target.sinner}")
        if target.kind == "2성 인격":
            target_cost += 150
        elif target.kind in ("3성 인격", "E.G.O", "EGO"):
            target_cost += 400
        else:
            raise HTTPException(status_code=422, detail=f"지원하지 않는 정가 종류입니다: {target.kind}")
        target_sinners.add(target.sinner)

    owned_target_shards = sum(payload.sinner_shards.get(sinner, 0) for sinner in target_sinners)
    owned_box_shards = payload.selectable_boxes * SHARDS_PER_SELECTABLE_BOX
    shortage = max(0, target_cost - owned_target_shards - owned_box_shards)

    extra_pass_levels = 0.0
    weekly_claims = 0
    for entry in payload.weekly_bonus:
        if not (payload.start_date <= entry.date <= payload.end_date):
            continue
        if entry.mode not in WEEKLY_BONUS_MODES:
            raise HTTPException(status_code=422, detail=f"지원하지 않는 주간 보상 방식입니다: {entry.mode}")
        setting = WEEKLY_BONUS_MODES[entry.mode]
        extra_pass_levels += max(0.0, setting["total_levels"] - setting["claims"] * 3)
        weekly_claims += setting["claims"]

    shards_per_pass_level = 3 if payload.paid_pass else 1
    weekly_bonus_shards = extra_pass_levels * shards_per_pass_level * SHARDS_PER_SELECTABLE_BOX
    remaining_shards = max(0.0, shortage - weekly_bonus_shards)

    selectable_boxes_per_level = 3 if payload.paid_pass else 1
    selectable_boxes_per_run = selectable_boxes_per_level * 3  # 30 XP per run = 3 pass levels
    shards_per_run = selectable_boxes_per_run * SHARDS_PER_SELECTABLE_BOX
    runs_without_weekly = ceil(shortage / shards_per_run) if shortage else 0
    exact_runs_with_weekly = remaining_shards / shards_per_run
    total_runs = ceil(exact_runs_with_weekly) if exact_runs_with_weekly else 0

    days = (payload.end_date - payload.start_date).days + 1
    exact_daily_runs = exact_runs_with_weekly / days
    daily_runs = ceil(exact_daily_runs) if exact_daily_runs else 0
    planned_total_runs = daily_runs * days
    dungeon_modules = planned_total_runs * MODULES_PER_RUN
    weekly_modules = weekly_claims
    modules = dungeon_modules + weekly_modules

    return {
        "targets": [
            {
                "name": target.name,
                "sinner": target.sinner,
                "kind": target.kind,
                "required_shards": 150 if target.kind == "2성 인격" else 400,
            }
            for target in payload.targets
        ],
        "target_cost": target_cost,
        "owned_target_shards": owned_target_shards,
        "owned_selectable_box_shards": owned_box_shards,
        "shard_shortage": shortage,
        "runs_without_weekly_bonus": runs_without_weekly,
        "weekly_extra_pass_levels": extra_pass_levels,
        "weekly_bonus_shards": weekly_bonus_shards,\n        "selectable_boxes_per_run": selectable_boxes_per_run,\n        "expected_shards_per_run": shards_per_run,
        "remaining_shards_after_weekly": remaining_shards,
        "exact_runs_with_weekly_bonus": exact_runs_with_weekly,
        "total_runs_with_weekly_bonus": total_runs,
        "days": days,
        "exact_daily_runs": exact_daily_runs,
        "daily_runs": daily_runs,
        "planned_total_runs": planned_total_runs,
        "dungeon_modules": dungeon_modules,
        "weekly_bonus_claims": weekly_claims,
        "weekly_bonus_modules": weekly_modules,
        "total_modules": modules,
        "tracked_only": {
            "general_boxes": payload.general_boxes,
            "thread": payload.thread,
            "common_shards": payload.common_shards,
        },
        "assumptions": {
            "selectable_box_expected_shards": SHARDS_PER_SELECTABLE_BOX,
            "selectable_boxes_per_pass_level": selectable_boxes_per_level,\n            "selectable_boxes_per_mirror_dungeon_run": selectable_boxes_per_run,\n            "expected_shards_per_mirror_dungeon_run": shards_per_run,
            "modules_per_mirror_dungeon_run": MODULES_PER_RUN,
            "weekly_bonus_claims_add_modules_not_dungeon_runs": True,
        },
    }
