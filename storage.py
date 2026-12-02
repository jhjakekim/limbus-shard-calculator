from __future__ import annotations

from datetime import datetime, timezone

import streamlit as st
from supabase import Client, create_client


@st.cache_resource
def get_supabase_client(url: str, service_role_key: str) -> Client:
    """Create one server-side Supabase client for this Streamlit process."""
    return create_client(url, service_role_key)


def load_user_data(client: Client, user_id: str) -> dict | None:
    """Load only the row belonging to the verified Google OIDC subject."""
    response = (
        client.table("user_calculator_data")
        .select("data")
        .eq("user_id", user_id)
        .limit(1)
        .execute()
    )
    if not response.data:
        return None
    return response.data[0].get("data") or {}


def save_user_data(client: Client, user_id: str, data: dict) -> None:
    """Upsert the current user's calculator state."""
    client.table("user_calculator_data").upsert(
        {
            "user_id": user_id,
            "data": data,
            "updated_at": datetime.now(timezone.utc).isoformat(),
        },
        on_conflict="user_id",
    ).execute()
