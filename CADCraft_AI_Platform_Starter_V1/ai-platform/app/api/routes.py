from fastapi import APIRouter
from app.models import PlanRequest, PlanResponse
from app.agents.router import create_plan

router = APIRouter()

@router.post("/plan", response_model=PlanResponse, tags=["AI planner"])
def plan(request: PlanRequest):
    """Return a mock plan. This endpoint does not mutate CAD drawings."""
    return create_plan(request)

@router.get("/capabilities", tags=["system"])
def capabilities():
    return {
        "disciplines": ["general", "architecture", "structure", "sanitary", "electrical"],
        "cad_integrations": ["MCP", "JSON control channel", "CLI (verify against installed version)"],
        "execution_enabled": False,
        "notes": "Integration points only; no CAD commands are executed by this starter."
    }
