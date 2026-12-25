"""The bell of the alarm clock in photo-reels' bedroom, as long as its scene needs. Made here from tones, so it is free to use.

  python -I action.py ding --seconds 1 [--out ding.wav]

photoreel.py adds it to its scene by itself. Mix it at about 0.2 under a voice. Needs NumPy.
"""
import argparse
import sys
import wave

import numpy as np

sys.stdout.reconfigure(encoding="utf-8")


def ding(seconds, rate=48000):
    """One clear bell."""
    t = np.arange(int(seconds * rate)) / rate
    out = sum(level * np.sin(2 * np.pi * 1046.5 * part * t) * np.exp(-t / ring) for part, level, ring in ((1, 0.6, 0.38), (2.0, 0.25, 0.2), (2.76, 0.2, 0.12), (5.4, 0.08, 0.04)))
    out *= np.minimum(t / 0.002, 1) * np.interp(t, [0, seconds * 0.8, seconds], [1, 1, 0])
    return out / (np.abs(out).max() + 1e-9) * 0.9


SOUNDS = {"ding": ding}


def write(path, name, seconds):
    rate = 48000
    data = (SOUNDS[name](seconds, rate=rate).clip(-1, 1) * 32767).astype("<i2")
    with wave.open(str(path), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(rate)
        w.writeframes(data.tobytes())


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("sound", choices=list(SOUNDS))
    ap.add_argument("--seconds", type=float, required=True)
    ap.add_argument("--out")
    a = ap.parse_args()
    if not 0.3 <= a.seconds <= 120:
        sys.exit("--seconds goes from 0.3 to 120.")
    out = a.out or f"{a.sound}.wav"
    write(out, a.sound, a.seconds)
    print(f"Wrote {out}.")


if __name__ == "__main__":
    main()
