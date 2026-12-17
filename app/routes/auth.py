from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from datetime import datetime, timezone
from app.core.auth import get_current_user
from app.core.firebase import db

router = APIRouter(prefix="/auth", tags=["auth"])

class RegisterBody(BaseModel):
    name: str
    email: str
    role: str = "attendee"

@router.post("/register")
def register(body: RegisterBody, uid: str = Depends(get_current_user)):
    if db is None:
        raise HTTPException(status_code=503, detail="Firestore not available")
    role = body.role.strip().lower()
    if role not in {"attendee", "organizer"}:
        raise HTTPException(status_code=400, detail="Role must be attendee or organizer")

    ref = db.collection("users").document(uid)
    if ref.get().exists:
        existing = ref.get().to_dict()
        return {"message": "Profile already exists", "uid": uid, "role": existing.get("role", "attendee")}
    ref.set({
        "uid": uid,
        "name": body.name.strip(),
        "email": body.email.strip(),
        "role": role,
        "created_at": datetime.now(timezone.utc).isoformat()
    })
    return {"message": "Profile created", "uid": uid, "role": role}

@router.get("/me")
def me(uid: str = Depends(get_current_user)):
    doc = db.collection("users").document(uid).get()
    if not doc.exists:
        return {"uid": uid, "role": "attendee"}
    return doc.to_dict()
