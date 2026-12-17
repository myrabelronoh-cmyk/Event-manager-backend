from fastapi import APIRouter, Depends, HTTPException
from app.core.auth import get_current_user, require_organizer
from app.schemas.event import EventCreate, EventUpdate
from app.services.event_service import list_events, get_event, create_event, update_event, delete_event
from datetime import datetime, timezone

router = APIRouter(prefix="/events", tags=["events"])

def _check_owner(event_id: str, uid: str):
    e = get_event(event_id)
    if not e:
        raise HTTPException(status_code=404, detail="Event not found")
    if e.get("organizer_id") != uid:
        raise HTTPException(status_code=403, detail="Only the event owner can modify this event")
    return e

@router.get("/")
def get_all_events():
    return list_events()

@router.get("/{event_id}")
def get_one_event(event_id: str):
    e = get_event(event_id)
    if not e:
        raise HTTPException(status_code=404, detail="Event not found")
    return e

@router.post("/", dependencies=[Depends(require_organizer)])
def create_new_event(payload: EventCreate, uid: str = Depends(require_organizer)):
    data = payload.model_dump()
    data["created_at"] = datetime.now(timezone.utc).isoformat()
    return create_event(data, organizer_id=uid)

@router.put("/{event_id}", dependencies=[Depends(require_organizer)])
def update_one_event(event_id: str, payload: EventUpdate, uid: str = Depends(require_organizer)):
    _check_owner(event_id, uid)
    data = payload.model_dump(exclude_unset=True)
    if not data:
        raise HTTPException(status_code=400, detail="Empty update - nothing to change")
    data.pop("organizer_id", None)
    data.pop("created_at", None)
    return update_event(event_id, data)

@router.delete("/{event_id}", dependencies=[Depends(require_organizer)])
def delete_one_event(event_id: str, uid: str = Depends(require_organizer)):
    _check_owner(event_id, uid)
    delete_event(event_id)
    return {"message": "Deleted"}