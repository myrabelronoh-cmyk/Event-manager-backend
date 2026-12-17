
import pytest
from datetime import date, time
from pydantic import ValidationError

from app.schemas.event import EventCreate, EventUpdate


@pytest.fixture
def valid_event():
    return {
        "title": "Python Workshop",
        "description": "Learn Python programming",
        "category": "Technology",
        "date": date(2027, 1, 15),
        "start_time": time(9, 0),
        "end_time": time(12, 0),
        "venue": "Nairobi",
        "capacity": 50,
    }


def test_event_create_success(valid_event):
    event = EventCreate(**valid_event)

    assert event.title == "Python Workshop"
    assert event.capacity == 50


@pytest.mark.parametrize(
    "field,value",
    [
        ("title", "  "),
        ("description", "  "),
        ("category", "  "),
        ("venue", "  "),
    ],
)
def test_event_create_rejects_whitespace(field, value, valid_event):
    valid_event[field] = value

    with pytest.raises(ValidationError):
        EventCreate(**valid_event)


def test_event_create_rejects_short_title(valid_event):
    valid_event["title"] = "AB"

    with pytest.raises(ValidationError):
        EventCreate(**valid_event)


def test_event_create_rejects_zero_capacity(valid_event):
    valid_event["capacity"] = 0

    with pytest.raises(ValidationError):
        EventCreate(**valid_event)


def test_event_create_rejects_negative_capacity(valid_event):
    valid_event["capacity"] = -5

    with pytest.raises(ValidationError):
        EventCreate(**valid_event)


def test_event_create_rejects_invalid_time_order(valid_event):
    valid_event["start_time"] = time(14, 0)
    valid_event["end_time"] = time(10, 0)

    with pytest.raises(ValidationError):
        EventCreate(**valid_event)


def test_event_create_strips_whitespace(valid_event):
    valid_event["title"] = "  Python Workshop  "

    event = EventCreate(**valid_event)

    assert event.title == "Python Workshop"


def test_event_update_success():
    event = EventUpdate(title="Updated Workshop")

    assert event.title == "Updated Workshop"


def test_event_update_allows_empty_update():
    event = EventUpdate()

    assert event.model_dump(exclude_unset=True) == {}


def test_event_update_rejects_whitespace():
    with pytest.raises(ValidationError):
        EventUpdate(title="   ")


def test_event_update_rejects_invalid_capacity():
    with pytest.raises(ValidationError):
        EventUpdate(capacity=0)


def test_event_update_rejects_invalid_time_order():
    with pytest.raises(ValidationError):
        EventUpdate(
            start_time=time(15, 0),
            end_time=time(10, 0)
        )


def test_event_update_allows_only_start_time():
    event = EventUpdate(start_time=time(15, 0))

    assert event.start_time == time(15, 0)


def test_event_update_allows_only_end_time():
    event = EventUpdate(end_time=time(10, 0))

    assert event.end_time == time(10, 0)
