from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, field_validator
from enum import Enum
from datetime import datetime, timezone
from typing import Optional, List
from app.core.auth import get_current_user
from app.core.firebase import db
from app.services.event_service import get_event

router = APIRouter(tags=["rsvps"])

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