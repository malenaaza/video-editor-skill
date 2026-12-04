"""Notes on stretches of a video: the user marks a range and says what to do there, and only that gets changed.

  python -I review.py import   <review.json> --text "<the user's lines>" [--storyboard storyboard.json]
  python -I review.py add      <review.json> <range> <kind> ["note"] [--storyboard storyboard.json]
  python -I review.py list     <review.json> [--all] [--captions captions.json] [--storyboard storyboard.json]
                                             [--moments moments-resolved.json]
  python -I review.py progress <review.json> m3            say you are on it
  python -I review.py done     <review.json> m3 "what you changed"      close it; the reply is for the user
  python -I review.py reply    <review.json> m3 "an answer or a question back"
  python -I review.py reopen   <review.json> m3
  python -I review.py touched  <review.json> <range> [<range> ...]      after editing: did you stay inside the marks?
  python -I review.py shift    <review.json> --after <seconds> --by <seconds>     after a cut, move the later marks

The file is build/review.json in the project folder. A mark is a range of the finished video, a kind and a note:
  change    something there should be different (the note says what)
  cut       remove that stretch
  keep      that stretch is right: leave it exactly as it is
  question  the user wants an answer, not an edit: reply with `reply`, then it is done
A range is `0:12-0:18` (or 12-18, `0:12 to 0:18`), a single moment `0:41` (it means that second), or `scene 3` with
--storyboard (that scene's times). A line the user writes can be `0:12-0:18 change: caption smaller`, `0:30-0:36 keep`,
`0:41 question: why the whoosh?`; the kind may also be written in Spanish (cambia, corta, deja, pregunta).

list shows each open mark with what is said, which storyboard scene and which planned graphics and sounds are there, and
lists the keep marks to leave alone. A change or cut that overlaps a keep is flagged: ask the user which one wins.
touched checks the ranges you actually edited: each must lie inside an open change or cut mark, and none may touch a keep.
After a `cut` removes seconds, run `shift` so later marks follow the video. Standard library only.
"""
import argparse
import json
import os
import re
import sys

sys.stdout.reconfigure(encoding="utf-8")

KINDS = ("change", "cut", "keep", "question")
ALIASES = {"cambia": "change", "cambiar": "change", "cambio": "change", "corta": "cut", "cortar": "cut", "quita": "cut",
           "deja": "keep", "dejar": "keep", "mantén": "keep", "manten": "keep", "mantener": "keep", "conserva": "keep",
           "pregunta": "question", "duda": "question"}
POINT = 1.0       # a single moment ("0:41") means that second


def stamp(seconds):
    seconds = max(0.0, seconds)
    return f"{int(seconds // 60)}:{seconds % 60:04.1f}"


def seconds_of(text):
    """'12', '12.5', '0:12', '1:02:03' -> seconds. Raises ValueError."""
    parts = text.strip().replace(",", ".").split(":")
    if not 1 <= len(parts) <= 3 or not all(re.fullmatch(r"\d+(\.\d+)?", p) for p in parts):
        raise ValueError(f"'{text}' is not a time (write 12, 0:12 or 1:02:03)")
    total = 0.0
    for p in parts:
        total = total * 60 + float(p)
    return total


def scenes_of(path):
    if not path:
        return None
    with open(path, encoding="utf-8") as f:
        return json.load(f)["scenes"]


def parse_range(text, scenes=None):
    """(start, end) in seconds. Raises ValueError with what to write instead."""
    text = text.strip()
    m = re.fullmatch(r"(?:scene|escena|s)\s*(\d+)", text, re.I)
    if m:
        if scenes is None:
            raise ValueError(f"'{text}' needs --storyboard (the file with the scenes' times)")
        n = int(m.group(1))
        if not 1 <= n <= len(scenes):
            raise ValueError(f"there is no scene {n}: the storyboard has {len(scenes)}")
        return float(scenes[n - 1]["start"]), float(scenes[n - 1]["end"])
    bits = re.split(r"\s*(?:-|–|—|\bto\b|\ba\b)\s*", text, maxsplit=1)
    if len(bits) == 2:
        a, b = seconds_of(bits[0]), seconds_of(bits[1])
        if b <= a:
            raise ValueError(f"'{text}' ends before it starts")
        return a, b
    a = seconds_of(text)
    return a, a + POINT


def parse_line(line, scenes=None):
    """(start, end, kind, note) for a line like '0:12-0:18 change: caption smaller'. Raises ValueError."""
    m = re.match(r"\s*(?P<range>(?:scene|escena|s)\s*\d+|[\d:.,]+(?:\s*(?:-|–|—|to|a)\s*[\d:.,]+)?)\s*(?P<rest>.*)$", line, re.I)
    if not m:
        raise ValueError(f"can't read a range at the start of: {line.strip()!r}")
    start, end = parse_range(m.group("range"), scenes)
    rest = m.group("rest").strip()
    first, note = re.match(r"([^\s:]*)\s*:?\s*(.*)$", rest).groups() if rest else ("", "")
    kind = ALIASES.get(first.lower(), first.lower())
    if kind not in KINDS:
        raise ValueError(f"'{first}' is not a kind in: {line.strip()!r}. Use one of {', '.join(KINDS)}")
    return start, end, kind, note.strip()


def load(path):
    if not os.path.exists(path):
        return {"marks": [], "next": 1}
    try:
        with open(path, encoding="utf-8") as f:
            data = json.load(f)
        data.setdefault("marks", [])
        data.setdefault("next", len(data["marks"]) + 1)
        return data
    except (OSError, json.JSONDecodeError) as e:
        sys.exit(f"Can't read {path}: {e}")


def save(path, data):
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=1, ensure_ascii=False)
        f.write("\n")
    os.replace(tmp, path)


def add(data, start, end, kind, note):
    if kind in ("change", "question") and not note:
        raise ValueError(f"a {kind} needs a note: what should change, or what is the question")
    mark = {"id": f"m{data['next']}", "start": round(start, 2), "end": round(end, 2), "kind": kind, "note": note,
            "status": "open", "reply": ""}
    data["next"] += 1
    data["marks"].append(mark)
    return mark


def find(data, mark_id):
    for m in data["marks"]:
        if m["id"] == mark_id:
            return m
    sys.exit(f"No mark {mark_id}. They are: {', '.join(m['id'] for m in data['marks']) or 'none yet'}")


def overlap(a0, a1, b0, b1):
    return a0 < b1 and b0 < a1


def conflicts(marks):
    """[(the change or cut, the keep it overlaps)] among open marks."""
    keeps = [m for m in marks if m["kind"] == "keep" and m["status"] != "done"]
    return [(m, k) for m in marks if m["kind"] in ("change", "cut") and m["status"] != "done"
            for k in keeps if overlap(m["start"], m["end"], k["start"], k["end"])]


def said(captions, start, end):
    if not captions:
        return ""
    words = [w[2] for c in captions for w in c["words"] if start <= w[0] < end]
    return " ".join(words)


def context(m, captions, scenes, moments):
    bits = []
    if scenes:
        hit = [f"scene {i} ({s.get('job') or 'no job'})" for i, s in enumerate(scenes, 1) if overlap(m["start"], m["end"], s["start"], s["end"])]
        if hit:
            bits.append(", ".join(hit))
    for x in moments or []:
        if overlap(m["start"], m["end"], x["start"], max(x["end"], x["start"] + 0.1)):
            bits.append(f"{x['kind']} \"{x['say']}\" at {stamp(x['start'])}")
    return bits


def show(data, args):
    captions = json.load(open(args.captions, encoding="utf-8")) if args.captions else None
    scenes = scenes_of(args.storyboard)
    moments = json.load(open(args.moments, encoding="utf-8"))["moments"] if args.moments else None
    marks = sorted(data["marks"], key=lambda m: m["start"])
    shown = [m for m in marks if args.all or m["status"] != "done"]
    if not shown:
        print("No open marks.")
        return
    open_ = [m for m in marks if m["status"] != "done"]
    counts = ", ".join(f"{sum(1 for m in open_ if m['kind'] == k)} {k}" for k in KINDS if any(m["kind"] == k for m in open_))
    print(f"{len(open_)} open ({counts})")
    for m in shown:
        print(f"\n{m['id']}  {m['kind']:<8} {stamp(m['start'])}-{stamp(m['end'])}  [{m['status']}]")
        if m["note"]:
            print(f"    note: {m['note']}")
        words = said(captions, m["start"], m["end"])
        if words:
            print(f"    says: \"{words}\"")
        for bit in context(m, captions, scenes, moments):
            print(f"    there: {bit}")
        if m["reply"]:
            print(f"    reply: {m['reply']}")
    keeps = [m for m in marks if m["kind"] == "keep" and m["status"] != "done"]
    if keeps:
        print("\nLeave exactly as they are: " + ", ".join(f"{stamp(k['start'])}-{stamp(k['end'])} ({k['id']})" for k in keeps))
    for m, k in conflicts(marks):
        print(f"CONFLICT: {m['id']} ({m['kind']} {stamp(m['start'])}-{stamp(m['end'])}) overlaps {k['id']} "
              f"(keep {stamp(k['start'])}-{stamp(k['end'])}): ask the user which one wins.")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    for name in ("import", "add", "list", "progress", "done", "reply", "reopen", "touched", "shift"):
        p = sub.add_parser(name)
        p.add_argument("file")
        p.add_argument("--storyboard")
        if name == "import":
            p.add_argument("--text", required=True)
        elif name == "add":
            p.add_argument("range")
            p.add_argument("kind")
            p.add_argument("note", nargs="?", default="")
        elif name == "list":
            p.add_argument("--all", action="store_true")
            p.add_argument("--captions")
            p.add_argument("--moments")
        elif name in ("progress", "reopen"):
            p.add_argument("id")
        elif name in ("done", "reply"):
            p.add_argument("id")
            p.add_argument("text", nargs="?", default="")
        elif name == "touched":
            p.add_argument("ranges", nargs="+")
        elif name == "shift":
            p.add_argument("--after", type=float, required=True)
            p.add_argument("--by", type=float, required=True)
    a = ap.parse_args()
    data = load(a.file)
    scenes = scenes_of(getattr(a, "storyboard", None)) if a.cmd in ("import", "add", "touched") else None
    try:
        if a.cmd == "import":
            lines = [l for l in a.text.splitlines() if l.strip()]
            added = [add(data, *parse_line(l, scenes)) for l in lines]
            save(a.file, data)
            for m in added:
                print(f"{m['id']}  {m['kind']:<8} {stamp(m['start'])}-{stamp(m['end'])}  {m['note']}")
            for m, k in conflicts(data["marks"]):
                print(f"CONFLICT: {m['id']} overlaps keep {k['id']}: ask the user which one wins.")
        elif a.cmd == "add":
            kind = ALIASES.get(a.kind.lower(), a.kind.lower())
            if kind not in KINDS:
                sys.exit(f"'{a.kind}' is not a kind: use one of {', '.join(KINDS)}")
            m = add(data, *parse_range(a.range, scenes), kind, a.note)
            save(a.file, data)
            print(f"{m['id']}  {m['kind']}  {stamp(m['start'])}-{stamp(m['end'])}  {m['note']}")
        elif a.cmd == "list":
            show(data, a)
        elif a.cmd in ("progress", "done", "reply", "reopen"):
            m = find(data, a.id)
            if a.cmd == "progress":
                m["status"] = "working"
            elif a.cmd == "reopen":
                m["status"], m["reply"] = "open", ""
            elif a.cmd == "reply":
                if not a.text:
                    sys.exit("reply needs the answer")
                m["reply"] = a.text
                if m["kind"] == "question":
                    m["status"] = "done"          # a question is answered, not edited
            else:
                if not a.text and m["kind"] != "keep":
                    sys.exit("done needs a line saying exactly what changed (the user reads it)")
                m["status"], m["reply"] = "done", a.text or m["reply"]
            save(a.file, data)
            print(f"{m['id']}: {m['status']}")
        elif a.cmd == "touched":
            marks = [m for m in data["marks"] if m["status"] != "done"]
            bad = []
            for text in a.ranges:
                s, e = parse_range(text, scenes)
                keeps = [k for k in marks if k["kind"] == "keep" and overlap(s, e, k["start"], k["end"])]
                asked = [m for m in marks if m["kind"] in ("change", "cut") and overlap(s, e, m["start"], m["end"])]
                if keeps:
                    bad.append(f"{stamp(s)}-{stamp(e)} touches a keep ({', '.join(k['id'] for k in keeps)}): put it back as it was")
                if not asked:
                    bad.append(f"{stamp(s)}-{stamp(e)} is not inside any open change or cut: nobody asked for it")
            if bad:
                print("FAIL: you changed more than was asked.")
                print("\n".join("  " + b for b in bad))
                sys.exit(1)
            print("OK: every edit is inside a change or cut mark and clear of the keeps.")
        elif a.cmd == "shift":
            moved = 0
            for m in data["marks"]:
                if m["start"] >= a.after:
                    m["start"], m["end"] = round(max(0.0, m["start"] + a.by), 2), round(max(0.0, m["end"] + a.by), 2)
                    moved += 1
            save(a.file, data)
            print(f"Moved {moved} mark(s) after {stamp(a.after)} by {a.by:+g} s, open and done, so they follow the video.")
    except ValueError as e:
        sys.exit(f"Not recorded: {e}")


if __name__ == "__main__":
    main()
