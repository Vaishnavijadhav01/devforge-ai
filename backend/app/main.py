from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.core.config import get_settings
from app.db.database import Base, engine
from app.models import models  # noqa: F401 ensures models are registered
from app.api import auth, projects, workflow, ws_routes

settings = get_settings()

app = FastAPI(
    title=settings.APP_NAME,
    description="Multi-agent AI software engineering platform API",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.on_event("startup")
def on_startup():
    # For local dev convenience. In production, use Alembic migrations instead.
    Base.metadata.create_all(bind=engine)


@app.get("/api/health")
def health():
    return {"status": "ok", "app": settings.APP_NAME}


app.include_router(auth.router)
app.include_router(projects.router)
app.include_router(workflow.router)
app.include_router(ws_routes.router)
