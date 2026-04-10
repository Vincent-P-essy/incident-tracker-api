import pytest
from app import create_app, db as _db
from app.config import TestingConfig
from app.models.user import User, RoleEnum
from app.models.incident import Incident, SeverityEnum, StatusEnum
from app.utils.security import hash_password


@pytest.fixture(scope="session")
def app():
    application = create_app(TestingConfig)
    with application.app_context():
        _db.create_all()
        yield application
        _db.drop_all()


@pytest.fixture(scope="function")
def db(app):
    with app.app_context():
        yield _db
        _db.session.rollback()
        for table in reversed(_db.metadata.sorted_tables):
            _db.session.execute(table.delete())
        _db.session.commit()


@pytest.fixture(scope="function")
def client(app):
    return app.test_client()


def make_user(db, username, email, password, role="analyst"):
    user = User(
        username=username,
        email=email,
        password=hash_password(password),
        role=RoleEnum(role),
    )
    db.session.add(user)
    db.session.commit()
    return user


def login(client, email, password):
    resp = client.post(
        "/api/auth/login",
        json={"email": email, "password": password},
    )
    return resp.get_json()["access_token"]


@pytest.fixture
def admin_user(db):
    return make_user(db, "admin", "admin@test.com", "adminpass1", "admin")


@pytest.fixture
def analyst_user(db):
    return make_user(db, "analyst", "analyst@test.com", "analystpass1", "analyst")


@pytest.fixture
def viewer_user(db):
    return make_user(db, "viewer", "viewer@test.com", "viewerpass1", "viewer")


@pytest.fixture
def admin_token(client, admin_user):
    return login(client, "admin@test.com", "adminpass1")


@pytest.fixture
def analyst_token(client, analyst_user):
    return login(client, "analyst@test.com", "analystpass1")


@pytest.fixture
def viewer_token(client, viewer_user):
    return login(client, "viewer@test.com", "viewerpass1")


def make_incident(db, reporter_id, title="Test incident", severity="high", status="open"):
    incident = Incident(
        title=title,
        description="Test description",
        severity=SeverityEnum(severity),
        status=StatusEnum(status),
        category="malware",
        reported_by_id=reporter_id,
    )
    db.session.add(incident)
    db.session.commit()
    return incident
