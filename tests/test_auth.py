import pytest
from tests.conftest import make_user, login


class TestRegister:
    def test_register_success(self, client, db):
        resp = client.post(
            "/api/auth/register",
            json={
                "username": "newuser",
                "email": "new@test.com",
                "password": "password123",
            },
        )
        assert resp.status_code == 201
        data = resp.get_json()
        assert data["username"] == "newuser"
        assert data["email"] == "new@test.com"
        assert data["role"] == "analyst"
        assert "password" not in data

    def test_register_with_role(self, client, db):
        resp = client.post(
            "/api/auth/register",
            json={
                "username": "adminuser",
                "email": "admin2@test.com",
                "password": "password123",
                "role": "admin",
            },
        )
        assert resp.status_code == 201
        assert resp.get_json()["role"] == "admin"

    def test_register_duplicate_email(self, client, db):
        make_user(db, "existing", "dup@test.com", "password123")
        resp = client.post(
            "/api/auth/register",
            json={
                "username": "other",
                "email": "dup@test.com",
                "password": "password123",
            },
        )
        assert resp.status_code == 400

    def test_register_duplicate_username(self, client, db):
        make_user(db, "dupname", "unique@test.com", "password123")
        resp = client.post(
            "/api/auth/register",
            json={
                "username": "dupname",
                "email": "another@test.com",
                "password": "password123",
            },
        )
        assert resp.status_code == 400

    def test_register_password_too_short(self, client, db):
        resp = client.post(
            "/api/auth/register",
            json={
                "username": "shortpwd",
                "email": "short@test.com",
                "password": "abc",
            },
        )
        assert resp.status_code == 422

    def test_register_missing_fields(self, client, db):
        resp = client.post("/api/auth/register", json={"username": "nofields"})
        assert resp.status_code == 422

    def test_register_invalid_email(self, client, db):
        resp = client.post(
            "/api/auth/register",
            json={
                "username": "bademail",
                "email": "not-an-email",
                "password": "password123",
            },
        )
        assert resp.status_code == 422

    def test_register_invalid_role(self, client, db):
        resp = client.post(
            "/api/auth/register",
            json={
                "username": "badrole",
                "email": "badrole@test.com",
                "password": "password123",
                "role": "superadmin",
            },
        )
        assert resp.status_code == 422


class TestLogin:
    def test_login_success(self, client, db):
        make_user(db, "loginuser", "login@test.com", "mypassword")
        resp = client.post(
            "/api/auth/login",
            json={"email": "login@test.com", "password": "mypassword"},
        )
        assert resp.status_code == 200
        data = resp.get_json()
        assert "access_token" in data
        assert "user" in data

    def test_login_wrong_password(self, client, db):
        make_user(db, "loginuser2", "login2@test.com", "correctpass")
        resp = client.post(
            "/api/auth/login",
            json={"email": "login2@test.com", "password": "wrongpass"},
        )
        assert resp.status_code == 401

    def test_login_unknown_email(self, client, db):
        resp = client.post(
            "/api/auth/login",
            json={"email": "ghost@test.com", "password": "whatever"},
        )
        assert resp.status_code == 401

    def test_login_missing_fields(self, client, db):
        resp = client.post("/api/auth/login", json={"email": "missing@test.com"})
        assert resp.status_code == 422


class TestMe:
    def test_me_authenticated(self, client, db, analyst_user, analyst_token):
        resp = client.get(
            "/api/auth/me",
            headers={"Authorization": f"Bearer {analyst_token}"},
        )
        assert resp.status_code == 200
        data = resp.get_json()
        assert data["email"] == "analyst@test.com"
        assert data["role"] == "analyst"

    def test_me_no_token(self, client, db):
        resp = client.get("/api/auth/me")
        assert resp.status_code == 401

    def test_me_invalid_token(self, client, db):
        resp = client.get(
            "/api/auth/me",
            headers={"Authorization": "Bearer invalid.token.here"},
        )
        assert resp.status_code == 422


class TestLogout:
    def test_logout_success(self, client, db, analyst_user, analyst_token):
        resp = client.post(
            "/api/auth/logout",
            headers={"Authorization": f"Bearer {analyst_token}"},
        )
        assert resp.status_code == 200

        me = client.get(
            "/api/auth/me",
            headers={"Authorization": f"Bearer {analyst_token}"},
        )
        assert me.status_code == 401

    def test_logout_no_token(self, client, db):
        resp = client.post("/api/auth/logout")
        assert resp.status_code == 401
