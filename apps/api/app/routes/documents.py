import uuid
from fastapi import APIRouter, Depends
from pydantic import BaseModel
from sqlalchemy.orm import Session
from sqlalchemy import text

from ..db import get_db
from ..services.chunking import chunk_text
from ..services.embeddings import embed_text

router = APIRouter()

class DocumentRequest(BaseModel):
    org_id: str
    title: str
    text: str

@router.post("/documents")
def ingest_document(req: DocumentRequest, db: Session = Depends(get_db)):
    doc_id = str(uuid.uuid4())

    db.execute(text("""
        INSERT INTO documents (id, org_id, source, title, raw_text)
        VALUES (:id, :org_id, 'upload', :title, :raw_text)
    """), {
        "id": doc_id,
        "org_id": req.org_id,
        "title": req.title,
        "raw_text": req.text
    })

    chunks = chunk_text(req.text)

    for chunk in chunks:
        embedding = embed_text(chunk)
        db.execute(text("""
            INSERT INTO chunks (id, document_id, org_id, content, embedding)
            VALUES (:id, :document_id, :org_id, :content, CAST(:embedding AS vector))
        """), {
            "id": str(uuid.uuid4()),
            "document_id": doc_id,
            "org_id": req.org_id,
            "content": chunk,
            "embedding": str(embedding)
        })

    db.commit()

    return {
        "status": "ok",
        "document_id": doc_id,
        "chunks": len(chunks)
    }

@router.get("/documents")
def list_documents(org_id: str, db: Session = Depends(get_db)):
    rows = db.execute(text("""
        SELECT id, title, source, created_at
        FROM documents
        WHERE org_id = :org_id
        ORDER BY created_at DESC
        LIMIT 50
    """), {"org_id": org_id}).mappings().all()

    return {"documents": [dict(r) for r in rows]}
