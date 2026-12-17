import sys
import types
from datetime import date, time
from unittest.mock import MagicMock

from google.cloud import firestore


# Replace Firebase initialization with a mock before importing the service.
firebase_mock = types.ModuleType("app.core.firebase")
firebase_mock.db = MagicMock()
sys.modules["app.core.firebase"] = firebase_mock

# Let us test transaction functions directly without a real Firestore transaction.
original_transactional = firestore.transactional
firestore.transactional = lambda function: function

from app.services import event_service

firestore.transactional = original_transactional


def test_prepare_event_data_converts_dates_and_times():
    data = {
        "event_date": date(2026, 12, 20),
        "start_time": time(10, 30),
        "title": "Python Workshop",
    }

    result = event_service.prepare_event_data(data)

    assert result["event_date"] == "2026-12-20"
    assert result["start_time"] == "10:30:00"
    assert result["title"] == "Python Workshop"


def test_prepare_event_data_preserves_other_values():
    data = {"capacity": 50, "title": "Workshop"}

    assert event_service.prepare_event_data(data) == data


def test_create_event():
    db = MagicMock()
    event_service.db = db

    doc_ref = db.collection.return_value.document.return_value
    doc_ref.id = "event123"

    result = event_service.create_event(
        {"title": "Python Workshop"},
        "organizer123"
    )

    assert result == "event123"
    saved_data = doc_ref.set.call_args[0][0]
    assert saved_data["title"] == "Python Workshop"
    assert saved_data["organizer_id"] == "organizer123"
    assert "created_at" in saved_data


def test_list_events_excludes_deleting_events():
    db = MagicMock()
    event_service.db = db

    active_doc = MagicMock()
    active_doc.id = "event1"
    active_doc.to_dict.return_value = {"title": "Active event"}

    deleting_doc = MagicMock()
    deleting_doc.id = "event2"
    deleting_doc.to_dict.return_value = {"title": "Deleting event", "deleting": True}

    db.collection.return_value.stream.return_value = [
        active_doc,
        deleting_doc,
    ]

    result = event_service.list_events()

    assert len(result) == 1
    assert result[0]["id"] == "event1"


def test_list_events_returns_empty_list():
    db = MagicMock()
    event_service.db = db
    db.collection.return_value.stream.return_value = []

    assert event_service.list_events() == []


def test_get_event_returns_none_when_missing():
    db = MagicMock()
    event_service.db = db
    db.collection.return_value.document.return_value.get.return_value.exists = False

    assert event_service.get_event("missing") is None


def test_get_event_returns_none_when_deleting():
    db = MagicMock()
    event_service.db = db

    doc = db.collection.return_value.document.return_value.get.return_value
    doc.exists = True
    doc.id = "event1"
    doc.to_dict.return_value = {"deleting": True}

    assert event_service.get_event("event1") is None


def test_get_event_returns_existing_event():
    db = MagicMock()
    event_service.db = db

    doc = db.collection.return_value.document.return_value.get.return_value
    doc.exists = True
    doc.id = "event1"
    doc.to_dict.return_value = {"title": "Workshop"}

    result = event_service.get_event("event1")

    assert result["id"] == "event1"
    assert result["title"] == "Workshop"


def test_update_transaction_returns_not_found():
    transaction = MagicMock()
    doc_ref = MagicMock()
    doc_ref.get.return_value.exists = False

    result = event_service.update_event_transaction(
        transaction, doc_ref, {}, "organizer1"
    )

    assert result == "not_found"


def test_update_transaction_rejects_wrong_organizer():
    transaction = MagicMock()
    doc_ref = MagicMock()
    doc = doc_ref.get.return_value
    doc.exists = True
    doc.to_dict.return_value = {"organizer_id": "someone_else"}

    result = event_service.update_event_transaction(
        transaction, doc_ref, {}, "organizer1"
    )

    assert result == "forbidden"


def test_update_transaction_rejects_deleting_event():
    transaction = MagicMock()
    doc_ref = MagicMock()
    doc = doc_ref.get.return_value
    doc.exists = True
    doc.to_dict.return_value = {
        "organizer_id": "organizer1",
        "deleting": True,
    }

    result = event_service.update_event_transaction(
        transaction, doc_ref, {}, "organizer1"
    )

    assert result == "deleting"


def test_update_transaction_rejects_invalid_time_range():
    transaction = MagicMock()
    doc_ref = MagicMock()
    doc = doc_ref.get.return_value
    doc.exists = True
    doc.to_dict.return_value = {
        "organizer_id": "organizer1",
        "start_time": "14:00",
        "end_time": "15:00",
    }

    result = event_service.update_event_transaction(
        transaction,
        doc_ref,
        {"start_time": "16:00"},
        "organizer1",
    )

    assert result == "invalid_time_range"


def test_update_transaction_rejects_invalid_time_format():
    transaction = MagicMock()
    doc_ref = MagicMock()
    doc = doc_ref.get.return_value
    doc.exists = True
    doc.to_dict.return_value = {
        "organizer_id": "organizer1",
        "start_time": "not-a-time",
        "end_time": "15:00",
    }

    result = event_service.update_event_transaction(
        transaction, doc_ref, {}, "organizer1"
    )

    assert result == "invalid_time_range"


def test_update_transaction_rejects_capacity_below_going_count():
    transaction = MagicMock()
    doc_ref = MagicMock()
    doc = doc_ref.get.return_value
    doc.exists = True
    doc.to_dict.return_value = {"organizer_id": "organizer1"}

    rsvp_collection = doc_ref.collection.return_value
    going_query = rsvp_collection.where.return_value
    transaction.get.return_value = [MagicMock(), MagicMock()]

    result = event_service.update_event_transaction(
        transaction,
        doc_ref,
        {"capacity": 1},
        "organizer1",
    )

    assert result == "capacity_exceeded"


def test_update_transaction_success():
    transaction = MagicMock()
    doc_ref = MagicMock()
    doc = doc_ref.get.return_value
    doc.exists = True
    doc.to_dict.return_value = {
        "organizer_id": "organizer1",
        "start_time": "10:00",
        "end_time": "11:00",
    }

    result = event_service.update_event_transaction(
        transaction,
        doc_ref,
        {"title": "Updated workshop"},
        "organizer1",
    )

    assert result == "updated"
    transaction.update.assert_called_once_with(
        doc_ref, {"title": "Updated workshop"}
    )


def test_mark_event_for_deletion_returns_not_found():
    transaction = MagicMock()
    doc_ref = MagicMock()
    doc_ref.get.return_value.exists = False

    result = event_service.mark_event_for_deletion(
        transaction, doc_ref, "organizer1"
    )

    assert result == "not_found"


def test_mark_event_for_deletion_rejects_wrong_owner():
    transaction = MagicMock()
    doc_ref = MagicMock()
    doc = doc_ref.get.return_value
    doc.exists = True
    doc.to_dict.return_value = {"organizer_id": "another_user"}

    result = event_service.mark_event_for_deletion(
        transaction, doc_ref, "organizer1"
    )

    assert result == "forbidden"


def test_mark_event_for_deletion_marks_event():
    transaction = MagicMock()
    doc_ref = MagicMock()
    doc = doc_ref.get.return_value
    doc.exists = True
    doc.to_dict.return_value = {"organizer_id": "organizer1"}

    result = event_service.mark_event_for_deletion(
        transaction, doc_ref, "organizer1"
    )

    assert result == "ready"
    transaction.update.assert_called_once_with(
        doc_ref, {"deleting": True}
    )


def test_mark_already_deleting_event_does_not_update_again():
    transaction = MagicMock()
    doc_ref = MagicMock()
    doc = doc_ref.get.return_value
    doc.exists = True
    doc.to_dict.return_value = {
        "organizer_id": "organizer1",
        "deleting": True,
    }

    result = event_service.mark_event_for_deletion(
        transaction, doc_ref, "organizer1"
    )

    assert result == "ready"
    transaction.update.assert_not_called()


def test_delete_event_recursively_deletes():
    db = MagicMock()
    event_service.db = db

    doc_ref = db.collection.return_value.document.return_value
    doc_ref.get.return_value.exists = True
    doc_ref.get.return_value.to_dict.return_value = {
        "organizer_id": "organizer1"
    }

    result = event_service.delete_event("event1", "organizer1")

    assert result == "deleted"
    db.recursive_delete.assert_called_once_with(doc_ref)


def test_delete_event_stops_when_not_owner():
    db = MagicMock()
    event_service.db = db

    doc_ref = db.collection.return_value.document.return_value
    doc_ref.get.return_value.exists = True
    doc_ref.get.return_value.to_dict.return_value = {
        "organizer_id": "another_user"
    }

    result = event_service.delete_event("event1", "organizer1")

    assert result == "forbidden"
    db.recursive_delete.assert_not_called()
