import pyrebase
import firebase_admin

from firebase_admin import credentials, firestore
from backend.app.core.secret_loader import get_secret_section

def get_pyrebase_auth():
    firebase_cfg = get_secret_section("firebase_client")
    if not firebase_cfg:
        raise RuntimeError("Missing firebase_client configuration")

    firebase_app = pyrebase.initialize_app(firebase_cfg)
    return firebase_app.auth()

def init_firebase_admin():
    if not firebase_admin._apps:
        cred_dict = get_secret_section("firebase_admin")
        if not cred_dict:
            raise RuntimeError("Missing firebase_admin configuration")

        cred = credentials.Certificate(cred_dict)
        firebase_admin.initialize_app(cred)

def get_firestore():
    init_firebase_admin()
    return firestore.client()
