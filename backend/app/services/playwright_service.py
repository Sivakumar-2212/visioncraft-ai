import asyncio
import uuid
from pathlib import Path
from typing import Any, Dict

from PIL import Image
from playwright.sync_api import sync_playwright

from app.config import get_settings
from app.utils.ssrf import SSRFError, validate_public_url


class CaptureError(RuntimeError):
    """Raised when Playwright fails to capture a webpage or render."""


def _capture_url_sync(
    url: str, viewport_width: int, viewport_height: int, project_id: str
) -> Dict[str, Any]:
    settings = get_settings()
    validated_url = validate_public_url(url)

    filename = f"{project_id}_{uuid.uuid4().hex[:10]}.png"
    save_path = settings.storage_root / "captures" / filename

    try:
        with sync_playwright() as p:
            browser = p.chromium.launch(headless=True)
            context = browser.new_context(
                viewport={"width": viewport_width, "height": viewport_height},
                accept_downloads=False,
                java_script_enabled=True,
            )
            page = context.new_page()

            def handle_route(route):
                req_url = route.request.url
                if req_url.startswith(("data:", "blob:")):
                    route.continue_()
                    return
                try:
                    validate_public_url(req_url)
                    route.continue_()
                except SSRFError:
                    route.abort()

            page.route("**/*", handle_route)
            page.goto(
                validated_url,
                wait_until="networkidle",
                timeout=settings.PLAYWRIGHT_TIMEOUT_MS,
            )
            page.wait_for_timeout(600)
            page.screenshot(path=str(save_path), full_page=False)
            title = page.title() or validated_url
            browser.close()
    except SSRFError:
        raise
    except Exception as exc:
        raise CaptureError(f"Failed to capture URL: {exc}") from exc

    with Image.open(save_path) as img:
        w, h = img.size

    return {
        "filename": filename,
        "original_filename": f"capture_{viewport_width}x{viewport_height}.png",
        "mime_type": "image/png",
        "file_size": save_path.stat().st_size,
        "width": w,
        "height": h,
        "storage_path": str(save_path),
        "public_url": f"/storage/captures/{filename}",
        "source_url": validated_url,
        "page_title": title,
    }


async def capture_public_url(
    url: str, viewport_width: int, viewport_height: int, project_id: str
) -> Dict[str, Any]:
    return await asyncio.to_thread(
        _capture_url_sync, url, viewport_width, viewport_height, project_id
    )
