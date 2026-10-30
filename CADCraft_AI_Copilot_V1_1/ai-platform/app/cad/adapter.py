class CadAdapter:
    """Intentionally non-executing adapter for Starter V1.1."""
    def capabilities(self):
        return {"connected": False, "mode": "mock", "drawing_mutation": False}
    def execute(self, plan):
        raise RuntimeError("CAD execution disabled. Verify upstream CADCraft protocol and add integration tests first.")
