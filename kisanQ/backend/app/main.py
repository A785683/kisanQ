import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import text

from backend.app.api import admin, auth, bookings, centres, farmers, grievance, queue, simulator, slots, staff, websocket
from backend.app.config import settings
from backend.app.database import Base, close_redis, engine, init_redis

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(name)s: %(message)s")
logger = logging.getLogger("kisanq")


@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("Starting KisanQ in %s mode", settings.ENVIRONMENT)
    # Schema management:
    # - Fresh DBs: create_all provides bootstrap; Alembic recommended for upgrades.
    # - Existing populated DBs: run backend/scripts/migrate_safe.py before startup.
    if settings.AUTO_CREATE_SCHEMA:
        logger.info("Ensuring database schema exists (create_all)...")
        async with engine.begin() as conn:
            await conn.run_sync(Base.metadata.create_all)
            if conn.dialect.name == "sqlite":
                await conn.execute(text("PRAGMA foreign_keys=ON"))
        logger.info("Database schema check complete.")

    if settings.AUTO_SEED_ON_STARTUP:
        from backend.app.seeds.seed_data import seed_database

        logger.info("AUTO_SEED_ON_STARTUP=true: ensuring initial centres, rolling slots, and staff accounts...")
        await seed_database(seed_demo_bookings=False)

    await init_redis()
    try:
        yield
    finally:
        await close_redis()
        logger.info("Shutting down KisanQ service.")

app = FastAPI(
    title="KisanQ (किसानQ) API",
    description=(
        "Production-grade procurement slot booking, live queue estimation (EWMA), "
        "step-by-step status tracking, and SMS/IVR gateway for Smart India Hackathon 2026."
    ),
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
    lifespan=lifespan
)

# CORS for React PWA
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# API Routers
api_v1 = settings.API_V1_STR
app.include_router(auth.router, prefix=api_v1)
app.include_router(centres.router, prefix=api_v1)
app.include_router(slots.router, prefix=api_v1)
app.include_router(bookings.router, prefix=api_v1)
app.include_router(queue.router, prefix=api_v1)
app.include_router(staff.router, prefix=api_v1)
app.include_router(admin.router, prefix=api_v1)
app.include_router(simulator.router, prefix=api_v1)
app.include_router(grievance.router, prefix=api_v1)
app.include_router(farmers.router, prefix=api_v1)
app.include_router(websocket.router)

@app.get("/")
async def root():
    return {
        "portal": "KisanQ (किसानQ)",
        "tagline": "लाइन नहीं, अपना स्लॉट। Book a slot. Skip the queue.",
        "version": "1.0.0",
        "team": "Tech Alchemists (Smart India Hackathon 2026 Prototype)",
        "docs": "/docs",
        "health": "/health"
    }

@app.get("/health")
async def health():
    return {"status": "HEALTHY", "system": "KisanQ Core API"}
