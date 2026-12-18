import sys
from types import ModuleType, SimpleNamespace
from unittest.mock import MagicMock, patch

import pytest
from fastapi import FastAPI, HTTPException
from fastapi.testclient import TestClient

# Prevent Firebase initialization during tests.
fake_firebase = ModuleType("app.core.firebase")
fake_firebase.db = MagicMock()
sys.modules["app.core.firebase"] = fake_firebase

from app.routes import auth as auth_routes
from app.core import auth as core_auth

app = FastAPI()
app.include_router(auth_routes.router)
app.dependency_overrides[auth_routes.get_current_user] = lambda: "user123"

client = TestClient(app)


def test_register_existing_user():
    doc = MagicMock()
    doc.get.return_value.exists = True
    doc.get.return_value.to_dict.return_value = {"role": "organizer"}

    collection = MagicMock()
    collection.document.return_value = doc

    with patch.object(auth_routes.db, "collection", return_value=collection):
        response = client.post("/auth/register", json={"name": "Test User"})

    assert response.status_code == 201
    assert response.json()["role"] == "organizer"


def test_register_new_user():
    doc = MagicMock()
    doc.get.return_value.exists = False

    with patch.object(auth_routes.db.collection("users"), "document", return_value=doc):
        with patch.object(
            auth_routes.firebase_auth,
            "get_user",
            return_value=SimpleNamespace(email="test@example.com")
        ):
            response = client.post("/auth/register", json={"name": "Test User"})

    assert response.status_code == 201
    assert response.json()["role"] == "attendee"
    doc.set.assert_called_once()


def test_register_user_without_email():
    doc = MagicMock()
    doc.get.return_value.exists = False

    with patch.object(auth_routes.db.collection("users"), "document", return_value=doc):
        with patch.object(
            auth_routes.firebase_auth,
            "get_user",
            return_value=SimpleNamespace(email=None)
        ):
            response = client.post("/auth/register", json={"name": "Test User"})

    assert response.status_code == 400


def test_register_rejects_empty_name():
    response = client.post("/auth/register", json={"name": "   "})
    assert response.status_code == 422


def test_get_my_profile_success():
    doc = MagicMock()
    doc.get.return_value.exists = True
    doc.get.return_value.to_dict.return_value = {
        "uid": "user123",
        "name": "Test User",
        "role": "attendee"
    }

    with patch.object(auth_routes.db.collection("users"), "document", return_value=doc):
        response = client.get("/auth/me")

    assert response.status_code == 200
    assert response.json()["name"] == "Test User"


def test_get_my_profile_not_found():
    doc = MagicMock()
    doc.get.return_value.exists = False

    with patch.object(auth_routes.db.collection("users"), "document", return_value=doc):
        response = client.get("/auth/me")

    assert response.status_code == 404


def test_get_current_user_missing_credentials():
    with pytest.raises(HTTPException) as error:
        core_auth.get_current_user(None)

    assert error.value.status_code == 401


def test_get_current_user_valid_token():
    credentials = SimpleNamespace(credentials="valid-token")

    with patch.object(
        core_auth.firebase_auth,
        "verify_id_token",
        return_value={"uid": "user123"}
    ):
        result = core_auth.get_current_user(credentials)

    assert result == "user123"


def test_get_current_user_invalid_token():
    credentials = SimpleNamespace(credentials="invalid-token")

    with patch.object(
        core_auth.firebase_auth,
        "verify_id_token",
        side_effect=Exception("Invalid token")
    ):
        with pytest.raises(HTTPException) as error:
            core_auth.get_current_user(credentials)

    assert error.value.status_code == 401


def test_require_organizer_firestore_unavailable(monkeypatch):
    monkeypatch.setattr(core_auth, "db", None)

    with pytest.raises(HTTPException) as error:
        core_auth.require_organizer("user123")

    assert error.value.status_code == 503


def test_require_organizer_profile_missing():
    doc = MagicMock()
    doc.get.return_value.exists = False

    with patch.object(core_auth.db.collection("users"), "document", return_value=doc):
        with pytest.raises(HTTPException) as error:
            core_auth.require_organizer("user123")

    assert error.value.status_code == 403


def test_require_organizer_rejects_attendee():
    doc = MagicMock()
    doc.get.return_value.exists = True
    doc.get.return_value.to_dict.return_value = {"role": "attendee"}

    with patch.object(core_auth.db.collection("users"), "document", return_value=doc):
        with pytest.raises(HTTPException) as error:
            core_auth.require_organizer("user123")

    assert error.value.status_code == 403


def test_require_organizer_accepts_organizer():
    doc = MagicMock()
    doc.get.return_value.exists = True
    doc.get.return_value.to_dict.return_value = {"role": "organizer"}

    with patch.object(core_auth.db.collection("users"), "document", return_value=doc):
        result = core_auth.require_organizer("user123")

    assert result == "user123"
