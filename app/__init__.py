from flask import Flask
from flask_sqlalchemy import SQLAlchemy
from flask_jwt_extended import JWTManager
from flask_migrate import Migrate
from flask_smorest import Api

db = SQLAlchemy()
jwt = JWTManager()
migrate = Migrate()

BLOCKLIST = set()


def create_app(config_object=None):
    app = Flask(__name__)

    if config_object is None:
        from app.config import Config
        app.config.from_object(Config)
    else:
        app.config.from_object(config_object)

    db.init_app(app)
    jwt.init_app(app)
    migrate.init_app(app, db)

    @jwt.token_in_blocklist_loader
    def check_if_token_revoked(jwt_header, jwt_payload):
        return jwt_payload["jti"] in BLOCKLIST

    api = Api(app)

    from app.routes.auth import blp as auth_blp
    from app.routes.incidents import blp as incidents_blp

    api.register_blueprint(auth_blp)
    api.register_blueprint(incidents_blp)

    return app
