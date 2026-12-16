from __future__ import annotations

from contextlib import asynccontextmanager
import logging

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.routes import router
from app.config import get_settings
from app.db.session import SessionLocal, init_db
from app.seed.synthetic import ensure_seed_data

logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(_: FastAPI):
    init_db()
    with SessionLocal() as db:
        result = ensure_seed_data(db, force=False)
        if result.get("seeded"):
            logger.info("Seeded Vaada initial synthetic boutique data: %s", result)
    yield


def create_app() -> FastAPI:
    settings = get_settings()
    app = FastAPI(
        title="Vaada API",
        description="Promise-keeping intelligence for small Indian boutiques powered by Hindsight memory & Groq.",
        version="0.1.0",
        lifespan=lifespan,
    )

    origins = [o.strip() for o in settings.cors_origins.split(",") if o.strip()]
    app.add_middleware(
        CORSMiddleware,
        allow_origins=origins or ["*"],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    app.include_router(router)
    return app


app = create_app()
