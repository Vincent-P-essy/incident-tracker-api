import enum
from datetime import datetime, timezone
from app import db


class RoleEnum(enum.Enum):
    admin = "admin"
    analyst = "analyst"
    viewer = "viewer"


class User(db.Model):
    __tablename__ = "users"

    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password = db.Column(db.String(255), nullable=False)
    role = db.Column(db.Enum(RoleEnum), nullable=False, default=RoleEnum.analyst)
    created_at = db.Column(
        db.DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False,
    )

    reported_incidents = db.relationship(
        "Incident", foreign_keys="Incident.reported_by_id", back_populates="reporter"
    )
    assigned_incidents = db.relationship(
        "Incident", foreign_keys="Incident.assigned_to_id", back_populates="assignee"
    )

    def to_dict(self):
        return {
            "id": self.id,
            "username": self.username,
            "email": self.email,
            "role": self.role.value,
            "created_at": self.created_at.isoformat(),
        }
