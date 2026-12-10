use pyo3::exceptions::PyValueError;
use pyo3::prelude::*;

/// Reject dimensions that cannot describe a rectangle.
///
/// Degenerate (zero) and inverted (negative) sizes are almost always a caller
/// mistake, so they are reported instead of silently emitting bad geometry.
fn checked_dimension(name: &str, value: f64) -> PyResult<f64> {
    if !value.is_finite() {
        return Err(PyValueError::new_err(format!(
            "{name} must be finite, got {value}"
        )));
    }
    if value <= 0.0 {
        return Err(PyValueError::new_err(format!(
            "{name} must be > 0, got {value}"
        )));
    }
    Ok(value)
}

/// Return the four corners of an axis-aligned rectangle.
///
/// Corners are ordered counter-clockwise starting at the origin:
/// ``(0, 0), (width, 0), (width, height), (0, height)``.
///
/// Raises ``ValueError`` for non-finite, zero or negative dimensions.
#[pyfunction]
fn get_box_vertices(width: f64, height: f64) -> PyResult<Vec<(f64, f64)>> {
    let width = checked_dimension("width", width)?;
    let height = checked_dimension("height", height)?;
    Ok(vec![
        (0.0, 0.0),
        (width, 0.0),
        (width, height),
        (0.0, height),
    ])
}

#[pymodule]
fn cadcraft(_py: Python<'_>, m: &Bound<'_, PyModule>) -> PyResult<()> {
    m.add_function(wrap_pyfunction!(get_box_vertices, m)?)?;
    Ok(())
}
