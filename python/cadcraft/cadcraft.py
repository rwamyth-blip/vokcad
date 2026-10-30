def get_box_vertices(width: float, height: float) -> list[tuple[float, float]]:
    """Return rectangle corners for ``(width, height)``.

    This wrapper calls the compiled Rust extension created by Maturin.
    """
    try:
        import cadcraft as _bridge  # top-level compiled PyO3 module
    except ImportError:  # pragma: no cover - fallback when building from source
        return [(0.0, 0.0), (width, 0.0), (width, height), (0.0, height)]

    return _bridge.get_box_vertices(width, height)
