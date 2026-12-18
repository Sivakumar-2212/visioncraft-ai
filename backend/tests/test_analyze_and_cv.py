import io
import os
from PIL import Image, ImageDraw
from fastapi.testclient import TestClient

os.environ.setdefault("DATABASE_URL", "sqlite:///./test_visioncraft_cv.db")

from app.database.session import Base, engine, init_db
from app.main import app


def setup_module():
    Base.metadata.drop_all(bind=engine)
    init_db()


def teardown_module():
    Base.metadata.drop_all(bind=engine)
    engine.dispose()
    if os.path.exists("test_visioncraft_cv.db"):
        os.remove("test_visioncraft_cv.db")


def _make_sample_ui_png() -> bytes:
    img = Image.new("RGB", (800, 600), "#0F172A")
    draw = ImageDraw.Draw(img)
    # Navbar
    draw.rectangle([0, 0, 800, 64], fill="#1E293B")
    # Accent button
    draw.rectangle([650, 16, 770, 48], fill="#6366F1")
    # Two cards
    draw.rectangle([40, 110, 380, 300], fill="#1E293B", outline="#334155")
    draw.rectangle([420, 110, 760, 300], fill="#1E293B", outline="#334155")
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return buf.getvalue()


def test_upload_and_opencv_preprocessing():
    with TestClient(app) as client:
        reg = client.post(
            "/api/auth/register",
            json={
                "email": "cvtester@visioncraft.dev",
                "full_name": "CV Tester",
                "password": "StrongPassword123!",
            },
        )
        token = reg.json()["access_token"]
        headers = {"Authorization": f"Bearer {token}"}

        png_bytes = _make_sample_ui_png()
        resp = client.post(
            "/api/analyze/upload",
            headers=headers,
            files={"file": ("sample_ui.png", png_bytes, "image/png")},
            data={"name": "Sample UI", "viewport_width": "1440", "viewport_height": "900"},
        )
        assert resp.status_code == 200
        body = resp.json()
        assert body["project"]["status"] == "uploaded"
        assert body["asset"]["width"] == 800
        assert body["asset"]["height"] == 600
        assert body["preprocess"]["palette"]["is_dark"] is True
        assert body["preprocess"]["regions_count"] >= 1

        # Reject invalid URL (SSRF)
        bad_url = client.post(
            "/api/analyze/url",
            headers=headers,
            json={"url": "http://127.0.0.1:8000/health"},
        )
        assert bad_url.status_code == 400
