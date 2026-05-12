import torch
import math

SR = 44100

def sine_wave(freq, duration):
    t = torch.linspace(0, duration, int(SR * duration))
    return torch.sin(2 * math.pi * freq * t)

def fm_synth(carrier, modulator, index, duration):
    t = torch.linspace(0, duration, int(SR * duration))
    mod = torch.sin(2 * math.pi * modulator * t) * index
    return torch.sin(2 * math.pi * carrier * t + mod)

def generate_keyboard_sound(prompt: str, duration: int = 5):
    """
    Procedural audio generator for piano/epiano/organ/synth.
    Returns (audio_tensor, sample_rate)
    """

    prompt = prompt.lower()

    if "piano" in prompt:
        freqs = [220, 330, 440, 550]
        waves = [sine_wave(f, duration) * (1.0 / (i + 1)) for i, f in enumerate(freqs)]
        audio = sum(waves)

    elif "epiano" in prompt:
        audio = fm_synth(440, 110, 5, duration)

    elif "organ" in prompt:
        freqs = [110, 220, 330, 440]
        waves = [sine_wave(f, duration) for f in freqs]
        audio = sum(waves)

    elif "synth" in prompt:
        audio = fm_synth(330, 220, 10, duration)

    else:
        audio = sine_wave(440, duration)

    # Normalize
    audio = audio / audio.abs().max()
    return audio.unsqueeze(0), SR
