"""Safe integration boundary for CADCraft.

Implement only after checking the exact upstream control protocol and CLI in the
user's local checkout. This starter intentionally performs no subprocess calls.
"""
from typing import Any

class CadcraftAdapterNotConfigured(RuntimeError):
    pass

class CadcraftAdapter:
    def capabilities(self) -> dict[str, Any]:
        return {
            "connected": False,
            "read_only": True,
            "execution_enabled": False,
            "reason": "Adapter not implemented; verify upstream protocol first."
        }

    def inspect_drawing(self) -> dict[str, Any]:
        raise CadcraftAdapterNotConfigured(
            "CADCraft adapter is not configured. Read upstream docs/control-protocol.md first."
        )

    def execute_approved_actions(self, actions: list[dict[str, Any]]) -> dict[str, Any]:
        raise CadcraftAdapterNotConfigured(
            "CAD execution is intentionally disabled in Starter V1."
        )
