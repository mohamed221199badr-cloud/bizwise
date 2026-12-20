import enum
import json
import uuid
from datetime import datetime, timezone

from sqlalchemy import DateTime, String, Text, create_engine, event
from sqlalchemy.orm import DeclarativeBase, Mapped, Session, mapped_column, object_session, sessionmaker
from sqlalchemy.orm.attributes import get_history

from helpers.config import get_settings
from helpers.logging_config import business_id_var, request_id_var, user_id_var


class Base(DeclarativeBase):
    pass


def utcnow():
    return datetime.now(timezone.utc)


class SoftDeleteMixin:
    deleted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True, index=True)
    deleted_by: Mapped[str | None] = mapped_column(String(36), nullable=True)


class EventLog(Base):
    """Append-only event log beside current tables. Kept forever."""
    __tablename__ = "event_log"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    business_id: Mapped[str | None] = mapped_column(String(36), nullable=True, index=True)
    actor_user_id: Mapped[str | None] = mapped_column(String(36), nullable=True, index=True)
    entity_type: Mapped[str] = mapped_column(String(64), index=True)
    entity_id: Mapped[str] = mapped_column(String(36), index=True)
    action: Mapped[str] = mapped_column(String(32), index=True)
    before_values: Mapped[str | None] = mapped_column(Text, nullable=True)
    after_values: Mapped[str | None] = mapped_column(Text, nullable=True)
    request_id: Mapped[str | None] = mapped_column(String(64), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, index=True)


_SECRET_FIELDS = {"password_hash", "google_sub"}


def _snapshot(obj, before=False):
    values = {}
    for column in obj.__table__.columns:
        if column.name in _SECRET_FIELDS:
            continue
        if before:
            history = get_history(obj, column.name)
            value = history.deleted[0] if history.deleted else getattr(obj, column.name)
        else:
            value = getattr(obj, column.name)
        if isinstance(value, enum.Enum):
            value = value.value
        elif isinstance(value, datetime):
            value = value.isoformat()
        values[column.name] = value
    return json.dumps(values, ensure_ascii=False, default=str)


def _business_id_of(obj):
    if obj.__class__.__name__ == "Business":
        return obj.id
    return getattr(obj, "business_id", None) or business_id_var.get() or None


def _record(session, obj, action):
    session.add(EventLog(
        business_id=_business_id_of(obj),
        actor_user_id=user_id_var.get() or None,
        entity_type=obj.__class__.__name__,
        entity_id=str(getattr(obj, "id", "")),
        action=action,
        before_values=_snapshot(obj, before=True) if action != "created" else None,
        after_values=_snapshot(obj) if action != "deleted" else None,
        request_id=request_id_var.get() or None,
    ))


@event.listens_for(Session, "before_flush")
def _capture_events(session, flush_context, instances):
    """Automatic capture: no write path can forget an event."""
    for obj in list(session.new):
        if not isinstance(obj, EventLog):
            _record(session, obj, "created")
    for obj in list(session.dirty):
        if isinstance(obj, EventLog) or not session.is_modified(obj, include_collections=False):
            continue
        deleted_history = get_history(obj, "deleted_at") if hasattr(obj, "deleted_at") else None
        if deleted_history and deleted_history.has_changes():
            action = "soft_deleted" if obj.deleted_at else "restored"
        else:
            action = "updated"
        _record(session, obj, action)
    for obj in list(session.deleted):
        if not isinstance(obj, EventLog):
            _record(session, obj, "deleted")


settings = get_settings()
connect_args = {"check_same_thread": False} if settings.DATABASE_URL.startswith("sqlite") else {}
engine = create_engine(settings.DATABASE_URL, pool_pre_ping=True, connect_args=connect_args)
SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
