"""Geometry primitives for :mod:`cadcraft`.

The authoritative implementation lives in the compiled Rust extension
(``cadcraft.cadcraft``).  When the extension is unavailable -- a source
checkout without a Rust toolchain, for example -- an equivalent pure-Python
implementation is used instead, so that importing the package never fails.

Both paths validate their arguments and raise the same errors.
"""

from __future__ import annotations

import math
from typing import List, Tuple

__all__ = ["get_box_vertices", "has_native_core"]

try:  # compiled PyO3 extension, built by maturin into this package
    from . import cadcraft as _native
except ImportError:  # pragma: no cover - depends on the build environment
    _native = None


def has_native_core() -> bool:
    """Return ``True`` when the compiled Rust core is available."""
    return _native is not None


def _checked_dimension(name: str, value: float) -> float:
    try:
        dimension = float(value)
    except (TypeError, ValueError):
        raise TypeError(
            "{0} must be a real number, got {1!r}".format(name, value)
        ) from None
    if not math.isfinite(dimension):
        raise ValueError("{0} must be finite, got {1!r}".format(name, value))
    if dimension <= 0.0:
        raise ValueError("{0} must be > 0, got {1!r}".format(name, value))
    return dimension


def get_box_vertices(width: float, height: float) -> List[Tuple[float, float]]:
    """Return the corners of a ``width`` x ``height`` rectangle (mm).

    Corners are ordered counter-clockwise starting at the origin::

        (0, 0), (width, 0), (width, height), (0, height)

    Raises:
        TypeError: if a dimension is not a real number.
        ValueError: if a dimension is non-finite, zero or negative.
    """
    checked_width = _checked_dimension("width", width)
    checked_height = _checked_dimension("height", height)

    if _native is not None:
        return _native.get_box_vertices(checked_width, checked_height)

    return [
        (0.0, 0.0),
        (checked_width, 0.0),
        (checked_width, checked_height),
        (0.0, checked_height),
    ]
