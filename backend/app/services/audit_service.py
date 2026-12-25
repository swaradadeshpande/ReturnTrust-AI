"""
audit_service.py
-----------------
Every important action gets an audit log row. Kept intentionally simple (one
table, JSON-encoded metadata) -- enough to demonstrate real auditability
without building a full event-sourcing system. The `actor` is the signed-in
user's email (or "system").
"""

import json

from sqlalchemy import func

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


def _filtered(db, event_type=None, actor=None, case_id=None, search=None):
    q = db.query(AuditLog)
    if event_type:
        q = q.filter(AuditLog.event_type == event_type)
    if actor:
        q = q.filter(AuditLog.actor == actor)
    if case_id:
        q = q.filter(AuditLog.case_id == case_id)
    if search:
        like = f"%{search}%"
        q = q.filter(AuditLog.event_metadata.ilike(like) | AuditLog.actor.ilike(like) | AuditLog.case_id.ilike(like))
    return q


def get_recent_events(db, limit=100, offset=0, event_type=None, actor=None, case_id=None, search=None):
    rows = (
        _filtered(db, event_type, actor, case_id, search)
        .order_by(AuditLog.timestamp.desc(), AuditLog.id.desc())
        .offset(offset)
        .limit(limit)
        .all()
    )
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


def count_events(db, event_type=None, actor=None, case_id=None, search=None):
    return _filtered(db, event_type, actor, case_id, search).count()


def distinct_event_types(db):
    return [t for (t,) in db.query(AuditLog.event_type).distinct().order_by(AuditLog.event_type).all()]


def distinct_actors(db):
    return [a for (a,) in db.query(AuditLog.actor).distinct().order_by(AuditLog.actor).all() if a]
