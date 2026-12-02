from __future__ import annotations

from datetime import date, timedelta
import json
from pathlib import Path

import pandas as pd
import streamlit as st

from storage import get_supabase_client, load_user_data, save_user_data

from calculator import (
    EXPECTED_SHARDS_PER_SELECTABLE_BOX,
    EXPECTED_SHARDS_PER_RUN,
    MODULES_PER_RUN,
    XP_PER_RUN,
    required_runs_from_shards,
    weekly_bonus_summary,
    thursdays_between,
    daily_run_plan,
)

st.set_page_config(page_title="림버스 파편 정가 계산기", page_icon="🪞", layout="wide")

# Google OIDC 로그인 설정 확인
try:
    _google_auth = st.secrets["auth"]["google"]
    _ = _google_auth["client_id"], _google_auth["client_secret"], _google_auth["server_metadata_url"]
except Exception:
    st.title("🪞 거울 던전 파편 정가 계산기")
    st.error("Google 로그인 설정이 아직 완료되지 않았습니다.")
    st.markdown(
        "관리자는 저장소의 `secrets.toml.example`을 참고해 "
        "Streamlit Community Cloud의 앱 설정 → Secrets에 인증 정보를 등록해야 합니다."
    )
    st.stop()

if not st.user.is_logged_in:
    st.title("🪞 거울 던전 파편 정가 계산기")
    st.markdown("계산기 데이터를 계정별로 저장하려면 Google 로그인이 필요합니다.")
    st.button("Google 계정으로 로그인", on_click=st.login, args=("google",), type="primary")
    st.stop()

user_id = st.user.sub
if not user_id:
    st.error("Google 계정 식별 정보를 확인할 수 없습니다. 다시 로그인해 주세요.")
    st.button("로그아웃", on_click=st.logout)
    st.stop()

# 다른 Google 계정으로 전환한 경우 이전 계정의 화면 상태를 비웁니다.
if st.session_state.get("cloud_user_id") != user_id:
    for _state_key in list(st.session_state.keys()):
        del st.session_state[_state_key]
    st.session_state["cloud_user_id"] = user_id

try:
    _supabase_url = st.secrets["supabase"]["url"]
    _supabase_service_key = st.secrets["supabase"]["service_role_key"]
    supabase = get_supabase_client(_supabase_url, _supabase_service_key)
except Exception:
    st.title("🪞 거울 던전 파편 정가 계산기")
    st.error("데이터베이스 연결 설정이 아직 완료되지 않았습니다.")
    st.markdown(
        "Supabase 프로젝트를 만든 뒤 `secrets.toml.example`의 "
        "`[supabase]` 항목을 앱 Secrets에 등록해 주세요."
    )
    st.stop()

# 저장 데이터를 위젯 생성 전에 불러옵니다.
if "cloud_data_loaded" not in st.session_state:
    try:
        _saved = load_user_data(supabase, user_id) or {}
        for _key, _value in _saved.get("widget_state", {}).items():
            if _key in ("start_date", "end_date") and isinstance(_value, str):
                _value = date.fromisoformat(_value)
            if _key not in st.session_state:
                st.session_state[_key] = _value
        if "target_entries" in _saved:
            st.session_state["target_entries"] = _saved["target_entries"]
        st.session_state["cloud_bonus_settings"] = _saved.get("bonus_settings", {})
        st.session_state["cloud_data_loaded"] = True
        st.session_state["cloud_last_saved"] = None
    except Exception as exc:
        st.error(f"저장된 데이터를 불러오지 못했습니다: {exc}")
        st.stop()

with st.sidebar:
    st.write(f"로그인 계정: {st.user.get('email', 'Google 사용자')}")
    st.button("로그아웃", on_click=st.logout)

DATA_PATH = Path(__file__).parent / "data" / "season8_rewards.json"

SINNERS = [
    "이상", "파우스트", "돈키호테", "료슈", "뫼르소", "홍루",
    "히스클리프", "이스마엘", "로쟈", "싱클레어", "오티스", "그레고르",
]

# 로그인 후 불러온 값이 위젯 기본값에 덮이지 않도록 먼저 상태를 준비합니다.
_DEFAULT_WIDGET_STATE = {
    "selectable_boxes": 0, "general_boxes": 0, "thread": 0, "common_shards": 0,
    "current_level": 120, "current_level_xp": 0, "paid_pass": False,
    "start_date": date.today(), "end_date": date.today() + timedelta(days=30),
}
for _default_key, _default_value in _DEFAULT_WIDGET_STATE.items():
    st.session_state.setdefault(_default_key, _default_value)
for _sinner in SINNERS:
    st.session_state.setdefault(f"shard_{_sinner}", 0)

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
        "- 주간 추가 보상은 사용 1회당 모듈 6개를 소모하며, 사용 횟수만큼 모듈 합계에 포함합니다.\n"
        "- 시즌 8 레벨 1~120 보상표를 사용하며, 121레벨 이후 반복 보상 규칙을 적용합니다."
    )

st.header("1. 정가 목표")
st.caption("목표를 추가하면 즉시 목록에 반영됩니다. 같은 수감자의 파편은 해당 수감자의 목표 전체에 한 번만 합산합니다.")
if (
    "target_entries" not in st.session_state
    or not isinstance(st.session_state.target_entries, list)
    or (st.session_state.target_entries and not isinstance(st.session_state.target_entries[0], dict))
):
    st.session_state.target_entries = [
        {"id": 1, "목표 이름": "", "대상 수감자": SINNERS[0], "정가 종류": "3성 인격"}
    ]
for index, saved_entry in enumerate(st.session_state.target_entries):
    saved_entry.setdefault("id", index + 1)
    saved_entry.setdefault("목표 이름", "")
    saved_entry.setdefault("대상 수감자", SINNERS[0])
    saved_entry.setdefault("정가 종류", "3성 인격")
    st.session_state.setdefault(f"target_name_{saved_entry['id']}", saved_entry["목표 이름"])
    st.session_state.setdefault(f"target_sinner_{saved_entry['id']}", saved_entry["대상 수감자"])
    st.session_state.setdefault(f"target_kind_{saved_entry['id']}", saved_entry["정가 종류"])

if "next_target_id" not in st.session_state:
    st.session_state.next_target_id = max(
        (entry["id"] for entry in st.session_state.target_entries), default=0
    ) + 1

target_rows = []
for idx, entry in enumerate(st.session_state.target_entries):
    with st.container(border=True):
        head, remove_col = st.columns([8, 1])
        head.markdown(f"**목표 {idx + 1}**")
        if remove_col.button("삭제", key=f"remove_target_{entry['id']}", disabled=len(st.session_state.target_entries) <= 1):
            st.session_state.target_entries.pop(idx)
            st.rerun()
        c1, c2, c3 = st.columns([2, 1, 1])
        entry["목표 이름"] = c1.text_input(
            "목표 인격 / E.G.O 이름",
            key=f"target_name_{entry['id']}", placeholder="예: 이름 입력"
        )
        entry["대상 수감자"] = c2.selectbox(
            "대상 수감자", SINNERS, key=f"target_sinner_{entry['id']}"
        )
        kinds = ["2성 인격", "3성 인격", "E.G.O"]
        entry["정가 종류"] = c3.selectbox(
            "정가 종류", kinds, key=f"target_kind_{entry['id']}"
        )
        target_rows.append({
            "목표": entry["목표 이름"].strip() or f"목표 {idx + 1}",
            "수감자": entry["대상 수감자"],
            "종류": entry["정가 종류"],
            "필요 파편": 150 if entry["정가 종류"] == "2성 인격" else 400,
        })

if st.button("＋ 정가 목표 추가", type="primary", key="add_target"):
    next_id = st.session_state.next_target_id
    st.session_state.next_target_id += 1
    st.session_state.target_entries.append({
        "id": next_id, "목표 이름": "", "대상 수감자": SINNERS[0], "정가 종류": "3성 인격"
    })
    st.rerun()

if not target_rows:
    st.warning("정가 목표를 한 개 이상 추가해 주세요.")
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
    selectable_boxes = st.number_input("자아 파편 선택 상자", min_value=0, step=1, key="selectable_boxes")
with inventory_cols[1]:
    general_boxes = st.number_input("일반 자아 파편 상자", min_value=0, step=1, key="general_boxes")
with inventory_cols[2]:
    thread = st.number_input("끈 보유량", min_value=0, step=1, key="thread")
with inventory_cols[3]:
    common_shards = st.number_input("공용 파편 보유량", min_value=0, step=1, key="common_shards")

st.header("3. 패스 및 기간 설정")
p1, p2, p3 = st.columns(3)
with p1:
    current_level = st.number_input("현재 패스 레벨", min_value=1, max_value=10000, step=1, key="current_level")
with p2:
    current_level_xp = st.number_input("현재 레벨에서 쌓인 XP", min_value=0, max_value=9, step=1, key="current_level_xp")
with p3:
    paid_pass = st.checkbox("유료 패스 보유", key="paid_pass")

d1, d2 = st.columns(2)
with d1:
    start_date = st.date_input("계산 시작일", key="start_date")
with d2:
    end_date = st.date_input("목표 종료일", key="end_date")

st.subheader("주차별 추가 보상 사용 계획")
st.caption("각 주차의 추가보상 수령 방식을 직접 선택합니다. 실제 수령 횟수에 따라 모듈 6개씩 계산합니다.")
if end_date < start_date:
    st.error("목표 종료일은 시작일보다 빠를 수 없습니다.")
    st.stop()

bonus_entries = []
thursday_dates = thursdays_between(start_date, end_date)
if not thursday_dates:
    st.info("선택한 기간에는 목요일이 없습니다. 주간 추가 보상 XP는 0으로 계산합니다.")
for week_date in thursday_dates:
    with st.container():
        c1, c2 = st.columns([2, 3])
        c1.write(f"주차 · {week_date:%Y-%m-%d}")
        _bonus_key = week_date.isoformat()
        _saved_bonus = st.session_state.get("cloud_bonus_settings", {}).get(_bonus_key, {})
        _legacy_mode = {225: "1회 몰아서", 230: "2회 분할 (2+1)", 235: "2회 분할 (1+2)", 250: "3회 각각"}.get(int(_saved_bonus.get("xp", 0)), "미수령")
        st.session_state.setdefault(f"bonus_mode_{_bonus_key}", _saved_bonus.get("mode", _legacy_mode))
        mode = c2.selectbox(
            "추가보상 수령 방식",
            ["미수령", "1회 몰아서", "2회 분할 (2+1)", "2회 분할 (1+2)", "3회 각각"],
            key=f"bonus_mode_{_bonus_key}",
        )
        bonus_entries.append({"사용일": week_date, "방식": mode})

bonus_summary = weekly_bonus_summary([entry["방식"] for entry in bonus_entries])
extra_pass_levels = float(bonus_summary["extra_pass_levels"])
weekly_bonus_uses = int(bonus_summary["claim_count"])
bonus_shards_per_level = 3 if paid_pass else 0
weekly_bonus_shards = extra_pass_levels * bonus_shards_per_level * EXPECTED_SHARDS_PER_SELECTABLE_BOX

# 1~2단계: 정가 비용에서 대상 수감자 파편과 보유 선택 상자 기대값 차감
target_cost_total = sum(row["필요 파편"] for row in target_rows)
target_sinners = sorted({row["수감자"] for row in target_rows}, key=SINNERS.index)
owned_target_shards = sum(int(shards[sinner]) for sinner in target_sinners)
owned_box_shards = int(selectable_boxes * EXPECTED_SHARDS_PER_SELECTABLE_BOX)
shortage = max(0, target_cost_total - owned_target_shards - owned_box_shards)

# 3단계: 주간 추가 패스 레벨을 파편으로 환산해 부족분에서 차감
remaining_shards_after_weekly = max(0.0, shortage - weekly_bonus_shards)

# 4~6단계: x/6/3으로 추가 거던 판수를 계산하고, 보상 수령에 사용한 판수를 더함
runs_no_bonus = required_runs_from_shards(shortage)
extra_runs_after_weekly_exact = remaining_shards_after_weekly / EXPECTED_SHARDS_PER_RUN
total_required_runs_exact = extra_runs_after_weekly_exact + weekly_bonus_uses
total_required_runs = int(__import__("math").ceil(total_required_runs_exact))

span_days = (end_date - start_date).days + 1
daily_plan = daily_run_plan(total_required_runs_exact, start_date, end_date, weekly_bonus_uses)
daily_average = daily_plan["exact_daily_runs"]

st.header("4. 계산 결과")
st.subheader("목표 목록")
st.dataframe(pd.DataFrame(target_rows), use_container_width=True, hide_index=True)
st.caption("동일 수감자를 여러 번 목표로 지정해도 현재 보유 파편은 해당 수감자 기준으로 한 번만 합산합니다.")

r1, r2, r3 = st.columns(3)
r1.metric("정가까지 부족한 파편", f"{shortage:,.0f}개", help="선택 상자는 평균 2파편으로 환산")
r2.metric("주간 보상 제외 필요 판수", f"{runs_no_bonus:,}판")
r3.metric("주간 보상 포함 총 필요 판수", f"{total_required_runs:,}판", delta=f"{runs_no_bonus - total_required_runs:+,}판 차이")

r4, r5, r6 = st.columns(3)
r4.metric("하루 평균 필요 판수", f"{daily_plan['daily_runs']}판", help=f"정확한 평균: {daily_average:.2f}판")
r4.caption(f"소수 계산값: ({daily_average:.2f}판/일)")
r5.metric("총 모듈 소모량", f"{daily_plan['modules']:,}개")
r5.caption(
    f"던전 {daily_plan['mirror_dungeon_modules']:,}개 "
    f"+ 주간 추가 보상 {weekly_bonus_uses}회 × 6 = {daily_plan['weekly_bonus_modules']:,}개"
)
r6.metric("추가 패스 레벨", f"{extra_pass_levels:g}레벨")

st.subheader("파편 획득량 계산 내역")
st.caption(
    f"추가 패스 레벨 {extra_pass_levels:g} × 레벨당 상자 {bonus_shards_per_level}개 × "
    f"평균 2파편 = 주간 추가보상 파편 {weekly_bonus_shards:,.0f}개. "
    f"남은 파편 {remaining_shards_after_weekly:,.0f}개 ÷ 18 = "
    f"추가 거던 {extra_runs_after_weekly_exact:.2f}판이며, "
    f"보상 수령에 사용한 거던 {weekly_bonus_uses}판을 더해 하루 평균을 계산합니다."
)

with st.expander("보유 자원 확인"):
    st.write({
        "일반 자아 파편 상자(정가 계산 제외)": int(general_boxes),
        "끈(추적만)": int(thread),
        "공용 파편(추적만)": int(common_shards),
    })

st.info("이 결과는 선택 상자 평균값을 이용한 기대값이며, 실제 상자 개봉 결과와 다를 수 있습니다.")

# Google 계정별 자동 저장
_widget_keys = [
    "selectable_boxes", "general_boxes", "thread", "common_shards",
    "current_level", "current_level_xp", "paid_pass", "start_date", "end_date",
]
_widget_state = {key: st.session_state[key] for key in _widget_keys if key in st.session_state}
for _date_key in ("start_date", "end_date"):
    if _date_key in _widget_state:
        _widget_state[_date_key] = _widget_state[_date_key].isoformat()
_widget_state.update({
    f"shard_{sinner}": int(st.session_state.get(f"shard_{sinner}", 0))
    for sinner in SINNERS
})
_bonus_settings = {}
for _bonus_date in thursday_dates:
    _bonus_key = _bonus_date.isoformat()
    _bonus_settings[_bonus_key] = {
        "mode": st.session_state.get(f"bonus_mode_{_bonus_key}", "미수령"),
    }
_payload = {
    "target_entries": st.session_state.target_entries,
    "widget_state": _widget_state,
    "bonus_settings": _bonus_settings,
}
try:
    _payload_signature = json.dumps(_payload, ensure_ascii=False, sort_keys=True, default=str)
    if _payload_signature != st.session_state.get("cloud_last_saved"):
        save_user_data(supabase, user_id, _payload)
        st.session_state["cloud_last_saved"] = _payload_signature
        st.caption("☁️ 입력 내용이 계정에 자동 저장됩니다.")
    else:
        st.caption("☁️ 모든 변경 사항이 저장되어 있습니다.")
except Exception as exc:
    st.warning(f"자동 저장에 실패했습니다. 현재 접속 중인 화면에는 입력 내용이 유지됩니다. 오류: {exc}")
