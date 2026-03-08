import uuid
from fastapi import APIRouter, Depends, UploadFile, File, Form, HTTPException
from sqlalchemy.orm import Session
from sqlalchemy import text

from ..db import get_db
from ..services.chunking import chunk_text
from ..services.embeddings import embed_text

router = APIRouter()

@router.post("/upload-text-file")
async def upload_text_file(
    org_id: str = Form(...),
    title: str = Form(...),
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
):
    if not file.filename.endswith(".txt"):
        raise HTTPException(status_code=400, detail="Only .txt files are supported right now")

    raw = await file.read()
    text_content = raw.decode("utf-8", errors="ignore").strip()

    if not text_content:
        raise HTTPException(status_code=400, detail="Uploaded file is empty")

    doc_id = str(uuid.uuid4())

    db.execute(text("""
        INSERT INTO documents (id, org_id, source, title, raw_text)
        VALUES (:id, :org_id, 'file_upload', :title, :raw_text)
    """), {
        "id": doc_id,
        "org_id": org_id,
        "title": title,
        "raw_text": text_content
    })

    chunks = chunk_text(text_content)

    for chunk in chunks:
        embedding = embed_text(chunk)
        db.execute(text("""
            INSERT INTO chunks (id, document_id, org_id, content, embedding)
            VALUES (:id, :document_id, :org_id, :content, CAST(:embedding AS vector))
        """), {
            "id": str(uuid.uuid4()),
            "document_id": doc_id,
            "org_id": org_id,
            "content": chunk,
            "embedding": str(embedding)
        })

    db.commit()

    return {
        "status": "ok",
        "document_id": doc_id,
        "chunks": len(chunks),
        "filename": file.filename
    }
