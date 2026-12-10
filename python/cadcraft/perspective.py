"""Perspective view of the TANDEM.3 compound, drawn from the site plan.

The reference sheet puts an isometric rendering above a floor plan: three round
pods under ribbed conical roofs, joined by curved decks and railings, with
octagonal courts on the terraces.  This module rebuilds that as real 3D geometry
and projects it through a pinhole camera.

Hidden surfaces are handled the cheap way that suits a line drawing: each pod is
drawn back to front, and a white mask of its roof silhouette is filled in before
its own roof lines go on top.  Surfaces facing away from the camera are culled
outright, so a cone does not show its far ribs through the shell.

Everything is in metres.

    python -m cadcraft.perspective out.dxf
    cadcraft.build_tandem_perspective("out.dxf")
"""

from __future__ import annotations

import math

import ezdxf
from ezdxf.enums import TextEntityAlignment

__all__ = ["build_tandem_perspective", "Camera"]

# --- 3D helpers --------------------------------------------------------------

Vec = tuple[float, float, float]


def sub(a: Vec, b: Vec) -> Vec:
    return (a[0] - b[0], a[1] - b[1], a[2] - b[2])


def cross(a: Vec, b: Vec) -> Vec:
    return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])


def dot(a: Vec, b: Vec) -> float:
    return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]


def norm(a: Vec) -> Vec:
    length = math.sqrt(dot(a, a)) or 1.0
    return (a[0] / length, a[1] / length, a[2] / length)


class Camera:
    """Pinhole camera: eye, look-at target, field of view."""

    def __init__(self, eye: Vec, target: Vec, fov_deg: float = 34.0, up: Vec = (0, 0, 1)):
        self.eye = eye
        self.forward = norm(sub(target, eye))
        right = cross(self.forward, up)
        self.right = norm(right)
        self.up = cross(self.right, self.forward)
        self.focal = 1.0 / math.tan(math.radians(fov_deg) / 2.0)

    def project(self, p: Vec):
        d = sub(p, self.eye)
        depth = dot(d, self.forward)
        if depth <= 0.05:
            return None
        return (self.focal * dot(d, self.right) / depth,
                self.focal * dot(d, self.up) / depth,
                depth)

    def faces(self, point: Vec, normal: Vec) -> bool:
        return dot(normal, sub(self.eye, point)) > 0.0

    def depth(self, p: Vec) -> float:
        return dot(sub(p, self.eye), self.forward)


LAYERS = [
    ("P-GROUND", 8),
    ("P-DECK", 7),
    ("P-WALL", 7),
    ("P-ROOF", 7),
    ("P-RAIL", 8),
    ("P-CORE", 7),
    ("P-MASK", 255),
    ("P-ANNO", 7),
]


# --- scene -------------------------------------------------------------------

class Pod:
    """One round pod: its line work, the roof mask, and its distance."""

    def __init__(self, name: str, center: Vec, depth: float):
        self.name = name
        self.center = center
        self.depth = depth
        self.lines: list[tuple[Vec, Vec, str]] = []
        self.roof: list[tuple[Vec, Vec, str]] = []
        self.mask: list[Vec] = []

    def line(self, a: Vec, b: Vec, layer: str) -> None:
        self.lines.append((a, b, layer))


def _radial(center: Vec, radius: float, angle: float, z: float) -> Vec:
    return (center[0] + radius * math.cos(angle), center[1] + radius * math.sin(angle), z)


def _normal(angle: float) -> Vec:
    return (math.cos(angle), math.sin(angle), 0.0)


def build_pod(cam: Camera, name: str, center: Vec, radius: float, wall_h: float,
              roof_h: float, deck_r: float, z0: float, ribs: int = 28,
              mullions: int = 26, posts: int = 22) -> Pod:
    pod = Pod(name, center, cam.depth((center[0], center[1], z0 + wall_h * 0.5)))
    top = z0 + wall_h
    apex = top + roof_h
    oculus_r = radius * 0.24

    def front(angle: float, z: float, r: float = radius) -> bool:
        return cam.faces(_radial(center, r, angle, z), _normal(angle))

    # --- deck + railing (ground level, drawn before the mask) --------------
    for z in (z0 - 0.30, z0):
        for i in range(72):
            a0 = 2.0 * math.pi * i / 72
            a1 = 2.0 * math.pi * (i + 1) / 72
            pod.line(_radial(center, deck_r, a0, z), _radial(center, deck_r, a1, z), "P-DECK")
    for i in range(posts):
        angle = 2.0 * math.pi * i / posts
        if not front(angle, z0, deck_r):
            continue
        pod.line(_radial(center, deck_r, angle, z0 - 0.30),
                 _radial(center, deck_r, angle, z0 + 1.0), "P-RAIL")
    for z in (z0 + 0.5, z0 + 1.0):
        for i in range(72):
            a0 = 2.0 * math.pi * i / 72
            a1 = 2.0 * math.pi * (i + 1) / 72
            if front(a0, z, deck_r) and front(a1, z, deck_r):
                pod.line(_radial(center, deck_r, a0, z), _radial(center, deck_r, a1, z), "P-RAIL")

    # --- wall ---------------------------------------------------------------
    for i in range(mullions):
        angle = 2.0 * math.pi * i / mullions
        if front(angle, z0 + wall_h * 0.5):
            pod.line(_radial(center, radius, angle, z0), _radial(center, radius, angle, top), "P-WALL")
    for z, layer in ((z0, "P-CORE"), (z0 + wall_h * 0.30, "P-WALL"),
                     (z0 + wall_h * 0.82, "P-WALL"), (top, "P-CORE")):
        for i in range(72):
            a0 = 2.0 * math.pi * i / 72
            a1 = 2.0 * math.pi * (i + 1) / 72
            if front(a0, z) and front(a1, z):
                pod.line(_radial(center, radius, a0, z), _radial(center, radius, a1, z), layer)

    # --- roof silhouette mask ----------------------------------------------
    base = [_radial(center, radius, 2.0 * math.pi * i / 72, top) for i in range(72)]
    oculus = [_radial(center, oculus_r, 2.0 * math.pi * i / 24, apex) for i in range(24)]
    pod.mask = base + oculus

    # --- roof ribs, rings ---------------------------------------------------
    for i in range(ribs):
        angle = 2.0 * math.pi * i / ribs
        if front(angle, top + roof_h * 0.5):
            pod.roof.append((_radial(center, radius, angle, top),
                             _radial(center, oculus_r, angle, apex), "P-ROOF"))
    for i in range(72):
        a0 = 2.0 * math.pi * i / 72
        a1 = 2.0 * math.pi * (i + 1) / 72
        if front(a0, top) and front(a1, top):
            pod.roof.append((_radial(center, radius * 1.02, a0, top),
                             _radial(center, radius * 1.02, a1, top), "P-ROOF"))
    for i in range(24):
        a0 = 2.0 * math.pi * i / 24
        a1 = 2.0 * math.pi * (i + 1) / 24
        pod.roof.append((_radial(center, oculus_r, a0, apex),
                         _radial(center, oculus_r, a1, apex), "P-ROOF"))
    return pod


def octagon(scene_lines: list, cam: Camera, center: Vec, r: float, height: float,
            inner: float = 0.55, z0: float = 0.0) -> None:
    def corner(k: int, radius: float, z: float) -> Vec:
        a = math.radians(22.5 + 45 * k)
        return (center[0] + radius * math.cos(a), center[1] + radius * math.sin(a), z)

    for k in range(8):
        a0, a1 = corner(k, r, z0), corner((k + 1) % 8, r, z0)
        scene_lines.append((a0, a1, "P-GROUND"))
        scene_lines.append((a0, (a0[0], a0[1], z0 + height), "P-GROUND"))
        scene_lines.append(((a0[0], a0[1], z0 + height), (a1[0], a1[1], z0 + height), "P-GROUND"))
        i0, i1 = corner(k, r * inner, z0 + 0.05), corner((k + 1) % 8, r * inner, z0 + 0.05)
        scene_lines.append((i0, i1, "P-GROUND"))


def boardwalk(scene_lines: list, points: list[Vec], width: float, layer: str = "P-DECK") -> None:
    left, right = [], []
    for i, p in enumerate(points):
        nxt = points[min(i + 1, len(points) - 1)]
        prv = points[max(i - 1, 0)]
        tx, ty = nxt[0] - prv[0], nxt[1] - prv[1]
        length = math.hypot(tx, ty) or 1.0
        nx, ny = -ty / length, tx / length
        left.append((p[0] + nx * width / 2, p[1] + ny * width / 2, p[2]))
        right.append((p[0] - nx * width / 2, p[1] - ny * width / 2, p[2]))
    for i in range(len(points) - 1):
        scene_lines.append((left[i], left[i + 1], layer))
        scene_lines.append((right[i], right[i + 1], layer))
    for i in range(0, len(points) - 1, 2):
        scene_lines.append((left[i], right[i], layer))


# --- build -------------------------------------------------------------------

def build_tandem_perspective(filename: str, width_mm: float = 420.0) -> str:
    cam = Camera(eye=(78.0, -52.0, 44.0), target=(26.0, 24.0, 5.0), fov_deg=36.0)

    ground: list = []
    pods = [
        build_pod(cam, "A", (30.0, 26.0, 0.0), radius=7.0, wall_h=3.4, roof_h=4.2,
                  deck_r=9.2, z0=0.0, ribs=34, mullions=30, posts=26),
        build_pod(cam, "B", (11.0, 34.0, 0.0), radius=5.0, wall_h=3.0, roof_h=3.4,
                  deck_r=6.8, z0=0.0, ribs=26, mullions=24, posts=20),
        build_pod(cam, "C", (17.0, 6.0, -1.2), radius=4.2, wall_h=2.6, roof_h=2.8,
                  deck_r=5.8, z0=-1.2, ribs=22, mullions=20, posts=16),
    ]

    # site boundary and terrace edges, drawn first so the pods mask over them
    for radius, squash, z in ((36.0, 0.80, -0.95), (27.0, 0.72, -0.90)):
        for i in range(96):
            a0 = 2.0 * math.pi * i / 96
            a1 = 2.0 * math.pi * (i + 1) / 96
            ground.append((
                (26.0 + radius * math.cos(a0), 22.0 + radius * squash * math.sin(a0), z),
                (26.0 + radius * math.cos(a1), 22.0 + radius * squash * math.sin(a1), z),
                "P-GROUND",
            ))

    # boardwalks between the pods (the "tandem" link of the plan)
    link = []
    for i in range(13):
        t = i / 12.0
        link.append((11.0 + 19.0 * t, 34.0 - 8.0 * t + 2.4 * math.sin(math.pi * t), 0.0))
    boardwalk(ground, link, 2.4)

    lower = []
    for i in range(11):
        t = i / 10.0
        lower.append((22.0 - 6.0 * t - 5.0 * math.sin(math.pi * t),
                      18.0 - 11.0 * t, -0.6))
    boardwalk(ground, lower, 2.6)

    octagon(ground, cam, (48.0, 16.0, -0.4), r=6.2, height=0.7)
    octagon(ground, cam, (33.0, 52.0, -0.4), r=3.2, height=0.5)
    octagon(ground, cam, (46.0, 4.0, -0.4), r=2.4, height=0.4)

    # --- project -------------------------------------------------------------
    def proj(p):
        return cam.project(p)

    def sheet_map():
        pts = []
        for a, b, _ in ground:
            for p in (proj(a), proj(b)):
                if p:
                    pts.append(p)
        for pod in pods:
            for a, b, _ in pod.lines + pod.roof:
                for p in (proj(a), proj(b)):
                    if p:
                        pts.append(p)
        xs = [p[0] for p in pts]
        ys = [p[1] for p in pts]
        span = max(max(xs) - min(xs), (max(ys) - min(ys)) * 1.35)
        scale = width_mm / span
        cx, cy = (max(xs) + min(xs)) / 2.0, (max(ys) + min(ys)) / 2.0
        return lambda p: ((p[0] - cx) * scale + width_mm * 0.52,
                          (p[1] - cy) * scale + width_mm * 0.42)

    to_sheet = sheet_map()

    doc = ezdxf.new("R2010", setup=True)
    doc.header["$INSUNITS"] = 6
    for name, color in LAYERS:
        doc.layers.add(name, color=color)
    # The roof masks hide the far side of each cone.  They live on a layer that is
    # switched off, so the delivered DXF is a clean wireframe and a renderer that
    # fills hatches above lines (CADCraft does) still shows the ribs.  Turn the
    # layer on to plot with hidden surfaces.
    doc.layers.get("P-MASK").off()
    msp = doc.modelspace()

    def draw_line(a, b, layer):
        pa, pb = proj(a), proj(b)
        if pa and pb:
            msp.add_line(to_sheet(pa), to_sheet(pb), dxfattribs={"layer": layer})

    def draw_mask(points):
        projected = [to_sheet(p) for p in (proj(q) for q in points) if p]
        if len(projected) < 3:
            return
        hatch = msp.add_hatch(color=255, dxfattribs={"layer": "P-MASK"})
        hatch.set_solid_fill(color=255)
        hatch.paths.add_polyline_path(projected, is_closed=True)

    # ground work first
    for a, b, layer in ground:
        draw_line(a, b, layer)

    # pods back to front: body, white roof mask, then the roof line work
    for pod in sorted(pods, key=lambda p: -p.depth):
        for a, b, layer in pod.lines:
            draw_line(a, b, layer)
        draw_mask(pod.mask)
        for a, b, layer in pod.roof:
            draw_line(a, b, layer)

    # title block, upper left, clear of the drawing
    msp.add_text("TANDEM.3", height=11.0, dxfattribs={"layer": "P-ANNO"}).set_placement(
        (8.0, width_mm * 0.88), align=TextEntityAlignment.LEFT)
    msp.add_text("3 BEDS + 2 BATH", height=6.0, dxfattribs={"layer": "P-ANNO"}).set_placement(
        (8.0, width_mm * 0.82), align=TextEntityAlignment.LEFT)
    msp.add_text("BASEMENT + LOFT", height=6.0, dxfattribs={"layer": "P-ANNO"}).set_placement(
        (8.0, width_mm * 0.765), align=TextEntityAlignment.LEFT)
    msp.add_text("PERSPECTIVE  -  UNITS: METRES", height=3.6,
                 dxfattribs={"layer": "P-ANNO"}).set_placement(
        (8.0, width_mm * 0.10), align=TextEntityAlignment.LEFT)

    doc.saveas(filename)
    return filename


if __name__ == "__main__":
    import sys

    target = sys.argv[1] if len(sys.argv) > 1 else "tandem3.dxf"
    print("Created", build_tandem_perspective(target))
