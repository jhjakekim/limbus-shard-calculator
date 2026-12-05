"""Initial API shell for the replacement web app.

The existing Streamlit calculator remains untouched. Endpoints are deliberately
limited to health and validated resource conversion until game-cost tables and
the legacy-account migration are fully verified.
"""
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

app = FastAPI(title="Limbus Resource Planner API", version="0.1.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000"],
    allow_credentials=True,
    allow_methods=["GET", "POST"],
    allow_headers=["*"],
)


class EgoChainRequest(BaseModel):
    target_sinner_shards: int = Field(default=0, ge=0)
    common_shards: int = Field(default=0, ge=0)
    other_sinner_shards: int = Field(default=0, ge=0)
    thread: int = Field(default=0, ge=0)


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
