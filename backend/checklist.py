"""
checklist.py — ClearPath

AI-powered approval checklist generator.

Combines rule-based filtering from regulatory_engine with optional
Gemini AI enrichment to produce a prioritised, actionable checklist
for any Maharashtra-based business applicant.
"""
from __future__ import annotations

import json
import logging
import os

from regulatory_engine import APPROVAL_CATALOGUE, get_applicable_approvals

logger = logging.getLogger(__name__)


# Gemini helper (google.genai SDK — google-genai==0.3.0)

def _call_gemini(prompt: str, api_key: str) -> str:
    """
    Call the Gemini API using the google.genai SDK.
    Returns the text response, or raises on failure.
    """
    import google.genai as genai  # noqa: PLC0415

    client = genai.Client(api_key=api_key)
    response = client.models.generate_content(
        model="gemini-1.5-flash",
        contents=prompt,
    )
    # Handle both string and Part-based responses
    if hasattr(response, "text"):
        return (response.text or "").strip()
    # Fallback: iterate candidates
    parts = []
    for candidate in getattr(response, "candidates", []):
        content = getattr(candidate, "content", None)
        if content:
            for part in getattr(content, "parts", []):
                if hasattr(part, "text") and part.text:
                    parts.append(part.text)
    return " ".join(parts).strip()


# Public API

def generate_checklist(
    sector: str,
    entity_type: str,
    size: str,
    stage: str,
    district: str,
    business_description: str = "",
) -> dict:
    """
    Generate a customised approval checklist for an applicant.

    Step 1 — Rule-based: filter APPROVAL_CATALOGUE via regulatory_engine.
    Step 2 — AI enrichment (optional): call Gemini if API key is present and
              a business description was provided.

    Returns
    -------
    {
      "checklist": [approval_dict, ...],
      "total": int,
      "mandatory_count": int,
      "optional_count": int,
      "critical_path": [codes],          # mandatory approvals ordered by SLA
      "parallel_groups": [[codes], ...], # approvals that can run in parallel
      "estimated_total_days": int,       # longest mandatory SLA
      "ai_notes": str                    # Gemini advisory text (may be empty)
    }
    """
    # ── Step 1: rule-based filtering ─────────────────────────────────────
    base_approvals = get_applicable_approvals(sector, entity_type, size, stage, district)

    mandatory = [a for a in base_approvals if a.get("is_mandatory")]
    optional  = [a for a in base_approvals if not a.get("is_mandatory")]

    # Critical path: mandatory approvals sorted by ascending SLA days
    critical_path = [
        a["code"]
        for a in sorted(mandatory, key=lambda x: x.get("sla_days", 9999))
    ]

    # Parallel groups: bucket by authority_type so different authorities can work simultaneously
    authority_buckets: dict[str, list[str]] = {}
    for a in base_approvals:
        key = a.get("authority_type", "other")
        authority_buckets.setdefault(key, []).append(a["code"])
    parallel_groups = [codes for codes in authority_buckets.values() if codes]

    estimated_total_days = (
        max((a.get("sla_days", 0) for a in mandatory), default=0)
        if mandatory
        else 0
    )

    # ── Step 2: optional Gemini enrichment ──────────────────────────────
    ai_notes = ""
    api_key = os.getenv("GEMINI_API_KEY", "").strip()

    if api_key and business_description.strip():
        approval_names = [a["name"] for a in base_approvals]
        prompt = f"""You are an expert on Indian business regulatory compliance, especially Maharashtra.

A business with this profile needs approvals and registrations:
- Sector: {sector}
- Entity type: {entity_type}
- Size: {size}
- Stage: {stage}
- District: {district}
- Description: {business_description}

We have already identified these applicable approvals:
{json.dumps(approval_names, indent=2)}

In 2–3 concise sentences, give practical advice on:
1. Which approval to obtain FIRST (the critical path starting point).
2. Which 2–3 approvals can be obtained in PARALLEL to save time.
3. Any important sector-specific or district-specific approval we may have missed.

Be direct and practical. No bullet points, just 2–3 clear sentences."""

        try:
            ai_notes = _call_gemini(prompt, api_key)
            logger.info("Gemini checklist enrichment succeeded.")
        except Exception as exc:
            logger.warning("Gemini enrichment failed: %s", exc)
            ai_notes = f"AI advisory unavailable: {exc}"
    elif api_key and not business_description.strip():
        ai_notes = "Provide a business description to receive personalised AI advisory."
    else:
        ai_notes = "GEMINI_API_KEY not configured — AI advisory disabled."

    return {
        "checklist": base_approvals,
        "total": len(base_approvals),
        "mandatory_count": len(mandatory),
        "optional_count": len(optional),
        "critical_path": critical_path,
        "parallel_groups": parallel_groups,
        "estimated_total_days": estimated_total_days,
        "ai_notes": ai_notes,
    }


# Catalogue helpers (re-exported for convenience)

def list_all_approvals() -> list[dict]:
    """Return the full approval catalogue (all 28+ entries)."""
    return list(APPROVAL_CATALOGUE)
