from langgraph.graph import END, StateGraph

from app.agents.nodes import (
    VisionCraftState,
    _update_agent_status,
    asset_analysis_node,
    code_generation_node,
    component_identification_node,
    layout_analysis_node,
    persist_final_outputs,
    refinement_node,
    style_extraction_node,
    vision_analysis_node,
    visual_validation_node,
)


def _should_refine(state: VisionCraftState) -> str:
    if state.get("error") or state.get("cancelled"):
        return "end"
    if not state.get("auto_refine", True):
        _update_agent_status(
            state["workflow_id"],
            "refinement",
            "skipped",
            summary="Auto-refinement disabled",
        )
        return "end"

    val = state.get("latest_validation", {})
    if val.get("error"):
        _update_agent_status(
            state["workflow_id"],
            "refinement",
            "skipped",
            summary="Skipped (validation unavailable)",
        )
        return "end"

    ssim_score = float(val.get("ssim_score", 0.0))
    mismatches = val.get("mismatches", [])
    iteration = int(state.get("iteration", 1))
    max_iter = int(state.get("max_iterations", 2))

    if ssim_score >= 0.92 or not mismatches or iteration >= max_iter:
        if iteration == 1 and (ssim_score >= 0.92 or not mismatches):
            _update_agent_status(
                state["workflow_id"],
                "refinement",
                "skipped",
                summary=f"Visual match already strong ({round(ssim_score * 100, 1)}% SSIM)",
            )
        return "end"

    return "refine"


def build_visioncraft_graph():
    graph = StateGraph(VisionCraftState)

    graph.add_node("vision_analysis", vision_analysis_node)
    graph.add_node("layout_analysis", layout_analysis_node)
    graph.add_node("style_extraction", style_extraction_node)
    graph.add_node("component_identification", component_identification_node)
    graph.add_node("asset_analysis", asset_analysis_node)
    graph.add_node("code_generation", code_generation_node)
    graph.add_node("visual_validation", visual_validation_node)
    graph.add_node("refinement", refinement_node)

    graph.set_entry_point("vision_analysis")
    graph.add_edge("vision_analysis", "layout_analysis")
    graph.add_edge("layout_analysis", "style_extraction")
    graph.add_edge("style_extraction", "component_identification")
    graph.add_edge("component_identification", "asset_analysis")
    graph.add_edge("asset_analysis", "code_generation")
    graph.add_edge("code_generation", "visual_validation")
    graph.add_conditional_edges(
        "visual_validation",
        _should_refine,
        {
            "refine": "refinement",
            "end": END,
        },
    )
    graph.add_edge("refinement", "visual_validation")

    return graph.compile()


_compiled_graph = build_visioncraft_graph()


def execute_pipeline_sync(initial_state: VisionCraftState) -> None:
    try:
        final_state = _compiled_graph.invoke(initial_state)
        merged = {**initial_state, **final_state}
        persist_final_outputs(merged)
    except Exception as exc:
        err_state = {**initial_state, "error": str(exc)}
        persist_final_outputs(err_state)
