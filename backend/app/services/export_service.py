import io
import zipfile
from typing import Dict, List


def build_project_zip_bytes(project_name: str, files: List[Dict[str, str]]) -> bytes:
    """Package all generated React + Vite project files into a downloadable ZIP archive."""
    root_folder = "".join(c.lower() if c.isalnum() else "-" for c in project_name).strip("-") or "visioncraft-project"
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, mode="w", compression=zipfile.ZIP_DEFLATED) as zf:
        for item in files:
            rel_path = item["file_path"].lstrip("/").replace("..", "")
            arcname = f"{root_folder}/{rel_path}"
            zf.writestr(arcname, item["content"])
    buf.seek(0)
    return buf.getvalue()
