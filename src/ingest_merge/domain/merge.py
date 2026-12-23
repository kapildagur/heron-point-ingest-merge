"""Builds the golden fields from the source members linked to one person."""

from __future__ import annotations

from typing import TYPE_CHECKING

from ingest_merge.domain.models import GoldenFields, OptOut

if TYPE_CHECKING:
    from collections.abc import Callable, Sequence

    from ingest_merge.domain.models import SourceMember

__all__ = ["build_golden"]

_EPOCH_ORDER = ""


def _precedence(member: SourceMember) -> tuple[str, str, str]:
    contact = member.last_contact_at.isoformat() if member.last_contact_at else _EPOCH_ORDER
    return member.snapshot_date.isoformat(), contact, member.member_key


def _pick[T](
    ordered: Sequence[SourceMember], field: Callable[[SourceMember], T | None]
) -> T | None:
    for member in ordered:
        value = field(member)
        if value is not None:
            return value
    return None


def _conflicts(
    ordered: Sequence[SourceMember], fields: dict[str, Callable[[SourceMember], object]]
) -> tuple[str, ...]:
    names = []
    for name, getter in fields.items():
        values = {getter(m) for m in ordered if getter(m) is not None}
        if len(values) > 1:
            names.append(name)
    return tuple(names)


def _consent(members: Sequence[SourceMember]) -> OptOut:
    states = {m.opt_out for m in members}
    if OptOut.YES in states:
        return OptOut.YES
    return OptOut.NO if OptOut.NO in states else OptOut.UNKNOWN


def build_golden(members: Sequence[SourceMember]) -> GoldenFields:
    """Merge members: the newest snapshot wins, then the latest contact, and gaps are united.

    Do-not-contact is set when any member opted out or is deceased, whatever its snapshot.
    A field whose members disagree is listed in `conflicts`.
    """
    ordered = sorted(members, key=_precedence, reverse=True)
    opt_out = _consent(ordered)
    do_not_contact = opt_out is OptOut.YES or any(m.deceased for m in ordered)
    contacts = [m for m in ordered if m.last_contact_at is not None]
    latest = max(contacts, key=lambda m: m.last_contact_at, default=None)  # type: ignore[arg-type,return-value]  # filtered above, so never None
    return GoldenFields(
        first_name=max((m.first_name for m in ordered), key=len, default=""),
        last_name=_pick(ordered, lambda m: m.last_name or None) or "",
        sex=_pick(ordered, lambda m: m.sex),
        birth_year=_pick(ordered, lambda m: m.birth_year),
        preferred_language=_pick(ordered, lambda m: m.preferred_language),
        phone=_pick(ordered, lambda m: m.phone),
        care_manager=_pick(ordered, lambda m: m.care_manager),
        risk_level=_pick(ordered, lambda m: m.risk_level),
        open_gaps=tuple(sorted({g for m in ordered for g in m.open_gaps})),
        last_contact_at=latest.last_contact_at if latest else None,
        last_contact_outcome=latest.last_contact_outcome if latest else None,
        opt_out=opt_out,
        deceased_date=_pick(ordered, lambda m: m.deceased_date),
        do_not_contact=do_not_contact,
        consent_unknown=opt_out is OptOut.UNKNOWN and not do_not_contact,
        conflicts=_conflicts(
            ordered,
            {
                "care_manager": lambda m: m.care_manager,
                "risk_level": lambda m: m.risk_level,
                "phone": lambda m: m.phone,
                "preferred_language": lambda m: m.preferred_language,
            },
        ),
        member_count=len(ordered),
    )
