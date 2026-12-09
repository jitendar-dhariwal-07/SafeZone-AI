import asyncio
from contextlib import asynccontextmanager
from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from app.api import analytics, auth, cameras, incidents, monitoring, settings as settings_router, zones
from app.core.config import get_settings
from app.core.logging import setup_logging
from app.database.init_db import init_database
from app.services.monitor_service import orchestrator
from app.websocket.manager import ws_manager

settings = get_settings()
logger = setup_logging(debug=settings.DEBUG)


@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("Starting %s (%s)", settings.APP_NAME, settings.APP_ENV)
    ws_manager.set_event_loop(asyncio.get_running_loop())
    init_database(seed_demo=True)
    yield
    logger.info("Stopping active camera workers...")
    orchestrator.stop_all()
    logger.info("Shutting down %s", settings.APP_NAME)


app = FastAPI(
    title=settings.APP_NAME,
    version="1.0.0",
    description="Real-Time Industrial Safety Monitoring & Risk Intelligence System",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router)
app.include_router(cameras.router)
app.include_router(monitoring.router)
app.include_router(zones.router)
app.include_router(incidents.router)
app.include_router(analytics.router)
app.include_router(settings_router.router)


@app.get("/api/health", tags=["Health"])
def health_check():
    return {
        "status": "ok",
        "app": settings.APP_NAME,
        "environment": settings.APP_ENV,
        "database_mode": "supabase_postgres" if settings.is_supabase_configured else "sqlite_local",
        "vision_mode": settings.VISION_MODE,
        "active_cameras": orchestrator.get_status()["active_count"],
    }


@app.websocket("/ws/live")
async def websocket_live(websocket: WebSocket):
    await ws_manager.connect(websocket)
    try:
        await websocket.send_json({"type": "connected", "status": orchestrator.get_status()})
        while True:
            # Keep connection open; respond to client pings
            msg = await websocket.receive_text()
            if msg == "ping":
                await websocket.send_json({"type": "pong"})
    except WebSocketDisconnect:
        ws_manager.disconnect(websocket)
    except Exception:
        ws_manager.disconnect(websocket)
