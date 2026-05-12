from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from ..db import get_db
from .. import models, schemas

router = APIRouter(prefix="/songs", tags=["songs"])

@router.get("/", response_model=list[schemas.SongRead])
async def list_songs(db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(models.Song))
    songs = result.scalars().all()
    return songs

@router.post("/", response_model=schemas.SongRead)
async def create_song(song: schemas.SongCreate, db: AsyncSession = Depends(get_db)):
    db_song = models.Song(
        title=song.title,
        artist=song.artist,
        file_path=song.file_path,
    )

    db.add(db_song)
    await db.commit()
    await db.refresh(db_song)

    return db_song