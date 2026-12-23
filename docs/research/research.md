# Research

| Field | Value |
| --- | --- |
| Document | Research |
| Version | 1.0 |
| Status | Approved |
| Owner | ingest-merge contributors |
| Last updated | 2026-12-23 |

## 1. Purpose

This document records what exists already for building a service that merges member records from
several sources into one trusted record, and where those approaches fall short for this
service. It builds on nothing else. The requirements specification builds on it.

## 2. Sources and method

| Source | How it was used | Date |
| --- | --- | --- |
| Assignment brief and the stakeholder conversation | Needs, constraints, and the answers on matching, consent and scale | 2026-12-23 |
| Synthetic export files (5 member pages, a claims feed, a field dictionary) | Profiled with a script: counts, codings, duplicates, shared phones, bad values | 2026-12-23 |
| Documentation of FastAPI, SQLAlchemy 2.0, python-json-logger, pydantic-settings, Alembic 1.20 and Render, and the source of asgi-correlation-id | Behaviour of the libraries and the hosting limits | 2026-12-23 |

## 3. Findings from the data

The export has 115 member rows on 5 pages of at most 25, all with the snapshot date
2026-12-15. No two rows share a `member_key`.

| Finding | Count | Consequence |
| --- | --- | --- |
| Pairs that are nickname variants of one person under different keys | 3 | Duplicates are found by name and phone, not by key |
| Phone numbers shared by two to four unrelated people | 25 | A phone number alone must never merge two people |
| `outreach_opt_out` coded as yes, Y, 1 or TRUE (opted out) | 18 | Four codings mean the same state |
| `outreach_opt_out` coded as N, no or 0 | 75 | Three codings mean the same state |
| `outreach_opt_out` blank | 22 | A blank is not an opt-out; the service needs a third state |
| Deceased members who still have open gaps | 3 | They would rank high on a worklist and must be excluded |
| Unusable phone numbers | 5 | The member stays; the number is dropped and flagged |
| Rows whose last outcome is `wrong_number` | 20 | The phone is known to be bad |
| Claims with codes that are not gap measures | 4 | Claims must not close gaps |
| Per-record update time | 0 | The rule "newest event time wins" cannot be applied as stated |

## 4. Approaches considered

### 4.1 Matching

Deterministic rules compare chosen fields exactly or through a nickname table. Probabilistic
matching, in the Fellegi and Sunter family, scores agreement on each field and merges above a
threshold. Probabilistic matching handles typos and missing data better. It also needs labelled
pairs to set weights and gives results that are hard to explain to a compliance reviewer.

The stakeholder said a false merge is worse than a missed duplicate, because it can put one
person's phone or deceased date on another. That favours deterministic rules with a strict
line, plus a review list for near matches.

### 4.2 Idempotent ingest

A request header that carries a unique key per call makes a retry safe, but it needs the sender
to cooperate and a store of keys. The export rows already carry a natural key, and each page has
a snapshot date. An upsert on the natural key, guarded by the snapshot date, makes a replay
change nothing without any help from the sender.

### 4.3 Freshness

A streaming platform gives sub-second freshness and costs an always-on cluster, which the
stakeholder ruled out. A scheduled pull into a relational store gives freshness of minutes. The
source allows 25 records per page and 5 requests per second, so a full pull of 5 million records
takes about 11 hours, and a pull must be incremental.

### 4.4 Store

A relational store gives unique constraints for idempotency, transactions for merges, and
indexes for the 200 ms lookup target. A document store writes more easily and has weaker
constraints. PostgreSQL was chosen.

### 4.5 Hosting

Render's free web service sleeps after 15 minutes without traffic and takes about a minute to
start again. A free Render database expires 30 days after creation and holds 1 GB. Both limits
suit a review window and not production.

## 5. Where existing approaches fall short

No rule in the sources decides what to do when two records disagree and neither carries an
update time. The service takes the newer snapshot, then the more recent contact, takes the union
of gaps, and lists the conflict so a person can see it. This is recorded in ADR-0005 and
open issue OI-01.
