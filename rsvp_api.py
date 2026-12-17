from datetime import datetime, timezone
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from app.core.auth import get_current_user
from app.core.firebase import db
router = APIRouter(prefix="/api", tags=["RSVP"])
class RSVPCreate(BaseModel):
    event_id: str
    status: str
    event_title: Optional[str] = None
    event_date: Optional[datetime] = None
    event_venue: Optional[str] = None
@router.post("/rsvp", status_code=201)
def save_rsvp(data: RSVPCreate, user_id: str = Depends(get_current_user)):
    docs = db.collection("rsvps").where("user_id", "==", user_id).where("event_id", "==", data.event_id).stream()
    for doc in docs:
        if doc.to_dict().get("status") == data.status:
            raise HTTPException(status_code=409, detail=f"You already RSVPed as {data.status}")
        doc.reference.update({"status": data.status})
        return {"message": "RSVP updated"}
    db.collection("rsvps").add({"user_id": user_id, "event_id": data.event_id, "status": data.status, "event_title": data.event_title, "event_date": data.event_date, "event_venue": data.event_venue, "created_at": datetime.now(timezone.utc)})
    return {"message": "RSVP saved"}
@router.delete("/rsvp/{event_id}")
def cancel_rsvp(event_id: str, user_id: str = Depends(get_current_user)):
    docs = db.collection("rsvps").where("user_id", "==", user_id).where("event_id", "==", event_id).stream()
    for doc in docs:
        doc.reference.delete()
    return {"message": "RSVP cancelled"}
@router.get("/rsvp/{event_id}")
def rsvp_status(event_id: str, user_id: str = Depends(get_current_user)):
    docs = db.collection("rsvps").where("user_id", "==", user_id).where("event_id", "==", event_id).stream()
    for doc in docs:
        return {"status": doc.to_dict().get("status")}
    return {"status": None}
@router.get("/my-rsvps")
def my_rsvps(user_id: str = Depends(get_current_user)):
    docs = db.collection("rsvps").where("user_id", "==", user_id).stream()
    return [{"user_id": d.to_dict().get("user_id"), "event_id": d.to_dict().get("event_id"), "status": d.to_dict().get("status"), "event_title": d.to_dict().get("event_title"), "event_date": d.to_dict().get("event_date"), "event_venue": d.to_dict().get("event_venue")} for d in docs]
@router.get("/my-rsvps/summary")
def my_rsvps_summary(user_id: str = Depends(get_current_user)):
    docs = list(db.collection("rsvps").where("user_id", "==", user_id).stream())
    rsvps = [d.to_dict() for d in docs]
    going = [r for r in rsvps if r.get("status") == "Going"]
    interested = [r for r in rsvps if r.get("status") == "Interested"]
    return {"upcoming": len(going), "attended": 0, "interested": len(interested), "next_event": going[0] if going else None}
@router.get("/events/{event_id}/counts")
def event_counts(event_id: str, user_id: str = Depends(get_current_user)):
    docs = list(db.collection("rsvps").where("event_id", "==", event_id).stream())
    return {"event_id": event_id, "attending": sum(1 for d in docs if d.to_dict().get("status") == "Going"), "interested": sum(1 for d in docs if d.to_dict().get("status") == "Interested")}
@router.get("/events/{event_id}/rsvps")
def event_attendees(event_id: str, user_id: str = Depends(get_current_user)):
    docs = db.collection("rsvps").where("event_id", "==", event_id).stream()
    return [{"user_id": d.to_dict().get("user_id"), "status": d.to_dict().get("status"), "event_id": event_id} for d in docs]
