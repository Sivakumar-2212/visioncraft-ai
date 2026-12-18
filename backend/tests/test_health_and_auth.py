import os
from fastapi.testclient import TestClient

os.environ.setdefault("DATABASE_URL", "sqlite:///./test_visioncraft.db")

from app.database.session import Base, engine, init_db
from app.main import app


def setup_module():
    Base.metadata.drop_all(bind=engine)
    init_db()


def teardown_module():
    Base.metadata.drop_all(bind=engine)
    engine.dispose()
    if os.path.exists("test_visioncraft.db"):
        os.remove("test_visioncraft.db")


def test_health():
    with TestClient(app) as client:
        resp = client.get("/health")
        assert resp.status_code == 200
        data = resp.json()
        assert data["status"] == "ok"
        assert data["service"] == "VisionCraft AI"


def test_auth_and_project_crud():
    with TestClient(app) as client:
        reg = client.post(
            "/api/auth/register",
            json={
                "email": "architect@visioncraft.dev",
                "full_name": "Alex Rivera",
                "password": "StrongPassword123!",
            },
        )
        assert reg.status_code == 201
        token = reg.json()["access_token"]
        headers = {"Authorization": f"Bearer {token}"}

        me = client.get("/api/auth/me", headers=headers)
        assert me.status_code == 200
        assert me.json()["email"] == "architect@visioncraft.dev"

        created = client.post(
            "/api/projects",
            headers=headers,
            json={
                "name": "Linear Dashboard Clone",
                "description": "Convert dark SaaS dashboard screenshot",
                "source_type": "upload",
                "viewport_width": 1440,
                "viewport_height": 900,
            },
        )
        assert created.status_code == 201
        project_id = created.json()["id"]

        listed = client.get("/api/projects", headers=headers)
        assert listed.status_code == 200
        assert len(listed.json()) == 1

        # SSRF protection check
        ssrf = client.post(
            "/api/projects",
            headers=headers,
            json={
                "name": "Bad SSRF",
                "source_type": "url",
                "source_url": "http://169.254.169.254/latest/meta-data/",
            },
        )
        assert ssrf.status_code == 400

        deleted = client.delete(f"/api/projects/{project_id}", headers=headers)
        assert deleted.status_code == 200
