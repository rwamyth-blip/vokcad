from app.models import PlanRequest, PlanResponse, PlannedAction

DISCIPLINE_GUIDANCE = {
    "general": "Clarify the drawing goal and required units.",
    "architecture": "Check room dimensions, layers, openings and drawing units.",
    "structure": "Identify structural elements and require engineer review of loads, supports and code assumptions.",
    "sanitary": "Identify plumbing fixtures, pipe routes and slope assumptions for review.",
    "electrical": "Identify electrical symbols, circuits and applicable standards for review.",
}

def create_plan(request: PlanRequest) -> PlanResponse:
    guidance = DISCIPLINE_GUIDANCE[request.discipline]
    return PlanResponse(
        project_id=request.project_id,
        discipline=request.discipline,
        summary=f"Mock plan for: {request.prompt}",
        actions=[
            PlannedAction(
                action="inspect_context",
                description="Inspect the active drawing and confirm units before proposing edits."
            ),
            PlannedAction(
                action="prepare_plan",
                description=f"{guidance} Prompt: {request.prompt}"
            ),
            PlannedAction(
                action="review_before_execute",
                description="Show the proposed operations and ask the user to approve them."
            ),
        ],
        execution_enabled=False,
        safety_note="Prototype only: no CAD file or drawing has been changed."
    )
