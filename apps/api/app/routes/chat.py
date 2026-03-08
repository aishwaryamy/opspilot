from fastapi import APIRouter, Depends
from pydantic import BaseModel
from sqlalchemy.orm import Session
from ..db import get_db
from ..services.agent import run_agent

router = APIRouter()

class ChatRequest(BaseModel):
    org_id: str
    user_id: str
    conversation_id: str
    message: str

class ChatResponse(BaseModel):
    answer: str
    trace_id: str

@router.post("/chat", response_model=ChatResponse)
def chat(req: ChatRequest, db: Session = Depends(get_db)):
    answer, trace_id = run_agent(
        db=db,
        org_id=req.org_id,
        user_id=req.user_id,
        conversation_id=req.conversation_id,
        user_message=req.message,
    )
    return ChatResponse(answer=answer, trace_id=trace_id)
