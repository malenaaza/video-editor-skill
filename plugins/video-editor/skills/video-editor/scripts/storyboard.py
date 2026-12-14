"""The storyboard: the plan the user approves scene by scene before the final export.

  python -I storyboard.py table   <storyboard.json>                 the plan as a table, with each scene's status
  python -I storyboard.py approve <storyboard.json> 1,2,4 | all     record the user's OK for those scenes
  python -I storyboard.py change  <storyboard.json> 3 "shorter"     record a change the user asked for (clears the OK)
  python -I storyboard.py waive   <storyboard.json>                 the user said "export it, I trust you"
  python -I storyboard.py check   <storyboard.json>                 before the FINAL export: exit 1 unless every scene is OK
  python -I storyboard.py page    <storyboard.json> --video draft.mp4   a page to open in the browser: the draft playing,
                                                                    a picture per scene, 👍 or ✎ Change on each
  python -I storyboard.py page    <storyboard.json> --video draft.mp4 --serve
                                                                    the same page with a "Send to Claude" button: opens it,
                                                                    waits for the answer, prints and saves it, and ends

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
import mimetypes
import os
import re
import shutil
import subprocess
import sys
import threading
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import quote, unquote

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


def serve(page, files, answer, port, open_browser):
    """Show the page on this computer only, wait for one answer, save it and stop.

    Only the page, its draft video and its scene pictures can be read, only by this computer (127.0.0.1), and an answer
    is only accepted from the page itself (its Origin), so another web page open in the browser can't send one."""
    files = [os.path.abspath(f) for f in [page, *files]]
    root = os.path.commonpath([os.path.dirname(f) for f in files])
    served = {"/" + os.path.relpath(f, root).replace(os.sep, "/"): f for f in files}
    start = "/" + os.path.relpath(files[0], root).replace(os.sep, "/")

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *args):
            pass

        def reply(self, code, body=b"", ctype="text/plain", extra=()):
            self.send_response(code)
            for k, v in (("Content-Type", ctype), ("Content-Length", str(len(body))), ("Cache-Control", "no-store"), *extra):
                self.send_header(k, v)
            self.end_headers()
            self.wfile.write(body)

        def host(self):
            return f"127.0.0.1:{self.server.server_address[1]}"

        def do_GET(self):
            f = served.get(unquote(self.path.split("?")[0]))
            if self.headers.get("Host") != self.host() or not f:
                return self.reply(404)
            ctype = "text/html; charset=utf-8" if f.endswith(".html") else mimetypes.guess_type(f)[0] or "application/octet-stream"
            size = os.path.getsize(f)
            asked = re.match(r"bytes=(\d+)-(\d*)$", self.headers.get("Range", ""))   # the player asks for pieces to seek
            a, z = (int(asked[1]), min(int(asked[2] or size - 1), size - 1)) if asked else (0, size - 1)
            if a > z:
                return self.reply(416, extra=[("Content-Range", f"bytes */{size}")])
            with open(f, "rb") as data:
                data.seek(a)
                body = data.read(z - a + 1)
            if asked:
                return self.reply(206, body, ctype, [("Content-Range", f"bytes {a}-{z}/{size}")])
            self.reply(200, body, ctype, [("Accept-Ranges", "bytes")])

        def do_POST(self):
            n = int(self.headers.get("Content-Length") or 0)
            if (self.path.rsplit("/", 1)[-1] != "answer" or self.headers.get("Host") != self.host()
                    or self.headers.get("Origin") != "http://" + self.host() or not 0 < n <= 20000):
                return self.reply(403)
            text = self.rfile.read(n).decode("utf-8", "replace").strip()
            with open(answer, "w", encoding="utf-8") as f:
                f.write(text + "\n")
            self.reply(200, b"ok")
            print(f"Answer from the page (also in {answer}):\n{text}", flush=True)
            threading.Thread(target=self.server.shutdown).start()

    if os.path.exists(answer):
        os.remove(answer)                       # an old answer must never pass for this round's
    try:
        server = ThreadingHTTPServer(("127.0.0.1", port), Handler)   # the same port keeps the marks between rounds
    except OSError:
        server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    url = f"http://127.0.0.1:{server.server_address[1]}{quote(start)}"
    print(f"Page: {url}\nWaiting for the user to press Send to Claude.", flush=True)
    if open_browser:
        webbrowser.open(url)
    try:
        server.serve_forever()
    finally:
        server.server_close()


def cmd_page(path, video, out, no_frames, lang="en", send=False, port=8765, open_browser=True):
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
    if send:
        media = ([video] if video else []) + [os.path.join(folder, n) for n in names if n]
        serve(out, media, os.path.splitext(path)[0] + "-answer.txt", port, open_browser)
        return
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
    g.add_argument("--serve", action="store_true",
                   help="open the page with a Send to Claude button and wait for the answer (run it in the background)")
    g.add_argument("--port", type=int, default=8765, help="port for --serve on this computer (default 8765)")
    g.add_argument("--no-open", action="store_true", help="with --serve: don't open the browser")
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
        cmd_page(args.file, args.video, args.out, args.no_frames, args.lang, args.serve, args.port, not args.no_open)
    elif args.cmd == "waive":
        cmd_waive(args.file)
    else:
        sys.exit(cmd_check(args.file))


if __name__ == "__main__":
    main()
