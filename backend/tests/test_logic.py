from app.logic import validate_findings, discover, seed, review_rejection_reason
from app.database import Base, engine, SessionLocal

def test_finding_validator_rejects_bad_evidence_and_severity():
    assert validate_findings([{"indicator": "x", "evidence": "log evidence", "severity": "high"}])
    assert not validate_findings([{"indicator": "x", "evidence": "", "severity": "critical"}])
    assert not validate_findings([])

def test_seed_recovers_missing_keys(tmp_path, monkeypatch):
    import app.logic as logic
    monkeypatch.setattr(logic, "KEY_DIR", tmp_path)
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        seed(db)
        assert all((tmp_path / f"{aid}.key").exists() for aid in ("sentinel", "intelx", "veritas"))
        (tmp_path / "sentinel.key").unlink()
        seed(db)
        assert (tmp_path / "sentinel.key").exists()
    finally:
        db.close()

def test_discovery_covers_requested_capabilities():
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        seed(db)
        selected = discover(db, ["log_analysis", "threat_research", "validation"])
        assert {a.id for a in selected} == {"sentinel", "intelx", "veritas"}
    finally:
        db.close()
