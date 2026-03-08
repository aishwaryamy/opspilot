import os
import json
import uuid
import time
from typing import Any, Dict, List, Tuple
from dotenv import load_dotenv
from openai import OpenAI
from sqlalchemy.orm import Session
from sqlalchemy import text

from .retrieval import retrieve_chunks
from .memory import extract_memories_from_message, save_memories, get_user_memories

load_dotenv()

client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))

def tool_get_time(_: Dict[str, Any]) -> Dict[str, Any]:
    return {"now_iso": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())}

def tool_sql_query(args: Dict[str, Any], db: Session, org_id: str) -> Dict[str, Any]:
    query = args.get("query", "")
    q = query.strip().lower()

    if not q.startswith("select"):
        return {"error": "Only SELECT queries are allowed."}

    if "org_id" not in q:
        return {"error": "Query must filter by org_id."}

    rows = db.execute(text(query), {"org_id": org_id}).mappings().all()
    return {"rows": [dict(r) for r in rows[:50]], "row_count": len(rows)}

def tool_write_memory(args: Dict[str, Any], db: Session, org_id: str, user_id: str) -> Dict[str, Any]:
    key = args["key"]
    value = args["value"]
    scope = args.get("scope", "user")

    existing = db.execute(text("""
        select id from memories
        where org_id = :org_id and user_id = :user_id and scope = :scope and key = :key
    """), {
        "org_id": org_id,
        "user_id": user_id,
        "scope": scope,
        "key": key
    }).mappings().first()

    if existing:
        db.execute(text("""
            update memories
            set value = :value, updated_at = now()
            where id = :id
        """), {
            "id": existing["id"],
            "value": json.dumps(value)
        })
    else:
        db.execute(text("""
            insert into memories (id, org_id, user_id, scope, key, value)
            values (:id, :org_id, :user_id, :scope, :key, :value)
        """), {
            "id": str(uuid.uuid4()),
            "org_id": org_id,
            "user_id": user_id,
            "scope": scope,
            "key": key,
            "value": json.dumps(value)
        })

    db.commit()
    return {"ok": True}

def tool_read_memory(args: Dict[str, Any], db: Session, org_id: str, user_id: str) -> Dict[str, Any]:
    key = args["key"]
    scope = args.get("scope", "user")
    row = db.execute(text("""
        select value from memories
        where org_id = :org_id and user_id = :user_id and scope = :scope and key = :key
    """), {
        "org_id": org_id,
        "user_id": user_id,
        "scope": scope,
        "key": key
    }).mappings().first()

    return {"value": row["value"] if row else None}

TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "get_time",
            "description": "Get the current UTC time as ISO string.",
            "parameters": {"type": "object", "properties": {}, "required": []},
        },
    },
    {
        "type": "function",
        "function": {
            "name": "sql_query",
            "description": "Run a read-only SQL query (SELECT only). Must filter by org_id.",
            "parameters": {
                "type": "object",
                "properties": {"query": {"type": "string"}},
                "required": ["query"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "read_memory",
            "description": "Read a stored memory value for the user.",
            "parameters": {
                "type": "object",
                "properties": {
                    "key": {"type": "string"},
                    "scope": {"type": "string"}
                },
                "required": ["key"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "write_memory",
            "description": "Write/update a stored memory value for the user.",
            "parameters": {
                "type": "object",
                "properties": {
                    "key": {"type": "string"},
                    "scope": {"type": "string"},
                    "value": {"type": "object"},
                },
                "required": ["key", "value"],
            },
        },
    },
]

def rag_retrieve(db: Session, org_id: str, query: str) -> List[Dict[str, Any]]:
    return retrieve_chunks(db=db, org_id=org_id, query=query, limit=5)

def run_agent(db: Session, org_id: str, user_id: str, conversation_id: str, user_message: str) -> Tuple[str, str]:
    trace_id = str(uuid.uuid4())

    db.execute(text("""
        insert into messages (id, conversation_id, org_id, role, content)
        values (:id, :conversation_id, :org_id, 'user', :content)
    """), {
        "id": str(uuid.uuid4()),
        "conversation_id": conversation_id,
        "org_id": org_id,
        "content": user_message
    })
    db.commit()

    extracted = extract_memories_from_message(user_message)
    saved_count = save_memories(db, org_id, user_id, extracted)
    user_memories = get_user_memories(db, org_id, user_id)
    retrieved = rag_retrieve(db, org_id, user_message)

    system = (
        "You are OpsPilot, an assistant for engineering and ops teams.\n"
        "Use tools when needed.\n"
        "Use saved user memory when it helps personalize the response.\n"
        "If retrieved context is provided, use it and cite sources like [Source: <title>].\n"
        "If the answer is not fully supported by context, say you are not fully sure.\n"
        "Be concise and accurate."
    )

    messages: List[Dict[str, Any]] = [
        {"role": "system", "content": system},
    ]

    if user_memories:
        memory_blob = "\n".join(
            [
                f"- {m['key']}: {m['value']}"
                for m in user_memories
            ]
        )
        messages.append({
            "role": "system",
            "content": f"Saved user memory:\n{memory_blob}"
        })

    if retrieved:
        context_blob = "\n\n".join(
            [
                f"[Source: {r['title']}] {r['content']}"
                for r in retrieved
            ]
        )
        messages.append({
            "role": "system",
            "content": f"Retrieved context:\n{context_blob}"
        })

    messages.append({"role": "user", "content": user_message})

    tool_budget = 6
    for _ in range(tool_budget):
        resp = client.chat.completions.create(
            model=os.getenv("OPENAI_MODEL", "gpt-4.1-mini"),
            messages=messages,
            tools=TOOLS,
            tool_choice="auto",
        )
        msg = resp.choices[0].message

        if msg.tool_calls:
            messages.append({
                "role": "assistant",
                "content": msg.content or "",
                "tool_calls": msg.tool_calls
            })

            for tc in msg.tool_calls:
                name = tc.function.name
                args = json.loads(tc.function.arguments or "{}")

                if name == "get_time":
                    out = tool_get_time(args)
                elif name == "sql_query":
                    out = tool_sql_query(args, db=db, org_id=org_id)
                elif name == "read_memory":
                    out = tool_read_memory(args, db=db, org_id=org_id, user_id=user_id)
                elif name == "write_memory":
                    out = tool_write_memory(args, db=db, org_id=org_id, user_id=user_id)
                else:
                    out = {"error": f"Unknown tool: {name}"}

                messages.append({
                    "role": "tool",
                    "tool_call_id": tc.id,
                    "content": json.dumps(out)
                })

            continue

        final = msg.content or ""

        db.execute(text("""
            insert into messages (id, conversation_id, org_id, role, content)
            values (:id, :conversation_id, :org_id, 'assistant', :content)
        """), {
            "id": str(uuid.uuid4()),
            "conversation_id": conversation_id,
            "org_id": org_id,
            "content": final
        })

        db.execute(text("""
            insert into traces (id, org_id, conversation_id, name, status, meta)
            values (:id, :org_id, :conversation_id, :name, 'ok', :meta)
        """), {
            "id": trace_id,
            "org_id": org_id,
            "conversation_id": conversation_id,
            "name": "chat.run",
            "meta": json.dumps({
                "model": os.getenv("OPENAI_MODEL", "gpt-4.1-mini"),
                "retrieved_count": len(retrieved),
                "saved_memory_count": saved_count
            })
        })

        db.commit()
        return final, trace_id

    fallback = "I hit my tool budget while working on that."
    return fallback, trace_id
