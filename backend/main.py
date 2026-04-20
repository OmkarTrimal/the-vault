import logging
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from pathlib import Path

from database import init_db
from routers import vault, archive, verify

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
    datefmt="%H:%M:%S",
)

logger = logging.getLogger("vault")


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application startup and shutdown."""
    logger.info("🔐 The Vault is starting up...")
    await init_db()
    logger.info("📦 Database initialized")
    logger.info("🚀 The Vault is ready! Open http://localhost:8000 in your browser.")
    yield
    logger.info("🔒 The Vault is shutting down...")


# Create FastAPI app
app = FastAPI(
    title="The Vault",
    description=(
        "Decentralized video archival & verification tool. "
        "Download videos from X/Twitter and Telegram, preserve them on IPFS, "
        "and package them with proof-of-origin metadata."
    ),
    version="1.0.0",
    lifespan=lifespan,
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include API routers
app.include_router(vault.router)
app.include_router(archive.router)
app.include_router(verify.router)

# Serve frontend static files
frontend_dir = Path(__file__).parent.parent / "frontend"
if frontend_dir.exists():
    app.mount("/css", StaticFiles(directory=str(frontend_dir / "css")), name="css")
    app.mount("/js", StaticFiles(directory=str(frontend_dir / "js")), name="js")
    app.mount("/assets", StaticFiles(directory=str(frontend_dir / "assets")), name="assets")
    
    downloads_dir = frontend_dir.parent / "downloads"
    if downloads_dir.exists():
        app.mount("/downloads", StaticFiles(directory=str(downloads_dir)), name="downloads")

    @app.get("/")
    async def serve_frontend():
        return FileResponse(str(frontend_dir / "index.html"))
else:
    @app.get("/")
    async def root():
        return {
            "name": "The Vault",
            "status": "running",
            "docs": "/docs",
            "message": "Frontend not found. Place frontend files in ../frontend/"
        }


# Health check
@app.get("/api/health")
async def health():
    from services.pinata import PinataService
    pinata = PinataService()
    return {
        "status": "healthy",
        "pinata_configured": pinata.is_configured(),
    }
