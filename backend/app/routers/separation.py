from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from pathlib import Path

from ..db import get_db
from .. import models
from ..services.stem_separation import separate_stems
from ..services.harmony import run_harmony_model
from ..services.keyboard import run_keyboard_model
from ..services.satb import run_satb_model   # <-- REQUIRED

router = APIRouter(prefix="/songs", tags=["separation"])

@router.post("/{song_id}/separate")
async def separate_song(
    song_id: int,
    mode: str = "4stem",
    db: AsyncSession = Depends(get_db)
):
    # Load song
    result = await db.execute(
        select(models.Song).where(models.Song.id == song_id)
    )
    song = result.scalar_one_or_none()

    if not song:
        raise HTTPException(status_code=404, detail="Song not found")

    song_path = Path(song.file_path)

    # Base stems directory
    stems_root = Path("data") / "stems" / song_path.stem
    stems_root.mkdir(parents=True, exist_ok=True)

    # ---------------------------------------------------
    # MODE: 4-STEM
    # ---------------------------------------------------
    if mode == "4stem":
        output_dir = await separate_stems(song.file_path)
        return {
            "mode": "4stem",
            "song_id": song_id,
            "original_file": song.file_path,
            "stems_path": output_dir
        }

    # ---------------------------------------------------
    # MODE: HARMONY
    # ---------------------------------------------------
    elif mode == "harmony":
        harmony_dir = stems_root / "harmony"
        harmony_dir.mkdir(parents=True, exist_ok=True)

        run_harmony_model(song_path, harmony_dir)

        lead = harmony_dir / "lead.mp3"
        h1 = harmony_dir / "harmony1.mp3"
        h2 = harmony_dir / "harmony2.mp3"
        h3 = harmony_dir / "harmony3.mp3"

        if not (lead.exists() and h1.exists() and h2.exists() and h3.exists()):
            raise HTTPException(
                status_code=500,
                detail="Harmony separation failed or model not implemented."
            )

        return {
            "mode": "harmony",
            "song_id": song_id,
            "original_file": song.file_path,
            "stems": {
                "lead": str(lead).replace("\\", "/"),
                "harmony1": str(h1).replace("\\", "/"),
                "harmony2": str(h2).replace("\\", "/"),
                "harmony3": str(h3).replace("\\", "/"),
            }
        }

    # ---------------------------------------------------
    # MODE: SATB (Soprano / Alto / Tenor / Bass)
    # ---------------------------------------------------
    elif mode == "satb":
        satb_dir = stems_root / "satb"
        satb_dir.mkdir(parents=True, exist_ok=True)

        run_satb_model(song_path, satb_dir)

        soprano = satb_dir / "soprano.mp3"
        alto = satb_dir / "alto.mp3"
        tenor = satb_dir / "tenor.mp3"
        bass = satb_dir / "bass.mp3"

        if not (soprano.exists() and alto.exists() and tenor.exists() and bass.exists()):
            raise HTTPException(
                status_code=500,
                detail="SATB separation failed or model not implemented."
            )

        return {
            "mode": "satb",
            "song_id": song_id,
            "original_file": song.file_path,
            "stems": {
                "soprano": str(soprano).replace("\\", "/"),
                "alto": str(alto).replace("\\", "/"),
                "tenor": str(tenor).replace("\\", "/"),
                "bass": str(bass).replace("\\", "/"),
            }
        }


    # ---------------------------------------------------
    # MODE: KEYBOARD (Piano / EPiano / Organ / Synth)
    # ---------------------------------------------------
    elif mode == "keyboard":
        kb_dir = stems_root / "keyboard"
        kb_dir.mkdir(parents=True, exist_ok=True)

        run_keyboard_model(song_path, kb_dir)

        piano = kb_dir / "piano.mp3"
        epiano = kb_dir / "epiano.mp3"
        organ = kb_dir / "organ.mp3"
        synth = kb_dir / "synth.mp3"

        if not (piano.exists() and epiano.exists() and organ.exists() and synth.exists()):
            raise HTTPException(
                status_code=500,
                detail="Keyboard separation failed or model not implemented."
            )

        return {
            "mode": "keyboard",
            "song_id": song_id,
            "original_file": song.file_path,
            "stems": {
                "piano": str(piano).replace("\\", "/"),
                "epiano": str(epiano).replace("\\", "/"),
                "organ": str(organ).replace("\\", "/"),
                "synth": str(synth).replace("\\", "/"),
            }
        }


    # ---------------------------------------------------
    # UNKNOWN MODE
    # ---------------------------------------------------
    else:
        raise HTTPException(
            status_code=400,
            detail=f"Unknown separation mode: {mode}"
        )
