from flask import abort
from flask.views import MethodView
from flask_smorest import Blueprint
from flask_jwt_extended import (
    create_access_token,
    get_jwt,
    get_jwt_identity,
    jwt_required,
)
from marshmallow import Schema, fields, validate, ValidationError

from app import db, BLOCKLIST
from app.models.user import User, RoleEnum
from app.utils.security import hash_password, check_password

blp = Blueprint("auth", __name__, url_prefix="/api/auth", description="Authentication")


class RegisterSchema(Schema):
    username = fields.Str(required=True, validate=validate.Length(min=3, max=80))
    email = fields.Email(required=True)
    password = fields.Str(required=True, validate=validate.Length(min=8), load_only=True)
    role = fields.Str(
        load_default="analyst",
        validate=validate.OneOf(["admin", "analyst", "viewer"]),
    )


class LoginSchema(Schema):
    email = fields.Email(required=True)
    password = fields.Str(required=True, load_only=True)


class UserSchema(Schema):
    id = fields.Int(dump_only=True)
    username = fields.Str(dump_only=True)
    email = fields.Email(dump_only=True)
    role = fields.Str(dump_only=True)
    created_at = fields.DateTime(dump_only=True)


class TokenSchema(Schema):
    access_token = fields.Str(dump_only=True)
    user = fields.Nested(UserSchema, dump_only=True)


@blp.route("/register")
class Register(MethodView):
    @blp.arguments(RegisterSchema)
    @blp.response(201, UserSchema)
    def post(self, data):
        """Créer un nouveau compte utilisateur"""
        if User.query.filter_by(email=data["email"]).first():
            abort(400, description="Email already registered")
        if User.query.filter_by(username=data["username"]).first():
            abort(400, description="Username already taken")

        user = User(
            username=data["username"],
            email=data["email"],
            password=hash_password(data["password"]),
            role=RoleEnum(data["role"]),
        )
        db.session.add(user)
        db.session.commit()
        return user.to_dict()


@blp.route("/login")
class Login(MethodView):
    @blp.arguments(LoginSchema)
    @blp.response(200, TokenSchema)
    def post(self, data):
        """Obtenir un JWT"""
        user = User.query.filter_by(email=data["email"]).first()
        if not user or not check_password(data["password"], user.password):
            abort(401, description="Invalid credentials")

        token = create_access_token(identity=str(user.id))
        return {"access_token": token, "user": user.to_dict()}


@blp.route("/logout")
class Logout(MethodView):
    @jwt_required()
    @blp.response(200)
    def post(self):
        """Invalider le token JWT courant"""
        jti = get_jwt()["jti"]
        BLOCKLIST.add(jti)
        return {"message": "Successfully logged out"}


@blp.route("/me")
class Me(MethodView):
    @jwt_required()
    @blp.response(200, UserSchema)
    def get(self):
        """Profil de l'utilisateur connecté"""
        user = User.query.get_or_404(int(get_jwt_identity()))
        return user.to_dict()
