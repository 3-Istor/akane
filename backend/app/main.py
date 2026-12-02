from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app import telemetry
from app.config import get_settings
from app.database import check_database_connection, is_database_enabled
from app.routers import (
    admin, dojo, events, jlpt, lookups, me, pitfalls, placement, profile, session, stats, stories, village,
)
from app.routers import kanji
from app.routers import kon, survival, vigil

telemetry.configure_logging()

settings = get_settings()
app = FastAPI(title="Cloud Native Template API", telemetry=telemetry.configure_tracing())
telemetry.instrument(app)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3001"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
app.include_router(me.router)
app.include_router(session.router)
app.include_router(placement.router)
app.include_router(stories.router)
app.include_router(stats.router)
app.include_router(lookups.router)
app.include_router(pitfalls.router)
app.include_router(profile.router)
app.include_router(events.router)
app.include_router(admin.router)
app.include_router(dojo.router)
app.include_router(jlpt.router)
app.include_router(village.router)
app.include_router(kanji.router)
app.include_router(kon.router)
app.include_router(vigil.router)
app.include_router(survival.router)


@app.get("/")
async def root():
    return {
        "message": "Bienvenue sur l'API Cloud Native Template",
        "version": "1.0.0",
        "endpoints": {
            "database": "/api/db/status",
            "health": "/health",
        },
    }


@app.get("/api/db/status")
async def database_status():
    enabled = is_database_enabled()
    return {
        "enabled": enabled,
        "type": settings.db_type if enabled else None,
        "connected": check_database_connection() if enabled else False,
    }

@app.get("/health")
async def health_check():
    return {"status": "healthy"}

if __name__ == "__main__":
    import uvicorn

    uvicorn.run(app, host="0.0.0.0", port=8000)
