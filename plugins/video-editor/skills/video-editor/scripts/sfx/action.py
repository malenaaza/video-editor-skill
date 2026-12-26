"""The sounds of the paper doll's scenes in photo-reels, each as long as its scene needs. All made here from noise and tones, so they are free to use.

  python -I action.py ding --seconds 1 [--out ding.wav]

  ding         a bell, ringing for that long
  alarm        an alarm clock with two bells, ringing and resting, for that long
  ticking      a clock that ticks faster and faster for that long, and stops
  water        a shower, for that long
  chime        one stroke of a big clock, ringing for that long
  fireworks    bangs and crackles for that long, each when photoreel.py draws a firework

photoreel.py adds them to its scenes by itself. Mix them at about 0.1 to 0.4 under a voice. Needs NumPy.
"""
import argparse
import sys
import wave

import numpy as np

sys.stdout.reconfigure(encoding="utf-8")


def band(noise, low, high, rate):
    """Noise with soft edges, between two frequencies."""
    f = np.fft.rfftfreq(len(noise), 1 / rate)
    keep = 1 / (1 + (low / np.maximum(f, 1e-3)) ** 6) / (1 + (f / high) ** 4)
    out = np.fft.irfft(np.fft.rfft(noise) * keep, len(noise))
    return out / (np.sqrt(np.mean(out ** 2)) + 1e-9)


def ding(seconds, rate=48000):
    """One clear bell."""
    t = np.arange(int(seconds * rate)) / rate
    out = sum(level * np.sin(2 * np.pi * 1046.5 * part * t) * np.exp(-t / ring) for part, level, ring in ((1, 0.6, 0.38), (2.0, 0.25, 0.2), (2.76, 0.2, 0.12), (5.4, 0.08, 0.04)))
    out *= np.minimum(t / 0.002, 1) * np.interp(t, [0, seconds * 0.8, seconds], [1, 1, 0])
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


def water(seconds, rate=48000):
    """Running water: a soft rush that wavers a little, with drops."""
    n, rng = int(seconds * rate), np.random.default_rng(29)
    t = np.arange(n) / rate
    waver = np.interp(t, np.arange(0, seconds + 0.2, 0.1), 0.85 + 0.3 * rng.random(len(np.arange(0, seconds + 0.2, 0.1))))
    out = (0.2 * band(rng.standard_normal(n), 900, 6500, rate) + 0.12 * band(rng.standard_normal(n), 250, 900, rate)) * waver
    size = int(0.05 * rate)
    u = np.arange(size) / rate
    for at in np.cumsum(rng.exponential(1 / 18, int(seconds * 40) + 8)):                           # about 18 drops a second
        i = int(at * rate)
        if i + size >= n:
            break
        out[i:i + size] += rng.uniform(0.04, 0.16) * np.sin(2 * np.pi * rng.uniform(700, 2200) * u * (1 + 4 * u)) * np.exp(-u / 0.01)
    out *= np.interp(t, [0, min(0.15, seconds / 3), max(seconds - 0.2, seconds / 2), seconds], [0, 1, 1, 0])
    return out / (np.abs(out).max() + 1e-9) * 0.9


def chime(seconds, rate=48000):
    """One stroke of a tower clock: the parts of a big bell, a minor third among them, that beat slowly as they die away."""
    t, rng = np.arange(int(seconds * rate)) / rate, np.random.default_rng(31)
    out = np.zeros(len(t))
    for part, level, ring in ((0.5, 0.42, 1.0), (1, 0.6, 0.7), (1.2, 0.42, 0.55), (1.5, 0.2, 0.36), (2, 0.5, 0.4), (2.5, 0.16, 0.22), (3, 0.2, 0.17), (4.2, 0.12, 0.09)):
        for apart in (1, 1.0022):
            out += 0.5 * level * np.sin(2 * np.pi * 330 * part * apart * t) * np.exp(-t / (ring * seconds / 2.5))
    out += 0.3 * band(rng.standard_normal(len(t)), 500, 3500, rate) * np.exp(-t / 0.012)              # the hammer
    out *= np.minimum(t / 0.002, 1) * np.interp(t, [0, seconds * 0.75, seconds], [1, 1, 0])
    return out / (np.abs(out).max() + 1e-9) * 0.9


def alarm(seconds, rate=48000):
    """An alarm clock with two bells on top: a small hammer runs from one to the other, in rings of 0.6 s with a rest between them, as the clock shakes in PhotoReel.tsx."""
    n, rng = int(seconds * rate), np.random.default_rng(53)
    out, size = np.zeros(n + rate), int(0.5 * rate)
    u = np.arange(size) / rate
    hits = [sum(level * np.sin(2 * np.pi * tone * part * u) * np.exp(-u / ring) for part, level, ring in ((1, 1, 0.13), (2.01, 0.4, 0.07), (2.76, 0.3, 0.045), (4.1, 0.1, 0.02))) for tone in (1480, 1865)]
    tick = 0.25 * band(rng.standard_normal(size), 1500, 6000, rate) * np.exp(-u / 0.004)
    start = 0.0
    while start < seconds - 0.3:
        for i in range(12):
            at = int((start + i / 20 + rng.uniform(-0.002, 0.002) + 0.003) * rate)
            if at < n:
                out[at:at + size] += (0.75 + 0.25 * min(1, i / 3)) * rng.uniform(0.9, 1.05) * (hits[i % 2] + tick)
        start += 0.95
    out = np.tanh(0.6 * out[:n] / (np.abs(out).max() + 1e-9) * 2) * np.interp(np.arange(n) / rate, [0, 0.002, seconds - 0.12, seconds], [0, 1, 1, 0])
    return out / (np.abs(out).max() + 1e-9) * 0.9


def burst_times(seconds):
    """When each firework opens and how big it is, the same as Fireworks in PhotoReel.tsx: seven, 0.21 s apart, again every 1.5 s."""
    return sorted((round(i * 0.21 + turn * 1.5, 2), 0.8 + (i % 3) * 0.25) for turn in range(int(seconds / 1.5) + 1) for i in range(7) if i * 0.21 + turn * 1.5 < seconds - 0.1)


def fireworks(seconds, rate=48000):
    """A bang for each firework, deeper and louder the bigger it is, with the crackle of its sparks."""
    n, rng = int(seconds * rate), np.random.default_rng(37)
    out, size = np.zeros(n), int(1.1 * rate)
    u = np.arange(size) / rate
    for at, big in burst_times(seconds):
        level, tone = {0: 0.4, 1: 0.65, 2: 1.0}[round((big - 0.8) / 0.25)], 100 / big
        one = 0.7 * np.sin(2 * np.pi * (tone * u + 4.5 * (1 - np.exp(-u / 0.05)))) * np.exp(-u / 0.16)
        one += 0.45 * band(rng.standard_normal(size), 160, 1300, rate) * np.exp(-u / 0.13) + 0.4 * band(rng.standard_normal(size), 700, 5000, rate) * np.exp(-u / 0.02)
        for spark in rng.uniform(0.16, 0.95, 26):
            i, long = int(spark * rate), int(rng.uniform(0.002, 0.007) * rate)
            one[i:i + long] += rng.uniform(0.05, 0.2) * (1.1 - spark) * rng.standard_normal(long)
        begin = int(at * rate)
        out[begin:begin + size] += (level * np.tanh(1.2 * one) * np.minimum(u / 0.002, 1) * np.interp(u, [0, 0.9, 1.1], [1, 1, 0]))[:n - begin]
    out = np.tanh(out) * np.interp(np.arange(n) / rate, [0, max(seconds - 0.35, seconds / 2), seconds], [1, 1, 0])
    return out / (np.abs(out).max() + 1e-9) * 0.9


SOUNDS = {"ding": ding, "alarm": alarm, "ticking": ticking, "water": water, "chime": chime, "fireworks": fireworks}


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
