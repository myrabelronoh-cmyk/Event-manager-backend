<<<<<<< HEAD
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from rsvp_api import router as rsvp_router
from app.routes.events import router as event_router

=======
import os

import firebase_admin
from fastapi import FastAPI, Header, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from firebase_admin import auth as firebase_auth
from firebase_admin import credentials, firestore
from pydantic import BaseModel, Field


def initialize_firebase():
    if firebase_admin._apps:
        return True

    credential_path = os.getenv("GOOGLE_APPLICATION_CREDENTIALS", "serviceAccountKey.json")
    if os.path.exists(credential_path):
        firebase_admin.initialize_app(credentials.Certificate(credential_path))
        return True

    return False


firebase_ready = initialize_firebase()
db = firestore.client() if firebase_ready else None

>>>>>>> 1fe16a7 ( Add POST /api/users, GET /api/users/{uid}, GET /api/users with Firestore)
app = FastAPI(title="Event & Workshop RSVP Manager API")

app.add_middleware(
    CORSMiddleware,
<<<<<<< HEAD
    allow_origins=["http://localhost:5173", "http://localhost:3000", "http://127.0.0.1:5173", "http://127.0.0.1:3000"],
=======
    allow_origins=[
        "http://localhost:5173",
        "http://localhost:5174",
        "http://localhost:5175",
        "http://localhost:3000",
    ],
>>>>>>> 1fe16a7 ( Add POST /api/users, GET /api/users/{uid}, GET /api/users with Firestore)
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(rsvp_router)
app.include_router(event_router)

class RolePayload(BaseModel):
    role: str = Field(pattern="^(attendee|organizer)$")
    name: str | None = None


def verify_authorization(authorization: str) -> str:
    if not firebase_ready:
        raise HTTPException(
            status_code=503,
            detail="Firebase credentials are missing from the backend",
        )
    if not authorization.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="Missing authentication token")

    try:
        token = authorization.removeprefix("Bearer ").strip()
        return firebase_auth.verify_id_token(token)["uid"]
    except Exception as exc:
        raise HTTPException(status_code=401, detail="Invalid or expired authentication token") from exc


@app.get("/")
def home():
<<<<<<< HEAD
    return {"message": "Backend is working!"}
=======
    return {
        "message": "Backend is working!",
        "firebase_ready": firebase_ready,
    }


@app.post("/auth/save-role")
def save_role(payload: RolePayload, authorization: str = Header(default="")):
    verified_user_id = verify_authorization(authorization)
    db.collection("users").document(verified_user_id).set(
        {"role": payload.role, "name": payload.name},
        merge=True,
    )
    return {"role": payload.role, "name": payload.name}


@app.get("/auth/check-role")
def check_role(authorization: str = Header(default="")):
    uid = verify_authorization(authorization)
    user_doc = db.collection("users").document(uid).get()
    role = user_doc.to_dict().get("role", "attendee") if user_doc.exists else "attendee"
    return {"role": role}


@app.get("/events")
def get_events():
    events = []
    for doc in db.collection("events").stream():
        data = doc.to_dict()
        data["id"] = doc.id
        events.append(data)
    return events


@app.post("/events")
def create_event(event: dict):
    doc_ref = db.collection("events").add(event)
    return {"message": "Event created!", "id": doc_ref[1].id}


@app.post("/rsvp")
def create_rsvp(rsvp: dict):
    db.collection("rsvps").add(rsvp)
    return {"message": "RSVP saved!"}


@app.get("/rsvp/{event_id}")
def get_rsvps(event_id: str):
    docs = db.collection("rsvps").where("event_id", "==", event_id).stream()
    return [doc.to_dict() for doc in docs]

class UserCreate(BaseModel):
    uid: str
    email: str
    name: str = ""
    role: str = "attendee"

@app.post("/api/users", status_code=201)
def create_user(user: UserCreate):
    # Save to Firestore if Firebase is ready, else fallback
    data = user.dict()
    if db is not None:
        db.collection("users").document(user.uid).set(data)
    else:
        # fallback if no serviceAccountKey.json
        if not hasattr(app, "users_fallback"):
            app.users_fallback = {}
        app.users_fallback[user.uid] = data
    return data

@app.get("/api/users/{uid}")
def get_user(uid: str):
    if db is not None:
        doc = db.collection("users").document(uid).get()
        if not doc.exists:
            raise HTTPException(status_code=404, detail="User not found")
        return doc.to_dict()
    else:
        fallback = getattr(app, "users_fallback", {})
        if uid not in fallback:
            raise HTTPException(status_code=404, detail="User not found")
        return fallback[uid]

@app.get("/api/users")
def list_users():
    if db is not None:
        docs = db.collection("users").stream()
        return [d.to_dict() for d in docs]
    return list(getattr(app, "users_fallback", {}).values())
>>>>>>> 1fe16a7 ( Add POST /api/users, GET /api/users/{uid}, GET /api/users with Firestore)
