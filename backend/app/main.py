from fastapi import FastAPI, HTTPException
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware
from pathlib import Path

from .db import Base, engine

# ---------------------------------------------------
# 1. CREATE APP FIRST
# ---------------------------------------------------
app = FastAPI(title="Creative OS - Music Engine MVP")

# ---------------------------------------------------
# 2. IMPORT ROUTERS AFTER APP EXISTS
# ---------------------------------------------------
from .routers import (
    songs,
    upload,
    separation,
    analysis,
    vocal_separation,
    generate,
    satb_separation,
    ruonex_projects,
)

# ---------------------------------------------------
# 3. INCLUDE ROUTERS (ONE TIME EACH)
# ---------------------------------------------------
app.include_router(vocal_separation.router)
app.include_router(songs.router)
app.include_router(upload.router)
app.include_router(separation.router)
app.include_router(analysis.router)
app.include_router(generate.router)
app.include_router(satb_separation.router)
app.include_router(ruonex_projects.router)

# ---------------------------------------------------
# 4. HARMONY PLACEHOLDER
# ---------------------------------------------------
VOCAL_STEMS_ROOT = Path("data") / "stems"

@app.post("/songs/{song_id}/separate_harmony")
def separate_harmony(song_id: int):
    raise HTTPException(status_code=500, detail="Harmony model not wired yet.")

# ---------------------------------------------------
# 5. STATIC FILES
# ---------------------------------------------------
app.mount("/data", StaticFiles(directory="data"), name="data")

# ---------------------------------------------------
# 6. CORS
# ---------------------------------------------------
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173",
        "http://localhost:5174",
        "http://127.0.0.1:5174",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ---------------------------------------------------
# 7. STARTUP DB INIT
# ---------------------------------------------------
@app.on_event("startup")
async def on_startup():
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

# ---------------------------------------------------
# 8. ROOT ENDPOINT
# ---------------------------------------------------
@app.get("/")
async def root():
    return {"message": "Creative OS Music Engine is running"}
