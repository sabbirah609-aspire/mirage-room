import pytest
from fastapi.testclient import TestClient

from mirage_room.app import create_app
from mirage_room.config import Settings


@pytest.fixture
def settings(tmp_path):
    return Settings(data_dir=tmp_path, secret=b"test-secret")


def make_client(settings, ip="127.0.0.1"):
    return TestClient(create_app(settings), base_url="http://127.0.0.1", client=(ip, 50000))


@pytest.fixture
def client(settings):
    return make_client(settings)
