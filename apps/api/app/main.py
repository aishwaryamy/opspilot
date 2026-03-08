import os
from dotenv import load_dotenv
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from .routes.chat import router as chat_router
from .routes.documents import router as documents_router
from .routes.uploads import router as uploads_router
from .routes.memories import router as memories_router
from .routes.conversations import router as conversations_router

load_dotenv()

app = FastAPI(title="OpsPilot API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=[os.getenv("WEB_ORIGIN", "http://localhost:3000")],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(chat_router, prefix="/v1")
app.include_router(documents_router, prefix="/v1")
app.include_router(uploads_router, prefix="/v1")
app.include_router(memories_router, prefix="/v1")
app.include_router(conversations_router, prefix="/v1")

@app.get("/")
def root():
    return {"message": "OpsPilot API is running"}

@app.get("/health")
def health():
    return {"ok": True}
