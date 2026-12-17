import os
import firebase_admin
from firebase_admin import credentials, firestore, auth

db = None
try:
    cred_path = os.getenv("GOOGLE_APPLICATION_CREDENTIALS") or os.getenv("FIREBASE_CRED", "serviceAccountKey.json")
    if not firebase_admin._apps:
        cred = credentials.Certificate(cred_path)
        firebase_admin.initialize_app(cred)
    db = firestore.client()
    print("Firestore connected")
except Exception as e:
    print(f"Firestore NOT connected: {e}")
    db = None