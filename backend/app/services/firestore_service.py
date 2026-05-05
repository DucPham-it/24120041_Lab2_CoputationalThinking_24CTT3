from datetime import datetime, timezone

from backend.app.core.firebase_config import get_firestore
from firebase_admin import firestore


def _db():
    return get_firestore()


def _conversation_collection(uid: str):
    return _db().collection("conversations").document(uid).collection("items")


def _conversation_doc(uid: str, conversation_id: str):
    return _conversation_collection(uid).document(conversation_id)


def _message_collection(uid: str, conversation_id: str):
    return _conversation_doc(uid, conversation_id).collection("messages")


def _clean_text(text: str) -> str:
    return " ".join(str(text).split())


def build_conversation_title(text: str, limit: int = 48) -> str:
    clean_text = _clean_text(text)
    if not clean_text:
        return "Cuộc trò chuyện mới"
    if len(clean_text) <= limit:
        return clean_text
    return f"{clean_text[:limit].rstrip()}..."


def _serialize_conversation(doc_id: str, payload: dict):
    return {
        "id": doc_id,
        "uid": payload.get("uid"),
        "email": payload.get("email"),
        "title": payload.get("title", "Cuộc trò chuyện mới"),
        "provider": payload.get("provider", "ollama"),
        "model": payload.get("model", ""),
        "last_user_message": payload.get("last_user_message", ""),
        "last_assistant_reply": payload.get("last_assistant_reply", ""),
        "message_count": payload.get("message_count", 0),
        "created_at": payload.get("created_at"),
        "updated_at": payload.get("updated_at"),
    }


def create_conversation(
    uid: str,
    email: str | None,
    first_message: str,
    provider: str = "ollama",
    model: str = "",
):
    now = datetime.now(timezone.utc)
    doc = {
        "uid": uid,
        "email": email,
        "title": build_conversation_title(first_message),
        "provider": provider,
        "model": model,
        "last_user_message": _clean_text(first_message),
        "last_assistant_reply": "",
        "message_count": 0,
        "created_at": now,
        "updated_at": now,
    }
    ref = _conversation_collection(uid).document()
    ref.set(doc)
    return _serialize_conversation(ref.id, doc)


def get_conversation(uid: str, conversation_id: str):
    snapshot = _conversation_doc(uid, conversation_id).get()
    if not snapshot.exists:
        return None
    return _serialize_conversation(snapshot.id, snapshot.to_dict())


def load_conversations(uid: str, limit: int = 20):
    query = (
        _conversation_collection(uid)
        .order_by("updated_at", direction=firestore.Query.DESCENDING)
        .limit(limit)
    )

    return [
        _serialize_conversation(doc.id, doc.to_dict())
        for doc in query.stream()
    ]


def save_message(uid: str, conversation_id: str, role: str, content: str):
    doc = {
        "role": role,
        "content": content,
        "ts": datetime.now(timezone.utc),
    }
    _message_collection(uid, conversation_id).add(doc)


def load_conversation_messages(uid: str, conversation_id: str, limit: int = 50):
    query = (
        _message_collection(uid, conversation_id)
        .order_by("ts", direction=firestore.Query.DESCENDING)
        .limit(limit)
    )

    docs = list(query.stream())
    docs.reverse()

    return [
        {
            "role": doc.to_dict().get("role", "assistant"),
            "content": doc.to_dict().get("content", ""),
        }
        for doc in docs
    ]


def update_conversation_after_reply(
    uid: str,
    conversation_id: str,
    user_message: str,
    assistant_reply: str,
    provider: str = "ollama",
    model: str = "",
):
    _conversation_doc(uid, conversation_id).set(
        {
            "provider": provider,
            "model": model,
            "last_user_message": _clean_text(user_message),
            "last_assistant_reply": _clean_text(assistant_reply),
            "updated_at": datetime.now(timezone.utc),
            "message_count": firestore.Increment(2),
        },
        merge=True,
    )
