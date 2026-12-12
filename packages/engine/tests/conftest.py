import pytest

import agentshield


@pytest.fixture(autouse=True)
def _clean_registry():
    """Keep the global agent registry isolated between tests."""
    agentshield.clear_registry()
    yield
    agentshield.clear_registry()
