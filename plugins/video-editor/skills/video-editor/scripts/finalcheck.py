"""One check for a finished export: runs checkexport.py and hookcheck.py together, says what to fix, and keeps count.

  python -I finalcheck.py <export.mp4> [--captions captions.json] [--sfx-mix sfx-mix.txt] [--title-at <s>]
                          [--expect cut-transcript.json --heard export-transcript.json] [--max-rounds 3] [--fresh]

It prints every FAIL and WARN from both checks, each with what to do about it, and the words of the first 3 seconds.
Without --captions the opening check is left out (it needs the captions' times) and the result says so.

The loop it keeps: check, fix what it names, export again, check again. Each run is a round, recorded next to the export
(<export>-rounds.json). A new export gets a new name (video-v2.mp4, video-v3.mp4: nothing is overwritten), so the
versions of one video share one record.
  exit 0  PASS: nothing failed (warnings are told to the user in one line). The record starts again for the next export.
  exit 1  FAIL: fix the failures, export again, run this again.
  exit 2  STUCK: the same failures came back in the last --max-rounds rounds (3 by default). Stop. Don't try a fourth time
          on your own: tell the user in their language what fails, what was tried, and ask.
--fresh forgets the record first (a different video under the same name). Needs numpy and FFmpeg (the speech Python has it).
Writes <export>-final-check.txt.
"""
import argparse
import json
import os
import re
import subprocess
import sys
import time

sys.stdout.reconfigure(encoding="utf-8")

HERE = os.path.dirname(os.path.abspath(__file__))

# what to do about each finding: (a pattern in its text, the fix)
HINTS = [
    (r"black picture", "A piece of picture is missing, or a join is wrong. Look at plan.json for an empty or dropped piece, "
                       "render again from it, and look at frames around the time named."),
    (r"single-frame flash", "A cut left one stray frame. Run cutedges.py on the plan and render from its fixed plan; keep "
                            "every cut on whole frames (Rule 10)."),
    (r"picture .* but sound", "Picture and sound end at different times. Join them again without -shortest and check both "
                              "have the same duration and frame count (Rule 10, Muxing)."),
    (r"no sound at all", "The export has no audio. Join the voice to the picture again."),
    (r"first word .* is clipped", "The first word starts too soon. Keep a few frames before it (start the cut earlier), or "
                                  "run cutedges.py again."),
    (r"first frame is black", "The first frame is black or blank. Start on a real picture: trim the lead-in or fix the "
                              "first piece."),
    (r"before the first word", "Start on the word: trim the quiet lead-in so the first word comes in under half a second."),
    (r"sound effect .* first word", "Move that effect off the first word in the sound mix, so the word is heard clean."),
    (r"nothing written on screen", "Put a caption or the title on screen by 1.5 s (people watch the start with the sound off)."),
    (r"digital silence", "Leave a little room tone in the pauses instead of muting them."),
    (r"colour tags missing", "End the picture chain with the setparams filter named above, then export again (Rule 6)."),
    (r"not heard in the export", "A word was clipped at a cut. Run cutedges.py on the plan and render again from its fixed plan."),
]


def hint(message):
    for pattern, fix in HINTS:
        if re.search(pattern, message):
            return fix
    return "See Rule 10 in SKILL.md for this one."


def kind(message):
    """The finding without its numbers and times, so 'the same failure' can be recognised in the next round."""
    return re.sub(r"[\d:.]+", "#", message)[:70]


def run(script, args):
    r = subprocess.run([sys.executable, "-I", os.path.join(HERE, script), *args], capture_output=True, text=True,
                       encoding="utf-8")
    fails = [l[6:] for l in r.stdout.splitlines() if l.startswith("FAIL: ")]
    warns = [l[6:] for l in r.stdout.splitlines() if l.startswith("WARN: ")]
    opening = next((l for l in r.stdout.splitlines() if l.startswith("The first 3 seconds say")), "")
    if r.returncode not in (0, 1) or (r.returncode and not fails):
        fails.append(f"{script} could not run: {(r.stderr or r.stdout).strip().splitlines()[-1] if (r.stderr or r.stdout).strip() else 'no output'}")
    return fails, warns, opening


def record_path(export):
    """Where the rounds are kept: the same file for video.mp4, video-v2.mp4 and video-v3.mp4."""
    return re.sub(r"-v\d+$", "", os.path.splitext(export)[0]) + "-rounds.json"


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("export")
    ap.add_argument("--captions")
    ap.add_argument("--sfx-mix")
    ap.add_argument("--title-at")
    ap.add_argument("--expect")
    ap.add_argument("--heard")
    ap.add_argument("--max-rounds", type=int, default=3)
    ap.add_argument("--fresh", action="store_true")
    a = ap.parse_args()
    if not os.path.exists(a.export):
        sys.exit(f"Not found: {a.export}")

    export_args = [a.export] + (["--expect", a.expect, "--heard", a.heard] if a.expect and a.heard else [])
    fails, warns, _ = run("checkexport.py", export_args)
    opening = ""
    if a.captions:
        hook_args = [a.export, "--captions", a.captions] + (["--sfx-mix", a.sfx_mix] if a.sfx_mix else []) + \
                    (["--title-at", a.title_at] if a.title_at else [])
        f2, w2, opening = run("hookcheck.py", hook_args)
        fails += f2
        warns += w2

    log_path = record_path(a.export)
    rounds = []
    if not a.fresh and os.path.exists(log_path):
        try:
            with open(log_path, encoding="utf-8") as f:
                rounds = json.load(f)
        except (OSError, json.JSONDecodeError):
            rounds = []
    kinds = sorted({kind(x) for x in fails})
    rounds.append({"at": time.strftime("%Y-%m-%d %H:%M"), "fails": kinds})
    n = len(rounds)
    same = 0                                  # how many rounds in a row, this one included, failed in the same ways
    for r in reversed(rounds):
        if r["fails"] != kinds:
            break
        same += 1
    stuck = bool(fails) and same >= a.max_rounds

    lines = [f"Final check of {os.path.basename(a.export)} (round {n})"]
    for x in fails:
        lines += [f"FAIL: {x}", f"   Fix: {hint(x)}"]
    for x in warns:
        lines += [f"WARN: {x}", f"   Fix: {hint(x)}"]
    if opening:
        lines.append(opening)
        lines.append("Is that the promise or the question, said within the first second, not a greeting? Ask the user.")
    if not a.captions:
        lines.append("The opening was not checked: give --captions captions.json to check it.")
    if not fails:
        verdict, code = "PASS" + (": tell the user the warnings in one line" if warns else ""), 0
        rounds = []
    elif stuck:
        verdict, code = (f"STUCK: the same {'failure' if len(kinds) == 1 else 'failures'} came back {same} times. "
                         "Stop. Tell the user what fails and what was tried, and ask what to do"), 2
    else:
        left = a.max_rounds - same
        verdict, code = (f"FAIL: fix the failures above, export again, run this again ({left} more "
                         f"{'try' if left == 1 else 'tries'} before you must ask the user)"), 1
    lines.append("Result: " + verdict)
    report = "\n".join(lines)
    print(report)
    with open(os.path.splitext(a.export)[0] + "-final-check.txt", "w", encoding="utf-8") as f:
        f.write(report + "\n")
    with open(log_path, "w", encoding="utf-8") as f:
        json.dump(rounds, f, indent=1)
        f.write("\n")
    sys.exit(code)


if __name__ == "__main__":
    main()
