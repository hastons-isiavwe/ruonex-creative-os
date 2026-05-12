import json
from pathlib import Path

from fastapi import APIRouter, UploadFile, File, HTTPException


router = APIRouter()

RUONEX_ROOT = Path(
    r"C:\Users\14439\OneDrive\Desktop\AI-Tools\RuoNex_AI"
)

PROJECTS_ROOT = RUONEX_ROOT / "projects"


def get_project_dir(project_id: str) -> Path:
    project_dir = PROJECTS_ROOT / project_id

    if not project_dir.exists():
        raise HTTPException(
            status_code=404,
            detail=f"Project not found: {project_id}"
        )

    return project_dir


def update_project_stems(project_dir: Path):
    project_file = project_dir / "project.json"

    if not project_file.exists():
        raise HTTPException(
            status_code=404,
            detail="project.json not found"
        )

    with open(project_file, "r", encoding="utf-8") as f:
        data = json.load(f)

    data.setdefault("audio_assets", {})
    data["audio_assets"].setdefault("stems", {})

    data["audio_assets"]["stems"] = {
        "soprano": "audio/stems/soprano.wav",
        "alto": "audio/stems/alto.wav",
        "tenor": "audio/stems/tenor.wav",
        "bass": "audio/stems/bass.wav"
    }

    with open(project_file, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2)


@router.post("/projects/{project_id}/audio/stems/satb")
async def export_satb_stems_to_project(
    project_id: str,
    soprano: UploadFile = File(...),
    alto: UploadFile = File(...),
    tenor: UploadFile = File(...),
    bass: UploadFile = File(...)
):
    project_dir = get_project_dir(project_id)

    stems_dir = project_dir / "audio" / "stems"
    stems_dir.mkdir(parents=True, exist_ok=True)

    files = {
        "soprano.wav": soprano,
        "alto.wav": alto,
        "tenor.wav": tenor,
        "bass.wav": bass,
    }

    for filename, upload in files.items():
        content = await upload.read()

        if not content:
            raise HTTPException(
                status_code=400,
                detail=f"Empty file: {filename}"
            )

        with open(stems_dir / filename, "wb") as f:
            f.write(content)

    update_project_stems(project_dir)

    return {
        "status": "ok",
        "message": "SATB stems exported to RuoNex project.",
        "project_id": project_id,
        "stems": {
            "soprano": "audio/stems/soprano.wav",
            "alto": "audio/stems/alto.wav",
            "tenor": "audio/stems/tenor.wav",
            "bass": "audio/stems/bass.wav"
        }
    }