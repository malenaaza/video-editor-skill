"""Puts titles, product tags, emojis, product pop-ins, sound effects and zooms on the words they belong to.

  python -I moments.py moments.json --captions captions.json --fps 25 [--length 38.4] [--out moments-resolved.json]

Until now these were placed by reading times off the captions by eye. This finds each one from the words, so a graphic lands
on the word it illustrates, on a whole frame, and stays there when the cut changes (captions.json is the finished cut's, so
its times already follow the cuts, the speed-up and the removed fillers: run it again after any change to them).

moments.json is written by Claude from the transcript, one entry per moment:
  [{"kind": "title", "say": "tres errores", "text": "3 errores con el retinol"},
   {"kind": "emoji", "say": "dinero", "emoji": "💰"},
   {"kind": "tag", "say": "glow serum", "also": ["gloh serum"], "name": "Glow Serum", "price": "€24,90"},
   {"kind": "zoom", "say": "este es el secreto", "which": 2},
   {"kind": "sfx", "say": "al final", "sound": "whoosh"}]
Fields:
  kind    title, tag, emoji, pop (a product popping in), zoom, sfx, or anything else (no sound of its own)
  say     the phrase said (accents, case and punctuation ignored); or "at": seconds in the finished video
  which   when the phrase is said more than once: the 1st, 2nd... time (default 1; it warns that the choice was made)
  also    other ways the transcript spells it ("noción" for "notion")
  fuzzy   true: accept the closest words when the phrase isn't found exactly (it says what it took)
  lead    seconds after (or, negative, before) the word starts; the default is per kind, below
  hold    how long it stays, seconds
  sfx     the sound that goes with it ("pop", "whoosh"...), or null for none; a kind's own sound is below
  id      a name for it; every other field (text, emoji, name, price...) is carried through for the template
--sfx-peak NAME=SECONDS tells it where a sound of your own is loudest (sounds it doesn't know count as 0).
Per kind (lead, hold, sound): title 0.0 s, 2.5 s · tag +0.15, 3.5 · emoji +0.10, 1.72 (the 43 frames of EmojiPop), pop on ·
pop +0.05, 2.6, pop on it · zoom -0.10, 1.2, whoosh peaking as it starts · sfx 0.0, no hold.

It writes moments-resolved.json: for each moment the word's time, the time it starts snapped to a whole frame, the frame,
how long it stays, its layer, its sounds (when each is loudest, and the milliseconds an `adelay` wants: that time minus where the effect peaks) and the props you gave. It also prints a
table and the placement filter for a graphic: `setpts=PTS-STARTPTS+<frame>/(<fps>*TB)` (SKILL.md, Rule 6).

Checks, so a mistake is named and not discovered in the render:
  - a phrase that isn't said: stops, with the closest wording it did find;
  - two moments on one layer (two emojis, two tags) closer than 0.5 s: stops, pick one; a longer overlap is trimmed so the
    first ends a frame before the next;
  - a phrase said several times with no "which": warns which time it used;
  - more than 3 graphics starting within 10 s: warns that it is busy, and which to drop first (the last of them);
  - more than 2 sound effects within 10 s: warns (references/sound.md: silence is the default);
  - a sound effect on the video's first word: warns (the first word must be heard clean).
Standard library only.
"""
import argparse
import difflib
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from chapters import flat_words, words_of  # noqa: E402

sys.stdout.reconfigure(encoding="utf-8")

#            lead   hold   layer    sound, and when it plays relative to the graphic's start
KINDS = {
    "title": (0.0, 2.5, "title", None, 0.0),
    "tag": (0.15, 3.5, "tag", None, 0.0),
    "emoji": (0.10, 1.72, "emoji", "pop", 0.0),
    "pop": (0.05, 2.6, "pop", "pop", 0.0),
    "zoom": (-0.10, 1.2, "zoom", "whoosh", 0.0),
    "sfx": (0.0, 0.0, "sfx", None, 0.0),
}
OTHER = (0.0, 2.0, "other", None, 0.0)
PEAK = {"whoosh": 0.2, "sparkle": 0.16, "pop-soft": 0.025, "whoosh-soft": 0.24, "shutter": 0.12}   # seconds into the file where each effect is loudest (scripts/sfx/CREDITS.md)
MAX_SOUNDS = 2         # effects in WINDOW seconds: more reads as busy, not lively
MIN_GAP = 0.5          # two moments on one layer closer than this can't both be read
BUSY = 3               # graphics starting within WINDOW seconds
WINDOW = 10.0
FIRST_WORD = 0.15      # a sound this close to the first word hides it


def stamp(seconds):
    return f"{int(seconds // 60)}:{seconds % 60:05.2f}"


def occurrences(flat, phrase):
    """Times (seconds) of every place `phrase` is said, in order."""
    want = words_of(phrase)
    if not want:
        return []
    return [flat[i][0] for i in range(len(flat) - len(want) + 1) if [w for _, w in flat[i:i + len(want)]] == want]


def closest(flat, phrase, n=3):
    """The runs of words in the captions most like `phrase`: [(similarity, time, words)], best first."""
    want = words_of(phrase)
    if not want:
        return []
    scored = []
    for i in range(len(flat) - len(want) + 1):
        words = [w for _, w in flat[i:i + len(want)]]
        sim = sum(difflib.SequenceMatcher(None, a, b).ratio() for a, b in zip(want, words)) / len(want)
        scored.append((sim, flat[i][0], " ".join(words)))
    return sorted(scored, reverse=True)[:n]


def locate(entry, flat, notes):
    """(the time of the word, the phrase's text for the table). Raises ValueError with what to do."""
    if "at" in entry:
        return float(entry["at"]), f"at {entry['at']}"
    phrase = entry.get("say")
    if not phrase:
        raise ValueError(f'{entry.get("kind", "?")}: needs "say" (a phrase) or "at" (seconds): {entry}')
    found = occurrences(flat, phrase)
    for spelling in entry.get("also", []):
        found += occurrences(flat, spelling)
    found = sorted(set(found))
    if not found and entry.get("fuzzy"):
        best = closest(flat, phrase, 1)
        if best and best[0][0] >= 0.75:
            notes.append(f'"{phrase}" is not said exactly: used "{best[0][2]}" at {stamp(best[0][1])} (fuzzy)')
            return best[0][1], phrase
    if not found:
        near = "; ".join(f'"{words}" at {stamp(t)}' for sim, t, words in closest(flat, phrase) if sim > 0.4)
        raise ValueError(f'"{phrase}" ({entry.get("kind", "?")}) is not said in the captions.'
                         + (f" Closest: {near}. Use \"also\" for the transcript's spelling, or \"fuzzy\": true." if near else ""))
    which = int(entry.get("which", 1))
    if which > len(found):
        raise ValueError(f'"{phrase}" is said {len(found)} time(s) but "which" is {which}.')
    if len(found) > 1 and "which" not in entry:
        notes.append(f'"{phrase}" is said {len(found)} times ({", ".join(stamp(t) for t in found)}): used the first. '
                     'Add "which" to choose.')
    return found[which - 1], phrase


def resolve(moments, captions, fps, length=None, peaks=None):
    """(resolved moments sorted by time, warnings). Raises ValueError for what can't be placed."""
    flat = flat_words(captions)
    if not flat:
        raise ValueError("captions.json has no words.")
    first_word = flat[0][0]
    out, notes = [], []
    for entry in moments:
        kind = entry.get("kind", "other")
        lead, hold, layer, sound, sound_at = KINDS.get(kind, OTHER)
        lead = float(entry.get("lead", lead))
        hold = float(entry.get("hold", hold))
        word_at, phrase = locate(entry, flat, notes)
        frame = max(0, round((word_at + lead) * fps))
        start = frame / fps
        end = start + hold
        if length is not None:
            end = min(end, length)
            if start >= length:
                raise ValueError(f'"{phrase}" ({kind}) would start at {stamp(start)}, after the end of the video.')
        sounds = []
        wanted = entry["sfx"] if "sfx" in entry else sound
        if kind == "sfx":
            wanted = entry.get("sound")
            sound_at = 0.0
        if wanted:
            at = max(0.0, start + sound_at)       # when it should be loudest
            sounds.append({"sound": wanted, "at": round(at, 3), "ms": round(max(0.0, at - {**PEAK, **(peaks or {})}.get(wanted, 0.0)) * 1000)})
        props = {k: v for k, v in entry.items() if k not in ("kind", "say", "at", "which", "also", "fuzzy", "lead", "hold", "sfx", "sound", "id")}
        out.append({"id": entry.get("id") or f"{kind}-{len(out) + 1}", "kind": kind, "say": phrase, "word_at": round(word_at, 3),
                    "start": round(start, 3), "frame": frame, "hold": round(hold, 3), "end": round(end, 3), "layer": layer,
                    "sounds": sounds, "props": props})
    out.sort(key=lambda m: m["start"])
    by_layer = {}
    for m in out:
        by_layer.setdefault(m["layer"], []).append(m)
    for layer, items in by_layer.items():
        if layer in ("sfx",):
            continue
        for a, b in zip(items, items[1:]):
            if b["start"] - a["start"] < MIN_GAP:
                raise ValueError(f'{a["kind"]} "{a["say"]}" ({stamp(a["start"])}) and {b["kind"]} "{b["say"]}" ({stamp(b["start"])}) '
                                 f'are {b["start"] - a["start"]:.2f} s apart on the same layer: keep one.')
            if a["end"] > b["start"]:
                a["end"] = round(b["start"] - 1 / fps, 3)
                a["hold"] = round(a["end"] - a["start"], 3)
                notes.append(f'{a["kind"]} "{a["say"]}" ends a frame before the next {b["kind"]} so they do not overlap '
                             f'({a["hold"]:.2f} s).')
    visual = [m for m in out if m["layer"] not in ("sfx", "zoom")]
    for m in visual:
        crowd = [x for x in visual if m["start"] <= x["start"] < m["start"] + WINDOW]
        if len(crowd) > BUSY:
            notes.append(f"{len(crowd)} graphics start within {WINDOW:.0f} s of {stamp(m['start'])}: busy. "
                         f"Drop {crowd[-1]['kind']} \"{crowd[-1]['say']}\" first.")
            break
    heard = sorted(s["at"] for m in out for s in m["sounds"])
    for t in heard:
        crowd = [x for x in heard if t <= x < t + WINDOW]
        if len(crowd) > MAX_SOUNDS:
            notes.append(f"{len(crowd)} sound effects within {WINDOW:.0f} s of {stamp(t)}: busy. Drop the last one first.")
            break
    for m in out:
        for s in m["sounds"]:
            if first_word - FIRST_WORD <= s["at"] <= first_word + FIRST_WORD:
                notes.append(f'{s["sound"]} at {stamp(s["at"])} lands on the first word: move it off.')
    return out, notes


def table(resolved):
    lines = ["time        kind    word at     frame  stays   phrase"]
    for m in resolved:
        lines.append(f'{stamp(m["start"]):<11} {m["kind"]:<7} {stamp(m["word_at"]):<11} {m["frame"]:<6} {m["hold"]:<6.2f}  {m["say"]}')
    return "\n".join(lines)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("moments")
    ap.add_argument("--captions", default="captions.json")
    ap.add_argument("--fps", type=float, required=True, help="the finished video's frame rate (25, 30, 29.97...)")
    ap.add_argument("--length", type=float, help="the video's length in seconds")
    ap.add_argument("--out", default="moments-resolved.json")
    ap.add_argument("--sfx-peak", action="append", default=[], metavar="NAME=SECONDS",
                    help="where a sound of your own is loudest, for the delay: --sfx-peak knock=0.08 (repeat for more)")
    a = ap.parse_args()
    try:
        with open(a.moments, encoding="utf-8") as f:
            moments = json.load(f)
        with open(a.captions, encoding="utf-8") as f:
            captions = json.load(f)
        peaks = {}
        for item in a.sfx_peak:
            name, _, seconds = item.partition("=")
            peaks[name] = float(seconds)
        resolved, notes = resolve(moments, captions, a.fps, a.length, peaks)
    except (OSError, json.JSONDecodeError) as e:
        sys.exit(f"Can't read the input: {e}")
    except ValueError as e:
        sys.exit(f"Not placed: {e}")
    with open(a.out, "w", encoding="utf-8") as f:
        json.dump({"fps": a.fps, "moments": resolved}, f, indent=1, ensure_ascii=False)
        f.write("\n")
    print(table(resolved))
    for note in notes:
        print(f"WARN: {note}")
    print(f"Placement of a graphic: setpts=PTS-STARTPTS+<frame>/({a.fps:g}*TB), overlay=0:0:format=rgb:eof_action=pass")
    print(f"Wrote {a.out}: {len(resolved)} moments.")


if __name__ == "__main__":
    main()
