"""Render a DXF draft to PNG for visual inspection.

This is a dev helper, not a test.  It needs matplotlib and Pillow:

    .\\.venv-test\\Scripts\\python.exe -m pip install matplotlib pillow

Usage:
    python tests\\render_draft.py <input.dxf> <output.png>
"""

from __future__ import annotations

import sys

import ezdxf
from ezdxf.addons.drawing import matplotlib as mpl_backend


def render(src: str, dst: str) -> None:
    doc = ezdxf.readfile(src)
    mpl_backend.qsave(
        doc.modelspace(),
        dst,
        bg="#FFFFFF",
        fg="#101418",
        dpi=120,
        size_inches=(8, 4.5),
    )


if __name__ == "__main__":
    if len(sys.argv) != 3:
        raise SystemExit(__doc__)
    render(sys.argv[1], sys.argv[2])
    print("rendered", sys.argv[1], "->", sys.argv[2])
