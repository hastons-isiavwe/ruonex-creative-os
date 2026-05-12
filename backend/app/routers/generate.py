from fastapi import APIRouter, HTTPException
from fastapi.responses import Response
import io
import numpy as np
import soundfile as sf

from app.services.simple_generator import generate_keyboard_sound

router = APIRouter(prefix="/generate", tags=["generation"])

@router.post("/")
async def generate_music(payload: dict):
    prompt = payload.get("prompt")
    duration = payload.get("duration", 5)

    if not prompt:
        raise HTTPException(status_code=400, detail="Missing prompt")

    audio, sr = generate_keyboard_sound(prompt, duration)

    # Convert torch tensor to NumPy safely
    if hasattr(audio, "detach"):
        audio_np = audio.detach().cpu().numpy()
    else:
        audio_np = np.asarray(audio)

    # Remove extra dimensions: [1, samples] -> [samples]
    audio_np = np.squeeze(audio_np)

    buffer = io.BytesIO()
    sf.write(buffer, audio_np, sr, format="WAV")
    wav_bytes = buffer.getvalue()

    return Response(content=wav_bytes, media_type="audio/wav")
