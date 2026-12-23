"""
audit_service.py
-----------------
Feature Q: every important action gets an audit log row. Kept intentionally
simple (one table, JSON-encoded metadata) -- this is enough to demonstrate
real auditability without building a full event-sourcing system.
"""

import json

from app.models.db_models import AuditLog


def log_event(db, actor, event_type, case_id=None, metadata=None):
    entry = AuditLog(
        actor=actor,
        event_type=event_type,
        case_id=case_id,
        event_metadata=json.dumps(metadata or {}),
    )
    db.add(entry)
    db.commit()
    return entry


def get_recent_events(db, limit=100):
    rows = db.query(AuditLog).order_by(AuditLog.timestamp.desc()).limit(limit).all()
    out = []
    for r in rows:
        out.append({
            "id": r.id,
            "timestamp": r.timestamp.isoformat(),
            "actor": r.actor,
            "event_type": r.event_type,
            "case_id": r.case_id,
            "metadata": json.loads(r.event_metadata) if r.event_metadata else {},
        })
    return out
