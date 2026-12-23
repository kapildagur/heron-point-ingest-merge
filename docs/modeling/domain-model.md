# Domain model

| Field | Value |
| --- | --- |
| Document | Domain model |
| Version | 1.3 |
| Status | Approved |
| Owner | ingest-merge contributors |
| Last updated | 2026-12-23 |

## 1. Purpose

This document names the concepts of the domain, the rules that always hold, and the lifecycle of
the one concept that has one. The names here are the names in the code and in the diagrams. It
builds on the use case model.

![Domain model](../diagrams/class-domain.svg)

## 2. Concepts

| Concept | Kind | Meaning |
| --- | --- | --- |
| Tenant | Value object | One accountable care organisation. It scopes every record and every query. |
| Page | Value object | One export page: a snapshot date, rows, and a hash of its content. |
| SourceMember | Entity | One row of an export, identified by tenant and source `member_key`. |
| GoldenRecord | Aggregate root | The merged record of one person. It owns the links to its members. |
| OptOut | Value object | The consent state of a member: yes, no or unknown. |
| NicknameDirectory | Value object | Reference data that says which first names belong to the same formal name. |
| IngestRun | Entity | The record of one page ingest, with its counts, flags and rejected rows. |
| ReviewCandidate | Entity | A pair of members that nearly match and wait for a person. |
| GapDeadline | Entity | The date by which one member's gap on one measure should be closed. |
| ClaimEvent | Entity | A claim received for a member. Planned for 0.3. |
| Matching | Domain service | Decides whether two members are the same person. |
| Merging | Domain service | Builds the fields of a golden record from its members. |
| Ranking | Domain service | Scores a golden record for a worklist. |

## 3. Rules that always hold

| ID | Rule |
| --- | --- |
| DR-01 | A source member belongs to exactly one tenant and to at most one golden record. |
| DR-02 | A golden record has at least one source member once its ingest has finished. |
| DR-03 | A golden record is do-not-contact when any member has opt-out yes or is deceased. |
| DR-04 | An unreadable deceased value counts as deceased. |
| DR-05 | Two members merge only when last name, birth year, phone and first name (DR-11) all agree, and neither is deceased. |
| DR-06 | A phone number is ten digits or absent, and is never used to match when absent. |
| DR-07 | The open gaps of a golden record are the union of the open gaps of its members. |
| DR-08 | A stored member is replaced only by a row with an equal or newer snapshot date. |
| DR-09 | A golden record is consent unknown only when its opt-out is unknown and it is not do-not-contact. |
| DR-10 | A merge is a link. Removing the link and rebuilding restores the separate records. |
| DR-11 | Two first names are nickname-equivalent when they are equal or both belong to the same formal name. A shared nickname does not make two formal names equivalent. |
| DR-12 | A gap is urgent when it is open and its deadline is 0 to 29 days after the as-of date. A record with an urgent gap ranks ahead of every record without one. A deadline for a gap that is not open, or already past, never puts a record in that group. |

## 4. Lifecycle of contactability

A golden record is in one of three states. The state follows from the opt-out and deceased
values of its members and changes when a page changes them.

![Contactability of a golden record](../diagrams/state-contactability.svg)

Do-not-contact is absorbing in 0.2. Only an operator action, planned for 0.3, leaves it.
