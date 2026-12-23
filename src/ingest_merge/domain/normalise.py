"""Validation and normalisation of one export row."""

from __future__ import annotations

import datetime as dt
import re
from typing import TYPE_CHECKING

from ingest_merge.domain.models import OptOut, Reject, SourceMember

if TYPE_CHECKING:
    from collections.abc import Mapping

__all__ = ["RISK_LEVELS", "normalise_opt_out", "normalise_phone", "parse_member"]

RISK_LEVELS = ("Low", "Moderate", "High", "Very High")

_KEY = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]{0,63}")
_GAP = re.compile(r"[A-Z0-9][A-Z0-9-]{0,15}")
_YES = frozenset({"y", "yes", "true", "1"})
_NO = frozenset({"n", "no", "false", "0"})
_MAX_TEXT = 100
_MIN_BIRTH_YEAR = 1880
_MAX_BIRTH_YEAR = 2100
_PHONE_DIGITS = 10


def _text(raw: object) -> str | None:
    if raw is None:
        return None
    text = str(raw).strip()
    return text or None


def normalise_opt_out(raw: object) -> tuple[OptOut, str | None]:
    """Return the consent state and a flag name when a non-blank value is not recognised."""
    text = _text(raw)
    if text is None:
        return OptOut.UNKNOWN, None
    key = text.casefold()
    if key in _YES:
        return OptOut.YES, None
    if key in _NO:
        return OptOut.NO, None
    return OptOut.UNKNOWN, "unrecognised_opt_out"


def normalise_phone(raw: object) -> tuple[str | None, str | None]:
    """Return ten digits, or None with a flag name when the number is blank or unusable."""
    text = _text(raw)
    if text is None:
        return None, "missing_phone"
    digits = re.sub(r"\D", "", text)
    if len(digits) != _PHONE_DIGITS or set(digits) == {"0"}:
        return None, "invalid_phone"
    return digits, None


def _name(raw: object) -> str | None:
    text = _text(raw)
    if text is None or len(text) > _MAX_TEXT:
        return None
    return text


def _birth_year(raw: object) -> int | None:
    if isinstance(raw, bool) or not isinstance(raw, int):
        return None
    return raw if _MIN_BIRTH_YEAR <= raw <= _MAX_BIRTH_YEAR else None


def _timestamp(raw: object) -> dt.datetime | None:
    text = _text(raw)
    if text is None:
        return None
    try:
        parsed = dt.datetime.fromisoformat(text)
    except ValueError:
        return None
    return parsed if parsed.tzinfo else parsed.replace(tzinfo=dt.UTC)


def _date(raw: object) -> dt.date | None:
    text = _text(raw)
    if text is None:
        return None
    try:
        return dt.date.fromisoformat(text)
    except ValueError:
        return None


def _gaps(raw: object) -> tuple[tuple[str, ...], bool]:
    if raw is None:
        return (), False
    if not isinstance(raw, list):
        return (), True
    valid = sorted({g for g in raw if isinstance(g, str) and _GAP.fullmatch(g)})
    return tuple(valid), len(valid) != len(raw)


def _risk(raw: object) -> str | None:
    text = _text(raw)
    if text is None:
        return None
    for level in RISK_LEVELS:
        if level.casefold() == text.casefold():
            return level
    return None


def _contact(row: Mapping[str, object]) -> tuple[dt.datetime | None, str | None]:
    parsed = _timestamp(row.get("last_contact_at"))
    bad = _text(row.get("last_contact_at")) is not None and parsed is None
    return parsed, "invalid_last_contact_at" if bad else None


def _deceased(row: Mapping[str, object]) -> tuple[bool, dt.date | None, str | None]:
    raw = _text(row.get("deceased_date"))
    parsed = _date(raw)
    # A deceased value that cannot be read still counts as deceased, so nobody is contacted.
    return raw is not None, parsed, "invalid_deceased_date" if raw and parsed is None else None


def parse_member(raw: object, snapshot_date: dt.date) -> SourceMember | Reject:
    """Return the validated member, or a `Reject` when the row has no usable `member_key`."""
    if not isinstance(raw, dict):
        return Reject("row_is_not_an_object")
    row: Mapping[str, object] = raw
    raw_key = row.get("member_key")
    key = raw_key.strip() if isinstance(raw_key, str) else None
    if key is None or not _KEY.fullmatch(key):
        return Reject("invalid_member_key")

    flags: list[str] = []
    first, last = _name(row.get("first_name")), _name(row.get("last_name"))
    if first is None or last is None:
        flags.append("invalid_name")
    birth_year = _birth_year(row.get("birth_year"))
    if birth_year is None:
        flags.append("invalid_birth_year")
    phone, phone_flag = normalise_phone(row.get("phone"))
    if phone_flag:
        flags.append(phone_flag)
    gaps, gaps_bad = _gaps(row.get("open_gaps"))
    if gaps_bad:
        flags.append("invalid_open_gaps")
    opt_out, opt_flag = normalise_opt_out(row.get("outreach_opt_out"))
    if opt_flag:
        flags.append(opt_flag)
    risk = _risk(row.get("risk_level"))
    if risk is None:
        flags.append("invalid_risk_level")
    contact, contact_flag = _contact(row)
    deceased, deceased_date, deceased_flag = _deceased(row)
    flags.extend(f for f in (contact_flag, deceased_flag) if f)

    return SourceMember(
        member_key=key,
        first_name=first or "",
        last_name=last or "",
        sex=_text(row.get("sex")),
        birth_year=birth_year,
        preferred_language=_text(row.get("preferred_language")),
        phone=phone,
        care_manager=_name(row.get("care_manager")),
        risk_level=risk,
        open_gaps=gaps,
        last_contact_at=contact,
        last_contact_outcome=_text(row.get("last_contact_outcome")),
        opt_out=opt_out,
        deceased=deceased,
        deceased_date=deceased_date,
        snapshot_date=snapshot_date,
        flags=tuple(flags),
    )
