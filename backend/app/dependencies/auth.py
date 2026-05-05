from fastapi import HTTPException, Security
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from firebase_admin import auth as admin_auth
from backend.app.core.firebase_config import init_firebase_admin


bearer_scheme = HTTPBearer(scheme_name="FirebaseAuth")


def get_current_user(
    credentials: HTTPAuthorizationCredentials = Security(bearer_scheme),
):
    init_firebase_admin()

    if credentials.scheme.lower() != "bearer":
        raise HTTPException(status_code=401, detail="Invalid authorization header")

    token = credentials.credentials.strip()

    try:
        decoded = admin_auth.verify_id_token(token)
        return {
            "uid": decoded.get("uid"),
            "email": decoded.get("email"),
            "token": token
        }
    except Exception:
        raise HTTPException(status_code=401, detail="Invalid or expired token")
