# OpsPilot — Product Direction

## Product decision

Evolve the current QueryMind analytics demo into **OpsPilot**, an AI-assisted service operations command center. The primary user journey is operational work, not typing a natural-language query and receiving SQL.

OpsPilot helps a support / IT operations team manage incoming work, prevent SLA breaches, coordinate incidents, and understand recurring service problems. AI assists with triage and investigation; people remain in control of assignments, status changes, and resolutions.

## The real problem

Support and internal service teams often work across disconnected ticket queues, spreadsheets, chat threads, and dashboards. This creates four costly failure modes:

1. High-priority work is buried in a large backlog.
2. SLA breaches are noticed too late.
3. Incident impact and ownership are unclear.
4. Teams repeatedly investigate the same issue without reusing previous resolutions.

OpsPilot provides one auditable workflow from intake to resolution.

## Primary product workflows

### 1. Operations command center
- Open backlog, unassigned work, SLA-at-risk items, active incidents, and current service health.
- Queue views with search, filters, sorting, pagination, and saved filters.
- Clear urgency and ownership cues rather than a blank AI search box.

### 2. Ticket lifecycle
- Create, view, assign, prioritize, comment on, and resolve tickets.
- Explicit, server-enforced state transitions.
- SLA policy and due-time tracking.
- Assignment and escalation history.
- Optimistic concurrency / version checks to prevent lost updates.

### 3. Incident coordination
- Create an incident and link affected tickets and services.
- Track severity, impact, owner, timeline, mitigation, and resolution.
- Generate a human-reviewed incident summary and suggested next steps.
- Keep a durable event timeline for every important change.

### 4. AI-assisted triage and investigation
- Suggest priority and a short rationale from ticket content using Groq when available, with an explainable deterministic fallback.
- Store recommendation evidence and related-ticket context; require a human accept / dismiss decision before applying priority changes.
- Retrieve similar historical tickets and approved runbooks.
- Draft a response or incident update for a human to review.
- Never silently assign, close, or change priority based only on an LLM response.
- Show evidence, confidence limitations, and an explicit accept / edit / dismiss action.

### 5. Operational intelligence
- SLA compliance, backlog ageing, mean time to resolution, reopen rate, ticket volume, and incident recurrence.
- Trends by service, category, team, and priority.
- Explain metric definitions and data windows.
- Keep the existing governed NL-to-SQL capability as an optional investigation / advanced analytics tool, not the main product experience.

## Core domain model

- Ticket: title, description, requester, category, priority, status, assignee, service, SLA policy, due time, timestamps, version.
- Incident: title, severity, status, impact, commander / owner, start and resolution times.
- Service: name, owner team, criticality, current health.
- Team and Agent: ownership and assignment.
- SlaPolicy: response and resolution targets by priority.
- Comment: human conversation and internal notes.
- ActivityEvent: append-only lifecycle and audit timeline.
- Runbook: approved troubleshooting steps and service context.
- AiRecommendation: suggested classification / similar evidence / generated draft, including model, timestamp, status, and reviewer decision.

## Technical direction

Preserve the working core technologies:
- Python 3.11 + FastAPI for the API and business rules.
- React + TypeScript + Vite for the product UI.
- PostgreSQL as the target transactional database; retain SQLite for fast isolated tests and simple demos where useful.
- Existing Groq integration for optional AI assistance.
- Existing pytest security and API test foundations.
- Docker and GitHub Actions for repeatable builds and CI.

Add only where a real requirement justifies it:
- SQLAlchemy + Alembic for typed persistence and schema migrations.
- Redis + a small background worker for SLA reminders / escalation jobs and AI tasks, once the core synchronous workflow is stable.
- Structured logs, request IDs, health/readiness checks, and metrics for diagnosability.

Do not add Kafka, Kubernetes, or microservices merely to decorate the stack. Start with a modular monolith with clear service boundaries; extract services only when scale or independent deployment requires it.

## Security and reliability requirements

- Authentication and role-based authorization enforced server-side.
- Roles for agent, team lead, and administrator; enforce object and action permissions.
- Validate every state transition and assignment.
- Parameterized database access and transaction boundaries.
- Idempotency for create / retry-sensitive operations.
- Optimistic concurrency to prevent stale writes.
- Pagination and bounded list endpoints.
- Append-only audit events for privileged and lifecycle actions.
- Secrets only through environment / secret management; never commit credentials.
- Human approval for AI recommendations and generated customer-facing content.
- Tests for unauthorized access, invalid transitions, duplicate requests, concurrent updates, SLA boundaries, and failure paths.

## Product UI

Use a polished dark operations-console visual system, but simplify the navigation and focus every screen on a task:

- Overview
- Work queue
- Incidents
- Services
- Reports
- Admin

The landing screen should answer: What needs attention now? The most prominent action is opening or triaging work, not asking an open-ended SQL question. AI recommendations appear contextually inside ticket and incident details.

## Delivery sequence

1. Product shell and domain model: replace the search-first landing page with the operations command center and define ticket / incident / service APIs.
2. Ticket workflow: implement list, filters, details, create, assignment, comments, state transitions, and audit timeline. (Initial workflow slice delivered.)
3. SLA and incidents: compute due times, identify at-risk tickets, escalate deterministically, and link tickets to incidents.
4. AI assistance: add triage suggestions, similar-ticket retrieval, and human-reviewed summaries behind a provider boundary.
5. Operational reports: build clear metrics and explainable definitions.
6. Hardening: migrations, Docker Compose, CI, API contract tests, security tests, load / failure checks, and deployment documentation.

## Definition of done

A reviewer can run the application, sign in with documented demo roles, create a ticket, assign it, change its status through valid transitions, see the SLA clock and activity timeline, create an incident, link related tickets, review an AI triage suggestion, and inspect operational metrics. The core workflow must work without an LLM API key. AI features must degrade gracefully when the provider is unavailable.

The project must be described as a production-minded portfolio implementation until deployment, load, backup / restore, and operational readiness have actually been verified.
