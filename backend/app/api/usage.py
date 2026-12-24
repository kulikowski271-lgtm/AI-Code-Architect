from fastapi import APIRouter

from app.llm.runtime import router as llm_router
from app.llm.runtime import tracker

router = APIRouter(prefix="/api")


@router.get("/usage")
def usage():
    summary = tracker.summary()
    summary["monthly_budget_usd"] = llm_router.monthly_budget_usd
    summary["offline_mode"] = llm_router.offline
    summary["cascades"] = llm_router.cascades
    return summary