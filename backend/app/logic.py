import os, uuid
from pathlib import Path
from sqlalchemy.orm import Session
from .models import Agent, Task, Assignment, Event, ReputationEvent
from .security import generate_keypair, sign, verify

AGENTS = [
    ("sentinel", "Sentinel", "Incident Analyst", ["log_analysis", "incident_detection"], ["read_task", "submit_analysis"]),
    ("intelx", "IntelX", "Threat Researcher", ["threat_research", "indicator_enrichment"], ["read_task", "submit_analysis"]),
    ("veritas", "Veritas", "Security Validator", ["validation", "report_generation"], ["read_task", "submit_analysis", "validate_output"]),
]
KEY_DIR = Path(os.getenv("AGENTMESH_KEY_DIR", str(Path(__file__).resolve().parents[1] / "keys"))).resolve()

def event(db, category, message, severity="info", details=None):
    db.add(Event(category=category, message=message, severity=severity, details=details or {}))
    db.commit()

def seed(db):
    KEY_DIR.mkdir(parents=True, exist_ok=True)
    for aid, name, role, caps, perms in AGENTS:
        agent = db.get(Agent, aid)
        if agent is None:
            private, public = generate_keypair()
            agent = Agent(id=aid, name=name, owner_id=f"owner_{aid}", role=role, capabilities=caps, permissions=perms, public_key=public, reputation=50)
            db.add(agent)
            db.flush()
        key_path = KEY_DIR / f"{aid}.key"
        valid_key = False
        if key_path.exists():
            try:
                challenge = b"agentmesh-key-health-check"
                valid_key = verify(agent.public_key, challenge, sign(key_path.read_text().strip(), challenge))
            except (ValueError, TypeError):
                valid_key = False
        if not valid_key:
            private, public = generate_keypair()
            temp_path = key_path.with_suffix(".key.tmp")
            temp_path.write_text(private)
            os.replace(temp_path, key_path)
            agent.public_key = public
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

def validate_findings(findings):
    return bool(findings) and all(
        isinstance(f, dict) and bool(f.get("indicator")) and bool(f.get("evidence"))
        and f.get("severity") in ("low", "medium", "high") for f in findings
    )

def review_rejection_reason(db, task_id, reviewer_id, target_id):
    task, reviewer, target = db.get(Task, task_id), db.get(Agent, reviewer_id), db.get(Agent, target_id)
    if not task or not reviewer or not target:
        return "Task or agent not found", 404
    if task.status != "completed":
        return "Reviews require a completed task", 409
    if reviewer.id == target.id:
        return "Self-reviews are prohibited", 400
    reviewer_participated = db.query(Assignment).filter_by(task_id=task.id, agent_id=reviewer.id, state="completed").first()
    target_participated = db.query(Assignment).filter_by(task_id=task.id, agent_id=target.id, state="completed").first()
    if not reviewer_participated or not target_participated:
        return "Both agents must have participated in this completed task", 403
    from .models import Review
    if db.query(Review).filter_by(task_id=task.id, reviewer_id=reviewer.id, target_id=target.id).first():
        return "Duplicate review", 409
    return None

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
        db.refresh(task)
        if task.status in ("paused", "cancelled"):
            return task_dict(task, db)
        if a.status != "active":
            task.status = "failed"; db.commit()
            raise ValueError(f"Agent {a.name} is no longer active.")
        key_path = KEY_DIR / f"{a.id}.key"
        if not key_path.exists():
            seed(db)
        challenge = f"{task.id}:{uuid.uuid4()}".encode()
        try:
            signature = sign(key_path.read_text().strip(), challenge)
        except (ValueError, OSError, TypeError):
            seed(db)
            signature = sign(key_path.read_text().strip(), challenge)
        if not verify(a.public_key, challenge, signature):
            task.status = "failed"; db.commit()
            raise ValueError(f"Identity verification failed for {a.name}.")
        event(db, "identity", f"{a.name} identity verified", details={"agent_id": a.id, "task_id": task.id})
        if a.id == "sentinel":
            outputs[a.id] = {"role": a.role, "findings": [{"indicator": "repeated_failed_login", "evidence": "Synthetic log rows show repeated failures followed by a successful login", "severity": "high"}], "confidence": 0.94}
        elif a.id == "intelx":
            outputs[a.id] = {"role": a.role, "findings": [{"indicator": "unusual_source_ip", "evidence": "Synthetic source address differs from the user's baseline", "severity": "medium"}], "recommendations": ["Review source address reputation", "Require credential rotation"], "confidence": 0.88}
        elif a.id == "veritas":
            outputs[a.id] = {"role": a.role, "checks": ["all findings include evidence", "severity values are allowed", "recommendations are non-destructive"], "confidence": 0.96}
        if not db.query(Assignment).filter_by(task_id=task.id, agent_id=a.id).first():
            db.add(Assignment(task_id=task.id, agent_id=a.id, state="completed"))
        else:
            db.query(Assignment).filter_by(task_id=task.id, agent_id=a.id).update({"state": "completed"})
        db.commit()
        event(db, "agent", f"{a.name} completed its contribution", details={"agent_id": a.id, "task_id": task.id})
    db.refresh(task)
    if task.status in ("paused", "cancelled"):
        return task_dict(task, db)
    findings = [f for output in outputs.values() for f in output.get("findings", [])]
    valid = validate_findings(findings)
    valid = valid and "veritas" in outputs and len(outputs["veritas"].get("checks", [])) >= 3
    valid = valid and "intelx" in outputs and bool(outputs["intelx"].get("recommendations"))
    if not valid:
        task.status = "failed"; db.commit()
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
        attempts = [{"reviewer_id": f"fake_reviewer_{i}", "task_id": "missing_task", "target_id": "sentinel"} for i in range(1, 4)]
        results = [review_rejection_reason(db, x["task_id"], x["reviewer_id"], x["target_id"]) for x in attempts]
        rejected = sum(reason is not None for reason, _ in results)
        after = db.get(Agent, "sentinel").reputation
        blocked = rejected == len(attempts) and before == after
        event(db, "security", "Fake review campaign rejected" if blocked else "Fake review defense failed", "warning", {"attack": kind, "attempted_reviews": len(attempts), "rejected": rejected})
        return {"attack": kind, "blocked": blocked, "evidence": f"{rejected}/3 attempts rejected by the same eligibility checks used by the review endpoint; reputation unchanged.", "reputation_before": before, "reputation_after": after}
    if kind == "bad-work":
        malicious = [{"indicator": "made_up", "evidence": "", "severity": "critical"}]
        blocked = not validate_findings(malicious)
        event(db, "security", "Bad agent output rejected by independent validator" if blocked else "Bad output unexpectedly passed", "warning", {"attack": kind, "blocked": blocked})
        return {"attack": kind, "blocked": blocked, "evidence": "Shared validator rejected missing evidence and unsupported severity.", "rejected_output": {"findings": malicious}}
    raise ValueError("Unknown attack type")
