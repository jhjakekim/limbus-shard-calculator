# 림버스 컴퍼니 거울 던전 파편 정가 계산기

시즌 8 패스 보상표를 바탕으로 목표 인격/E.G.O 정가까지 필요한 거울 던전 판수를 추정하는 Streamlit 앱입니다.

## 실행 방법

```bash
python -m pip install -r requirements.txt
streamlit run app.py
```

## Google 로그인 및 사용자별 저장 설정

앱은 Streamlit의 Google OIDC 로그인과 Supabase 데이터베이스를 사용합니다.

1. Supabase에서 프로젝트를 생성합니다.
2. Supabase SQL Editor에서 `supabase/schema.sql`을 실행합니다.
3. Google Cloud Console에서 OAuth 클라이언트(웹 애플리케이션)를 만들고 승인된 리디렉션 URI에 다음 주소를 추가합니다.
   - 배포: `https://limbus-shard-calculator.streamlit.app/oauth2callback`
   - 로컬 테스트: `http://localhost:8501/oauth2callback`
4. Streamlit Community Cloud의 앱 Settings → Secrets에 `secrets.toml.example`의 구조대로 실제 인증 정보와 Supabase URL 및 service_role 키를 입력합니다.
5. 앱을 재시작합니다. 이후 Google 로그인 후 계산기 입력 내용이 해당 계정에 자동 저장됩니다.

**보안 주의:** Google Client Secret, Supabase service_role 키, cookie_secret은 GitHub 저장소에 올리지 마세요. Streamlit Cloud의 Secrets에만 입력해야 합니다. service_role 키는 서버에서만 사용하고, 테이블의 RLS는 활성화된 상태로 유지합니다.

## 저장되는 항목

- 수감자별 보유 파편, 선택/일반 자아 파편 상자, 끈, 공용 파편
- 정가 목표 목록
- 패스 레벨, 현재 XP, 유료 패스 여부
- 계산 시작일과 목표 종료일
- 목요일별 주간 추가 보상 사용 여부와 XP

Google 계정의 고유 식별자로 데이터를 분리하며, 이메일 주소는 데이터베이스의 사용자 키로 사용하지 않습니다.

## 계산 기준

- 하드 거울 던전 5층 이상 기준
- 1회당 패스 경험치 30XP 및 모듈 5개
- 패스 레벨 1단계당 10XP
- 선택 자아 파편 상자 1개당 기대값 2파편
- 일반 자아 파편 상자, 끈, 공용 파편은 정가 계산에서 제외
- 시작일부터 종료일까지 매주 목요일 주간 추가 보상을 기본 사용하며, 주차별 사용 여부와 XP를 조정 가능
- 하루 평균 필요 판수는 올림한 정수와 정확한 소수 평균을 함께 표시하고, 모듈은 올림한 일일 판수 기준으로 산정
- 주간 추가 보상 사용에 필요한 모듈은 확정 규칙이 없어 모듈 합계에서 제외

## 데이터

`data/season8_rewards.json`은 시즌 8 레벨별 보상표에서 추출한 데이터입니다.
