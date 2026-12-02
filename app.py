from __future__ import annotations

from datetime import date, timedelta
import json
from pathlib import Path

import pandas as pd
import streamlit as st

from calculator import (
    EXPECTED_SHARDS_PER_SELECTABLE_BOX,
    MODULES_PER_RUN,
    XP_PER_RUN,
    count_bonus_xp,
    required_runs,
    simulate,
)

st.set_page_config(page_title="림버스 파편 정가 계산기", page_icon="🪞", layout="wide")
DATA_PATH = Path(__file__).parent / "data" / "season8_rewards.json"

SINNERS = [
    "이상", "파우스트", "돈키호테", "료슈", "뫼르소", "홍루",
    "히스클리프", "이스마엘", "로쟈", "싱클레어", "오티스", "그레고르",
]

@st.cache_data
def load_data():
    with DATA_PATH.open("r", encoding="utf-8") as f:
        return json.load(f)

data = load_data()
st.title("🪞 거울 던전 파편 정가 계산기")
st.caption("시즌 8 보상표 기준 · 하드 거울 던전 5층 이상 · 선택 상자 1개당 평균 2파편으로 기대값 계산")

with st.expander("계산 기준 및 주의사항", expanded=False):
    st.markdown(
        "- 거울 던전 1회당 패스 경험치 30XP, 모듈 5개를 기준으로 계산합니다.\n"
        "- 패스 레벨 1단계당 10XP로 계산합니다.\n"
        "- 선택 자아 파편 상자는 1~3개가 동일 확률이라는 가정으로 평균 2파편을 적용합니다.\n"
        "- 일반 자아 파편 상자, 끈, 공용 파편은 정가 계산에 포함하지 않습니다.\n"
        "- 주간 추가 보상은 입력한 날짜와 XP만 반영합니다. 해당 보상에 쓰는 모듈은 별도 규칙이 확정되지 않아 모듈 합계에서 제외합니다.\n"
        "- 시즌 8 레벨 1~120 보상표를 사용하며, 121레벨 이후 반복 보상 규칙을 적용합니다."
    )

st.header("1. 정가 목표")
st.caption("표에 행을 추가해 여러 인격/E.G.O를 동시에 목표로 설정할 수 있습니다. 같은 수감자의 파편은 해당 수감자의 목표들끼리 공유합니다.")
if "target_entries" not in st.session_state:
    st.session_state.target_entries = pd.DataFrame([
        {"목표 이름": "", "대상 수감자": SINNERS[0], "정가 종류": "3성 인격"}
    ])
target_df = st.data_editor(
    st.session_state.target_entries,
    num_rows="dynamic",
    use_container_width=True,
    column_config={
        "목표 이름": st.column_config.TextColumn("목표 인격 / E.G.O", help="목표 이름을 입력하세요."),
        "대상 수감자": st.column_config.SelectboxColumn("대상 수감자", options=SINNERS, required=True),
        "정가 종류": st.column_config.SelectboxColumn("정가 종류", options=["2성 인격", "3성 인격", "E.G.O"], required=True),
    },
    key="target_editor",
)
st.session_state.target_entries = target_df
target_rows = []
for _, row in target_df.iterrows():
    sinner = row.get("대상 수감자")
    kind = row.get("정가 종류")
    if sinner in SINNERS and kind in ["2성 인격", "3성 인격", "E.G.O"]:
        cost = 150 if kind == "2성 인격" else 400
        target_rows.append({
            "목표": str(row.get("목표 이름", "") or "").strip() or "(이름 미입력)",
            "수감자": sinner,
            "종류": kind,
            "필요 파편": cost,
        })
if not target_rows:
    st.warning("계산할 목표를 한 개 이상 추가해 주세요.")
    st.stop()

st.header("2. 현재 보유량")
st.caption("대상 수감자의 파편만 정가 계산에 반영합니다. 다른 자원은 보관량 추적용입니다.")
shards = {}
with st.expander("수감자별 보유 파편 입력", expanded=True):
    cols = st.columns(4)
    for i, sinner in enumerate(SINNERS):
        with cols[i % 4]:
            shards[sinner] = st.number_input(f"{sinner} 파편", min_value=0, step=1, value=0, key=f"shard_{sinner}")
inventory_cols = st.columns(4)
with inventory_cols[0]:
    selectable_boxes = st.number_input("자아 파편 선택 상자", min_value=0, step=1, value=0)
with inventory_cols[1]:
    general_boxes = st.number_input("일반 자아 파편 상자", min_value=0, step=1, value=0)
with inventory_cols[2]:
    thread = st.number_input("끈 보유량", min_value=0, step=1, value=0)
with inventory_cols[3]:
    common_shards = st.number_input("공용 파편 보유량", min_value=0, step=1, value=0)

st.header("3. 패스 및 기간 설정")
p1, p2, p3 = st.columns(3)
with p1:
    current_level = st.number_input("현재 패스 레벨", min_value=1, max_value=10000, value=120, step=1)
with p2:
    current_level_xp = st.number_input("현재 레벨에서 쌓인 XP", min_value=0, max_value=9, value=0, step=1)
with p3:
    paid_pass = st.checkbox("유료 패스 보유", value=False)

d1, d2 = st.columns(2)
with d1:
    start_date = st.date_input("계산 시작일", value=date.today())
with d2:
    end_date = st.date_input("목표 종료일", value=date.today() + timedelta(days=30))

st.subheader("주차별 추가 보상 사용 계획")
st.caption("각 행에 사용할 날짜와 XP를 입력하세요. 225 / 230 / 235 / 250 XP 중 선택할 수 있습니다.")
if "weekly_entries" not in st.session_state:
    st.session_state.weekly_entries = pd.DataFrame([{"사용일": date.today(), "XP": 225}])
weekly_df = st.data_editor(
    st.session_state.weekly_entries,
    num_rows="dynamic",
    use_container_width=True,
    column_config={
        "사용일": st.column_config.DateColumn("사용일", format="YYYY-MM-DD"),
        "XP": st.column_config.SelectboxColumn("추가 XP", options=[225, 230, 235, 250], required=True),
    },
    key="weekly_editor",
)
st.session_state.weekly_entries = weekly_df

if end_date < start_date:
    st.error("목표 종료일은 시작일보다 빠를 수 없습니다.")
    st.stop()

target_cost_total = sum(row["필요 파편"] for row in target_rows)
target_sinners = sorted({row["수감자"] for row in target_rows}, key=SINNERS.index)
owned_target_shards = sum(int(shards[sinner]) for sinner in target_sinners)
shortage_before_boxes = max(0, target_cost_total - owned_target_shards)
shortage = max(0, shortage_before_boxes - int(selectable_boxes * EXPECTED_SHARDS_PER_SELECTABLE_BOX))
bonus_entries = weekly_df.to_dict("records")
bonus_xp = count_bonus_xp(bonus_entries, start_date, end_date)

runs_no_bonus = required_runs(
    data, int(current_level), int(current_level_xp), owned_target_shards,
    int(selectable_boxes), target_cost_total, 0, paid_pass
)
runs_with_bonus = required_runs(
    data, int(current_level), int(current_level_xp), owned_target_shards,
    int(selectable_boxes), target_cost_total, bonus_xp, paid_pass
)
span_days = (end_date - start_date).days + 1
daily_average = runs_with_bonus / span_days
result = simulate(data, int(current_level), int(current_level_xp), runs_with_bonus, bonus_xp, paid_pass)

st.header("4. 계산 결과")
st.subheader("목표 목록")
st.dataframe(pd.DataFrame(target_rows), use_container_width=True, hide_index=True)
st.caption("동일 수감자를 여러 번 목표로 지정해도 현재 보유 파편은 해당 수감자 기준으로 한 번만 합산합니다.")

r1, r2, r3 = st.columns(3)
r1.metric("정가까지 부족한 파편", f"{shortage:,.0f}개", help="선택 상자는 평균 2파편으로 환산")
r2.metric("주간 보상 제외 필요 판수", f"{runs_no_bonus:,}판")
r3.metric("주간 보상 포함 필요 판수", f"{runs_with_bonus:,}판", delta=f"{runs_no_bonus - runs_with_bonus:+,}판 절감")

r4, r5, r6 = st.columns(3)
r4.metric("하루 평균 필요 판수", f"{daily_average:.2f}판")
r5.metric("거울 던전 모듈", f"{runs_with_bonus * MODULES_PER_RUN:,}개")
r6.metric("기간 내 추가 XP", f"{bonus_xp:,} XP")

st.subheader("예상 패스 보상")
b1, b2 = st.columns(2)
b1.metric("추가 획득 선택 상자", f"{result['future_boxes']:,}개")
b2.metric("추가 선택 상자 기대 파편", f"{result['expected_future_shards']:,.0f}개")
st.caption(
    f"현재 대상 파편 {owned_target_shards:,}개 + 보유 선택 상자 기대값 {selectable_boxes * 2:,}개 "
    f"+ 패스 보상 기대값 {result['expected_future_shards']:,.0f}개를 합산합니다."
)

with st.expander("보유 자원 확인"):
    st.write({
        "일반 자아 파편 상자(정가 계산 제외)": int(general_boxes),
        "끈(추적만)": int(thread),
        "공용 파편(추적만)": int(common_shards),
    })

st.info("이 결과는 선택 상자 평균값을 이용한 기대값이며, 실제 상자 개봉 결과와 다를 수 있습니다. 주간 추가 보상 사용에 필요한 모듈은 현재 합계에 포함하지 않았습니다.")
