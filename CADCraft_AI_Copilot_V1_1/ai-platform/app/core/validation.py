from app.models import PlanResponse
ALLOWED = {"draw_line", "draw_rectangle", "draw_circle"}

def validate_plan(plan: PlanResponse) -> list[str]:
    errors = []
    for op in plan.operations:
        if op.operation not in ALLOWED: errors.append(f"Unsupported operation: {op.operation}")
        for value in op.parameters.values():
            if isinstance(value, (int, float)) and abs(value) > 1_000_000_000:
                errors.append("Numeric parameter exceeds safety limit.")
    return errors
