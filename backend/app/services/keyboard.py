from pathlib import Path
import torch
import torch.nn as nn
import torchaudio

from .download_mdx import download_mdx_model


# -----------------------------
# Keyboard Classifier
# -----------------------------
class KeyboardClassifier(nn.Module):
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
# Load Keyboard Classifier
# -----------------------------
def load_keyboard_classifier(n_mels=128):
    model = KeyboardClassifier(n_mels=n_mels, n_classes=4)
    clf_path = Path("models/keyboard_classifier.pt")

    if not clf_path.exists():
        raise FileNotFoundError(
            "Keyboard classifier weights not found at models/keyboard_classifier.pt"
        )

    state = torch.load(str(clf_path), map_location="cpu")
    model.load_state_dict(state)
    model.eval()
    return model


# -----------------------------
# Mel Spectrogram
# -----------------------------
def compute_mel(audio, sr, n_mels=128):
    mel = torchaudio.transforms.MelSpectrogram(
        sample_rate=sr,
        n_fft=2048,
        hop_length=512,
        n_mels=n_mels,
        power=2.0,
    )(audio)
    mel = (mel - mel.mean()) / (mel.std() + 1e-6)
    return mel


# -----------------------------
# Main Keyboard Separation
# -----------------------------
def run_keyboard_model(input_path: Path, output_dir: Path):
    """
    Keyboard separation:
    - Extract instrumental stem via MDX
    - Compute mel spectrogram
    - Classify into Piano / EP / Organ / Synth
    - Reconstruct stems via mel masking
    """

    output_dir.mkdir(parents=True, exist_ok=True)

    # Load audio
    audio, sr = torchaudio.load(str(input_path))
    audio = audio.mean(dim=0, keepdim=True)

    # Extract instrumental stem using MDX
    mdx = torch.jit.load(str(download_mdx_model()), map_location="cpu")
    mdx.eval()

    with torch.no_grad():
        inst = mdx(audio)  # (1, N)

    inst = inst.unsqueeze(0)  # (1, 1, N)

    # Mel spectrogram
    mel = compute_mel(inst, sr, n_mels=128)  # (1, 128, T)
    mel_for_clf = mel.unsqueeze(1)           # (1, 1, 128, T)

    # Load classifier
    clf = load_keyboard_classifier(n_mels=128)

    with torch.no_grad():
        logits = clf(mel_for_clf)
        probs = torch.softmax(logits, dim=-1).squeeze(0)

    # Split mel bins into 4 equal bands
    bands = torch.chunk(torch.arange(128), 4)

    masks = {
        "piano": torch.zeros_like(mel),
        "epiano": torch.zeros_like(mel),
        "organ": torch.zeros_like(mel),
        "synth": torch.zeros_like(mel),
    }

    for (name, band, p) in zip(
        ["piano", "epiano", "organ", "synth"],
        bands,
        probs,
    ):
        masks[name][:, band, :] = p

    # Inverse mel
    inv_mel = torchaudio.transforms.InverseMelScale(
        n_stft=1025,
        n_mels=128,
        sample_rate=sr,
    )

    stft = torch.view_as_complex(
        torchaudio.functional.spectrogram(
            inst,
            pad=0,
            window=torch.hann_window(2048),
            n_fft=2048,
            hop_length=512,
            power=None,
            normalized=False,
        )
    )

    mag, phase = torch.abs(stft), torch.angle(stft)

    stems = {}

    for name, mask in masks.items():
        mel_mag = mel * mask
        lin_mag = inv_mel(mel_mag)

        complex_spec = lin_mag * torch.exp(1j * phase)
        complex_spec = torch.view_as_real(complex_spec)

        stem = torchaudio.functional.istft(
            complex_spec,
            n_fft=2048,
            hop_length=512,
            length=inst.shape[-1],
        )

        stems[name] = stem

    # Save stems
    for name, audio_data in stems.items():
        out = output_dir / f"{name}.mp3"
        torchaudio.save(str(out), audio_data, sr, format="mp3")
