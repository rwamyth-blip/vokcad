from fastapi import APIRouter, HTTPException
from app.models import CopilotRequest, PlanResponse, ApprovalRequest
from app.core.planner import build_plan
from app.core.validation import validate_plan
from app.core.audit import record
from app.cad.adapter import CadAdapter
router = APIRouter()
PLANS: dict[str, PlanResponse] = {}
adapter = CadAdapter()

@router.post("/copilot/plan", response_model=PlanResponse)
def create_plan(req: CopilotRequest):
    plan = build_plan(req)
    errors = validate_plan(plan)
    if errors: raise HTTPException(status_code=422, detail=errors)
    PLANS[plan.plan_id] = plan
    record({"event": "plan_created", "plan_id": plan.plan_id, "project_id": plan.project_id})
    return plan

@router.get("/copilot/plan/{plan_id}", response_model=PlanResponse)
def get_plan(plan_id: str):
    if plan_id not in PLANS: raise HTTPException(status_code=404, detail="Plan not found in in-memory store.")
    return PLANS[plan_id]

@router.post("/copilot/approve")
def approve(req: ApprovalRequest):
    if req.plan_id not in PLANS: raise HTTPException(status_code=404, detail="Plan not found.")
    record({"event": "plan_approved" if req.approved else "plan_rejected", "plan_id": req.plan_id})
    return {"status": "approved_for_future_integration" if req.approved else "rejected", "executed": False, "message": "Approval recorded only. CAD execution remains disabled."}

@router.get("/system/cad-capabilities")
def cad_capabilities(): return adapter.capabilities()
