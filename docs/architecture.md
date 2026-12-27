# AgentMesh architecture

## Request flow
React dashboard -> FastAPI routes -> SQLAlchemy/SQLite -> capability discovery -> specialist workflow -> shared deterministic validator -> reputation and audit events.

## Agent roles
- Sentinel: extracts suspicious authentication findings from synthetic telemetry.
- IntelX: enriches indicators and proposes non-destructive recommendations.
- Veritas: independently checks evidence presence, allowed severity values, and report structure.

## Identity
Each seeded demo agent receives an Ed25519 keypair. The private key is stored under `AGENTMESH_KEY_DIR` (default: `backend/keys`). On startup, the service checks that the local private key matches the registered public key; missing or invalid key material is regenerated and the public key is updated. This is local key-possession verification, not a network authentication protocol.

## Discovery
The discovery service filters active agents by required capability overlap and required permissions, ranks eligible agents, then selects a set that covers all requested capabilities.

## Trust
Reputation uses a smoothed accepted/failed task count. Only a validated task updates accepted counts. Review creation requires a completed task, both agents' participation, no self-review, and no duplicate reviewer-target-task tuple. The same review eligibility function is called by the API and fake-review simulation.

## Execution controls
Execution is synchronous and checks pause/cancel state between specialist contributions. A paused task can be resumed to pending and then executed again from the beginning. This is a demo control mechanism, not durable job orchestration.

## Deployment
Render Blueprint config mounts persistent storage at `/var/data` for the SQLite database and demo keys. Set `CORS_ORIGINS` to the deployed frontend origin. On Vercel, deploy from the `frontend` root and set `VITE_API_URL` to the backend URL.

## Limitations
Agent responses are deterministic simulations, not independent hosted LLM agents. The project does not yet provide owner authentication, WebSocket streaming, production job queues, database migrations, KMS/HSM integration, or tamper-evident audit storage.
