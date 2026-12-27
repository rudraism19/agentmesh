# AgentMesh architecture

## Request flow
React dashboard -> FastAPI routes -> SQLAlchemy/SQLite -> agent discovery -> specialist workflow -> deterministic validator -> reputation events and audit events.

## Agent roles
- Sentinel: extracts suspicious authentication findings from synthetic telemetry.
- IntelX: enriches indicators and proposes non-destructive recommendations.
- Veritas: independently checks evidence presence, allowed severity values, and report structure.

## Identity
Each seeded demo agent receives an Ed25519 keypair on first startup. The private key is written to a local ignored `backend/keys/` directory. During a task, the backend signs a fresh task-scoped challenge and verifies it against the registered public key. This is a local demonstration of key possession, not a network authentication protocol.

## Discovery
The discovery service filters active agents by required capability overlap and required permissions, ranks eligible agents, then selects a set that covers all requested capabilities. The demo task requests three distinct specialist capabilities and therefore selects all three seeded agents.

## Trust
Reputation uses a smoothed accepted/failed task count. Only a validated task updates accepted counts. Review creation requires a completed task, both agents' participation, no self-review, and no duplicate reviewer-target-task tuple.

## Limitations
The current workflow is deterministic and synchronous. It does not yet stream agent events over WebSockets, call a hosted LLM, provide owner login, or offer reliable mid-execution pause/resume. The pause/resume/cancel endpoints are state controls, not a production job scheduler. SQLite and local key files are intended for local judging only.
