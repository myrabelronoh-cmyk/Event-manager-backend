import sys
from types import ModuleType
from unittest.mock import MagicMock, patch

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient


# Prevent Firebase from initializing during route imports.
fake_firebase = ModuleType("app.core.firebase")
fake_firebase.db = MagicMock()
sys.modules["app.core.firebase"] = fake_firebase

from app.routes.events import router, require_organizer


app = FastAPI()
app.include_router(router)

# Bypass real Firebase authentication in route tests.
app.dependency_overrides[require_organizer] = lambda: "organizer123"

client = TestClient(app)


@pytest.fixture
def service():
    with patch("app.routes.events.event_service") as mock_service:
        yield mock_service


def test_list_events(service):
    service.list_events.return_value = [
        {"id": "event1", "title": "Python Workshop"}
    ]

    response = client.get("/events/")

    assert response.status_code == 200
    assert response.json()[0]["title"] == "Python Workshop"


def test_create_event(service):
    service.create_event.return_value = "event123"

    response = client.post(
        "/events/",
        json={
            "title": "Python Workshop",
            "description": "Learn Python",
            "category": "Technology",
            "date": "2027-01-10",
            "start_time": "10:00:00",
            "end_time": "12:00:00",
            "venue": "Nairobi",
            "capacity": 30
        }
    )

    assert response.status_code == 201
    assert response.json() == {
        "message": "Event created!",
        "id": "event123"
    }


def test_get_event_success(service):
    service.get_event.return_value = {
        "id": "event123",
        "title": "Python Workshop"
    }

    response = client.get("/events/event123")

    assert response.status_code == 200
    assert response.json()["title"] == "Python Workshop"


def test_get_event_not_found(service):
    service.get_event.return_value = None

    response = client.get("/events/missing")

    assert response.status_code == 404
    assert response.json()["detail"] == "Event not found"


def test_update_event_success(service):
    service.update_event.return_value = "updated"

    response = client.put(
        "/events/event123",
        json={"title": "Updated Workshop"}
    )

    assert response.status_code == 200
    assert response.json()["message"] == "Event updated successfully"


def test_update_event_empty_data(service):
    response = client.put("/events/event123", json={})

    assert response.status_code == 400


@pytest.mark.parametrize(
    "result, expected_status",
    [
        ("not_found", 404),
        ("forbidden", 403),
        ("deleting", 409),
        ("invalid_time_range", 422),
        ("capacity_exceeded", 409),
        ("unexpected", 409),
    ]
)
def test_update_event_errors(service, result, expected_status):
    service.update_event.return_value = result

    response = client.put(
        "/events/event123",
        json={"title": "Updated Workshop"}
    )

    assert response.status_code == expected_status


def test_delete_event_success(service):
    service.delete_event.return_value = "deleted"

    response = client.delete("/events/event123")

    assert response.status_code == 204


@pytest.mark.parametrize(
    "result, expected_status",
    [
        ("not_found", 404),
        ("forbidden", 403),
        ("unexpected", 409),
    ]
)
def test_delete_event_errors(service, result, expected_status):
    service.delete_event.return_value = result

    response = client.delete("/events/event123")

    assert response.status_code == expected_status