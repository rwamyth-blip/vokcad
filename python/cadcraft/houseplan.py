"""Golden-ratio house plan in metres, drawn from the supplied reference sheet.

The reference sheet is a Thai architectural drawing on a 3 x 5 grid:

* columns **A** 4.00 m **B** 8.00 m **C** 4.00 m  -> 16.00 m overall
* rows **1** 4.00 **2** 13.00 **3** 4.00 **4** 2.50 **5** -> 23.50 m overall

The brief asks for the same plan with golden-ratio proportions.  The width is
kept (the grid modules are the design), the depth is extended to ``16 x phi`` and
every row coordinate is scaled by the same factor, so the 4/13/4/2.5 rhythm
survives: 4.41 / 14.32 / 4.41 / 2.75 m, total 25.889 m.  16 : 25.889 = 1 : 1.618.

Room names are English because the installed CADCraft stroke font has no Thai
glyphs; the DXF text itself is plain UTF-8 and a Thai-capable viewer will show
anything you retype in Thai.
"""

from __future__ import annotations

import math

import ezdxf
from ezdxf.enums import TextEntityAlignment

from .floorplan import LAYERS, _band, _setup_layers, _window

__all__ = ["build_golden_house", "PHI", "OVERALL_W", "OVERALL_D"]

# --- proportions -------------------------------------------------------------

PHI = (1.0 + math.sqrt(5.0)) / 2.0        # 1.6180339887...

BASE_W = 16.00                            # 4.00 + 8.00 + 4.00
BASE_D = 23.50                            # 4.00 + 13.00 + 4.00 + 2.50

OVERALL_W = BASE_W
OVERALL_D = round(BASE_W * PHI, 4)         # 25.8885 m
SCALE_Y = OVERALL_D / BASE_D               # 1.101638...

INSUNITS_METRES = 6
EXT = 0.20                                 # exterior wall
INT = 0.10                                 # interior partition
DOOR = 0.90
WIN = 1.20

TXT = 0.30
TXT_SM = 0.22

# --- base-grid coordinates (metres, before the golden-ratio stretch) ---------

X = {"A": 0.0, "B": 4.0, "C": 12.0, "D": 16.0}
Y = {"5": 0.0, "4": 2.5, "3": 6.5, "2": 19.5, "1": 23.5}

# room bands, bottom-up, in base coordinates
BAND = {
    "front_out": (0.0, 2.5),        # carport / veranda / entry strip
    "bed1": (4.0, 10.5),
    "bed2": (10.5, 17.0),
    "bath1": (17.0, 20.0),
    "store_w": (20.0, 23.5),
    "living": (2.5, 12.0),
    "kitchen": (12.0, 19.5),
    "dining": (19.5, 23.5),
    "hall": (2.5, 10.0),
    "bed3": (10.0, 19.5),
    "bath2": (19.5, 23.5),
}


def sy(value: float) -> float:
    """Base-grid Y in stretched plan coordinates."""
    return value * SCALE_Y


def _hline(msp, y, x0, x1, thickness, openings=()):
    """Horizontal wall band, openings given in base Y-agnostic x metres."""
    bottom = sy(y)
    cursor = x0
    for start, end in sorted(openings):
        if start > cursor:
            _band(msp, cursor, bottom, start, bottom + thickness)
        cursor = max(cursor, end)
    if cursor < x1:
        _band(msp, cursor, bottom, x1, bottom + thickness)


def _vline(msp, x, y0, y1, thickness, openings=()):
    """Vertical wall band, openings given in base-Y metres."""
    left = x
    cursor = y0
    for start, end in sorted(openings):
        if start > cursor:
            _band(msp, left, sy(cursor), left + thickness, sy(start))
        cursor = max(cursor, end)
    if cursor < y1:
        _band(msp, left, sy(cursor), left + thickness, sy(y1))


def _win_h(msp, y, x0, x1, thickness):
    _window(msp, (x0, sy(y), x1, sy(y) + thickness), "x", x0, x1)


def _win_v(msp, x, y0, y1, thickness):
    _window(msp, (x, sy(y0), x + thickness, sy(y1)), "y", sy(y0), sy(y1))


def _door(msp, hinge, width, angle, sweep=-90.0):
    msp.add_line(hinge, _end(hinge, width, angle + sweep), dxfattribs={"layer": "A-DOOR"})
    msp.add_arc(
        center=hinge,
        radius=width,
        start_angle=angle,
        end_angle=angle + sweep,
        dxfattribs={"layer": "A-DOOR"},
    )


def _end(origin, length, angle_deg):
    rad = math.radians(angle_deg)
    return (origin[0] + length * math.cos(rad), origin[1] + length * math.sin(rad))


def _label(msp, text, at, height=TXT, layer="A-ANNO"):
    text = _TH.get(text, text) if _MODE["thai"] else text
    entity = msp.add_text(
        text,
        height=height,
        dxfattribs={"layer": layer, "style": _MODE["style"]},
    )
    entity.set_placement(at, align=TextEntityAlignment.MIDDLE_CENTER)


#: Room names in Thai, used when ``build_golden_house(..., thai=True)``.
_TH = {
    "BEDROOM 1": "ห้องนอน 1",
    "BEDROOM 2": "ห้องนอน 2",
    "BEDROOM 3": "ห้องนอน 3",
    "BATH 1": "ห้องน้ำ 1",
    "BATH 2": "ห้องน้ำ 2",
    "LIVING": "ห้องนั่งเล่น",
    "KITCHEN": "ห้องครัว",
    "DINING": "ห้องอาหาร",
    "STORE": "ห้องเก็บของ",
    "HALL": "โถงทางเดิน",
    "CARPORT": "ที่จอดรถ",
    "VERANDA": "เฉลียงหน้าบ้าน",
    "ENTRY": "ทางเข้า",
    "UP": "ขึ้น",
    "HOUSE PLAN - TYPE 1": "แบบบ้าน พิมพ์ 1",
    "UNITS: METRES   SCALE 1:75": "หน่วย: เมตร   มาตราส่วน 1:75",
}

#: Which text style and language the next build uses.
_MODE = {"thai": False, "style": "Standard"}


def _furn(msp, x0, y0, x1, y1):
    msp.add_lwpolyline(
        [(x0, sy(y0)), (x1, sy(y0)), (x1, sy(y1)), (x0, sy(y1))],
        close=True,
        dxfattribs={"layer": "A-FURN"},
    )


# --- the plan ----------------------------------------------------------------

def build_golden_house(filename, thai=False, font="leelawui.ttf"):
    """Write the golden-ratio plan to ``filename``.

    ``thai=True`` labels the rooms in Thai and points the text style at a
    TrueType font with Thai coverage (a Windows system font by default).
    """
    _MODE["thai"] = thai
    _MODE["style"] = "THAI" if thai else "Standard"

    doc = ezdxf.new("R2010", setup=True)
    doc.header["$INSUNITS"] = INSUNITS_METRES
    if thai:
        doc.styles.add("THAI", font=font)
    _setup_layers(doc)
    doc.layers.add("A-GRID", color=8, linetype="DASHDOT")
    msp = doc.modelspace()

    xa, xb, xc, xd = X["A"], X["B"], X["C"], X["D"]
    y5, y4, y3, y2, y1 = Y["5"], Y["4"], Y["3"], Y["2"], Y["1"]
    w, d = OVERALL_W, OVERALL_D

    # ---- exterior shell ----------------------------------------------------
    _hline(msp, y5, xa, xd, EXT, openings=[(7.20, 8.40), (13.00, 14.20)])
    _hline(msp, y1, xa, xd, EXT, openings=[(1.00, 2.20), (5.00, 6.20), (9.00, 10.20), (13.20, 14.40)])
    _vline(msp, xa, y5, y1, EXT, openings=[(5.00, 6.20), (8.00, 9.20), (11.50, 12.70), (15.00, 16.00)])
    _vline(msp, xd - EXT, y5, y1, EXT, openings=[(11.00, 12.20), (15.00, 16.20)])

    for a, b in [(1.00, 2.20), (5.00, 6.20), (9.00, 10.20), (13.20, 14.40)]:
        _win_h(msp, y1, a, b, EXT)
    for a, b in [(5.00, 6.20), (8.00, 9.20), (11.50, 12.70), (15.00, 16.00)]:
        _win_v(msp, xa, a, b, EXT)
    for a, b in [(11.00, 12.20), (15.00, 16.20)]:
        _win_v(msp, xd - EXT, a, b, EXT)
    for a, b in [(7.20, 8.40), (13.00, 14.20)]:
        _win_h(msp, y5, a, b, EXT)

    # ---- interior partitions ----------------------------------------------
    _vline(msp, xb, y4, y1, INT, openings=[(6.5, 7.4), (13.0, 13.9), (18.0, 18.9), (21.0, 21.9)])
    _vline(msp, xc, y4, y1, INT, openings=[(12.0, 12.9), (20.5, 21.4)])

    _hline(msp, y4, xa, xb, INT, openings=[(1.4, 2.6)])                 # carport | bed 1
    _hline(msp, BAND["bed1"][1], xa, xb, INT)                            # bed 1 | bed 2
    _hline(msp, BAND["bed2"][1], xa, xb, INT)                            # bed 2 | bath 1
    _hline(msp, BAND["bath1"][1], xa, xb, INT)                           # bath 1 | store

    _hline(msp, BAND["living"][0], xb, xd, INT, openings=[(7.20, 8.40), (13.00, 14.20)])
    _hline(msp, BAND["living"][1], xb, xc, INT, openings=[(8.20, 9.60)])
    _hline(msp, BAND["kitchen"][1], xb, xc, INT, openings=[(8.20, 9.60)])
    _hline(msp, BAND["hall"][1], xc, xd, INT, openings=[(13.40, 14.30)])
    _hline(msp, BAND["bed3"][1], xc, xd, INT, openings=[(13.40, 14.30)])

    # ---- doors (leaf + swing) ----------------------------------------------
    _door(msp, (8.40, sy(y4) + INT), DOOR, 180.0, -90.0)                 # living entrance
    _door(msp, (14.20, sy(y4) + INT), DOOR, 180.0, -90.0)                # east entry
    _door(msp, (xb + INT, sy(7.4)), DOOR, 90.0, 90.0)                    # bedroom 1
    _door(msp, (xb + INT, sy(13.9)), DOOR, 90.0, 90.0)                   # bedroom 2
    _door(msp, (xb + INT, sy(18.9)), DOOR, 90.0, 90.0)                   # bath 1
    _door(msp, (xb + INT, sy(21.9)), DOOR, 90.0, 90.0)                   # store
    _door(msp, (xc + INT, sy(12.9)), DOOR, 90.0, 90.0)                   # bedroom 3
    _door(msp, (xc + INT, sy(21.4)), DOOR, 90.0, 90.0)                   # bath 2

    # ---- stairs in the east hall ------------------------------------------
    sx0, sx1 = xc + 0.35, xd - EXT - 0.35
    sy0, sy1 = BAND["hall"][0] + 0.6, BAND["hall"][1] - 0.6
    treads = 10
    for step in range(treads + 1):
        y = sy0 + (sy1 - sy0) * step / treads
        msp.add_line((sx0, sy(y)), (sx1, sy(y)), dxfattribs={"layer": "A-STRS"})
    for x in (sx0, sx1):
        msp.add_line((x, sy(sy0)), (x, sy(sy1)), dxfattribs={"layer": "A-STRS"})
    _label(msp, "UP", ((sx0 + sx1) / 2, sy((sy0 + sy1) / 2)), height=TXT_SM)

    # ---- veranda, carport, entry slab -------------------------------------
    _furn(msp, xa, y5, xb, y4)                     # carport slab
    msp.add_lwpolyline(
        [(xa + 0.3, sy(y5) + 0.3), (xb - 0.3, sy(y5) + 0.3), (xb - 0.3, sy(y4) - 0.3), (xa + 0.3, sy(y4) - 0.3)],
        close=True,
        dxfattribs={"layer": "A-FURN"},
    )
    _label(msp, "CARPORT", ((xa + xb) / 2, sy((y5 + y4) / 2) + 0.10), height=TXT_SM)
    _furn(msp, xb, y5, xc, y4)                     # front veranda
    for step in range(3):                          # entry steps
        y = sy(y5) - 0.28 * (step + 1)
        msp.add_line((8.0, y), (9.6, y), dxfattribs={"layer": "A-PORCH"})
    _label(msp, "VERANDA", ((xb + xc) / 2, sy((y5 + y4) / 2) + 0.10), height=TXT_SM)
    _furn(msp, xc, y5, xd, y4)
    _label(msp, "ENTRY", ((xc + xd) / 2, sy((y5 + y4) / 2) + 0.10), height=TXT_SM)

    # ---- furniture ---------------------------------------------------------
    _furn(msp, 0.25, 5.20, 1.85, 8.40); _furn(msp, 0.25, 8.40, 1.85, 9.00)    # bed 1
    _furn(msp, 0.25, 11.30, 1.85, 14.50); _furn(msp, 0.25, 14.50, 1.85, 15.10)  # bed 2
    msp.add_lwpolyline(
        [(0.40, sy(17.35)), (1.40, sy(17.35)), (1.40, sy(18.45)), (0.40, sy(18.45))],
        close=True, dxfattribs={"layer": "A-FURN"},
    )                                                                          # bath 1 tub
    _furn(msp, 5.00, 13.10, 11.00, 13.80)                                      # kitchen counter
    _furn(msp, 10.30, 13.80, 11.00, 18.80)
    msp.add_circle((6.20, sy(13.45)), 0.18, dxfattribs={"layer": "A-FURN"})    # sink
    _furn(msp, 6.00, 20.30, 10.00, 21.70)                                      # dining table
    _furn(msp, 4.60, 4.60, 8.00, 6.00)                                         # sofa
    _furn(msp, 9.40, 9.40, 11.60, 11.20)                                       # tv unit
    _furn(msp, 13.40, 11.20, 15.20, 14.40)                                     # bed 3

    # ---- room labels -------------------------------------------------------
    cx_w, cx_c, cx_e = (xa + xb) / 2, (xb + xc) / 2, (xc + xd) / 2

    _label(msp, "BEDROOM 1", (2.95, sy(7.30)))
    _label(msp, "4.00 x 6.50", (2.95, sy(7.30) - 0.30), height=TXT_SM)
    _label(msp, "BEDROOM 2", (2.95, sy(13.40)))
    _label(msp, "4.00 x 6.50", (2.95, sy(13.40) - 0.30), height=TXT_SM)
    _label(msp, "BATH 1", (2.80, sy(18.60)))
    _label(msp, "STORE", (2.20, sy(21.60)))
    _label(msp, "LIVING", (6.10, sy(8.60)))
    _label(msp, "8.00 x 9.50", (6.10, sy(8.60) - 0.30), height=TXT_SM)
    _label(msp, "KITCHEN", (7.40, sy(16.20)))
    _label(msp, "8.00 x 7.50", (7.40, sy(16.20) - 0.30), height=TXT_SM)
    _label(msp, "DINING", (8.00, sy(22.40)))
    _label(msp, "BEDROOM 3", (14.00, sy(16.60)))
    _label(msp, "4.00 x 9.50", (14.00, sy(16.60) - 0.30), height=TXT_SM)
    _label(msp, "BATH 2", (14.00, sy(21.30)))
    _label(msp, "HALL", (14.30, sy(3.40)), height=TXT_SM)

    # ---- structural grid ---------------------------------------------------
    def grid_x(x, letter):
        msp.add_line((x, -1.2), (x, sy(y1) + 1.2), dxfattribs={"layer": "A-GRID"})
        msp.add_circle((x, -1.8), 0.42, dxfattribs={"layer": "A-GRID"})
        _label(msp, letter, (x, -1.8), height=TXT_SM, layer="A-GRID")

    def grid_y(y, number):
        msp.add_line((-1.2, sy(y)), (w + 1.2, sy(y)), dxfattribs={"layer": "A-GRID"})
        msp.add_circle((w + 1.8, sy(y)), 0.42, dxfattribs={"layer": "A-GRID"})
        _label(msp, number, (w + 1.8, sy(y)), height=TXT_SM, layer="A-GRID")

    for letter, gx in (("A", xa), ("B", xb), ("C", xc)):
        grid_x(gx, letter)
    for number, gy in (("1", y1), ("2", y2), ("3", y3), ("4", y4), ("5", y5)):
        grid_y(gy, number)

    # ---- dimensions --------------------------------------------------------
    dim = doc.dimstyles.add("ARCH", dxfattribs={"dimtxt": TXT_SM, "dimasz": 0.12})
    for attr, value in {
        "dimscale": 1.0, "dimexe": 0.12, "dimexo": 0.08, "dimgap": 0.08,
        "dimdec": 2, "dimlunit": 2,
    }.items():
        setattr(dim.dxf, attr, value)

    msp.add_linear_dim(
        base=(0, -3.2), p1=(xa, sy(y5)), p2=(xd, sy(y5)), dimstyle="ARCH",
        dxfattribs={"layer": "A-DIMS"},
    ).render()
    msp.add_linear_dim(
        base=(xd + 3.2, 0), p1=(xd, sy(y1)), p2=(xd, sy(y5)), angle=90, dimstyle="ARCH",
        dxfattribs={"layer": "A-DIMS"},
    ).render()

    # ---- title block -------------------------------------------------------
    tb = [(-1.2, -8.6), (w + 2.4, -8.6), (w + 2.4, -5.2), (-1.2, -5.2)]
    msp.add_lwpolyline(tb, close=True, dxfattribs={"layer": "A-ANNO"})
    for y in (-6.5, -7.4):
        msp.add_line((-1.2, y), (w + 2.4, y), dxfattribs={"layer": "A-ANNO"})
    _label(msp, "HOUSE PLAN - TYPE 1", (w / 2, -5.85), height=TXT_SM)
    _label(msp, "UNITS: METRES   SCALE 1:75", (w / 2, -6.95), height=TXT_SM)
    _label(
        msp,
        "GOLDEN RATIO 1 : %.3f   -   %.2f x %.2f m" % (PHI, OVERALL_W, OVERALL_D),
        (w / 2, -7.85),
        height=TXT_SM,
    )

    doc.saveas(filename)
    return filename


if __name__ == "__main__":
    import sys

    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    thai = "--thai" in sys.argv
    target = args[0] if args else "golden_house.dxf"
    print("Created", build_golden_house(target, thai=thai))
