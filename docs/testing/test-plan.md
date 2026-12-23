# Test plan

| Field | Value |
| --- | --- |
| Document | Test plan |
| Version | 1.6 |
| Status | Approved |
| Owner | ingest-merge contributors |
| Last updated | 2026-12-23 |

## 1. Purpose

This document says how each requirement is tested, at which level, and when testing is
complete. It builds on the requirements specification, the architecture and the detailed design.

## 2. Test levels

| Level | Directory | What it proves | Runs against |
| --- | --- | --- | --- |
| Unit | `tests/unit` | Rules of the domain, the two use-case services with an in-memory store, settings, error mapping and request ids | Nothing external |
| Integration | `tests/integration` | The real FastAPI app with the real PostgreSQL adapters, authentication, tenancy, concurrency, migrations up and down | A PostgreSQL database |
| End-to-end | `tests/e2e` | The real server started as a process and called over HTTP | A PostgreSQL database |

A test sits at the lowest level that can prove its behaviour. The level marker comes from the
directory.

## 3. Test design

* **Domain rules** use tables of cases and property-based tests. Parsers and normalisers are
  checked with generated input: the phone result is ten digits or none, and the opt-out result is
  always one of three states.
* **Use-case services** run against an in-memory store that implements the ports. This proves the
  ingest and worklist logic without a database.
* **API behaviour** runs against the real application. Each test gets its own tenant id, so tests
  never see each other's data. A second tenant is present for isolation tests.
* **Failure cases** are tested for each dependency that can fail: an unreachable database, a
  closed pool, a bad setting, a malformed page, an oversized page, and a failure inside a
  transaction.
* **Edge cases** checked every time: empty, missing, oversized, malformed, wrong type,
  duplicate, boundary values and concurrent use.
* **Migrations** run in a schema that exists only for the test: upgrade, upgrade again,
  downgrade to base.

## 4. Environments

| Environment | Database | Command |
| --- | --- | --- |
| Local | `docker compose up -d db` | `make test-all` |
| Continuous integration | A PostgreSQL 17 service container | `make test-all` on Python 3.12 and 3.13, and `make test-lowest` on Python 3.12 |

Warnings are errors. Line and branch coverage must be at least 95 percent, with subprocesses
measured.

## 5. Entry and exit criteria

| Criterion | Rule |
| --- | --- |
| Entry | The static checks pass: formatter, linter, strict type check, import-linter, bandit |
| Exit | All tests pass, coverage is at least 95 percent, the documentation builds in strict mode, and every requirement of the release has a test or a stated reason |

## 6. Traceability

| Requirement | Tests |
| --- | --- |
| ING-01 | `test_a_new_page_inserts_every_row` |
| ING-02 | `test_replaying_a_page_creates_no_duplicate_and_changes_no_count`, `test_a_replayed_page_changes_no_member_and_is_marked_as_a_replay` |
| ING-03 | `test_a_bad_member_key_rejects_the_row`, `test_a_row_without_a_usable_key_is_rejected_and_the_rest_are_kept`, `test_a_row_without_a_key_is_rejected_and_the_rest_are_stored` |
| ING-04 | `test_a_bad_field_is_flagged_and_the_row_is_kept`, `test_a_bad_phone_keeps_the_member_with_a_null_phone_and_a_flag` |
| ING-05 | `test_opt_out_codings_that_mean_yes`, `test_opt_out_codings_that_mean_no`, `test_blank_opt_out_is_unknown_without_a_flag` |
| ING-06 | `test_phone_is_ten_digits_or_null_with_a_flag`, `test_phone_result_is_never_anything_but_ten_digits_or_none` |
| ING-07 | `test_an_older_snapshot_never_overwrites_a_newer_one`, `test_a_newer_snapshot_updates_the_row`, `test_an_older_snapshot_is_ignored` |
| ING-08 | `test_the_status_page_shows_runs_and_rejects_for_the_tenant`, `test_replaying_a_page_does_not_count_its_flags_twice` |
| ING-09, ING-10 | Planned for 0.3 |
| MRG-01 | `test_nickname_variants_with_the_same_last_name_year_and_phone_merge`, `test_nickname_variants_with_the_same_last_name_year_and_phone_become_one_record`, `test_nickname_variants_are_assigned_to_one_golden_record`, `test_names_of_one_formal_name_are_equivalent`, `test_a_shared_nickname_does_not_make_two_formal_names_equivalent`, `test_matching_ignores_case_and_surrounding_space`, `test_a_blank_name_is_never_equivalent` |
| MRG-02 | `test_same_last_name_year_and_phone_with_unrelated_first_names_is_a_candidate_only`, `test_a_near_match_is_listed_for_review_and_not_merged`, `test_a_near_match_is_recorded_for_review_and_not_merged` |
| MRG-03 | `test_a_deceased_member_is_never_merged_automatically`, `test_a_deceased_member_is_not_merged_with_a_living_variant` |
| MRG-04 | `test_open_gaps_are_the_union_of_every_member` |
| MRG-05 | `test_the_newer_snapshot_wins_a_conflicting_field_and_the_conflict_is_listed` |
| MRG-06, MRG-07 | `test_nickname_variants_with_the_same_last_name_year_and_phone_become_one_record`, `test_a_merge_found_on_a_later_page_joins_the_records` |
| MRG-08 | Planned for 0.3 |
| MRG-09 | `test_a_row_without_nicknames_is_refused`, `test_a_repeated_formal_name_is_refused`, `test_a_blank_cell_is_refused`, `test_the_packaged_directory_covers_the_sample_pairs`, `test_a_directory_file_can_replace_the_packaged_one`, `test_a_missing_directory_file_stops_the_start_and_names_the_path`, `test_a_bad_row_names_the_file_and_the_row`, `test_comments_and_blank_lines_in_the_file_are_ignored`, `test_the_app_refuses_to_start_with_a_bad_nickname_file` |
| CNS-01, CNS-02 | `test_any_opt_out_makes_the_record_do_not_contact_even_from_an_older_snapshot`, `test_a_merge_with_an_opt_out_in_either_source_is_do_not_contact`, `test_a_later_snapshot_clearing_an_opt_out_does_not_clear_do_not_contact_of_a_merge`, `test_an_unreadable_deceased_date_still_blocks_contact` |
| CNS-03 | `test_the_worklist_excludes_deceased_and_opted_out_members` |
| CNS-04 | `test_a_blank_opt_out_is_listed_with_a_note_and_ranks_below_a_recorded_no`, `test_consent_unknown_ranks_below_a_recorded_no` |
| API-01 | `test_an_unknown_member_returns_404`, `test_a_malformed_key_is_refused_before_any_query`, `test_the_member_key_is_never_part_of_the_lookup_url` |
| API-02 | `test_search_filters_by_care_manager_and_pages`, `test_search_requires_a_care_manager` |
| API-03 | `test_the_worklist_ranks_higher_risk_and_more_gaps_first`, `test_the_worklist_limit_is_applied`, `test_the_worklist_of_an_unknown_care_manager_is_empty` |
| API-04 | `test_higher_risk_ranks_above_lower_risk`, `test_weights_come_from_the_caller`, `test_ranking_weights_come_from_the_environment` |
| API-05 | `test_one_tenant_cannot_see_another_tenants_member`, `test_the_same_key_in_two_tenants_stays_separate` |
| API-06 | `test_a_wrong_number_and_a_missing_phone_are_marked_on_the_worklist` |
| API-07 | `test_a_request_without_a_credential_is_refused`, `test_a_wrong_token_is_refused` |
| API-09 | `test_a_body_over_the_size_limit_is_refused_with_413`, `test_a_streamed_body_over_the_size_limit_is_refused_with_413` |
| API-08 | `test_a_missing_member_is_a_problem_document`, `test_a_validation_error_does_not_echo_the_input`, `test_an_unexpected_error_is_a_500_problem_without_detail` |
| ING-11 | `test_a_file_is_read_row_by_row`, `test_a_year_first_date_with_slashes_is_read`, `test_a_date_that_cannot_be_read_unambiguously_is_rejected`, `test_a_bad_key_or_measure_is_rejected_with_its_reason`, `test_a_repeated_row_is_kept_once_and_a_later_date_wins`, `test_a_file_without_the_required_columns_is_refused`, `test_loading_a_file_stores_its_rows_and_counts_each_outcome`, `test_loading_the_same_file_again_changes_nothing`, `test_a_changed_date_replaces_the_old_one`, `test_a_file_with_the_wrong_header_stores_nothing`, `test_loading_the_deadlines_file_reports_each_outcome_and_each_problem`, `test_loading_the_same_deadlines_file_again_changes_nothing`, `test_a_deadlines_file_that_is_not_utf8_is_refused`, `test_every_deadline_example_does_what_it_says`, `test_the_deadlines_endpoint_needs_a_credential` |
| API-11 | `test_todays_20_ranks_an_urgent_gap_above_an_otherwise_equal_member`, `test_todays_20_returns_at_most_the_limit_and_states_the_day_and_the_rule`, `test_the_response_names_the_day_and_the_ranking_version_and_holds_the_limit`, `test_a_limit_above_twenty_is_refused`, `test_todays_20_pins_the_order_of_a_known_set`, `test_one_tenants_deadlines_do_not_apply_to_another`, `test_todays_20_weights_a_closing_gap_and_keeps_every_existing_rule`, `test_a_deadline_never_brings_back_a_deceased_or_opted_out_member`, `test_todays_20_never_includes_a_do_not_contact_record_even_with_an_urgent_deadline`, `test_todays_20_keeps_clinical_risk_ahead_of_a_single_deadline` |
| API-12 | `test_the_thirty_day_line_falls_between_29_and_30_days`, `test_a_gap_at_29_days_is_urgent_and_one_at_30_days_is_not`, `test_a_deadline_for_a_gap_that_is_not_open_counts_for_nothing`, `test_todays_20_ignores_a_deadline_for_a_gap_that_is_not_open`, `test_a_deadline_for_a_closed_gap_changes_nothing`, `test_an_overdue_deadline_adds_nothing_and_is_reported`, `test_each_urgent_gap_adds_the_deadline_weight_to_the_score`, `test_a_zero_weight_leaves_the_score_unchanged`, `test_a_zero_deadline_weight_gives_the_worklist_order`, `test_todays_20_counts_each_urgent_gap`, `test_more_urgent_gaps_never_lower_the_score`, `test_the_window_comes_from_the_caller`, `test_urgent_gaps_are_listed_nearest_first`, `test_a_changed_deadline_date_moves_a_member_out_of_the_urgent_window` |
| API-13 | `test_the_existing_endpoints_answer_exactly_as_before_after_deadlines_load` |
| API-10 | `test_the_openapi_document_has_no_free_form_objects`, `test_every_field_of_every_body_model_has_a_description`, `test_every_operation_has_a_documented_success_body`, `test_every_protected_operation_documents_401_500_and_503`, `test_every_operation_with_input_documents_422`, `test_every_error_response_is_a_problem_document_with_an_example`, `test_every_request_body_has_named_examples_for_success_and_failure`, `test_the_example_in_every_model_schema_validates_against_the_model`, `test_every_member_row_field_documents_its_type_and_an_example`, `test_the_ingest_examples_that_should_pass_are_valid_pages`, `test_the_lookup_examples_that_should_pass_are_valid_requests`, `test_every_problem_example_validates_against_the_problem_model`, `test_every_documented_error_example_matches_the_real_response`, `test_every_named_example_does_what_it_says` |
| OPS-01 | `test_liveness_needs_no_database`, `test_ready_reports_ok_with_a_live_database`, `test_ready_returns_503_when_the_database_stops_answering` |
| OPS-02, OPS-03 | `test_the_status_page_asks_for_basic_credentials`, `test_the_status_page_shows_runs_and_rejects_for_the_tenant`, `test_the_status_page_escapes_every_value`, `test_the_status_page_is_html_with_a_language_and_a_viewport` |
| OPS-04, OPS-06 | Planned for 0.3 |
| OPS-05 | `test_every_response_carries_a_request_id`, `test_an_unsafe_incoming_request_id_is_replaced`, `test_the_request_id_is_on_every_line_and_a_dash_without_one` |
| NFR-01 | Benchmark with a budget: not yet written, see section 8 |
| NFR-02 | `test_logs_carry_no_member_data`, `test_a_validation_error_does_not_echo_the_input` |
| NFR-03 | `test_two_concurrent_ingests_of_the_same_page_leave_one_copy_of_each_row` |
| NFR-04 | `test_unusable_tenant_tokens_fail_start_up`, `test_a_malformed_tenant_token_setting_explains_the_expected_format`, `test_start_fails_when_the_database_is_unreachable` |
| NFR-05 | The coverage gate in CI |
| NFR-06 | Reviewed in the architecture document |
| NFR-07 | `test_upgrade_creates_the_schema_at_the_latest_revision`, `test_upgrading_twice_applies_nothing_the_second_time`, `test_downgrade_removes_everything_the_upgrade_created`, `test_revisions_form_one_linear_history`, `test_models_and_revisions_describe_the_same_schema` |
| NFR-08 | `make test-lowest`: the whole suite with every runtime dependency at its declared lower bound |

## 7. Test data

Test data is built when the tests start. `tests/data.py` builds export rows and pages from
keyword arguments, and `tests/unit/domain/factories.py` builds validated members. No generated
files are stored. All values are synthetic.

## 8. Risks and open points

| Risk | Handling |
| --- | --- |
| NFR-01 has no benchmark yet | A `make bench` target that loads one million rows with `generate_series` and checks the 95th percentile against 200 ms is the next test to add, before 0.2 is released |
| Free CI runners are slower than production | The budget is set with margin and checked as a trend |
| Tests share one database | Each test uses its own tenant id, and migration tests use their own schema |
