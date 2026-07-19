from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import Dict, Any, List
from pydantic import BaseModel

from backend.database.session import get_db
from backend.models.user import User
from backend.models.bill_models import ChatHistory
from backend.api.endpoints.auth import get_current_user
from backend.services.advisor_chat import get_chatbot_response

router = APIRouter()

# Schema for Chat Message
class ChatMessageRequest(BaseModel):
    message: str

@router.post("/chat/message", summary="Send a prompt to the AI Energy Advisor and get contextual recommendations")
def send_chat_message(
    request: ChatMessageRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Saves user message, runs the local contextual advisor engine, saves advisor response, and returns it.
    """
    if not request.message.strip():
        raise HTTPException(status_code=400, detail="Message cannot be empty.")

    # 1. Save user message to history
    user_msg = ChatHistory(
        user_id=current_user.id,
        sender="user",
        message=request.message
    )
    db.add(user_msg)
    db.commit()

    # 2. Get advisor response
    try:
        response_text = get_chatbot_response(db, current_user.id, request.message)
    except Exception as e:
        response_text = f"Apologies, I encountered an error while processing your request: {str(e)}"

    # 3. Save advisor response to history
    advisor_msg = ChatHistory(
        user_id=current_user.id,
        sender="advisor",
        message=response_text
    )
    db.add(advisor_msg)
    db.commit()

    return {
        "sender": "advisor",
        "message": response_text
    }

@router.get("/chat/history", summary="Fetch AI advisor chat history for current user")
def get_chat_history(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Returns the complete chat logs chronological history for the authorized user.
    """
    history = db.query(ChatHistory).filter(ChatHistory.user_id == current_user.id).order_by(ChatHistory.created_at.asc()).all()
    return [
        {
            "id": h.id,
            "sender": h.sender,
            "message": h.message,
            "created_at": h.created_at
        }
        for h in history
    ]

@router.delete("/chat/clear", summary="Clear AI advisor chat logs")
def clear_chat_history(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Wipes chat records from the database table for this user account.
    """
    try:
        db.query(ChatHistory).filter(ChatHistory.user_id == current_user.id).delete()
        db.commit()
        return {"status": "success", "message": "Conversation history cleared."}
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=f"Failed to clear history: {str(e)}")
