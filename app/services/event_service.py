from datetime import date, datetime, time, timezone

from fastapi import HTTPException, status
from google.cloud import firestore

from app.core.firebase import db

COL = "events"


def _require_db():
    if db is None:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Firestore is not connected",
        )


def prepare_event_data(event_data: dict):
    """Convert Python date and time values into Firestore-compatible strings."""
    prepared_data = {}

    for key, value in event_data.items():
        if isinstance(value, (date, time)):
            prepared_data[key] = value.isoformat()
        else:
            prepared_data[key] = value

    return prepared_data


def create_event(event_data: dict, organizer_id: str):
    """Create a new event owned by the authenticated organizer."""
    _require_db()

    prepared = prepare_event_data(event_data)
    prepared["organizer_id"] = organizer_id
    prepared["created_at"] = datetime.now(timezone.utc)

    doc_ref = db.collection(COL).document()
    doc_ref.set(prepared)

    return doc_ref.id


def list_events():
    """Return events that are not being deleted."""
    if db is None:
        return []

    docs = db.collection(COL).stream()
    events = []

    for doc in docs:
        event = doc.to_dict() or {}

        if event.get("deleting") is True:
            continue

        event["id"] = doc.id
        events.append(event)

    return events


def get_event(event_id: str):
    """Retrieve an event unless it is missing or being deleted."""
    if db is None:
        return None

    doc = db.collection(COL).document(event_id).get()

    if not doc.exists:
        return None

    event = doc.to_dict() or {}

    if event.get("deleting") is True:
        return None

    return {"id": doc.id, **event}


@firestore.transactional
def update_event_transaction(
    transaction,
    doc_ref,
    event_data,
    organizer_id,
):
    """Update an event while protecting ownership, times and RSVP capacity."""
    doc = doc_ref.get(transaction=transaction)

    if not doc.exists:
        return "not_found"

    current_event = doc.to_dict() or {}

    if current_event.get("organizer_id") != organizer_id:
        return "forbidden"

    if current_event.get("deleting") is True:
        return "deleting"

    # Validate the combined times, including unchanged existing values.
    start_time = event_data.get("start_time", current_event.get("start_time"))
    end_time = event_data.get("end_time", current_event.get("end_time"))

    if start_time is not None and end_time is not None:
        try:
            if isinstance(start_time, str):
                start_time = time.fromisoformat(start_time)

            if isinstance(end_time, str):
                end_time = time.fromisoformat(end_time)

            if end_time <= start_time:
                return "invalid_time_range"
        except (ValueError, TypeError):
            return "invalid_time_range"

    # Prevent capacity from dropping below existing Going RSVPs.
    if "capacity" in event_data:
        rsvp_collection = doc_ref.collection("rsvps")
        going_query = rsvp_collection.where("status", "==", "Going")
        going_rsvps = list(transaction.get(going_query))
        going_count = len(going_rsvps)

        if event_data["capacity"] < going_count:
            return "capacity_exceeded"

        event_data["going_count"] = going_count

    transaction.update(doc_ref, event_data)
    return "updated"


def update_event(event_id: str, event_data: dict, organizer_id: str):
    """Update an event only if the organizer owns it and its data is valid."""
    _require_db()

    updates = dict(event_data)
    updates.pop("organizer_id", None)
    updates.pop("created_at", None)
    updates = {k: v for k, v in updates.items() if v is not None}
    updates = prepare_event_data(updates)

    if not updates:
        current = get_event(event_id)
        if current is None:
            return "not_found"
        if current.get("organizer_id") != organizer_id:
            return "forbidden"
        return "updated"

    doc_ref = db.collection(COL).document(event_id)
    transaction = db.transaction()

    return update_event_transaction(
        transaction,
        doc_ref,
        updates,
        organizer_id,
    )


@firestore.transactional
def mark_event_for_deletion(
    transaction,
    doc_ref,
    organizer_id,
):
    """Mark an event for deletion after verifying its owner."""
    doc = doc_ref.get(transaction=transaction)

    if not doc.exists:
        return "not_found"

    event_data = doc.to_dict() or {}

    if event_data.get("organizer_id") != organizer_id:
        return "forbidden"

    if event_data.get("deleting") is not True:
        transaction.update(doc_ref, {"deleting": True})

    return "ready"


def delete_event(event_id: str, organizer_id: str):
    """Safely delete an event and all its RSVP subcollection records."""
    _require_db()

    doc_ref = db.collection(COL).document(event_id)
    transaction = db.transaction()

    deletion_status = mark_event_for_deletion(
        transaction,
        doc_ref,
        organizer_id,
    )

    if deletion_status != "ready":
        return deletion_status

    db.recursive_delete(doc_ref)
    return "deleted"