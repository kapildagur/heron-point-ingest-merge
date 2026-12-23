from __future__ import annotations

import pytest
from hypothesis import given
from hypothesis import strategies as st

from ingest_merge.domain.errors import ReferenceDataError
from ingest_merge.domain.nicknames import NicknameDirectory
from tests.unit.domain.factories import NAMES


@pytest.mark.parametrize(
    ("first", "second"),
    [("Michael", "Mike"), ("Mike", "Michael"), ("Katherine", "Kate"), ("Zebulon", "zebulon")],
)
def test_names_of_one_formal_name_are_equivalent(first: str, second: str) -> None:
    assert NAMES.equivalent(first, second)


def test_two_nicknames_of_one_formal_name_are_equivalent() -> None:
    directory = NicknameDirectory.from_rows([("Michael", "Mike", "Mikey")])
    assert directory.equivalent("Mike", "Mikey")


@pytest.mark.parametrize(
    ("first", "second", "expected"),
    [
        ("Alex", "Alexander", True),
        ("Alex", "Alejandro", True),
        ("Alexander", "Alejandro", False),
    ],
)
def test_a_shared_nickname_does_not_make_two_formal_names_equivalent(
    first: str, second: str, expected: bool
) -> None:
    assert NAMES.equivalent(first, second) is expected


def test_matching_ignores_case_and_surrounding_space() -> None:
    assert NAMES.equivalent("  MIKE ", "michael")


@pytest.mark.parametrize(("first", "second"), [("", ""), ("", "Mike"), ("  ", "  ")])
def test_a_blank_name_is_never_equivalent(first: str, second: str) -> None:
    assert not NAMES.equivalent(first, second)


def test_names_that_share_no_formal_name_are_not_equivalent() -> None:
    assert not NAMES.equivalent("Michael", "Stanley")


@given(st.text(max_size=8), st.text(max_size=8))
def test_equivalence_is_symmetric(first: str, second: str) -> None:
    assert NAMES.equivalent(first, second) == NAMES.equivalent(second, first)


def test_the_directory_counts_its_formal_names() -> None:
    assert len(NAMES) == 5


def test_a_row_without_nicknames_is_refused() -> None:
    with pytest.raises(ReferenceDataError, match="row 2"):
        NicknameDirectory.from_rows([("Michael", "Mike"), ("Katherine",)])


def test_a_repeated_formal_name_is_refused() -> None:
    with pytest.raises(ReferenceDataError, match=r"row 2.*earlier row"):
        NicknameDirectory.from_rows([("Michael", "Mike"), ("MICHAEL", "Mick")])


def test_a_blank_cell_is_refused() -> None:
    with pytest.raises(ReferenceDataError, match="row 1"):
        NicknameDirectory.from_rows([("Michael", " ")])
