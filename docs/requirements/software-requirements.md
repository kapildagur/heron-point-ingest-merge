# Software requirements specification

| Field | Value |
| --- | --- |
| Document | Software requirements specification |
| Version | 1.5 |
| Status | Approved |
| Owner | ingest-merge contributors |
| Last updated | 2026-12-23 |

## 1. Purpose and scope

This document says what ingest-merge shall do. The service ingests member export pages from the
source API of one or more tenants, merges duplicate members into one golden record per person,
and serves those records to care-management agents. It builds on the research, which records the
stakeholder conversation with the Data Integration Lead of Heron Point Accountable Care Network
and the profile of the synthetic export files.

Releases: 0.2 is the first beta, and 0.3 follows it. A requirement names the first release that
meets it.

## 2. Definitions

| Term | Meaning |
| --- | --- |
| Tenant | One accountable care organisation. Every record belongs to exactly one tenant. |
| Source member | A row from an export page, identified by its source `member_key`. |
| Golden record | The merged, trusted record of one person. It links one or more source members. |
| Snapshot date | The `snapshot_date` of the export page a row came from. |
| Do-not-contact | A golden record state meaning no agent may contact the person. |
| Consent unknown | The export has a blank `outreach_opt_out` for the person. |
| Gap | A quality measure code in `open_gaps`: BCS-E, COL-E or CBP. |
| Formal name | A first name that other first names are short for or spell differently, such as Michael for Mike. |
| Gap deadline | The date by which a gap should be closed, given per member and measure. |
| Urgent gap | An open gap whose deadline is 0 to 29 days after the as-of date. |
| Nickname-equivalent | Two first names are equal, or both belong to the same formal name. Alex belongs to Alexander and to Alejandro, and those two are not equivalent. |

## 3. Users, environment and constraints

Users are outreach agents and care managers, who read records through the API, and
data-platform staff, who watch ingest through the admin view.

| ID | Constraint |
| --- | --- |
| C-01 | The source API returns 25 records per page and allows 5 requests per second. |
| C-02 | Data is synthetic. No real patient, customer or employer data enters the repository. |
| C-03 | In production every field is PHI. Identifiers never appear in URLs or query strings. |
| C-04 | The first beta is built and deployed within 140 minutes. |

| ID | Assumption | Confirmed by |
| --- | --- | --- |
| A-01 | Each export page is a delta or a snapshot of the same panel, so a replay is safe. | Data Integration Lead |
| A-02 | A source never hard-deletes a member. | Data Integration Lead |
| A-03 | The tenant is known from the credential on each request. | Data Integration Lead |
| A-04 | Production size is about 5 million source records per tenant over 60 feeds. | Stated |
| A-05 | A source `member_key` is unique within a tenant. | Data Integration Lead |

## 4. Functional requirements

Priority is M (must), S (should) or C (could).

### 4.1 Ingest (ING)

| ID | Requirement | Pri | Release |
| --- | --- | --- | --- |
| ING-01 | The service shall accept one export page per request and store every row under the tenant. | M | 0.2 |
| ING-02 | Ingesting the same page again shall create no duplicate and shall change no count. | M | 0.2 |
| ING-03 | A row with a missing or malformed `member_key` shall be rejected and recorded. | M | 0.2 |
| ING-04 | A row with a bad field shall be kept, the field set to null and the row flagged. | M | 0.2 |
| ING-05 | `outreach_opt_out` shall become yes for Y, yes, TRUE and 1, no for N, no and 0, else unknown. | M | 0.2 |
| ING-06 | A phone number that is not a ten digit number or is all zeros shall be set to null and flagged. | M | 0.2 |
| ING-07 | A page with an older snapshot date shall never overwrite a value from a newer one. | M | 0.2 |
| ING-08 | Each ingest shall record a run with its page, time and counts of received, inserted, updated, unchanged, flagged and rejected rows. | M | 0.2 |
| ING-09 | Claims shall be stored as events and shall never change a member's open gaps. | S | 0.3 |
| ING-11 | The service shall accept gap deadlines as CSV with the columns `member_key`, `measure` and `close_by`, per tenant. A repeated row shall change nothing, a changed date shall replace the old one, and a row that cannot be read shall be rejected with its reason. A deadline for an unknown member shall be kept and counted. | M | 0.2 |
| ING-10 | The service shall pull pages from the source API within 5 requests per second and honour `Retry-After`. | S | 0.3 |

### 4.2 Merge (MRG)

| ID | Requirement | Pri | Release |
| --- | --- | --- | --- |
| MRG-01 | Two source members shall merge only when last name, birth year and normalised phone are equal and the first names are nickname-equivalent. | M | 0.2 |
| MRG-02 | A weaker match shall be stored as a review candidate and shall not merge. | M | 0.2 |
| MRG-03 | A pair where either member has a deceased date shall be a review candidate and shall not merge. | M | 0.2 |
| MRG-04 | The open gaps of a golden record shall be the union of its members' open gaps. | M | 0.2 |
| MRG-05 | For other fields the value from the newer snapshot shall win, then the more recent `last_contact_at`. A field still in conflict shall be flagged. | M | 0.2 |
| MRG-06 | A golden record shall keep the source `member_key` of every member merged into it. | M | 0.2 |
| MRG-07 | A merge shall be stored as a link, so that it can be split and the record rebuilt. | S | 0.2 |
| MRG-08 | An operator shall be able to split a merge. | S | 0.3 |
| MRG-09 | The service shall read its nickname directory from a data file at start-up, and an empty row or a repeated formal name shall stop the start with the row named. | M | 0.2 |

### 4.3 Consent and suppression (CNS)

| ID | Requirement | Pri | Release |
| --- | --- | --- | --- |
| CNS-01 | A golden record shall be do-not-contact when any of its members has opt-out yes or a deceased date. | M | 0.2 |
| CNS-02 | Do-not-contact shall hold whatever the snapshot date or `last_contact_at` of the member that set it. | M | 0.2 |
| CNS-03 | A do-not-contact record shall never appear in a prioritised list. | M | 0.2 |
| CNS-04 | A record whose consent is unknown shall be marked `consent_unknown` and shall rank below records with a recorded no. | M | 0.2 |

### 4.4 API (API)

| ID | Requirement | Pri | Release |
| --- | --- | --- | --- |
| API-01 | `POST /v1/members/lookup` shall return the golden record for a source `member_key` given in the body. | M | 0.2 |
| API-02 | `GET /v1/members` shall list golden records filtered by `care_manager`, paged. | M | 0.2 |
| API-03 | `GET /v1/care-managers/{care_manager}/worklist` shall return the ranked records for one care manager. | M | 0.2 |
| API-04 | The ranking shall be a function of risk level, gap count, last outcome and contact recency, with weights set in configuration. | M | 0.2 |
| API-05 | Every query shall be limited to the tenant of the caller's credential. | M | 0.2 |
| API-06 | A worklist entry shall say when the phone is null or the last outcome was `wrong_number`. | S | 0.2 |
| API-07 | A request without a valid credential shall be refused with `401`. | M | 0.2 |
| API-08 | Every error response shall be an RFC 9457 problem document that holds no member data. | M | 0.2 |
| API-09 | A request body larger than the configured limit shall be refused with `413` before it is read in full. | M | 0.2 |
| API-11 | `GET /v1/care-managers/{care_manager}/todays-20` shall return at most 20 contactable records of the care manager, with every record that has an urgent gap ahead of every record that has none, and the worklist order inside each group, each entry with its urgent gaps and its group, and the response shall state the as-of date and the ranking version. | M | 0.2 |
| API-12 | A record with an urgent gap shall rank ahead of every record without one, whatever their risk. A deadline for a gap that is not open, and a deadline already passed, shall not put a record in the first group. Setting `INGEST_RANK_DEADLINE_FIRST` to false shall give today's 20 the order of the existing worklist. | M | 0.2 |
| API-13 | The responses of every operation that existed before today's 20 shall not change. | M | 0.2 |
| API-10 | Every operation shall document its request, its success response and every error response it can return, each with a typed schema, a description of each field and an example taken from the shared sample. The named examples shall do what they say. | S | 0.2 |

### 4.5 Operations (OPS)

| ID | Requirement | Pri | Release |
| --- | --- | --- | --- |
| OPS-01 | `GET /health/live` and `GET /health/ready` shall report process and database state. | M | 0.1 |
| OPS-02 | `GET /admin/status` shall show ingest runs, record counts, flag totals by kind, and rejected rows. | M | 0.2 |
| OPS-03 | Rejected rows shall be kept in a dead-letter table with the reason. | S | 0.2 |
| OPS-04 | `GET /metrics` shall expose counters in the Prometheus text format. | C | 0.3 |
| OPS-05 | Every response shall carry an `X-Request-ID`, and every log line of the request shall carry the same id. | S | 0.2 |
| OPS-06 | The status view shall list the members that carry each flag. | S | 0.3 |

## 5. Non-functional requirements

| ID | Requirement | Verified by |
| --- | --- | --- |
| NFR-01 | A lookup shall answer in under 200 ms at the 95th percentile with 1 million source rows loaded. | Benchmark with a budget in CI |
| NFR-02 | Logs and metric labels shall contain no member data. | A test that ingests a page and scans the log output |
| NFR-03 | Two concurrent ingests of the same page shall leave one copy of each row. | Integration test |
| NFR-04 | Settings shall be validated at start-up, and the service shall refuse to start on a bad value. | Unit tests |
| NFR-05 | Line and branch coverage shall be at least 95 percent. | CI gate |
| NFR-06 | The design shall scale to 5 million source records per tenant by queueing page ingest. | Architecture note |
| NFR-07 | Every database revision shall have a downgrade, and the tests shall apply each revision up and down. | Migration tests |
| NFR-08 | The declared lower bound of every runtime dependency shall be a version that the whole test suite passes against. | The lowest-version job in CI |

## 6. Out of scope

An end-user worklist interface, outbound contact, and any real PHI.

## 7. Open issues

| ID | Question | Owner |
| --- | --- | --- |
| OI-01 | Export rows carry no per-record update time. Is the page snapshot date acceptable as the event time? | Data Integration Lead |
| OI-02 | When two merged members have different care managers, which wins? The rule is the more recent contact. | Data Integration Lead |
| OI-03 | Who may clear a do-not-contact flag, and how? | Compliance |
| OI-04 | Who owns the nickname data file used by MRG-01, and how is it extended? | Data Integration Lead |
| OI-05 | Does production use one token per tenant as in ADR-0008, or signed tokens from an identity provider? | Data Integration Lead |
| OI-06 | Does the source API accept a changed-since filter? The incremental pull in the architecture depends on it. | Data Integration Lead |
| OI-07 | Each source assigns its own keys, and the export names no source. With several feeds a source name must join the key, or two feeds may collide. Planned for 0.3. | Data Integration Lead |

## 8. Resolved issues

| ID | Question | Answer |
| --- | --- | --- |
| RI-01 | How is a blank opt-out treated? | Contactable and flagged (ADR-0004). |
| RI-02 | How does a merge resolve fields without a per-record time? | Union of gaps, flagged conflicts (ADR-0005). |
| RI-03 | Where does the first beta run? | Render, with its managed PostgreSQL (ADR-0010). |
