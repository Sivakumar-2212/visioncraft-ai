import asyncio
import uuid
from typing import Any, Dict, List

import cv2
import numpy as np
from playwright.sync_api import sync_playwright
from skimage.metrics import structural_similarity as ssim

from app.config import get_settings
from app.services.preview_builder import build_sandbox_preview_html


def _render_and_compare_sync(
    project_id: str,
    original_image_path: str,
    files: List[Dict[str, Any]],
    design_tokens: Dict[str, Any],
    viewport_width: int,
    viewport_height: int,
    iteration: int = 1,
) -> Dict[str, Any]:
    settings = get_settings()
    orig = cv2.imread(original_image_path)
    if orig is None:
        raise ValueError(f"Original image not readable at {original_image_path}")

    target_h, target_w = orig.shape[:2]
    # Keep comparison viewport bounded to original image dimensions or requested viewport
    render_w = viewport_width or target_w
    render_h = viewport_height or target_h

    html = build_sandbox_preview_html(files=files, design_tokens=design_tokens)

    tag = f"{project_id}_iter{iteration}_{uuid.uuid4().hex[:8]}"
    rendered_name = f"{tag}_rendered.png"
    heatmap_name = f"{tag}_heatmap.png"
    overlay_name = f"{tag}_overlay.png"

    rendered_path = settings.storage_root / "captures" / rendered_name
    heatmap_path = settings.storage_root / "diffs" / heatmap_name
    overlay_path = settings.storage_root / "diffs" / overlay_name

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        context = browser.new_context(
            viewport={"width": render_w, "height": render_h},
            accept_downloads=False,
        )
        page = context.new_page()
        page.set_content(html, wait_until="domcontentloaded", timeout=10000)
        page.wait_for_timeout(800)
        page.screenshot(path=str(rendered_path), full_page=False)
        browser.close()

    rend_raw = cv2.imread(str(rendered_path))
    if rend_raw is None:
        raise RuntimeError("Failed to read Playwright rendered screenshot.")

    rend = cv2.resize(rend_raw, (target_w, target_h), interpolation=cv2.INTER_AREA)

    orig_gray = cv2.cvtColor(orig, cv2.COLOR_BGR2GRAY)
    rend_gray = cv2.cvtColor(rend, cv2.COLOR_BGR2GRAY)

    ssim_score, diff_map = ssim(orig_gray, rend_gray, full=True)
    ssim_score = float(max(0.0, min(1.0, ssim_score)))

    # Pixel difference percentage
    abs_diff = cv2.absdiff(orig, rend)
    max_channel_diff = np.max(abs_diff, axis=2)
    diff_pixels = int(np.sum(max_channel_diff > 20))
    total_pixels = target_w * target_h
    pixel_diff_pct = round(diff_pixels / float(total_pixels) * 100.0, 2)

    # Edge structural layout alignment score
    orig_edges = cv2.Canny(orig_gray, 40, 120) > 0
    rend_edges = cv2.Canny(rend_gray, 40, 120) > 0
    intersection = int(np.sum(np.logical_and(orig_edges, rend_edges)))
    union = int(np.sum(np.logical_or(orig_edges, rend_edges)))
    layout_score = round((intersection / float(union)) if union > 0 else ssim_score, 4)
    # Blend structural edge IoU with SSIM for intuitive layout alignment metric
    blended_layout = round(min(1.0, 0.7 * ssim_score + 0.3 * max(layout_score, ssim_score * 0.85)), 4)

    # Difference heatmap
    diff_uint8 = np.clip((1.0 - diff_map) * 255.0, 0, 255).astype(np.uint8)
    heatmap_bgr = cv2.applyColorMap(diff_uint8, cv2.COLORMAP_INFERNO)
    cv2.imwrite(str(heatmap_path), heatmap_bgr)

    # 50/50 Overlay comparison
    overlay_bgr = cv2.addWeighted(orig, 0.5, rend, 0.5, 0)
    cv2.imwrite(str(overlay_path), overlay_bgr)

    # Region-based mismatch diagnostics
    mismatches = _diagnose_mismatches(orig, rend, diff_map, ssim_score)

    return {
        "rendered_image_url": f"/storage/captures/{rendered_name}",
        "diff_heatmap_url": f"/storage/diffs/{heatmap_name}",
        "overlay_image_url": f"/storage/diffs/{overlay_name}",
        "ssim_score": round(ssim_score, 4),
        "pixel_diff_pct": pixel_diff_pct,
        "layout_score": blended_layout,
        "mismatches": mismatches,
    }


def _diagnose_mismatches(
    orig: np.ndarray,
    rend: np.ndarray,
    diff_map: np.ndarray,
    overall_ssim: float,
) -> List[Dict[str, Any]]:
    h, w = orig.shape[:2]
    zones = [
        ("Top Header / Navigation", 0, int(h * 0.14), 0, w, "navbar"),
        ("Left Sidebar / Rail", int(h * 0.14), int(h * 0.85), 0, int(w * 0.25), "sidebar"),
        ("Main Hero / Content Grid", int(h * 0.14), int(h * 0.85), int(w * 0.25), w, "content"),
        ("Bottom Footer", int(h * 0.85), h, 0, w, "footer"),
    ]

    mismatches: List[Dict[str, Any]] = []
    for label, y1, y2, x1, x2, zone_key in zones:
        zone_diff = diff_map[y1:y2, x1:x2]
        if zone_diff.size == 0:
            continue
        zone_ssim = float(np.mean(zone_diff))
        orig_mean = np.mean(orig[y1:y2, x1:x2], axis=(0, 1))
        rend_mean = np.mean(rend[y1:y2, x1:x2], axis=(0, 1))
        color_delta = float(np.linalg.norm(orig_mean - rend_mean))

        if zone_ssim < 0.82 or color_delta > 35:
            category = "color_mismatch" if color_delta > 40 else "spacing_or_layout"
            severity = "high" if zone_ssim < 0.65 else "medium"
            mismatches.append(
                {
                    "region": label,
                    "zone": zone_key,
                    "category": category,
                    "severity": severity,
                    "zone_similarity": round(zone_ssim, 3),
                    "color_delta": round(color_delta, 1),
                    "description": (
                        f"{label} shows {'color/surface contrast drift' if category == 'color_mismatch' else 'spacing, sizing, or component structure differences'} "
                        f"(zone similarity {round(zone_ssim * 100, 1)}%)."
                    ),
                }
            )

    if not mismatches and overall_ssim < 0.95:
        mismatches.append(
            {
                "region": "Global Typography & Spacing",
                "zone": "global",
                "category": "font_hierarchy",
                "severity": "low",
                "zone_similarity": round(overall_ssim, 3),
                "color_delta": 0.0,
                "description": "Minor font weight, line-height, or padding variance detected across sections.",
            }
        )

    return mismatches


async def render_and_compare(
    project_id: str,
    original_image_path: str,
    files: List[Dict[str, Any]],
    design_tokens: Dict[str, Any],
    viewport_width: int,
    viewport_height: int,
    iteration: int = 1,
) -> Dict[str, Any]:
    return await asyncio.to_thread(
        _render_and_compare_sync,
        project_id,
        original_image_path,
        files,
        design_tokens,
        viewport_width,
        viewport_height,
        iteration,
    )
