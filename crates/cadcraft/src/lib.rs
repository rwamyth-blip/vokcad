use pyo3::prelude::*;

#[pyfunction]
fn get_box_vertices(width: f64, height: f64) -> PyResult<Vec<(f64, f64)>> {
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
