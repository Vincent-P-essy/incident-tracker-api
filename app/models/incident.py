import enum
from datetime import datetime, timezone
from app import db


class SeverityEnum(enum.Enum):
    low = "low"
    medium = "medium"
    high = "high"
    critical = "critical"


class StatusEnum(enum.Enum):
    open = "open"
    in_progress = "in_progress"
    resolved = "resolved"
    closed = "closed"


class Incident(db.Model):
    __tablename__ = "incidents"

    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(200), nullable=False)
    description = db.Column(db.Text, nullable=True)
    severity = db.Column(
        db.Enum(SeverityEnum), nullable=False, default=SeverityEnum.medium
    )
    status = db.Column(
        db.Enum(StatusEnum), nullable=False, default=StatusEnum.open
    )
    category = db.Column(db.String(100), nullable=True)
    reported_by_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    assigned_to_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=True)
    created_at = db.Column(
        db.DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False,
    )
    updated_at = db.Column(
        db.DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
        nullable=False,
    )

    reporter = db.relationship(
        "User", foreign_keys=[reported_by_id], back_populates="reported_incidents"
    )
    assignee = db.relationship(
        "User", foreign_keys=[assigned_to_id], back_populates="assigned_incidents"
    )

    def to_dict(self):
        return {
            "id": self.id,
            "title": self.title,
            "description": self.description,
            "severity": self.severity.value,
            "status": self.status.value,
            "category": self.category,
            "reported_by": self.reported_by_id,
            "assigned_to": self.assigned_to_id,
            "created_at": self.created_at.isoformat(),
            "updated_at": self.updated_at.isoformat(),
        }
