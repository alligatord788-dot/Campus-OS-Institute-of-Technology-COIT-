"""Campus OS API entry point. Run: uvicorn app.main:app --reload --port 8000"""
from __future__ import annotations

import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy import select

from .config import settings
from .db import Base, SessionLocal, engine
from .models import User

logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s %(message)s")
log = logging.getLogger("campus_os")


SCHEMA_MARKERS = {"courses": "prerequisites_json", "campus_activities": "points", "course_materials": "text"}


def _schema_outdated() -> bool:
    """True when the database was created by an older version (a table or column this version needs is missing)."""
    from sqlalchemy import inspect
    insp = inspect(engine)
    tables = set(insp.get_table_names())
    if "users" not in tables:
        return False
    for table, column in SCHEMA_MARKERS.items():
        if table not in tables or column not in {c["name"] for c in insp.get_columns(table)}:
            return True
    return False


def init_db() -> None:
    from .ml import pipeline
    from .seed.seed import reset_and_seed
    if _schema_outdated():
        log.info("Database comes from an older version: rebuilding it with fresh sample data")
        reset_and_seed()
    Base.metadata.create_all(engine)
    with SessionLocal() as db:
        if db.scalar(select(User.id).limit(1)) is None:
            log.info("Empty database: seeding demo data")
            reset_and_seed()
    with SessionLocal() as db:
        pipeline.bootstrap(db)
        from .services.fees import refresh_all
        refresh_all(db)


@asynccontextmanager
async def lifespan(_: FastAPI):
    init_db()
    yield


app = FastAPI(title="Campus OS API", version="1.0.0", lifespan=lifespan,
              docs_url="/api/docs" if settings.app_env != "production" else None, openapi_url="/api/openapi.json")
app.add_middleware(CORSMiddleware, allow_origins=settings.cors_origins, allow_credentials=True,
                   allow_methods=["*"], allow_headers=["*"])


@app.exception_handler(Exception)
async def unhandled(_: Request, exc: Exception):
    # Never echo internals (could include headers or config) to the client.
    log.exception("Unhandled error: %s", type(exc).__name__)
    return JSONResponse(status_code=500, content={"detail": "Something went wrong. Please try again."})


@app.get("/api/health")
def health() -> dict:
    return {"ok": True, "demo_mode": settings.demo_mode}


from .routers import admin, auth, copilot, faculty, learn, public, student  # noqa: E402

for r in (auth.router, faculty.router, learn.router, student.router, admin.router, copilot.router, public.router):
    app.include_router(r)
