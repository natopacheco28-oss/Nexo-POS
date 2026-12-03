"""Fixtures compartidos para las pruebas."""

import pytest

from pos.app.container import AppContainer


@pytest.fixture
def container(tmp_path):
    """Contenedor con base temporal en tmp_path."""
    c = AppContainer(tmp_path / "test.db")
    c.ensure_seed()
    return c
