# tests/conftest.py

import pytest


@pytest.fixture
def app():
    from app.main import create_app

    return create_app(testing=True)


@pytest.fixture
def client(app):
    from fastapi.testclient import TestClient

    with TestClient(
        app,
        client=("127.0.0.1", 50000),
    ) as test_client:
        yield test_client