"""
timeline.py — ClearPath

SLA tracking helpers for application deadlines.
Computes SLA status (ON_TRACK / AT_RISK / BREACHED) and
provides a global alert list for overdue applications.
"""
from __future__ import annotations

import logging
from datetime import datetime, timezone

from database import ApplicationORM

logger = logging.getLogger(__name__)


# SLA thresholds
# An application is AT_RISK when ≥ 75% of SLA days have elapsed.
# It is BREACHED when the deadline has passed.

AT_RISK_THRESHOLD_PERCENT = 75.0


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


def _ensure_tz(dt: datetime | None) -> datetime | None:
    """Return a timezone-aware datetime, or None."""
    if dt is None:
        return None
    if dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt


# Core SLA computation

def compute_sla_status(application: ApplicationORM) -> dict:
    """
    Compute SLA tracking data for a single application.

    Only meaningful once the application has been submitted
    (i.e. submitted_at and sla_deadline are set).

    Returns
    -------
    {
      "status": "ON_TRACK" | "AT_RISK" | "BREACHED" | "NOT_SUBMITTED",
      "days_remaining": int,
      "days_elapsed": int,
      "percent_elapsed": float,   # 0.0 – 100.0+
      "sla_deadline": str | None, # ISO 8601
      "color": "green" | "amber" | "red" | "grey"
    }
    """
    submitted_at  = _ensure_tz(application.submitted_at)
    sla_deadline  = _ensure_tz(application.sla_deadline)
    app_status    = (application.status or "DRAFT").upper()

    # Terminal states — no SLA tracking needed
    if app_status in ("APPROVED", "REJECTED", "DRAFT"):
        return {
            "status": "NOT_SUBMITTED" if app_status == "DRAFT" else app_status,
            "days_remaining": None,
            "days_elapsed": None,
            "percent_elapsed": None,
            "sla_deadline": sla_deadline.isoformat() if sla_deadline else None,
            "color": "grey",
        }

    if submitted_at is None or sla_deadline is None:
        return {
            "status": "NOT_SUBMITTED",
            "days_remaining": None,
            "days_elapsed": None,
            "percent_elapsed": None,
            "sla_deadline": None,
            "color": "grey",
        }

    now = _utcnow()
    sla_total_seconds = (sla_deadline - submitted_at).total_seconds()
    elapsed_seconds   = (now - submitted_at).total_seconds()

    if sla_total_seconds <= 0:
        # Degenerate case: deadline is at or before submission
        sla_total_seconds = 1

    days_elapsed   = max(0, int(elapsed_seconds / 86400))
    days_remaining = int((sla_deadline - now).total_seconds() / 86400)
    percent_elapsed = min(
        100.0,
        round((elapsed_seconds / sla_total_seconds) * 100, 1),
    )

    # Determine status
    if now > sla_deadline:
        status = "BREACHED"
        color  = "red"
    elif percent_elapsed >= AT_RISK_THRESHOLD_PERCENT:
        status = "AT_RISK"
        color  = "amber"
    else:
        status = "ON_TRACK"
        color  = "green"

    return {
        "status": status,
        "days_remaining": days_remaining,
        "days_elapsed": days_elapsed,
        "percent_elapsed": percent_elapsed,
        "sla_deadline": sla_deadline.isoformat(),
        "color": color,
    }


# Global alert list

def get_sla_alerts(db_session) -> list[dict]:
    """
    Return a list of applications that are AT_RISK or BREACHED.

    Each entry contains:
    {
      "application_id": int,
      "approval_type": str,
      "applicant_id": int,
      "sla_status": dict,   # from compute_sla_status()
    }
    """
    alerts: list[dict] = []

    try:
        active_statuses = ["SUBMITTED", "UNDER_REVIEW", "RENEWAL_DUE"]
        applications = (
            db_session.query(ApplicationORM)
            .filter(ApplicationORM.status.in_(active_statuses))
            .all()
        )

        for app in applications:
            sla = compute_sla_status(app)
            if sla["status"] in ("AT_RISK", "BREACHED"):
                alerts.append({
                    "application_id": app.id,
                    "approval_type":  app.approval_type,
                    "approval_code":  app.approval_code,
                    "applicant_id":   app.applicant_id,
                    "authority":      app.authority,
                    "sla_status":     sla,
                })
    except Exception as exc:
        logger.error("get_sla_alerts failed: %s", exc)

    # Sort: BREACHED first, then AT_RISK; within each group by days_remaining ascending
    def _sort_key(item: dict):
        sla = item["sla_status"]
        order = 0 if sla["status"] == "BREACHED" else 1
        days  = sla.get("days_remaining") or 9999
        return (order, days)

    alerts.sort(key=_sort_key)
    return alerts
