"""A burning fuse and its explosion: a hiss with crackles that rises until the moment it goes off, then a soft cartoon boom.

  python -I fuse.py --seconds 2.1 [--out fuse.wav]

--seconds is how long it burns; the boom starts exactly then and lasts 1.5 s more. It is made here from noise and tones, so it is free to
use. The boom has a crack and a rumble above 150 Hz, because phone speakers play nothing lower. Mix it at about 0.3 to 0.4 under a voice.
photoreel.py adds it to the "fuse" scene by itself. Needs NumPy.
"""
import argparse
import sys
import wave

import numpy as np

sys.stdout.reconfigure(encoding="utf-8")
BOOM = 1.5                          # seconds


def band(noise, low, high, rate):
    """Noise with soft edges, between two frequencies."""
    f = np.fft.rfftfreq(len(noise), 1 / rate)
    keep = 1 / (1 + (low / np.maximum(f, 1e-3)) ** 6) / (1 + (f / high) ** 4)
    out = np.fft.irfft(np.fft.rfft(noise) * keep, len(noise))
    return out / (np.sqrt(np.mean(out ** 2)) + 1e-9)


def burn(seconds, rate=48000):
    """Mono samples, -1 to 1: `seconds` of fuse, then the boom."""
    rng, n, m = np.random.default_rng(11), int(seconds * rate), int(BOOM * rate)
    t = np.arange(n) / rate
    flicker = np.interp(t, np.arange(0, seconds + 0.08, 0.04), 0.75 + 0.5 * rng.random(len(np.arange(0, seconds + 0.08, 0.04))))
    hiss = 0.085 * band(rng.standard_normal(n), 2200, 8500, rate) * flicker
    for at in np.cumsum(rng.exponential(1 / 26, int(seconds * 60) + 8)):                    # about 26 crackles a second
        i, size = int(at * rate), int(rate * rng.uniform(0.002, 0.009))
        if i + size >= n:
            break
        hiss[i:i + size] += rng.uniform(0.08, 0.34) * rng.standard_normal(size) * np.exp(-5 * np.arange(size) / size)
    hiss *= np.interp(t, [0, min(0.12, seconds / 4), seconds], [0, 1.0, 1.9])              # it comes nearer
    u = np.arange(m) / rate
    crack = 0.5 * band(rng.standard_normal(m), 500, 5000, rate) * np.exp(-u / 0.045)
    rumble = 0.36 * band(rng.standard_normal(m), 150, 900, rate) * np.exp(-u / 0.26)
    thump = 0.8 * np.sin(2 * np.pi * (48 * u + 5.2 * (1 - np.exp(-u / 0.07)))) * np.exp(-u / 0.3)
    boom = np.tanh(1.3 * (crack + rumble + thump)) * np.minimum(u / 0.003, 1) * np.interp(u, [0, BOOM - 0.4, BOOM], [1, 1, 0])
    out = np.concatenate([hiss, boom / np.abs(boom).max()])
    return np.clip(out, -1, 1) * 0.9


def write(path, seconds):
    rate = 48000
    data = (burn(seconds, rate) * 32767).astype("<i2")
    with wave.open(str(path), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(rate)
        w.writeframes(data.tobytes())


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--seconds", type=float, required=True, help="how long it burns before the boom")
    ap.add_argument("--out", default="fuse.wav")
    a = ap.parse_args()
    if not 0.3 <= a.seconds <= 60:
        sys.exit("--seconds goes from 0.3 to 60.")
    write(a.out, a.seconds)
    print(f"Wrote {a.out}: {a.seconds:.2f} s of fuse and {BOOM} s of boom.")


if __name__ == "__main__":
    main()
