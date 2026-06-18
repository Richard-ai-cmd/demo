import os
import tempfile
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

os.environ["DATABASE_URL"] = "sqlite:///:memory:"
os.environ["JWT_SECRET"] = "test-secret"
os.environ["STORAGE_ROOT"] = tempfile.mkdtemp()
os.environ["PUBLIC_ASSET_BASE_URL"] = "http://testserver/assets"
os.environ["FRONTEND_ORIGIN"] = "http://localhost:5173"

from app.database import Base, engine
from app.main import app


@pytest.fixture(autouse=True)
def reset_database():
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    storage_root = Path(os.environ["STORAGE_ROOT"])
    storage_root.mkdir(parents=True, exist_ok=True)
    yield


@pytest.fixture
def client():
    return TestClient(app)
