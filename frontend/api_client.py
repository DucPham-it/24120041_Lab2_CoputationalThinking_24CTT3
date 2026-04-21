import requests

API_BASE = "http://localhost:8000"


def auth_headers(id_token: str):
    return {"Authorization": f"Bearer {id_token}"}


def get_current_user(id_token: str):
    r = requests.get(
        f"{API_BASE}/auth/me",
        headers=auth_headers(id_token)
    )
    r.raise_for_status()
    return r.json()


def signup(email: str, password: str):
    r = requests.post(f"{API_BASE}/auth/signup", json={
        "email": email,
        "password": password
    })
    r.raise_for_status()
    return r.json()

def login(email: str, password: str):
    r = requests.post(f"{API_BASE}/auth/login", json={
        "email": email,
        "password": password
    })
    r.raise_for_status()
    return r.json()

def google_login(id_token: str):
    r = requests.post(f"{API_BASE}/auth/google", json={
        "id_token": id_token
    })
    r.raise_for_status()
    return r.json()

def get_messages(id_token: str, limit: int = 8):
    r = requests.get(
        f"{API_BASE}/chat/messages",
        params={"limit": limit},
        headers=auth_headers(id_token)
    )
    r.raise_for_status()
    return r.json()


def get_conversations(id_token: str, limit: int = 20):
    r = requests.get(
        f"{API_BASE}/chat/conversations",
        params={"limit": limit},
        headers=auth_headers(id_token)
    )
    r.raise_for_status()
    return r.json()


def get_conversation_messages(id_token: str, conversation_id: str, limit: int = 50):
    r = requests.get(
        f"{API_BASE}/chat/conversations/{conversation_id}/messages",
        params={"limit": limit},
        headers=auth_headers(id_token)
    )
    r.raise_for_status()
    return r.json()


def send_chat(id_token: str, message: str, conversation_id: str | None = None):
    payload = {"message": message, "conversation_id": conversation_id}
    r = requests.post(
        f"{API_BASE}/chat",
        json=payload,
        headers=auth_headers(id_token)
    )
    r.raise_for_status()
    return r.json()
