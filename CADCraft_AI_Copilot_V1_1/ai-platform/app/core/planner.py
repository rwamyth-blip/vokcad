import re, uuid
from app.models import CopilotRequest, PlanResponse, CadOperation

def numbers(text: str):
    return [float(x) for x in re.findall(r"(?<![A-Za-z])\d+(?:\.\d+)?", text)]

def build_plan(req: CopilotRequest) -> PlanResponse:
    prompt = req.prompt.lower()
    n = numbers(req.prompt)
    ops, warnings = [], ["Preview only: no CAD drawing has been modified.", f"Confirm drawing units are {req.units} before applying dimensions."]
    if "rectangle" in prompt or "สี่เหลี่ยม" in prompt:
        if len(n) >= 2:
            w, h = n[:2]
            ops.append(CadOperation(operation="draw_rectangle", parameters={"width": w, "height": h, "origin": [0, 0], "units": req.units}, description=f"Rectangle {w:g} × {h:g} {req.units}"))
        else: warnings.append("Rectangle requires two dimensions, e.g. rectangle 4000 by 5000 mm.")
    elif "circle" in prompt or "วงกลม" in prompt:
        x, y, r = (n[:3] if len(n) >= 3 else (0, 0, n[0] if n else 500))
        if not n: warnings.append("Example radius 500 used; review before approval.")
        ops.append(CadOperation(operation="draw_circle", parameters={"center": [x, y], "radius": r, "units": req.units}, description=f"Circle center ({x:g},{y:g}), radius {r:g} {req.units}"))
    elif "line" in prompt or "เส้น" in prompt:
        x1, y1, x2, y2 = n[:4] if len(n) >= 4 else (0, 0, 1000, 0)
        if len(n) < 4: warnings.append("Example line coordinates used; review them.")
        ops.append(CadOperation(operation="draw_line", parameters={"start": [x1, y1], "end": [x2, y2], "units": req.units}, description=f"Line ({x1:g},{y1:g}) to ({x2:g},{y2:g}) {req.units}"))
    else: warnings.append("Mock planner supports rectangle, circle and line only.")
    return PlanResponse(plan_id=str(uuid.uuid4()), project_id=req.project_id, discipline=req.discipline, prompt=req.prompt, units=req.units, operations=ops, warnings=warnings)
