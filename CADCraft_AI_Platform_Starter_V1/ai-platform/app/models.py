from typing import Literal
from pydantic import BaseModel, Field

Discipline = Literal["general", "architecture", "structure", "sanitary", "electrical"]

class PlanRequest(BaseModel):
    prompt: str = Field(min_length=1, max_length=4000)
    discipline: Discipline = "general"
    project_id: str = Field(default="local-demo", min_length=1, max_length=100)

class PlannedAction(BaseModel):
    action: str
    description: str
    requires_confirmation: bool = True

class PlanResponse(BaseModel):
    project_id: str
    discipline: Discipline
    mode: Literal["mock"] = "mock"
    summary: str
    actions: list[PlannedAction]
    execution_enabled: bool = False
    safety_note: str
