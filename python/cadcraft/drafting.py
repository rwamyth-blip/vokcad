"""Drafting: turn cadcraft geometry into DXF drawings."""

from __future__ import annotations

import ezdxf

from ._geometry import get_box_vertices

__all__ = ["generate_blueprint", "DEFAULT_FILENAME", "INSUNITS_MILLIMETERS"]

DEFAULT_FILENAME = "test_draft.dxf"

#: DXF ``$INSUNITS`` value for millimetres.
INSUNITS_MILLIMETERS = 4


def generate_blueprint(width: float, height: float, filename: str = DEFAULT_FILENAME) -> str:
    """Write a closed ``width`` x ``height`` rectangle (mm) to ``filename``.

    The drawing is a DXF R2010 file with ``$INSUNITS`` set to millimetres and a
    single closed ``LWPOLYLINE`` for the outline.

    Args:
        width: Rectangle width in millimetres, must be > 0.
        height: Rectangle height in millimetres, must be > 0.
        filename: Destination DXF path.

    Returns:
        The path that was written.

    Raises:
        TypeError: if a dimension is not a real number.
        ValueError: if a dimension is non-finite, zero or negative.
    """
    vertices = get_box_vertices(width, height)

    doc = ezdxf.new(dxfversion="R2010")
    doc.header["$INSUNITS"] = INSUNITS_MILLIMETERS
    msp = doc.modelspace()
    msp.add_lwpolyline(vertices, close=True)
    doc.saveas(filename)
    return filename


if __name__ == "__main__":  # python -m cadcraft.drafting [width] [height] [file]
    import sys

    args = sys.argv[1:]
    w = float(args[0]) if len(args) > 0 else 150.0
    h = float(args[1]) if len(args) > 1 else 80.0
    out = args[2] if len(args) > 2 else DEFAULT_FILENAME
    print("Created " + generate_blueprint(w, h, out))
