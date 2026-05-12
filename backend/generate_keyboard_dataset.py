import requests
import io
import soundfile as sf
import numpy as np
from pathlib import Path
import uuid

def generate_audio_from_prompt(prompt: str, duration: int = 5):
    """
    Calls your Creative‑OS music generator API and returns:
    - numpy array (samples,)
    - sample rate (int)
    """

    url = "http://localhost:8000/generate"

    payload = {
        "prompt": prompt,
        "duration": duration
    }

    response = requests.post(url, json=payload)

    if response.status_code != 200:
        raise RuntimeError(f"Generation failed: {response.text}")

    audio_bytes = response.content

    # Load WAV using soundfile instead of torchaudio
    audio_np, sr = sf.read(io.BytesIO(audio_bytes))

    # Ensure mono
    if len(audio_np.shape) > 1:
        audio_np = np.mean(audio_np, axis=1)

    return audio_np, sr


KEYBOARD_CLASSES = {
    "piano": [
        "solo acoustic piano performance",
        "classical piano melody",
        "jazz piano riff",
        "soft emotional piano",
    ],
    "epiano": [
        "rhodes electric piano chords",
        "wurlitzer electric piano groove",
        "fm electric piano melody",
    ],
    "organ": [
        "hammond organ solo",
        "church organ sustained chords",
        "rock organ riff",
    ],
    "synth": [
        "analog synth lead",
        "synth pad chords",
        "electronic synth pluck",
        "fm synth keys",
    ],
}


def generate_dataset(output_root="dataset_keyboard", clips_per_class=20):
    root = Path(output_root)
    root.mkdir(exist_ok=True)

    for cls, prompts in KEYBOARD_CLASSES.items():
        cls_dir = root / cls
        cls_dir.mkdir(parents=True, exist_ok=True)

        print(f"\nGenerating {cls} clips...")

        for i in range(clips_per_class):
            prompt = prompts[i % len(prompts)]
            print(f"  [{i+1}/{clips_per_class}] {prompt}")

            audio_np, sr = generate_audio_from_prompt(prompt)

            out_path = cls_dir / f"{cls}_{uuid.uuid4().hex}.wav"
            sf.write(str(out_path), audio_np, sr)

    print("\nDataset generation complete.")


# ⭐ ADD THIS — DO NOT REMOVE ANYTHING ABOVE
if __name__ == "__main__":
    generate_dataset()
