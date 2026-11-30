"""Remembers which slow render steps are already done, so a change to one thing doesn't redo everything.

  python -I stage.py check  <name> --out <file> [--inputs <file or folder> ...] [--params "<text>" ...]
  python -I stage.py save   <name> --out <file> [--inputs ...] [--params ...]
  python -I stage.py status
  python -I stage.py clear  <name> | all

A step is one slow thing that makes one file: the clean render, the retouch, one graphic, the letters behind the speaker.
Run `check` with everything the step is made from, before running it:
  - --inputs: the files it reads (the source, the plan, a props file, a font, the template's .tsx). A folder counts as all
    the files in it;
  - --params: the settings it is made with, as text (the encoder line, the levels, the brand colour), or a command line.
`check` prints HIT and exits 0 when the output exists, nothing it is made from has changed since, and the output itself is
as it was left: use the file, skip the step. It prints MISS and exits 1, saying why, otherwise: run the step, look at the
result, then run `save` with the same arguments, so the next `check` can say HIT.
Leave out an input or a setting and a change to it is not noticed: list everything the step reads.

Never use it for the final export (Rule 6): that is made again every time and checked with checkexport.py.

Files are compared by size, modification time and a sample of their content (start, middle and end), not by reading all of
them, so checking a 6 GB file takes milliseconds. A file touched without changing is a MISS (the step is redone, never
skipped wrongly). The record is `.stages.json` in the folder you run it from (the project's build folder), or --stamps.
"""
import argparse
import hashlib
import json
import os
import sys
import time

sys.stdout.reconfigure(encoding="utf-8")

VERSION = 1
SAMPLE = 1 << 20      # bytes read from the start, the middle and the end of a file


def file_print(path):
    st = os.stat(path)
    h = hashlib.sha256()
    h.update(f"{st.st_size}:{st.st_mtime_ns}".encode())
    with open(path, "rb") as f:
        for offset in sorted({0, max(0, st.st_size // 2 - SAMPLE // 2), max(0, st.st_size - SAMPLE)}):
            f.seek(offset)
            h.update(f.read(SAMPLE))
    return h.hexdigest()[:16]


def print_of(path):
    """A short fingerprint of a file, or of every file in a folder (by relative name). None if it isn't there."""
    if os.path.isfile(path):
        return file_print(path)
    if os.path.isdir(path):
        h = hashlib.sha256()
        for root, dirs, files in os.walk(path):
            dirs.sort()
            for name in sorted(files):
                full = os.path.join(root, name)
                h.update(os.path.relpath(full, path).replace(os.sep, "/").encode())
                h.update(file_print(full).encode())
        return h.hexdigest()[:16]
    return None


def current(args):
    inputs = {}
    for p in args.inputs or []:
        fp = print_of(p)
        if fp is None:
            sys.exit(f"Input not found: {p}")
        inputs[os.path.normpath(p).replace(os.sep, "/")] = fp
    params = list(args.params or [])
    key = hashlib.sha256(json.dumps([VERSION, params, sorted(inputs.items())]).encode("utf-8")).hexdigest()[:20]
    return {"key": key, "inputs": inputs, "params": params}


def load(path):
    if not os.path.exists(path):
        return {}
    try:
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, json.JSONDecodeError):
        return {}      # a damaged record is the same as none: everything is redone


def store(path, data):
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=1, ensure_ascii=False)
        f.write("\n")
    os.replace(tmp, path)


def why(old, now, out):
    if old is None:
        return "never made before"
    if not os.path.exists(out):
        return "the output file is gone"
    if old.get("output") != print_of(out):
        return "the output file was changed after it was made"
    changed = [n for n in now["inputs"] if old["inputs"].get(n) != now["inputs"][n]]
    changed += [f"{n} (no longer used)" for n in old["inputs"] if n not in now["inputs"]]
    if changed:
        return "changed: " + ", ".join(changed)
    if old["params"] != now["params"]:
        diff = [p for p in now["params"] if p not in old["params"]] or ["a setting was removed or reordered"]
        return "settings changed: " + "; ".join(diff)
    return None


def main():
    p = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    sub = p.add_subparsers(dest="cmd", required=True)
    for name in ("check", "save"):
        s = sub.add_parser(name)
        s.add_argument("name")
        s.add_argument("--out", required=True)
        s.add_argument("--inputs", nargs="*")
        s.add_argument("--params", nargs="*")
        s.add_argument("--stamps", default=".stages.json")
    s = sub.add_parser("status")
    s.add_argument("--stamps", default=".stages.json")
    s = sub.add_parser("clear")
    s.add_argument("name")
    s.add_argument("--stamps", default=".stages.json")
    a = p.parse_args()
    data = load(a.stamps)

    if a.cmd == "check":
        reason = why(data.get(a.name), current(a), a.out)
        if reason is None:
            print(f"HIT {a.name}: {a.out} is up to date, skip this step.")
            return
        print(f"MISS {a.name}: {reason}. Make it, look at it, then run save.")
        sys.exit(1)
    if a.cmd == "save":
        if not os.path.exists(a.out):
            sys.exit(f"Not saved: {a.out} does not exist. Run save only after the step worked.")
        now = current(a)
        now.update(output=print_of(a.out), file=a.out, at=time.strftime("%Y-%m-%d %H:%M"))
        data[a.name] = now
        store(a.stamps, data)
        print(f"Saved {a.name}: {a.out}")
    elif a.cmd == "status":
        if not data:
            print("No steps recorded.")
        for name, rec in sorted(data.items()):
            state = "ok" if os.path.exists(rec["file"]) and rec.get("output") == print_of(rec["file"]) else "output changed or gone"
            print(f"{name}: {rec['file']} ({rec['at']}, {len(rec['inputs'])} inputs, {state})")
    else:
        if a.name == "all":
            data = {}
        elif a.name in data:
            del data[a.name]
        else:
            sys.exit(f"No step called {a.name}")
        store(a.stamps, data)
        print(f"Forgot {a.name}: the next check says MISS. The files are untouched.")


if __name__ == "__main__":
    main()
