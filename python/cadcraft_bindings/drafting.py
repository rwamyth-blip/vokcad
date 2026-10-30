"""Drafting helpers for cadcraft-bindings.

This module is intentionally minimal. It wraps the compiled Rust extension
(``cadcraft_bindings``) and can be used while a real drafting service is
built on top of it.
"""

import cadcraft_bindings as _bridge  # compiled PyO3 extension

__all__ = ["write_sample_block", "note"]


def write_sample_block(path: str) -> str:
    """Call the Rust helper for sample block writes.

    Args:
        path: Destination path for a generated DXF/DWG sample.

    Returns:
        Identity of the Rust helper being invoked.
    """
    return _bridge.cadraft_write_sample_block()


def note() -> str:
    """Return a message from Rust."""
    return _bridge.cadraft_note()
