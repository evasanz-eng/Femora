"""Configuración de pytest para la pipeline completa."""


def pytest_configure(config):
    config.addinivalue_line(
        "markers",
        "lento: ejecuta MuscleMap real (mm_segment, ~90 s por serie). Omitir con -m 'not lento'.",
    )
