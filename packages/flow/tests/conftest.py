"""Flow test session guard: the committed e2e fixtures must not change in a run."""

from packages.flow.tests.e2e import fixture_guard


def pytest_collection_finish(session):
    """Hash the committed e2e fixtures before any test can rewrite them."""
    fixture_guard.snapshot()


def pytest_sessionfinish(session, exitstatus):
    """Fail the session if a run changed the committed e2e fixtures."""
    fixture_guard.check(session)
