from pathlib import Path
from typing import Dict, List

import torch
import torch.nn as nn
import torchaudio

from .download_mdx import download_mdx_model
from .device import get_device


# -----------------------------
# SATB classifier definition
# -----------------------------
class SATBClassifier(nn.Module):
    def __init__(self, n_mels: int, n_classes: int = 4):
        super().__init__()
        self.net = nn.Sequential(
            nn.Conv2d(1, 16, kernel_size=(3, 3), padding=1),
            nn.ReLU(),
            nn.Conv2d(16, 32, kernel_size=(3, 3), padding=1),
            nn.ReLU(),
            nn.AdaptiveAvgPool2d((1, 1)),
            nn.Flatten(),
            nn.Linear(32, n_classes),
        )

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        return self.net(x)


# -----------------------------
# MDX loader (GPU-ready)
# -----------------------------
def load_mdx_model():
    device = get_device()

    model_path = download_mdx_model()  # ensures file exists

    model = torch.jit.load(str(model_path), map_location=device)
    model.to(device)
    model.eval()

    return model


# -----------------------------
# SATB classifier loader (GPU-ready)
# -----------------------------
def load_satb_classifier(n_mels: int = 128) -> SATBClassifier:
    device = get_device()

    model = SATBClassifier(n_mels=n_mels, n_classes=4)
    clf_path = Path("models/satb_classifier.pt")

    if not clf_path.exists():
        raise FileNotFoundError(
            "SATB classifier weights not found at models/satb_classifier.pt. "
            "Train it separately and save state_dict there."
        )

    state = torch.load(str(clf_path), map_location=device)
    model.load_state_dict(state)
    model.to(device)
    model.eval()

    return model


# -----------------------------
# Helper: build mel-spec (GPU-ready)
# -----------------------------
def compute_mel_spectrogram(
    audio: torch.Tensor,
    sr: int,
    n_fft: int = 2048,
    hop_length: int = 512,
    n_mels: int = 128,
) -> torch.Tensor:
    device = audio.device

    mel_transform = torchaudio.transforms.MelSpectrogram(
        sample_rate=sr,
        n_fft=n_fft,
        hop_length=hop_length,
        n_mels=n_mels,
        power=2.0,
    ).to(device)

    return mel_transform(audio)


# -----------------------------
# Main SATB pipeline (GPU-ready)
# -----------------------------
def run_satb_model(input_path: Path, output_dir: Path):
    """
    SATB pipeline (GPU-accelerated):

    1. Extract vocals with MDX.
    2. Compute mel-spectrogram.
    3. Classify S/A/T/B.
    4. Build masks.
    5. Reconstruct stems.
    """

    device = get_device()
    output_dir.mkdir(parents=True, exist_ok=True)

    # 1) Load audio
    audio, sr = torchaudio.load(str(input_path))
    audio = audio.mean(dim=0, keepdim=True).to(device)

    # 2) Extract vocals via MDX
    mdx = load_mdx_model()
    with torch.no_grad():
        vocals = mdx(audio)

    vocals = vocals.unsqueeze(0)  # (1, 1, N)

    # 3) Mel-spectrogram
    n_mels = 128
    mel = compute_mel_spectrogram(vocals, sr, n_mels=n_mels)  # (1, n_mels, T)

    # 4) Classify
    mel_for_clf = mel.unsqueeze(1)  # (1, 1, n_mels, T)
    clf = load_satb_classifier(n_mels=n_mels)

    with torch.no_grad():
        logits = clf(mel_for_clf)
        probs = torch.softmax(logits, dim=-1).squeeze(0)

    # 5) Build masks
    B, M, T = mel.shape
    bands = torch.chunk(torch.arange(M, device=device), 4)

    masks = {
        "soprano": torch.zeros_like(mel),
        "alto": torch.zeros_like(mel),
        "tenor": torch.zeros_like(mel),
        "bass": torch.zeros_like(mel),
    }

    for (name, band, p) in zip(
        ["bass", "tenor", "alto", "soprano"],
        bands,
        probs,
    ):
        masks[name][:, band, :] = p

    # 6) Inverse mel + STFT/iSTFT (GPU-ready)
    inv_mel = torchaudio.transforms.InverseMelScale(
        n_stft=1025,
        n_mels=n_mels,
        sample_rate=sr,
    ).to(device)

    stft = torch.view_as_complex(
        torchaudio.functional.spectrogram(
            vocals,
            pad=0,
            window=torch.hann_window(2048).to(device),
            n_fft=2048,
            hop_length=512,
            power=None,
            normalized=False,
        )
    )

    mag, phase = torch.abs(stft), torch.angle(stft)

    stems_audio: Dict[str, torch.Tensor] = {}

    for name, mask in masks.items():
        mel_mag = mel * mask
        lin_mag = inv_mel(mel_mag)

        complex_spec = lin_mag * torch.exp(1j * phase)
        complex_spec = torch.view_as_real(complex_spec)

        stem = torchaudio.functional.istft(
            complex_spec,
            n_fft=2048,
            hop_length=512,
            length=vocals.shape[-1],
        )

        stems_audio[name] = stem.cpu()  # move to CPU for saving

    # 7) Save stems
    for name, audio_data in stems_audio.items():
        out_path = output_dir / f"{name}.mp3"
        torchaudio.save(str(out_path), audio_data, sr, format="mp3")
