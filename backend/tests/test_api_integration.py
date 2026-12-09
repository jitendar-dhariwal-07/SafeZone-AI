from fastapi.testclient import TestClient
from app.main import app


def _get_token(client: TestClient, username: str, password: str) -> str:
    res = client.post("/api/auth/login", json={"username": username, "password": password})
    assert res.status_code == 200
    return res.json()["access_token"]


def test_auth_rbac_and_crud_endpoints():
    with TestClient(app) as client:
        # Unauthenticated admin action blocked
        res = client.post("/api/cameras", json={"name": "Gate Cam", "source_type": "demo", "source_uri": "demo://gate"})
        assert res.status_code == 401

        # Viewer cannot perform admin mutations
        viewer_token = _get_token(client, "viewer", "safezone-viewer")
        res_viewer = client.post(
            "/api/cameras",
            json={"name": "Gate Cam", "source_type": "demo", "source_uri": "demo://gate"},
            headers={"Authorization": f"Bearer {viewer_token}"},
        )
        assert res_viewer.status_code == 403

        # Admin can create camera, create zone, update settings, and delete
        admin_token = _get_token(client, "admin", "safezone-admin")
        headers = {"Authorization": f"Bearer {admin_token}"}

        cam_res = client.post(
            "/api/cameras",
            json={"name": "Test Bay Cam", "source_type": "demo", "source_uri": "demo://test-bay", "location": "Bay 3"},
            headers=headers,
        )
        assert cam_res.status_code == 201
        cam_id = cam_res.json()["id"]

        zone_res = client.post(
            "/api/zones",
            json={
                "camera_id": cam_id,
                "name": "Test Hazard Zone",
                "severity": "HIGH",
                "is_restricted": True,
                "is_hazardous": True,
                "required_ppe": ["helmet", "vest"],
                "polygon": [[0.1, 0.1], [0.5, 0.1], [0.5, 0.5], [0.1, 0.5]],
            },
            headers=headers,
        )
        assert zone_res.status_code == 201
        zone_id = zone_res.json()["id"]

        # Update zone
        upd_zone = client.put(f"/api/zones/{zone_id}", json={"severity": "MEDIUM"}, headers=headers)
        assert upd_zone.status_code == 200
        assert upd_zone.json()["severity"] == "MEDIUM"

        # Invalid video upload rejected
        bad_upload = client.post(
            "/api/cameras/upload",
            data={"name": "Bad File", "location": "Test"},
            files={"file": ("malware.exe", b"not-a-video", "application/octet-stream")},
            headers=headers,
        )
        assert bad_upload.status_code == 400

        # Monitoring snapshot & start/stop
        snap = client.get(f"/api/monitoring/snapshot/{cam_id}")
        assert snap.status_code == 200
        assert snap.headers["content-type"] == "image/jpeg"

        start_res = client.post("/api/monitoring/start", json={"camera_id": cam_id})
        assert start_res.status_code == 200
        status_res = client.get("/api/monitoring/status")
        assert status_res.status_code == 200
        stop_res = client.post("/api/monitoring/stop", json={"camera_id": cam_id})
        assert stop_res.status_code == 200

        # Analytics & Settings
        assert client.get("/api/analytics/overview").status_code == 200
        assert client.get("/api/analytics/trends").status_code == 200
        assert client.get("/api/analytics/violations").status_code == 200
        assert client.get("/api/incidents").status_code == 200
        assert client.get("/api/incidents/export/csv").status_code == 401
        assert client.get(
            "/api/incidents/export/csv",
            headers=headers,
        ).status_code == 200

        s_res = client.put("/api/settings", json={"frame_skip": 3}, headers=headers)
        assert s_res.status_code == 200
        assert s_res.json()["frame_skip"] == 3

        # Cleanup
        assert client.delete(f"/api/zones/{zone_id}", headers=headers).status_code == 204
        assert client.delete(f"/api/cameras/{cam_id}", headers=headers).status_code == 204


def test_websocket_live_connection():
    with TestClient(app) as client:
        with client.websocket_connect("/ws/live") as ws:
            hello = ws.receive_json()
            assert hello["type"] == "connected"
            ws.send_text("ping")
            pong = ws.receive_json()
            assert pong["type"] == "pong"
