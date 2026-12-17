from fastapi import APIRouter, Depends
from pydantic import BaseModel
from datetime import datetime, timezone
from app.core.auth import get_current_user
from app.core.firebase import db

router = APIRouter(prefix="/auth", tags=["auth"])

class RegisterBody(BaseModel):
    name: str
    email: str

@router.post("/register")
def register(body: RegisterBody, uid: str = Depends(get_current_user)):
    ref = db.collection("users").document(uid)
    if ref.get().exists:
        return {"message": "Profile already exists", "uid": uid}
    ref.set({
        "uid": uid,
        "name": body.name.strip(),
        "email": body.email.strip(),
        "role": "attendee",
        "created_at": datetime.now(timezone.utc).isoformat()
    })
    return {"message": "Profile created", "uid": uid, "role": "attendee"}

@router.get("/me")
def me(uid: str = Depends(get_current_user)):
    doc = db.collection("users").document(uid).get()
    if not doc.exists:
        return {"uid": uid, "role": "attendee"}
    return doc.to_dict()
