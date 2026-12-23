"""Example bodies for the API documentation, built from rows of the shared synthetic sample."""

from __future__ import annotations

from typing import Any

__all__ = [
    "CLEAN_ROW",
    "DEADLINE_CSV_EXAMPLES",
    "DEADLINE_EXPECTED_STATUS",
    "DEADLINE_LOAD_EXAMPLE",
    "DECEASED_ROW",
    "GOLDEN_EXAMPLE",
    "HEALTH_EXAMPLES",
    "INGEST_EXPECTED_STATUS",
    "INGEST_PAGE_EXAMPLES",
    "LOOKUP_EXAMPLES",
    "LOOKUP_EXPECTED_STATUS",
    "NICKNAME_ROWS",
    "PROBLEM_EXAMPLES",
    "RUN_EXAMPLE",
    "STATUS_EXAMPLE",
    "TODAYS_EXAMPLE",
    "WORKLIST_EXAMPLE",
]

CLEAN_ROW: dict[str, Any] = {
    "member_key": "SYN-M-696552",
    "first_name": "Patricia",
    "last_name": "Ashby",
    "sex": "F",
    "birth_year": 1961,
    "preferred_language": "vi",
    "phone": "(414) 555-0149",
    "care_manager": "Huang J.",
    "risk_level": "Very High",
    "open_gaps": ["COL-E", "BCS-E", "CBP"],
    "last_contact_at": "2026-12-03T22:38:00Z",
    "last_contact_outcome": "voicemail",
    "outreach_opt_out": "N",
    "deceased_date": None,
}

NICKNAME_ROWS: list[dict[str, Any]] = [
    {
        "member_key": "SYN-M-812682",
        "first_name": "Michael",
        "last_name": "Prewitt",
        "sex": "M",
        "birth_year": 1949,
        "preferred_language": "es",
        "phone": "(414) 555-0178",
        "care_manager": "Engström K.",
        "risk_level": "Moderate",
        "open_gaps": ["CBP"],
        "last_contact_at": None,
        "last_contact_outcome": None,
        "outreach_opt_out": "yes",
        "deceased_date": None,
    },
    {
        "member_key": "SYN-M-313148",
        "first_name": "Mike",
        "last_name": "Prewitt",
        "sex": "M",
        "birth_year": 1949,
        "preferred_language": "es",
        "phone": "(414) 555-0178",
        "care_manager": "Engström K.",
        "risk_level": "Moderate",
        "open_gaps": ["CBP"],
        "last_contact_at": None,
        "last_contact_outcome": None,
        "outreach_opt_out": "TRUE",
        "deceased_date": None,
    },
]

DECEASED_ROW: dict[str, Any] = {
    "member_key": "SYN-M-311024",
    "first_name": "Esperanza",
    "last_name": "Prewitt",
    "sex": "F",
    "birth_year": 1971,
    "preferred_language": "en",
    "phone": "(414) 555-0130",
    "care_manager": "Dube N.",
    "risk_level": "Moderate",
    "open_gaps": ["CBP", "COL-E", "BCS-E"],
    "last_contact_at": "2026-09-09T19:36:00Z",
    "last_contact_outcome": "wrong_number",
    "outreach_opt_out": "",
    "deceased_date": "2026-12-10",
}

_BAD_PHONE_ROW: dict[str, Any] = {
    "member_key": "SYN-M-382063",
    "first_name": "Kenji",
    "last_name": "Nwosu",
    "sex": "F",
    "birth_year": 1966,
    "preferred_language": "en",
    "phone": "N/A",
    "care_manager": "Huang J.",
    "risk_level": "Moderate",
    "open_gaps": ["CBP", "COL-E", "BCS-E"],
    "last_contact_at": "2026-12-12T17:30:00Z",
    "last_contact_outcome": "reached",
    "outreach_opt_out": "no",
    "deceased_date": None,
}


def _page(rows: list[dict[str, Any]]) -> dict[str, Any]:
    return {
        "snapshot_date": "2026-12-15",
        "page": 1,
        "page_size": 25,
        "total_pages": 1,
        "next_page": None,
        "data": rows,
    }


INGEST_PAGE_EXAMPLES: dict[str, dict[str, Any]] = {
    "clean": {
        "summary": "One clean member",
        "description": "A valid row. The member is stored and appears on Huang J.'s worklist.",
        "value": _page([CLEAN_ROW]),
    },
    "nickname_variants": {
        "summary": "Two records for one person",
        "description": (
            "Michael and Mike share last name, birth year and phone, and both belong to the "
            "formal name Michael, so they merge into one golden record. The opt-out is coded "
            "yes and TRUE. Both mean opted out, so the merged record is do-not-contact."
        ),
        "value": _page(NICKNAME_ROWS),
    },
    "deceased": {
        "summary": "A deceased member with open gaps",
        "description": (
            "A reported death makes the record do-not-contact whatever the opt-out says, so "
            "the member never appears on a worklist. The blank opt-out is not a choice."
        ),
        "value": _page([DECEASED_ROW]),
    },
    "data_quality": {
        "summary": "A bad phone number and a row without a key",
        "description": (
            "The first row is kept: its phone is cleared and the row is flagged "
            "`invalid_phone`. The second row has no `member_key`, so it is rejected and "
            "recorded, and the rest of the page is kept."
        ),
        "value": _page([_BAD_PHONE_ROW, {"first_name": "Missing", "last_name": "Key"}]),
    },
}
INGEST_PAGE_EXAMPLES["missing_snapshot_date"] = {
    "summary": "Error: a page without a snapshot date",
    "description": "Refused with 422. The problem document says the field is required.",
    "value": {"page": 1, "data": []},
}

INGEST_EXPECTED_STATUS: dict[str, int] = {
    "clean": 200,
    "nickname_variants": 200,
    "deceased": 200,
    "data_quality": 200,
    "missing_snapshot_date": 422,
}

LOOKUP_EXAMPLES: dict[str, dict[str, Any]] = {
    "merged": {
        "summary": "A person merged from two source records",
        "description": "Ingest the `nickname_variants` example first. Both keys return one record.",
        "value": {"member_key": "SYN-M-812682"},
    },
    "single": {
        "summary": "A person with one source record",
        "description": "Ingest the `clean` example first.",
        "value": {"member_key": "SYN-M-696552"},
    },
    "unknown": {
        "summary": "Error: no member has this key",
        "description": "Refused with 404.",
        "value": {"member_key": "SYN-M-000000"},
    },
    "malformed": {
        "summary": "Error: a key that is not a valid key",
        "description": "Refused with 422 before any query. A key never contains spaces.",
        "value": {"member_key": "not a key"},
    },
}

LOOKUP_EXPECTED_STATUS: dict[str, int] = {
    "merged": 200,
    "single": 200,
    "unknown": 404,
    "malformed": 422,
}

RUN_EXAMPLE: dict[str, Any] = {
    "run_id": 1,
    "replay": False,
    "received": 25,
    "inserted": 25,
    "updated": 0,
    "unchanged": 0,
    "flagged": 2,
    "rejected": 0,
}

GOLDEN_EXAMPLE: dict[str, Any] = {
    "golden_id": "G-00000001",
    "member_keys": ["SYN-M-313148", "SYN-M-812682"],
    "first_name": "Michael",
    "last_name": "Prewitt",
    "sex": "M",
    "birth_year": 1949,
    "preferred_language": "es",
    "phone": "(414) 555-0178",
    "care_manager": "Engström K.",
    "risk_level": "Moderate",
    "open_gaps": ["CBP"],
    "last_contact_at": None,
    "last_contact_outcome": None,
    "opt_out": "yes",
    "deceased_date": None,
    "do_not_contact": True,
    "consent_unknown": False,
    "conflicts": [],
}

WORKLIST_EXAMPLE: dict[str, Any] = {
    "golden_id": "G-00000007",
    "member_keys": ["SYN-M-696552"],
    "first_name": "Patricia",
    "last_name": "Ashby",
    "sex": "F",
    "birth_year": 1961,
    "preferred_language": "vi",
    "phone": "(414) 555-0149",
    "care_manager": "Huang J.",
    "risk_level": "Very High",
    "open_gaps": ["BCS-E", "CBP", "COL-E"],
    "last_contact_at": "2026-12-03T22:38:00Z",
    "last_contact_outcome": "voicemail",
    "opt_out": "no",
    "deceased_date": None,
    "do_not_contact": False,
    "consent_unknown": False,
    "conflicts": [],
    "rank": 1,
    "score": 55.0,
    "notes": [],
}

STATUS_EXAMPLE: dict[str, Any] = {
    "counts": {
        "source_members": 115,
        "golden_records": 112,
        "do_not_contact": 19,
        "consent_unknown": 20,
        "review_candidates": 0,
    },
    "runs": [
        {
            "id": 5,
            "page": 5,
            "snapshot_date": "2026-12-15",
            "replay": False,
            "received": 15,
            "inserted": 15,
            "updated": 0,
            "unchanged": 0,
            "flagged": 1,
            "rejected": 0,
            "started_at": "2026-12-23T11:23:27Z",
        }
    ],
    "flags": [{"flag": "invalid_phone", "members": 4}, {"flag": "missing_phone", "members": 1}],
    "rejects": [{"run_id": 7, "row_index": 1, "reason": "invalid_member_key"}],
    "review_candidates": [
        {"member_key_a": "A-1", "member_key_b": "B-2", "reason": "first_names_differ"}
    ],
}

PROBLEM_EXAMPLES: dict[int, dict[str, Any]] = {
    401: {
        "type": "about:blank",
        "title": "Unauthorized",
        "status": 401,
        "detail": "Missing or invalid credential",
    },
    404: {
        "type": "about:blank",
        "title": "Member not found",
        "status": 404,
        "detail": "No member with that key",
    },
    413: {
        "type": "about:blank",
        "title": "Content Too Large",
        "status": 413,
        "detail": "Body is larger than 2000000 bytes",
    },
    500: {"type": "about:blank", "title": "Internal error", "status": 500},
    503: {
        "type": "about:blank",
        "title": "Database unavailable",
        "status": 503,
        "detail": "Database check failed",
    },
    422: {
        "type": "about:blank",
        "title": "Invalid request",
        "status": 422,
        "detail": "The request did not pass validation",
        "errors": [{"loc": ["body", "snapshot_date"], "msg": "Field required", "type": "missing"}],
    },
}

HEALTH_EXAMPLES: dict[str, dict[str, Any]] = {
    "ok": {"status": "ok"},
    "unavailable": {"status": "unavailable"},
}

DEADLINE_CSV_EXAMPLES: dict[str, dict[str, Any]] = {
    "sample": {
        "summary": "Deadlines from the shared sample, with its problems",
        "description": (
            "Load the sample pages first. The year-first date `2027/01/12` is read, the repeated "
            "row changes nothing, `SYN-M-999901` is not a known member yet and is counted as "
            "such, and `01/19/2027` is rejected because its format is ambiguous."
        ),
        "value": (
            "member_key,measure,close_by\n"
            "SYN-M-660776,CBP,2027-01-14\n"
            "SYN-M-382063,COL-E,2027-01-21\n"
            "SYN-M-565052,BCS-E,2027/01/12\n"
            "SYN-M-386184,BCS-E,2027-01-08\n"
            "SYN-M-386184,BCS-E,2027-01-08\n"
            "SYN-M-999901,BCS-E,2027-01-06\n"
            "SYN-M-524997,CBP,01/19/2027\n"
        ),
    },
    "wrong_header": {
        "summary": "Error: a file without the required columns",
        "description": "Refused with 422. The columns must be member_key, measure and close_by.",
        "value": "member,measure,date\nSYN-M-660776,CBP,2027-01-14\n",
    },
}

DEADLINE_EXPECTED_STATUS: dict[str, int] = {"sample": 200, "wrong_header": 422}

DEADLINE_LOAD_EXAMPLE: dict[str, Any] = {
    "received": 7,
    "inserted": 4,
    "updated": 0,
    "unchanged": 0,
    "rejected": 1,
    "unknown_members": 1,
    "rejects": [{"row": 7, "reason": "invalid_close_by"}],
}

TODAYS_EXAMPLE: dict[str, Any] = {
    "care_manager": "Huang J.",
    "as_of": "2026-12-23",
    "ranking": "deadline-bucket-v1",
    "limit": 20,
    "items": [
        {
            **WORKLIST_EXAMPLE,
            "bucket": "closing_soon",
            "urgent_gaps": [{"measure": "COL-E", "close_by": "2027-01-21", "days_left": 29}],
        }
    ],
}
