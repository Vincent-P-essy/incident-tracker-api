from datetime import datetime, timezone
from flask import abort, request
from flask.views import MethodView
from flask_smorest import Blueprint
from flask_jwt_extended import jwt_required, get_jwt_identity
from marshmallow import Schema, fields, validate, EXCLUDE

from app import db
from app.models.incident import Incident, SeverityEnum, StatusEnum
from app.models.user import User
from app.utils.security import roles_required

blp = Blueprint(
    "incidents", __name__, url_prefix="/api/incidents", description="Incident management"
)

VALID_SEVERITIES = [s.value for s in SeverityEnum]
VALID_STATUSES = [s.value for s in StatusEnum]
VALID_CATEGORIES = ["intrusion", "malware", "phishing", "ddos", "other"]


class IncidentSchema(Schema):
    class Meta:
        unknown = EXCLUDE

    id = fields.Int(dump_only=True)
    title = fields.Str(dump_only=True)
    description = fields.Str(dump_only=True, allow_none=True)
    severity = fields.Str(dump_only=True)
    status = fields.Str(dump_only=True)
    category = fields.Str(dump_only=True, allow_none=True)
    reported_by = fields.Int(dump_only=True)
    assigned_to = fields.Int(dump_only=True, allow_none=True)
    created_at = fields.DateTime(dump_only=True)
    updated_at = fields.DateTime(dump_only=True)


class IncidentCreateSchema(Schema):
    title = fields.Str(required=True, validate=validate.Length(min=3, max=200))
    description = fields.Str(load_default=None)
    severity = fields.Str(
        required=True, validate=validate.OneOf(VALID_SEVERITIES)
    )
    status = fields.Str(
        load_default="open", validate=validate.OneOf(VALID_STATUSES)
    )
    category = fields.Str(load_default=None, validate=validate.Length(max=100))
    assigned_to = fields.Int(load_default=None)


class IncidentUpdateSchema(Schema):
    status = fields.Str(validate=validate.OneOf(VALID_STATUSES))
    assigned_to = fields.Int(allow_none=True)
    title = fields.Str(validate=validate.Length(min=3, max=200))
    description = fields.Str(allow_none=True)
    severity = fields.Str(validate=validate.OneOf(VALID_SEVERITIES))
    category = fields.Str(allow_none=True, validate=validate.Length(max=100))


class PaginatedIncidentsSchema(Schema):
    items = fields.List(fields.Dict(), dump_only=True)
    total = fields.Int(dump_only=True)
    page = fields.Int(dump_only=True)
    per_page = fields.Int(dump_only=True)
    pages = fields.Int(dump_only=True)


class StatsSchema(Schema):
    by_severity = fields.Dict(dump_only=True)
    by_status = fields.Dict(dump_only=True)
    total = fields.Int(dump_only=True)


@blp.route("/stats")
class IncidentStats(MethodView):
    @jwt_required()
    @roles_required("admin")
    @blp.response(200, StatsSchema)
    def get(self):
        """Statistiques globales des incidents (admin uniquement)"""
        total = Incident.query.count()

        by_severity = {}
        for sev in SeverityEnum:
            by_severity[sev.value] = Incident.query.filter_by(severity=sev).count()

        by_status = {}
        for st in StatusEnum:
            by_status[st.value] = Incident.query.filter_by(status=st).count()

        return {"total": total, "by_severity": by_severity, "by_status": by_status}


@blp.route("/")
class IncidentList(MethodView):
    @jwt_required()
    @roles_required("analyst", "admin")
    @blp.response(200, PaginatedIncidentsSchema)
    def get(self):
        """Lister les incidents avec filtres et pagination"""
        severity = request.args.get("severity")
        status = request.args.get("status")
        category = request.args.get("category")
        page = request.args.get("page", 1, type=int)
        per_page = request.args.get("per_page", 20, type=int)

        query = Incident.query

        if severity:
            if severity not in VALID_SEVERITIES:
                abort(400, description=f"Invalid severity. Choose from: {VALID_SEVERITIES}")
            query = query.filter_by(severity=SeverityEnum(severity))

        if status:
            if status not in VALID_STATUSES:
                abort(400, description=f"Invalid status. Choose from: {VALID_STATUSES}")
            query = query.filter_by(status=StatusEnum(status))

        if category:
            query = query.filter_by(category=category)

        paginated = query.order_by(Incident.created_at.desc()).paginate(
            page=page, per_page=per_page, error_out=False
        )

        return {
            "items": [i.to_dict() for i in paginated.items],
            "total": paginated.total,
            "page": paginated.page,
            "per_page": paginated.per_page,
            "pages": paginated.pages,
        }

    @jwt_required()
    @roles_required("analyst", "admin")
    @blp.arguments(IncidentCreateSchema)
    @blp.response(201, IncidentSchema)
    def post(self, data):
        """Créer un nouvel incident"""
        user_id = int(get_jwt_identity())

        if data.get("assigned_to"):
            if not User.query.get(data["assigned_to"]):
                abort(400, description="assigned_to user not found")

        incident = Incident(
            title=data["title"],
            description=data.get("description"),
            severity=SeverityEnum(data["severity"]),
            status=StatusEnum(data.get("status", "open")),
            category=data.get("category"),
            reported_by_id=user_id,
            assigned_to_id=data.get("assigned_to"),
        )
        db.session.add(incident)
        db.session.commit()
        return incident.to_dict()


@blp.route("/<int:incident_id>")
class IncidentDetail(MethodView):
    @jwt_required()
    @roles_required("analyst", "admin")
    @blp.response(200, IncidentSchema)
    def get(self, incident_id):
        """Détail d'un incident"""
        incident = Incident.query.get_or_404(incident_id)
        return incident.to_dict()

    @jwt_required()
    @roles_required("analyst", "admin")
    @blp.arguments(IncidentUpdateSchema)
    @blp.response(200, IncidentSchema)
    def patch(self, data, incident_id):
        """Modifier le statut ou l'assignation d'un incident"""
        incident = Incident.query.get_or_404(incident_id)

        if incident.status == StatusEnum.closed:
            abort(400, description="A closed incident cannot be modified")

        if "status" in data:
            incident.status = StatusEnum(data["status"])
        if "assigned_to" in data:
            if data["assigned_to"] is not None and not User.query.get(data["assigned_to"]):
                abort(400, description="assigned_to user not found")
            incident.assigned_to_id = data["assigned_to"]
        if "title" in data:
            incident.title = data["title"]
        if "description" in data:
            incident.description = data["description"]
        if "severity" in data:
            incident.severity = SeverityEnum(data["severity"])
        if "category" in data:
            incident.category = data["category"]

        incident.updated_at = datetime.now(timezone.utc)
        db.session.commit()
        return incident.to_dict()

    @jwt_required()
    @roles_required("admin")
    @blp.response(200)
    def delete(self, incident_id):
        """Supprimer un incident (admin uniquement)"""
        incident = Incident.query.get_or_404(incident_id)
        db.session.delete(incident)
        db.session.commit()
        return {"message": "Incident deleted"}
