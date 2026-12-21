"""FastAPI entry point. More routers are added in later steps."""
from __future__ import annotations

import os
from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse

from app.api import demo, health, routes

app = FastAPI(title="SHEI-Q API", version="0.1.0")

# Allow local dev, configured origins (comma-separated), and Vercel preview/prod domains.
_extra_origins = [o.strip() for o in os.getenv("CORS_ORIGINS", "").split(",") if o.strip()]
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173", *_extra_origins],
    allow_origin_regex=r"https://.*\.vercel\.app",
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(health.router, prefix="/api")
app.include_router(demo.router, prefix="/api")
app.include_router(routes.router, prefix="/api")

FRONTEND_DIST = Path(__file__).resolve().parents[2] / "frontend" / "dist"


@app.get("/{frontend_path:path}", include_in_schema=False)
async def serve_frontend(frontend_path: str):
    if frontend_path.startswith("api/"):
        raise HTTPException(status_code=404, detail="Not Found")

    requested_file = (FRONTEND_DIST / frontend_path).resolve()
    if (
        requested_file.is_relative_to(FRONTEND_DIST.resolve())
        and requested_file.is_file()
    ):
        return FileResponse(requested_file)

    index_file = FRONTEND_DIST / "index.html"
    if index_file.is_file():
        return FileResponse(index_file)
    return {"detail": "Frontend build not found. Run npm run build in frontend."}
