# OpsPilot architecture

## Product boundary

OpsPilot is a modular monolith: one FastAPI deployment with clear operational and analytics boundaries. The operations UI is the primary user journey. QueryMind remains an advanced governed analytics capability, not the workflow database.

```mermaid
flowchart LR
    U[Operations user] --> UI[React + TypeScript console]
    UI --> API[FastAPI API boundary]
    API --> AUTH[API-key role resolution]
    AUTH --> OPS[Operations domain]
    OPS --> DB[(Operational SQLite store)]
    OPS --> AUDIT[Append-only activity log]
    OPS --> SLA[SLA policy calculator]
    OPS --> TRIAGE[Human-reviewed triage]
    TRIAGE --> GROQ[Groq provider]
    TRIAGE --> RULES[Explainable fallback rules]
    API --> QM[QueryMind governed analytics]
    QM --> RO[(Read-only analytics databases)]
    QM --> RETRIEVAL[Schema retrieval + semantic layer]
```

## Domain invariants

- A ticket must reference a known service.
- A ticket's status can change only through the explicit transition graph in `operations.py`.
- A transition must include the version observed by the client. A stale version receives HTTP 409.
- Every lifecycle mutation writes an activity event in the same database transaction.
- Activity events reject UPDATE and DELETE at the SQLite layer.
- A viewer can inspect operations data but cannot create work, change ownership, comment, transition tickets, or generate triage recommendations.
- Triage recommendations are proposals. They do not mutate a ticket until an analyst/admin explicitly approves them with the ticket's current version.
- Groq is optional for core operations. If it is unavailable, deterministic rules still generate a recommendation and explain the matched signals.

## Request flow: ticket transition

1. The API resolves the caller's role from server-configured credentials.
2. Pydantic validates the requested target state and expected version.
3. The service loads the ticket and checks the transition graph.
4. The update uses a compare-and-swap predicate: `WHERE id = ? AND version = ?`.
5. The ticket version increments and an activity event is appended in the same transaction.
6. Invalid transitions return 422; stale writes return 409.

## Request flow: triage recommendation

1. The service reads the ticket and current service context.
2. Explainable keyword rules identify operational signals such as outage, timeout, degradation, data loss or a minor request.
3. If Groq is configured, it can refine the suggested priority and rationale. Its output is validated against the allowed priority set.
4. Similar tickets from the same category are included as supporting context.
5. The recommendation and evidence are stored as pending.
6. A human accepts or dismisses it. Acceptance updates priority only after a version check; dismissal leaves the ticket unchanged.

## Persistence and scale path

The current operational store is SQLite to keep the demo self-contained and reproducible. It is separate from QueryMind's read-only analytics databases. The intended next persistence milestone is PostgreSQL with SQLAlchemy models and Alembic migrations. Redis and a worker should be introduced only when scheduled SLA reminders, escalations, or asynchronous AI jobs are implemented.

## Reliability and security boundaries

- API-key role assignment is server-side; role is never accepted from request JSON.
- SQL analytics and operational writes use separate data paths.
- Ticket list endpoints are bounded and parameterized.
- State changes are validated by the API, not trusted to frontend controls.
- LLM output is treated as untrusted, schema-checked data and cannot execute actions.
- Request IDs and the existing QueryMind audit/security mechanisms remain available.

## Current limitations

This milestone is a production-minded portfolio implementation, not a deployed enterprise service. It still needs PostgreSQL/Alembic, team-scoped authorization, business-calendar SLA policies, scheduled escalation workers, incident state transitions/timelines, deployment, load tests, backup/restore drills and end-to-end browser verification.
