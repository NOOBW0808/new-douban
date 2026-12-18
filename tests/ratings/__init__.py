"""Isolated HTTP clients and credentials for P09."""
from fastapi.testclient import TestClient

from app.auth import router as auth
from app.catalog import router as catalog
from app.main import create_app
from app.ratings import router
from tests.fixtures import password_for

APP = create_app(auth, catalog, router, profile="p09")
assert APP.state.profile == "p09"
X = "/api/works/1"
VOTES = X + "/ratings"
COMMENTS = X + "/reviews"


def client(name=None):
    session = TestClient(APP)
    if name:
        result = session.post("/api/sessions", json={
            "username": name, "password": password_for("p09", name)})
        assert result.status_code == 201 and result.json()["account"]["username"] == name
    return session
