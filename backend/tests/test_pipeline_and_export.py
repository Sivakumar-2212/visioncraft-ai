import io
import os
import time
import zipfile
from PIL import Image, ImageDraw
from fastapi.testclient import TestClient

os.environ.setdefault("DATABASE_URL", "sqlite:///./test_visioncraft_pipeline.db")

from app.database.session import Base, engine, init_db
from app.main import app


def setup_module():
    Base.metadata.drop_all(bind=engine)
    init_db()


def teardown_module():
    Base.metadata.drop_all(bind=engine)
    engine.dispose()
    if os.path.exists("test_visioncraft_pipeline.db"):
        os.remove("test_visioncraft_pipeline.db")


def _sample_png() -> bytes:
    img = Image.new("RGB", (1024, 640), "#0F172A")
    draw = ImageDraw.Draw(img)
    draw.rectangle([0, 0, 1024, 64], fill="#1E293B")
    draw.rectangle([860, 16, 990, 48], fill="#6366F1")
    draw.rectangle([48, 100, 480, 320], fill="#1E293B", outline="#334155")
    draw.rectangle([520, 100, 976, 320], fill="#1E293B", outline="#334155")
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return buf.getvalue()


def test_full_demo_pipeline_nl_edit_versions_and_export():
    with TestClient(app) as client:
        reg = client.post(
            "/api/auth/register",
            json={
                "email": "e2e@visioncraft.dev",
                "full_name": "E2E Architect",
                "password": "StrongPassword123!",
            },
        )
        assert reg.status_code == 201
        headers = {"Authorization": f"Bearer {reg.json()['access_token']}"}

        # 1. Upload screenshot
        up = client.post(
            "/api/analyze/upload",
            headers=headers,
            files={"file": ("ui.png", _sample_png(), "image/png")},
            data={"name": "E2E Dashboard", "viewport_width": "1024", "viewport_height": "640"},
        )
        assert up.status_code == 200
        project_id = up.json()["project"]["id"]

        # 2. Start multi-agent workflow (Demo Mode when no API key is configured)
        gen = client.post(
            "/api/generate",
            headers=headers,
            json={
                "project_id": project_id,
                "provider": "demo",
                "auto_refine": True,
                "max_iterations": 2,
            },
        )
        assert gen.status_code == 202
        wf_id = gen.json()["id"]

        # Poll workflow until completion
        wf_data = None
        for _ in range(120):
            r = client.get(f"/api/workflows/{wf_id}", headers=headers)
            assert r.status_code == 200
            wf_data = r.json()
            if wf_data["status"] in ("completed", "failed", "cancelled"):
                break
            time.sleep(0.5)

        assert wf_data is not None
        assert wf_data["status"] == "completed"
        assert wf_data["is_demo_mode"] is True

        # Verify visual validation report (Playwright + SSIM + heatmap)
        detail = client.get(f"/api/projects/{project_id}", headers=headers).json()
        assert len(detail["validations"]) >= 1
        rep = detail["validations"][0]
        assert 0.0 <= rep["ssim_score"] <= 1.0
        assert rep["diff_heatmap_url"].startswith("/storage/diffs/")
        assert rep["overlay_image_url"].startswith("/storage/diffs/")

        # 3. Verify generated files & preview HTML
        files_resp = client.get(f"/api/projects/{project_id}/files", headers=headers)
        assert files_resp.status_code == 200
        file_paths = [f["file_path"] for f in files_resp.json()]
        assert "package.json" in file_paths
        assert "src/App.jsx" in file_paths
        assert "src/components/Navbar.jsx" in file_paths

        preview_resp = client.get(f"/api/projects/{project_id}/preview", headers=headers)
        assert preview_resp.status_code == 200
        assert "ReactDOM.createRoot" in preview_resp.text

        # 4. Natural language code edit
        nl = client.post(
            f"/api/projects/{project_id}/refine",
            headers=headers,
            json={"instruction": "Make the navbar smaller", "provider": "demo"},
        )
        assert nl.status_code == 200
        assert nl.json()["version_number"] >= 2
        assert "src/components/Navbar.jsx" in nl.json()["modified_paths"]

        # 5. Version history & restore
        versions = client.get(f"/api/projects/{project_id}/versions", headers=headers)
        assert versions.status_code == 200
        assert len(versions.json()) >= 2

        restore = client.post(
            f"/api/projects/{project_id}/versions/1/restore", headers=headers
        )
        assert restore.status_code == 200

        # 6. Export ZIP
        exp = client.post(f"/api/projects/{project_id}/export", headers=headers)
        assert exp.status_code == 200
        assert exp.headers["content-type"] == "application/zip"
        zf = zipfile.ZipFile(io.BytesIO(exp.content))
        names = zf.namelist()
        assert any(n.endswith("package.json") for n in names)
        assert any(n.endswith("src/App.jsx") for n in names)
