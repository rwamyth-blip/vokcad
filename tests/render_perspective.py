"""Render a DXF to PNG, optionally showing the hidden-surface mask layers.

The TANDEM.3 perspective stores its roof occlusion masks on the ``P-MASK`` layer,
which the writer leaves switched off so the DXF stays a clean wireframe. This
script turns that layer on for the plot, so the PNG reads as a solid perspective.

    python tests/render_perspective.py <in.dxf> <out.png> [--masks]
"""

from __future__ import annotations

import sys

import ezdxf
from ezdxf.addons.drawing import matplotlib as mpl_backend

MASK_LAYERS = ("P-MASK",)


def render(src: str, dst: str, masks: bool = False) -> None:
    doc = ezdxf.readfile(src)
    for name in MASK_LAYERS:
        if name in doc.layers:
            layer = doc.layers.get(name)
            if masks:
                layer.on()
            else:
                layer.off()
    mpl_backend.qsave(
        doc.modelspace(),
        dst,
        bg="#FFFFFF",
        fg="#101418",
        dpi=180,
        size_inches=(13, 10),
    )


if __name__ == "__main__":
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    if len(args) != 2:
        raise SystemExit(__doc__)
    render(args[0], args[1], masks="--masks" in sys.argv)
    print("rendered", args[0], "->", args[1], "(masks on)" if "--masks" in sys.argv else "(wireframe)")
