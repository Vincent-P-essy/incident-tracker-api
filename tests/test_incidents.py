import pytest
from tests.conftest import make_incident


class TestListIncidents:
    def test_list_as_analyst(self, client, db, analyst_user, analyst_token):
        make_incident(db, analyst_user.id, "Inc 1")
        make_incident(db, analyst_user.id, "Inc 2")
        resp = client.get(
            "/api/incidents/",
            headers={"Authorization": f"Bearer {analyst_token}"},
        )
        assert resp.status_code == 200
        data = resp.get_json()
        assert "items" in data
        assert data["total"] >= 2

    def test_list_as_admin(self, client, db, admin_user, admin_token):
        make_incident(db, admin_user.id, "Admin inc")
        resp = client.get(
            "/api/incidents/",
            headers={"Authorization": f"Bearer {admin_token}"},
        )
        assert resp.status_code == 200

    def test_list_forbidden_for_viewer(self, client, db, viewer_user, viewer_token):
        resp = client.get(
            "/api/incidents/",
            headers={"Authorization": f"Bearer {viewer_token}"},
        )
        assert resp.status_code == 403

    def test_list_no_token(self, client, db):
        resp = client.get("/api/incidents/")
        assert resp.status_code == 401

    def test_filter_by_severity(self, client, db, analyst_user, analyst_token):
        make_incident(db, analyst_user.id, "High inc", severity="high")
        make_incident(db, analyst_user.id, "Low inc", severity="low")
        resp = client.get(
            "/api/incidents/?severity=high",
            headers={"Authorization": f"Bearer {analyst_token}"},
        )
        assert resp.status_code == 200
        items = resp.get_json()["items"]
        assert all(i["severity"] == "high" for i in items)

    def test_filter_by_status(self, client, db, analyst_user, analyst_token):
        make_incident(db, analyst_user.id, "Open inc", status="open")
        make_incident(db, analyst_user.id, "Resolved inc", status="resolved")
        resp = client.get(
            "/api/incidents/?status=open",
            headers={"Authorization": f"Bearer {analyst_token}"},
        )
        assert resp.status_code == 200
        items = resp.get_json()["items"]
        assert all(i["status"] == "open" for i in items)

    def test_filter_by_category(self, client, db, analyst_user, analyst_token):
        make_incident(db, analyst_user.id, "Malware inc")
        resp = client.get(
            "/api/incidents/?category=malware",
            headers={"Authorization": f"Bearer {analyst_token}"},
        )
        assert resp.status_code == 200
        items = resp.get_json()["items"]
        assert all(i["category"] == "malware" for i in items)

    def test_pagination(self, client, db, analyst_user, analyst_token):
        for i in range(5):
            make_incident(db, analyst_user.id, f"Inc {i}")
        resp = client.get(
            "/api/incidents/?page=1&per_page=3",
            headers={"Authorization": f"Bearer {analyst_token}"},
        )
        assert resp.status_code == 200
        data = resp.get_json()
        assert len(data["items"]) <= 3
        assert data["per_page"] == 3

    def test_filter_invalid_severity(self, client, db, analyst_user, analyst_token):
        resp = client.get(
            "/api/incidents/?severity=extreme",
            headers={"Authorization": f"Bearer {analyst_token}"},
        )
        assert resp.status_code == 400

    def test_filter_invalid_status(self, client, db, analyst_user, analyst_token):
        resp = client.get(
            "/api/incidents/?status=unknown",
            headers={"Authorization": f"Bearer {analyst_token}"},
        )
        assert resp.status_code == 400


class TestCreateIncident:
    def test_create_as_analyst(self, client, db, analyst_user, analyst_token):
        resp = client.post(
            "/api/incidents/",
            json={
                "title": "New incident",
                "severity": "high",
                "description": "Something bad happened",
            },
            headers={"Authorization": f"Bearer {analyst_token}"},
        )
        assert resp.status_code == 201
        data = resp.get_json()
        assert data["title"] == "New incident"
        assert data["severity"] == "high"
        assert data["status"] == "open"

    def test_create_as_admin(self, client, db, admin_user, admin_token):
        resp = client.post(
            "/api/incidents/",
            json={"title": "Admin incident", "severity": "critical"},
            headers={"Authorization": f"Bearer {admin_token}"},
        )
        assert resp.status_code == 201

    def test_create_forbidden_for_viewer(self, client, db, viewer_user, viewer_token):
        resp = client.post(
            "/api/incidents/",
            json={"title": "Viewer incident", "severity": "low"},
            headers={"Authorization": f"Bearer {viewer_token}"},
        )
        assert resp.status_code == 403

    def test_create_missing_title(self, client, db, analyst_user, analyst_token):
        resp = client.post(
            "/api/incidents/",
            json={"severity": "high"},
            headers={"Authorization": f"Bearer {analyst_token}"},
        )
        assert resp.status_code == 422

    def test_create_missing_severity(self, client, db, analyst_user, analyst_token):
        resp = client.post(
            "/api/incidents/",
            json={"title": "No severity"},
            headers={"Authorization": f"Bearer {analyst_token}"},
        )
        assert resp.status_code == 422

    def test_create_invalid_severity(self, client, db, analyst_user, analyst_token):
        resp = client.post(
            "/api/incidents/",
            json={"title": "Bad severity", "severity": "extreme"},
            headers={"Authorization": f"Bearer {analyst_token}"},
        )
        assert resp.status_code == 422

    def test_create_no_token(self, client, db):
        resp = client.post(
            "/api/incidents/",
            json={"title": "No auth", "severity": "low"},
        )
        assert resp.status_code == 401


class TestGetIncident:
    def test_get_existing(self, client, db, analyst_user, analyst_token):
        inc = make_incident(db, analyst_user.id, "Fetchable")
        resp = client.get(
            f"/api/incidents/{inc.id}",
            headers={"Authorization": f"Bearer {analyst_token}"},
        )
        assert resp.status_code == 200
        assert resp.get_json()["id"] == inc.id

    def test_get_not_found(self, client, db, analyst_user, analyst_token):
        resp = client.get(
            "/api/incidents/99999",
            headers={"Authorization": f"Bearer {analyst_token}"},
        )
        assert resp.status_code == 404

    def test_get_forbidden_viewer(self, client, db, viewer_user, viewer_token, analyst_user):
        inc = make_incident(db, analyst_user.id, "Private")
        resp = client.get(
            f"/api/incidents/{inc.id}",
            headers={"Authorization": f"Bearer {viewer_token}"},
        )
        assert resp.status_code == 403

    def test_get_no_token(self, client, db, analyst_user):
        inc = make_incident(db, analyst_user.id, "No auth")
        resp = client.get(f"/api/incidents/{inc.id}")
        assert resp.status_code == 401


class TestUpdateIncident:
    def test_update_status(self, client, db, analyst_user, analyst_token):
        inc = make_incident(db, analyst_user.id, "Updatable", status="open")
        resp = client.patch(
            f"/api/incidents/{inc.id}",
            json={"status": "in_progress"},
            headers={"Authorization": f"Bearer {analyst_token}"},
        )
        assert resp.status_code == 200
        assert resp.get_json()["status"] == "in_progress"

    def test_update_assigned_to(self, client, db, analyst_user, analyst_token, admin_user):
        inc = make_incident(db, analyst_user.id, "Assignable")
        resp = client.patch(
            f"/api/incidents/{inc.id}",
            json={"assigned_to": admin_user.id},
            headers={"Authorization": f"Bearer {analyst_token}"},
        )
        assert resp.status_code == 200
        assert resp.get_json()["assigned_to"] == admin_user.id

    def test_update_closed_incident_forbidden(self, client, db, analyst_user, analyst_token):
        inc = make_incident(db, analyst_user.id, "Closed", status="closed")
        resp = client.patch(
            f"/api/incidents/{inc.id}",
            json={"status": "open"},
            headers={"Authorization": f"Bearer {analyst_token}"},
        )
        assert resp.status_code == 400

    def test_update_forbidden_viewer(self, client, db, analyst_user, viewer_token):
        inc = make_incident(db, analyst_user.id, "No touch")
        resp = client.patch(
            f"/api/incidents/{inc.id}",
            json={"status": "resolved"},
            headers={"Authorization": f"Bearer {viewer_token}"},
        )
        assert resp.status_code == 403

    def test_update_not_found(self, client, db, analyst_user, analyst_token):
        resp = client.patch(
            "/api/incidents/99999",
            json={"status": "resolved"},
            headers={"Authorization": f"Bearer {analyst_token}"},
        )
        assert resp.status_code == 404

    def test_update_no_token(self, client, db, analyst_user):
        inc = make_incident(db, analyst_user.id, "Unauth update")
        resp = client.patch(f"/api/incidents/{inc.id}", json={"status": "resolved"})
        assert resp.status_code == 401


class TestDeleteIncident:
    def test_delete_as_admin(self, client, db, admin_user, admin_token):
        inc = make_incident(db, admin_user.id, "Deletable")
        resp = client.delete(
            f"/api/incidents/{inc.id}",
            headers={"Authorization": f"Bearer {admin_token}"},
        )
        assert resp.status_code == 200
        get_resp = client.get(
            f"/api/incidents/{inc.id}",
            headers={"Authorization": f"Bearer {admin_token}"},
        )
        assert get_resp.status_code == 404

    def test_delete_forbidden_analyst(self, client, db, analyst_user, analyst_token):
        inc = make_incident(db, analyst_user.id, "Protected")
        resp = client.delete(
            f"/api/incidents/{inc.id}",
            headers={"Authorization": f"Bearer {analyst_token}"},
        )
        assert resp.status_code == 403

    def test_delete_forbidden_viewer(self, client, db, analyst_user, viewer_token):
        inc = make_incident(db, analyst_user.id, "Protected viewer")
        resp = client.delete(
            f"/api/incidents/{inc.id}",
            headers={"Authorization": f"Bearer {viewer_token}"},
        )
        assert resp.status_code == 403

    def test_delete_not_found(self, client, db, admin_user, admin_token):
        resp = client.delete(
            "/api/incidents/99999",
            headers={"Authorization": f"Bearer {admin_token}"},
        )
        assert resp.status_code == 404

    def test_delete_no_token(self, client, db, analyst_user):
        inc = make_incident(db, analyst_user.id, "No auth delete")
        resp = client.delete(f"/api/incidents/{inc.id}")
        assert resp.status_code == 401


class TestStats:
    def test_stats_as_admin(self, client, db, admin_user, admin_token):
        make_incident(db, admin_user.id, "S1", severity="high", status="open")
        make_incident(db, admin_user.id, "S2", severity="low", status="closed")
        resp = client.get(
            "/api/incidents/stats",
            headers={"Authorization": f"Bearer {admin_token}"},
        )
        assert resp.status_code == 200
        data = resp.get_json()
        assert "by_severity" in data
        assert "by_status" in data
        assert "total" in data
        assert isinstance(data["total"], int)

    def test_stats_forbidden_analyst(self, client, db, analyst_user, analyst_token):
        resp = client.get(
            "/api/incidents/stats",
            headers={"Authorization": f"Bearer {analyst_token}"},
        )
        assert resp.status_code == 403

    def test_stats_forbidden_viewer(self, client, db, viewer_user, viewer_token):
        resp = client.get(
            "/api/incidents/stats",
            headers={"Authorization": f"Bearer {viewer_token}"},
        )
        assert resp.status_code == 403

    def test_stats_no_token(self, client, db):
        resp = client.get("/api/incidents/stats")
        assert resp.status_code == 401
