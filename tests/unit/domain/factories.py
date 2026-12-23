from __future__ import annotations

import datetime as dt
from typing import Any

from ingest_merge.domain.models import OptOut, SourceMember
from ingest_merge.domain.nicknames import NicknameDirectory

SNAPSHOT = dt.date(2026, 12, 15)
NAMES = NicknameDirectory.from_rows(
    [
        ("Michael", "Mike"),
        ("Katherine", "Kate"),
        ("Guadalupe", "Lupe"),
        ("Alexander", "Alex"),
        ("Alejandro", "Alex"),
    ]
)


def raw_row(**overrides: Any) -> dict[str, Any]:
    row: dict[str, Any] = {
        "member_key": "SYN-M-000001",
        "first_name": "Michael",
        "last_name": "Prewitt",
        "sex": "M",
        "birth_year": 1949,
        "preferred_language": "en",
        "phone": "(414) 555-0178",
        "care_manager": "Huang J.",
        "risk_level": "Moderate",
        "open_gaps": ["CBP"],
        "last_contact_at": None,
        "last_contact_outcome": None,
        "outreach_opt_out": "no",
        "deceased_date": None,
    }
    row.update(overrides)
    return row


def member(**overrides: Any) -> SourceMember:
    fields: dict[str, Any] = {
        "member_key": "SYN-M-000001",
        "first_name": "Michael",
        "last_name": "Prewitt",
        "sex": "M",
        "birth_year": 1949,
        "preferred_language": "en",
        "phone": "4145550178",
        "care_manager": "Huang J.",
        "risk_level": "Moderate",
        "open_gaps": ("CBP",),
        "last_contact_at": None,
        "last_contact_outcome": None,
        "opt_out": OptOut.NO,
        "deceased": False,
        "deceased_date": None,
        "snapshot_date": SNAPSHOT,
        "flags": (),
    }
    fields.update(overrides)
    return SourceMember(**fields)
