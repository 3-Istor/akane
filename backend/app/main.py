from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app import mcp_server, telemetry
from app.config import get_settings
from app.database import check_database_connection, is_database_enabled
from app.routers import (
    admin, dojo, events, jlpt, lookups, me, pitfalls, placement, profile, session, stats, stories, village,
)
from app.routers import kanji
from app.routers import origins
from app.routers import kon, night, survival, vigil, writing
from app.routers import twins
from app.routers import atelier
from app.routers import kon, night, survival, vigil
from app.routers import scenes
from app.routers import suggestions
from app.routers import bilan
from app.routers import time_spent
from app.routers import home
from app.routers import monde
from app.routers import map as map_router
from app.routers import carnet
from app.routers import episodes as episodes_router
from app.routers import news as news_router
from app.routers import kana as kana_router
from app.routers import calendrier as calendrier_router

telemetry.configure_logging()

settings = get_settings()


@asynccontextmanager
async def lifespan(_app: FastAPI):
    # La boucle de nuit: the MCP session manager runs for the life of the API (nothing when MCP_ENABLED is off).
    async with mcp_server.endpoint.running():
        yield


app = FastAPI(title="Cloud Native Template API", telemetry=telemetry.configure_tracing(), lifespan=lifespan)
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
app.include_router(origins.router)
app.include_router(kon.router)
app.include_router(vigil.router)
app.include_router(survival.router)
app.include_router(night.router)
app.include_router(writing.router)
app.include_router(twins.router)
app.include_router(atelier.router)
app.include_router(scenes.router)
app.include_router(suggestions.router)
app.include_router(bilan.router)
app.include_router(time_spent.router)
app.include_router(home.router)
app.include_router(monde.router)
app.include_router(map_router.router)
app.include_router(carnet.router)
app.include_router(episodes_router.router)
app.include_router(news_router.router)
app.include_router(kana_router.router)
app.include_router(calendrier_router.router)
# The night agent's MCP tools, on the API's port. The public nginx forwards only /api/*: the AI gateway alone reaches
# /mcp, and the endpoint checks its token anyway (app/mcp_server.py).
app.add_route(mcp_server.MCP_PATH, mcp_server.endpoint, include_in_schema=False)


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
