# backend/app/services/stem_separation.py

import asyncio
import subprocess
from pathlib import Path


async def separate_stems(audio_path: str) -> str:
    audio_path = Path(audio_path)

    base_output_dir = Path("data") / "stems" / audio_path.stem
    base_output_dir.mkdir(parents=True, exist_ok=True)

    cmd = [
    "demucs",
    "-n", "mdx_extra_q",
    "--mp3",
    "-o", str(base_output_dir),
    str(audio_path),
]


    def _run():
        subprocess.run(cmd, check=True)

    await asyncio.to_thread(_run)

    final_output_dir = base_output_dir / "mdx_extra_q" / audio_path.stem

    return str(final_output_dir).replace("\\", "/")