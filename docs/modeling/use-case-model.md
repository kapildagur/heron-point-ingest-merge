# Use case model

| Field | Value |
| --- | --- |
| Document | Use case model |
| Version | 1.2 |
| Status | Approved |
| Owner | ingest-merge contributors |
| Last updated | 2026-12-23 |

## 1. Purpose

This document lists who uses ingest-merge and what each of them does with it. It builds on the
software requirements specification, and the requirement IDs below come from it.

## 2. Actors

| Actor | Description |
| --- | --- |
| Outreach agent | An automated agent that calls the API in the middle of a workflow and needs fast answers |
| Care manager | A person who owns a caseload of members and works from the ranked list |
| Data steward | Data-platform staff who watch ingest and correct data |
| Source system | The upstream system whose export pages are loaded |

![Use cases of ingest-merge](../diagrams/usecase-ingest-merge.svg)

## 3. Use cases

### UC-01 Ingest an export page

| Item | Content |
| --- | --- |
| Primary actor | Source system |
| Preconditions | The caller holds a valid tenant token |
| Trigger | The caller posts one export page |
| Postconditions | Every valid row is stored, linked to a golden record and counted in a run |
| Requirements | ING-01 to ING-08, MRG-01 to MRG-07, CNS-01, CNS-02, API-07, API-09 |

Main flow:

1. The system identifies the tenant from the token.
2. The system checks that the page has a snapshot date and no more than 500 rows.
3. The system checks each row and normalises its fields.
4. The system stores each valid row, unless a newer snapshot of it is stored.
5. The system links each changed row to a golden record and rebuilds the merged fields.
6. The system records the run with its counts, flags and rejected rows.
7. The system returns the counts.

Alternate flows:

* 1a. The token is missing or wrong. The system refuses the request with `401`.
* 2a. The page is malformed or has more than 500 rows. The system refuses it with `422` and the
  reason.
* 2b. The body is larger than the configured limit. The system refuses it with `413` before
  reading it in full.
* 3a. A row has no usable `member_key`. The system rejects the row, keeps the others and records
  the reason.
* 3b. A field is unusable, such as a phone number. The system keeps the row, clears the field and
  flags the row.
* 4a. The page was ingested before. Every row is unchanged, and the run is marked as a replay.
* 5a. A row nearly matches a stored member. The system records a review candidate and does not
  merge.

### UC-02 Look up a member

| Item | Content |
| --- | --- |
| Primary actor | Outreach agent |
| Preconditions | The caller holds a valid tenant token |
| Trigger | The agent posts a source `member_key` |
| Postconditions | None |
| Requirements | API-01, API-05, API-07 |

Main flow:

1. The agent posts the key in the request body.
2. The system finds the golden record that contains that member.
3. The system returns the record with every source key merged into it.

Alternate flows:

* 1a. The key is malformed. The system refuses it with `422` before any query.
* 2a. No member has that key for the tenant. The system returns `404`.

### UC-03 Search a care manager's members

| Item | Content |
| --- | --- |
| Primary actor | Care manager |
| Preconditions | The caller holds a valid tenant token |
| Trigger | The care manager asks for a name |
| Postconditions | None |
| Requirements | API-02, CNS-01 |

Main flow:

1. The care manager sends the care manager name, a limit and an offset.
2. The system returns one page of golden records, with the do-not-contact flag on each.

Alternate flows:

* 1a. The name is missing. The system refuses the request with `422`.

### UC-04 Get a worklist

| Item | Content |
| --- | --- |
| Primary actor | Care manager, outreach agent |
| Preconditions | The caller holds a valid tenant token |
| Trigger | The caller asks for a care manager's worklist |
| Postconditions | None |
| Requirements | API-03, API-04, API-06, CNS-03, CNS-04 |

Main flow:

1. The caller names the care manager and a limit.
2. The system selects the records that may be contacted.
3. The system scores each record from risk, gaps, contact history and phone state.
4. The system returns the highest scores first, each with notes such as `consent_unknown`.

Alternate flows:

* 2a. A record is do-not-contact. The system leaves it out.
* 3a. A record has an unusable phone. The system ranks it lower and notes it.

### UC-08 Get today's 20

| Item | Content |
| --- | --- |
| Primary actor | Care manager, outreach agent |
| Preconditions | The caller holds a valid tenant token |
| Trigger | The caller asks for a care manager's today's 20 |
| Postconditions | None |
| Requirements | API-11, API-12, API-13, CNS-03 |

Main flow:

1. The caller names the care manager, and optionally an as-of date.
2. The system selects the records that may be contacted.
3. The system finds each record's urgent gaps from the loaded deadlines.
4. The system puts records with an urgent gap ahead of the rest and orders each group by the
   worklist score.
5. The system returns the first 20, each with its urgent gaps and group, the as-of date and the
   ranking version.

Alternate flows:

* 2a. A record is do-not-contact. The system leaves it out, whatever its deadlines.
* 3a. A deadline is for a gap that is not open, or is already past. It does not put the record
  in the first group.

### UC-09 Load gap deadlines

| Item | Content |
| --- | --- |
| Primary actor | Data steward |
| Preconditions | The steward holds a valid tenant token |
| Trigger | The steward sends the deadlines file |
| Postconditions | Each readable row is stored |
| Requirements | ING-11 |

Main flow:

1. The steward sends a CSV with the columns `member_key`, `measure` and `close_by`.
2. The system reads each row and stores it, replacing a changed date.
3. The system returns the counts of rows stored, unchanged, rejected and for unknown members.

Alternate flows:

* 1a. The header is wrong. The system refuses the file with `422`.
* 2a. A row has a date that cannot be read. The system rejects the row with its reason and
  keeps the others.

### UC-05 Review ingest status

| Item | Content |
| --- | --- |
| Primary actor | Data steward |
| Preconditions | The steward holds the tenant id and token |
| Trigger | The steward opens the status page |
| Postconditions | None |
| Requirements | OPS-02, OPS-03 |

Main flow:

1. The browser asks for the tenant id and token.
2. The system shows counts, recent runs, flag totals, rejected rows and review candidates.

Alternate flows:

* 1a. The credentials are wrong. The system refuses with `401` and asks again.

### UC-06 Review near matches

| Item | Content |
| --- | --- |
| Primary actor | Data steward |
| Preconditions | Review candidates exist |
| Trigger | The steward opens the list of candidates |
| Postconditions | A candidate is merged or dismissed |
| Requirements | MRG-02 |

Planned for 0.3. The list of candidates is visible in 0.2 through UC-05. Acting on one is not.

### UC-07 Split a merge

| Item | Content |
| --- | --- |
| Primary actor | Data steward |
| Preconditions | A golden record has more than one source member |
| Trigger | The steward names a bad match |
| Postconditions | The members are separate again and each golden record is rebuilt |
| Requirements | MRG-08 |

Planned for 0.3. A merge is stored as a link, so a split needs no data repair.
