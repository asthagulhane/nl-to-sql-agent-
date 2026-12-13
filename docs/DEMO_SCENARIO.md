# OpsPilot demo story: payment latency

## Scenario

A service operations team receives several reports that payment authorization requests intermittently time out. A separate issue reports that checkout totals are inconsistent. The challenge is not merely storing tickets: the team must see the service impact, decide what deserves attention, coordinate an incident, and retain an explainable decision trail.

## Walkthrough

1. Open the Overview page. The priority queue puts P1 work first and shows whether each SLA is on track, at risk or breached.
2. Open ticket OP-1042. Inspect the requester report, service context, owner, SLA clock and activity history.
3. Generate an AI-assisted triage recommendation. Inspect the evidence and related-ticket context. The recommendation remains pending and does not alter the ticket.
4. Approve or dismiss the recommendation. Approval requires the current ticket version; a stale screen receives a conflict instead of overwriting newer work.
5. Create an incident for elevated payment authorization latency and link OP-1042. The incident now provides a shared coordination record.
6. Add an internal comment and move the ticket through a valid state transition. The activity history records the change.
7. Open Reports to inspect status and priority distribution.

## Interview discussion points

- Why is ticket workflow the primary product surface instead of an NL-to-SQL textbox?
- Why are operational writes isolated from the governed, read-only analytics databases?
- How does optimistic concurrency prevent lost updates?
- Why does the state-transition graph live on the server?
- How are audit events made append-only?
- How does the system degrade when Groq is unavailable?
- Why must an LLM recommendation be reviewed before changing priority?
- What changes when SQLite is replaced with PostgreSQL and SLA escalation becomes asynchronous?

## Honest scope statement

The seeded data is synthetic. The SLA clock currently uses a simple priority-based duration rather than business calendars and pause rules. The incident record supports creation and ticket linking; full incident state transitions, runbook execution and live alert integrations are future work.
