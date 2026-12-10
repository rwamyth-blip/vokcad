"""Regression tests for cadcraft geometry and drafting.

Runs under pytest *and* as a plain script::

    .\\.venv-test\\Scripts\\python.exe tests\\test_cadcraft.py
"""

from __future__ import annotations

import math
import os
import sys
import tempfile

import ezdxf

import cadcraft
from cadcraft import _geometry
from cadcraft.drafting import generate_blueprint

EXPECTED_150x80 = [(0.0, 0.0), (150.0, 0.0), (150.0, 80.0), (0.0, 80.0)]


def _raises(exc_type, fn, *args, **kwargs):
    """Assert ``fn(*args)`` raises ``exc_type``; works with or without pytest."""
    try:
        fn(*args, **kwargs)
    except exc_type:
        return
    except BaseException as exc:  # noqa: BLE001 - report the wrong type
        raise AssertionError(
            "expected {0.__name__}, got {1.__name__}: {2}".format(
                exc_type, type(exc), exc
            )
        ) from exc
    raise AssertionError("expected {0.__name__}, nothing raised".format(exc_type))


def _draft(width, height):
    """Generate a draft into a fresh temp file and return (path, document)."""
    directory = tempfile.mkdtemp(prefix="cadcraft_test_")
    path = os.path.join(directory, "draft.dxf")
    generate_blueprint(width, height, path)
    return path, ezdxf.readfile(path)


# --- geometry ---------------------------------------------------------------


def test_native_core_is_loaded():
    """The compiled Rust extension must be used, not the Python fallback."""
    assert _geometry._native is not None, "pure-Python fallback is active"
    assert str(_geometry._native.__file__).endswith((".pyd", ".so")), (
        _geometry._native.__file__
    )
    assert cadcraft.has_native_core() is True


def test_box_vertices_are_exact():
    assert cadcraft.get_box_vertices(150, 80) == EXPECTED_150x80


def test_box_vertices_are_floats():
    for point in cadcraft.get_box_vertices(150, 80):
        for coordinate in point:
            assert isinstance(coordinate, float), coordinate


def test_native_extension_agrees_with_public_api():
    """Calling the extension directly must match the validated API."""
    native = _geometry._native
    assert native.get_box_vertices(150.0, 80.0) == cadcraft.get_box_vertices(150, 80)


# --- the bug that motivated this suite: dead cadcraft.py ---------------------


def test_no_shadowing_python_module_in_package():
    """A cadcraft.py next to the .pyd would shadow the extension and recurse."""
    package_dir = os.path.dirname(cadcraft.__file__)
    assert not os.path.exists(os.path.join(package_dir, "cadcraft.py")), (
        "cadcraft.py is back: it shadows cadcraft.cp314-*.pyd and causes RecursionError"
    )
    assert cadcraft.cadcraft.__file__.endswith((".pyd", ".so")), cadcraft.cadcraft.__file__


def test_duplicate_drafting_module_removed():
    import importlib

    _raises(ImportError, importlib.import_module, "cadcraft.drafting_fixed")


def test_package_exports_public_api():
    assert hasattr(cadcraft, "generate_blueprint")
    assert hasattr(cadcraft, "get_box_vertices")
    assert cadcraft.__version__ == "0.1.0"


# --- validation -------------------------------------------------------------


def test_rejects_zero_dimensions():
    _raises(ValueError, cadcraft.get_box_vertices, 0, 10)
    _raises(ValueError, cadcraft.get_box_vertices, 10, 0)


def test_rejects_negative_dimensions():
    _raises(ValueError, cadcraft.get_box_vertices, -5, 10)
    _raises(ValueError, cadcraft.get_box_vertices, 10, -5)


def test_rejects_non_finite_dimensions():
    for bad in (math.nan, math.inf, -math.inf):
        _raises(ValueError, cadcraft.get_box_vertices, bad, 10)
        _raises(ValueError, cadcraft.get_box_vertices, 10, bad)


def test_rejects_non_numeric_dimensions():
    _raises(TypeError, cadcraft.get_box_vertices, "a", 10)
    _raises(TypeError, cadcraft.get_box_vertices, 10, None)


def test_native_core_validates_when_called_directly():
    """Validation must live in the Rust core, not only in the Python wrapper."""
    native = _geometry._native
    _raises(ValueError, native.get_box_vertices, 0.0, 10.0)
    _raises(ValueError, native.get_box_vertices, -5.0, 10.0)
    _raises(ValueError, native.get_box_vertices, math.nan, 10.0)
    _raises(TypeError, native.get_box_vertices, "a", 10.0)


def test_drafting_validates_before_writing():
    directory = tempfile.mkdtemp(prefix="cadcraft_test_")
    target = os.path.join(directory, "should_not_exist.dxf")
    _raises(ValueError, generate_blueprint, 0, 10, target)
    assert not os.path.exists(target), "invalid input still produced a file"


# --- drafting ---------------------------------------------------------------


def test_blueprint_returns_written_path():
    directory = tempfile.mkdtemp(prefix="cadcraft_test_")
    target = os.path.join(directory, "named.dxf")
    assert generate_blueprint(150, 80, target) == target
    assert os.path.isfile(target)


def test_blueprint_geometry():
    _, doc = _draft(150, 80)
    polylines = doc.modelspace().query("LWPOLYLINE")
    assert len(polylines) == 1, [e.dxftype() for e in doc.modelspace()]

    polyline = polylines[0]
    assert polyline.closed
    points = [(float(p[0]), float(p[1])) for p in polyline.get_points("xy")]
    assert points == EXPECTED_150x80


def test_blueprint_dimensions_match_request():
    _, doc = _draft(25, 10)
    points = [
        (float(p[0]), float(p[1]))
        for p in doc.modelspace().query("LWPOLYLINE")[0].get_points("xy")
    ]
    xs = [p[0] for p in points]
    ys = [p[1] for p in points]
    assert math.isclose(max(xs) - min(xs), 25.0)
    assert math.isclose(max(ys) - min(ys), 10.0)


def test_blueprint_format_and_units():
    _, doc = _draft(150, 80)
    assert doc.dxfversion == "AC1024"  # DXF R2010
    assert doc.header["$INSUNITS"] == 4  # millimetres


def test_blueprint_is_structurally_valid():
    _, doc = _draft(150, 80)
    auditor = doc.audit()
    assert not auditor.errors, auditor.errors


# --- plain-script runner ----------------------------------------------------


def main() -> int:
    tests = [
        (name, obj)
        for name, obj in sorted(globals().items())
        if name.startswith("test_") and callable(obj)
    ]
    failures = 0
    for name, test in tests:
        try:
            test()
        except BaseException as exc:  # noqa: BLE001
            failures += 1
            print("FAIL {0}: {1}: {2}".format(name, type(exc).__name__, exc))
        else:
            print("PASS {0}".format(name))
    print()
    if failures:
        print("RESULT: {0}/{1} FAILED".format(failures, len(tests)))
        return 1
    print("RESULT: all {0} tests passed".format(len(tests)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
