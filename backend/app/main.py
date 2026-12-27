from fastapi import FastAPI, Depends, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session
from .database import Base, engine, get_db
from .models import Agent, Task, Assignment, Event, Review, ReputationEvent
from .schemas import TaskCreate, ReviewCreate
from .logic import seed, agent_dict, task_dict, discover, execute_task, run_attack, event
import uuid

Base.metadata.create_all(bind=engine)
app = FastAPI(title="AgentMesh API", version="0.1.0", description="Trust infrastructure for autonomous AI agents")
app.add_middleware(CORSMiddleware, allow_origins=["http://localhost:5173"], allow_credentials=True, allow_methods=["*"], allow_headers=["*"])

@app.on_event("startup")
def startup():
    from .database import SessionLocal
    db = SessionLocal()
    try: seed(db)
    finally: db.close()

@app.get("/health")
def health():
    return {"status": "ok", "service": "agentmesh-api"}

@app.get("/api/agents")
def list_agents(db: Session = Depends(get_db)):
    return [agent_dict(a) for a in db.query(Agent).all()]

@app.get("/api/agents/{agent_id}")
def get_agent(agent_id: str, db: Session = Depends(get_db)):
    a = db.get(Agent, agent_id)
    if not a: raise HTTPException(404, "Agent not found")
    return agent_dict(a)

@app.post("/api/agents/discover")
def discover_agents(payload: dict, db: Session = Depends(get_db)):
    required = payload.get("required_capabilities", [])
    if not required: raise HTTPException(400, "required_capabilities is required")
    return {"required_capabilities": required, "agents": [agent_dict(a) for a in discover(db, required)]}

@app.post("/api/tasks")
def create_task(body: TaskCreate, db: Session = Depends(get_db)):
    t = Task(id=f"task_{uuid.uuid4().hex[:8]}", title=body.title, description=body.description, required_capabilities=body.required_capabilities)
    db.add(t); db.commit(); db.refresh(t)
    event(db, "task", f"Task created: {t.title}", details={"task_id": t.id})
    return task_dict(t, db)

@app.get("/api/tasks")
def list_tasks(db: Session = Depends(get_db)):
    return [task_dict(t, db) for t in db.query(Task).order_by(Task.created_at.desc()).all()]

@app.get("/api/tasks/{task_id}")
def get_task(task_id: str, db: Session = Depends(get_db)):
    t = db.get(Task, task_id)
    if not t: raise HTTPException(404, "Task not found")
    return task_dict(t, db)

@app.post("/api/tasks/{task_id}/execute")
def execute(task_id: str, db: Session = Depends(get_db)):
    t = db.get(Task, task_id)
    if not t: raise HTTPException(404, "Task not found")
    try: return execute_task(db, t)
    except ValueError as e: raise HTTPException(409, str(e))

@app.post("/api/tasks/{task_id}/pause")
def pause(task_id: str, db: Session = Depends(get_db)):
    t = db.get(Task, task_id)
    if not t: raise HTTPException(404, "Task not found")
    if t.status != "running": raise HTTPException(409, "Only running tasks can be paused")
    t.status = "paused"; db.commit(); event(db, "control", "Task paused by operator", details={"task_id": task_id})
    return task_dict(t, db)

@app.post("/api/tasks/{task_id}/resume")
def resume(task_id: str, db: Session = Depends(get_db)):
    t = db.get(Task, task_id)
    if not t: raise HTTPException(404, "Task not found")
    if t.status != "paused": raise HTTPException(409, "Only paused tasks can be resumed")
    t.status = "running"; db.commit(); event(db, "control", "Task resumed by operator", details={"task_id": task_id})
    return task_dict(t, db)

@app.post("/api/tasks/{task_id}/cancel")
def cancel(task_id: str, db: Session = Depends(get_db)):
    t = db.get(Task, task_id)
    if not t: raise HTTPException(404, "Task not found")
    if t.status in ("completed", "cancelled"): raise HTTPException(409, "Task is already terminal")
    t.status = "cancelled"; db.commit(); event(db, "control", "Task cancelled by operator", details={"task_id": task_id})
    return task_dict(t, db)

@app.post("/api/reviews")
def create_review(body: ReviewCreate, db: Session = Depends(get_db)):
    task = db.get(Task, body.task_id)
    reviewer, target = db.get(Agent, body.reviewer_id), db.get(Agent, body.target_id)
    if not task or not reviewer or not target: raise HTTPException(404, "Task or agent not found")
    if task.status != "completed": raise HTTPException(409, "Reviews require a completed task")
    if reviewer.id == target.id: raise HTTPException(400, "Self-reviews are prohibited")
    participated = db.query(Assignment).filter_by(task_id=task.id, agent_id=reviewer.id, state="completed").first()
    target_participated = db.query(Assignment).filter_by(task_id=task.id, agent_id=target.id, state="completed").first()
    if not participated or not target_participated: raise HTTPException(403, "Both agents must have participated in this completed task")
    if db.query(Review).filter_by(task_id=task.id, reviewer_id=reviewer.id, target_id=target.id).first(): raise HTTPException(409, "Duplicate review")
    db.add(Review(task_id=task.id, reviewer_id=reviewer.id, target_id=target.id, rating=body.rating)); db.commit()
    event(db, "review", "Eligible task review recorded", details={"task_id": task.id, "reviewer": reviewer.id, "target": target.id})
    return {"accepted": True, "message": "Verified review recorded"}

@app.get("/api/reputation/leaderboard")
def leaderboard(db: Session = Depends(get_db)):
    return sorted([agent_dict(a) for a in db.query(Agent).all()], key=lambda x: x["reputation"], reverse=True)

@app.get("/api/events")
def events(db: Session = Depends(get_db)):
    rows = db.query(Event).order_by(Event.id.desc()).limit(100).all()
    return [{"id": e.id, "category": e.category, "severity": e.severity, "message": e.message, "details": e.details, "created_at": e.created_at.isoformat()} for e in rows]

@app.get("/api/reputation/events")
def reputation_events(db: Session = Depends(get_db)):
    rows = db.query(ReputationEvent).order_by(ReputationEvent.id.desc()).limit(100).all()
    return [{"id": r.id, "agent_id": r.agent_id, "delta": r.delta, "reason": r.reason} for r in rows]

@app.post("/api/attacks/{kind}")
def attacks(kind: str, db: Session = Depends(get_db)):
    try: return run_attack(db, kind)
    except ValueError as e: raise HTTPException(400, str(e))
