import os
import json
import uuid
from typing import List, Dict, Any
from dotenv import load_dotenv
from openai import OpenAI
from sqlalchemy.orm import Session
from sqlalchemy import text

load_dotenv()

client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))

ALLOWED_KEYS = {
    "communication_preference",
    "career_goal",
    "user_goal",
    "project",
    "role",
    "constraint",
}

def normalize_key(raw_key: str) -> str:
    raw = (raw_key or "").strip().lower()

    mapping = {
        "user_preference": "communication_preference",
        "preference": "communication_preference",
        "communication_style": "communication_preference",
        "goal": "user_goal",
        "career": "career_goal",
    }

    key = mapping.get(raw, raw)
    if key in ALLOWED_KEYS:
        return key
    return "user_goal"

def extract_memories_from_message(message: str) -> List[Dict[str, Any]]:
    prompt = f"""
You extract durable user memories from chat messages.

Only extract facts that are likely to matter in future conversations:
- preferences
- role
- goals
- projects
- important constraints

Avoid duplicates. Use only one of these keys:
communication_preference
career_goal
user_goal
project
role
constraint

Return strict JSON:
{{
  "memories": [
    {{
      "key": "communication_preference",
      "value": {{"summary": "Prefers concise answers"}}
    }}
  ]
}}

User message:
{message}
"""

    response = client.chat.completions.create(
        model=os.getenv("OPENAI_MODEL", "gpt-4.1-mini"),
        messages=[{"role": "user", "content": prompt}],
        response_format={"type": "json_object"},
    )

    content = response.choices[0].message.content or '{"memories":[]}'
    data = json.loads(content)
    memories = data.get("memories", [])

    cleaned = []
    seen = set()

    for memory in memories:
        key = normalize_key(memory.get("key", ""))
        value = memory.get("value", {})
        summary = (value.get("summary") or "").strip()

        if not summary:
            continue

        fingerprint = (key, summary.lower())
        if fingerprint in seen:
            continue

        seen.add(fingerprint)
        cleaned.append({
            "key": key,
            "value": {"summary": summary}
        })

    return cleaned

def save_memories(db: Session, org_id: str, user_id: str, memories: List[Dict[str, Any]]) -> int:
    count = 0

    for memory in memories:
        key = normalize_key(memory.get("key"))
        value = memory.get("value")

        if not key or value is None:
            continue

        existing = db.execute(text("""
            SELECT id FROM memories
            WHERE org_id = :org_id
              AND user_id = :user_id
              AND scope = 'user'
              AND key = :key
        """), {
            "org_id": org_id,
            "user_id": user_id,
            "key": key
        }).mappings().first()

        if existing:
            db.execute(text("""
                UPDATE memories
                SET value = :value, updated_at = now()
                WHERE id = :id
            """), {
                "id": existing["id"],
                "value": json.dumps(value)
            })
        else:
            db.execute(text("""
                INSERT INTO memories (id, org_id, user_id, scope, key, value)
                VALUES (:id, :org_id, :user_id, 'user', :key, :value)
            """), {
                "id": str(uuid.uuid4()),
                "org_id": org_id,
                "user_id": user_id,
                "key": key,
                "value": json.dumps(value)
            })

        count += 1

    db.commit()
    return count

def get_user_memories(db: Session, org_id: str, user_id: str) -> List[Dict[str, Any]]:
    rows = db.execute(text("""
        SELECT key, value, updated_at
        FROM memories
        WHERE org_id = :org_id
          AND user_id = :user_id
          AND scope = 'user'
        ORDER BY updated_at DESC
    """), {
        "org_id": org_id,
        "user_id": user_id
    }).mappings().all()

    return [dict(r) for r in rows]
