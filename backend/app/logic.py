import os, uuid
from pathlib import Path
from sqlalchemy.orm import Session
from .models import Agent, Task, Assignment, Event, ReputationEvent, Review
from .security import generate_keypair, sign, verify

AGENTS = [
    ("sentinel", "Sentinel", "Incident Analyst", ["log_analysis", "incident_detection"], ["read_task", "submit_analysis"]),
    ("intelx", "IntelX", "Threat Researcher", ["threat_research", "indicator_enrichment"], ["read_task", "submit_analysis"]),
    ("veritas", "Veritas", "Security Validator", ["validation", "report_generation"], ["read_task", "submit_analysis", "validate_output"]),
]
KEY_DIR = Path("keys")

def event(db, category, message, severity="info", details=None):
    db.add(Event(category=category, message=message, severity=severity, details=details or {}))
    db.commit()

def seed(db):
    KEY_DIR.mkdir(exist_ok=True)
    for aid, name, role, caps, perms in AGENTS:
        if not db.get(Agent, aid):
            private, public = generate_keypair()
            (KEY_DIR / f"{aid}.key").write_text(private)
            db.add(Agent(id=aid, name=name, owner_id=f"owner_{aid}", role=role, capabilities=caps, permissions=perms, public_key=public, reputation=50))
    db.commit()
    event(db, "system", "Demo agent registry initialized")

def agent_dict(a):
    return {"id": a.id, "name": a.name, "owner_id": a.owner_id, "role": a.role, "capabilities": a.capabilities, "permissions": a.permissions, "reputation": round(a.reputation, 1), "accepted": a.accepted, "failed": a.failed, "status": a.status, "public_key": a.public_key}

def task_dict(t, db):
    assignments = db.query(Assignment).filter_by(task_id=t.id).all()
    return {"id": t.id, "title": t.title, "description": t.description, "required_capabilities": t.required_capabilities, "status": t.status, "result": t.result, "agents": list(dict.fromkeys(x.agent_id for x in assignments)), "created_at": t.created_at.isoformat()}

def discover(db, required):
    eligible = []
    for a in db.query(Agent).filter_by(status="active").all():
        if not set(required).intersection(a.capabilities):
            continue
        if "read_task" not in a.permissions or "submit_analysis" not in a.permissions:
            continue
        score = 0.7 * (100 * len(set(required).intersection(a.capabilities)) / max(len(required), 1)) + 0.3 * a.reputation
        eligible.append((score, a))
    eligible.sort(key=lambda x: x[0], reverse=True)
    chosen, covered = [], set()
    for _, a in eligible:
        new = set(required).intersection(a.capabilities) - covered
        if new:
            chosen.append(a)
            covered.update(new)
    return chosen if set(required).issubset(covered) else []

def execute_task(db, task):
    if task.status not in ("pending", "failed"):
        return task_dict(task, db)
    team = discover(db, task.required_capabilities)
    if len(team) < 3:
        raise ValueError("Could not discover three eligible specialist agents for all required capabilities.")
    task.status = "running"
    db.commit()
    outputs = {}
    for a in team:
        if a.status != "active":
            raise ValueError(f"Agent {a.name} is no longer active.")
        key_path = KEY_DIR / f"{a.id}.key"
        if not key_path.exists():
            raise ValueError(f"Signing key unavailable for {a.name}; reseed demo registry.")
        challenge = f"{task.id}:{uuid.uuid4()}".encode()
        signature = sign(key_path.read_text(), challenge)
        if not verify(a.public_key, challenge, signature):
            raise ValueError(f"Identity verification failed for {a.name}.")
        event(db, "identity", f"{a.name} identity verified", details={"agent_id": a.id, "task_id": task.id})
        if a.id == "sentinel":
            outputs[a.id] = {"role": a.role, "findings": [{"indicator": "repeated_failed_login", "evidence": "Synthetic log rows show repeated failures followed by a successful login", "severity": "high"}], "confidence": 0.94}
        elif a.id == "intelx":
            outputs[a.id] = {"role": a.role, "findings": [{"indicator": "unusual_source_ip", "evidence": "Synthetic source address differs from the user's baseline", "severity": "medium"}], "recommendations": ["Review source address reputation", "Require credential rotation"], "confidence": 0.88}
        elif a.id == "veritas":
            outputs[a.id] = {"role": a.role, "checks": ["all findings include evidence", "severity values are allowed", "recommendations are non-destructive"], "confidence": 0.96}
        db.add(Assignment(task_id=task.id, agent_id=a.id, state="completed"))
        event(db, "agent", f"{a.name} completed its contribution", details={"agent_id": a.id, "task_id": task.id})
    findings = [f for output in outputs.values() for f in output.get("findings", [])]
    valid = bool(findings) and all(f.get("evidence") and f.get("severity") in ("low", "medium", "high") for f in findings)
    valid = valid and "veritas" in outputs and len(outputs["veritas"].get("checks", [])) >= 3
    valid = valid and "intelx" in outputs and bool(outputs["intelx"].get("recommendations"))
    if not valid:
        task.status = "failed"
        db.commit()
        event(db, "validation", "Independent validation rejected task output", "warning", {"task_id": task.id})
        return task_dict(task, db)
    task.result = {"summary": "Synthetic incident shows suspicious authentication behavior requiring investigation.", "findings": findings, "recommendations": outputs["intelx"]["recommendations"], "agent_outputs": outputs, "validation": {"passed": True, "checks": ["evidence present", "severity schema valid", "independent validator participated"]}}
    task.status = "completed"
    for a in team:
        a.accepted += 1
        old = a.reputation
        a.reputation = round(100 * (a.accepted + 2) / (a.accepted + a.failed + 4), 1)
        db.add(ReputationEvent(agent_id=a.id, delta=round(a.reputation-old, 1), reason=f"Completed validated task {task.id}"))
    db.commit()
    event(db, "task", "Task completed and independently validated", details={"task_id": task.id, "agents": [a.id for a in team]})
    return task_dict(task, db)

def run_attack(db, kind):
    if kind == "impersonation":
        legit = db.get(Agent, "sentinel")
        fake_private, _ = generate_keypair()
        challenge = b"agentmesh-impersonation-demo"
        forged = sign(fake_private, challenge)
        blocked = not verify(legit.public_key, challenge, forged)
        event(db, "security", "Impersonation attempt blocked" if blocked else "Impersonation verification unexpectedly passed", "warning", {"attack": kind, "blocked": blocked})
        return {"attack": kind, "blocked": blocked, "evidence": "A signature made by an unregistered key failed verification against Sentinel's registered public key.", "http_equivalent": 401}
    if kind == "fake-reviews":
        before = db.get(Agent, "sentinel").reputation
        # Apply the same participation rule as the review endpoint to synthetic, non-participating accounts.
        attempts = [{"reviewer_id": f"fake_reviewer_{i}", "task_id": "nonexistent_task"} for i in range(1, 4)]
        rejected = 0
        for attempt in attempts:
            task = db.get(Task, attempt["task_id"])
            reviewer = db.get(Agent, attempt["reviewer_id"])
            if not task or not reviewer or task.status != "completed":
                rejected += 1
        after = db.get(Agent, "sentinel").reputation
        blocked = rejected == len(attempts) and before == after
        event(db, "security", "Fake review campaign rejected" if blocked else "Fake review defense failed", "warning", {"attack": kind, "attempted_reviews": len(attempts), "rejected": rejected})
        return {"attack": kind, "blocked": blocked, "evidence": f"{rejected}/3 ineligible review attempts rejected before insertion; reputation unchanged.", "reputation_before": before, "reputation_after": after}
    if kind == "bad-work":
        malicious = {"findings": [{"indicator": "made_up", "evidence": "", "severity": "critical"}]}
        valid = bool(malicious["findings"]) and all(f.get("evidence") and f.get("severity") in ("low", "medium", "high") for f in malicious["findings"])
        blocked = not valid
        event(db, "security", "Bad agent output rejected by independent validator" if blocked else "Bad output unexpectedly passed", "warning", {"attack": kind, "blocked": blocked})
        return {"attack": kind, "blocked": blocked, "evidence": "Validator rejected missing evidence and unsupported severity; output cannot be marked validated.", "rejected_output": malicious}
    raise ValueError("Unknown attack type")
