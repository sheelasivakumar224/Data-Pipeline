
import pytest
from fastapi.testclient import TestClient

from app.api.main import app


@pytest.fixture
def api_client(test_database):
    return TestClient(app)
