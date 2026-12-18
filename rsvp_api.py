
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, field_validator
from enum import Enum
from datetime import datetime, timezone
from typing import Optional, List


from datetime import datetime, timezone
from enum import Enum

from fastapi import APIRouter, Depends, HTTPException, status
from google.cloud import firestore
from pydantic import BaseModel

from app.core.auth import get_current_user
from app.core.firebase import db
from app.services.event_service import get_event

router = APIRouter(tags=["rsvps"])

router = APIRouter(tags=["RSVPs"])

class RSVPStatus(str, Enum):
    GOING = "Going"
    INTERESTED = "Interested"


class RSVPCreate(BaseModel):
    status: RSVPStatus
    event_date: str | None = None
    @field_validator("event_date")
    @classmethod
    def _norm_date(cls, v):
        if v is None: return v
        if isinstance(v, datetime): return v.astimezone(timezone.utc).isoformat()
        if hasattr(v, "to_datetime"): return v.to_datetime().astimezone(timezone.utc).isoformat()
        return datetime.fromisoformat(str(v).replace("Z", "+00:00")).astimezone(timezone.utc).isoformat()

class RSVPOut(BaseModel):
    event_id: str
    status: str
    event_date: Optional[str] = None
    user_id: str

class SummaryOut(BaseModel):
    upcoming: int
    attended: int
    interested: int
    next_event: Optional[RSVPOut] = None

def normalize_event_date(val):
    if val is None: return None
    if hasattr(val, "to_datetime"): val = val.to_datetime()
    if isinstance(val, datetime): return val.astimezone(timezone.utc)
    return datetime.fromisoformat(str(val).replace("Z", "+00:00")).astimezone(timezone.utc)

@router.post("/events/{event_id}/rsvps")
def create_rsvp(event_id: str, body: RSVPCreate, uid: str = Depends(get_current_user)):
    event = get_event(event_id)
    if not event: raise HTTPException(404, "Event not found")
    event_date = body.event_date
    if not event_date:
        nd = normalize_event_date(event.get("date") or event.get("event_date"))
        event_date = nd.isoformat() if nd else None
    db.collection("events").document(event_id).collection("rsvps").document(uid).set({
        "user_id": uid, "status": body.status.value, "event_date": event_date,
        "updated_at": datetime.now(timezone.utc).isoformat()
    })
    return {"message": "RSVP saved", "status": body.status.value, "event_date": event_date}

@router.put("/events/{event_id}/rsvps/me")
def update_my_rsvp(event_id: str, body: RSVPCreate, uid: str = Depends(get_current_user)):
    event = get_event(event_id)
    if not event: raise HTTPException(404, "Event not found")
    data = {"status": body.status.value, "updated_at": datetime.now(timezone.utc).isoformat()}
    if body.event_date: data["event_date"] = normalize_event_date(body.event_date).isoformat()
    if event.get("date"): data["event_date"] = normalize_event_date(event.get("date")).isoformat()
    db.collection("events").document(event_id).collection("rsvps").document(uid).update(data)
    return {"message": "RSVP updated"}

@router.delete("/events/{event_id}/rsvps/me")
def delete_my_rsvp(event_id: str, uid: str = Depends(get_current_user)):
    db.collection("events").document(event_id).collection("rsvps").document(uid).delete()
    return {"message": "RSVP deleted"}

@router.get("/events/{event_id}/rsvps")
def list_rsvps(event_id: str, uid: str = Depends(get_current_user)):
    event = get_event(event_id)
    if not event: raise HTTPException(404, "Event not found")
    user_doc = db.collection("users").document(uid).get()
    is_global_organizer = user_doc.exists and user_doc.to_dict().get("role") == "organizer"
    is_owner = event.get("organizer_id") == uid
    docs = db.collection("events").document(event_id).collection("rsvps").stream()
    all_rsvps = [{"id": d.id, **d.to_dict()} for d in docs]
    if is_owner or is_global_organizer:
        return all_rsvps
    return [r for r in all_rsvps if r.get("user_id") == uid]

@router.get("/events/{event_id}/rsvps/summary")
def rsvp_summary(event_id: str, uid: str = Depends(get_current_user)):
    event = get_event(event_id)
    if not event: raise HTTPException(404, "Event not found")
    docs = db.collection("events").document(event_id).collection("rsvps").stream()
    rsvps = [d.to_dict() for d in docs]
    going = sum(1 for r in rsvps if r.get("status") == "Going")
    interested = sum(1 for r in rsvps if r.get("status") == "Interested")
    sorted_rsvps = sorted(rsvps, key=lambda r: normalize_event_date(r.get("event_date")) or datetime.min.replace(tzinfo=timezone.utc))
    return {"event_id": event_id, "going": going, "interested": interested, "total": len(rsvps), "rsvps": sorted_rsvps}

@router.get("/my-rsvps", response_model=List[RSVPOut])
def my_rsvps(uid: str = Depends(get_current_user)):
    out = []
    for ev in db.collection("events").stream():
        doc = db.collection("events").document(ev.id).collection("rsvps").document(uid).get()
        if doc.exists:
            d = doc.to_dict()
            out.append({"event_id": ev.id, "status": d.get("status"), "event_date": d.get("event_date"), "user_id": uid})
    out.sort(key=lambda x: normalize_event_date(x.get("event_date")) or datetime.max.replace(tzinfo=timezone.utc))
    return out

@router.get("/my-rsvps/summary", response_model=SummaryOut)
def my_rsvps_summary(uid: str = Depends(get_current_user)):
    rsvps = my_rsvps(uid)
    now = datetime.now(timezone.utc)
    going = [r for r in rsvps if r["status"] == "Going" and r.get("event_date")]
    upcoming = [r for r in going if normalize_event_date(r.get("event_date")) and normalize_event_date(r.get("event_date")) >= now]
    attended = [r for r in going if normalize_event_date(r.get("event_date")) and normalize_event_date(r.get("event_date")) < now]
    interested = [r for r in rsvps if r["status"] == "Interested"]
    next_event = min(upcoming, key=lambda r: normalize_event_date(r.get("event_date")), default=None)
    return {"upcoming": len(upcoming), "attended": len(attended), "interested": len(interested), "next_event": next_event}


class RSVPCreate(BaseModel):
    status: RSVPStatus


def get_event_reference(event_id: str):
    return db.collection("events").document(event_id)


def get_rsvp_collection(event_id: str):
    return get_event_reference(event_id).collection("rsvps")


def get_my_rsvp(event_id: str, uid: str):
    return get_rsvp_collection(event_id).document(uid)


def get_existing_event(event_id: str):
    """Retrieve an event and reject missing or deleting events."""

    event_doc = get_event_reference(event_id).get()

    if not event_doc.exists:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Event not found"
        )

    event = event_doc.to_dict()

    if event.get("deleting") is True:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="This event is being deleted"
        )

    event["id"] = event_doc.id

    return event


def get_going_count(transaction, rsvp_collection):
    """Count current Going RSVPs within a transaction."""

    going_query = rsvp_collection.where(
        "status",
        "==",
        RSVPStatus.GOING.value
    )

    return len(list(transaction.get(going_query)))


def check_event_exists(event_snapshot):
    """Validate an event read inside a Firestore transaction."""

    if not event_snapshot.exists:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Event not found"
        )


def check_event_access(event, uid):
    """Only the organizer who owns an event can view its attendees."""

    if event.get("organizer_id") != uid:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You are not allowed to access this event"
        )


def parse_event_datetime(value):
    """Convert an event date/time value into a datetime."""

    if not value:
        return None

    if isinstance(value, datetime):
        result = value
    else:
        try:
            result = datetime.fromisoformat(
                str(value).replace("Z", "+00:00")
            )
        except ValueError:
            return None

    if result.tzinfo is None:
        result = result.replace(tzinfo=timezone.utc)

    return result


@router.post("/events/{event_id}/rsvps")
def create_rsvp(
    event_id: str,
    body: RSVPCreate,
    uid: str = Depends(get_current_user)
):
    event_ref = get_event_reference(event_id)
    rsvp_ref = get_my_rsvp(event_id, uid)

    transaction = db.transaction()

    @firestore.transactional
    def save(transaction):
        event_snapshot = event_ref.get(transaction=transaction)
        check_event_exists(event_snapshot)

        event = event_snapshot.to_dict()

        if event.get("deleting") is True:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="This event is being deleted"
            )

        existing_rsvp = rsvp_ref.get(transaction=transaction)

        if existing_rsvp.exists:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="You have already RSVPed to this event"
            )

        if body.status == RSVPStatus.GOING:
            capacity = event.get("capacity")

            if capacity is not None:
                count = get_going_count(
                    transaction,
                    get_rsvp_collection(event_id)
                )

                if count >= capacity:
                    raise HTTPException(
                        status_code=status.HTTP_409_CONFLICT,
                        detail="This event is full"
                    )

        rsvp_data = {
            "user_id": uid,
            "status": body.status.value,
            "created_at": datetime.now(timezone.utc).isoformat()
        }

        transaction.set(rsvp_ref, rsvp_data)

        return {
            "event_id": event_id,
            **rsvp_data
        }

    return save(transaction)


@router.put("/events/{event_id}/rsvps/me")
def update_rsvp(
    event_id: str,
    body: RSVPCreate,
    uid: str = Depends(get_current_user)
):
    event_ref = get_event_reference(event_id)
    rsvp_ref = get_my_rsvp(event_id, uid)

    transaction = db.transaction()

    @firestore.transactional
    def update(transaction):
        event_snapshot = event_ref.get(transaction=transaction)
        check_event_exists(event_snapshot)

        event = event_snapshot.to_dict()

        if event.get("deleting") is True:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="This event is being deleted"
            )

        rsvp_snapshot = rsvp_ref.get(transaction=transaction)

        if not rsvp_snapshot.exists:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="RSVP not found"
            )

        current_status = rsvp_snapshot.to_dict().get("status")

        if body.status == RSVPStatus.GOING and current_status != "Going":
            capacity = event.get("capacity")

            if capacity is not None:
                count = get_going_count(
                    transaction,
                    get_rsvp_collection(event_id)
                )

                if count >= capacity:
                    raise HTTPException(
                        status_code=status.HTTP_409_CONFLICT,
                        detail="This event is full"
                    )

        rsvp_ref.update({
            "status": body.status.value,
            "updated_at": datetime.now(timezone.utc).isoformat()
        })

        return {
            "event_id": event_id,
            "user_id": uid,
            "status": body.status.value
        }

    return update(transaction)


@router.delete("/events/{event_id}/rsvps/me")
def delete_rsvp(
    event_id: str,
    uid: str = Depends(get_current_user)
):
    event = get_existing_event(event_id)

    if event.get("deleting") is True:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="This event is being deleted"
        )

    rsvp_ref = get_my_rsvp(event_id, uid)
    rsvp_snapshot = rsvp_ref.get()

    if not rsvp_snapshot.exists:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="RSVP not found"
        )

    rsvp_ref.delete()

    return {
        "message": "RSVP cancelled successfully"
    }


@router.get("/events/{event_id}/rsvps/me")
def get_my_event_rsvp(
    event_id: str,
    uid: str = Depends(get_current_user)
):
    get_existing_event(event_id)

    rsvp_snapshot = get_my_rsvp(event_id, uid).get()

    if not rsvp_snapshot.exists:
        return {"status": None}

    return rsvp_snapshot.to_dict()


@router.get("/api/events/{event_id}/rsvps")
@router.get("/events/{event_id}/rsvps")
def get_event_attendees(
    event_id: str,
    uid: str = Depends(get_current_user)
):
    event = get_existing_event(event_id)
    check_event_access(event, uid)

    docs = get_rsvp_collection(event_id).stream()

    attendees = []

    for doc in docs:
        rsvp = doc.to_dict()
        user_id = rsvp.get("user_id", doc.id)

        user_doc = db.collection("users").document(user_id).get()
        user_data = user_doc.to_dict() if user_doc.exists else {}

        attendees.append({
            "user_id": user_id,
            "name": user_data.get("name", "Unknown attendee"),
            "email": user_data.get("email", "Email unavailable"),
            "status": rsvp.get("status"),
            "event_id": event_id
        })

    return attendees


@router.get("/events/{event_id}/rsvps/summary")
def get_event_rsvp_summary(
    event_id: str,
    uid: str = Depends(get_current_user)
):
    get_existing_event(event_id)

    rsvp_docs = get_rsvp_collection(event_id).stream()

    going = 0
    interested = 0

    for doc in rsvp_docs:
        rsvp_status = doc.to_dict().get("status")

        if rsvp_status == RSVPStatus.GOING.value:
            going += 1
        elif rsvp_status == RSVPStatus.INTERESTED.value:
            interested += 1

    return {
        "event_id": event_id,
        "going": going,
        "interested": interested,
        "total": going + interested
    }


@router.post("/api/rsvp")
def dashboard_save_rsvp(
    body: dict,
    uid: str = Depends(get_current_user)
):
    event_id = body.get("event_id")
    status_value = body.get("status")

    if not event_id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Event ID is required"
        )

    if status_value not in ["Going", "Interested"]:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid RSVP status"
        )

    event_ref = get_event_reference(event_id)
    rsvp_ref = get_my_rsvp(event_id, uid)

    transaction = db.transaction()

    @firestore.transactional
    def save(transaction):
        event_snapshot = event_ref.get(transaction=transaction)
        check_event_exists(event_snapshot)

        event = event_snapshot.to_dict()

        if event.get("deleting") is True:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="This event is being deleted"
            )

        existing_rsvp = rsvp_ref.get(transaction=transaction)

        if status_value == "Going":
            capacity = event.get("capacity")

            if capacity is not None:
                count = get_going_count(
                    transaction,
                    get_rsvp_collection(event_id)
                )

                if (
                    existing_rsvp.exists
                    and existing_rsvp.to_dict().get("status") == "Going"
                ):
                    count -= 1

                if count >= capacity:
                    raise HTTPException(
                        status_code=status.HTTP_409_CONFLICT,
                        detail="This event is full"
                    )

        if existing_rsvp.exists:
            rsvp_ref.update({
                "status": status_value,
                "updated_at": datetime.now(timezone.utc).isoformat()
            })
        else:
            rsvp_ref.set({
                "user_id": uid,
                "status": status_value,
                "created_at": datetime.now(timezone.utc).isoformat()
            })

        return {
            "event_id": event_id,
            "user_id": uid,
            "status": status_value
        }

    return save(transaction)


@router.delete("/api/rsvp/{event_id}")
def dashboard_cancel_rsvp(
    event_id: str,
    uid: str = Depends(get_current_user)
):
    get_existing_event(event_id)

    rsvp_ref = get_my_rsvp(event_id, uid)

    if not rsvp_ref.get().exists:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="RSVP not found"
        )

    rsvp_ref.delete()

    return {"message": "RSVP cancelled successfully"}


@router.get("/api/rsvp/{event_id}")
def dashboard_get_rsvp(
    event_id: str,
    uid: str = Depends(get_current_user)
):
    get_existing_event(event_id)

    rsvp_snapshot = get_my_rsvp(event_id, uid).get()

    if not rsvp_snapshot.exists:
        return {"status": None}

    return rsvp_snapshot.to_dict()


@router.get("/api/my-rsvps")
def get_dashboard_my_rsvps(
    uid: str = Depends(get_current_user)
):
    docs = db.collection_group("rsvps").where(
        "user_id",
        "==",
        uid
    ).stream()

    results = []

    for doc in docs:
        rsvp = doc.to_dict()
        event_id = doc.reference.parent.parent.id
        event = get_existing_event(event_id)

        results.append({
            "event_id": event_id,
            "status": rsvp.get("status"),
            "user_id": uid,
            "event_title": event.get("title"),
            "event_date": event.get("date"),
            "event_venue": event.get("venue"),
            "created_at": rsvp.get("created_at")
        })

    return results


@router.get("/api/my-rsvps/summary")
def get_dashboard_my_rsvp_summary(
    uid: str = Depends(get_current_user)
):
    rsvps = get_dashboard_my_rsvps(uid)
    now = datetime.now(timezone.utc)

    upcoming = []
    attended = []
    interested = []

    for rsvp in rsvps:
        event_date = parse_event_datetime(rsvp.get("event_date"))

        if not event_date:
            continue

        if rsvp["status"] == "Interested":
            interested.append(rsvp)
        elif event_date >= now:
            upcoming.append(rsvp)
        else:
            attended.append(rsvp)

    upcoming.sort(
        key=lambda item: parse_event_datetime(item["event_date"])
    )

    next_event = upcoming[0] if upcoming else None

    return {
        "upcoming": len(upcoming),
        "attended": len(attended),
        "interested": len(interested),
        "next_event": next_event
    }


@router.get("/api/events/{event_id}/counts")
def get_dashboard_event_counts(
    event_id: str,
    uid: str = Depends(get_current_user)
):
    get_existing_event(event_id)

    docs = get_rsvp_collection(event_id).stream()

    attending = 0
    interested = 0

    for doc in docs:
        rsvp_status = doc.to_dict().get("status")

        if rsvp_status == RSVPStatus.GOING.value:
            attending += 1
        elif rsvp_status == RSVPStatus.INTERESTED.value:
            interested += 1

    return {
        "event_id": event_id,
        "attending": attending,
        "interested": interested
    }
