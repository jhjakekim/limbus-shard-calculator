-- Supabase SQL Editor에서 한 번 실행하세요.
-- Streamlit 서버만 service_role 키로 접근하며, 브라우저에는 이 키를 전달하지 않습니다.

create table if not exists public.user_calculator_data (
    user_id text primary key,
    data jsonb not null default '{}'::jsonb,
    updated_at timestamptz not null default now()
);

alter table public.user_calculator_data enable row level security;
revoke all on table public.user_calculator_data from anon, authenticated;
grant all on table public.user_calculator_data to service_role;
