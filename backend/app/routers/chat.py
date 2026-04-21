from fastapi import APIRouter, Depends, HTTPException, Query

from backend.app.dependencies.auth import get_current_user
from backend.app.schemas.chat import ChatRequest
from backend.app.services.firestore_service import (
    create_conversation,
    get_conversation,
    load_conversation_messages,
    load_conversations,
    save_message,
    update_conversation_after_reply,
)
from backend.app.services.ollama_service import MODEL, chat_with_model

router = APIRouter(prefix="/chat", tags=["chat"])

WELCOME_MESSAGE = {
    "role": "assistant",
    "content": "Xin chào, tôi là Mika. Tôi có thể giúp gì cho bạn?"
}


@router.get("/messages")
def get_messages(
    conversation_id: str | None = Query(default=None),
    limit: int = Query(default=8, ge=1, le=50),
    user=Depends(get_current_user),
):
    if not conversation_id:
        return [WELCOME_MESSAGE]

    conversation = get_conversation(user["uid"], conversation_id)
    if not conversation:
        raise HTTPException(status_code=404, detail="Conversation not found")

    msgs = load_conversation_messages(user["uid"], conversation_id, limit=limit)
    return msgs if msgs else [WELCOME_MESSAGE]


@router.get("/conversations")
def get_conversation_list(limit: int = Query(default=20, ge=1, le=100), user=Depends(get_current_user)):
    return load_conversations(user["uid"], limit=limit)


@router.get("/conversations/{conversation_id}/messages")
def get_conversation_messages(
    conversation_id: str,
    limit: int = Query(default=50, ge=1, le=200),
    user=Depends(get_current_user),
):
    conversation = get_conversation(user["uid"], conversation_id)
    if not conversation:
        raise HTTPException(status_code=404, detail="Conversation not found")

    msgs = load_conversation_messages(user["uid"], conversation_id, limit=limit)
    return msgs if msgs else [WELCOME_MESSAGE]


@router.post("")
def chat(payload: ChatRequest, user=Depends(get_current_user)):
    try:
        conversation_id = payload.conversation_id
        conversation = None

        if conversation_id:
            conversation = get_conversation(user["uid"], conversation_id)
            if not conversation:
                raise HTTPException(status_code=404, detail="Conversation not found")
        else:
            conversation = create_conversation(
                uid=user["uid"],
                email=user.get("email"),
                first_message=payload.message,
                provider="ollama",
                model=MODEL,
            )
            conversation_id = conversation["id"]

        save_message(user["uid"], conversation_id, "user", payload.message)

        history = load_conversation_messages(user["uid"], conversation_id, limit=8)
        reply = chat_with_model(history)

        save_message(user["uid"], conversation_id, "assistant", reply)
        update_conversation_after_reply(
            uid=user["uid"],
            conversation_id=conversation_id,
            user_message=payload.message,
            assistant_reply=reply,
            provider="ollama",
            model=MODEL,
        )

        return {
            "reply": reply,
            "conversation_id": conversation_id,
            "title": conversation["title"] if conversation else None,
        }
    except Exception as e:
        if isinstance(e, HTTPException):
            raise e
        raise HTTPException(status_code=500, detail=str(e))
