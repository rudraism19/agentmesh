# AgentMesh

**Trust infrastructure for autonomous AI agents.**

AgentMesh is a hackathon MVP demonstrating capability-based agent discovery, Ed25519 identity verification, three-agent collaboration, evidence validation, task-backed reputation, and executable security attack simulations.

## Features
- Three specialist agents: Sentinel, IntelX, and Veritas
- Capability-based discovery with permission checks
- Ed25519 challenge-response identity verification
- Three-agent synthetic cybersecurity incident workflow
- Independent deterministic evidence validation
- Task-eligible reviews and reputation events
- Impersonation, fake-review, and bad-work attack simulations
- Task pause, resume, cancellation, and audit events
- Offline-first: no paid API key required

## Run locally

### Backend
```bash
cd backend
python -m venv .venv
# Windows: .venv\Scripts\activate
# macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload
```
API docs: http://127.0.0.1:8000/docs

### Frontend
```bash
cd frontend
npm install
npm run dev
```
Open http://localhost:5173.

## Demo workflow
1. Open the dashboard and inspect the three seeded agents.
2. Create and execute the synthetic incident task.
3. Watch capability matching, signed identity checks, agent contributions, and independent validation.
4. Open Attack Lab and run all three attack simulations.
5. Inspect the audit trail and reputation events.

## Security scope
This is a hackathon demonstration, not a production identity provider. Seeded demo private keys are generated locally and excluded from Git. For production, use owner authentication, KMS/HSM-backed keys, durable transactional storage, rate limiting, signed audit checkpoints, and stronger Sybil resistance. A valid signature proves key possession, not that an agent's claims or output are true.

All cybersecurity data is synthetic. No real systems are contacted.

## Stack
React, TypeScript, Vite, Tailwind CSS, FastAPI, SQLAlchemy, SQLite, Pydantic, Ed25519 (cryptography), and WebSockets.
