# 새 웹사이트 개발 기반

기존 Streamlit 앱은 유지하고, 새 웹사이트는 `web-rebuild-foundation` 브랜치에서 별도로 개발합니다.

## 구조
- `web/`: Next.js 다크 테마 프론트엔드 초기 화면
- `api/`: FastAPI 초기 API
- 기존 `app.py`, `calculator.py`, `storage.py`, `data/`: 기존 Streamlit 서비스 보존

## 로컬 실행
프론트엔드:
```bash
cd web
npm install
npm run dev
```

API:
```bash
python -m venv .venv
source .venv/bin/activate
pip install -r api/requirements.txt
uvicorn api.main:app --reload --port 8000
```

## 주의
현재 로그인과 Supabase 저장은 아직 연결하지 않았습니다. 기존 Google OIDC subject와 Supabase Auth UUID의 계정 매핑 및 기존 `user_calculator_data` 데이터 보존을 확인한 후 연결해야 합니다. 기존 Streamlit 계산 로직은 이번 작업에서 수정하지 않았습니다.
