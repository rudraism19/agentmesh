# AgentMesh

**Trust infrastructure for autonomous AI agents.**

AgentMesh is a hackathon MVP demonstrating capability-based agent discovery, Ed25519 identity verification, three-agent collaboration, evidence validation, task-backed reputation, and executable security simulations.

## Features
- Three specialist demo agents: Sentinel, IntelX, and Veritas
- Capability discovery with permission checks
- Ed25519 challenge-response identity verification
- Synthetic cybersecurity incident workflow
- Shared evidence validator used by workflow and Attack Lab
- Task-eligible reviews with self-review and duplicate checks
- Reputation events and audit trail
- Impersonation, fake-review, and bad-work simulations
- Local-first demo; no paid API key required

## Run locally

### Backend (Terminal 1)
```bash
cd backend
python -m venv .venv
# Windows PowerShell: .\.venv\Scripts\Activate.ps1
# Windows Command Prompt: .venv\Scripts\activate.bat
# macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload
```

API health: http://127.0.0.1:8000/health  
API docs: http://127.0.0.1:8000/docs

### Frontend (Terminal 2)
```bash
cd frontend
npm install
npm run build
npm run dev
```

Open http://localhost:5173.

## Deployment

### Backend on Render
The included `render.yaml` provisions a persistent disk for SQLite and signing keys. Deploy the repository as a Blueprint. Set `CORS_ORIGINS` to the exact deployed frontend origin, for example `https://your-app.vercel.app` (comma-separated origins are supported).

### Frontend on Vercel
- Import the repository.
- Set the project Root Directory to `frontend`.
- Set Build Command to `npm run build` and Output Directory to `dist`.
- Add environment variable `VITE_API_URL` with the deployed Render API base URL, without a trailing slash.
- Redeploy after setting the variable.

### Verify the deployment
After both services finish deploying:

1. Open `https://<your-render-service>.onrender.com/health`. The API should return JSON with `"status": "ok"` and `"service": "agentmesh-api"`.
2. Open the deployed Vercel URL and confirm the dashboard loads.
3. If API requests fail in the browser, check that `CORS_ORIGINS` contains the exact Vercel origin (including `https://`, with no path or trailing slash), then redeploy the backend.

## Demo workflow
1. Inspect the three seeded agents.
2. Run the synthetic incident workflow.
3. Inspect signed identity checks, specialist contributions, and validation.
4. Run all three Attack Lab simulations.
5. Inspect the audit trail and reputation events.

## Tests
From `backend/`: `pytest -q`  
From `frontend/`: `npm run build`

GitHub Actions runs both checks on pushes and pull requests to `main`.

## Honest scope and limitations
This is a hackathon demonstration, not a production identity provider. Agent outputs are deterministic role simulations, not independent LLM agents. The workflow is synchronous; pause/cancel checks occur between specialist steps, and resuming a paused task requires re-executing it. The demo does not provide owner authentication, distributed job orchestration, key rotation/revocation controls, a KMS/HSM, tamper-evident audit storage, or production Sybil resistance.

A valid signature proves possession of a key, not an agent's truthfulness or competence. All cybersecurity data is synthetic; no real systems are contacted.

## Stack
React, TypeScript, Vite, FastAPI, SQLAlchemy, SQLite, Pydantic, Ed25519 (`cryptography`).
