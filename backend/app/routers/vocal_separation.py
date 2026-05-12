from pathlib import Path
import shutil

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from ..db import get_db
from .. import models

router = APIRouter(prefix="/songs", tags=["vocal-separation"])


@router.post("/{song_id}/separate_vocals")
async def separate_vocals(song_id: int, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(models.Song).where(models.Song.id == song_id))
    song = result.scalar_one_or_none()

    if not song:
        raise HTTPException(status_code=404, detail="Song not found")

    title = Path(song.file_path).stem

    vocals_path = (
        Path("data")
        / "stems"
        / title
        / "mdx_extra_q"
        / title
        / "vocals.mp3"
    )

    if not vocals_path.exists():
        raise HTTPException(
            status_code=400,
            detail="Vocals stem not found. Run main separation first.",
        )

    out_dir = vocals_path.parent / "vocals_split"
    out_dir.mkdir(parents=True, exist_ok=True)

    lead_path = out_dir / "lead_vocals.mp3"
    backing_path = out_dir / "backing_vocals.mp3"

    # TEMP MVP placeholder:
    # Until we plug in UVR/MDX lead-vocal model, duplicate vocals so UI can be tested.
    shutil.copyfile(vocals_path, lead_path)
    shutil.copyfile(vocals_path, backing_path)

    return {
        "vocals_split_path": str(out_dir).replace("\\", "/"),
        "lead": "lead_vocals.mp3",
        "backing": "backing_vocals.mp3",
    }