from pathlib import Path
import torch
import torch.nn as nn
import torch.optim as optim
import numpy as np
import soundfile as sf
import torchaudio   # only used for resampling (safe)
from torch.utils.data import Dataset, DataLoader, random_split
from sklearn.metrics import confusion_matrix


# -----------------------------
#  SATB CLASSIFIER MODEL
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
#  SATB DATASET
# -----------------------------
class SatbDataset(Dataset):
    def __init__(self, root="dataset_satb", n_mels=128):
        self.root = Path(root)
        self.items = []
        self.n_mels = n_mels

        self.label_map = {
            "soprano": 0,
            "alto": 1,
            "tenor": 2,
            "bass": 3,
        }

        # Load all WAV files
        for label in self.label_map:
            for wav in (self.root / label).glob("*.wav"):
                self.items.append((wav, self.label_map[label]))

        # Mel spectrogram transform
        self.mel = torchaudio.transforms.MelSpectrogram(
            sample_rate=44100,
            n_fft=2048,
            hop_length=512,
            n_mels=n_mels,
            power=2.0,
        )

    def _fix_length(self, mel, target_frames=256):
        _, _, T = mel.shape
        if T < target_frames:
            pad = target_frames - T
            mel = torch.nn.functional.pad(mel, (0, pad))
        else:
            mel = mel[:, :, :target_frames]
        return mel

    def __len__(self):
        return len(self.items)

    def __getitem__(self, idx):
        path, label = self.items[idx]

        # Load audio using soundfile (Windows-safe)
        audio_np, sr = sf.read(str(path))

        # Ensure mono
        if len(audio_np.shape) > 1:
            audio_np = np.mean(audio_np, axis=1)

        # Convert to torch tensor: [1, T]
        audio = torch.tensor(audio_np, dtype=torch.float32).unsqueeze(0)

        # Resample if needed
        if sr != 44100:
            audio = torchaudio.functional.resample(audio, sr, 44100)
            sr = 44100

        # Mel spectrogram
        mel = self.mel(audio)  # [1, n_mels, time]
        mel = (mel - mel.mean()) / (mel.std() + 1e-6)

        # FIX VARIABLE LENGTH
        mel = self._fix_length(mel, target_frames=256)

        return mel, label


# -----------------------------
#  DEVICE SELECTION
# -----------------------------
def get_device():
    if torch.cuda.is_available():
        return torch.device("cuda")
    try:
        import torch_directml
        return torch_directml.device()
    except Exception:
        return torch.device("cpu")


# -----------------------------
#  TRAINING LOOP
# -----------------------------
def train():
    device = get_device()

    dataset = SatbDataset()
    total_len = len(dataset)
    val_len = max(1, int(total_len * 0.2))
    train_len = total_len - val_len

    train_set, val_set = random_split(dataset, [train_len, val_len])

    train_loader = DataLoader(train_set, batch_size=8, shuffle=True)
    val_loader = DataLoader(val_set, batch_size=8)

    model = SatbClassifier().to(device)
    opt = optim.Adam(model.parameters(), lr=1e-4)
    loss_fn = nn.CrossEntropyLoss()

    for epoch in range(15):
        model.train()
        total_loss = 0.0

        for mel, label in train_loader:
            mel = mel.to(device)
            label = label.to(device)

            logits = model(mel)
            loss = loss_fn(logits, label)

            opt.zero_grad()
            loss.backward()
            opt.step()

            total_loss += loss.item()

        # Validation
        model.eval()
        preds, trues = [], []

        with torch.no_grad():
            for mel, label in val_loader:
                mel = mel.to(device)
                label = label.to(device)

                logits = model(mel)
                pred = logits.argmax(dim=1)

                preds.extend(pred.cpu().numpy())
                trues.extend(label.cpu().numpy())

        cm = confusion_matrix(trues, preds)
        print(f"\nEpoch {epoch+1}")
        print(f"Train Loss: {total_loss/len(train_loader):.4f}")
        print("Confusion Matrix:")
        print(cm)

    # Save model
    out = Path("models/satb_classifier.pt")
    out.parent.mkdir(exist_ok=True)
    torch.save(model.state_dict(), out)
    print(f"\nSaved SATB classifier to {out}")


if __name__ == "__main__":
    train()
