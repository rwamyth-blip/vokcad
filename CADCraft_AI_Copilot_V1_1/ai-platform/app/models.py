from typing import Any, Literal
from pydantic import BaseModel, Field

Discipline = Literal["general", "architecture", "structure", "sanitary", "electrical"]
OperationName = Literal["draw_line", "draw_rectangle", "draw_circle"]

class CopilotRequest(BaseModel):
    prompt: str = Field(min_length=1, max_length=2000)
    discipline: Discipline = "general"
    project_id: str = Field(default="local-demo", max_length=100)
    units: Literal["mm", "cm", "m", "inch"] = "mm"

class CadOperation(BaseModel):
    operation: OperationName
    parameters: dict[str, Any]
    description: str

class PlanResponse(BaseModel):
    plan_id: str
    project_id: str
    discipline: Discipline
    prompt: str
    units: str
    status: Literal["preview_ready"] = "preview_ready"
    operations: list[CadOperation]
    warnings: list[str]
    execution_enabled: bool = False

class ApprovalRequest(BaseModel):
    plan_id: str
    approved: bool
