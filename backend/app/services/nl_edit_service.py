import json
import re
from typing import Any, Dict, List, Optional

from app.agents.prompts_and_schemas import CODE_GEN_SCHEMA
from app.services.ai_provider import AIProviderError, resolve_provider


def apply_natural_language_edit(
    instruction: str,
    files: List[Dict[str, str]],
    design_tokens: Dict[str, Any],
    provider_preference: Optional[str] = None,
) -> Dict[str, Any]:
    """
    Interpret natural-language UI modification requests and apply targeted edits
    without overwriting unrelated files.
    """
    provider = resolve_provider(provider_preference)
    src_files = [f for f in files if f["file_path"].startswith("src/")]

    if not provider.is_demo_mode:
        prompt = (
            "You are the VisionCraft Natural Language Code Editor.\n"
            f"User request: {instruction}\n\n"
            "Instructions:\n"
            "1. Identify which component file(s) in `src/` need modification.\n"
            "2. Modify ONLY those affected files while preserving all unrelated code and exports.\n"
            "3. Return ONLY the modified files in `files` plus a concise `summary`.\n\n"
            f"Design tokens:\n{json.dumps(design_tokens)}\n"
            f"Current src files:\n{json.dumps(src_files)}"
        )
        try:
            res = provider.generate_json(prompt, CODE_GEN_SCHEMA)
            changed_map = {f["file_path"].lstrip("/"): f for f in res.get("files", [])}
            updated = []
            modified_paths = []
            for f in files:
                if f["file_path"] in changed_map:
                    rf = changed_map[f["file_path"]]
                    updated.append(
                        {
                            "file_path": f["file_path"],
                            "content": rf["content"],
                            "language": f.get("language", "javascript"),
                        }
                    )
                    modified_paths.append(f["file_path"])
                else:
                    updated.append(f)
            return {
                "files": updated,
                "modified_paths": modified_paths,
                "summary": res.get("summary", f"Applied AI edit: {instruction}"),
                "is_demo_mode": False,
            }
        except AIProviderError:
            pass

    # Deterministic targeted edit engine for Demo Mode (or offline fallback)
    return _apply_deterministic_nl_edit(instruction, files)


def _apply_deterministic_nl_edit(
    instruction: str, files: List[Dict[str, str]]
) -> Dict[str, Any]:
    low = instruction.lower()
    updated_files = []
    modified_paths = []
    changes_made = []

    for f in files:
        path = f["file_path"]
        content = f["content"]
        orig = content

        if ("navbar" in low or "header" in low) and "Navbar.jsx" in path:
            if "smaller" in low or "compact" in low:
                content = content.replace("h-16", "h-12")
                changes_made.append("Reduced Navbar height from h-16 to h-12")
            elif "larger" in low or "bigger" in low or "taller" in low:
                content = content.replace("h-16", "h-20")
                changes_made.append("Increased Navbar height from h-16 to h-20")

        if ("dark blue" in low or "navy" in low) and path in ("src/App.jsx", "src/index.css", "index.html"):
            content = re.sub(r"#[0-9A-Fa-f]{6}", lambda m: "#0B1633" if m.group(0).upper() in ("#0F172A", "#070B14", "#101827") else m.group(0), content)
            if "dark blue" not in " ".join(changes_made).lower():
                changes_made.append("Updated main canvas background to deep navy (#0B1633)")

        if ("purple" in low or "violet" in low) and ("button" in low or "accent" in low or "primary" in low):
            if path.endswith(".jsx"):
                content = re.sub(r"#[0-9A-Fa-f]{6}", lambda m: "#8B5CF6" if m.group(0).upper() in ("#6366F1", "#4F46E5", "#3B82F6") else m.group(0), content)
                content = content.replace("bg-indigo-600", "bg-violet-600")
                if "purple" not in " ".join(changes_made).lower():
                    changes_made.append("Updated primary button/accent palette to purple (#8B5CF6)")

        if ("spacing" in low or "gap" in low) and path == "src/App.jsx":
            if "more" in low or "increase" in low:
                content = content.replace("gap-5", "gap-8").replace("gap-4", "gap-7")
                changes_made.append("Increased card grid gap spacing")
            elif "less" in low or "tight" in low:
                content = content.replace("gap-5", "gap-3").replace("gap-8", "gap-4")
                changes_made.append("Reduced card grid gap spacing")

        if ("sidebar" in low and "right" in low) and path == "src/App.jsx":
            if "flex-row-reverse" not in content:
                content = content.replace('<div className="flex flex-1">', '<div className="flex flex-1 flex-row-reverse">')
                changes_made.append("Moved Sidebar container to the right side")

        if ("hero" in low and ("larger" in low or "bigger" in low)) and "HeroSection.jsx" in path:
            content = content.replace("p-6 sm:p-8", "p-10 sm:p-14").replace("text-2xl sm:text-4xl", "text-3xl sm:text-5xl")
            changes_made.append("Expanded HeroSection padding and heading scale")

        if ("footer" in low and "add" in low) and path == "src/App.jsx" and "<Footer" not in content:
            content = content.replace("</div>\n  );\n}", "  <footer className=\"border-t border-slate-800 py-6 text-center text-xs text-slate-400\">VisionCraft AI Footer</footer>\n    </div>\n  );\n}")
            changes_made.append("Added footer section to App.jsx")

        if content != orig:
            modified_paths.append(path)
        updated_files.append({**f, "content": content})

    if not modified_paths:
        # Apply a subtle non-destructive comment/update marker on App.jsx if rule didn't match a keyword
        for item in updated_files:
            if item["file_path"] == "src/App.jsx":
                item["content"] = f"// NL Edit Request (Demo Mode): {instruction}\n" + item["content"]
                modified_paths.append("src/App.jsx")
                changes_made.append(
                    f"Annotated src/App.jsx with '{instruction}' (configure GEMINI_API_KEY or OPENAI_API_KEY for arbitrary LLM edits)"
                )
                break

    return {
        "files": updated_files,
        "modified_paths": modified_paths,
        "summary": "; ".join(changes_made),
        "is_demo_mode": True,
    }
