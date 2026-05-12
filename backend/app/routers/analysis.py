from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from ..db import get_db
from .. import models
from ..services.analysis import analyze_song

router = APIRouter(prefix="/songs", tags=["analysis"])

@router.post("/{song_id}/analyze")
async def analyze_song_endpoint(song_id: int, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(models.Song).where(models.Song.id == song_id))
    song = result.scalar_one_or_none()

    if not song:
        raise HTTPException(status_code=404, detail="Song not found")

    analysis = await analyze_song(song.file_path)

    return {
        "song_id": song_id,
        "file_path": song.file_path,
        "analysis": analysis
    }