from __future__ import annotations

from collections.abc import Generator
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient

from app.main import create_app


@pytest.fixture()
def client() -> Generator[TestClient, None, None]:
    temp_root = "C:\\Users\\erona\\Documents\\Codex\\2026-04-19-can-you-acces-this-folder-on\\test_runs"
    database_path = f"{temp_root}\\test_app_{uuid4().hex}.db"
    app = create_app(f"sqlite:///{database_path}")
    with TestClient(app) as test_client:
        yield test_client
