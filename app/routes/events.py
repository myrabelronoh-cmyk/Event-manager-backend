
from fastapi import APIRouter, Depends, HTTPException, status

from app.core.auth import require_organizer
from app.schemas.event import EventCreate, EventUpdate
from app.services import event_service


router = APIRouter(prefix="/events", tags=["Events"])


def _check_owner(event_id: str, uid: str):
    e = get_event(event_id)
    if not e:
        raise HTTPException(status_code=404, detail="Event not found")
    if e.get("organizer_id") != uid:
        raise HTTPException(status_code=403, detail="Only the event owner can modify this event")
    return e

@router.get("/")
def list_events():
    return event_service.list_events()


@router.post("/", status_code=status.HTTP_201_CREATED)
def create_event(
    event: EventCreate,
    organizer_id: str = Depends(require_organizer)
):
    event_id = event_service.create_event(
        event.model_dump(),
        organizer_id
    )

    return {
        "message": "Event created!",
        "id": event_id
    }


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
    event = event_service.get_event(event_id)

    if event is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Event not found"
        )

    return event


@router.put("/{event_id}")
def update_existing_event(
    event_id: str,
    event_data: EventUpdate,
    organizer_id: str = Depends(require_organizer)
):
    updates = event_data.model_dump(
        exclude_unset=True,
        exclude_none=True
    )

    if not updates:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Provide at least one field to update"
        )

    result = event_service.update_event(
        event_id,
        updates,
        organizer_id
    )

    if result == "not_found":
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Event not found"
        )

    if result == "forbidden":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You cannot edit another organizer's event"
        )

    if result == "deleting":
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="This event is being deleted"
        )

    if result == "invalid_time_range":
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="End time must be later than start time"
        )

    if result == "capacity_exceeded":
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Capacity cannot be lower than the number of Going RSVPs"
        )

    if result != "updated":
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Event could not be updated"
        )

    return {
        "message": "Event updated successfully"
    }


@router.delete(
    "/{event_id}",
    status_code=status.HTTP_204_NO_CONTENT
)
def delete_existing_event(
    event_id: str,
    organizer_id: str = Depends(require_organizer)
):
    result = event_service.delete_event(
        event_id,
        organizer_id
    )

    if result == "not_found":
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Event not found"
        )

    if result == "forbidden":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You cannot delete another organizer's event"
        )

    if result != "deleted":
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Event could not be deleted"
        )

    return None
