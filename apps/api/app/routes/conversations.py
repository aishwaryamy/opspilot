from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from sqlalchemy import text

from ..db import get_db

router = APIRouter()

@router.get("/messages")
def list_messages(conversation_id: str, db: Session = Depends(get_db)):
    rows = db.execute(text("""
        SELECT id, role, content, tool_name, created_at
        FROM messages
        WHERE conversation_id = :conversation_id
        ORDER BY created_at ASC
    """), {"conversation_id": conversation_id}).mappings().all()

    return {"messages": [dict(r) for r in rows]}
