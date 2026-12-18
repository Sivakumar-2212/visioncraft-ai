import asyncio
import copy
import json
import time
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional, TypedDict

from sqlalchemy.orm.attributes import flag_modified

from app.agents.deterministic_fallback import (
    build_scaffold_files,
    synthesize_demo_components,
    synthesize_demo_layout,
    synthesize_demo_styles,
    synthesize_demo_vision,
)
from app.agents.prompts_and_schemas import (
    ASSET_PLAN_SCHEMA,
    CODE_GEN_SCHEMA,
    COMPONENT_TREE_SCHEMA,
    LAYOUT_SCHEMA,
    STYLE_TOKENS_SCHEMA,
    VISION_SCHEMA,
)
from app.database.session import SessionLocal
from app.models.models import (
    AnalysisResult,
    GeneratedFile,
    Project,
    ProjectVersion,
    ValidationReport,
    WorkflowExecution,
)
from app.services.ai_provider import AIProviderError, resolve_provider
from app.services.validation_service import render_and_compare


AGENT_DEFINITIONS = [
    {"id": "vision_analysis", "name": "Vision Analysis Agent", "role": "Multimodal UI & OCR interpretation"},
    {"id": "layout_analysis", "name": "Layout Analysis Agent", "role": "Grid, alignment & responsive structure"},
    {"id": "style_extraction", "name": "Style Extraction Agent", "role": "Design tokens, colors & typography"},
    {"id": "component_identification", "name": "Component Identification Agent", "role": "Modular React component hierarchy"},
    {"id": "asset_analysis", "name": "Asset Analysis Agent", "role": "Icon & media replacement strategy"},
    {"id": "code_generation", "name": "Code Generation Agent", "role": "React ES6+ & Tailwind CSS synthesis"},
    {"id": "visual_validation", "name": "Visual Validation Agent", "role": "Playwright render & SSIM diffing"},
    {"id": "refinement", "name": "Refinement Agent", "role": "Targeted mismatch code refinement"},
]


class VisionCraftState(TypedDict, total=False):
    project_id: str
    workflow_id: str
    project_name: str
    prompt_notes: str
    provider_preference: Optional[str]
    is_demo_mode: bool
    provider_used: str
    image_path: str
    image_public_url: str
    viewport_width: int
    viewport_height: int
    palette: Dict[str, Any]
    opencv_regions: List[Dict[str, Any]]
    ocr_blocks: List[Dict[str, Any]]

    vision_analysis: Dict[str, Any]
    layout_analysis: Dict[str, Any]
    design_tokens: Dict[str, Any]
    component_tree: Dict[str, Any]
    asset_plan: Dict[str, Any]
    generated_files: List[Dict[str, str]]
    latest_validation: Dict[str, Any]

    auto_refine: bool
    iteration: int
    max_iterations: int
    cancelled: bool
    error: Optional[str]


def initial_agents_state() -> List[Dict[str, Any]]:
    return [
        {
            "id": a["id"],
            "name": a["name"],
            "role": a["role"],
            "status": "pending",
            "summary": "",
            "duration_ms": None,
        }
        for a in AGENT_DEFINITIONS
    ]


def _check_cancelled(workflow_id: str) -> bool:
    db = SessionLocal()
    try:
        wf = db.query(WorkflowExecution).filter(WorkflowExecution.id == workflow_id).first()
        return bool(wf and wf.cancel_requested)
    finally:
        db.close()


def _update_agent_status(
    workflow_id: str,
    agent_id: str,
    status: str,
    summary: str = "",
    duration_ms: Optional[int] = None,
    progress_message: str = "",
    iteration_count: Optional[int] = None,
) -> None:
    db = SessionLocal()
    try:
        wf = db.query(WorkflowExecution).filter(WorkflowExecution.id == workflow_id).first()
        if not wf:
            return
        states = copy.deepcopy(wf.agents_state or initial_agents_state())
        for item in states:
            if item["id"] == agent_id:
                item["status"] = status
                if summary:
                    item["summary"] = summary
                if duration_ms is not None:
                    item["duration_ms"] = duration_ms
                break
        wf.agents_state = states
        flag_modified(wf, "agents_state")
        wf.current_agent = agent_id if status == "running" else wf.current_agent
        if progress_message:
            wf.progress_message = progress_message[:255]
        if iteration_count is not None:
            wf.iteration_count = iteration_count
        db.add(wf)
        db.commit()
    finally:
        db.close()


def vision_analysis_node(state: VisionCraftState) -> Dict[str, Any]:
    wf_id = state["workflow_id"]
    if _check_cancelled(wf_id):
        return {"cancelled": True}

    t0 = time.perf_counter()
    _update_agent_status(
        wf_id,
        "vision_analysis",
        "running",
        progress_message="Agent 1: Analyzing screenshot with Vision Model + OCR hints...",
    )

    provider = resolve_provider(state.get("provider_preference"))
    is_demo = provider.is_demo_mode
    vision_json: Dict[str, Any] = {}

    if not is_demo:
        prompt = (
            "You are Agent 1 (Vision Analysis Agent) in VisionCraft AI.\n"
            f"Target viewport: {state['viewport_width']}x{state['viewport_height']}.\n"
            f"User context: {state.get('prompt_notes') or 'Reconstruct faithfully.'}\n"
            f"Detected OpenCV palette hint: {json.dumps(state.get('palette', {}))}\n"
            f"Detected OCR text blocks (sample): {json.dumps(state.get('ocr_blocks', [])[:25])}\n"
            "Identify the page type, theme colors, and every major visual UI component "
            "(navbar, sidebar, hero, cards, buttons, forms, tables, footer) with approximate "
            "percentage bounding boxes (x, y, w, h in 0..100) and visible text samples."
        )
        try:
            vision_json = provider.analyze_image_json(
                state["image_path"], prompt, VISION_SCHEMA
            )
        except AIProviderError as exc:
            _update_agent_status(
                wf_id,
                "vision_analysis",
                "failed",
                summary=str(exc),
                duration_ms=int((time.perf_counter() - t0) * 1000),
            )
            return {"error": str(exc)}
    else:
        vision_json = synthesize_demo_vision(
            cv_regions=state.get("opencv_regions", []),
            palette=state.get("palette", {}),
            ocr_blocks=state.get("ocr_blocks", []),
            viewport_w=state["viewport_width"],
            viewport_h=state["viewport_height"],
        )

    dur = int((time.perf_counter() - t0) * 1000)
    comps = len(vision_json.get("components", []))
    _update_agent_status(
        wf_id,
        "vision_analysis",
        "completed",
        summary=f"Identified {comps} UI regions ({vision_json.get('page_type', 'web')})",
        duration_ms=dur,
    )
    return {
        "vision_analysis": vision_json,
        "is_demo_mode": is_demo,
        "provider_used": provider.name,
    }


def layout_analysis_node(state: VisionCraftState) -> Dict[str, Any]:
    if state.get("error"):
        return {"error": state["error"]}
    if state.get("cancelled") or _check_cancelled(state["workflow_id"]):
        return {"cancelled": True}

    wf_id = state["workflow_id"]
    t0 = time.perf_counter()
    _update_agent_status(
        wf_id,
        "layout_analysis",
        "running",
        progress_message="Agent 2: Detecting grid columns, alignment, and responsive flow...",
    )

    provider = resolve_provider(state.get("provider_preference"))
    if not provider.is_demo_mode:
        prompt = (
            "You are Agent 2 (Layout Analysis Agent). Given this vision analysis JSON and "
            "OpenCV region coordinates, determine the page grid architecture, sidebar/navbar/footer "
            "presence, section hierarchy, alignment, and responsive desktop/tablet/mobile column counts.\n"
            f"Vision JSON:\n{json.dumps(state.get('vision_analysis', {}))}\n"
            f"OpenCV Regions:\n{json.dumps(state.get('opencv_regions', [])[:20])}"
        )
        try:
            layout_json = provider.generate_json(prompt, LAYOUT_SCHEMA)
        except AIProviderError as exc:
            _update_agent_status(
                wf_id,
                "layout_analysis",
                "failed",
                summary=str(exc),
                duration_ms=int((time.perf_counter() - t0) * 1000),
            )
            return {"error": str(exc)}
    else:
        layout_json = synthesize_demo_layout(state.get("vision_analysis", {}))

    dur = int((time.perf_counter() - t0) * 1000)
    _update_agent_status(
        wf_id,
        "layout_analysis",
        "completed",
        summary=f"Layout: {layout_json.get('layout_type', 'grid')} ({layout_json.get('columns', 1)} cols)",
        duration_ms=dur,
    )
    return {"layout_analysis": layout_json}


def style_extraction_node(state: VisionCraftState) -> Dict[str, Any]:
    if state.get("error"):
        return {"error": state["error"]}
    if state.get("cancelled") or _check_cancelled(state["workflow_id"]):
        return {"cancelled": True}

    wf_id = state["workflow_id"]
    t0 = time.perf_counter()
    _update_agent_status(
        wf_id,
        "style_extraction",
        "running",
        progress_message="Agent 3: Extracting design tokens, typography, and spacing...",
    )

    provider = resolve_provider(state.get("provider_preference"))
    if not provider.is_demo_mode:
        prompt = (
            "You are Agent 3 (Style Extraction Agent). Convert the visual theme and k-means "
            "color swatches into a reusable Design System JSON with exact hex colors, typography scale, "
            "spacing, radii, shadows, button_style, and card_style.\n"
            f"K-means Palette:\n{json.dumps(state.get('palette', {}))}\n"
            f"Vision Theme:\n{json.dumps(state.get('vision_analysis', {}).get('theme', {}))}"
        )
        try:
            tokens_json = provider.generate_json(prompt, STYLE_TOKENS_SCHEMA)
        except AIProviderError as exc:
            _update_agent_status(
                wf_id,
                "style_extraction",
                "failed",
                summary=str(exc),
                duration_ms=int((time.perf_counter() - t0) * 1000),
            )
            return {"error": str(exc)}
    else:
        tokens_json = synthesize_demo_styles(
            state.get("vision_analysis", {}), state.get("palette", {})
        )

    dur = int((time.perf_counter() - t0) * 1000)
    _update_agent_status(
        wf_id,
        "style_extraction",
        "completed",
        summary=f"Primary {tokens_json.get('colors', {}).get('primary', '#6366F1')} · BG {tokens_json.get('colors', {}).get('background', '#0F172A')}",
        duration_ms=dur,
    )
    return {"design_tokens": tokens_json}


def component_identification_node(state: VisionCraftState) -> Dict[str, Any]:
    if state.get("error"):
        return {"error": state["error"]}
    if state.get("cancelled") or _check_cancelled(state["workflow_id"]):
        return {"cancelled": True}

    wf_id = state["workflow_id"]
    t0 = time.perf_counter()
    _update_agent_status(
        wf_id,
        "component_identification",
        "running",
        progress_message="Agent 4: Designing modular React component boundaries...",
    )

    provider = resolve_provider(state.get("provider_preference"))
    if not provider.is_demo_mode:
        prompt = (
            "You are Agent 4 (Component Identification Agent). Decompose the analyzed UI into clean, "
            "reusable React JSX components under src/components/*.jsx plus src/App.jsx. Avoid monolithic single-file JSX.\n"
            f"Vision Components:\n{json.dumps(state.get('vision_analysis', {}).get('components', []))}\n"
            f"Layout:\n{json.dumps(state.get('layout_analysis', {}))}"
        )
        try:
            tree_json = provider.generate_json(prompt, COMPONENT_TREE_SCHEMA)
        except AIProviderError as exc:
            _update_agent_status(
                wf_id,
                "component_identification",
                "failed",
                summary=str(exc),
                duration_ms=int((time.perf_counter() - t0) * 1000),
            )
            return {"error": str(exc)}
    else:
        comps = [
            {"name": "Navbar", "file_path": "src/components/Navbar.jsx", "purpose": "Top navigation bar", "reusable": True, "props": ["brand", "onAction"], "children": []},
            {"name": "HeroSection", "file_path": "src/components/HeroSection.jsx", "purpose": "Primary hero/summary banner", "reusable": True, "props": ["title", "subtitle"], "children": []},
            {"name": "FeatureCard", "file_path": "src/components/FeatureCard.jsx", "purpose": "Reusable metric/content card", "reusable": True, "props": ["title", "metric", "description"], "children": []},
            {"name": "Footer", "file_path": "src/components/Footer.jsx", "purpose": "Page footer", "reusable": True, "props": ["brand"], "children": []},
        ]
        if state.get("layout_analysis", {}).get("has_sidebar"):
            comps.insert(
                1,
                {"name": "Sidebar", "file_path": "src/components/Sidebar.jsx", "purpose": "Left navigation rail", "reusable": True, "props": ["activeItem", "onSelect"], "children": []},
            )
        tree_json = {"root": "src/App.jsx", "components": comps}

    dur = int((time.perf_counter() - t0) * 1000)
    _update_agent_status(
        wf_id,
        "component_identification",
        "completed",
        summary=f"Planned {len(tree_json.get('components', []))} reusable JSX components",
        duration_ms=dur,
    )
    return {"component_tree": tree_json}


def asset_analysis_node(state: VisionCraftState) -> Dict[str, Any]:
    if state.get("error"):
        return {"error": state["error"]}
    if state.get("cancelled") or _check_cancelled(state["workflow_id"]):
        return {"cancelled": True}

    wf_id = state["workflow_id"]
    t0 = time.perf_counter()
    _update_agent_status(
        wf_id,
        "asset_analysis",
        "running",
        progress_message="Agent 5: Mapping icons & visual asset placeholders...",
    )

    provider = resolve_provider(state.get("provider_preference"))
    if not provider.is_demo_mode:
        prompt = (
            "You are Agent 5 (Asset Analysis Agent). Identify icons, charts, illustrations, or photos "
            "needed by the component tree. Map UI icons to valid `lucide-react` icon names. For images that "
            "cannot be recovered from the screenshot, set recovered=false and provide a clean SVG/gradient placeholder strategy.\n"
            f"Components:\n{json.dumps(state.get('component_tree', {}))}"
        )
        try:
            asset_json = provider.generate_json(prompt, ASSET_PLAN_SCHEMA)
        except AIProviderError as exc:
            _update_agent_status(
                wf_id,
                "asset_analysis",
                "failed",
                summary=str(exc),
                duration_ms=int((time.perf_counter() - t0) * 1000),
            )
            return {"error": str(exc)}
    else:
        asset_json = {
            "assets": [
                {
                    "id": "asset_brand_icon",
                    "kind": "icon",
                    "region_description": "Navbar brand emblem",
                    "recovered": False,
                    "replacement_strategy": "Use Lucide Sparkles icon inside rounded accent container",
                    "lucide_icon": "Sparkles",
                },
                {
                    "id": "asset_card_icon",
                    "kind": "icon",
                    "region_description": "Card status indicator",
                    "recovered": False,
                    "replacement_strategy": "Use Lucide Activity icon matched to primary token",
                    "lucide_icon": "Activity",
                },
            ],
            "notes": "Unrecovered raster icons replaced cleanly with Lucide React vector icons.",
        }

    dur = int((time.perf_counter() - t0) * 1000)
    _update_agent_status(
        wf_id,
        "asset_analysis",
        "completed",
        summary=f"Mapped {len(asset_json.get('assets', []))} icon/media replacements",
        duration_ms=dur,
    )
    return {"asset_plan": asset_json}


def code_generation_node(state: VisionCraftState) -> Dict[str, Any]:
    if state.get("error"):
        return {"error": state["error"]}
    if state.get("cancelled") or _check_cancelled(state["workflow_id"]):
        return {"cancelled": True}

    wf_id = state["workflow_id"]
    t0 = time.perf_counter()
    _update_agent_status(
        wf_id,
        "code_generation",
        "running",
        progress_message="Agent 6: Generating modular React + Tailwind CSS source files...",
    )

    provider = resolve_provider(state.get("provider_preference"))
    tokens = state.get("design_tokens", {})
    scaffold = build_scaffold_files(
        project_name=state["project_name"],
        design_tokens=tokens,
        is_demo_mode=provider.is_demo_mode,
    )

    if not provider.is_demo_mode:
        prompt = (
            "You are Agent 6 (Code Generation Agent). Generate complete, clean, working React 18 "
            "(JavaScript ES6+, NO TypeScript) + Tailwind CSS files matching the screenshot and design tokens.\n"
            "Requirements:\n"
            "1. Generate `src/App.jsx` and each component in `src/components/*.jsx` listed in the component tree.\n"
            "2. Use standard Tailwind utility classes and valid `lucide-react` imports.\n"
            "3. Preserve visible text from OCR where applicable and implement working React state for interactive controls.\n"
            "4. Never output TypeScript annotations or broken relative imports.\n\n"
            f"User Notes: {state.get('prompt_notes', '')}\n"
            f"Vision Analysis:\n{json.dumps(state.get('vision_analysis', {}))}\n"
            f"Layout:\n{json.dumps(state.get('layout_analysis', {}))}\n"
            f"Design Tokens:\n{json.dumps(tokens)}\n"
            f"Component Tree:\n{json.dumps(state.get('component_tree', {}))}\n"
            f"Asset Plan:\n{json.dumps(state.get('asset_plan', {}))}"
        )
        try:
            gen_json = provider.generate_json(
                prompt, CODE_GEN_SCHEMA, image_path=state["image_path"]
            )
            ai_files = gen_json.get("files", [])
        except AIProviderError as exc:
            _update_agent_status(
                wf_id,
                "code_generation",
                "failed",
                summary=str(exc),
                duration_ms=int((time.perf_counter() - t0) * 1000),
            )
            return {"error": str(exc)}
    else:
        ai_files = synthesize_demo_components(
            vision=state.get("vision_analysis", {}),
            layout=state.get("layout_analysis", {}),
            ocr_blocks=state.get("ocr_blocks", []),
            project_name=state["project_name"],
        )

    merged_map: Dict[str, Dict[str, str]] = {f["file_path"]: f for f in scaffold}
    for f in ai_files:
        path = f["file_path"].lstrip("/")
        lang = f.get("language") or ("css" if path.endswith(".css") else "javascript")
        merged_map[path] = {"file_path": path, "content": f["content"], "language": lang}

    all_files = list(merged_map.values())
    dur = int((time.perf_counter() - t0) * 1000)
    _update_agent_status(
        wf_id,
        "code_generation",
        "completed",
        summary=f"Generated {len(all_files)} project files",
        duration_ms=dur,
    )
    return {"generated_files": all_files}


def visual_validation_node(state: VisionCraftState) -> Dict[str, Any]:
    if state.get("error"):
        return {"error": state["error"]}
    if state.get("cancelled") or _check_cancelled(state["workflow_id"]):
        return {"cancelled": True}

    wf_id = state["workflow_id"]
    iteration = state.get("iteration", 1)
    t0 = time.perf_counter()
    _update_agent_status(
        wf_id,
        "visual_validation",
        "running",
        progress_message=f"Agent 7: Rendering generated React app & computing SSIM (Iteration {iteration})...",
        iteration_count=iteration,
    )

    try:
        report = asyncio.run(
            render_and_compare(
                project_id=state["project_id"],
                original_image_path=state["image_path"],
                files=state.get("generated_files", []),
                design_tokens=state.get("design_tokens", {}),
                viewport_width=state["viewport_width"],
                viewport_height=state["viewport_height"],
                iteration=iteration,
            )
        )
    except Exception as exc:
        dur = int((time.perf_counter() - t0) * 1000)
        _update_agent_status(
            wf_id,
            "visual_validation",
            "failed",
            summary=f"Playwright validation error: {exc}",
            duration_ms=dur,
        )
        return {"latest_validation": {"error": str(exc), "ssim_score": 0.0, "mismatches": []}}

    db = SessionLocal()
    try:
        proj = db.query(Project).filter(Project.id == state["project_id"]).first()
        ver_num = proj.current_version if proj else 1
        vr = ValidationReport(
            project_id=state["project_id"],
            version_number=ver_num,
            iteration=iteration,
            original_image_url=state["image_public_url"],
            rendered_image_url=report["rendered_image_url"],
            diff_heatmap_url=report["diff_heatmap_url"],
            overlay_image_url=report["overlay_image_url"],
            ssim_score=report["ssim_score"],
            pixel_diff_pct=report["pixel_diff_pct"],
            layout_score=report["layout_score"],
            mismatches=report["mismatches"],
        )
        db.add(vr)
        if proj:
            proj.latest_similarity_score = report["ssim_score"]
            db.add(proj)
        db.commit()
    finally:
        db.close()

    dur = int((time.perf_counter() - t0) * 1000)
    _update_agent_status(
        wf_id,
        "visual_validation",
        "completed",
        summary=f"SSIM {round(report['ssim_score']*100, 1)}% · {len(report['mismatches'])} mismatches",
        duration_ms=dur,
    )
    return {"latest_validation": report}


def refinement_node(state: VisionCraftState) -> Dict[str, Any]:
    if state.get("error"):
        return {"error": state["error"]}
    if state.get("cancelled") or _check_cancelled(state["workflow_id"]):
        return {"cancelled": True}

    wf_id = state["workflow_id"]
    iteration = state.get("iteration", 1)
    t0 = time.perf_counter()
    _update_agent_status(
        wf_id,
        "refinement",
        "running",
        progress_message=f"Agent 8: Refining mismatched components (Iteration {iteration})...",
    )

    val = state.get("latest_validation", {})
    mismatches = val.get("mismatches", [])
    files = list(state.get("generated_files", []))
    provider = resolve_provider(state.get("provider_preference"))

    if not provider.is_demo_mode and mismatches:
        src_files = [f for f in files if f["file_path"].startswith("src/")]
        prompt = (
            "You are Agent 8 (Refinement Agent). Inspect the visual comparison mismatches below and "
            "modify ONLY the affected React JSX files in `src/` to improve visual fidelity (spacing, colors, "
            "alignment, typography). Return updated files.\n"
            f"SSIM Score: {val.get('ssim_score')}\n"
            f"Mismatches:\n{json.dumps(mismatches)}\n"
            f"Current src files:\n{json.dumps(src_files)}"
        )
        try:
            refined = provider.generate_json(prompt, CODE_GEN_SCHEMA, image_path=state["image_path"])
            refined_map = {f["file_path"].lstrip("/"): f for f in refined.get("files", [])}
            updated_files = []
            for f in files:
                if f["file_path"] in refined_map:
                    rf = refined_map[f["file_path"]]
                    updated_files.append(
                        {
                            "file_path": f["file_path"],
                            "content": rf["content"],
                            "language": f.get("language", "javascript"),
                        }
                    )
                else:
                    updated_files.append(f)
            files = updated_files
        except AIProviderError:
            pass
    elif mismatches:
        updated = []
        for f in files:
            content = f["content"]
            if f["file_path"] == "src/App.jsx" and "p-5 sm:p-8" in content:
                content = content.replace("p-5 sm:p-8", "p-4 sm:p-6")
            updated.append({**f, "content": content})
        files = updated

    dur = int((time.perf_counter() - t0) * 1000)
    _update_agent_status(
        wf_id,
        "refinement",
        "completed",
        summary=f"Refined components for {len(mismatches)} mismatch zones (iter {iteration})",
        duration_ms=dur,
    )
    return {"generated_files": files, "iteration": iteration + 1}


def persist_final_outputs(state: VisionCraftState) -> None:
    db = SessionLocal()
    try:
        project = db.query(Project).filter(Project.id == state["project_id"]).first()
        wf = db.query(WorkflowExecution).filter(WorkflowExecution.id == state["workflow_id"]).first()
        if not project or not wf:
            return

        if state.get("error"):
            wf.status = "failed"
            wf.error_message = state["error"]
            wf.progress_message = "Workflow failed."
            wf.completed_at = datetime.now(timezone.utc)
            project.status = "failed"
            db.add(wf)
            db.add(project)
            db.commit()
            return

        if state.get("cancelled") or wf.cancel_requested:
            wf.status = "cancelled"
            wf.progress_message = "Workflow cancelled by user."
            wf.completed_at = datetime.now(timezone.utc)
            project.status = "uploaded"
            db.add(wf)
            db.add(project)
            db.commit()
            return

        analysis = AnalysisResult(
            project_id=project.id,
            ocr_data=state.get("ocr_blocks", []),
            opencv_regions=state.get("opencv_regions", []),
            vision_analysis=state.get("vision_analysis", {}),
            layout_analysis=state.get("layout_analysis", {}),
            design_tokens=state.get("design_tokens", {}),
            component_tree=state.get("component_tree", {}),
            asset_plan=state.get("asset_plan", {}),
            is_demo_mode=bool(state.get("is_demo_mode", False)),
            provider_used=state.get("provider_used", "demo"),
        )
        db.add(analysis)

        files = state.get("generated_files", [])
        db.query(GeneratedFile).filter(GeneratedFile.project_id == project.id).delete()
        for f in files:
            db.add(
                GeneratedFile(
                    project_id=project.id,
                    file_path=f["file_path"],
                    content=f["content"],
                    language=f.get("language", "javascript"),
                )
            )

        existing_versions = (
            db.query(ProjectVersion)
            .filter(ProjectVersion.project_id == project.id)
            .count()
        )
        next_ver = existing_versions + 1
        project.current_version = next_ver
        project.status = "ready"
        project.is_demo_mode = bool(state.get("is_demo_mode", False))

        ssim_val = state.get("latest_validation", {}).get("ssim_score")
        if isinstance(ssim_val, float):
            project.latest_similarity_score = ssim_val

        db.add(
            ProjectVersion(
                project_id=project.id,
                version_number=next_ver,
                label=f"AI Generation v{next_ver}" + (" (Demo)" if project.is_demo_mode else ""),
                change_summary=state.get("vision_analysis", {}).get("summary", "Generated React + Tailwind project"),
                files_snapshot=files,
                design_tokens=state.get("design_tokens", {}),
                similarity_score=project.latest_similarity_score,
            )
        )

        wf.status = "completed"
        wf.current_agent = None
        wf.progress_message = "Pipeline completed successfully."
        wf.is_demo_mode = project.is_demo_mode
        wf.completed_at = datetime.now(timezone.utc)
        db.add(wf)
        db.add(project)
        db.commit()
    finally:
        db.close()