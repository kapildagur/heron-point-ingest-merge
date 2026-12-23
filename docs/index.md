# ingest-merge

A service that ingests member exports into PostgreSQL, merges them into one record per member and
serves that record over an API.

## Documents

| Order | Document | Status |
| --- | --- | --- |
| 1 | [Research](research/research.md) | Approved |
| 2 | [Software requirements](requirements/software-requirements.md) | Approved |
| 3 | [Use case model](modeling/use-case-model.md) | Approved |
| 4 | [Domain model](modeling/domain-model.md) | Approved |
| 5 | [Software architecture](architecture/software-architecture.md) | Approved |
| 6 | [Architecture decisions](adr/index.md) | Accepted |
| 7 | [Detailed design](design/detailed-design.md) | Approved |
| 8 | [Test plan](testing/test-plan.md) | Approved |
| 9 | [Development guide](development/development-guide.md) | Approved |

## Diagrams

| Diagram | UML type | Used in |
| --- | --- | --- |
| `usecase-ingest-merge` | Use case | Use case model |
| `class-domain` | Class (conceptual) | Domain model |
| `state-contactability` | State machine | Domain model |
| `component-context` | Component (system context) | Software architecture |
| `component-system` | Component | Software architecture |
| `deployment-render` | Deployment | Software architecture |
| `sequence-ingest-page` | Sequence | Software architecture |
| `sequence-worklist` | Sequence | Software architecture |
| `activity-link-member` | Activity | Software architecture |
| `class-design` | Class (design) | Detailed design |
| `package-dependencies` | Package | Detailed design |
| `er-database` | Entity relationship | Detailed design |
