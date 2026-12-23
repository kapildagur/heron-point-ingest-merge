"""Synthetic export rows that follow the shape of the member export."""

from __future__ import annotations

from typing import Any


def row(
    key: str,
    first: str = "Michael",
    last: str = "Prewitt",
    *,
    birth_year: int = 1949,
    phone: str | None = "(414) 555-0178",
    care_manager: str = "Huang J.",
    risk: str = "Moderate",
    gaps: tuple[str, ...] = ("CBP",),
    opt_out: str = "no",
    deceased: str | None = None,
    contact: str | None = None,
    outcome: str | None = None,
) -> dict[str, Any]:
    return {
        "member_key": key,
        "first_name": first,
        "last_name": last,
        "sex": "M",
        "birth_year": birth_year,
        "preferred_language": "en",
        "phone": phone,
        "care_manager": care_manager,
        "risk_level": risk,
        "open_gaps": list(gaps),
        "last_contact_at": contact,
        "last_contact_outcome": outcome,
        "outreach_opt_out": opt_out,
        "deceased_date": deceased,
    }


def page(
    rows: list[dict[str, Any]], *, snapshot: str = "2026-12-15", number: int = 1
) -> dict[str, Any]:
    return {
        "snapshot_date": snapshot,
        "page": number,
        "page_size": 25,
        "total_pages": 1,
        "next_page": None,
        "data": rows,
    }
