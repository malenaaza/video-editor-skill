"""Opens the video on its result, rewinds fast to the beginning, and then plays it: "result first, then rewind".

  python -I rewind.py clean.mp4 --result 41.5 [--voice voice-leveled.wav] [--transcript cut-voice.json]
  python -I rewind.py clean.mp4 --say "y este es el resultado" ...
  options: --hold 1.0, --back 0.9, --sound mute|keep|none, --look tape|clean, --captions captions.json,
           --out clean-rw.mp4, --encoder "<in-between encoder from my-setup.md>"

Run it once the cut is final (after drops.py, if used) and before the draft, the retouch and the captions, on the clean
edit without text: from then on use the files it writes. --result is the second of the clean edit where the result is
on screen and holds still; --say finds it in captions.json. The opening shows --hold seconds from there, then goes back
over the whole video to its first frame in --back seconds, slower at both ends, so it lands exactly where the video starts.
The rewind looks like an old tape (a rewind sign, colours sliding apart, a torn band rolling up, a little noise), because
on a talking head, who hardly moves, a plain one isn't noticed. --look clean leaves all that out.

It writes:
  clean-rw.mp4            the video with the opening in front, and its sound
  voice-leveled-rw.wav    with --voice: the voice, moved by the length of the opening (16-bit)
  cut-voice-rw.json       with --transcript: the same word times, moved, for captions.py --on-cut
  rewind.json             the length added in front ("shift"): add it to any time you had noted

Sound of the opening: the result is silent and the rewind is the video's own sound, backwards and fast, quite low
(mute, the default); --sound keep also plays what is said over the result, when it makes sense alone; --sound none leaves
the opening silent, for music. Needs only Python and FFmpeg.
"""
import argparse
import json
import os
import shlex
import subprocess
import sys
from fractions import Fraction
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

sys.stdout.reconfigure(encoding="utf-8")

EASE = 0.6            # how much slower the rewind is at its two ends (0: the same speed all the way)
BLEND = 3             # pictures blended into each frame of the rewind, for the blur of speed
CHIRP = 4             # how many times faster the backwards sound plays


def probe(path):
    if not os.path.isfile(path):
        sys.exit(f"Not found: {path}")
    r = subprocess.run(["ffprobe", "-v", "error", "-count_packets", "-show_entries",
                        "stream=codec_type,width,height,r_frame_rate,nb_read_packets,sample_rate,channels:format=duration", "-of", "json",
                        str(path)], capture_output=True, text=True)
    if r.returncode:
        sys.exit(f"Can't read {path}: {r.stderr.strip()}")
    info = json.loads(r.stdout)
    video = next((s for s in info["streams"] if s["codec_type"] == "video"), None)
    sound = next((s for s in info["streams"] if s["codec_type"] == "audio"), None)
    return video, sound, float(info["format"].get("duration", 0))


def filter_option():
    first = subprocess.run(["ffmpeg", "-version"], capture_output=True, text=True).stdout.split()
    number = first[2].lstrip("nN").split(".")[0] if len(first) > 2 else ""
    return "-filter_complex_script" if number.isdigit() and int(number) < 7 else "-/filter_complex"


def plan(result, hold, back, fps, total):
    """Frames: (first of the result, length of the result, length of the rewind, pictures blended per frame)."""
    f0, held, n = round(result * fps), max(1, round(hold * fps)), max(2, round(back * fps))
    if f0 >= total:
        sys.exit(f"The result is at {result:.2f} s, after the video ends ({total / float(fps):.2f} s).")
    if f0 + held > total:
        held = total - f0
        print(f"WARN only {held / float(fps):.2f} s of video are left after the result, so it shows for that long.")
    span = f0 + held
    if span < 2 * (1 + EASE) * n:
        sys.exit(f"The result is only {span / float(fps):.1f} s into the video: too close to the start for a rewind of {back:g} s.")
    blend = max(b for b in range(1, BLEND + 1) if b == 1 or span >= (1 + EASE) * n * b)
    return f0, held, n, blend


def rewind_sign(width, height, path):
    """Two white triangles pointing left with a soft dark edge, as a picture FFmpeg reads (PAM), so no Pillow is needed."""
    size = round(min(width, height) * 0.16)
    w, h, edge = size * 2, round(size * 1.2), max(2, size // 22)
    tri = round(size * 0.8)

    def inside(x, y, grow):
        for left in (edge * 2, edge * 2 + tri):
            dx = x - left
            if -grow <= dx <= tri + grow and abs(y - h / 2) <= (dx / tri) * size / 2 + grow:
                return True
        return False

    data = bytearray()
    for y in range(h):
        for x in range(w):
            data += bytes((255, 255, 255, 235)) if inside(x, y, 0) else bytes((0, 0, 0, 110)) if inside(x, y, edge) else bytes(4)
    Path(path).write_bytes(f"P7\nWIDTH {w}\nHEIGHT {h}\nDEPTH 4\nMAXVAL 255\nTUPLTYPE RGB_ALPHA\nENDHDR\n".encode() + data)


def tape_look(fps, n):
    """[tape0] -> [rew]: colours sliding apart, two torn bands rolling up, noise and the sign (input 1)."""
    # each band is the strip of picture it passes over, moved sideways: the crop and the overlay follow the same curve
    at = lambda whole, own, speed, start: f"trunc(({whole}-{own})*(1-mod(t*{speed}+{start},1))/2)*2"
    band = lambda part, speed, start, light, move, base, strip, out: [
        f"[{strip}]crop=w=iw:h=trunc(ih/{part})*2:x=0:y='{at('ih', 'oh', speed, start)}',eq=brightness={light}[{strip}b]",
        f"[{base}][{strip}b]overlay=x={move}:y='{at('H', 'h', speed, start)}'[{out}]"]
    return ["[tape0]chromashift=cbh=-8:crh=8,noise=alls=14:allf=t,eq=contrast=1.08:saturation=0.8,split=3[t1][t2][t3]",
            *band(22, 2.2, 0.1, 0.08, "W*0.05", "t1", "t2", "t4"), *band(70, 3.1, 0.6, 0.2, "-W*0.07", "t4", "t3", "t5"),
            f"[1:v]format=rgba,loop=loop=-1:size=1,setpts=N/({fps})/TB,trim=end_frame={n}[sign]",
            f"[t5][sign]overlay=x=(W-w)/2:y=H*0.17:enable='lt(mod(t,0.4),0.3)',format=yuv420p,trim=end_frame={n}[rew]"]


def picture_filter(f0, held, n, blend, fps, tape):
    span, count = f0 + held, n * blend
    # frame k is kept when this curve passes a whole number there: more frames near both ends, so it starts and lands slower
    curve = lambda k: f"floor({count}*({k}/{span}+{EASE}*sin(2*PI*{k}/{span})/(2*PI))+0.000001)"
    pick = f"select='lt(n,{span})*gt({curve('(n+1)')},{curve('n')})'"
    mix = f",tmix=frames={blend},select='eq(mod(n,{blend}),{blend - 1})'" if blend > 1 else ""
    return ["[0:v]split=3[p1][p2][p3]",
            f"[p1]trim=start_frame={f0}:end_frame={span},setpts=N/({fps})/TB[res]",
            f"[p2]{pick}{mix},reverse,setpts=N/({fps})/TB[{'tape0' if tape else 'rew'}]", *(tape_look(fps, n) if tape else []),
            f"[p3]setpts=N/({fps})/TB[all]",
            "[res][rew][all]concat=n=3:v=1:a=0[v]"]


def sound_filter(source, f0, held, n, fps, mode, out="a"):
    """The same opening for a sound: as long as the picture's, to the sample."""
    h, b, r0 = float(held / fps), float(n / fps), float(f0 / fps)
    end = r0 + h
    fit = lambda d: f"apad,atrim=end={d:.6f},asetpts=PTS-STARTPTS"
    res = f"atrim={r0:.6f}:{end:.6f},asetpts=PTS-STARTPTS," + (f"afade=t=in:d=0.02,afade=t=out:st={max(0, h - 0.05):.4f}:d=0.05"
                                                             if mode == "keep" else "volume=0")
    rew = (f"atrim={max(0, end - b * CHIRP):.6f}:{end:.6f},asetpts=PTS-STARTPTS,areverse,asetrate={48000 * CHIRP},aresample=48000,"
           f"volume={0.3 if mode != 'none' else 0},afade=t=in:d=0.05,afade=t=out:st={b - 0.12:.4f}:d=0.12")
    return [f"[{source}]aresample=48000,asplit=3[{out}1][{out}2][{out}3]", f"[{out}1]{res},{fit(h)}[{out}r]",
            f"[{out}2]{rew},{fit(b)}[{out}w]", f"[{out}3]anull[{out}m]", f"[{out}r][{out}w][{out}m]concat=n=3:v=0:a=1[{out}]"]


def moved(data, shift):
    """A transcript with every time moved."""
    if isinstance(data, dict):
        return {k: round(v + shift, 3) if k in ("start", "end") and isinstance(v, (int, float)) else moved(v, shift)
                for k, v in data.items()}
    return [moved(v, shift) for v in data] if isinstance(data, list) else data


def beside(path, suffix=None):
    p = Path(path)
    return str(p.with_name(p.stem + "-rw" + (suffix or p.suffix)))


def render(inputs, lines, maps, out):
    script = Path(out).with_suffix(".filter.txt")
    script.write_text(";\n".join(lines) + "\n", "utf-8")
    cmd = ["ffmpeg", "-v", "error", "-y"]
    for i in inputs:
        cmd += ["-i", str(i)]
    r = subprocess.run(cmd + [filter_option(), str(script)] + maps + [str(out)])
    if r.returncode:
        sys.exit(f"FFmpeg could not write {out}; the filter is in {script}.")
    script.unlink()


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("video", help="the clean edit, cut and without text")
    ap.add_argument("--result", type=float, help="seconds of the clean edit where the result shows")
    ap.add_argument("--say", help="or the phrase said there, looked up in captions.json")
    ap.add_argument("--captions", default="captions.json")
    ap.add_argument("--hold", type=float, default=1.0, help="seconds the result shows before the rewind")
    ap.add_argument("--back", type=float, default=0.9, help="seconds the rewind takes")
    ap.add_argument("--sound", choices=["mute", "keep", "none"], default="mute")
    ap.add_argument("--look", choices=["tape", "clean"], default="tape", help="tape: like an old video tape; clean: plain")
    ap.add_argument("--voice", help="the separate voice track, to move with the picture")
    ap.add_argument("--transcript", help="the transcript of the cut voice, to move with the picture")
    ap.add_argument("--encoder", default="-c:v libx264 -crf 14 -preset medium -pix_fmt yuv420p")
    ap.add_argument("--out")
    a = ap.parse_args()
    if (a.result is None) == (a.say is None):
        sys.exit("Give --result <seconds> or --say <phrase>.")
    if a.hold <= 0 or a.back <= 0 or (a.result is not None and a.result < 0):
        sys.exit("--hold and --back must be more than 0, and --result can't be negative.")
    if a.say:
        from behindtext import times_from_captions
        a.result = times_from_captions(a.captions, a.say, None, "the result")[0]
    video, sound, video_length = probe(a.video)
    if video is None:
        sys.exit(f"{a.video} has no picture.")
    if os.path.exists("rewind.json") and json.load(open("rewind.json", encoding="utf-8")).get("out") == os.path.basename(a.video):
        sys.exit(f"{a.video} already opens with a rewind: run this on the clean edit from before it.")
    fps = Fraction(video["r_frame_rate"])
    f0, held, n, blend = plan(a.result, a.hold, a.back, fps, int(video["nb_read_packets"]))
    shift = float((held + n) / fps)
    out = a.out or beside(a.video)
    if os.path.abspath(out) == os.path.abspath(a.video):
        sys.exit("--out can't be the video itself.")

    if a.voice:
        length = probe(a.voice)[2]
        if abs(length - video_length) > 0.25:
            sys.exit(f"{a.voice} lasts {length:.2f} s and {a.video} {video_length:.2f} s: give the voice of this same cut.")

    tape = a.look == "tape"
    sign = Path(out).with_suffix(".sign.pam")
    if tape:
        rewind_sign(int(video["width"]), int(video["height"]), sign)
    maps, lines = ["-map", "[v]"], picture_filter(f0, held, n, blend, fps, tape)
    if sound:
        lines += sound_filter("0:a", f0, held, n, fps, a.sound)
        maps += ["-map", "[a]"] + (["-c:a", "pcm_s16le"] if out.lower().endswith((".mov", ".mkv")) else ["-c:a", "aac", "-b:a", "320k"])
    try:
        render([a.video] + ([sign] if tape else []), lines, maps + shlex.split(a.encoder), out)
    finally:
        sign.unlink(missing_ok=True)
    print(f"Wrote {out}: the result ({held / float(fps):.2f} s), the rewind ({n / float(fps):.2f} s), then the whole video.")
    if a.voice:
        lines = sound_filter("0:a", f0, held, n, fps, a.sound)
        render([a.voice], lines, ["-map", "[a]", "-c:a", "pcm_s16le"], beside(a.voice, ".wav"))
        print(f"Wrote {beside(a.voice, '.wav')}.")
    if a.transcript:
        data = json.load(open(a.transcript, encoding="utf-8"))
        json.dump(moved(data, shift), open(beside(a.transcript), "w", encoding="utf-8"), ensure_ascii=False)
        print(f"Wrote {beside(a.transcript)}: make the captions from it (captions.py --on-cut).")
    json.dump({"out": os.path.basename(out), "shift": round(shift, 4), "result": round(float(f0 / fps), 3)},
              open("rewind.json", "w", encoding="utf-8"))
    print(f"Everything after the opening is now {shift:.3f} s later: titles, product tags, emojis, zooms and sound effects too.")
    if shift > 2.5:
        print("WARN the first word comes after more than 2.5 s: use a shorter --hold or --back, or --sound keep.")


if __name__ == "__main__":
    main()
