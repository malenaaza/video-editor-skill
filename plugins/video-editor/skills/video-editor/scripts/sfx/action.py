"""The sounds of the action scenes, the car and the lift, each as long as its scene needs. All made here from noise and tones, so they are free to use.

  python -I action.py helicopter --seconds 5.5 [--out helicopter.wav]

  helicopter   the rotor for that long: it comes near, stays, and flies off
  fuse         burns for that long, then a soft cartoon boom (1.5 s more)
  lasers       the hum of the beams for that long
  ticking      a clock that ticks faster and faster for that long, and stops
  rubber       a mask stretching for that long, then the snap as it lets go (0.6 s more)
  car          the engine for that long: it pulls away, changes gear twice and drives on
  screech      the tyres braking for that long
  ding         a lift's bell, ringing for that long
  doors        lift doors sliding for that long, then the thud as they meet (0.4 s more)
  descent      the lift going down for that long, with knocks from inside
  water        a shower, or coffee pouring, for that long
  wind         wind that rises and falls for that long
  fire         a wood fire crackling for that long
  thump        a heap of snow landing, for that long
  chime        one stroke of a big clock, ringing for that long
  fireworks    bangs and crackles for that long, each when photoreel.py draws a firework

Most of each sound is above 150 Hz, because phone speakers play nothing lower. Mix them at about 0.1 to 0.4 under a voice. photoreel.py adds
them to its scenes by itself. Needs NumPy.
"""
import argparse
import sys
import wave

import numpy as np

sys.stdout.reconfigure(encoding="utf-8")
BLADES = 11.0                       # chops a second
BOOM, SNAP, THUD = 1.5, 0.6, 0.4               # seconds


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


def car(seconds, rate=48000, engine=1.0, road=0.5):
    """A smooth engine that goes up through three gears and then cruises, over the rush of the road. The pitch must climb and drop, and the
    note must not pulse: a steady, buzzy one sounds like a lawn mower."""
    n = int(seconds * rate)
    t, rng = np.arange(n) / rate, np.random.default_rng(13)
    fire = np.interp(t, [0, 1.05, 1.2, 2.5, 2.66, 4.2, 6], [62, 148, 96, 160, 112, 146, 140])         # up, change, up, change, up, cruise
    wander = np.interp(t, np.arange(0, seconds + 0.2, 0.1), rng.uniform(-1, 1, len(np.arange(0, seconds + 0.2, 0.1))))
    turn = 2 * np.pi * np.cumsum(fire * (1 + 0.006 * wander)) / rate
    note = np.zeros(n)
    for k, level in ((1, 0.8), (2, 0.6), (3, 0.3), (4, 0.2), (5, 0.08), (6, 0.05)):                   # few and soft overtones: no buzz
        note += level * (np.sin(k * turn + k * k) + 0.5 * np.sin(k * turn * 1.004 + k)) / (1 + (k * fire / 620) ** 2)
    pedal = np.interp(t, [0, 0.2, 1.05, 1.11, 1.26, 2.5, 2.56, 2.74, 4.2, 5], [0.5, 1, 1, 0.45, 0.95, 0.95, 0.45, 0.85, 0.75, 0.65])
    speed = np.interp(t, [0, 3.5], [0.15, 1])
    out = engine * 0.42 * note * pedal + road * 0.3 * band(rng.standard_normal(n), 170, 1100, rate) * speed
    out *= np.interp(t, [0, min(0.2, seconds / 3), max(seconds - 0.12, seconds / 2), seconds], [0, 1, 1, 0])
    return out / (np.abs(out).max() + 1e-9) * 0.9


def screech(seconds, rate=48000):
    """Tyres: a few squeals close together that drop as the car stops."""
    n = int(seconds * rate)
    u, rng = np.arange(n) / n, np.random.default_rng(17)
    shake = np.interp(np.arange(n), np.linspace(0, n, max(4, int(seconds * 90))), rng.uniform(-1, 1, max(4, int(seconds * 90))))
    out = np.zeros(n)
    for tone, level in ((880, 0.5), (1130, 0.42), (1420, 0.26), (2260, 0.1)):
        out += level * np.sin(2 * np.pi * np.cumsum(tone * (1 - 0.22 * u ** 2) * (1 + 0.012 * shake)) / rate)
    out = np.tanh(1.5 * out) * (0.8 + 0.2 * shake) + 0.22 * band(rng.standard_normal(n), 700, 3500, rate)
    out *= np.interp(u, [0, 0.06, 0.55, 1], [0, 1, 0.75, 0])
    return out / (np.abs(out).max() + 1e-9) * 0.9


def ding(seconds, rate=48000):
    """One clear bell."""
    t = np.arange(int(seconds * rate)) / rate
    out = sum(level * np.sin(2 * np.pi * 1046.5 * part * t) * np.exp(-t / ring) for part, level, ring in ((1, 0.6, 0.38), (2.0, 0.25, 0.2), (2.76, 0.2, 0.12), (5.4, 0.08, 0.04)))
    out *= np.minimum(t / 0.002, 1) * np.interp(t, [0, seconds * 0.8, seconds], [1, 1, 0])
    return out / (np.abs(out).max() + 1e-9) * 0.9


def thud(length, tone, rate, rng):
    """Something heavy that hits metal; `tone` is how deep."""
    u = np.arange(length) / rate
    out = 0.8 * np.sin(2 * np.pi * (tone * u + 2.2 * (1 - np.exp(-u / 0.02)))) * np.exp(-u / 0.07)
    out += 0.3 * band(rng.standard_normal(length), 180, 1600, rate) * np.exp(-u / 0.03)
    out += 0.16 * np.sin(2 * np.pi * tone * 5.3 * u) * np.exp(-u / 0.05)
    return out * np.minimum(u / 0.001, 1) * np.minimum((length - np.arange(length)) / (0.02 * rate), 1)


def doors(seconds, rate=48000):
    """Metal doors rolling: they catch for a moment past the middle, as in the picture, then shut."""
    n, rng = int(seconds * rate), np.random.default_rng(21)
    u = np.arange(n) / n
    speed = np.interp(u, [0, 0.12, 0.5, 0.6, 0.73, 1], [0, 1, 0.7, 0.25, 0.35, 1.1])
    turn = 2 * np.pi * np.cumsum(20 + 26 * speed) / rate
    roll = (0.3 * band(rng.standard_normal(n), 220, 1900, rate) * (0.7 + 0.3 * np.sin(turn)) + 0.12 * np.sin(6 * turn)) * speed
    out = np.concatenate([0.5 * roll, thud(int(THUD * rate), 105, rate, rng)])
    return out / (np.abs(out).max() + 1e-9) * 0.9


def descent(seconds, rate=48000):
    """The motor taking the lift down, and somebody knocking: two or three knocks, about once a second, when the doors shake."""
    n, rng = int(seconds * rate), np.random.default_rng(23)
    t = np.arange(n) / rate
    turn = 2 * np.pi * np.cumsum(118 - 14 * np.minimum(t / max(seconds, 1), 1)) / rate
    out = 0.1 * np.sin(turn) + 0.09 * np.sin(2 * turn + 1) + 0.05 * np.sin(3 * turn + 2) + 0.03 * band(rng.standard_normal(n), 200, 900, rate)
    out *= np.interp(t, [0, min(0.3, seconds / 3), max(seconds - 0.25, seconds / 2), seconds], [0, 1, 1, 0])
    size = int(0.16 * rate)
    for at in np.arange(0.08, seconds - 0.4, 2 * np.pi / 7):                                       # the doors shake at this pace
        for k in range(3 if at > 0.5 else 2):
            i = int((at + 0.13 * k) * rate)
            if i + size < n:
                out[i:i + size] += rng.uniform(0.5, 0.75) * thud(size, 170, rate, rng)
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


def wind(seconds, rate=48000):
    """A soft howl that wanders up and down."""
    n, rng = int(seconds * rate), np.random.default_rng(41)
    t = np.arange(n) / rate
    gust = 0.5 + 0.5 * np.sin(2 * np.pi * 0.37 * t + 0.8) * np.sin(2 * np.pi * 0.13 * t + 1.9)
    low, high = band(rng.standard_normal(n), 200, 520, rate), band(rng.standard_normal(n), 520, 1100, rate)
    out = low * (1 - 0.6 * gust) + 0.8 * high * gust + 0.12 * band(rng.standard_normal(n), 1800, 6000, rate)
    out *= (0.6 + 0.4 * gust) * np.interp(t, [0, min(0.3, seconds / 3), max(seconds - 0.25, seconds / 2), seconds], [0, 1, 1, 0])
    return out / (np.abs(out).max() + 1e-9) * 0.9


def fire(seconds, rate=48000):
    """A low rustle with snaps of wood, some of them loud."""
    n, rng = int(seconds * rate), np.random.default_rng(43)
    t = np.arange(n) / rate
    out = 0.07 * band(rng.standard_normal(n), 180, 1200, rate) * (0.8 + 0.2 * np.sin(2 * np.pi * 1.7 * t))
    for at in np.cumsum(rng.exponential(1 / 14, int(seconds * 40) + 8)):                            # about 14 snaps a second
        i, size = int(at * rate), int(rate * rng.uniform(0.003, 0.014))
        if i + size >= n:
            break
        out[i:i + size] += (0.8 if rng.random() < 0.12 else rng.uniform(0.08, 0.3)) * rng.standard_normal(size) * np.exp(-6 * np.arange(size) / size)
    out *= np.interp(t, [0, min(0.2, seconds / 3), max(seconds - 0.25, seconds / 2), seconds], [0, 1, 1, 0])
    return np.clip(out / (np.percentile(np.abs(out), 99.95) + 1e-9), -1, 1) * 0.9


def thump(seconds, rate=48000):
    """Something soft and heavy: a low knock and a puff."""
    n, rng = int(seconds * rate), np.random.default_rng(47)
    u = np.arange(n) / rate
    out = 0.8 * np.sin(2 * np.pi * (130 * u + 3.2 * (1 - np.exp(-u / 0.03)))) * np.exp(-u / 0.09) + 0.4 * band(rng.standard_normal(n), 250, 2200, rate) * np.exp(-u / 0.1)
    out *= np.minimum(u / 0.002, 1) * np.interp(u, [0, seconds * 0.7, seconds], [1, 1, 0])
    return out / (np.abs(out).max() + 1e-9) * 0.9


SOUNDS = {"helicopter": helicopter, "fuse": fuse, "lasers": lasers, "ticking": ticking, "rubber": rubber,
          "car": car, "screech": screech, "ding": ding, "doors": doors, "descent": descent, "water": water,
          "chime": chime, "fireworks": fireworks, "wind": wind, "fire": fire, "thump": thump}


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
