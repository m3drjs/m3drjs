"""Smart Dashboard: aggregated workspace overview."""
from __future__ import annotations

from fastapi import APIRouter

from app.core.deps import CurrentUser, DbSession
from app.services.dashboard_service import dashboard_summary
from app.services.learning_service import learning_progress
from app.services.productivity_service import productivity_report

router = APIRouter(prefix="/dashboard", tags=["dashboard"])


@router.get("")
def get_dashboard(user: CurrentUser = None, db: DbSession = None):
    data = dashboard_summary(db, user.id)
    data["productivity"] = productivity_report(db, user.id)
    data["learning"] = learning_progress(db, user.id)
    data["insights"] = _insights(data)
    return data


def _insights(data: dict) -> list[str]:
    tips: list[str] = []
    c = data["counts"]
    prod = data["productivity"]
    if c["documents"] == 0:
        tips.append("Upload your first document to unlock AI summaries and Q&A.")
    if prod["overdue_tasks"]:
        tips.append(f"You have {prod['overdue_tasks']} overdue task(s) — consider re-prioritizing.")
    if prod["total_tasks"] and prod["completion_rate"] >= 0.7:
        tips.append("Great momentum — over 70% of your tasks are complete.")
    if c["notes"] == 0:
        tips.append("Capture ideas in the Knowledge Vault; notes become semantically searchable.")
    if c["flashcards"] == 0 and c["documents"] > 0:
        tips.append("Generate flashcards from a document to start active recall.")
    if not tips:
        tips.append("Everything is on track. Keep up the great work!")
    return tips
