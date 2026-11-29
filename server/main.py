"""StudentLife FastAPI + Socket.IO ASGI Server Entrypoint."""

from contextlib import asynccontextmanager
from pathlib import Path

import socketio
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from app.config import BASE_DIR, CORS_ORIGINS, UPLOAD_DIR
from app.controllers.notif_ctrl import sio
from app.database import Base, engine
import app.models  # noqa: F401 - register all 24 ORM models
from app.views import (
    admin_routes,
    auth_routes,
    campus_routes,
    community_routes,
    document_routes,
    feed_routes,
    group_routes,
    notif_routes,
    post_routes,
    qa_routes,
)


@asynccontextmanager
async def lifespan(_app: FastAPI):
    """Ensure local upload directory and PostgreSQL tables exist on server startup."""
    UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
    Base.metadata.create_all(bind=engine)
    yield


fastapi_app = FastAPI(
    title="StudentLife API",
    description="Mạng xã hội phục vụ đời sống sinh viên (Client-Server MVC + Socket.IO)",
    version="1.0.0",
    lifespan=lifespan,
)

fastapi_app.add_middleware(
    CORSMiddleware,
    allow_origins=CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

uploads_root: Path = BASE_DIR / "uploads"
uploads_root.mkdir(parents=True, exist_ok=True)
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
fastapi_app.mount("/uploads", StaticFiles(directory=str(uploads_root)), name="uploads")

# Mount all M1 - M10 REST API routers
fastapi_app.include_router(auth_routes.router)
fastapi_app.include_router(community_routes.router)
fastapi_app.include_router(post_routes.router)
fastapi_app.include_router(document_routes.router)
fastapi_app.include_router(qa_routes.router)
fastapi_app.include_router(group_routes.router)
fastapi_app.include_router(campus_routes.router)
fastapi_app.include_router(feed_routes.router)
fastapi_app.include_router(notif_routes.router)
fastapi_app.include_router(admin_routes.router)


@fastapi_app.get("/health", tags=["Health"])
def health_check():
    """Health check endpoint for Render / local monitoring."""
    return {"status": "ok", "service": "StudentLife Server"}


# Wrap FastAPI inside Socket.IO ASGIApp so REST & WebSocket share one port
app = socketio.ASGIApp(sio, other_asgi_app=fastapi_app)
