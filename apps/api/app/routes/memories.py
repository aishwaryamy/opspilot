from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from ..db import get_db
from ..services.memory import get_user_memories

router = APIRouter()

@router.get("/memories")
def list_memories(org_id: str, user_id: str, db: Session = Depends(get_db)):
    memories = get_user_memories(db, org_id, user_id)
    return {"memories": memories}
