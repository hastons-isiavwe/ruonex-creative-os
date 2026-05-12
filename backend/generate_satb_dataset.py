import numpy as np
import soundfile as sf
from pathlib import Path
import uuid
import random

SAMPLE_RATE = 44100

RANGES = {
    "soprano":  (440, 880),
    "alto":     (261, 523),
    "tenor":    (196, 392),
    "bass":     (82, 196),
}

VOWELS = {
    "ah": 0.90,
    "oh": 0.75,
    "eh": 0.60,
    "oo": 0.45,
}

def apply_reverb(x, decay=0.3):
    ir_len = int(0.1 * SAMPLE_RATE)
    ir = decay ** np.linspace(0, 1, ir_len)
    return np.convolve(x, ir, mode="full")[: len(x)]

def apply_vibrato(x, depth=0.003, rate=5.5):
    n = len(x)
    t = np.arange(n) / SAMPLE_RATE
    vibrato = depth * np.sin(2 * np.pi * rate * t)
    idx = np.arange(n) + vibrato * SAMPLE_RATE
    idx = np.clip(idx, 0, n - 1)
    return np.interp(idx, np.arange(n), x)

def generate_voice(freq, duration, vowel_strength):
    n = int(duration * SAMPLE_RATE)
    t = np.linspace(0, duration, n, endpoint=False)

    # Base tone + harmonics
    x = (
        np.sin(2 * np.pi * freq * t) +
        0.5 * np.sin(2 * np.pi * freq * 2 * t) +
        0.25 * np.sin(2 * np.pi * freq * 3 * t)
    )

    # Apply vowel shaping BEFORE drift
    x = np.tanh(vowel_strength * x)

    # Vibrato
    if random.random() < 0.9:
        x = apply_vibrato(x, depth=0.002 + random.random() * 0.003)

    # Pitch drift (modulate frequency, do NOT overwrite harmonics)
    drift = 1 + 0.01 * np.sin(2 * np.pi * 0.3 * t)
    x = (
        np.sin(2 * np.pi * freq * t * drift) +
        0.5 * np.sin(2 * np.pi * freq * 2 * t * drift) +
        0.25 * np.sin(2 * np.pi * freq * 3 * t * drift)
    )

    # Reverb
    if random.random() < 0.7:
        x = apply_reverb(x, decay=0.2 + random.random() * 0.3)

    # Normalize
    x = x / (np.max(np.abs(x)) + 1e-6)

    return x

def generate_satb_dataset(output_root="dataset_satb", clips_per_class=40):
    root = Path(output_root)
    root.mkdir(exist_ok=True)

    for voice, (low, high) in RANGES.items():
        cls_dir = root / voice
        cls_dir.mkdir(parents=True, exist_ok=True)

        print(f"\nGenerating {voice} clips...")

        for i in range(clips_per_class):
            duration = random.uniform(1.5, 3.5)
            freq = random.uniform(low, high)
            vowel, strength = random.choice(list(VOWELS.items()))

            print(f"  [{i+1}/{clips_per_class}] {voice} — {vowel} — {freq:.1f} Hz")

            audio = generate_voice(freq, duration, strength)

            out_path = cls_dir / f"{voice}_{uuid.uuid4().hex}.wav"
            sf.write(str(out_path), audio, SAMPLE_RATE)

    print("\nSATB dataset generation complete.")

if __name__ == "__main__":
    generate_satb_dataset()
