"""The storyboard: the plan the user approves scene by scene before the final export.

  python -I storyboard.py table   <storyboard.json>                 the plan as a table, with each scene's status
  python -I storyboard.py approve <storyboard.json> 1,2,4 | all     record the user's OK for those scenes
  python -I storyboard.py change  <storyboard.json> 3 "shorter"     record a change the user asked for (clears the OK)
  python -I storyboard.py waive   <storyboard.json>                 the user said "export it, I trust you"
  python -I storyboard.py check   <storyboard.json>                 before the FINAL export: exit 1 unless every scene is OK
  python -I storyboard.py page    <storyboard.json> --video draft.mp4   a page to open in the browser: the draft playing,
                                                                    a picture per scene, 👍 or ✎ Change on each

The file lives in the project's build folder (build/storyboard.json) and is written by Claude from the cut plan:

  {"title": "3 mistakes with retinol",
   "scenes": [{"start": 0.0, "end": 2.4, "say": "Stop doing this to your skin", "show": "close-up, big title", "job": "hook"}, ...]}

Times are seconds in the finished video. `job` is what the scene is for: hook, point, proof, demo, turn, payoff, ask.
Each scene gets a fingerprint of what defines it (length, spoken line, what is on screen). An approval is stored with
that fingerprint, so a scene changed after the user said OK shows as "changed" and is not approved any more. Moving a
scene in time doesn't change it, but making it longer or shorter does. Captions
style, loudness and colour are not part of the fingerprint: tuning them needs no new OK.

`check` is only for the final export. Test renders, previews and section checks never need it. With no storyboard file there
is nothing to check and it passes: a quick edit nobody asked a storyboard for goes through as before.
"""
import argparse
import hashlib
import json
import os
import shutil
import subprocess
import sys

sys.stdout.reconfigure(encoding="utf-8")


def fingerprint(scene):
    # the length, not the position: a scene that only moved because an earlier one was cut is still the scene the user saw
    key = [round(float(scene["end"]) - float(scene["start"]), 1),
           str(scene.get("say", "")).strip(), str(scene.get("show", "")).strip()]
    return hashlib.sha256(json.dumps(key, ensure_ascii=False).encode("utf-8")).hexdigest()[:8]


def load(path):
    try:
        with open(path, encoding="utf-8") as f:
            data = json.load(f)
    except FileNotFoundError:
        sys.exit(f"No storyboard at {path}")
    except json.JSONDecodeError as e:
        sys.exit(f"{path} is not valid JSON: {e}")
    scenes = data.get("scenes")
    if not isinstance(scenes, list) or not scenes:
        sys.exit(f"{path} has no scenes")
    last_end = 0.0
    for i, s in enumerate(scenes, 1):
        for k in ("start", "end"):
            if not isinstance(s.get(k), (int, float)):
                sys.exit(f"Scene {i} has no number for '{k}'")
        if s["end"] <= s["start"]:
            sys.exit(f"Scene {i} ends ({s['end']}) before it starts ({s['start']})")
        if s["start"] < last_end - 0.01:
            sys.exit(f"Scene {i} starts at {s['start']} s, before scene {i - 1} ends ({last_end} s)")
        last_end = s["end"]
    return data


def save(path, data):
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=1)
        f.write("\n")
    os.replace(tmp, path)


def status(scene):
    """ok: approved as it is now · changed: approved, then edited · change: the user asked for a change · waiting."""
    if scene.get("note"):
        return "change"
    approved = scene.get("approved")
    if not approved:
        return "waiting"
    return "ok" if approved == fingerprint(scene) else "changed"


LABEL = {"ok": "✓ OK", "changed": "● changed since OK", "change": "✎ change asked", "waiting": "· waiting"}


def cut(text, n):
    text = " ".join(str(text or "").split()).replace("|", "/")
    return text if len(text) <= n else text[: n - 1].rstrip() + "…"


def cmd_table(path):
    data = load(path)
    scenes = data["scenes"]
    total = scenes[-1]["end"]
    print(f"Storyboard · \"{data.get('title', 'untitled')}\" · {total:.0f} s · {len(scenes)} scenes\n")
    print("| # | Time | They say | On screen | Job | Status |")
    print("|---|------|----------|-----------|-----|--------|")
    for i, s in enumerate(scenes, 1):
        st = status(s)
        note = f" — {cut(s['note'], 40)}" if st == "change" else ""
        print(f"| {i} | {s['start']:.1f}–{s['end']:.1f} | {cut(s.get('say') or '(silent)', 60)} | {cut(s.get('show'), 45)} "
              f"| {cut(s.get('job'), 10)} | {LABEL[st]}{note} |")
    todo = [i for i, s in enumerate(scenes, 1) if status(s) != "ok"]
    print()
    if data.get("waived"):
        print("The user chose to export without approving every scene.")
    elif todo:
        print(f"Waiting for the user: scenes {', '.join(map(str, todo))}. Reply like: \"OK 1, 2, 4; change 3: shorter\"")
    else:
        print("Every scene is approved.")


def pick(spec, count):
    if spec.strip().lower() == "all":
        return list(range(1, count + 1))
    try:
        numbers = [int(x) for x in spec.replace(" ", "").split(",") if x]
    except ValueError:
        sys.exit(f"Scenes must be numbers like 1,2,4 or 'all', not '{spec}'")
    bad = [n for n in numbers if not 1 <= n <= count]
    if bad or not numbers:
        sys.exit(f"There is no scene {bad or spec}: the storyboard has {count}")
    return numbers


def cmd_approve(path, spec):
    data = load(path)
    for n in pick(spec, len(data["scenes"])):
        scene = data["scenes"][n - 1]
        scene["approved"] = fingerprint(scene)
        scene.pop("note", None)
    save(path, data)
    cmd_table(path)


def cmd_change(path, n, note):
    data = load(path)
    (n,) = pick(str(n), len(data["scenes"]))
    scene = data["scenes"][n - 1]
    scene["note"] = note.strip() or "change asked"
    scene.pop("approved", None)
    save(path, data)
    print(f"Scene {n}: change recorded. Make it, then show the table again.")


def cmd_waive(path):
    data = load(path)
    data["waived"] = True
    save(path, data)
    print("Recorded: the user asked to export without approving every scene.")


def cmd_check(path):
    if not os.path.exists(path):
        print(f"No storyboard saved ({path}): nothing to check.")
        return 0
    data = load(path)
    if data.get("waived"):
        print("OK: the user chose to export without approving every scene.")
        return 0
    bad = [(i, s, status(s)) for i, s in enumerate(data["scenes"], 1) if status(s) != "ok"]
    if not bad:
        print(f"OK: all {len(data['scenes'])} scenes are approved as they are now.")
        return 0
    print("FAIL: don't make the final export yet.")
    for i, s, st in bad:
        what = {"changed": "changed after the user's OK",
                "change": f"the user asked for a change: {cut(s.get('note'), 60)}",
                "waiting": "not approved yet"}[st]
        print(f"  scene {i} ({s['start']:.1f}–{s['end']:.1f} s): {what}")
    print("Show the table (storyboard.py table) and ask for these scenes. If the user says to export anyway, run waive.")
    return 1


def frames(video, scenes, folder):
    """One small picture per scene, taken from the middle of the scene in the draft video. Returns the file names."""
    if not shutil.which("ffmpeg"):
        sys.exit("ffmpeg is not installed, so the scene pictures can't be made (use --no-frames)")
    os.makedirs(folder, exist_ok=True)
    names = []
    for i, s in enumerate(scenes, 1):
        name = f"{i:02d}.jpg"
        out = os.path.join(folder, name)
        mid = s["start"] + (s["end"] - s["start"]) / 2
        r = subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{mid:.3f}", "-i", video, "-frames:v", "1",
                            "-vf", "scale=270:-2", "-q:v", "4", out], capture_output=True, text=True, encoding="utf-8")
        names.append(name if r.returncode == 0 and os.path.exists(out) else None)
    return names


def cmd_page(path, video, out, no_frames, lang="en"):
    data = load(path)
    scenes = data["scenes"]
    out = out or os.path.splitext(path)[0] + ".html"
    folder = os.path.splitext(out)[0] + "-frames"
    here = os.path.dirname(os.path.abspath(out))
    rel = lambda p: os.path.relpath(os.path.abspath(p), here).replace(os.sep, "/")
    if video and not os.path.exists(video):
        sys.exit(f"No draft video at {video}")
    names = frames(video, scenes, folder) if video and not no_frames else [None] * len(scenes)
    payload = {"title": data.get("title", "Storyboard"), "total": scenes[-1]["end"], "lang": lang,
               "video": rel(video) if video else None,
               "scenes": [{"start": s["start"], "end": s["end"], "say": s.get("say", ""), "show": s.get("show", ""),
                           "job": s.get("job", ""), "status": status(s), "fp": fingerprint(s),
                           "frame": f"{rel(folder)}/{n}" if n else None} for s, n in zip(scenes, names)]}
    with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "storyboard_page.html"), encoding="utf-8") as f:
        html = f.read()
    blob = json.dumps(payload, ensure_ascii=False).replace("</", "<\\/").replace("<!--", "<\\!--")
    with open(out, "w", encoding="utf-8") as f:
        f.write(html.replace("__DATA__", blob))
    print(f"Page: {os.path.abspath(out)}")
    print("Tell the user to open it in their browser (double-click it), mark each scene, press Copy my answer and paste it in the chat.")


def main():
    p = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    sub = p.add_subparsers(dest="cmd", required=True)
    for name in ("table", "waive", "check"):
        sub.add_parser(name).add_argument("file")
    a = sub.add_parser("approve")
    a.add_argument("file")
    a.add_argument("scenes")
    g = sub.add_parser("page")
    g.add_argument("file")
    g.add_argument("--video", help="the draft video (finished-video timeline), so scenes play and get a picture")
    g.add_argument("--out", help="where to write the page (default: next to the storyboard, .html)")
    g.add_argument("--no-frames", action="store_true", help="no scene pictures")
    g.add_argument("--lang", choices=("en", "es"), default="en",
                   help="the page's words: en (default) or es, for a user who writes in Spanish")
    c = sub.add_parser("change")
    c.add_argument("file")
    c.add_argument("scene")
    c.add_argument("note")
    args = p.parse_args()
    if args.cmd == "table":
        cmd_table(args.file)
    elif args.cmd == "approve":
        cmd_approve(args.file, args.scenes)
    elif args.cmd == "change":
        cmd_change(args.file, args.scene, args.note)
    elif args.cmd == "page":
        cmd_page(args.file, args.video, args.out, args.no_frames, args.lang)
    elif args.cmd == "waive":
        cmd_waive(args.file)
    else:
        sys.exit(cmd_check(args.file))


if __name__ == "__main__":
    main()
