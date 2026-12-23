"""The directory that says which first names stand for the same formal name."""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING

from ingest_merge.domain.errors import ReferenceDataError

if TYPE_CHECKING:
    from collections.abc import Iterable, Sequence

__all__ = ["NicknameDirectory"]


def _key(name: str) -> str:
    return name.strip().casefold()


@dataclass(frozen=True, slots=True)
class NicknameDirectory:
    """Maps each first name to the formal names it belongs to.

    A name belongs to its own formal name and to the formal names whose rows list it. Two names
    are equivalent when they are equal or share a formal name. A shared nickname does not make
    two formal names equivalent: Alex belongs to Alexander and to Alejandro, which stay apart.
    """

    formal_names_of: dict[str, frozenset[str]]

    @classmethod
    def from_rows(cls, rows: Iterable[Sequence[str]]) -> NicknameDirectory:
        """Build the directory, or raise `ReferenceDataError` naming the first bad row."""
        belongs: dict[str, set[str]] = {}
        formal_names: set[str] = set()
        for number, row in enumerate(rows, start=1):
            cells = [_key(cell) for cell in row]
            if len(cells) < 2 or "" in cells:  # noqa: PLR2004  # a formal name and one nickname
                message = f"row {number}: needs a formal name and at least one nickname, none blank"
                raise ReferenceDataError(message)
            formal, *others = cells
            if formal in formal_names:
                message = f"row {number}: the formal name {formal!r} appears in an earlier row"
                raise ReferenceDataError(message)
            formal_names.add(formal)
            for name in (formal, *others):
                belongs.setdefault(name, set()).add(formal)
        return cls({name: frozenset(formals) for name, formals in belongs.items()})

    def equivalent(self, first: str, second: str) -> bool:
        """Return True when the names are equal or belong to one formal name."""
        a, b = _key(first), _key(second)
        if not a or not b:
            return False
        if a == b:
            return True
        return bool(
            self.formal_names_of.get(a, frozenset()) & self.formal_names_of.get(b, frozenset())
        )

    def __len__(self) -> int:
        """Return the number of formal names."""
        return len({formal for formals in self.formal_names_of.values() for formal in formals})
