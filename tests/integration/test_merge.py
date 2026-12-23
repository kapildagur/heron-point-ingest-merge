from __future__ import annotations

from typing import TYPE_CHECKING

from tests.data import page, row

if TYPE_CHECKING:
    from tests.integration.conftest import Api


def test_nickname_variants_with_the_same_last_name_year_and_phone_become_one_record(
    api: Api,
) -> None:
    api.ingest(
        page(
            [
                row("A-1", "Lupe", gaps=("CBP", "COL-E"), care_manager="Farouk S."),
                row("B-2", "Guadalupe", gaps=("CBP", "COL-E", "BCS-E"), care_manager="Engstrom K."),
            ]
        )
    )
    first, second = api.lookup("A-1").json(), api.lookup("B-2").json()
    assert first == second
    assert first["member_keys"] == ["A-1", "B-2"]
    assert first["first_name"] == "Guadalupe"
    assert first["open_gaps"] == ["BCS-E", "CBP", "COL-E"]
    assert first["conflicts"] == ["care_manager"]


def test_a_merge_found_on_a_later_page_joins_the_records(api: Api) -> None:
    api.ingest(page([row("A-1", "Kate")], number=1))
    api.ingest(page([row("B-2", "Katherine")], number=2))
    assert api.lookup("A-1").json()["golden_id"] == api.lookup("B-2").json()["golden_id"]


def test_a_shared_phone_alone_never_merges_two_people(api: Api) -> None:
    api.ingest(
        page(
            [
                row("A-1", "Curtis", "Cordova", birth_year=1950),
                row("B-2", "Irene", "Delacroix", birth_year=1985),
            ]
        )
    )
    assert api.lookup("A-1").json()["golden_id"] != api.lookup("B-2").json()["golden_id"]


def test_a_near_match_is_listed_for_review_and_not_merged(api: Api) -> None:
    api.ingest(page([row("A-1", "Michael"), row("B-2", "Stanley")]))
    assert api.lookup("A-1").json()["golden_id"] != api.lookup("B-2").json()["golden_id"]
    status = api.client.get("/v1/admin/status", headers=api.headers).json()
    assert status["review_candidates"] == [
        {"member_key_a": "A-1", "member_key_b": "B-2", "reason": "first_names_differ"}
    ]


def test_a_deceased_member_is_not_merged_with_a_living_variant(api: Api) -> None:
    api.ingest(page([row("A-1", "Michael", deceased="2026-12-05"), row("B-2", "Mike")]))
    assert api.lookup("A-1").json()["golden_id"] != api.lookup("B-2").json()["golden_id"]
    reasons = api.client.get("/v1/admin/status", headers=api.headers).json()["review_candidates"]
    assert reasons[0]["reason"] == "deceased_member"


def test_a_merge_with_an_opt_out_in_either_source_is_do_not_contact(api: Api) -> None:
    api.ingest(page([row("A-1", "Michael", opt_out="no"), row("B-2", "Mike", opt_out="TRUE")]))
    assert api.lookup("A-1").json()["do_not_contact"] is True


def test_a_later_snapshot_clearing_an_opt_out_does_not_clear_do_not_contact_of_a_merge(
    api: Api,
) -> None:
    api.ingest(page([row("A-1", "Michael", opt_out="yes"), row("B-2", "Mike", opt_out="no")]))
    api.ingest(page([row("B-2", "Mike", opt_out="no")], snapshot="2026-12-20"))
    assert api.lookup("A-1").json()["do_not_contact"] is True
