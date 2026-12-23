"""The sounds of the action scenes, each as long as its scene needs. All made here from noise and tones, so they are free to use.

  python -I action.py helicopter --seconds 5.5 [--out helicopter.wav]

  helicopter   the rotor for that long: it comes near, stays, and flies off
  fuse         burns for that long, then a soft cartoon boom (1.5 s more)
  lasers       the hum of the beams for that long
  ticking      a clock that ticks faster and faster for that long, and stops
  rubber       a mask stretching for that long, then the snap as it lets go (0.6 s more)

Most of each sound is above 150 Hz, because phone speakers play nothing lower. Mix them at about 0.1 to 0.4 under a voice. photoreel.py adds
them to its action scenes by itself. Needs NumPy.
"""
import argparse
import sys
import wave

import numpy as np

sys.stdout.reconfigure(encoding="utf-8")
BLADES = 11.0                       # chops a second
BOOM, SNAP = 1.5, 0.6               # seconds


def band(noise, low, high, rate):
    """Noise with soft edges, between two frequencies."""
    f = np.fft.rfftfreq(len(noise), 1 / rate)
    keep = 1 / (1 + (low / np.maximum(f, 1e-3)) ** 6) / (1 + (f / high) ** 4)
    out = np.fft.irfft(np.fft.rfft(noise) * keep, len(noise))
    return out / (np.sqrt(np.mean(out ** 2)) + 1e-9)


def helicopter(seconds, near=0.7, off=0.5, rate=48000):
    """The chop of the blades over the rush of the air and a quiet engine: it comes near, stays, and flies off."""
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


def fuse(seconds, rate=48000):
    """A hiss with crackles that comes nearer for `seconds`, then a soft cartoon boom."""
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


def lasers(seconds, rate=48000):
    """A quiet electric hum that beats slowly, with a little buzz on top."""
    t = np.arange(int(seconds * rate)) / rate
    out = sum(level * np.sin(2 * np.pi * tone * t + 0.5 * np.sin(2 * np.pi * slow * t))
              for tone, level, slow in ((165, 0.5, 0.31), (247.5, 0.4, 0.43), (331.2, 0.32, 0.27), (497, 0.16, 0.53), (995, 0.05, 0.71)))
    out *= 0.82 + 0.18 * np.sin(2 * np.pi * 1.6 * t)
    out += 0.05 * band(np.random.default_rng(5).standard_normal(len(t)), 1800, 5000, rate) * (0.5 + 0.5 * np.sign(np.sin(2 * np.pi * 50 * t)))
    out *= np.interp(t, [0, min(0.35, seconds / 3), max(seconds - 0.3, seconds / 2), seconds], [0, 1, 1, 0])
    return out / (np.abs(out).max() + 1e-9) * 0.9


def tick_times(seconds):
    """When the clock ticks: every half second at first, 0.16 s apart at the end."""
    times, t = [], 0.05
    while t < seconds - 0.06:
        times.append(t)
        t += 0.5 - 0.34 * min(1, t / seconds)
    return times


def ticking(seconds, rate=48000):
    """Tick, tock, faster and a little louder."""
    out, size = np.zeros(int(seconds * rate)), int(0.05 * rate)
    u, rng = np.arange(size) / rate, np.random.default_rng(3)
    for i, at in enumerate(tick_times(seconds)):
        tone = 1350 if i % 2 else 1900
        one = np.sin(2 * np.pi * tone * u) * np.exp(-u / 0.008) + 0.5 * np.sin(2 * np.pi * tone * 2.7 * u) * np.exp(-u / 0.003)
        one += 0.35 * rng.standard_normal(size) * np.exp(-u / 0.0015)
        begin = int(at * rate)
        out[begin:begin + size] += (one * (0.65 + 0.35 * at / seconds))[:len(out) - begin]
    return out / (np.abs(out).max() + 1e-9) * 0.9


def rubber(seconds, rate=48000):
    """A squeak that rises as it stretches, then a snap and a wobble."""
    n, m, rng = int(seconds * rate), int(SNAP * rate), np.random.default_rng(9)
    t, u = np.arange(n) / rate / seconds, np.arange(m) / rate
    grip = np.interp(np.arange(n), np.linspace(0, n, 40), 0.35 + 0.65 * rng.random(40))        # it catches and slips
    pitch = 260 + 640 * t ** 1.6 + 26 * np.sin(2 * np.pi * 31 * t * seconds)
    squeak = np.sin(2 * np.pi * np.cumsum(pitch) / rate)
    squeak = 0.34 * np.tanh(2.2 * squeak) * grip * (0.25 + 0.75 * t) * np.minimum(np.arange(n) / (0.03 * rate), 1)
    crack = 0.8 * band(rng.standard_normal(m), 900, 7000, rate) * np.exp(-u / 0.012)
    wobble = 0.55 * np.sin(2 * np.pi * np.cumsum(210 + 330 * np.exp(-u / 0.07) + 45 * np.sin(2 * np.pi * 17 * u)) / rate) * np.exp(-u / 0.13)
    snap = np.tanh(crack + wobble) * np.interp(u, [0, SNAP - 0.1, SNAP], [1, 1, 0])
    return np.concatenate([squeak, snap / np.abs(snap).max()]) * 0.9


SOUNDS = {"helicopter": helicopter, "fuse": fuse, "lasers": lasers, "ticking": ticking, "rubber": rubber}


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
