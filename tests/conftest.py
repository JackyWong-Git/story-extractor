import pytest


@pytest.fixture(autouse=True)
def skip_db_tests_if_no_db(request):
    """Skip tests that need a real database when none is available."""
    if request.node.get_closest_marker("require_db"):
        try:
            import asyncpg  # noqa: F401
        except ImportError:
            pytest.skip("asyncpg not installed or DB not available")
