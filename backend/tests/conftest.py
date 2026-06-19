import os
import tempfile
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

os.environ["DATABASE_URL"] = "sqlite:///:memory:"
os.environ["JWT_SECRET"] = "test-secret"
os.environ["STORAGE_ROOT"] = tempfile.mkdtemp()
os.environ["PUBLIC_ASSET_BASE_URL"] = "http://testserver/assets"
os.environ["OBJECT_STORAGE_PROVIDER"] = "local"
os.environ["OBJECT_STORAGE_BUCKET"] = "gameweb-test"
os.environ["OBJECT_STORAGE_PUBLIC_BASE_URL"] = "http://testserver/assets/gameweb-test"
os.environ["FRONTEND_ORIGIN"] = "http://localhost:5173"
os.environ["GENERATION_MODE"] = "template"
os.environ["GENERATION_TARGET"] = "html5"
os.environ["LLM_PROVIDER"] = "mock"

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
