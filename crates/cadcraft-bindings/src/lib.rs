//! cadcraft Python bindings (Maturin/PyO3).
//!
//! This crate exposes the low-level Rust CAD helpers to Python as a
//! CDyLib extension module named `cadcraft_bindings`.

use pyo3::prelude::*;

/// Minimum extension init: register helper functions.
#[pymodule]
fn cadcraft_bindings(_py: Python<'_>, m: &Bound<'_, PyModule>) -> PyResult<()> {
    m.add_function(wrap_pyfunction!(cadraft_write_sample_block, m)?)?;
    m.add_function(wrap_pyfunction!(cadraft_note, m)?)?;
    Ok(())
}

/// Return a short bridge info string from Rust.
#[pyfunction]
fn cadraft_note() -> &'static str {
    "cadcraft-bindings: Rust bridge ready (PyO3 + Maturin)."
}

/// Low-level hook point for future CAD commands.
#[pyfunction]
fn cadraft_write_sample_block() -> String {
    "sample_block_write".to_string()
}
