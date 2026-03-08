from sqlalchemy import text
from sqlalchemy.orm import Session
from .embeddings import embed_text

def retrieve_chunks(db: Session, org_id: str, query: str, limit: int = 5):
    query_embedding = embed_text(query)

    sql = text("""
        SELECT
            c.id,
            c.content,
            c.document_id,
            d.title,
            1 - (c.embedding <=> CAST(:embedding AS vector)) AS score
        FROM chunks c
        JOIN documents d ON d.id = c.document_id
        WHERE c.org_id = :org_id
          AND c.embedding IS NOT NULL
        ORDER BY c.embedding <=> CAST(:embedding AS vector)
        LIMIT :limit
    """)

    rows = db.execute(sql, {
        "org_id": org_id,
        "embedding": str(query_embedding),
        "limit": limit
    }).mappings().all()

    return [dict(r) for r in rows]
