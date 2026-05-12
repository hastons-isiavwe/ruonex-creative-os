import librosa
import numpy as np

KEYS = ["C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B"]

async def analyze_song(audio_path: str):
    y, sr = librosa.load(audio_path, sr=None, mono=True)

    tempo, beat_frames = librosa.beat.beat_track(y=y, sr=sr)
    beat_times = librosa.frames_to_time(beat_frames, sr=sr)

    chroma = librosa.feature.chroma_cqt(y=y, sr=sr)
    chroma_avg = np.mean(chroma, axis=1)
    key_index = int(np.argmax(chroma_avg))
    key = KEYS[key_index]

    duration = librosa.get_duration(y=y, sr=sr)

    sections = [
        {"name": "intro", "start": 0, "end": round(duration * 0.20, 2)},
        {"name": "verse", "start": round(duration * 0.20, 2), "end": round(duration * 0.50, 2)},
        {"name": "chorus", "start": round(duration * 0.50, 2), "end": round(duration * 0.80, 2)},
        {"name": "outro", "start": round(duration * 0.80, 2), "end": round(duration, 2)},
    ]

    return {
        "bpm": round(float(tempo), 2),
        "key": key,
        "duration_seconds": round(float(duration), 2),
        "beat_times": [round(float(t), 3) for t in beat_times[:200]],
        "sections": sections
    }