from pathlib import Path
import io
import zipfile
import numpy as np
import soundfile as sf

import torch
import torch.nn as nn
import torchaudio
from fastapi import APIRouter, UploadFile, File, HTTPException
from fastapi.responses import StreamingResponse

# -----------------------------
#  MODEL DEFINITION (same as train)
# -----------------------------
class SatbClassifier(nn.Module):
    def __init__(self, n_mels=128, n_classes=4):
        super().__init__()
        self.net = nn.Sequential(
            nn.Conv2d(1, 16, kernel_size=3, padding=1),
            nn.ReLU(),
            nn.Conv2d(16, 32, kernel_size=3, padding=1),
            nn.ReLU(),
            nn.AdaptiveAvgPool2d((1, 1)),
            nn.Flatten(),
            nn.Linear(32, n_classes),
        )

    def forward(self, x):
        return self.net(x)


# -----------------------------
#  GLOBALS
# -----------------------------
SAMPLE_RATE = 44100
N_MELS = 128
TARGET_FRAMES = 256  # must match training

router = APIRouter()

device = torch.device("cuda" if torch.cuda.is_available() else "cpu")

mel_transform = torchaudio.transforms.MelSpectrogram(
    sample_rate=SAMPLE_RATE,
    n_fft=2048,
    hop_length=512,
    n_mels=N_MELS,
    power=2.0,
)

label_map = {0: "soprano", 1: "alto", 2: "tenor", 3: "bass"}

model = SatbClassifier(n_mels=N_MELS, n_classes=4).to(device)
model_path = Path("models/satb_classifier.pt")
if not model_path.exists():
    print("WARNING: SATB model not found at models/satb_classifier.pt")
else:
    state = torch.load(model_path, map_location=device)
    model.load_state_dict(state)
    model.eval()
    print("Loaded SATB classifier from", model_path)


# -----------------------------
#  UTILS
# -----------------------------
def _fix_length(mel: torch.Tensor, target_frames: int = TARGET_FRAMES) -> torch.Tensor:
    _, _, T = mel.shape
    if T < target_frames:
        pad = target_frames - T
        mel = torch.nn.functional.pad(mel, (0, pad))
    else:
        mel = mel[:, :, :target_frames]
    return mel


def load_audio_to_mono_44k(file_bytes: bytes) -> np.ndarray:
    """Load arbitrary audio bytes -> mono float32 at 44.1kHz."""
    with io.BytesIO(file_bytes) as f:
        audio, sr = sf.read(f, always_2d=True)
    audio = audio.mean(axis=1)  # mono
    audio = torch.tensor(audio, dtype=torch.float32).unsqueeze(0)  # [1, T]
    if sr != SAMPLE_RATE:
        audio = torchaudio.functional.resample(audio, sr, SAMPLE_RATE)
    return audio.squeeze(0).cpu().numpy()  # [T]


def chunk_indices(total_len: int, chunk_size: int, hop_size: int):
    """Yield (start, end) sample indices for overlapping chunks."""
    start = 0
    while start < total_len:
        end = min(start + chunk_size, total_len)
        yield start, end
        if end == total_len:
            break
        start += hop_size


def classify_chunks(audio_np: np.ndarray):
    """
    Slice audio into overlapping chunks, classify each with SATB model.
    Returns per-sample class assignment (int array of shape [T]).
    """
    # chunk ~3s, hop ~1.5s
    chunk_size = int(3.0 * SAMPLE_RATE)
    hop_size = int(1.5 * SAMPLE_RATE)

    T = len(audio_np)
    class_per_sample = np.zeros(T, dtype=np.int64)

    for start, end in chunk_indices(T, chunk_size, hop_size):
        segment = audio_np[start:end]
        seg_t = torch.tensor(segment, dtype=torch.float32).unsqueeze(0)  # [1, T_seg]

        mel = mel_transform(seg_t)  # [1, n_mels, time]
        mel = (mel - mel.mean()) / (mel.std() + 1e-6)
        mel = _fix_length(mel, target_frames=TARGET_FRAMES)  # [1, n_mels, TARGET_FRAMES]
        mel = mel.unsqueeze(0).to(device)  # [B=1, 1, n_mels, T]

        with torch.no_grad():
            logits = model(mel)
            pred = logits.argmax(dim=1).item()  # 0..3

        # Assign this class to the time span
        class_per_sample[start:end] = pred

    return class_per_sample


def build_stems(audio_np: np.ndarray, class_per_sample: np.ndarray):
    """
    Build 4 stems (soprano, alto, tenor, bass) by masking the waveform
    according to predicted class per sample.
    """
    T = len(audio_np)
    stems = {
        "soprano": np.zeros(T, dtype=np.float32),
        "alto": np.zeros(T, dtype=np.float32),
        "tenor": np.zeros(T, dtype=np.float32),
        "bass": np.zeros(T, dtype=np.float32),
    }

    for cls_idx, name in label_map.items():
        mask = (class_per_sample == cls_idx).astype(np.float32)
        stems[name] = audio_np * mask

    return stems


def stems_to_zip_bytes(stems: dict) -> bytes:
    """Write stems to an in-memory ZIP and return bytes."""
    mem_zip = io.BytesIO()
    with zipfile.ZipFile(mem_zip, mode="w", compression=zipfile.ZIP_DEFLATED) as zf:
        for name, audio in stems.items():
            # Normalize each stem a bit to avoid super low levels
            if np.max(np.abs(audio)) > 0:
                audio_out = audio / (np.max(np.abs(audio)) + 1e-6)
            else:
                audio_out = audio
            wav_bytes = io.BytesIO()
            sf.write(wav_bytes, audio_out, SAMPLE_RATE, format="WAV")
            zf.writestr(f"{name}.wav", wav_bytes.getvalue())
    mem_zip.seek(0)
    return mem_zip.getvalue()


# -----------------------------
#  ENDPOINT
# -----------------------------
@router.post("/separate/satb")
async def separate_satb(file: UploadFile = File(...)):
    if not model_path.exists():
        raise HTTPException(status_code=500, detail="SATB model not found. Train it first.")

    file_bytes = await file.read()
    if not file_bytes:
        raise HTTPException(status_code=400, detail="Empty file.")

    try:
        audio_np = load_audio_to_mono_44k(file_bytes)
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Could not read audio: {e}")

    if len(audio_np) < SAMPLE_RATE:  # < 1s
        raise HTTPException(status_code=400, detail="Audio too short for SATB separation.")

    class_per_sample = classify_chunks(audio_np)
    stems = build_stems(audio_np, class_per_sample)
    zip_bytes = stems_to_zip_bytes(stems)

    return StreamingResponse(
        io.BytesIO(zip_bytes),
        media_type="application/zip",
        headers={"Content-Disposition": 'attachment; filename="satb_stems.zip"'},
    )
