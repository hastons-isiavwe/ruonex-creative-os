from fastapi import APIRouter, UploadFile, File, HTTPException, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from pathlib import Path
import shutil
import os

from ..db import get_db
from .. import models, schemas

router = APIRouter(prefix="/upload", tags=["upload"])

UPLOAD_DIR = Path("data/uploads")
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)

@router.post("/", response_model=schemas.SongRead)
async def upload_audio(
    file: UploadFile = File(...),
    db: AsyncSession = Depends(get_db)
):
    if not file.filename.lower().endswith((".mp3", ".wav", ".m4a", ".flac")):
        raise HTTPException(status_code=400, detail="Invalid file type")

    file_path = UPLOAD_DIR / file.filename

    with open(file_path, "wb") as buffer:
        shutil.copyfileobj(file.file, buffer)

    db_song = models.Song(
        title=os.path.splitext(file.filename)[0],
        artist=None,
        file_path=str(file_path)
    )

    db.add(db_song)
    await db.commit()
    await db.refresh(db_song)

    return db_song