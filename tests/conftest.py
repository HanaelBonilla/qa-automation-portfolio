"""Shared fixtures: one application per worker, one clean database per test."""

from pathlib import Path

import httpx
import pytest

from demo_app import db
from framework.api_client import OrdersApi
from framework.server import running_app

TESTS_DIR = Path(__file__).parent


def pytest_collection_modifyitems(items):
    """Mark every test with its layer (api, ui or data), taken from its folder."""
    for item in items:
        item.add_marker(item.path.relative_to(TESTS_DIR).parts[0])


@pytest.fixture(scope="session")
def database(tmp_path_factory) -> Path:
    return tmp_path_factory.mktemp("app") / "demo.db"


@pytest.fixture(scope="session")
def base_url(database):
    """Override the pytest-base-url fixture, so Playwright uses it for relative URLs."""
    with running_app(database) as url:
        yield url


@pytest.fixture(autouse=True)
def clean_database(base_url, database):
    db.reset(str(database))


@pytest.fixture(scope="session")
def http(base_url):
    with httpx.Client(base_url=base_url, timeout=15) as client:
        yield client


@pytest.fixture
def api(http) -> OrdersApi:
    return OrdersApi(http)
