"""Shared fixtures and collection policy for the whole workspace test suite."""

import pytest

from markers import LEVEL_MARKERS, level_for


@pytest.fixture
def default_options():
    return {
        "max_workers": 16,
        "summary": False,
        "fixed_clock": False,
        "retries": 0,
        "retry_delay_seconds": 0.0,
        "timeout": None,
    }


def pytest_collection_modifyitems(config, items):
    """Give every test exactly one level marker, by workspace section."""
    for item in items:
        if any(marker.name in LEVEL_MARKERS for marker in item.iter_markers()):
            continue
        item.add_marker(getattr(pytest.mark, level_for(item.path)))
