import io
import uuid
from functools import lru_cache
from pathlib import Path
from typing import Any, Dict, List, Tuple

import cv2
import numpy as np
from PIL import Image

from app.config import get_settings

ALLOWED_MIME_TYPES = {
    "image/png": "png",
    "image/jpeg": "jpg",
    "image/jpg": "jpg",
}


class ImageValidationError(ValueError):
    """Raised when an uploaded image fails validation."""


@lru_cache(maxsize=1)
def _get_ocr_engine():
    try:
        from rapidocr import RapidOCR
        return RapidOCR()
    except Exception:
        return None


def validate_and_save_upload(
    file_bytes: bytes,
    original_filename: str,
    content_type: str,
    project_id: str,
) -> Dict[str, Any]:
    settings = get_settings()
    max_bytes = settings.MAX_UPLOAD_SIZE_MB * 1024 * 1024

    if not file_bytes:
        raise ImageValidationError("Uploaded file is empty.")
    if len(file_bytes) > max_bytes:
        raise ImageValidationError(
            f"File exceeds maximum allowed size of {settings.MAX_UPLOAD_SIZE_MB} MB."
        )

    mime = (content_type or "").lower().strip()
    if mime not in ALLOWED_MIME_TYPES:
        # Infer from PIL if browser sent generic octet-stream
        mime = "image/png"

    try:
        with Image.open(io.BytesIO(file_bytes)) as img:
            img.verify()
        with Image.open(io.BytesIO(file_bytes)) as img:
            fmt = (img.format or "").upper()
            if fmt not in ("PNG", "JPEG", "JPG"):
                raise ImageValidationError(
                    "Only PNG, JPG, and JPEG images are supported."
                )
            rgb_img = img.convert("RGB")
            width, height = rgb_img.size
            ext = "png" if fmt == "PNG" else "jpg"
            out_mime = "image/png" if ext == "png" else "image/jpeg"

            filename = f"{project_id}_{uuid.uuid4().hex[:10]}.{ext}"
            save_path = settings.storage_root / "uploads" / filename
            rgb_img.save(save_path, format="PNG" if ext == "png" else "JPEG", quality=95)
    except ImageValidationError:
        raise
    except Exception as exc:
        raise ImageValidationError("Invalid or corrupted image file.") from exc

    return {
        "filename": filename,
        "original_filename": Path(original_filename or f"screenshot.{ext}").name,
        "mime_type": out_mime,
        "file_size": save_path.stat().st_size,
        "width": width,
        "height": height,
        "storage_path": str(save_path),
        "public_url": f"/storage/uploads/{filename}",
    }


def preprocess_and_analyze_cv(
    image_path: str, project_id: str, max_width: int = 1600
) -> Dict[str, Any]:
    """Resize if needed, detect major layout contours with OpenCV, and extract color palette."""
    settings = get_settings()
    src = cv2.imread(image_path)
    if src is None:
        raise ImageValidationError(f"Could not read image at {image_path}")

    orig_h, orig_w = src.shape[:2]
    if orig_w > max_width:
        scale = max_width / float(orig_w)
        new_w = max_width
        new_h = max(1, int(orig_h * scale))
        resized = cv2.resize(src, (new_w, new_h), interpolation=cv2.INTER_AREA)
    else:
        resized = src.copy()
        new_w, new_h = orig_w, orig_h

    prep_name = f"{project_id}_{uuid.uuid4().hex[:8]}_prep.png"
    prep_path = settings.storage_root / "preprocessed" / prep_name
    cv2.imwrite(str(prep_path), resized)

    # Extract dominant palette via k-means clustering on downsampled pixels
    palette = _extract_palette(resized)

    # Detect major visual regions via adaptive edges + contour bounding boxes
    regions = _detect_visual_regions(resized, new_w, new_h)

    return {
        "preprocessed_path": str(prep_path),
        "preprocessed_url": f"/storage/preprocessed/{prep_name}",
        "width": new_w,
        "height": new_h,
        "original_width": orig_w,
        "original_height": orig_h,
        "palette": palette,
        "regions": regions,
    }


def _rgb_to_hex(rgb: Tuple[int, int, int]) -> str:
    return "#{:02X}{:02X}{:02X}".format(int(rgb[0]), int(rgb[1]), int(rgb[2]))


def _extract_palette(bgr_img: np.ndarray, k: int = 6) -> Dict[str, Any]:
    small = cv2.resize(bgr_img, (160, 90), interpolation=cv2.INTER_AREA)
    rgb = cv2.cvtColor(small, cv2.COLOR_BGR2RGB)
    pixels = rgb.reshape(-1, 3).astype(np.float32)

    criteria = (cv2.TERM_CRITERIA_EPS + cv2.TERM_CRITERIA_MAX_ITER, 15, 1.0)
    _, labels, centers = cv2.kmeans(
        pixels, min(k, len(pixels)), None, criteria, 3, cv2.KMEANS_PP_CENTERS
    )
    counts = np.bincount(labels.flatten())
    order = np.argsort(-counts)

    colors = []
    for idx in order:
        c = tuple(int(v) for v in centers[idx])
        pct = round(float(counts[idx]) / float(len(pixels)) * 100.0, 1)
        lum = 0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2]
        sat = max(c) - min(c)
        colors.append(
            {
                "hex": _rgb_to_hex(c),
                "rgb": list(c),
                "coverage_pct": pct,
                "luminance": round(lum, 1),
                "saturation": int(sat),
            }
        )

    background_hex = colors[0]["hex"] if colors else "#0F172A"
    is_dark = (colors[0]["luminance"] < 128) if colors else True

    # Pick highest-saturation color for primary accent, else fallback
    accent_candidates = sorted(colors, key=lambda item: item["saturation"], reverse=True)
    primary_hex = (
        accent_candidates[0]["hex"]
        if accent_candidates and accent_candidates[0]["saturation"] > 25
        else "#6366F1"
    )

    # Pick contrasting text color
    text_candidates = sorted(
        colors,
        key=lambda item: item["luminance"],
        reverse=is_dark,
    )
    text_hex = text_candidates[0]["hex"] if text_candidates else ("#F8FAFC" if is_dark else "#0F172A")
    surface_hex = colors[1]["hex"] if len(colors) > 1 else ("#1E293B" if is_dark else "#FFFFFF")

    return {
        "is_dark": is_dark,
        "background": background_hex,
        "surface": surface_hex,
        "primary": primary_hex,
        "text": text_hex,
        "swatches": colors,
    }


def _detect_visual_regions(bgr_img: np.ndarray, width: int, height: int) -> List[Dict[str, Any]]:
    gray = cv2.cvtColor(bgr_img, cv2.COLOR_BGR2GRAY)
    blurred = cv2.GaussianBlur(gray, (5, 5), 0)
    edges = cv2.Canny(blurred, 30, 110)

    kernel = cv2.getStructuringElement(cv2.MORPH_RECT, (13, 9))
    dilated = cv2.dilate(edges, kernel, iterations=2)
    contours, _ = cv2.findContours(dilated, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)

    total_area = float(width * height)
    regions: List[Dict[str, Any]] = []

    for cnt in contours:
        x, y, w, h = cv2.boundingRect(cnt)
        area_pct = (w * h) / total_area * 100.0
        if area_pct < 0.35 or area_pct > 92.0:
            continue
        if w < 24 or h < 18:
            continue

        hint = _classify_region_hint(x, y, w, h, width, height)
        regions.append(
            {
                "id": f"reg_{len(regions) + 1}",
                "x": int(x),
                "y": int(y),
                "w": int(w),
                "h": int(h),
                "x_pct": round(x / width * 100.0, 1),
                "y_pct": round(y / height * 100.0, 1),
                "w_pct": round(w / width * 100.0, 1),
                "h_pct": round(h / height * 100.0, 1),
                "area_pct": round(area_pct, 2),
                "hint": hint,
            }
        )

    # Sort top-to-bottom, left-to-right and cap to top 35 regions
    regions.sort(key=lambda r: (r["y"], r["x"]))
    return regions[:35]


def _classify_region_hint(x: int, y: int, w: int, h: int, img_w: int, img_h: int) -> str:
    w_ratio = w / float(img_w)
    h_ratio = h / float(img_h)
    y_ratio = y / float(img_h)
    x_ratio = x / float(img_w)

    if y_ratio < 0.14 and w_ratio > 0.55 and h_ratio < 0.18:
        return "navbar"
    if y_ratio > 0.80 and w_ratio > 0.55:
        return "footer"
    if x_ratio < 0.15 and w_ratio < 0.30 and h_ratio > 0.45:
        return "sidebar"
    if w_ratio > 0.55 and h_ratio > 0.22 and y_ratio < 0.45:
        return "hero_or_banner"
    if w_ratio < 0.22 and h_ratio < 0.08:
        return "button_or_badge"
    return "card_or_section"


def run_ocr(image_path: str) -> List[Dict[str, Any]]:
    """Extract visible text blocks from the screenshot using RapidOCR."""
    engine = _get_ocr_engine()
    if engine is None:
        return []

    try:
        result = engine(image_path)
    except Exception:
        return []

    blocks: List[Dict[str, Any]] = []
    # RapidOCR v3 returns RapidOCROutput(boxes, txts, scores) or list tuples
    boxes = getattr(result, "boxes", None)
    txts = getattr(result, "txts", None)
    scores = getattr(result, "scores", None)

    if boxes is not None and txts is not None:
        for idx, text in enumerate(txts):
            if not text or not str(text).strip():
                continue
            box = boxes[idx]
            conf = float(scores[idx]) if scores is not None and idx < len(scores) else 0.9
            xs = [float(pt[0]) for pt in box]
            ys = [float(pt[1]) for pt in box]
            blocks.append(
                {
                    "text": str(text).strip(),
                    "confidence": round(conf, 3),
                    "bbox": [
                        int(min(xs)),
                        int(min(ys)),
                        int(max(xs) - min(xs)),
                        int(max(ys) - min(ys)),
                    ],
                }
            )
    elif isinstance(result, (list, tuple)) and result:
        items = result[0] if isinstance(result[0], list) else result
        for item in items:
            if not isinstance(item, (list, tuple)) or len(item) < 2:
                continue
            box = item[0]
            text = str(item[1]).strip()
            conf = float(item[2]) if len(item) > 2 else 0.9
            if not text:
                continue
            xs = [float(pt[0]) for pt in box]
            ys = [float(pt[1]) for pt in box]
            blocks.append(
                {
                    "text": text,
                    "confidence": round(conf, 3),
                    "bbox": [
                        int(min(xs)),
                        int(min(ys)),
                        int(max(xs) - min(xs)),
                        int(max(ys) - min(ys)),
                    ],
                }
            )

    return blocks[:120]
