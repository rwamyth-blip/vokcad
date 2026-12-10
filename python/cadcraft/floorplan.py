"""Floor-plan drafting for cadcraft.

Builds a walled architectural plan: exterior and interior walls with real
openings, door leaves with swing arcs, window symbols, room labels, stairs and a
covered porch.

Units are **metres** (DXF ``$INSUNITS`` 6). The reference plan is an imperial
drawing, so the room sizes are converted here by name (``FT``/``IN``) and the
labels quote the rounded metric equivalent.

The layout reproduces the supplied reference plan: BEDROOM 2 / BATHROOM /
MASTER BED on the west, KITCHEN above LIVING ROOM on the east, stairs and FOYER
in the middle, covered porch across the front.
"""

from __future__ import annotations

import math

import ezdxf
from ezdxf.enums import TextEntityAlignment

__all__ = ["build_reference_house", "LAYERS", "INSUNITS_METRES"]

# --- units -------------------------------------------------------------------

FT = 0.3048      # 1 foot in metres
IN = 0.0254      # 1 inch in metres
INSUNITS_METRES = 6


def i(inches: float) -> float:
    """Inches to metres."""
    return inches * IN


def ft(feet: float, inches: float = 0.0) -> float:
    """Feet (plus inches) to metres."""
    return feet * FT + inches * IN


# --- plan constants (metres) -------------------------------------------------

WIDTH = ft(36)                  # 36'-0" overall  -> 10.9728 m
DEPTH = ft(32)                  # 32'-0" overall  ->  9.7536 m
EXT = i(6)                      # exterior wall    ->  0.1524 m
INT = i(3.5)                    # interior wall    ->  0.0889 m
DOOR = i(36)                    # door opening     ->  0.9144 m
WIN = i(36)                     # window opening

TXT = i(13)                     # room label height   -> 0.3302 m
TXT_SMALL = i(9)                # size label height   -> 0.2286 m

LAYERS = {
    "A-WALL": (7, "Continuous", 0.50),
    "A-DOOR": (30, "Continuous", 0.25),
    "A-GLAZ": (140, "Continuous", 0.25),
    "A-STRS": (7, "Continuous", 0.18),
    "A-AREA": (7, "Continuous", 0.13),
    "A-FURN": (8, "Continuous", 0.13),
    "A-ANNO": (7, "Continuous", 0.18),
    "A-DIMS": (8, "Continuous", 0.18),
    "A-PORCH": (94, "Continuous", 0.13),
}


def _setup_layers(doc):
    for name, (color, linetype, weight) in LAYERS.items():
        layer = doc.layers.add(name, color=color, linetype=linetype)
        layer.dxf.lineweight = int(weight * 100)


def _band(msp, x0, y0, x1, y1, layer="A-WALL"):
    """A wall footprint as a closed rectangle."""
    msp.add_lwpolyline(
        [(x0, y0), (x1, y0), (x1, y1), (x0, y1)],
        close=True,
        dxfattribs={"layer": layer},
    )


def _segment(msp, rect, axis, a, b):
    x0, y0, x1, y1 = rect
    if axis == "x":
        _band(msp, a, y0, b, y1)
    else:
        _band(msp, x0, a, x1, b)


def _run(msp, rect, axis, openings):
    """One wall band with gaps for ``openings`` given as (start, end) pairs."""
    x0, y0, x1, y1 = rect
    low, high = (x0, x1) if axis == "x" else (y0, y1)
    cursor = low
    for start, end in sorted(openings):
        if start > cursor:
            _segment(msp, rect, axis, cursor, start)
        cursor = max(cursor, end)
    if cursor < high:
        _segment(msp, rect, axis, cursor, high)


def _window(msp, rect, axis, a, b):
    """Three glass lines across the opening (outer face, centre, inner face)."""
    x0, y0, x1, y1 = rect
    inset = i(1)
    if axis == "x":
        for y in (y0 + inset, (y0 + y1) / 2.0, y1 - inset):
            msp.add_line((a, y), (b, y), dxfattribs={"layer": "A-GLAZ"})
    else:
        for x in (x0 + inset, (x0 + x1) / 2.0, x1 - inset):
            msp.add_line((x, a), (x, b), dxfattribs={"layer": "A-GLAZ"})


def _door(msp, hinge, width, closed_angle, sweep=90.0):
    """Door leaf drawn open by ``sweep`` degrees, plus its swing arc."""
    rad = math.radians(closed_angle + sweep)
    leaf_end = (hinge[0] + width * math.cos(rad), hinge[1] + width * math.sin(rad))
    msp.add_line(hinge, leaf_end, dxfattribs={"layer": "A-DOOR"})
    msp.add_arc(
        center=hinge,
        radius=width,
        start_angle=closed_angle,
        end_angle=closed_angle + sweep,
        dxfattribs={"layer": "A-DOOR"},
    )


def _label(msp, text, at, height=TXT, align=TextEntityAlignment.MIDDLE_CENTER, layer="A-ANNO"):
    entity = msp.add_text(text, height=height, dxfattribs={"layer": layer, "style": "Standard"})
    entity.set_placement(at, align=align)
    return entity


# --- the reference house -----------------------------------------------------

def build_reference_house(filename):
    """Write the reference floor plan in metres to ``filename``."""
    doc = ezdxf.new("R2010", setup=True)
    doc.header["$INSUNITS"] = INSUNITS_METRES
    _setup_layers(doc)
    msp = doc.modelspace()

    w, d = WIDTH, DEPTH
    inner_right = w - EXT
    inner_top = d - EXT

    # ---- exterior shell -----------------------------------------------------
    _run(msp, (0, 0, w, EXT), "x", [(i(180), i(216))])
    _run(
        msp,
        (0, d - EXT, w, d),
        "x",
        [(i(30), i(66)), (i(96), i(132)), (i(250), i(290)), (i(320), i(360))],
    )
    _run(msp, (0, 0, EXT, d), "y", [(i(40), i(76)), (i(100), i(136)), (i(180), i(216))])
    _run(
        msp,
        (w - EXT, 0, w, d),
        "y",
        [(i(60), i(96)), (i(140), i(176)), (i(300), i(340))],
    )

    for a, b in [(i(30), i(66)), (i(96), i(132)), (i(250), i(290)), (i(320), i(360))]:
        _window(msp, (0, d - EXT, w, d), "x", a, b)
    for a, b in [(i(40), i(76)), (i(100), i(136)), (i(180), i(216))]:
        _window(msp, (0, 0, EXT, d), "y", a, b)
    for a, b in [(i(60), i(96)), (i(140), i(176)), (i(300), i(340))]:
        _window(msp, (w - EXT, 0, w, d), "y", a, b)

    # ---- west partitions (bedroom 2 / bath / master) ------------------------
    west_face = i(138)
    _run(
        msp,
        (west_face, EXT, west_face + INT, inner_top),
        "y",
        [(i(60), i(96)), (i(190), i(226)), (i(300), i(336))],
    )
    _band(msp, EXT, i(150), west_face, i(150) + INT)          # master | bath
    _band(msp, EXT, i(254.5), west_face, i(254.5) + INT)      # bath | bedroom 2

    # ---- east partitions (kitchen / living) --------------------------------
    kitchen_left = i(218)
    living_left = i(254)
    _run(
        msp,
        (kitchen_left, i(194.5), kitchen_left + INT, inner_top),
        "y",
        [(i(220), i(280))],
    )
    _run(msp, (living_left, EXT, living_left + INT, i(190)), "y", [(i(60), i(120))])
    _run(msp, (kitchen_left, i(190), inner_right, i(190) + i(4.5)), "x", [(i(240), i(276))])

    # ---- doors (leaf + swing) ----------------------------------------------
    _door(msp, (i(216), EXT), DOOR, 90.0, 90.0)                  # front door
    _door(msp, (west_face + INT, i(96)), DOOR, 180.0, -90.0)     # master bed
    _door(msp, (west_face + INT, i(190)), DOOR, 0.0, 90.0)       # bath
    _door(msp, (west_face + INT, i(336)), DOOR, 180.0, -90.0)    # bedroom 2

    # ---- stairs -------------------------------------------------------------
    stair_x0, stair_x1 = i(150), i(210)
    stair_y0, stair_y1 = i(210), i(330)
    steps = 11
    for step in range(steps + 1):
        y = stair_y0 + (stair_y1 - stair_y0) * step / steps
        msp.add_line((stair_x0, y), (stair_x1, y), dxfattribs={"layer": "A-STRS"})
    msp.add_line((stair_x0, stair_y0), (stair_x0, stair_y1), dxfattribs={"layer": "A-STRS"})
    msp.add_line((stair_x1, stair_y0), (stair_x1, stair_y1), dxfattribs={"layer": "A-STRS"})
    _label(msp, "UP", ((stair_x0 + stair_x1) / 2, stair_y1 - i(16)), height=TXT_SMALL)

    # ---- porch --------------------------------------------------------------
    porch_top = 0.0
    porch_bottom = -i(72)
    msp.add_lwpolyline(
        [(i(120), porch_bottom), (w, porch_bottom), (w, porch_top), (i(120), porch_top)],
        close=True,
        dxfattribs={"layer": "A-PORCH"},
    )
    for board in range(9):
        y = porch_bottom + i(8) * board
        msp.add_line((i(120), y), (w, y), dxfattribs={"layer": "A-PORCH"})
    for step in range(4):
        y = porch_bottom - i(12) * (step + 1)
        msp.add_line((i(240), y), (i(300), y), dxfattribs={"layer": "A-PORCH"})
    _label(msp, "FRONT COVERED PORCH", (i(273), -i(36)), height=i(12))

    # ---- furniture symbols ------------------------------------------------
    def furn(x0, y0, x1, y1):
        msp.add_lwpolyline(
            [(x0, y0), (x1, y0), (x1, y1), (x0, y1)],
            close=True,
            dxfattribs={"layer": "A-FURN"},
        )

    def rounded(x0, y0, x1, y1):
        points = [
            (x0 + i(6), y0), (x1 - i(6), y0), (x1, y0 + i(6)), (x1, y1 - i(6)),
            (x1 - i(6), y1), (x0 + i(6), y1), (x0, y1 - i(6)), (x0, y0 + i(6)),
        ]
        msp.add_lwpolyline(points, close=True, dxfattribs={"layer": "A-FURN"})

    # master bed (5'-0" x 6'-8") against the west wall
    furn(i(12), i(40), i(72), i(120))
    furn(i(12), i(112), i(72), i(120))                      # headboard
    # bedroom 2 bed
    furn(i(12), i(290), i(72), i(370))
    furn(i(12), i(362), i(72), i(370))
    # kitchen: worktop along the north wall and down the east wall
    furn(i(220), i(340), i(424), i(366))
    furn(i(400), i(196), i(424), i(340))
    msp.add_circle((i(300), i(353)), i(9), dxfattribs={"layer": "A-FURN"})   # sink
    furn(i(410), i(240), i(420), i(300))                                     # range
    # bathroom: tub, water closet, vanity
    rounded(i(12), i(162), i(84), i(196))
    furn(i(100), i(160), i(126), i(184))
    furn(i(12), i(224), i(60), i(246))
    # living room: sofa + coffee table
    furn(i(300), i(20), i(410), i(50))
    furn(i(320), i(60), i(390), i(78))
    # foyer mat
    furn(i(160), i(12), i(212), i(32))

    # ---- room labels (metric) ----------------------------------------------
    def m2(value):
        return "%.2f m" % value

    _label(msp, "BEDROOM 2", (i(72), i(330)))
    _label(msp, "%s x %s" % (m2(ft(11)), m2(ft(10))), (i(72), i(308)), height=TXT_SMALL)
    _label(msp, "BATHROOM", (i(72), i(204)))
    _label(msp, "MASTER BED", (i(72), i(78)))
    _label(msp, "%s x %s" % (m2(ft(11)), m2(ft(12))), (i(72), i(56)), height=TXT_SMALL)
    _label(msp, "KITCHEN", (i(322), i(300)))
    _label(msp, "%s x %s" % (m2(ft(17, 4)), m2(ft(15))), (i(322), i(278)), height=TXT_SMALL)
    _label(msp, "LIVING ROOM", (i(340), i(112)))
    _label(msp, "%s x %s" % (m2(ft(14, 4)), m2(ft(15, 4))), (i(340), i(90)), height=TXT_SMALL)
    _label(msp, "FOYER", (i(198), i(30)))
    _label(msp, "STAIRS", (i(180), i(196)), height=TXT_SMALL)

    # ---- dimensions (metres) ------------------------------------------------
    dim = doc.dimstyles.add("ARCH", dxfattribs={"dimtxt": TXT_SMALL, "dimasz": i(6)})
    for attr, value in {
        "dimscale": 1.0,
        "dimexe": i(6),
        "dimexo": i(4),
        "dimgap": i(4),
        "dimdec": 2,
        "dimlunit": 2,   # decimal
    }.items():
        setattr(dim.dxf, attr, value)

    msp.add_linear_dim(
        base=(0, -i(130)), p1=(0, 0), p2=(w, 0), dimstyle="ARCH",
        dxfattribs={"layer": "A-DIMS"},
    ).render()
    msp.add_linear_dim(
        base=(-i(70), 0), p1=(0, 0), p2=(0, d), angle=90, dimstyle="ARCH",
        dxfattribs={"layer": "A-DIMS"},
    ).render()

    doc.saveas(filename)
    return filename


if __name__ == "__main__":
    import sys

    target = sys.argv[1] if len(sys.argv) > 1 else "floor_plan.dxf"
    print("Created", build_reference_house(target))
