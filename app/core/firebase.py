import os
from pathlib import Path
import firebase_admin
from firebase_admin import credentials, firestore, auth

db = None
try:
    backend_root = Path(__file__).resolve().parents[2]
    cred_path = os.getenv("GOOGLE_APPLICATION_CREDENTIALS") or os.getenv("FIREBASE_CRED") or str(backend_root / "serviceAccountKey.json")
    if not firebase_admin._apps:
        cred = credentials.Certificate(cred_path)
        firebase_admin.initialize_app(cred)
    db = firestore.client()
    print("Firestore connected")
except Exception as e:
    print(f"Firestore NOT connected: {e}")
    db = None

import firebase_admin
from firebase_admin import credentials, firestore


if not firebase_admin._apps:
    credential_path = (
        os.getenv("GOOGLE_APPLICATION_CREDENTIALS")
        or os.getenv("FIREBASE_CRED")
        or "serviceAccountKey.json"
    )

    cred = credentials.Certificate(credential_path)
    firebase_admin.initialize_app(cred)


db = firestore.client()

