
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


from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field, field_validator
from firebase_admin import auth as firebase_auth

from app.core.auth import get_current_user
from app.core.firebase import db


router = APIRouter(prefix="/auth", tags=["Authentication"])


class RegisterBody(BaseModel):
    name: str = Field(min_length=1)

    @field_validator("name")
    @classmethod
    def validate_name(cls, value):
        value = value.strip()

        if not value:
            raise ValueError("Name cannot be empty")

        return value


@router.post("/register", status_code=status.HTTP_201_CREATED)
def register(
    body: RegisterBody,
    uid: str = Depends(get_current_user)
):
    """Create a Firestore profile for an authenticated user."""

    user_ref = db.collection("users").document(uid)
    existing_user = user_ref.get()

    if existing_user.exists:
        return {
            "message": "Profile already exists",
            "uid": uid,
            "role": existing_user.to_dict().get("role")
        }

    firebase_user = firebase_auth.get_user(uid)

    if not firebase_user.email:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Your Firebase account must have an email address"
        )

    user_data = {
        "uid": uid,
        "name": body.name,
        "email": firebase_user.email,
        "role": "attendee",
        "created_at": datetime.now(timezone.utc).isoformat()
    }

    user_ref.set(user_data)

    return {
        "message": "Profile created successfully",
        "uid": uid,
        "role": "attendee"
    }


@router.get("/me")
def get_my_profile(
    uid: str = Depends(get_current_user)
):
    """Retrieve the authenticated user's Firestore profile."""

    user_doc = db.collection("users").document(uid).get()

    if not user_doc.exists:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User profile not found. Please register first."
        )

    return user_doc.to_dict()

