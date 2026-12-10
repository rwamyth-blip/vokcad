"""cadcraft - CAD automation with a Rust core and a Python API."""

from ._geometry import get_box_vertices, has_native_core

__version__ = "0.1.0"

__all__ = [
    "get_box_vertices",
    "generate_blueprint",
    "has_native_core",
    "DEFAULT_FILENAME",
    "__version__",
]

#: Public names resolved on first access (PEP 562).
#:
#: ``drafting`` pulls in ezdxf, so it is imported lazily: importing the package
#: for geometry only must not require the drawing stack, and an eager import
#: also makes ``python -m cadcraft.drafting`` warn that the module was already
#: imported by its own package.
_LAZY_ATTRS = {
    "generate_blueprint": ".drafting",
    "DEFAULT_FILENAME": ".drafting",
    "build_reference_house": ".floorplan",
    "build_golden_house": ".houseplan",
}


def __getattr__(name: str):
    module_name = _LAZY_ATTRS.get(name)
    if module_name is None:
        raise AttributeError(
            "module {0!r} has no attribute {1!r}".format(__name__, name)
        )
    import importlib

    module = importlib.import_module(module_name, __name__)
    value = getattr(module, name)
    globals()[name] = value  # cache so later lookups skip this hook
    return value


def __dir__():
    return sorted(set(globals()) | set(_LAZY_ATTRS))
