"""Test-level marker policy shared by ``conftest`` and the policy test.

Every collected test carries exactly one level marker, applied by section.
``flaky_timing`` is an orthogonal marker for tests that assert wall-clock
bounds or use sleeps for synchronisation; CI can deselect them with
``-m "not flaky_timing"``.
"""

from pathlib import Path

LEVEL_MARKERS = frozenset(
    {
        "level_unit",
        "level_component",
        "level_integration",
        "level_system",
    }
)

_ROOT = Path(__file__).resolve().parent

_LEVEL_BY_SECTION = {
    "ext": "level_unit",
    "futures": "level_component",
    "flow": "level_component",
    "runner": "level_component",
    "gui": "level_unit",
    "umbrella": "level_unit",
}


def _is_integration_flow_test(name: str) -> bool:
    return name == "test_run.py" or name.startswith("test_process")


def level_for(path) -> str:
    """The one level marker a test file belongs to (section policy)."""
    try:
        rel = Path(path).resolve().relative_to(_ROOT)
    except ValueError:
        return "level_unit"
    parts = rel.parts

    if parts and parts[0] == "packages" and len(parts) > 3:
        section = parts[1]
        name = rel.name
        if section == "flow":
            if "e2e" in rel.parts:
                return "level_system"
            if _is_integration_flow_test(name):
                return "level_integration"
        return _LEVEL_BY_SECTION.get(section, "level_unit")

    return "level_unit"
