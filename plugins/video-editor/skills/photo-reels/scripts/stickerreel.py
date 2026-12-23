"""Builds a cut-out presenter Reel (the StickerReel template) from a spec: the timeline from the voice lines, the
props for Remotion, the leveled voice and the sound-effects mix.

  python -I stickerreel.py build spec.json --out stickerreel-props.json [--audio audio.m4a] [--voice voice.m4a]
                                  [--transcripts transcript] [--work .]

spec.json (times are seconds; every picture path is inside the Remotion project's public folder):

  {"handle": "@you", "language": "es", "lead": 0.4, "gap": 0.6, "sub_gap": 0.35, "end_hold": 3.0,
   "fixes": {"moletillas": "muletillas"},
   "scenes": [
     {"bg": "lilac", "face": "img/me/face2.png", "faceRot": -3, "lines": ["vo/hook.mp3"],
      "items": [{"kind": "emoji", "e": "✂️", "size": 440, "x": 250, "y": 330, "rot": -12, "at": 0.25},
                {"kind": "pill", "text": "pausas", "emoji": "⏸️", "say": "pausas", "x": 170, "y": 560}]}],
   "end": {"bg": "lilac", "face": "img/me/face4.png",
           "items": [{"kind": "button", "text": "Follow", "doneText": "Following", "doneIn": 1.5, "x": 330, "y": 880}]}}

A scene has one voice file per line (`lines`; several files in one scene are separated by `sub_gap`, scenes by `gap`).
Keep each line to about 4 seconds: a long generated line sounds like gasping (references/faceless.md of video-editor). Each item shows
at `at` (seconds from the start of its scene) or when a word is said: `say` is a pattern searched in the words of its
scene (`"last": true` takes the last match, `"offset"` adds seconds). A checklist row, `{"text": ..., "say": ...}`,
works the same way. Item kinds are in StickerReel.tsx: emoji, tape, pill, text, cross, checklist, chat, phone, button, orbit.

An orbit makes the presenter's cut-out circle something, or stickers circle the presenter, behind and then in front:

  {"kind": "orbit", "at": 0.2, "around": {"emoji": "🌍", "size": 560}, "y": 640,
   "things": [{"image": "img/me/car.png", "size": 420, "turns": true}]}
  {"kind": "orbit", "say": "herramientas", "things": [{"emoji": "🎬"}, {"image": "img/logo.png"}, {"text": "IA"}]}

`around` is a centre with an `emoji` or `image`, or "face" (the default). `turn` is the seconds a circle takes (4); `x`,
`y`, `rx`, `ry` and `tilt` place it; `trail` draws the gold line behind each thing (on round a centre, off round the
face); `"turns": true` is for a picture that looks to the right, so it faces the way it goes. It lasts to the end of its
scene.

Each voice file is transcribed with transcribe.py (or read from --transcripts when its JSON is there already) for
word times and captions. `--fixes` repairs a word the transcriber got wrong. Sound effects are added by default,
each with a cause on screen (a pop when a sticker or card appears, a tick per checked row, typing under a chat, a
whoosh when a cross is drawn and before the end card; `"sfx": "sparkle"` or `"none"` on an item changes it), mixed
under the voice with a very quiet room tone so the gaps aren't digital silence. Needs FFmpeg; run it with the
`speech` environment's Python, as for transcribe.py.
"""
import argparse
import importlib.util
import array
import json
import re
import subprocess
import sys
import wave
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")

HERE = Path(__file__).resolve().parent
EDITOR = HERE.parents[1] / "video-editor" / "scripts"      # the skill next to this one, in the same plugin: shared tools
if not EDITOR.is_dir():
    sys.exit("The video-editor skill isn't next to photo-reels: install both with the plugin (video-editor@malenaaza).")
SFX = EDITOR / "sfx"
DEFAULT_SFX = {"emoji": ("pop-soft", 0.5), "tape": ("pop-soft", 0.45), "pill": ("pop-soft", 0.45), "text": ("pop-soft", 0.4),
               "phone": ("pop-soft", 0.5), "button": ("pop", 0.45), "checklist": ("pop-soft", 0.5),
               "cross": ("whoosh-soft", 0.4), "chat": ("pop-soft", 0.5), "orbit": ("whoosh-soft", 0.4)}
VOLUME = {"pop-soft": 0.45, "pop": 0.5, "whoosh-soft": 0.42, "sparkle": 0.45, "whoosh": 0.4}


def duration(path):
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(path)],
                       capture_output=True, text=True)
    if r.returncode or not r.stdout.strip():
        sys.exit(f"Can't read {path}: {r.stderr.strip()}")
    return float(r.stdout.strip())


def words_of(path, work, tdir, language):
    """Word times of one voice file, from its transcript (made with transcribe.py when it isn't there yet)."""
    js = Path(tdir) / (Path(path).stem + ".json")
    if not js.exists():
        cmd = [sys.executable, "-I", str(EDITOR / "transcribe.py"), str(path), str(tdir)]
        if language:
            cmd += ["--language", language]
        subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, cwd=work)
    data = json.loads(js.read_text(encoding="utf-8"))
    return [(w["word"].strip(), float(w["start"]), float(w["end"]))
            for seg in data["segments"] for w in seg.get("words", [])]


def find(words, pattern, last=False):
    hits = [w for w in words if re.search(pattern, w["w"].lower())]
    if not hits:
        return None
    return (hits[-1] if last else hits[0])["s"]


def timeline(spec, work, tdir):
    lead, gap, sub = spec.get("lead", 0.4), spec.get("gap", 0.6), spec.get("sub_gap", 0.35)
    fixes = {k.lower(): v for k, v in spec.get("fixes", {}).items()}
    files, scene_words, t, previous = [], [], lead, None
    for si, scene in enumerate(spec["scenes"]):
        mine = []
        for line in scene["lines"]:
            f = Path(work) / line
            d = duration(f)
            if previous is not None:
                t += sub if previous == si else gap
            for w, s, e in words_of(f, work, tdir, spec.get("language")):
                bare = re.sub(r"[.,;:!?¿¡]", "", w).lower()
                if bare in fixes:
                    w = w.replace(re.sub(r"[.,;:!?¿¡]", "", w), fixes[bare])
                mine.append({"w": w, "s": round(t + s, 3), "e": round(t + e, 3)})
            files.append((f, t, d))
            t += d
            previous = si
        scene_words.append(mine)
    return files, scene_words, t


def check_orbit(item, scene, number, shown):
    """Stops with a clear message when an orbit can't be drawn; warns when it is hard to follow."""
    where = f"Scene {number}, orbit"
    things = item.get("things") or []
    if not things or any(not (t.get("emoji") or t.get("image") or t.get("text")) for t in things):
        sys.exit(f'{where}: "things" needs at least one entry, each with an "emoji", an "image" or a "text".')
    around, turn = item.get("around", "face"), float(item.get("turn", 4))
    if around == "face":
        if not scene.get("face"):
            sys.exit(f'{where}: this scene has no "face" to circle: add one, or give "around" an emoji or an image.')
    elif not (isinstance(around, dict) and (around.get("emoji") or around.get("image"))):
        sys.exit(f'{where}: "around" is "face", or a centre with an "emoji" or an "image".')
    if turn <= 0:
        sys.exit(f'{where}: "turn" is the seconds a circle takes, more than 0.')
    if len(things) > 5:
        print(f"WARN {where}: {len(things)} things are hard to follow; three or four look best.")
    if shown < 0.75 * turn:
        print(f'WARN {where}: it shows for {shown:.1f} s, less than a full circle ({turn:g} s): start it earlier or lower '
              '"turn".')


def build(spec, work, tdir):
    files, scene_words, voice_end = timeline(spec, work, tdir)
    scenes_in = spec["scenes"]
    # scene bounds: each starts a little before its first word, the last one ends just after its voice
    starts = []
    cursor = 0
    for s in scenes_in:
        n = len(s["lines"])
        starts.append(files[cursor][1])
        cursor += n
    bounds = [0.0] + [round(x - 0.1, 3) for x in starts[1:]]
    last_end = voice_end + 0.5
    end_scene = spec.get("end")
    total = round(last_end + (spec.get("end_hold", 3.0) if end_scene else 0.0), 3)
    bounds.append(last_end if end_scene else total)
    out_scenes, sfx = [], []
    sections = list(scenes_in) + ([end_scene] if end_scene else [])
    for i, s in enumerate(sections):
        frm = bounds[i]
        to = bounds[i + 1] if i + 1 < len(bounds) else total
        words = scene_words[i] if i < len(scene_words) else []
        items = []
        for it in s.get("items", []):
            it = dict(it)
            at = frm + float(it.get("at", 0.1))
            if "say" in it:
                hit = find(words, it["say"], it.get("last", False))
                if hit is None:
                    sys.exit(f"Scene {i + 1}: no word matches \"{it['say']}\" (words: {' '.join(w['w'] for w in words)})")
                at = hit + float(it.get("offset", 0.0))
            it["at"] = round(at, 3)
            if "doneIn" in it:
                it["doneAt"] = round(at + float(it.pop("doneIn")), 3)
            for row in it.get("rows", []):
                if "say" in row:
                    hit = find(words, row["say"], row.get("last", False))
                    if hit is None:
                        sys.exit(f"Scene {i + 1}: no word matches \"{row['say']}\" for row \"{row['text']}\"")
                    row["at"] = round(hit, 3)
                else:
                    row["at"] = round(at + float(row.get("at", 0.5)), 3)
                sfx.append(("pop-soft", row["at"], 0.35))
            kind = it["kind"]
            if kind == "orbit":
                check_orbit(it, s, i + 1, to - it["at"])
            choice = it.get("sfx")
            if choice != "none":
                name, vol = (choice, VOLUME.get(choice, 0.45)) if choice else DEFAULT_SFX.get(kind, ("pop-soft", 0.45))
                sfx.append((name, it["at"], vol))
            if kind == "chat":
                msg = it.get("user", "")
                sfx.append(("typing:" + msg, it["at"] + 0.5, 0.4))
                it["replyAt"] = round(it["at"] + 0.5 + len(msg) * 0.04 + 0.5, 3)
                if it.get("reply"):
                    sfx.append(("pop-soft", it["replyAt"], 0.45))
            items.append(it)
        if i == len(scenes_in) and end_scene:
            sfx.append(("whoosh-soft", frm - 0.2, 0.45))
        out = {k: v for k, v in s.items() if k not in ("lines", "items", "say")}
        out.update({"from": round(frm, 3), "to": round(to, 3), "items": items})
        if i >= len(scenes_in):
            out["captions"] = False
        out_scenes.append(out)
    words = [w for ws in scene_words for w in ws]
    return {"scenes": out_scenes, "words": words, "total": total, "handle": spec.get("handle", "")}, files, sfx, total


def wav_peak(path):
    with wave.open(str(path)) as z:
        a = array.array("h")
        a.frombytes(z.readframes(z.getnframes()))
        ch, rate = z.getnchannels(), z.getframerate()
    best, at = 0, 0
    for i in range(0, len(a), ch):
        v = abs(a[i])
        if v > best:
            best, at = v, i // ch
    return at / rate


def typing_wav(msg, out):
    spec = importlib.util.spec_from_file_location("skill_typing", SFX / "typing.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    times, end = mod.click_times([msg], 25.0, 0.0, 3)
    samples = mod.render_clicks(times, end + 0.3, 0.5, 48000)
    z = wave.open(str(out), "wb")
    z.setnchannels(1)
    z.setsampwidth(2)
    z.setframerate(48000)
    z.writeframes(b"".join(int(max(-1.0, min(1.0, v)) * 32767).to_bytes(2, "little", signed=True) for v in samples))
    z.close()


def mix(files, sfx, total, voice_out, audio_out, work):
    n = len(files)
    cmd = ["ffmpeg", "-v", "error", "-y"]
    for f, _, _ in files:
        cmd += ["-i", str(f)]
    # A silent input as long as the reel, mixed in, makes the voice track exactly that long. apad, which did this
    # before, left the track 3.5 s short on some FFmpeg 8 runs.
    cmd += ["-f", "lavfi", "-t", str(total), "-i", "anullsrc=r=48000:cl=stereo"]
    fc = [f"[{i}:a]adelay={int(files[i][1] * 1000)}|{int(files[i][1] * 1000)}[a{i}]" for i in range(n)]
    fc.append("".join(f"[a{i}]" for i in range(n)) + f"[{n}:a]" +
              f"amix=inputs={n + 1}:normalize=0:duration=longest,loudnorm=I=-14:TP=-1:LRA=11[m]")
    cmd += ["-filter_complex", ";".join(fc), "-map", "[m]", "-t", str(total), "-ar", "48000", "-c:a", "aac", "-b:a", "320k",
            str(voice_out)]
    subprocess.run(cmd, check=True)
    if not audio_out:
        return 0
    wavs, peaks = {}, {}
    for name, _, _ in sfx:
        if name in wavs:
            continue
        if name.startswith("typing:"):
            p = Path(work) / f"typing-{len(wavs)}.wav"
            typing_wav(name[7:], p)
            wavs[name], peaks[name] = p, 0.0
        elif ":" in name:                                           # "helicopter:5.5", "fuse:2.1": made as long as the scene needs
            maker, seconds = name.split(":")
            made = importlib.util.spec_from_file_location("skill_" + maker, SFX / f"{maker}.py")
            module = importlib.util.module_from_spec(made)
            made.loader.exec_module(module)
            p = Path(work) / f"{maker}-{len(wavs)}.wav"
            module.write(p, float(seconds))
            wavs[name], peaks[name] = p, 0.0
        else:
            wavs[name] = SFX / f"{name}.wav"
            peaks[name] = wav_peak(wavs[name])
    names = sorted(wavs)
    cmd = ["ffmpeg", "-v", "error", "-y", "-i", str(voice_out)]
    for nm in names:
        cmd += ["-i", str(wavs[nm])]
    cmd += ["-f", "lavfi", "-i", "anoisesrc=color=brown:amplitude=0.003:sample_rate=48000"]
    fc, labels = [], []
    for i, (name, t, vol) in enumerate(sfx):
        ms = max(0, int(round((t - peaks[name]) * 1000)))
        fc.append(f"[{names.index(name) + 1}:a]volume={vol},adelay={ms}|{ms},apad=whole_dur={total}[e{i}]")
        labels.append(f"[e{i}]")
    fc.append("".join(labels) + f"amix=inputs={len(sfx)}:normalize=0:duration=longest[fx]")
    fc.append("[0:a][fx]amix=inputs=2:normalize=0:duration=first[m]")
    fc.append(f"[m][{len(names) + 1}:a]amix=inputs=2:normalize=0:duration=first,alimiter=limit=0.89:level=false[a]")
    cmd += ["-filter_complex", ";".join(fc), "-map", "[a]", "-t", str(total), "-ar", "48000", "-c:a", "aac", "-b:a", "320k",
            str(audio_out)]
    subprocess.run(cmd, check=True)
    return len(sfx)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    b = sub.add_parser("build")
    b.add_argument("spec")
    b.add_argument("--out", default="stickerreel-props.json")
    b.add_argument("--audio", default="audio.m4a", help="voice + sound effects ('' to skip the effects)")
    b.add_argument("--voice", default="voice.m4a", help="the leveled voice alone")
    b.add_argument("--transcripts", default="transcript")
    b.add_argument("--work", default=".", help="the folder the voice files in the spec are relative to")
    a = ap.parse_args()
    spec = json.loads(Path(a.spec).read_text(encoding="utf-8"))
    work = Path(a.work).resolve()
    tdir = Path(a.transcripts)
    tdir.mkdir(parents=True, exist_ok=True)
    props, files, sfx, total = build(spec, work, tdir)
    Path(a.out).write_text(json.dumps(props, ensure_ascii=False), encoding="utf-8")
    count = mix(files, sfx, total, a.voice, a.audio or None, work)
    busy = max((sum(1 for _, t, _ in sfx if s <= t < s + 10) for s in range(0, max(1, int(total)))), default=0)
    print(f"{len(props['scenes'])} scenes, {total:.2f} s, {len(files)} voice lines, {count} sound effects "
          f"(at most {busy} in 10 s: soft, but more than the usual one or two, so offer to keep only the main ones).")


if __name__ == "__main__":
    main()
