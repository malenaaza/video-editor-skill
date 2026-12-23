"""A helicopter's rotor, as long as a scene: it comes near, stays, and flies off.

  python -I helicopter.py --seconds 5.5 [--near 0.7] [--off 0.5] [--out helicopter.wav]

The chop of the blades (11 a second) over the rush of the air and a quiet engine. It is made here from noise and tones, so it is free to
use. Most of the chop is between 150 and 1500 Hz, because phone speakers play nothing lower. Mix it at about 0.2 to 0.3 under a voice.
photoreel.py adds it to the "helicopter" scene by itself. Needs NumPy.
"""
import argparse
import sys
import wave

import numpy as np

sys.stdout.reconfigure(encoding="utf-8")
BLADES = 11.0                       # chops a second


def band(noise, low, high, rate):
    """Noise with soft edges, between two frequencies."""
    f = np.fft.rfftfreq(len(noise), 1 / rate)
    keep = 1 / (1 + (low / np.maximum(f, 1e-3)) ** 6) / (1 + (f / high) ** 4)
    out = np.fft.irfft(np.fft.rfft(noise) * keep, len(noise))
    return out / (np.sqrt(np.mean(out ** 2)) + 1e-9)


def rotor(seconds, near=0.7, off=0.5, rate=48000):
    """Mono samples, -1 to 1, `seconds` long."""
    n = int(seconds * rate)
    rng, t = np.random.default_rng(7), np.arange(n) / rate
    since = (t * BLADES) % 1 / BLADES                                # seconds since the last chop
    every = 1 + 0.14 * np.where((t * BLADES).astype(int) % 2, 1, -1)  # the two blades don't sound the same
    chop = np.minimum(since / 0.006, 1) * np.exp(-since / 0.024) * every
    body = np.minimum(since / 0.004, 1) * np.exp(-since / 0.034) * every
    out = 0.62 * band(rng.standard_normal(n), 150, 1500, rate) * chop
    out += 0.75 * np.sin(2 * np.pi * (62 * since + 1.1 * (1 - np.exp(-since / 0.016)))) * body
    out += 0.09 * band(rng.standard_normal(n), 350, 3200, rate) * (0.6 + 0.4 * np.exp(-since / 0.03))
    out += 0.02 * np.sin(2 * np.pi * 410 * t + 0.6 * np.sin(2 * np.pi * 5 * t))
    level = np.interp(t, [0, min(near, seconds / 3), max(seconds - off, seconds / 2), seconds], [0.05, 1, 1, 0])
    out = np.tanh(out * 0.9) * level
    return out / (np.abs(out).max() + 1e-9) * 0.9


def write(path, seconds, **shape):
    rate = 48000
    data = (rotor(seconds, rate=rate, **shape) * 32767).astype("<i2")
    with wave.open(str(path), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(rate)
        w.writeframes(data.tobytes())


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--seconds", type=float, required=True)
    ap.add_argument("--near", type=float, default=0.7, help="seconds it takes to come near")
    ap.add_argument("--off", type=float, default=0.5, help="seconds it takes to fly off")
    ap.add_argument("--out", default="helicopter.wav")
    a = ap.parse_args()
    if not 0.5 <= a.seconds <= 120:
        sys.exit("--seconds goes from 0.5 to 120.")
    write(a.out, a.seconds, near=a.near, off=a.off)
    print(f"Wrote {a.out}: {a.seconds:.2f} s.")


if __name__ == "__main__":
    main()
