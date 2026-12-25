"""Tests the skill's scripts on a small generated clip. No real footage or Whisper needed.

Run: python tests/test_skill.py
Needs Python 3.10+, FFmpeg, ffprobe and numpy. The colour key test also needs OpenCV and is
skipped without it. The face-tracking scripts (masks, mouth check) and the Whisper scripts
are only compiled here, not run.
"""
import json
from fractions import Fraction
import os
import py_compile
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
import wave
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
ROOT = REPO / "plugins" / "video-editor" / "skills" / "video-editor"
SCRIPTS = ROOT / "scripts"
PHOTO = ROOT.parent / "photo-reels"                         # the sister skill: Reels from photos
PHOTO_SCRIPTS = PHOTO / "scripts"
FPS = 30

WORDS = [(" Hola", 0.5, 1.0), (" amigas,", 1.0, 1.5),      # first take, removed in cuts.json
         (" Hola", 2.5, 3.0), (" amigos.", 3.0, 3.5),
         (" Hoy", 4.2, 4.5), (" glo", 4.5, 4.7), (" serum", 4.7, 5.0),
         (" es", 7.0, 7.3), (" genial.", 7.3, 8.0)]
TONES = [(0.5, 1.5), (2.5, 3.5), (4.2, 5.0), (7.0, 8.0)]


def run(cmd, cwd=None):
    r = subprocess.run([str(c) for c in cmd], cwd=cwd, capture_output=True, text=True)
    if r.returncode:
        raise AssertionError(f"{' '.join(str(c) for c in cmd)}\n{r.stdout}\n{r.stderr}")
    return r.stdout + r.stderr


def script(name, *args, cwd):
    home = SCRIPTS if (SCRIPTS / name).exists() else PHOTO_SCRIPTS
    return run([sys.executable, "-I", home / name, *args], cwd=cwd)


def filter_flag():
    version = re.search(r"ffmpeg version n?(\d+)", run(["ffmpeg", "-version"]))
    return "-/filter_complex" if version and int(version.group(1)) >= 7 else "-filter_complex_script"


def probe_audio(path):
    """(channels, sample rate, duration) of an audio file."""
    out = run(["ffprobe", "-v", "error", "-show_entries", "stream=channels,sample_rate:format=duration", "-of", "json",
               path])
    info = json.loads(out)
    s = info["streams"][0]
    return int(s["channels"]), int(s["sample_rate"]), float(info["format"]["duration"])


def probe(path, cwd):
    out = run(["ffprobe", "-v", "error", "-count_frames", "-show_entries",
               "stream=codec_type,nb_read_frames,duration", "-of", "json", path], cwd=cwd)
    streams = {s["codec_type"]: s for s in json.loads(out)["streams"]}
    return int(streams["video"]["nb_read_frames"]), float(streams["video"]["duration"]), float(streams["audio"]["duration"])


class SkillTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.dir = Path(tempfile.mkdtemp(prefix="video-editor-test-"))
        gate = "+".join(f"between(t,{a},{b})" for a, b in TONES)
        run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", f"testsrc2=s=540x960:r={FPS}:d=12",
             "-f", "lavfi", "-i", f"aevalsrc='0.3*sin(2*PI*220*t)*({gate})+0.0003*random(0)':s=48000:d=12",
             "-c:v", "libx264", "-preset", "ultrafast", "-c:a", "aac", "src.mp4"], cwd=cls.dir)
        words = [{"word": w, "start": s, "end": e} for w, s, e in WORDS]
        (cls.dir / "tr.json").write_text(json.dumps({"language": "es", "segments": [{"words": words}]}), "utf-8")
        (cls.dir / "cuts.json").write_text(json.dumps({"remove": [[0.3, 1.9, "first take"]]}), "utf-8")

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.dir, ignore_errors=True)

    def build(self, *extra, out="plan.json"):
        text = script("cutplan.py", "build", "src.mp4", "tr.json", "--cuts", "cuts.json", "--out", out, *extra, cwd=self.dir)
        return json.loads((self.dir / out).read_text("utf-8")), text

    def test_01_every_script_compiles(self):
        for path in SCRIPTS.rglob("*.py"):
            py_compile.compile(str(path), doraise=True)

    def test_02_plan_removes_pauses_and_listed_cuts(self):
        plan, _ = self.build()
        frames = plan["frames"]
        self.assertEqual(len(frames), 3)
        self.assertGreaterEqual(frames[0][0] / FPS, 1.9, "the removed first take is still in the cut")
        # every kept word is inside a kept piece, with the lead-in the skill asks for
        for _, s, e in WORDS[2:]:
            self.assertTrue(any(f0 / FPS <= s + 0.01 and e - 0.01 <= f1 / FPS for f0, f1 in frames), (s, e))
        # 0.5 s is kept after the last word, and nothing after that
        self.assertAlmostEqual(frames[-1][1] / FPS, 8.5, delta=0.07)
        self.assertEqual(plan["total_frames"], sum(b - a for a, b in frames))
        self.assertEqual(plan["offsets"][0], 0)

    def test_03_natural_pace_keeps_short_pauses(self):
        tight, _ = self.build()
        natural, _ = self.build("--keep-pause", "0.3", out="plan-natural.json")
        self.assertGreater(natural["total_frames"], tight["total_frames"])

    def test_04_protect_stops_a_pause_cut(self):
        (self.dir / "cuts-protect.json").write_text(json.dumps(
            {"remove": [[0.3, 1.9]], "protect": [[3.5, 4.2, "keep this pause"]]}), "utf-8")
        script("cutplan.py", "build", "src.mp4", "tr.json", "--cuts", "cuts-protect.json", "--out", "plan-protect.json", cwd=self.dir)
        plan = json.loads((self.dir / "plan-protect.json").read_text("utf-8"))
        self.assertTrue(any(f0 / FPS <= 3.5 and f1 / FPS >= 4.2 for f0, f1 in plan["frames"]))

    def test_05_cut_renders_with_matching_picture_and_sound(self):
        for speed in ("1.0", "1.1"):
            plan, _ = self.build("--speed", speed)
            script("cutplan.py", "filter", cwd=self.dir)
            run(["ffmpeg", "-v", "error", "-y", "-i", "src.mp4", filter_flag(), "cut-filter.txt", "-map", "[v]",
                 "-map", "[a]", "-c:v", "libx264", "-preset", "ultrafast", "-c:a", "pcm_s16le", "cut.mov"], cwd=self.dir)
            frames, video, audio = probe("cut.mov", self.dir)
            self.assertAlmostEqual(frames, plan["total_frames"] / float(speed), delta=1)
            self.assertAlmostEqual(video, audio, delta=1.5 / FPS)

    def test_06_times_convert_both_ways(self):
        self.build("--speed", "1.1")
        out = script("cutplan.py", "to-output", "4.6", "1.0", cwd=self.dir)
        self.assertIn("source 1.000 -> removed", out)
        cut_time = float(re.search(r"source 4\.600 -> cut ([\d.]+)", out).group(1))
        back = script("cutplan.py", "to-source", f"{cut_time}", cwd=self.dir)
        self.assertAlmostEqual(float(re.search(r"source ([\d.]+)", back).group(1)), 4.6, delta=0.01)

    def test_07_captions_follow_the_cut(self):
        plan, _ = self.build("--speed", "1.1")
        (self.dir / "fix.json").write_text(json.dumps({"glo serum": "Glow Serum"}), "utf-8")
        script("captions.py", "tr.json", "--font", "DejaVu Sans", "--width", "540", "--height", "960", "--size", "40",
               "--margin-v", "260", "--fix", "fix.json", "--upper", cwd=self.dir)
        caps = json.loads((self.dir / "captions.json").read_text("utf-8"))
        text = " ".join(c["text"] for c in caps)
        self.assertEqual(text, "HOLA AMIGOS. HOY GLOW SERUM ES GENIAL.")
        self.assertNotIn("AMIGAS", text, "a word from the removed take is in the captions")
        length = plan["total_frames"] / FPS / 1.1
        last = 0
        for c in caps:
            self.assertGreaterEqual(c["start"], last - 0.001, "captions overlap")
            self.assertGreater(c["end"], c["start"])
            self.assertLessEqual(c["end"], length + 0.01)
            last = c["end"]
        ass = (self.dir / "captions.ass").read_text("utf-8-sig")
        self.assertEqual(ass.count("Dialogue:"), len(caps))
        if " ass " in run(["ffmpeg", "-hide_banner", "-filters"]):
            run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "color=black:s=540x960:d=1", "-vf",
                 "ass=captions.ass", "-frames:v", "1", "cap.png"], cwd=self.dir)
            self.assertGreater((self.dir / "cap.png").stat().st_size, 500)

    def test_08_filler_edges_from_the_plan(self):
        try:
            import numpy  # noqa: F401
        except ImportError:
            self.skipTest("numpy not installed")
        self.build()
        build = self.dir / "build"
        build.mkdir(exist_ok=True)
        shutil.copy(self.dir / "plan.json", build / "plan.json")
        run(["ffmpeg", "-v", "error", "-y", "-i", "src.mp4", "-ac", "1", "audio.wav"], cwd=self.dir)
        out = script("findfill.py", "1.2", "1.5", "cut", cwd=build)
        a, b = json.loads(out.strip().splitlines()[-1])[0]
        self.assertAlmostEqual(a, 4.2, delta=0.05)  # the edges of the tone that holds that moment
        self.assertAlmostEqual(b, 5.0, delta=0.05)

    def test_09_filter_files_run(self):
        for name in ("skin", "teeth", "strong", "spots", "bg"):
            run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", f"color=gray:s=540x960:r={FPS}:d=0.5",
                 "-pix_fmt", "gray", "-c:v", "ffv1", f"{name}.mkv"], cwd=self.dir)
        run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", f"testsrc2=s=540x960:r={FPS}:d=0.5",
             "-c:v", "libx264", "-preset", "ultrafast", "clean.mp4"], cwd=self.dir)
        masks = ["-i", "skin.mkv", "-i", "teeth.mkv", "-i", "strong.mkv", "-i", "spots.mkv"]
        for name, extra in (("retouch.txt", []), ("retouch-blur.txt", ["-i", "bg.mkv"])):
            run(["ffmpeg", "-v", "error", "-y", "-i", "clean.mp4", *masks, *extra, filter_flag(),
                 SCRIPTS / "retouch" / name, "-map", "[v]", "-frames:v", "5", "-c:v", "libx264", "-preset", "ultrafast",
                 "out.mp4"], cwd=self.dir)
        # the sound effect mix example, with the four bundled sounds
        run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "sine=f=220:d=15.8333:r=48000", "voice.wav"], cwd=self.dir)
        sfx = [x for n in ("pop", "whoosh", "sparkle", "cash") for x in ("-i", SCRIPTS / "sfx" / f"{n}.wav")]
        run(["ffmpeg", "-v", "error", "-y", "-i", "voice.wav", *sfx, filter_flag(), SCRIPTS / "sfx" / "sfx-mix-example.txt",
             "-map", "[a]", "-ar", "48000", "-c:a", "pcm_s16le", "mix.wav"], cwd=self.dir)

    def test_10_retouch_settings(self):
        sys.path.insert(0, str(SCRIPTS / "retouch"))
        import settings
        here = os.getcwd()
        os.chdir(self.dir)
        try:
            self.assertEqual(settings.load()["skin_cr_min"], 139)
            self.assertEqual(settings.load()["region_grow"], [1.35, 1.1])
            Path("retouch.json").write_text(json.dumps({"skin_cr_min": 132}), "utf-8")
            loaded = settings.load()
            self.assertEqual((loaded["skin_cr_min"], loaded["skin_cr_max"]), (132, 185))
            Path("retouch.json").write_text(json.dumps({"skin_min": 1}), "utf-8")
            with self.assertRaises(SystemExit):
                settings.load()
            Path("retouch.json").unlink()
        finally:
            os.chdir(here)
        try:
            import cv2  # noqa: F401
            import numpy as np
        except ImportError:
            self.skipTest("OpenCV not installed: colour keys not tested")
        frame = np.zeros((4, 4, 3), np.uint8)
        frame[:2] = (0, 0, 255)   # red, in BGR
        frame[2:] = (255, 0, 0)   # blue
        red = {"name": "red top", "hue": [170, 7], "sat": [131, None]}
        mask = settings.key_mask(frame, [red])
        self.assertTrue(mask[:2].all() and not mask[2:].any())
        self.assertFalse(settings.key_mask(frame, []).any())

    def test_11_edge_face_geometry(self):
        try:
            import numpy as np
            sys.path.insert(0, str(SCRIPTS / "retouch"))
            import facetrack
        except ImportError:
            self.skipTest("mediapipe or numpy not installed")
        frame = np.arange(4 * 10 * 3, dtype=np.uint8).reshape(4, 10, 3)
        right = facetrack.mirrored(frame, "right", 5)
        self.assertEqual(right.shape, (4, 15, 3))
        self.assertTrue((right[:, 10] == frame[:, 9]).all() and (right[:, 14] == frame[:, 5]).all())
        left = facetrack.mirrored(frame, "left", 5)
        self.assertTrue((left[:, 4] == frame[:, 0]).all() and (left[:, 5:] == frame).all())
        nose = lambda x: np.array([[0, 0], [x, 0]], np.float32)  # landmark 1 is the nose tip
        self.assertTrue(facetrack.plausible(nose(1000), 960, "right", 480))
        self.assertFalse(facetrack.plausible(nose(200), 960, "right", 480))  # face centre far from that edge
        self.assertTrue(facetrack.plausible(nose(480 + 20), 960, "left", 480))
        self.assertFalse(facetrack.plausible(nose(480 + 800), 960, "left", 480))

    # ---- ported from a five-clip edit -------------------------------------------------------

    def _wav(self, name, x, rate):
        import wave

        import numpy as np
        w = wave.open(str(self.dir / name), "wb")
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(rate)
        w.writeframes((np.clip(x, -1, 1) * 32767).astype(np.int16).tobytes())
        w.close()

    def _numpy(self):
        try:
            import numpy
        except ImportError:
            self.skipTest("numpy not installed")
        return numpy

    def test_20_long_cut_filter_uses_several_selects(self):
        pieces = [[i * 3, i * 3 + 2] for i in range(100)]  # 100 pieces: more than one select of 40 terms
        (self.dir / "big.json").write_text(json.dumps({
            "source": "src.mp4", "fps": "30", "speed": 1.0, "audio_offset": 0.0, "sample_rate": 48000,
            "frames": pieces, "offsets": [i * 2 for i in range(100)], "total_frames": 200, "removed": []}), "utf-8")
        script("cutplan.py", "filter", "--plan", "big.json", "--out", "big-filter.txt", cwd=self.dir)
        text = (self.dir / "big-filter.txt").read_text("utf-8")
        self.assertIn("split=3", text)
        self.assertLessEqual(max(len(line.split("+")) for line in text.splitlines() if "select=" in line), 40)
        run(["ffmpeg", "-v", "error", "-y", "-i", "src.mp4", filter_flag(), "big-filter.txt", "-map", "[v]", "-map", "[a]",
             "-c:v", "libx264", "-preset", "ultrafast", "-c:a", "pcm_s16le", "big.mov"], cwd=self.dir)
        frames, video, audio = probe("big.mov", self.dir)
        self.assertEqual(frames, 200)
        self.assertAlmostEqual(video, audio, delta=2 / FPS)

    def test_21_quiet_words_are_not_cut_as_pauses(self):
        np = self._numpy()
        sr = 48000
        t = np.arange(int(7 * sr)) / sr
        gate = lambda a, b: ((t >= a) & (t < b)).astype(float)
        x = (0.3 * np.sin(2 * np.pi * 220 * t) * (gate(0.5, 1.5) + gate(4.0, 5.0))
             + 0.004 * np.sin(2 * np.pi * 200 * t) * gate(2.5, 3.1) + 0.0003 * np.random.RandomState(0).rand(len(t)))
        self._wav("whisper.wav", x, sr)
        run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", f"testsrc2=s=320x240:r={FPS}:d=7", "-i", "whisper.wav",
             "-c:v", "libx264", "-preset", "ultrafast", "-c:a", "aac", "-shortest", "whisper.mp4"], cwd=self.dir)
        words = [(" uno", 0.5, 1.5), (" y", 2.5, 2.7), (" ya", 2.7, 2.9), (" est\u00e1", 2.9, 3.1), (" fin", 4.0, 5.0)]
        (self.dir / "tr-whisper.json").write_text(json.dumps({"segments": [{"words": [
            {"word": w, "start": s, "end": e} for w, s, e in words]}]}), "utf-8")
        script("cutplan.py", "build", "whisper.mp4", "tr-whisper.json", "--out", "plan-whisper.json", cwd=self.dir)
        plan = json.loads((self.dir / "plan-whisper.json").read_text("utf-8"))
        self.assertTrue(any(f0 / FPS <= 2.51 and 3.09 <= f1 / FPS for f0, f1 in plan["frames"]),
                        "the whispered words were cut as a pause")
        self.assertLess(plan["total_frames"] / FPS, 4.5, "the pauses around them were not removed")

    def test_22_drops_keep_picture_and_voice_in_sync(self):
        np = self._numpy()
        sr = 48000
        t = np.arange(int(9 * sr)) / sr
        gate = lambda a, b: ((t >= a) & (t < b)).astype(float)
        x = 0.2 * np.sin(2 * np.pi * 220 * t) * gate(0.5, 1.5) + 0.2 * np.sin(2 * np.pi * 330 * t) * gate(2.5, 3.5)
        x += 0.15 * np.sin(2 * np.pi * 150 * t) * gate(3.9, 4.4) + 0.2 * np.sin(2 * np.pi * 200 * t) * gate(5.0, 6.2)
        x += 0.2 * np.sin(2 * np.pi * 260 * t) * gate(7.4, 8.4) + 0.0005 * np.random.RandomState(1).randn(len(t))
        self._wav("drops-voice.wav", x, sr)
        (self.dir / "drops.txt").write_text("F 3.9 4.4 hum\nV 5.0 6.2 held\nN 1.5 2.5 pause to keep\n", "utf-8")
        run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", f"testsrc2=s=320x240:r={FPS}:d=9", "-c:v", "libx264",
             "-preset", "ultrafast", "drops-src.mp4"], cwd=self.dir)
        out = script("drops.py", "drops-voice.wav", "--fps", str(FPS), cwd=self.dir)
        self.assertIn("held sounds: 1 drops", out)
        info = json.loads((self.dir / "drops.json").read_text("utf-8"))
        kinds = [d["kind"] for d in info["drops"]]
        self.assertEqual(kinds.count("F"), 1)
        self.assertEqual(kinds.count("V"), 1)
        self.assertFalse(any(d["kind"] == "P" and 1.5 <= d["start"] <= 2.5 for d in info["drops"]), "the N range was trimmed")
        run(["ffmpeg", "-v", "error", "-y", "-i", "drops-src.mp4", filter_flag(), "drops-video.txt", "-map", "[v]",
             "-c:v", "libx264", "-preset", "ultrafast", "dropped.mp4"], cwd=self.dir)
        counted = run(["ffprobe", "-v", "error", "-count_frames", "-select_streams", "v", "-show_entries",
                       "stream=nb_read_frames", "-of", "csv=p=0", "dropped.mp4"], cwd=self.dir)
        frames = int(counted.strip())
        self.assertEqual(frames, info["new_frames"])
        import wave
        w = wave.open(str(self.dir / "voice-dropped.wav"))
        self.assertAlmostEqual(w.getnframes() / w.getframerate(), frames / FPS, delta=0.002)
        listing = script("drops.py", "drops-voice.wav", "--fps", str(FPS), "--list-pauses", cwd=self.dir)
        self.assertIn("quiet stretches", listing)

    def test_23_captions_from_the_cut_voice_and_after_drops(self):
        words = [(" muy", 0.0, 0.3), (" buenos", 0.3, 0.7), (" d\u00edas", 0.7, 1.1), (" a", 1.1, 1.2), (" todos", 1.2, 1.6),
                 (" um", 2.0, 2.4), (" los", 2.4, 2.7), (" amigos.", 2.7, 3.2)]
        (self.dir / "cut-voice.json").write_text(json.dumps({"segments": [{"words": [
            {"word": w, "start": s, "end": e} for w, s, e in words]}]}), "utf-8")
        (self.dir / "drops-info.json").write_text(json.dumps({"frame": 1 / 30, "old_frames": 120, "new_frames": 105, "drops": [
            {"kind": "F", "start": 2.0, "len": 0.4, "frames": [60, 71], "note": "um"},
            {"kind": "P", "start": 3.4, "len": 0.1, "frames": [102, 104], "note": "pause"}]}), "utf-8")
        common = ["--on-cut", "--font", "DejaVu Sans", "--width", "540", "--height", "960", "--max-words", "4",
                  "--dangling", "es", "--length", "4"]
        script("captions.py", "cut-voice.json", *common, "--drops", "drops-info.json", "--two-lines", "10", cwd=self.dir)
        caps = json.loads((self.dir / "captions.json").read_text("utf-8"))
        text = [c["text"] for c in caps]
        self.assertNotIn("um", " ".join(text).split(), "the removed filler is in the captions")
        self.assertFalse(any(t.endswith(" a") for t in text), "a caption ends on a small word")
        los = next(w for c in caps for w in c["words"] if w[2] == "los")
        self.assertAlmostEqual(los[0], 2.4 - 0.4, delta=0.01)  # moved up by the filler that was cut before it
        self.assertAlmostEqual(caps[-1]["words"][-1][1], 3.2 - 0.4, delta=0.01)
        self.assertIn("\\N", (self.dir / "captions.ass").read_text("utf-8-sig"))
        # two clips: the second clip's times are shifted by the first one's length
        script("captions.py", "cut-voice.json", "cut-voice.json", "--on-cut", "--durations", "4", "3", "--font", "DejaVu Sans",
               "--out", "two.ass", "--width", "540", "--height", "960", cwd=self.dir)
        two = json.loads((self.dir / "two.json").read_text("utf-8"))
        self.assertAlmostEqual(two[-1]["words"][-1][1], 4 + 3.2, delta=0.01)

    def test_24_held_sounds_found_and_speech_left_alone(self):
        np = self._numpy()
        sr = 16000
        t = np.arange(int(6 * sr)) / sr
        x = np.zeros_like(t)
        held = 0.2 * np.sin(2 * np.pi * 200 * t) + 0.12 * np.sin(2 * np.pi * 400 * t) + 0.08 * np.sin(2 * np.pi * 1200 * t)
        x += held * ((t >= 1.0) & (t < 1.7))
        for k, f in enumerate([300, 900, 500, 1800, 700, 2400, 400, 1500, 600, 2000, 350]):  # a new sound every 80 ms
            m = (t >= 3.0 + k * 0.08) & (t < 3.08 + k * 0.08)
            x[m] = 0.2 * np.sin(2 * np.pi * f * t[m]) + 0.1 * np.sin(2 * np.pi * 2.5 * f * t[m])
        x += 0.0003 * np.random.RandomState(0).randn(len(t))
        self._wav("held.wav", x, sr)
        out = script("heldsounds.py", "held.wav", cwd=self.dir)
        starts = [float(m) for m in re.findall(r"^V ([\d.]+) ", out, re.M)]
        self.assertEqual(len(starts), 1, out)
        self.assertAlmostEqual(starts[0], 1.0, delta=0.1)

    def test_25_level_and_join_reaches_the_target(self):
        np = self._numpy()
        sr = 48000
        for name, secs, amp, clicks in (("lv-a.wav", 6, 0.02, [1.0, 3.3, 4.1]), ("lv-b.wav", 4, 0.05, [2.2])):
            t = np.arange(int(secs * sr)) / sr
            x = amp * np.sin(2 * np.pi * 180 * t) * (0.6 + 0.4 * np.sin(2 * np.pi * 3 * t))
            x += amp * 0.1 * np.random.RandomState(len(name)).randn(len(t))
            for c in clicks:
                x[int(c * sr):int(c * sr) + 20] = 0.9  # clicks near full scale, which stops loudnorm
            self._wav(name, x, sr)
        out = script("voice/leveljoin.py", "leveled.wav", "lv-a.wav", "lv-b.wav", "--target", "-14", "--durations", "6", "4", cwd=self.dir)
        reached = float(re.search(r"Wrote leveled.wav: (-?[\d.]+) LUFS", out).group(1))
        self.assertAlmostEqual(reached, -14, delta=0.5)
        import wave
        w = wave.open(str(self.dir / "leveled.wav"))
        self.assertAlmostEqual(w.getnframes() / w.getframerate(), 10.0, delta=0.01)

    def test_26_transcription_engines_share_one_interface(self):
        self._numpy()
        sys.path.insert(0, str(SCRIPTS))
        import asr

        class Word:
            def __init__(self, word, start, end):
                self.word, self.start, self.end = word, start, end

        class Segment:
            text = " eh vale"
            words = [Word(" eh", 0.1, 0.4), Word(" vale", 0.5, 0.9)]

        class Faster:  # the shape of faster_whisper.WhisperModel.transcribe
            def transcribe(self, audio, **kwargs):
                assert kwargs["word_timestamps"] and kwargs["condition_on_previous_text"] is False
                return iter([Segment()]), None

        class Openai:  # the shape of whisper's model.transcribe
            def transcribe(self, audio, **kwargs):
                return {"text": " eh vale", "segments": [{"words": [
                    {"word": " eh", "start": 0.1, "end": 0.4}, {"word": " vale", "start": 0.5, "end": 0.9}]}]}

        silence = [0.0] * 16000
        for engine, model in (("faster", Faster()), ("openai", Openai())):
            text, found = asr.transcribe(model, engine, silence, "es", "Eh, mmm.", words=True)
            self.assertEqual(text, "eh vale")
            self.assertEqual(found, [(0.1, 0.4, "eh"), (0.5, 0.9, "vale")])

    def test_27_crown_setting_is_checked(self):
        sys.path.insert(0, str(SCRIPTS / "retouch"))
        import settings
        here = os.getcwd()
        os.chdir(self.dir)
        try:
            Path("retouch.json").write_text(json.dumps({"crown": {"grow": [1.45, 1.30], "raise": 0.36}}), "utf-8")
            self.assertEqual(settings.load()["crown"]["raise"], 0.36)
            Path("retouch.json").write_text(json.dumps({"crown": {"grow": [1.45]}}), "utf-8")
            with self.assertRaises(SystemExit):
                settings.load()
            Path("retouch.json").unlink()
        finally:
            os.chdir(here)

    def test_30_beautify_presets_and_overrides(self):
        sys.path.insert(0, str(SCRIPTS / "retouch"))
        import settings
        here = os.getcwd()
        os.chdir(self.dir)
        try:
            Path("retouch.json").write_text(json.dumps({"beautify": "light", "skin_strength": 0.3}), "utf-8")
            loaded = settings.load()
            self.assertEqual((loaded["glow"], loaded["skin_strength"]), (0.012, 0.3))  # the file wins over the preset
            Path("retouch.json").write_text(json.dumps({"beautify": "heavy"}), "utf-8")
            with self.assertRaises(SystemExit):
                settings.load()
            Path("retouch.json").write_text(json.dumps({"beautify": "off"}), "utf-8")
            self.assertEqual(settings.load()["glow"], 0.0)
            Path("retouch.json").unlink()
        finally:
            os.chdir(here)

    def test_31_beautify_filter_runs(self):
        folder = self.dir / "beauty"
        folder.mkdir(exist_ok=True)
        run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", f"testsrc2=s=320x240:r={FPS}:d=0.5", "-c:v", "libx264",
             "-preset", "ultrafast", "retouched.mp4"], cwd=folder)
        for name in ("skin", "undereye", "eyewhite"):
            run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", f"color=gray:s=320x240:r={FPS}:d=0.5", "-pix_fmt", "gray",
                 "-c:v", "ffv1", f"{name}.mkv"], cwd=folder)
        (folder / "retouch.json").write_text(json.dumps({"beautify": "off"}), "utf-8")
        self.assertIn("Nothing to add", script("retouch/beautify.py", cwd=folder))
        self.assertFalse((folder / "beautify.txt").exists())
        (folder / "retouch.json").write_text(json.dumps({"beautify": "medium"}), "utf-8")
        out = script("retouch/beautify.py", cwd=folder)
        self.assertIn("glow, under, white", out)
        run(["ffmpeg", "-v", "error", "-y", "-i", "retouched.mp4", "-i", "skin.mkv", "-i", "undereye.mkv", "-i", "eyewhite.mkv",
             filter_flag(), "beautify.txt", "-map", "[v]", "-frames:v", "5", "-c:v", "libx264", "-preset", "ultrafast",
             "beautified.mp4"], cwd=folder)
        (folder / "retouch.json").write_text(json.dumps({"glow": 0.02}), "utf-8")
        script("retouch/beautify.py", cwd=folder)
        self.assertNotIn("undereye", (folder / "beautify.txt").read_text("utf-8"))  # only the extras that are on

    def test_32_eye_masks_sit_where_they_should(self):
        try:
            import cv2  # noqa: F401
            import numpy as np
        except ImportError:
            self.skipTest("OpenCV not installed")
        sys.path.insert(0, str(SCRIPTS / "retouch"))
        import beauty
        pts = np.full((478, 2), 50.0, np.float32)
        for k, eye in enumerate(beauty.EYES):
            cx = 60.0 + 100 * k
            for j, i in enumerate(beauty.EYE_OUTLINE[k]):              # the eye opening: an ellipse
                angle = 2 * np.pi * j / len(beauty.EYE_OUTLINE[k])
                pts[i] = (cx + 20 * np.cos(angle), 60 + 5 * np.sin(angle))
            for j, i in enumerate(eye["lower"]):                        # then the lower lid, left to right
                pts[i] = (cx - 20 + 5 * j, 64 - 0.15 * (j - 4) ** 2 + 2)
            pts[eye["corners"][0]], pts[eye["corners"][1]] = (cx - 20, 60), (cx + 20, 60)
            pts[eye["iris"][0]] = (cx, 60)
            for j, i in enumerate(eye["iris"][1:]):
                pts[i] = (cx + 4 * np.cos(j * np.pi / 2), 60 + 4 * np.sin(j * np.pi / 2))
        shape = (120, 260)
        under = beauty.under_eye(pts, shape)
        self.assertGreater(int(under[72, 60]), 100)            # just below the first eye
        self.assertLess(int(under[60, 60]), 10)                # not inside the eye (a faint soft edge is fine)
        self.assertEqual(int(under[10, 60]), 0)                # nothing far above
        self.assertGreater(int(under[72, 160]), 100)           # the second eye too
        frame = np.full((120, 260, 3), 200, np.uint8)
        luma = np.full(shape, 200, np.float32)
        luma[56:64, 50:70] = 40                                # a dark iris
        white = beauty.eye_whites(frame, luma, pts, shape)
        self.assertEqual(white.shape, shape)
        self.assertEqual(int(white[60, 60]), 0)                # the iris is never whitened
        big = pts.copy()                                       # a close-up: an eye 24 px high, as real whites are
        for k in range(2):
            for j, i in enumerate(beauty.EYE_OUTLINE[k]):
                angle = 2 * np.pi * j / len(beauty.EYE_OUTLINE[k])
                big[i] = (60.0 + 100 * k + 20 * np.cos(angle), 60 + 12 * np.sin(angle))
        luma = np.full(shape, 200, np.float32)
        luma[56:64, 50:70] = 40
        luma[58:62, 72:76] = 150                               # a grey spot in the white (3/4 as bright): evened, not skipped
        luma[55:57, 78:84] = 40                                # a lash lying over the white: left alone
        white = beauty.eye_whites(frame, luma, big, shape)
        self.assertGreater(int(white[60, 74]), 200)            # the whole white is covered, spots and shadows too
        self.assertGreater(int(white[64, 72]), 200)
        self.assertEqual(int(white[56, 81]), 0)                # but not a lash
        self.assertEqual(int(white[60, 60]), 0)                # still never the iris

    # ---- updating the skill for people who don't use Git ------------------------------------

    def _release_zip(self, version="2.0.0"):
        """A ZIP shaped like GitHub's download of the repository, built from this working tree."""
        import zipfile
        archive = self.dir / "release.zip"
        with zipfile.ZipFile(archive, "w") as z:
            z.writestr("video-editor-skill-main/CHANGELOG.md", "# Changelog\n\n## newest\n- something new\n")
            for path in ROOT.parent.rglob("*"):
                if path.is_file() and "__pycache__" not in path.parts and path.name != "my-setup.md":
                    rel = path.relative_to(REPO).as_posix()
                    data = (version + "\n").encode() if path.name == "VERSION" else path.read_bytes()
                    z.writestr("video-editor-skill-main/" + rel, data)
        return archive

    def _installed_copy(self, name, version="1.0.0"):
        home = self.dir / name
        skill = home / "video-editor"
        shutil.copytree(ROOT, skill, ignore=shutil.ignore_patterns("__pycache__", "my-setup.md"))
        (skill / "VERSION").write_text(version + "\n", "utf-8")
        return home, skill

    def _update(self, skill, home, *args, check=True):
        cmd = [sys.executable, "-I", SCRIPTS / "update_skill.py", "--skill-dir", skill, "--source", self._release_zip(),
               "--backup-dir", home / "backups", "--settings-dir", home / "settings", *args]
        r = subprocess.run([str(c) for c in cmd], capture_output=True, text=True, encoding="utf-8")
        if check and r.returncode:
            raise AssertionError(r.stdout + r.stderr)
        return r

    def test_34_update_backs_up_replaces_and_keeps_settings(self):
        home, skill = self._installed_copy("upd1")
        (skill / "my-setup.md").write_text("# my settings\n", "utf-8")       # where older versions kept it
        (skill / "references" / "log.md").write_text("changed by hand\n", "utf-8")
        out = self._update(skill, home).stdout
        self.assertIn("1.0.0 -> 2.0.0", out)
        self.assertEqual((skill / "VERSION").read_text("utf-8").strip(), "2.0.0")
        self.assertNotEqual((skill / "references" / "log.md").read_text("utf-8"), "changed by hand\n")
        backups = list((home / "backups").iterdir())
        self.assertEqual(len(backups), 1)
        self.assertEqual((backups[0] / "references" / "log.md").read_text("utf-8"), "changed by hand\n")  # nothing lost
        self.assertEqual((home / "settings" / "my-setup.md").read_text("utf-8"), "# my settings\n")   # settings moved out
        self.assertFalse((skill / "my-setup.md").exists())
        self.assertIn("can't tell", out)            # first install by this script: no record of what was changed by hand
        self.assertIn("something new", out)          # the changelog is shown
        # the next update knows what was changed by hand
        (skill / "references" / "log.md").write_text("changed again\n", "utf-8")
        again = self._update(skill, home, "--force").stdout
        self.assertIn("references/log.md", again)
        self.assertEqual(len(list((home / "backups").iterdir())), 2)

    def test_35_update_does_nothing_when_current_and_reports_with_check(self):
        home, skill = self._installed_copy("upd2", version="2.0.0")
        out = self._update(skill, home).stdout
        self.assertIn("up to date", out)
        self.assertFalse((home / "backups").exists())
        old_home, old_skill = self._installed_copy("upd3", version="1.0.0")
        self.assertIn("An update is available", self._update(old_skill, old_home, "--check").stdout)
        self.assertEqual((old_skill / "VERSION").read_text("utf-8").strip(), "1.0.0")  # --check changes nothing

    def test_36b_an_old_copy_gets_the_sister_skill_too(self):
        home, skill = self._installed_copy("upd-sister", version="1.0.0")
        sister = home / "photo-reels"
        self.assertIn("was added next to it", self._update(skill, home).stdout)
        self.assertTrue((sister / "scripts" / "photoreel.py").is_file())
        shutil.rmtree(sister)                                       # updated by a version from before the split: nothing newer, one missing
        self.assertIn("was added next to it", self._update(skill, home).stdout)
        (sister / "SKILL.md").write_text("changed by hand\n", "utf-8")
        self.assertIn("was updated next to it", self._update(skill, home).stdout)
        kept = [b for b in (home / "backups").iterdir() if b.name.startswith("photo-reels")]
        self.assertEqual((kept[0] / "SKILL.md").read_text("utf-8"), "changed by hand\n")               # nothing lost
        out = script("update_skill.py", "--remove-old-copy", "--old-copy", skill, "--backup-dir", home / "backups",
                     "--settings-dir", home / "settings", cwd=self.dir)
        self.assertIn("photo-reels too", out)
        self.assertFalse(sister.exists() or skill.exists())

    def test_37_weekly_check_is_quiet_unless_there_is_news(self):
        home, skill = self._installed_copy("upd5", version="1.0.0")
        first = self._update(skill, home, "--weekly").stdout
        self.assertIn("newer version", first)
        self.assertEqual(self._update(skill, home, "--weekly").stdout.strip(), "")        # checked today: silent
        stamp = home / "settings" / "last-update-check"
        stamp.write_text("0", "utf-8")                                                      # a long time ago
        self.assertIn("newer version", self._update(skill, home, "--weekly").stdout)
        current_home, current = self._installed_copy("upd6", version="2.0.0")
        self.assertEqual(self._update(current, current_home, "--weekly").stdout.strip(), "")  # up to date: silent
        self.assertEqual((skill / "VERSION").read_text("utf-8").strip(), "1.0.0")            # a check changes nothing
        self.assertFalse((home / "backups").exists())

    def test_70_a_linked_clone_is_told_to_git_pull(self):
        # a developer's setup: the skill sits deep inside a Git clone (plugins/video-editor/skills/video-editor)
        home = self.dir / "dev"
        clone = home / "clone"
        skill = clone / "plugins" / "video-editor" / "skills" / "video-editor"
        shutil.copytree(ROOT, skill, ignore=shutil.ignore_patterns("__pycache__", "my-setup.md"))
        (skill / "VERSION").write_text("1.0.0\n", "utf-8")
        (clone / ".git").mkdir()
        weekly = self._update(skill, home, "--weekly").stdout
        self.assertIn("newer version", weekly)
        self.assertIn("git pull", weekly)
        self.assertIn(str(clone), weekly)                     # names the clone, not the skill folder inside it
        check = self._update(skill, home, "--check").stdout
        self.assertIn("git pull", check)
        self.assertNotIn("plugin marketplace add", check)     # not offered the move to the plugin
        refused = self._update(skill, home, check=False)
        self.assertNotEqual(refused.returncode, 0)
        self.assertIn("git pull", refused.stderr)
        self.assertEqual((skill / "VERSION").read_text("utf-8").strip(), "1.0.0")  # nothing replaced
        self.assertFalse((home / "backups").exists())
        # a plain copy is not told to git pull
        plain_home, plain = self._installed_copy("plain", version="1.0.0")
        self.assertNotIn("git pull", self._update(plain, plain_home, "--weekly").stdout)

    def test_71b_says_when_it_is_not_the_users_computer(self):
        def where(**env):
            e = {k: v for k, v in os.environ.items() if k != "CLAUDE_CODE_REMOTE"}
            return subprocess.run([sys.executable, "-I", str(SCRIPTS / "detect_setup.py"), "where"], capture_output=True, text=True,
                                  env={**e, **env}).stdout.strip()
        self.assertEqual((where(), where(CLAUDE_CODE_REMOTE="true"), where(CLAUDE_CODE_REMOTE="false")), ("computer", "cloud", "computer"))
        for skill in (ROOT / "SKILL.md", PHOTO_SCRIPTS.parent / "SKILL.md"):
            self.assertIn("detect_setup.py where", skill.read_text("utf-8"))
        self.assertIn("## In the cloud", (ROOT / "references" / "setup.md").read_text("utf-8"))

    def test_71_work_folder_check(self):
        def folder(*args, env=None):
            e = {k: v for k, v in os.environ.items() if not k.lower().startswith("onedrive")}
            e.update(env or {})
            return subprocess.run([sys.executable, "-I", str(SCRIPTS / "detect_setup.py"), "folder", *map(str, args)],
                                  capture_output=True, text=True, encoding="utf-8", env=e)
        plain = self.dir / "work" / "plain"
        r = folder(plain)
        self.assertIn("OK", r.stdout)
        self.assertNotIn("NOT OK", r.stdout)
        self.assertFalse(plain.exists())                                   # it creates nothing
        for name, service in (("OneDrive - Company", "OneDrive"), ("Dropbox", "Dropbox"),
                              ("iCloudDrive", "iCloud"), ("Google Drive", "Google Drive")):
            r = folder(self.dir / name / "video")
            self.assertIn("NOT OK", r.stdout)
            self.assertIn("inside " + service, r.stdout)
        data = json.loads(folder(self.dir / "Dropbox" / "x", "--json").stdout)
        self.assertEqual(data["synced_service"], "Dropbox")
        self.assertFalse(data["ok"])
        synced = self.dir / "odroot"
        data = json.loads(folder(synced / "videos", "--json", env={"OneDrive": str(synced)}).stdout)
        self.assertEqual(data["synced_service"], "OneDrive")               # found through the OneDrive variable
        suggested = json.loads(folder("--json").stdout)
        self.assertTrue(suggested["suggested"])
        self.assertTrue(suggested["path"].endswith("video-work"))
        skill = (ROOT / "SKILL.md").read_text("utf-8")
        self.assertIn("detect_setup.py folder", skill)                     # the setup asks for and checks the folder
        self.assertIn("working files", skill)

    def test_72_pixelate_other_faces(self):
        try:
            import numpy  # noqa: F401
        except ImportError:
            self.skipTest("numpy not installed")
        sys.path.insert(0, str(SCRIPTS / "retouch"))
        import pixelfaces
        # two faces move across 40 frames; the small one is lost for 3 frames; a 2-frame blip is not a face
        frames = []
        for n in range(40):
            row = [[100 + n, 100, 300 + n, 300]]                       # the speaker, 200 px
            if not 15 <= n < 18:
                row.append([700 - n, 120, 780 - n, 200])               # someone else, 80 px
            if n in (5, 6):
                row.append([10, 10, 30, 30])                           # a blip
            frames.append(row)
        tracks = pixelfaces.build_tracks(frames, max_lost=10)
        self.assertEqual(len(tracks), 2)
        speaker = pixelfaces.pick_speaker(tracks)
        other = [t for t in tracks if t["id"] != speaker][0]
        self.assertEqual(len(tracks[speaker]["boxes"]) if tracks[0]["id"] == speaker else len(tracks[1]["boxes"]), 40)
        self.assertEqual(len(other["boxes"]), 37)
        filled = pixelfaces.fill_track(other["boxes"], 40, gap=5, hold=2)
        self.assertFalse(numpy.isnan(filled[16]).any())                 # the lost frames are bridged
        self.assertLess(filled[16][0], filled[14][0])                   # and the box keeps moving
        self.assertFalse(numpy.isnan(filled[0]).any())                  # held before the first sighting
        long_gap = pixelfaces.fill_track({0: [0, 0, 10, 10], 20: [0, 0, 10, 10]}, 40, gap=5, hold=0)
        self.assertTrue(numpy.isnan(long_gap[10]).all())                # a long loss is not guessed at
        squares = pixelfaces.tiles(1280, 720)                           # small faces: the frame is searched in squares too
        self.assertEqual([s[2] for s in squares], [720] * len(squares))
        self.assertTrue(all(0 <= x and x + s <= 1280 and 0 <= y and y + s <= 720 for x, y, s in squares))
        self.assertEqual(max(x for x, y, s in squares) + 720, 1280)       # the last square reaches the edge
        self.assertGreater(len(pixelfaces.tiles(1280, 720, thorough=True)), 4 * len(squares))
        self.assertEqual(len(pixelfaces.tiles(1080, 1920)), 3)            # a vertical video: three squares down
        merged = pixelfaces.merge_boxes([[100, 100, 200, 200], [105, 98, 198, 205], [600, 100, 650, 150]])
        self.assertEqual(len(merged), 2)                                 # one face seen twice is kept once
        grown = pixelfaces.mask_frame([[10, 10, 50, 50]], 200, 100, 16)  # snapped out to whole squares
        self.assertTrue((grown[0:64, 0:64] == 255).all())
        self.assertEqual(int(grown.sum()) // 255, 64 * 64)
        # the whole chain on a real video: a mask from the tracks, applied with the command build prints
        work = self.dir / "pix"
        work.mkdir()
        src = work / "clean.mp4"
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "testsrc2=s=640x360:r=25:d=2",
                        "-pix_fmt", "yuv420p", str(src)], check=True)
        boxes = {str(n): [60.0, 60.0, 180.0, 200.0] for n in range(50)}
        far = {str(n): [420.0, 80.0, 500.0, 170.0] for n in range(50)}
        (work / "pixelfaces.json").write_text(json.dumps({
            "video": "clean.mp4", "width": 640, "height": 360, "fps": 25.0, "frames": 50, "speaker": 0,
            "tracks": [{"id": 0, "boxes": boxes}, {"id": 1, "boxes": far}]}), "utf-8")
        run = lambda *args: subprocess.run([sys.executable, "-I", str(SCRIPTS / "retouch" / "pixelfaces.py"), *args],
                                          cwd=work, capture_output=True, text=True, encoding="utf-8")
        built = run("build", "clean.mp4")
        self.assertEqual(built.returncode, 0, built.stdout + built.stderr)
        self.assertTrue((work / "pixmask.mkv").exists())
        graph = re.search(r'-filter_complex "([^"]+)"', built.stdout).group(1)
        block = int(re.search(r"pixelize=w=(\d+)", graph).group(1))
        gray = lambda *args: numpy.frombuffer(subprocess.run(
            ["ffmpeg", "-v", "error", *args, "-frames:v", "1", "-pix_fmt", "gray", "-f", "rawvideo", "-"],
            cwd=work, capture_output=True, check=True).stdout, numpy.uint8).reshape(360, 640)
        a = gray("-i", "clean.mp4", "-i", "pixmask.mkv", "-filter_complex", graph, "-map", "[v]")
        b = gray("-i", "clean.mp4")
        squares = gray("-i", "clean.mp4", "-vf", f"pixelize=w={block}:h={block}")
        mask = gray("-i", "pixmask.mkv")
        self.assertTrue((mask[60:200, 60:180] == 0).all())                    # nothing is pixelated on the speaker
        self.assertTrue((a[mask == 0] == b[mask == 0]).all())                 # outside the mask: the source, bit for bit
        self.assertTrue((a[mask == 255] == squares[mask == 255]).all())       # inside: fully pixelated, none of the original
        self.assertFalse((a[80:170, 420:500] == b[80:170, 420:500]).all())    # and it did change
        # a 10-bit render stays 10-bit
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", "clean.mp4", "-pix_fmt", "yuv420p10le", "ten.mkv"],
                       cwd=work, check=True)
        ten = run("build", "ten.mkv").stdout
        self.assertIn("yuva420p10le", ten)
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", "ten.mkv", "-i", "pixmask.mkv", "-filter_complex",
                        re.search(r'-filter_complex "([^"]+)"', ten).group(1), "-map", "[v]", "-frames:v", "2",
                        "ten-out.mkv"], cwd=work, check=True)
        # a bad pixel_extra is refused
        (work / "retouch.json").write_text(json.dumps({"pixel_extra": [{"start": 1}]}), "utf-8")
        self.assertNotEqual(run("build", "clean.mp4").returncode, 0)
        self.assertIn("pixelfaces.py", (ROOT / "SKILL.md").read_text("utf-8"))

    def test_73_second_camera_matches_the_main_one(self):
        sys.path.insert(0, str(SCRIPTS))
        import conform
        cam = {"width": 1920, "height": 1080, "fps": Fraction(25), "variable": False, "pix_fmt": "yuv420p",
               "transfer": "bt709", "primaries": "bt709", "matrix": "bt709", "rate": 48000, "channels": 2}
        phone = dict(cam, fps=Fraction(30), variable=True, transfer="arib-std-b67", primaries="bt2020",
                     matrix="bt2020nc", rate=44100, channels=1, width=3840, height=2160)
        notes, vf, af, tags = conform.plan(cam, phone)
        self.assertIn("tonemap", vf)                                     # HDR to SDR
        self.assertIn("fps=25", vf)
        self.assertIn("scale=1920:1080", vf)
        self.assertEqual(af, "aresample=48000")
        self.assertEqual(tags["color_trc"], "bt709")
        self.assertEqual(len(notes), 4)
        notes, vf, _, tags = conform.plan(cam, phone, zscale=False)      # no zscale: said, not hidden
        self.assertNotIn("tonemap", vf)
        self.assertTrue(any("NOT converted" in n for n in notes))
        wobbly = dict(cam, variable=True)                                # same rate, but variable: made constant
        notes, vf, _, _ = conform.plan(cam, wobbly)
        self.assertEqual(len(notes), 1)
        self.assertIn("constant", notes[0])
        self.assertEqual(conform.plan(cam, dict(cam))[0], [])            # already the same: nothing to do
        upright = dict(cam, width=1080, height=1920)
        self.assertIn("crop=1920:1080", conform.plan(cam, upright)[1])
        self.assertIn("pad=1920:1080", conform.plan(cam, upright, fit="pad")[1])
        # on real files
        work = self.dir / "conform"
        work.mkdir()
        ff = lambda *args: subprocess.run(["ffmpeg", "-v", "error", "-y", *args], cwd=work, check=True)
        ff("-f", "lavfi", "-i", "testsrc2=s=640x360:r=25:d=2", "-f", "lavfi", "-i", "sine=f=440:r=48000:d=2",
           "-ac", "2", "-pix_fmt", "yuv420p", "-c:v", "libx264", "-c:a", "aac", "main.mp4")
        ff("-f", "lavfi", "-i", "testsrc2=s=1280x720:r=30:d=2", "-f", "lavfi", "-i", "sine=f=440:r=44100:d=2",
           "-ac", "1", "-pix_fmt", "yuv420p", "-c:v", "libx264", "-color_primaries", "bt2020",
           "-color_trc", "arib-std-b67", "-colorspace", "bt2020nc", "-c:a", "aac", "phone.mov")
        run = lambda *args: subprocess.run([sys.executable, "-I", str(SCRIPTS / "conform.py"), *args], cwd=work,
                                          capture_output=True, text=True, encoding="utf-8")
        checked = run("phone.mov", "--like", "main.mp4", "--check")
        self.assertIn("30 -> 25", checked.stdout)
        self.assertFalse((work / "phone-conformed.mov").exists())        # --check writes nothing
        made = run("phone.mov", "--like", "main.mp4")
        self.assertEqual(made.returncode, 0, made.stdout + made.stderr)
        out = conform.probe(str(work / "phone-conformed.mov"))
        self.assertEqual((out["width"], out["height"], out["fps"], out["rate"], out["channels"]), (640, 360, 25, 48000, 2))
        self.assertFalse(out["variable"])
        self.assertAlmostEqual(out["duration"], 2.0, delta=0.15)
        if conform.has_filter("zscale"):
            self.assertEqual(out["transfer"], "bt709")
            luma = subprocess.run(["ffmpeg", "-v", "error", "-i", "phone-conformed.mov", "-frames:v", "1", "-pix_fmt",
                                   "gray", "-f", "rawvideo", "-"], cwd=work, capture_output=True, check=True).stdout
            mean = sum(luma) / len(luma)
            self.assertTrue(30 < mean < 220, mean)                       # tone mapped, not black or blown out
        self.assertIn("nothing to change", run("main.mp4", "--like", "main.mp4").stdout)
        self.assertNotEqual(run("main.mp4", "--like", "phone.mov", "--out", "main.mp4").returncode, 0)  # never overwrites

    def test_74_teleprompter_is_asked_not_assumed(self):
        setup = (ROOT / "setup-template.md").read_text("utf-8")
        self.assertIn("Teleprompter: <not asked yet", setup)
        self.assertIn("Second camera: <not asked yet", setup)               # how they film with two cameras: asked too
        self.assertIn("Ask once how they film", (ROOT / "references" / "cameras.md").read_text("utf-8"))
        script = (ROOT / "references" / "script.md").read_text("utf-8")
        self.assertIn("Don't assume one", script)
        self.assertIn("teleprompter.txt", script)
        self.assertIn("teleprompter-iphone.txt", script)               # one file per camera when both have one
        self.assertIn("from the side, while they keep reading", script)  # a side angle still reads every line

    def test_75_second_camera_at_the_same_time(self):
        try:
            import numpy as np
        except ImportError:
            self.skipTest("numpy not installed")
        import wave
        work = self.dir / "sync"
        work.mkdir()

        def speechy(seconds, seed):                                   # syllable-like bursts, like speech
            r = np.random.default_rng(seed)
            n = int(seconds * 48000)
            env, t = np.zeros(n), 0
            while t < n:
                length = int(r.uniform(.08, .25) * 48000)
                env[t:t + length] = np.hanning(length)[:len(env[t:t + length])] * r.uniform(.3, 1)
                t += length + int(r.uniform(.05, .4) * 48000)
            return env * (np.sin(2 * np.pi * np.cumsum(r.uniform(120, 220, n)) / 48000) + .3 * r.standard_normal(n)) * .3

        def save(name, x):
            with wave.open(str(work / name), "wb") as w:
                w.setnchannels(1)
                w.setsampwidth(2)
                w.setframerate(48000)
                w.writeframes((np.clip(x, -1, 1) * 32767).astype(np.int16).tobytes())

        main = speechy(20, 1)
        save("main.wav", main)
        other_mic = lambda x: np.convolve(x, np.ones(8) / 8, mode="same") * .5 + .01 * np.random.default_rng(2).standard_normal(len(x))
        save("phone.wav", other_mic(main[int(6.3 * 48000):int(14.3 * 48000)]))            # starts at 6.3 s
        save("early.wav", other_mic(np.concatenate([speechy(1, 5), main[:5 * 48000]])))   # started 1 s before the main one
        save("other.wav", speechy(8, 99))                                                  # another take altogether
        ff = lambda *args: subprocess.run(["ffmpeg", "-v", "error", "-y", *args], cwd=work, check=True)
        ff("-f", "lavfi", "-i", "testsrc2=s=320x180:r=25:d=20", "-i", "main.wav", "-c:v", "libx264", "-pix_fmt", "yuv420p",
           "-c:a", "aac", "-shortest", "main.mp4")
        for name, colour, seconds in (("phone", "red", 8), ("early", "green", 6), ("other", "blue", 8)):
            ff("-f", "lavfi", "-i", f"color=c={colour}:s=320x180:r=25:d={seconds}", "-i", f"{name}.wav", "-c:v", "libx264",
               "-pix_fmt", "yuv420p", "-c:a", "aac", "-shortest", f"{name}.mp4")
        run = lambda *args: subprocess.run([sys.executable, "-I", str(SCRIPTS / "syncclip.py"), *args], cwd=work,
                                          capture_output=True, text=True, encoding="utf-8")
        found = run("find", "main.mp4", "phone.mp4", "early.mp4", "other.mp4")
        self.assertEqual(found.returncode, 0, found.stdout + found.stderr)
        angles = json.loads((work / "angles.json").read_text("utf-8"))["angles"]
        offsets = {a["clip"]: a["offset"] for a in angles}
        self.assertAlmostEqual(offsets["phone.mp4"], 6.3, delta=0.01)      # found to the frame and better
        self.assertAlmostEqual(offsets["early.mp4"], -1.0, delta=0.01)     # a clip that started first
        self.assertNotIn("other.mp4", offsets)                             # another take is not trusted
        self.assertIn("NOT SURE", found.stdout)
        phone = next(a for a in angles if a["clip"] == "phone.mp4")
        self.assertAlmostEqual(phone["from"], 7.32, delta=0.001)           # the margin, rounded inwards to whole frames
        built = run("build", "main.mp4")
        self.assertEqual(built.returncode, 0, built.stdout + built.stderr)

        def colour_at(t):
            raw = subprocess.run(["ffmpeg", "-v", "error", "-ss", str(t), "-i", "angles.mov", "-frames:v", "1",
                                  "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], cwd=work, capture_output=True).stdout
            return np.frombuffer(raw, np.uint8).reshape(-1, 3).mean(axis=0)
        self.assertGreater(colour_at(10)[0], 200)                          # the iPhone's picture in its stretch
        self.assertLess(colour_at(7.24)[0], 200)                           # the main camera's just before it
        self.assertLess(colour_at(16)[0], 200)                             # and after it
        self.assertGreater(colour_at(2)[1], 100)                           # the early clip, from 0 s on
        pcm = lambda f: subprocess.run(["ffmpeg", "-v", "error", "-i", f, "-map", "0:a", "-f", "s16le", "-"], cwd=work,
                                       capture_output=True).stdout
        self.assertEqual(pcm("angles.mov"), pcm("main.mp4"))               # the main camera's sound, untouched
        ff("-f", "lavfi", "-i", "color=c=red:s=640x360:r=25:d=8", "-i", "phone.wav", "-c:v", "libx264", "-shortest", "big.mp4")
        (work / "big.json").write_text(json.dumps({"main": "main.mp4", "angles": [
            {"clip": "big.mp4", "offset": 6.3, "from": 7, "to": 9}]}), "utf-8")
        refused = run("build", "main.mp4", "--angles", "big.json", "--out", "x.mov")
        self.assertNotEqual(refused.returncode, 0)                         # a clip of another size: conform first
        self.assertIn("conform.py", refused.stderr)

    def test_76_animated_explanation(self):
        sys.path.insert(0, str(SCRIPTS))
        import explainer
        said = ("os enseño cómo funciona un MCP . Por un lado está Claude . Y por otro un servidor MCP . "
                "Claude le pide algo al servidor . y este habla con tu Gmail . y vuelve con la respuesta . y así de fácil").split()
        t, words = 40.0, []
        for w in said:
            if w == ".":
                t += 0.5
                continue
            words.append([round(t, 2), round(t + 0.3, 2), w])
            t += 0.35
        captions = [{"start": words[i][0], "end": words[min(i + 5, len(words) - 1)][1],
                     "text": " ".join(x[2] for x in words[i:i + 6]), "words": words[i:i + 6]} for i in range(0, len(words), 6)]
        when = lambda word: next(w[0] for w in words if w[2] == word)
        spec = {"title": "Cómo funciona un MCP", "start_say": "os enseño", "end_say": "y así de fácil",
                "nodes": [{"id": "claude", "label": "Claude", "icon": "🤖", "say": "está Claude"},
                          {"id": "mcp", "label": "Servidor MCP", "say": "un servidor MCP"},
                          {"id": "gmail", "label": "Gmail", "say": "tu Gmail"},
                          {"id": "drive", "label": "Drive", "say": "tu Drive"}],             # never said
                "links": [{"from": "claude", "to": "mcp", "label": "pide", "say": "le pide"},
                          {"from": "mcp", "to": "gmail", "label": "conecta", "say": "habla con"}],
                "flows": [{"path": ["claude", "mcp", "gmail", "mcp", "claude"], "say": "y vuelve"}]}
        style = {"font": "sans-serif", "fontFile": "", "background": "#1B1033", "background2": "#0E2A47",
                 "accentColor": "#FF4F8B", "lineColor": "#FFFFFF"}
        props, start, timeline, problems, mode = explainer.build_props(spec, captions, 1920, 1080, 25, style)
        self.assertEqual((start, mode), (when("os"), "row"))
        frames = {n["id"]: n["frame"] for n in props["nodes"]}
        self.assertEqual(frames["claude"], round((when("está") - start - explainer.LEAD) * 25))  # a beat before it's named
        self.assertEqual(frames["drive"], frames["gmail"] + round(explainer.GAP * 25))  # not said: just after the one before
        self.assertTrue(any("tu Drive" in p for p in problems))
        link = props["links"][1]
        self.assertGreaterEqual(link["frame"], frames["gmail"])                       # never before its boxes
        self.assertGreaterEqual(props["flows"][0]["frame"], max(frames[i] for i in ("claude", "mcp", "gmail")))  # after its path
        said_end = words[[w[2] for w in words].index("así") - 1][0]                 # "y así de fácil" starts at its "y"
        self.assertAlmostEqual(props["seconds"], said_end - start, delta=0.01)       # ends where the end phrase is said
        colours = [n["color"] for n in props["nodes"]]
        self.assertEqual(len(set(colours)), len(colours))                            # each box its own colour
        self.assertEqual(explainer.readable_text("#FF4F8B"), "#FFFFFF")              # white on pink and violet...
        self.assertEqual(explainer.readable_text("#7C5CFF"), "#FFFFFF")
        self.assertEqual(explainer.readable_text("#22C3A6"), "#1A1A1A")              # ...dark on light teal and amber
        self.assertEqual(explainer.readable_text("#FFB020"), "#1A1A1A")
        boxes = sorted(props["nodes"], key=lambda n: n["x"])
        for n in boxes:                                                               # inside the frame
            self.assertTrue(0 <= n["x"] - n["w"] / 2 and n["x"] + n["w"] / 2 <= 1920 and 0 <= n["y"] - n["h"] / 2)
        for a, b in zip(boxes, boxes[1:]):                                            # room for an arrow and its label
            self.assertGreater((b["x"] - b["w"] / 2) - (a["x"] + a["w"] / 2), props["fontSize"] * 2)
        for l in props["links"]:                                                      # arrows start and end outside the boxes
            a = next(n for n in props["nodes"] if n["id"] == l["from"])
            self.assertGreater(abs(l["x1"] - a["x"]), a["w"] / 2)
        tall, _, _, _, tall_mode = explainer.build_props(spec, captions, 1080, 1920, 25, style)
        self.assertEqual(tall_mode, "column")
        self.assertEqual(tall["labelSide"], "right")
        self.assertEqual(len({n["x"] for n in tall["nodes"]}), 1)                     # one column, centred
        with self.assertRaises(ValueError):                                           # an arrow to a box that isn't there
            explainer.build_props(dict(spec, links=[{"from": "claude", "to": "slack"}]), captions, 1920, 1080, 25, style)
        with self.assertRaises(ValueError):                                           # too many boxes to read
            explainer.build_props(dict(spec, nodes=[{"id": str(i), "label": str(i)} for i in range(7)], links=[], flows=[]),
                                  captions, 1920, 1080, 25, style)
        # the template draws exactly what the script writes
        tsx = (SCRIPTS / "remotion" / "Explainer.tsx").read_text("utf-8")
        default_props = next(l for l in tsx.splitlines() if "defaultProps=" in l)
        self.assertIn("nodes: [], links: [], flows: []", default_props)            # sample boxes would leak into videos
        for key in list(props["nodes"][0]) + list(props["links"][0]) + list(props["flows"][0]):
            self.assertRegex(tsx, rf"\b{key}\??:", key)
        for key in props:
            if key not in ("nodes", "links", "flows"):
                self.assertRegex(tsx, rf"\b{key}\??:", key)
        (self.dir / "ex.json").write_text(json.dumps(spec, ensure_ascii=False), "utf-8")
        (self.dir / "ex-caps.json").write_text(json.dumps(captions, ensure_ascii=False), "utf-8")
        out = script("explainer.py", "ex.json", "--captions", "ex-caps.json", "--out", "ex-props.json",
                     "--sounds", "ex-sfx.wav", "--size", "1920x1080", "--fps", "25", cwd=self.dir)
        self.assertIn("box \"Claude\"", out)
        self.assertIn("remotion render", out)
        self.assertTrue((self.dir / "ex-props.json").exists())
        # sound effects timed to the picture: a pop per box, a whoosh per arrow, the dot's trip and arrivals
        events = explainer.sound_events(props)
        kinds = [k for _, k in events]
        self.assertEqual(kinds.count("box"), len(props["nodes"]))
        self.assertEqual(kinds.count("arrow"), len(props["links"]))
        self.assertEqual(kinds.count("arrive"), 1)
        self.assertEqual(kinds.count("reach"), len(props["flows"][0]["points"]) - 2)
        pop = next(t for t, k in events if k == "box")
        self.assertAlmostEqual(pop, props["nodes"][0]["frame"] / 25, places=3)        # on the box's frame
        flow = props["flows"][0]
        arrive = next(t for t, k in events if k == "arrive")
        self.assertAlmostEqual(arrive, (flow["frame"] + flow["frames"]) / 25, places=3)  # when the dot gets home
        subtle_count = sum(1 for _, k in events if k in explainer.SOUND_STYLES["subtle"])
        self.assertEqual(subtle_count, len(props["nodes"]) + 1)                       # subtle: a pop per box, one sparkle
        self.assertNotIn("arrow", explainer.SOUND_STYLES["subtle"])                   # never a whoosh under the arrows
        import wave
        import array
        whoosh_wav = self.dir / "whoosh-test.wav"
        explainer.write_sounds([(1.0, "arrow")], 2.0, str(whoosh_wav), style="lively")
        with wave.open(str(whoosh_wav)) as w:
            mixed = array.array("h", w.readframes(w.getnframes()))
        loudest = max(range(len(mixed)), key=lambda i: abs(mixed[i])) // 2 / 48000
        self.assertAlmostEqual(loudest, 1.0, delta=0.005)                             # its loudest moment on its cause
        wav = self.dir / "ex-sfx.wav"
        self.assertTrue(wav.exists())                                                 # written by the run above
        with wave.open(str(wav)) as w:
            self.assertEqual(w.getframerate(), 48000)
            self.assertAlmostEqual(w.getnframes() / 48000, props["seconds"], delta=0.05)  # as long as the graphic
            samples = array.array("h", w.readframes(w.getnframes()))
        loud = lambda sec: max(abs(v) for v in samples[int(sec * 48000) * 2:int((sec + 0.1) * 48000) * 2])
        self.assertGreater(loud(pop), 1000)                                           # a pop where the box appears
        self.assertLess(loud(0.2), 50)                                                # silence before anything happens
        guide = (ROOT / "references" / "script.md").read_text("utf-8")
        self.assertIn("Propose the animated explanations yourself", guide)          # proposed when writing, not asked for
        self.assertIn("name each piece once", guide)                                  # so the voice brings each box in

    def test_77_parakeet_engine(self):
        try:
            import numpy as np
        except ImportError:
            self.skipTest("numpy not installed")
        sys.path.insert(0, str(SCRIPTS))
        import asr
        import asrcompare
        # Parakeet's pieces of words: a leading space starts a word, punctuation stays with its word
        tokens = [" H", "ola", ",", " ho", "y", " os", " en", "se", "ño"]
        times = [0.0, 0.24, 0.32, 0.48, 0.56, 0.72, 0.96, 1.04, 1.2]
        words = asr.parakeet_words(tokens, times, offset=10.0, end=2.5)
        self.assertEqual([w[2] for w in words], ["Hola,", "hoy", "os", "enseño"])
        self.assertEqual(words[0][0], 10.0)                                       # offset of the piece added
        self.assertEqual(words[0][1], 10.48)                                      # ends where the next word starts
        self.assertAlmostEqual(words[-1][1], 11.8)                                # 0.6 s after its last piece: the pause isn't part of it
        gap = asr.parakeet_words([" a", " b"], [0.0, 5.0])
        self.assertEqual(gap[0][1], 0.6)                                          # a word before a long pause stops at 0.6 s
        # long audio is cut at a quiet moment, never inside speech
        rate = 16000
        rng = np.random.default_rng(0)
        audio = (rng.standard_normal(150 * rate) * 0.3).astype(np.float32)
        audio[52 * rate:int(52.4 * rate)] = 0                                     # a pause at 52 s
        pieces = asr.quiet_splits(audio, rate, longest=60)
        self.assertEqual(pieces[0][0], 0)
        self.assertEqual(pieces[-1][1], len(audio))
        self.assertTrue(all(b - a <= 60 * rate for a, b in pieces))
        self.assertTrue(52 * rate <= pieces[0][1] <= 52.4 * rate)                 # the first cut falls in the pause
        # where speech really starts, measured on the sound, and how far an engine's word starts are from it
        voice = np.zeros(6 * rate, np.float32)
        voice[int(0.5 * rate):2 * rate] = 0.3
        voice[int(3.0 * rate):5 * rate] = 0.3
        self.assertEqual(asrcompare.speech_starts(voice, rate), [0.5, 3.0])
        errors = asrcompare.start_error([0.55, 2.9, 4.0], [0.5, 3.0])
        self.assertEqual([round(e, 2) for e in errors], [0.05, -0.1])
        self.assertNotIn("este", asrcompare.FILLERS)                              # an ordinary word too
        for name in ("hear.py", "checkcuts.py", "hunt_fillers.py"):               # every script that picks an engine offers it
            self.assertIn('"parakeet"', (SCRIPTS / name).read_text("utf-8"))
        self.assertIn('choices=["whisper", "parakeet"]', (SCRIPTS / "transcribe.py").read_text("utf-8"))
        self.assertIn("Transcription engine:", (ROOT / "setup-template.md").read_text("utf-8"))

    def test_78_export_check(self):
        try:
            import numpy  # noqa: F401
        except ImportError:
            self.skipTest("numpy not installed")
        work = self.dir / "chk"
        work.mkdir()
        ff = lambda *args: subprocess.run(["ffmpeg", "-v", "error", "-y", *args], cwd=work, check=True)
        tag = "setparams=color_primaries=bt709:color_trc=bt709:colorspace=bt709"   # as the final export does
        tags = ["-color_primaries", "bt709", "-color_trc", "bt709", "-colorspace", "bt709"]
        ff("-f", "lavfi", "-i", "testsrc2=s=320x180:r=25:d=4", "-f", "lavfi", "-i", "sine=f=300:r=48000:d=4",
           "-vf", tag, "-c:v", "libx264", "-pix_fmt", "yuv420p", *tags, "-c:a", "aac", "clean.mp4")
        # a plain jump cut (one picture, then another) is not a flash
        ff("-f", "lavfi", "-i", "testsrc2=s=320x180:r=25:d=2", "-f", "lavfi", "-i", "smptebars=s=320x180:r=25:d=2",
           "-f", "lavfi", "-i", "sine=f=300:r=48000:d=4", "-filter_complex", f"[0:v][1:v]concat=n=2:v=1:a=0,{tag}[v]",
           "-map", "[v]", "-map", "2:a", "-c:v", "libx264", "-pix_fmt", "yuv420p", *tags, "-c:a", "aac", "jump.mp4")
        ff("-f", "lavfi", "-i", "testsrc2=s=320x180:r=25:d=4", "-f", "lavfi", "-i", "sine=f=300:r=48000:d=3.5",
           "-vf", "drawbox=enable='between(n,40,42)':color=black:t=fill,drawbox=enable='eq(n,70)':color=white:t=fill",
           "-af", "volume=enable='between(t,2,2.6)':volume=0", "-c:v", "libx264", "-pix_fmt", "yuv420p",
           "-c:a", "pcm_s16le", "bad.mov")
        run = lambda *args: subprocess.run([sys.executable, "-I", str(SCRIPTS / "checkexport.py"), *args], cwd=work,
                                          capture_output=True, text=True, encoding="utf-8")
        for good in ("clean.mp4", "jump.mp4"):
            r = run(good)
            self.assertEqual(r.returncode, 0, r.stdout)
            self.assertNotIn("FAIL", r.stdout)
            self.assertNotIn("WARN", r.stdout)
        bad = run("bad.mov")
        self.assertEqual(bad.returncode, 1)                                       # never delivered
        self.assertIn("black picture from 0:01.60", bad.stdout)                   # 3 black frames from frame 40
        self.assertIn("flash at 0:02.80 (frame 70)", bad.stdout)                  # the stray frame
        self.assertIn("picture 4.00 s but sound 3.50 s", bad.stdout)
        self.assertIn("digital silence from 0:02.0", bad.stdout)
        self.assertIn("colour tags missing", bad.stdout)
        self.assertIn("setparams=color_primaries=bt709", bad.stdout)               # advice that works on every FFmpeg
        self.assertIn("setparams=color_primaries=bt709", (ROOT / "SKILL.md").read_text("utf-8"))  # the export tags it
        self.assertTrue((work / "bad-check.txt").exists())
        sys.path.insert(0, str(SCRIPTS))
        import checkexport
        said = lambda words: {"segments": [{"words": [{"start": i * 0.4, "word": " " + w} for i, w in enumerate(words)]}]}
        lost = checkexport.missing_words(said(["hola", "hoy", "os", "enseño", "algo"]), said(["hola", "os", "enseño", "algo"]))
        self.assertEqual(lost, [(0.4, "hoy")])                                    # a word clipped at a cut

    def test_79_cut_edges_by_their_sound(self):
        try:
            import numpy as np
        except ImportError:
            self.skipTest("numpy not installed")
        sys.path.insert(0, str(SCRIPTS))
        import cutedges
        rate = cutedges.RATE
        x = np.random.default_rng(1).standard_normal(10 * rate).astype(np.float32) * 0.001     # room noise

        def word(a, b):
            n = int((b - a) * rate)
            x[int(a * rate):int(a * rate) + n] += 0.3 * np.sin(2 * np.pi * 220 * np.arange(n) / rate) * np.hanning(n) ** 0.3
        for a in (0.5, 1.1, 1.7, 3.2, 4.1, 5.0, 6.0):
            word(a, a + 0.3)
        word(3.0, 3.06)                                                           # a fragment of a removed word
        sound = cutedges.Sound(x)

        def plan_of(pieces):
            offsets, total = [], 0
            for a, b in pieces:
                offsets.append(total)
                total += b - a
            return {"fps": "25", "frames": pieces, "offsets": offsets, "total_frames": total}
        # 0-1.24 ends inside the word 1.1-1.4 (mostly outside); 3.00-3.64 opens on the fragment; 4.04-4.60 is clean;
        # 4.84-5.24 starts in silence and ends inside 5.0-5.3, mostly inside; 7.0-7.04 is a sliver
        plan = plan_of([[0, 31], [75, 91], [101, 115], [121, 131], [175, 176]])
        problems = cutedges.check(plan, sound)
        found = {(p["piece"], p["edge"]): p for p in problems}
        self.assertEqual(found[(0, "end")]["kind"], "ends mid-sound")
        self.assertLess(found[(0, "end")]["fix"], 1.1)                            # most of the word is outside: dropped whole
        self.assertEqual(found[(1, "start")]["kind"], "fragment")
        self.assertTrue(3.06 <= found[(1, "start")]["fix"] <= 3.2)                # the start moves into the gap after it
        self.assertNotIn((2, "start"), found)                                     # clean edges are left alone
        self.assertNotIn((2, "end"), found)
        self.assertGreater(found[(3, "end")]["fix"], 5.3)                         # mostly inside: kept whole
        self.assertEqual(found[(4, "both")]["kind"], "sliver")
        fixed = cutedges.apply_fixes(plan, problems)
        self.assertEqual(len(fixed["frames"]), 4)                                 # the sliver is gone
        self.assertEqual(fixed["offsets"][1], fixed["frames"][0][1] - fixed["frames"][0][0])  # offsets recounted
        self.assertEqual(fixed["total_frames"], sum(b - a for a, b in fixed["frames"]))
        self.assertEqual(cutedges.check(fixed, sound), [])                        # nothing left to fix

    def test_80_hook_check(self):
        try:
            import numpy as np
        except ImportError:
            self.skipTest("numpy not installed")
        sys.path.insert(0, str(SCRIPTS))
        import hookcheck
        rate = 16000
        picture = np.full(96 * 54, 120.0) + np.random.default_rng(0).standard_normal(96 * 54) * 30
        black = np.zeros(96 * 54)
        quiet_then_speech = np.concatenate([np.zeros(int(0.2 * rate)), 0.3 * np.ones(int(0.3 * rate))])
        speech_at_once = 0.3 * np.ones(int(0.5 * rate))
        caps = lambda start, words: [{"start": start, "end": start + 1, "words": words}]
        good_words = [(0.2, 0.5, "Tres"), (0.5, 0.8, "errores"), (0.8, 1.2, "que"), (3.5, 3.8, "luego")]
        fails, warns, opening = hookcheck.check(picture, quiet_then_speech, good_words, caps(0.2, good_words), sfx=[2.0])
        self.assertEqual((fails, warns), ([], []))
        self.assertEqual(opening, "Tres errores que")                              # the first 3 seconds, to judge
        late = [(1.2, 1.5, "Hola")]
        fails, warns, _ = hookcheck.check(picture, np.zeros(rate), late, caps(2.0, late))
        self.assertTrue(any("before the first word" in w for w in warns))           # silence before speaking
        self.assertTrue(any("nothing written on screen" in w for w in warns))       # nothing to read with the sound off
        _, warns, _ = hookcheck.check(picture, np.zeros(rate), late, caps(2.0, late), title_at=0.3)
        self.assertFalse(any("nothing written" in w for w in warns))                # a title counts
        bad = [(0.0, 0.3, "Hola")]
        fails, warns, _ = hookcheck.check(black, speech_at_once, bad, caps(0.0, bad), sfx=[0.1])
        self.assertTrue(any("first frame is black" in f for f in fails))
        self.assertTrue(any("clipped" in f for f in fails))
        self.assertTrue(any("lands on the first word" in w for w in warns))
        mix = self.dir / "sfx-mix.txt"
        mix.write_text("[1:a]adelay=2350|2350,volume=0.4[s0];[2:a]adelay=120|120[s1]", "utf-8")
        self.assertEqual(hookcheck.sfx_times(str(mix)), [0.12, 2.35])

    def test_81_ai_chat_window(self):
        sys.path.insert(0, str(SCRIPTS))
        import chatwindow
        said = "Mirad esto . Le pido a Claude que me resuma este correo . Y me dice lo importante . Así de rápido".split()
        t, words = 10.0, []
        for w in said:
            if w == ".":
                t += 0.6
                continue
            words.append([round(t, 2), round(t + 0.3, 2), w])
            t += 0.32
        captions = [{"start": words[0][0], "end": words[-1][1], "words": words}]
        when = lambda word: next(w[0] for w in words if w[2] == word)
        spec = {"app": "Claude", "start_say": "Le pido a Claude", "end_say": "Así de rápido",
                "messages": [{"role": "user", "text": "Resume este correo en tres puntos", "say": "me resuma"},
                             {"role": "assistant", "text": "Lo importante:\n- Reunión el lunes\n- Falta tu firma", "say": "me dice"},
                             {"role": "user", "text": "Gracias"}]}                       # no phrase: follows the answer
        style = {"theme": "light", "font": "sans-serif", "fontFile": "", "accentColor": "#FF4F8B",
                 "background": "#1B1033", "background2": "#0E2A47"}
        props, start, timeline, problems = chatwindow.build_props(spec, captions, 1920, 1080, 25, style)
        self.assertAlmostEqual(start, when("Le") - chatwindow.LEAD, places=3)
        user, answer, thanks = props["messages"]
        self.assertEqual(user["typeFrom"], round((when("me") - start - chatwindow.LEAD) * 25))   # a beat before it's said
        self.assertAlmostEqual(user["typeTo"] - user["typeFrom"], len(user["text"]) / 22 * 25, delta=1)  # 22 letters a second
        self.assertGreater(user["sent"], user["typeTo"])                                 # sent after the last letter
        self.assertGreaterEqual(answer["from"], user["sent"])                            # never answers before it's asked
        self.assertEqual(answer["answer"] - answer["from"], round(0.8 * 25))             # thinks, then answers
        self.assertGreater(thanks["typeFrom"], answer["answer"])                         # the next prompt follows the answer
        self.assertGreater(props["seconds"], (thanks["sent"] - 0) / 25)                  # long enough to read everything
        self.assertTrue(any("made longer" in p for p in problems))
        clicks = chatwindow.click_times(props)
        first, last = user["typeFrom"] / 25, user["sent"] / 25
        self.assertTrue(first <= clicks[0] and any(abs(c - last) < 0.001 for c in clicks))  # typing, then "enter"
        self.assertTrue(all(not (answer["answer"] / 25 < c < answer["answer"] / 25 + 1) for c in clicks))  # answers are silent
        with self.assertRaises(ValueError):
            chatwindow.build_props(dict(spec, messages=[{"role": "bot", "text": "x"}]), captions, 1920, 1080, 25, style)
        tsx = (SCRIPTS / "remotion" / "ChatWindow.tsx").read_text("utf-8")
        default_props = next(l for l in tsx.splitlines() if "defaultProps=" in l)
        self.assertIn("messages: []", default_props)                                    # no sample chat leaks in
        self.assertIn('warm: {', tsx)                                                   # the Claude-like theme exists
        self.assertIn('"warm"', (SCRIPTS / "chatwindow.py").read_text("utf-8"))           # and can be chosen
        self.assertIn("really answered", (SCRIPTS / "chatwindow.py").read_text("utf-8"))  # the answer is the real one
        for key in list(props) + list(user) + list(answer):
            self.assertRegex(tsx, rf"\b{key}\??:", key)                                # every prop is one it reads
        wav = self.dir / "chat-sfx.wav"
        chatwindow.write_clicks(props, str(wav))
        import wave
        with wave.open(str(wav)) as w:
            self.assertAlmostEqual(w.getnframes() / w.getframerate(), props["seconds"], delta=0.05)

    def test_82_tool_cards(self):
        sys.path.insert(0, str(SCRIPTS))
        import toolcards
        said = ("Hoy uso Claude con Gmail y noción para organizarme . " + "bla " * 20 + ". Claude me ayuda mucho . "
                + "bla " * 50 + ". Y vuelvo a Claude").split()
        t, words = 2.0, []
        for w in said:
            if w == ".":
                t += 0.5
                continue
            words.append([round(t, 2), round(t + 0.25, 2), w])
            t += 0.3
        flat = toolcards.flat_words([{"start": 0, "end": 1, "words": words}])
        tools = [{"name": "Claude", "logo": "logos/claude.png"}, {"name": "Gmail"}, {"name": "Notion", "say": ["noción"]}]
        groups = toolcards.plan_groups(tools, flat)
        self.assertEqual(len(groups), 2)
        first, second = groups
        self.assertEqual([i for _, i in first["cards"]], [0, 1, 2])                # named in a row: one stacked group
        claude = next(w[0] for w in words if w[2] == "Claude")
        self.assertAlmostEqual(first["cards"][0][0], claude - toolcards.LEAD, places=3)  # a beat before the word
        self.assertGreater(second["start"], first["start"] + 20)                  # the repeat 8 s later is skipped
        self.assertEqual([i for _, i in second["cards"]], [0])
        props = toolcards.group_props(first, tools, 1080, 1920, 25, {"accentColor": "#FF4F8B", "font": "x", "fontFile": ""})
        self.assertEqual(props["cards"][0]["logo"], "logos/claude.png")
        self.assertEqual(props["cards"][0]["frame"], 0)
        self.assertGreater(props["cards"][2]["frame"], props["cards"][1]["frame"])   # each on its own word
        # a card due while the group before is still showing waits for it to leave
        crowded = toolcards.plan_groups([{"name": "A"}, {"name": "B"}],
                                        [(1.0, "a"), (3.0, "b")], stack=1.5, hold=2.5)
        self.assertGreaterEqual(crowded[1]["start"], crowded[0]["end"] + toolcards.EXIT)
        tsx = (SCRIPTS / "remotion" / "ToolCard.tsx").read_text("utf-8")
        self.assertIn("cards: []", next(l for l in tsx.splitlines() if "defaultProps=" in l))
        for key in list(props) + list(props["cards"][0]):
            self.assertRegex(tsx, rf"\b{key}\??:", key)
        wav = self.dir / "pops.wav"
        toolcards.write_pops([0.5, 1.0], 2.0, str(wav))
        import wave
        with wave.open(str(wav)) as w:
            self.assertAlmostEqual(w.getnframes() / w.getframerate(), 2.0, delta=0.01)

    def test_83_web_page_numbers_before_after(self):
        sys.path.insert(0, str(SCRIPTS))
        import overlays
        said = ("Mirad esta noticia . Bajamos un poco . Y aquí está el titular . Con IA voy un cuarenta por ciento más "
                "rápido , ahorro tres horas y tengo el doble de ideas . Antes escribía esto y ahora lo pido así . Y fin").split()
        t, words = 1.0, []
        for w in said:
            if w in (".", ","):
                t += 0.5
                continue
            words.append([round(t, 2), round(t + 0.25, 2), w])
            t += 0.3
        caps = [{"start": 0, "end": 1, "words": words}]
        when = lambda word: next(w[0] for w in words if w[2] == word)
        # a web page: a box far down the page scrolls it into view first
        page = {"image": "pages/p.png", "imageWidth": 1440, "imageHeight": 2600, "url": "x.example",
                "start_say": "Mirad", "scroll": [{"to": 0.1, "say": "Bajamos"}],
                "highlight": [{"box": [50, 1490, 1340, 75], "say": "el titular"}]}
        timer = overlays.Timer(page, caps)
        body, last, timeline = overlays.browser_props(page, timer, 25, public=str(self.dir), width=1920, height=1080)
        box = body["boxes"][0]
        self.assertEqual(box["frame"], round((when("el") - timer.start - overlays.LEAD) * 25))
        stop = next(s for s in body["scroll"] if s["frame"] == box["frame"])     # the page scrolls to the box
        win_w, view_h = overlays.browser_view(1920, 1080)
        scale = win_w / 1440
        seen = stop["to"] * (2600 * scale - view_h)
        self.assertTrue(seen <= 1490 * scale and (1490 + 75) * scale <= seen + view_h)  # the box is in view
        plain = dict(page, highlight=[{"box": [50, 100, 600, 60], "say": "el titular"}], scroll=[])
        body2, _, _ = overlays.browser_props(plain, overlays.Timer(plain, caps), 25, public=str(self.dir))
        self.assertEqual(len(body2["scroll"]), 1)                                  # already in view: no extra scroll
        tsx = (SCRIPTS / "remotion" / "BrowserPage.tsx").read_text("utf-8")
        self.assertIn("p.width * 0.8", tsx)                                       # the window sizes overlays.py assumes
        self.assertIn("p.height * 0.84", tsx)
        self.assertIn("s * 1.4", tsx)
        # numbers: each tile on its own phrase, Spanish formatting, 2 to 4 tiles
        stats = {"start_say": "Con IA", "tiles": [{"value": 40, "suffix": " %", "label": "más rápido", "say": "un cuarenta"},
                                                  {"value": 1250.5, "decimals": 1, "label": "palabras", "say": "tres horas"}]}
        st_timer = overlays.Timer(stats, caps)
        body, _, timeline = overlays.stats_props(stats, st_timer, 25)
        self.assertLess(body["tiles"][0]["frame"], body["tiles"][1]["frame"])
        self.assertEqual(overlays.number_text(1250.5, 1), "1.250,5")
        self.assertEqual(overlays.number_text(40, 0, "", " %"), "40 %")
        with self.assertRaises(ValueError):
            overlays.stats_props(dict(stats, tiles=stats["tiles"][:1]), overlays.Timer(stats, caps), 25)
        # before and after: the sweep on its phrase
        ba = {"start_say": "Antes escribía", "reveal_say": "ahora lo pido", "before": {"label": "Antes", "text": "Escribe un post"},
              "after": {"label": "Después", "text": "Escribe un post de 150 palabras"}}
        ba_timer = overlays.Timer(ba, caps)
        body, _, _ = overlays.beforeafter_props(ba, ba_timer, 25)
        self.assertEqual(body["reveal"], round((when("ahora") - ba_timer.start - overlays.LEAD) * 25))
        with self.assertRaises(ValueError):
            overlays.beforeafter_props(dict(ba, after={}), overlays.Timer(ba, caps), 25)
        # checklist: items appear on their phrases, plain 1-2-3 when no text, 2 to 5 items
        cl = {"start_say": "Con IA", "items": [{"say": "tres horas"}, {"text": "Ideas", "say": "el doble"}]}
        cl_timer = overlays.Timer(cl, caps)
        body, _, timeline = overlays.checklist_props(cl, cl_timer, 25)
        self.assertEqual(body["items"][0]["frame"], round((when("tres") - cl_timer.start - overlays.LEAD) * 25))
        self.assertLess(body["items"][0]["frame"], body["items"][1]["frame"])
        self.assertEqual((body["items"][0]["text"], body["items"][1]["text"]), ("", "Ideas"))
        self.assertEqual(timeline[0][1], "1")
        with self.assertRaises(ValueError):
            overlays.checklist_props(dict(cl, items=cl["items"][:1]), overlays.Timer(cl, caps), 25)
        with self.assertRaises(ValueError):
            overlays.checklist_props(dict(cl, items=cl["items"] * 3), overlays.Timer(cl, caps), 25)
        self.assertEqual(body["doneText"], "")                                    # no stamp unless asked for
        stamped = dict(cl, done="HECHO", done_say="el doble")
        body, _, timeline = overlays.checklist_props(stamped, overlays.Timer(stamped, caps), 25)
        self.assertEqual((body["doneText"], body["doneFrame"]), ("HECHO", body["items"][1]["frame"]))
        self.assertEqual(overlays.checklist_props(dict(cl, done=True), overlays.Timer(cl, caps), 25)[0]["doneText"], "DONE")
        self.assertEqual(overlays.TEMPLATES["checklist"], "Checklist")
        # steps: 3 to 6, each lighting up on its phrase
        sp = {"start_say": "Con IA", "steps": [{"label": "Uno", "say": "tres horas"}, {"label": "Dos", "say": "el doble"},
                                              {"label": "Tres", "say": "Antes"}]}
        sp_timer = overlays.Timer(sp, caps)
        body, _, timeline = overlays.steps_props(sp, sp_timer, 25)
        self.assertEqual(body["steps"][0]["frame"], round((when("tres") - sp_timer.start - overlays.LEAD) * 25))
        self.assertEqual([s["label"] for s in body["steps"]], ["Uno", "Dos", "Tres"])
        self.assertTrue(body["steps"][0]["frame"] < body["steps"][1]["frame"] < body["steps"][2]["frame"])
        for bad in (sp["steps"][:2], sp["steps"] * 3):
            with self.assertRaises(ValueError):
                overlays.steps_props(dict(sp, steps=bad), overlays.Timer(sp, caps), 25)
        self.assertEqual(overlays.TEMPLATES["steps"], "ProgressSteps")
        # lower third: a name is required; quote: the author comes on its phrase, after the words
        lt = {"name": "Ana Pérez", "role": "Directora de IA", "start_say": "Con IA"}
        body, last, _ = overlays.lowerthird_props(lt, overlays.Timer(lt, caps), 25)
        self.assertEqual((body["name"], body["role"]), ("Ana Pérez", "Directora de IA"))
        self.assertGreaterEqual(overlays.Timer(lt, caps).length(lt, last), 3.0)
        with self.assertRaises(ValueError):
            overlays.lowerthird_props(dict(lt, name=" "), overlays.Timer(lt, caps), 25)
        qt = {"quote": "Con IA voy más rápido", "author": "Yo", "start_say": "Con IA", "author_say": "doble"}
        qt_timer = overlays.Timer(qt, caps)
        body, _, _ = overlays.quote_props(qt, qt_timer, 25)
        self.assertEqual(body["authorFrame"], round((when("doble") - qt_timer.start - overlays.LEAD) * 25))
        self.assertGreater(body["wordFrames"], 0)
        plain = overlays.quote_props(dict(qt, author_say=None), overlays.Timer(qt, caps), 25)[0]
        self.assertGreater(plain["authorFrame"], plain["wordFrames"])           # no phrase: after the quote is read
        with self.assertRaises(ValueError):
            overlays.quote_props(dict(qt, quote=""), overlays.Timer(qt, caps), 25)
        self.assertEqual((overlays.TEMPLATES["lowerthird"], overlays.TEMPLATES["quote"]), ("LowerThird", "QuoteCard"))
        # countdown: from N down to 1 at the given pace, then the word; ring: one value out of a maximum
        cdspec = {"from": 3, "every": 1.0, "go": "¡YA!", "start_say": "Con IA"}
        body, last, _ = overlays.countdown_props(cdspec, overlays.Timer(cdspec, caps), 25)
        self.assertEqual([n["text"] for n in body["numbers"]], ["3", "2", "1", "¡YA!"])
        self.assertEqual(body["numbers"][1]["frame"] - body["numbers"][0]["frame"], 25)
        self.assertEqual(len(overlays.countdown_props(dict(cdspec, go=""), overlays.Timer(cdspec, caps), 25)[0]["numbers"]), 3)
        for bad in ({"from": 1}, {"from": 11}, {"every": 5}):
            with self.assertRaises(ValueError):
                overlays.countdown_props(dict(cdspec, **bad), overlays.Timer(cdspec, caps), 25)
        rg = {"value": 80, "suffix": " %", "label": "de acierto", "start_say": "Con IA", "say": "tres horas"}
        rg_timer = overlays.Timer(rg, caps)
        body, _, timeline = overlays.ring_props(rg, rg_timer, 25)
        self.assertEqual(body["frame"], round((when("tres") - rg_timer.start - overlays.LEAD) * 25))
        self.assertEqual((body["value"], body["max"]), (80.0, 100.0))
        self.assertIn("80 %", timeline[0][1])
        for bad in ({"value": 120}, {"max": 0}):
            with self.assertRaises(ValueError):
                overlays.ring_props(dict(rg, **bad), overlays.Timer(rg, caps), 25)
        with self.assertRaises(ValueError):
            overlays.ring_props({"start_say": "Con IA"}, overlays.Timer(rg, caps), 25)
        self.assertEqual((overlays.TEMPLATES["countdown"], overlays.TEMPLATES["ring"]), ("Countdown", "ProgressRing"))
        # bar chart: each bar on its phrase, 2 to 5, no negatives, max not below the biggest bar
        bc = {"start_say": "Con IA", "suffix": " h", "bars": [{"label": "Antes", "value": 10, "say": "tres horas"},
                                                           {"label": "IA", "value": 3, "say": "doble"}]}
        bc_timer = overlays.Timer(bc, caps)
        body, _, timeline = overlays.barchart_props(bc, bc_timer, 25)
        self.assertEqual(body["bars"][0]["frame"], round((when("tres") - bc_timer.start - overlays.LEAD) * 25))
        self.assertEqual(body["max"], 10.0)                                       # the biggest value if "max" is left out
        self.assertEqual(timeline[0][1], "Antes: 10 h")
        for bad in (dict(bc, bars=bc["bars"][:1]), dict(bc, bars=bc["bars"] * 3), dict(bc, max=5),
                    dict(bc, bars=[{"label": "x", "value": -1}] * 2), dict(bc, bars=[{"label": "x"}] * 2)):
            with self.assertRaises(ValueError):
                overlays.barchart_props(bad, overlays.Timer(bc, caps), 25)
        # key phrase and subscribe button
        hl = {"text": "Esto es clave", "start_say": "Con IA", "seconds": 2.5}
        body, last, _ = overlays.highlight_props(hl, overlays.Timer(hl, caps), 25)
        self.assertEqual(overlays.Timer(hl, caps).length(hl, last), 2.5)         # the length asked for is kept
        for bad in ({"text": " "}, {"top": 1.5}):
            with self.assertRaises(ValueError):
                overlays.highlight_props(dict(hl, **bad), overlays.Timer(hl, caps), 25)
        sb = {"sub": "para más vídeos", "done_text": "Suscrito", "start_say": "Con IA"}
        body, _, timeline = overlays.subscribe_props(sb, overlays.Timer(sb, caps), 25)
        self.assertEqual((body["text"], body["doneText"]), ("Suscríbete", "Suscrito"))   # a default label
        self.assertEqual(len(timeline), 2)                                        # the press is in the timeline
        self.assertEqual(len(overlays.subscribe_props(dict(sb, done_text=""), overlays.Timer(sb, caps), 25)[2]), 1)
        self.assertEqual((overlays.TEMPLATES["barchart"], overlays.TEMPLATES["highlight"], overlays.TEMPLATES["subscribe"]),
                         ("BarChart", "KeyPhrase", "SubscribeReminder"))
        # chapter title: a title is required, number and label optional; notifications: 2 to 8, each with a text
        chs = {"number": 2, "label": "Capítulo", "title": "Tres ejemplos", "start_say": "Con IA"}
        body, _, timeline = overlays.chapter_props(chs, overlays.Timer(chs, caps), 25)
        self.assertEqual((body["number"], body["label"], body["title"]), ("2", "Capítulo", "Tres ejemplos"))
        self.assertEqual(timeline[0][1], "Capítulo 2 Tres ejemplos")
        self.assertEqual(overlays.chapter_props({"title": "Solo título", "start_say": "Con IA"},
                                                overlays.Timer(chs, caps), 25)[0]["number"], "")
        long_timer = overlays.Timer(chs, caps)
        overlays.chapter_props(dict(chs, title="x" * 70), long_timer, 25)
        self.assertTrue(long_timer.problems)                                      # a very long title is flagged
        with self.assertRaises(ValueError):
            overlays.chapter_props(dict(chs, title=" "), overlays.Timer(chs, caps), 25)
        nt = {"start_say": "Con IA", "notifications": [{"app": "Gmail", "text": "Factura", "say": "tres horas"},
                                                      {"app": "Slack", "text": "Listo", "say": "doble"}]}
        nt_timer = overlays.Timer(nt, caps)
        body, _, timeline = overlays.notify_props(nt, nt_timer, 25)
        self.assertEqual(body["notifications"][0]["frame"], round((when("tres") - nt_timer.start - overlays.LEAD) * 25))
        self.assertEqual(timeline[0][1], "Gmail: Factura")
        for bad in (nt["notifications"][:1], nt["notifications"] * 5, [{"app": "x", "text": " "}] * 2):
            with self.assertRaises(ValueError):
                overlays.notify_props(dict(nt, notifications=bad), overlays.Timer(nt, caps), 25)
        self.assertEqual((overlays.TEMPLATES["chapter"], overlays.TEMPLATES["notify"]), ("ChapterTitle", "Notifications"))
        # picture in picture: exactly one of image / video, the right extension, a known corner, a sane size
        pp = {"image": "pip/a.png", "start_say": "Con IA"}
        body, _, _ = overlays.pip_props(pp, overlays.Timer(pp, caps), 25, public=str(self.dir))
        self.assertEqual((body["kind"], body["corner"], body["size"]), ("image", "top-right", 0.32))
        self.assertEqual(overlays.pip_props({"video": "pip/a.MP4", "video_start": 2, "start_say": "Con IA"},
                                            overlays.Timer(pp, caps), 25)[0]["videoStart"], 2.0)
        missing = overlays.Timer(pp, caps)
        overlays.pip_props(pp, missing, 25, public=str(self.dir))
        self.assertTrue(missing.problems)                                         # the file isn't in the public folder
        for bad in ({"image": "a.png", "video": "b.mp4"}, {}, {"image": "a.mp4"}, {"video": "a.png"}, dict(pp, corner="middle"),
                    dict(pp, size=0.9), dict(pp, ratio=10)):
            with self.assertRaises(ValueError):
                overlays.pip_props(dict(bad, start_say="Con IA"), overlays.Timer(pp, caps), 25)
        self.assertEqual(overlays.TEMPLATES["pip"], "PictureInPicture")
        for name, props in (("PictureInPicture", ("src", "kind", "corner", "size", "ratio", "label", "videoStart")),
                            ("ChapterTitle", ("title", "number", "label")),
                            ("Notifications", ("notifications", "app", "text", "frame")),
                            ("BarChart", ("bars", "label", "value", "frame", "max", "decimals", "prefix", "suffix")),
                            ("KeyPhrase", ("text", "top")),
                            ("SubscribeReminder", ("text", "sub", "doneText", "pressFrame")),
                            ("Countdown", ("numbers", "text", "frame", "everyFrames")),
                            ("ProgressRing", ("value", "max", "decimals", "prefix", "suffix", "label", "frame")),
                            ("LowerThird", ("name", "role", "top")),
                            ("QuoteCard", ("quote", "author", "authorFrame", "wordFrames")),
                            ("ProgressSteps", ("steps", "label", "frame", "title")),
                            ("Checklist", ("items", "text", "frame", "title", "doneText", "doneFrame")),
                            ("StatTiles", ("tiles", "value", "decimals", "prefix", "suffix", "label", "frame")),
                            ("BeforeAfter", ("before", "after", "reveal", "revealFrames", "label", "text", "image")),
                            ("BrowserPage", ("image", "url", "pageWidth", "pageHeight", "scroll", "boxes", "to"))):
            tsx = (SCRIPTS / "remotion" / f"{name}.tsx").read_text("utf-8")
            for key in props:
                self.assertRegex(tsx, rf"\b{key}\??:", f"{name}: {key}")
        try:
            from PIL import Image, ImageDraw
        except ImportError:
            Image = None
        if Image is not None:                                                     # a rough box is fitted to what's inside
            shot = self.dir / "shot.png"
            im = Image.new("RGB", (1440, 600), "white")
            ImageDraw.Draw(im).rectangle([61, 196, 909, 233], fill="black")       # a heading's ink
            im.save(shot)
            self.assertEqual(overlays.fit_box(str(shot), [50, 190, 1340, 75]), [61, 196, 849, 38])
            self.assertIsNone(overlays.fit_box(str(shot), [1000, 400, 300, 100]))  # nothing inside: left as given
        tsx = (SCRIPTS / "remotion" / "BrowserPage.tsx").read_text("utf-8")
        self.assertIn("4000px rgba", tsx)                                          # the rest of the page dims
        png = self.dir / "tiny.png"
        png.write_bytes(bytes.fromhex("89504e470d0a1a0a0000000d49484452") + (1440).to_bytes(4, "big") + (2600).to_bytes(4, "big"))
        self.assertEqual(overlays.png_size(str(png)), (1440, 2600))              # a screenshot's size from its header

    def test_84_reusable_word_fixes(self):
        sys.path.insert(0, str(SCRIPTS))
        import wordfixes
        saved = self.dir / "personal-fixes.json"
        self.assertEqual(wordfixes.read(str(saved)), {})                                  # no list yet: nothing
        self.assertIsNone(wordfixes.add("cupillon", "goupillon", str(saved)))
        self.assertIsNone(wordfixes.add("sefora", "Sephora", str(saved)))
        self.assertEqual(wordfixes.add("Cupillon", "Goupillon", str(saved)), "goupillon")  # replaced, case ignored
        self.assertEqual(sorted(wordfixes.read(str(saved)).values()), ["Goupillon", "Sephora"])
        for bad in (("", "x"), ("x", ""), ("Hola", "Hola")):                             # nothing to fix: refused
            with self.assertRaises(ValueError):
                wordfixes.add(*bad, path=str(saved))
        self.assertEqual(saved.read_text("utf-8").count("cupillon") + saved.read_text("utf-8").count("Cupillon"), 1)
        capitals = self.dir / "capitals.json"                                            # only the capitals are wrong
        wordfixes.add("chatgpt", "ChatGPT", str(capitals))
        (self.dir / "gpt.json").write_text(json.dumps({"segments": [{"words": [
            {"word": " Uso", "start": 0.1, "end": 0.4}, {"word": " chatgpt,", "start": 0.4, "end": 1.2}]}]}), "utf-8")
        script("captions.py", "gpt.json", "--on-cut", "--length", "2", "--font", "Arial", "--personal-fixes", capitals,
               "--out", "gpt.ass", cwd=self.dir)
        self.assertIn("Uso ChatGPT,", (self.dir / "gpt.ass").read_text("utf-8-sig"))
        # the video's own pair wins over the saved one
        merged = wordfixes.load({"sefora": "SEPHORA"}, str(saved))
        self.assertEqual(merged["sefora"], "SEPHORA")
        self.assertIn("cupillon", [k.lower() for k in merged])
        # a vocabulary for Whisper: the right spellings once each, capped; Parakeet gets none
        words = {"a": "Sephora", "b": "sephora", "c": "Glow Serum|", "d": "goupillon"}
        self.assertEqual(wordfixes.vocabulary(words), "Sephora, Glow Serum, goupillon")
        self.assertEqual(len(wordfixes.vocabulary({str(i): f"w{i}" for i in range(100)}, limit=40).split(", ")), 40)
        self.assertEqual(wordfixes.hint_for("whisper", None, words), "Sephora, Glow Serum, goupillon")
        self.assertEqual(wordfixes.hint_for("whisper", "mi prompt", words), "mi prompt")   # an explicit prompt wins
        self.assertIsNone(wordfixes.hint_for("parakeet", None, words))
        self.assertIsNone(wordfixes.hint_for("whisper", None, {}))
        self.assertTrue(wordfixes.remove("CUPILLON", str(saved)))
        self.assertFalse(wordfixes.remove("cupillon", str(saved)))
        # captions: the saved list is applied to a video with no --fix, and can be left out
        (self.dir / "tr2.json").write_text(json.dumps({"segments": [{"words": [
            {"word": " Mi", "start": 0.0, "end": 0.2}, {"word": " cupillon", "start": 0.2, "end": 0.7},
            {"word": " de", "start": 0.7, "end": 0.8}, {"word": " Sefora.", "start": 0.8, "end": 1.4}]}]}), "utf-8")
        wordfixes.add("cupillon", "goupillon", str(saved))
        wordfixes.add("sefora", "Sephora", str(saved))
        common = ["captions.py", "tr2.json", "--font", "DejaVu Sans", "--width", "540", "--height", "960", "--size", "40",
                  "--margin-v", "260", "--on-cut", "--length", "2", "--personal-fixes", str(saved), "--out", "p.ass"]
        out = script(*common, cwd=self.dir)
        caps = json.loads((self.dir / "p.json").read_text("utf-8"))
        self.assertEqual(" ".join(c["text"] for c in caps), "Mi goupillon de Sephora.")
        self.assertIn("saved word fixes", out)
        self.assertAlmostEqual(caps[0]["words"][1][0], 0.2, places=2)                       # the word keeps its time
        script(*common, "--no-personal-fixes", cwd=self.dir)
        caps = json.loads((self.dir / "p.json").read_text("utf-8"))
        self.assertEqual(" ".join(c["text"] for c in caps), "Mi cupillon de Sefora.")       # switched off
        (self.dir / "own.json").write_text(json.dumps({"sefora": "SEPHORA"}), "utf-8")
        script(*common, "--fix", "own.json", cwd=self.dir)
        caps = json.loads((self.dir / "p.json").read_text("utf-8"))
        self.assertEqual(" ".join(c["text"] for c in caps), "Mi goupillon de SEPHORA.")      # the video's own wins
        cli = lambda *a: subprocess.run([sys.executable, "-I", str(SCRIPTS / "wordfixes.py"), *a], cwd=self.dir,
                                       capture_output=True, text=True, encoding="utf-8")
        self.assertIn('"cupillon" -> "goupillon"', cli("list", "--file", str(saved)).stdout)
        self.assertNotEqual(cli("add", "solo", "--file", str(saved)).returncode, 0)          # two words needed
        for name in ("SKILL.md",):
            self.assertIn("wordfixes.py", (ROOT / name).read_text("utf-8"))                  # the instructions mention it

    def test_85_freckles_calmed_not_removed(self):
        try:
            import cv2
            import numpy as np
        except ImportError:
            self.skipTest("OpenCV or numpy not installed")
        sys.path.insert(0, str(SCRIPTS / "retouch"))
        import settings
        import spots
        h, w = 700, 900
        luma = np.full((h, w), 190, np.float32) + np.random.default_rng(0).normal(0, 1.5, (h, w)).astype(np.float32)
        brow = np.zeros((h, w), np.uint8)
        cv2.ellipse(brow, (450, 200), (150, 22), 0, 0, 360, 255, -1)         # the brow's outline
        cv2.ellipse(luma, (450, 200), (150, 12), 0, 0, 360, 80, -1)          # its dark hairs
        for x in (330, 400, 470, 540):
            cv2.line(luma, (x, 170), (x + 12, 182), 100, 2)                  # single hairs poking out above it
        for x, y in ((340, 290), (420, 305), (500, 285), (445, 235), (200, 450)):
            cv2.circle(luma, (x, y), 5, 140, -1)                             # freckles; (445, 235) is just under the brow
        cv2.circle(luma, (700, 400), 8, 70, -1)                              # a mole: bigger and much darker
        luma[300:340, 580:700] = 90                                          # an eye
        near = lambda m, x, y: float(m[y - 2:y + 3, x - 2:x + 3].max())
        keep = spots.brow_hair_keep(luma, brow, 14, 700)
        self.assertGreater(near(keep, 450, 200), 0.9)                         # the brow's hairs stay sharp
        self.assertGreater(near(keep, 336, 176), 0.9)                         # and so do the strays above it
        self.assertLess(near(keep, 445, 235), 0.1)                            # a freckle under it is skin, not a hair
        old = cv2.GaussianBlur(luma, (0, 0), 10) - luma > 14                  # the old rule took it for one
        zone = cv2.dilate(brow, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (21, 21))) > 0
        old_keep = cv2.dilate(((old & zone).astype(np.uint8)) * 255, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5)))
        self.assertGreater(near(old_keep, 445, 235), 0)
        skin = np.ones((h, w), np.float32)
        exclude = np.zeros((h, w), bool)
        exclude[300:340, 580:700] = True
        exclude |= (cv2.dilate(brow, np.ones((25, 25), np.uint8)) > 0) | (keep > 0.2)
        mask = spots.spot_mask(luma, skin, exclude, 700)
        for x, y in ((340, 290), (420, 305), (500, 285), (445, 235), (200, 450)):
            self.assertGreater(near(mask, x, y), 0.9, (x, y))                  # every freckle is in the spot mask
        for x, y, what in ((700, 400, "mole"), (450, 200, "brow"), (640, 320, "eye"), (100, 600, "skin")):
            self.assertLess(near(mask, x, y), 0.05, what)                      # the mole, brow, eye and plain skin are not
        far = spots.spot_mask(luma, skin, exclude, 120)                        # a small, distant face: a 10 px dot isn't a freckle
        self.assertLess(near(far, 340, 290), 0.1)
        self.assertEqual(spots.spot_mask(np.full((h, w), 190, np.float32), skin, exclude, 700).max(), 0)  # nothing to find
        # the settings
        self.assertEqual((settings.DEFAULTS["spot_calm"], settings.DEFAULTS["spot_contrast"]), (0, 14))
        here = os.getcwd()
        try:
            os.chdir(self.dir)
            Path("retouch.json").write_text(json.dumps({"spot_calm": 1.4}), "utf-8")
            with self.assertRaises(SystemExit):
                settings.load()
            Path("retouch.json").write_text(json.dumps({"spot_calm": 0}), "utf-8")
            self.assertEqual(settings.load()["spot_calm"], 0)
            Path("retouch.json").unlink()
        finally:
            os.chdir(here)
        # the filter calms a freckle by about half, and leaves a mole alone (the mask says where)
        work = self.dir / "freckles"
        work.mkdir()
        frame = np.full((960, 540, 3), (150, 170, 215), np.uint8)
        for x, y in ((150, 300), (260, 420)):
            cv2.circle(frame, (x, y), 6, (95, 120, 170), -1)
        cv2.circle(frame, (300, 700), 9, (50, 70, 110), -1)
        ycc = cv2.cvtColor(frame, cv2.COLOR_BGR2YCrCb)
        full = spots.spot_mask(ycc[..., 0].astype(np.float32), np.ones((960, 540), np.float32), np.zeros((960, 540), bool), 700)

        def gray_video(name, plane):
            p = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "gray", "-s", "540x960", "-r", "25",
                                  "-i", "-", "-c:v", "ffv1", name], cwd=work, stdin=subprocess.PIPE)
            for _ in range(3):
                p.stdin.write(plane.tobytes())
            p.stdin.close()
            p.wait()
        gray_video("skin.mkv", np.full((960, 540), 200, np.uint8))
        gray_video("teeth.mkv", np.zeros((960, 540), np.uint8))
        gray_video("strong.mkv", np.zeros((960, 540), np.uint8))
        gray_video("spots.mkv", (full * 0.55 * 255).astype(np.uint8))
        raw = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", "540x960", "-r", "25",
                                "-i", "-", "-c:v", "libx264", "-crf", "0", "-pix_fmt", "yuv444p", "clean.mp4"],
                               cwd=work, stdin=subprocess.PIPE)
        for _ in range(3):
            raw.stdin.write(frame.tobytes())
        raw.stdin.close()
        raw.wait()
        run(["ffmpeg", "-v", "error", "-y", "-i", "clean.mp4", "-i", "skin.mkv", "-i", "teeth.mkv", "-i", "strong.mkv",
             "-i", "spots.mkv", filter_flag(), SCRIPTS / "retouch" / "retouch.txt", "-map", "[v]", "-frames:v", "1",
             "-pix_fmt", "yuv444p", "-c:v", "libx264", "-crf", "0", "out.mp4"], cwd=work)

        def contrast(path, x, y):
            data = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-frames:v", "1", "-vf", "format=gray", "-f",
                                   "rawvideo", "-"], cwd=work, capture_output=True).stdout
            a = np.frombuffer(data, np.uint8).reshape(960, 540).astype(float)
            return a[100:140, 100:140].mean() - a[y, x]
        before, after = contrast("clean.mp4", 150, 300), contrast("out.mp4", 150, 300)
        self.assertTrue(0.3 * before < after < 0.7 * before, (before, after))      # about half the contrast, not gone
        self.assertGreater(contrast("out.mp4", 300, 700), 0.9 * contrast("clean.mp4", 300, 700))  # the mole is untouched
        text = (SCRIPTS / "retouch" / "retouch-blur.txt").read_text("utf-8")
        self.assertIn("[4:v]format=gray[pm]", text)                               # spots are input 4 ...
        self.assertIn("[5:v]format=gray[bm]", text)                               # ... and the background mask moves to 5

    def test_38_the_skill_loads_when_asked_to_update_it(self):
        head = (ROOT / "SKILL.md").read_text("utf-8").split("---")[1]
        description = head.split("description:", 1)[1].lower()
        for phrase in ("update", "actualiza", "version"):
            self.assertIn(phrase, description)

    def test_39_reports_remove_personal_details_and_build_links(self):
        sys.path.insert(0, str(SCRIPTS))
        import report
        home, user = "C:\\Users\\maria", "maria"
        details = "Saw: the skin is not soft at 3:32.\nFile: C:\\Users\\maria\\video-work\\clip\\skin.mkv\nAsked by Maria."
        title, body, links = report.build("bug", "Skin not softened", details,
                                          {"github_repo": "owner/repo", "email": ""}, home=home, user=user)
        self.assertNotIn("maria", body.lower())
        self.assertIn("~\\video-work", body)
        self.assertIn("Skill version", body)
        self.assertTrue(title.startswith("[Bug] "))
        self.assertIn("https://github.com/owner/repo/issues/new?template=bug.md", links["github"])
        self.assertNotIn("email", links)                        # no address set: no email link
        _, _, with_email = report.build("idea", "Music", "a long idea " * 1000, {"github_repo": "owner/repo", "email": "a@b.c"},
                                        home=home, user=user)
        self.assertTrue(with_email["email"].startswith("mailto:a@b.c?subject="))
        self.assertIn("template=improvement.md", with_email["github"])
        self.assertLess(len(with_email["github"]), 30000)       # very long reports are cut in the link

    def test_36_update_refuses_to_touch_a_repository(self):
        home = self.dir / "upd4"
        clone = home / "clone"
        shutil.copytree(ROOT, clone / "video-editor", ignore=shutil.ignore_patterns("__pycache__"))
        (clone / ".git").mkdir()
        (clone / "video-editor" / "VERSION").write_text("1.0.0\n", "utf-8")
        result = self._update(clone / "video-editor", home, check=False)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("git pull", result.stdout + result.stderr)
        self.assertEqual((clone / "video-editor" / "VERSION").read_text("utf-8").strip(), "1.0.0")
        self.assertFalse((home / "backups").exists())

    def test_40_broll_finds_the_product_and_the_moment(self):
        folder = self.dir / "broll" / "kit"
        (folder / "Haus Labs").mkdir(parents=True, exist_ok=True)
        try:
            from PIL import Image
            have_pillow = True
            Image.new("RGB", (400, 600), (230, 200, 180)).save(folder / "Glow-Serum_front.jpg")
            Image.new("RGB", (500, 500), (200, 160, 140)).save(folder / "Haus Labs" / "corrector-líquido.png")
            Image.new("RGB", (300, 300), (90, 90, 90)).save(folder / "IMG_2041.jpg")
        except ImportError:
            have_pillow = False
            for name in ("Glow-Serum_front.jpg", "Haus Labs/corrector-líquido.png", "IMG_2041.jpg"):
                (folder / name).write_bytes(b"not decoded without Pillow")
        run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "testsrc2=s=360x640:r=30:d=2", "-c:v", "libx264",
             "-preset", "ultrafast", str(folder / "labial rojo swatch.mp4")])
        work = self.dir / "broll"
        out = script("broll.py", "index", "kit", cwd=work)
        index = json.loads((work / "broll-index.json").read_text("utf-8"))
        kinds = {e["file"]: e["kind"] for e in index["files"]}
        self.assertEqual(kinds["labial rojo swatch.mp4"], "clip")
        self.assertEqual(len(kinds), 4)
        self.assertIn("haus", next(e["words"] for e in index["files"] if e["file"].startswith("Haus Labs")))
        self.assertEqual(next(e["words"] for e in index["files"] if e["file"] == "IMG_2041.jpg"), [])  # camera name
        self.assertAlmostEqual(next(e["seconds"] for e in index["files"] if e["kind"] == "clip"), 2.0, delta=0.1)
        self.assertIn("camera names", out)
        if have_pillow:
            self.assertTrue((work / "broll-sheet.png").exists())
        captions = [
            {"start": 0.5, "end": 2.0, "text": "", "words": [[0.5, 0.8, "me"], [0.8, 1.2, "encanta"], [1.2, 1.5, "el"],
                                                            [1.5, 1.8, "Glow"], [1.8, 2.0, "Sérum."]]},
            {"start": 3.0, "end": 4.5, "text": "", "words": [[3.0, 3.2, "y"], [3.4, 3.9, "labiales"], [3.9, 4.3, "rojos,"]]},
            {"start": 5.0, "end": 6.0, "text": "", "words": [[5.2, 5.7, "corrector"], [5.7, 5.8, "de"], [5.8, 6.0, "Haus"]]},
            {"start": 7.0, "end": 8.0, "text": "", "words": [[7.0, 7.4, "otra"], [7.4, 7.6, "vez"], [7.6, 7.9, "glow"],
                                                            [7.9, 8.0, "serum"]]}]
        (work / "captions.json").write_text(json.dumps(captions), "utf-8")
        script("broll.py", "match", "--product", "Glow Serum", "--product", "labial rojo", "--product", "Haus Labs corrector",
               "--product", "Vitamin C", cwd=work)
        found = {m["product"]: m for m in json.loads((work / "broll-matches.json").read_text("utf-8"))}
        self.assertEqual(found["Glow Serum"]["first_mention"], 1.5)               # accents ignored
        self.assertEqual(found["Glow Serum"]["mentions"], [1.5, 7.6])             # every time it's said
        self.assertEqual(found["Glow Serum"]["candidates"][0]["file"], "Glow-Serum_front.jpg")
        self.assertEqual(found["labial rojo"]["first_mention"], 3.4)              # plurals count
        self.assertEqual(found["labial rojo"]["candidates"][0]["kind"], "clip")
        self.assertEqual(found["Haus Labs corrector"]["mention_match"], "partial")  # said in another order
        self.assertEqual(found["Haus Labs corrector"]["candidates"][0]["file"], "Haus Labs/corrector-líquido.png")
        self.assertIsNone(found["Vitamin C"]["first_mention"])
        self.assertEqual(found["Vitamin C"]["candidates"], [])                    # no look-alike suggested

    def test_41_pop_in_goes_beside_the_temple_and_never_over_the_hand(self):
        sys.path.insert(0, str(SCRIPTS))
        import popplace
        W, H = 1080, 1920
        face = {"left": 300, "right": 900, "top": 500, "temple_y": 700}   # more room on the left (300) than right (180)

        def box(props, aspect=1.2, label=0):
            x = props["margin"] if props["side"] == "left" else W - props["margin"] - props["size"]
            return (x, props["top"], x + props["size"], props["top"] + props["size"] * aspect + label)

        props, notes = popplace.place(face, [], W, H, 1.2)
        self.assertEqual(props["side"], "left")
        b = box(props)
        self.assertLessEqual(b[2], face["left"])                          # beside the face, not on it
        self.assertAlmostEqual((b[1] + b[3]) / 2, face["temple_y"], delta=2)  # centred at the temples
        # a hand holding a product up on the left, at temple height: lifted above it, or moved, never over it
        hand = popplace.hand_zone([(80, 1100), (260, 1100), (80, 1300), (260, 1300)], W, H)
        props, notes = popplace.place(face, [hand], W, H, 1.2)
        self.assertIsNotNone(props)
        self.assertFalse(popplace.overlaps(box(props), hand))
        self.assertTrue(notes)                                            # it says what it did
        # hands on both sides, all the way up: no room, so it says to skip
        walls = [(0, 0, 300, H), (900, 0, W, H)]
        props, notes = popplace.place(face, walls, W, H, 1.2)
        self.assertIsNone(props)
        self.assertIn("skip", notes[-1])
        # the name under the picture is dropped when only the picture fits
        tight = [(0, 420, 300, H)]                                        # room for a small picture, not for its name
        props, notes = popplace.place(face, tight, W, H, 1.2, label=True)
        self.assertIsNotNone(props)
        self.assertIsNone(props.get("name", "kept"))
        self.assertFalse(popplace.overlaps(box(props), tight[0]))

    def test_42_white_balance_is_measured_and_corrected(self):
        self._numpy()
        scene = ("color=0x8a8a8a:s=640x360:d=2,drawbox=x=40:y=40:w=200:h=120:color=0xe8e8e8:t=fill,"
                 "drawbox=x=400:y=200:w=180:h=120:color=0xc06040:t=fill")
        run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", scene, "-c:v", "libx264", "-crf", "12", "-pix_fmt", "yuv420p",
             "wb-neutral.mp4"], cwd=self.dir)
        run(["ffmpeg", "-v", "error", "-y", "-i", "wb-neutral.mp4", "-vf", "colorchannelmixer=rr=0.95:gg=1.0:bb=1.07",
             "-c:v", "libx264", "-crf", "12", "-pix_fmt", "yuv420p", "wb-blue.mp4"], cwd=self.dir)
        last = lambda out: json.loads(out.strip().splitlines()[-1])
        neutral = last(script("balance.py", "wb-neutral.mp4", cwd=self.dir))
        self.assertIsNone(neutral["filter"])
        blue = last(script("balance.py", "wb-blue.mp4", "--check", "wb.png", cwd=self.dir))
        self.assertIn("cool (blue)", blue["cast"])
        self.assertGreater(blue["size_percent"], 4)
        self.assertTrue((self.dir / "wb.png").exists())
        run(["ffmpeg", "-v", "error", "-y", "-i", "wb-blue.mp4", "-vf", blue["filter"], "-c:v", "libx264", "-crf", "12",
             "-pix_fmt", "yuv420p", "wb-fixed.mp4"], cwd=self.dir)
        fixed = last(script("balance.py", "wb-fixed.mp4", cwd=self.dir))
        self.assertLess(fixed["size_percent"], 1.0)                       # the filter brings it back to neutral
        half = last(script("balance.py", "wb-blue.mp4", "--strength", "0.5", cwd=self.dir))
        gains = lambda f: [float(v) for v in re.findall(r"=([\d.]+)", f)]
        for g_half, g_full in zip(gains(half["filter"]), gains(blue["filter"])):
            self.assertAlmostEqual(g_half - 1, (g_full - 1) / 2, delta=0.0002)  # half the change, on every channel
        self.assertEqual(half["half"], half["filter"])
        region = last(script("balance.py", "wb-blue.mp4", "--region", "0.07,0.12,0.30,0.30", cwd=self.dir))  # the white box
        self.assertIn("cool (blue)", region["cast"])

    def test_43_edit_report_in_numbers(self):
        folder = self.dir / "report-edit"
        folder.mkdir(exist_ok=True)
        shutil.copy(self.dir / "src.mp4", folder / "src.mp4")
        shutil.copy(self.dir / "tr.json", folder / "tr.json")
        (folder / "cuts.json").write_text(json.dumps({"remove": [[0.3, 1.9, "first take of the intro"], [4.5, 4.6, "um"]]}), "utf-8")
        script("cutplan.py", "build", "src.mp4", "tr.json", "--cuts", "cuts.json", cwd=folder)
        script("cutplan.py", "filter", cwd=folder)
        run(["ffmpeg", "-v", "error", "-y", "-i", "src.mp4", filter_flag(), "cut-filter.txt", "-map", "[v]", "-map", "[a]",
             "-c:v", "libx264", "-preset", "ultrafast", "-c:a", "aac", "final.mp4"], cwd=folder)
        out = script("editreport.py", "src.mp4", "final.mp4", cwd=folder)
        self.assertRegex(out, r"Length: 12\.0 s -> \d+\.\d s")
        self.assertIn("1 retakes, 1 fillers", out)
        self.assertIn("Pieces kept:", out)
        self.assertRegex(out, r"Loudness: -?\d+\.\d LUFS")
        self.assertIn("540x960", out)
        self.assertTrue((folder / "final-report.txt").exists())
        again = script("editreport.py", "src.mp4", "final.mp4", cwd=folder)  # never overwrites a report
        self.assertIn("final-report-v2.txt", again)
        sys.path.insert(0, str(SCRIPTS))
        try:
            import editreport as er
        finally:
            sys.path.remove(str(SCRIPTS))
        kinds = lambda note: (bool(er.RETAKE.search(note)), bool(er.FILLER.search(note)))
        for note in ("script: false start of line 3", "script: other take of line 2", "segunda toma"):
            self.assertEqual(kinds(note), (True, False), note)
        for note in ("um", "ehhh", "hmm", "held hum", "muletilla"):
            self.assertEqual(kinds(note), (False, True), note)
        for note in ("noise behind the desk", "human error", "talks about Valencia", "a mistake"):   # not a filler
            self.assertEqual(kinds(note), (False, False), note)

    # ---- recordings with an uneven clock ---------------------------------------------------------

    def test_43b_cut_keeps_picture_and_sound_together_on_any_clock(self):
        """Phones: a variable frame rate, sound that starts after the picture or before it; cameras: a .ts/.MTS file that
        doesn't start at 0. The picture's brightness tells its own time, so the cut can be measured."""
        np = self._numpy()
        work = self.dir / "clocks"
        work.mkdir(exist_ok=True)
        tones = [(1, 2), (3, 4), (6, 8)]
        gate = "+".join(f"between(t,{a},{b})" for a, b in tones)
        x264 = ["-c:v", "libx264", "-crf", "4", "-pix_fmt", "yuv420p"]
        ff = lambda *a: run(["ffmpeg", "-v", "error", "-y", *a], cwd=work)
        ff("-f", "lavfi", "-i", "color=black:s=64x64:r=30:d=10,format=gray,geq=lum='20+20*T',format=yuv420p", "-f", "lavfi",
           "-i", f"aevalsrc='0.4*sin(2*PI*440*t)*({gate})':s=48000:d=10", *x264, "-c:a", "pcm_s16le", "steady.mkv")
        ff("-i", "steady.mkv", "-vf", "select='gt(t,5)+not(mod(n,3))'", "-fps_mode", "vfr", *x264, "-c:a", "copy",
           "variable.mov")
        ff("-i", "steady.mkv", "-af", "atrim=start=0.2", "-c:v", "copy", "-c:a", "pcm_s16le", "sound-late.mkv")
        ff("-i", "steady.mkv", "-vf", "trim=start=0.2", "-fps_mode", "passthrough", *x264, "-c:a", "copy",
           "picture-late.mkv")
        ff("-i", "sound-late.mkv", "-c:v", "copy", "-c:a", "ac3", "-muxdelay", "1", "camera.ts")
        for name, late in (("steady.mkv", 0), ("variable.mov", 0), ("sound-late.mkv", 0.2), ("picture-late.mkv", 0),
                           ("camera.ts", 0.2)):
            for detector in ("rms", "silencedetect"):
                with self.subTest(name, detector=detector):
                    # the transcript's clock starts with the sound
                    (work / "tr.json").write_text(json.dumps({"segments": [{"words": [
                        {"word": " w", "start": a - late, "end": b - late} for a, b in tones]}]}), "utf-8")
                    out = script("cutplan.py", "build", name, "tr.json", "--detector", detector, cwd=work)
                    self.assertEqual("Variable frame rate" in out, name == "variable.mov")
                    self.assertIn(": 0 to look at", script("cutedges.py", cwd=work))
                    script("cutplan.py", "filter", cwd=work)
                    ff("-i", name, filter_flag(), "cut-filter.txt", "-map", "[v]", "-map", "[a]", *x264, "-c:a",
                       "pcm_s16le", "cut.mov")
                    plan = json.loads((work / "plan.json").read_text("utf-8"))
                    self.assertEqual(plan["fps"], "30")
                    raw = lambda *a: subprocess.run(["ffmpeg", "-v", "error", "-i", "cut.mov", *a, "-"], cwd=work,
                                                    capture_output=True, check=True).stdout
                    shown = (np.frombuffer(raw("-vf", "format=gray", "-f", "rawvideo"), np.uint8)
                             .reshape(-1, 64 * 64).mean(axis=1) - 20) / 20
                    self.assertEqual(len(shown), plan["total_frames"])
                    pcm = np.frombuffer(raw("-f", "s16le", "-ac", "1"), np.int16) / 32768
                    loud = np.sqrt((pcm[:len(pcm) // 480 * 480].reshape(-1, 480) ** 2).mean(axis=1)) > 0.02
                    edges = np.flatnonzero(np.diff(np.concatenate([[0], loud.astype(int), [0]]))) / 100
                    self.assertEqual(len(edges), 6)
                    for (a, b), start, end in zip(tones, edges[::2], edges[1::2]):
                        self.assertAlmostEqual(end - start, b - a, delta=0.03)                  # no word loses its end
                        self.assertAlmostEqual(shown[round(start * 30)], a, delta=0.12)         # the picture of that moment

    def test_43d_second_camera_and_zooms_land_on_time_on_any_clock(self):
        np = self._numpy()
        work = self.dir / "clocks2"
        work.mkdir(exist_ok=True)
        ff = lambda *a: run(["ffmpeg", "-v", "error", "-y", *a], cwd=work)
        x264 = ["-c:v", "libx264", "-preset", "ultrafast", "-pix_fmt", "yuv420p"]

        def light(name):                                   # the picture's average brightness, 30 times a second
            raw = subprocess.run(["ffmpeg", "-v", "error", "-i", name, "-vf", "fps=30,format=gray,scale=16:16", "-f",
                                  "rawvideo", "-"], cwd=work, capture_output=True, check=True).stdout
            return np.frombuffer(raw, np.uint8).reshape(-1, 256).mean(axis=1)

        # a .ts/.MTS main recording starts at 1 or 2 s, not 0: the white second camera must still show from 3 to 5 s
        ff("-f", "lavfi", "-i", "color=black:s=320x180:r=30:d=6", "-f", "lavfi", "-i", "anoisesrc=d=6:r=48000", *x264,
           "-c:a", "ac3", "-muxdelay", "1", "main.ts")
        ff("-f", "lavfi", "-i", "color=white:s=320x180:r=30:d=6", "-f", "lavfi", "-i", "anoisesrc=d=6:r=48000", *x264,
           "-c:a", "aac", "white.mov")
        (work / "angles.json").write_text(json.dumps({"main": "main.ts", "angles": [
            {"clip": "white.mov", "offset": 0, "from": 3, "to": 5}]}), "utf-8")
        script("syncclip.py", "build", "main.ts", cwd=work)
        white = np.flatnonzero(light("angles.mov") > 120) / 30
        self.assertAlmostEqual(white[0], 3, delta=0.08)
        self.assertAlmostEqual(white[-1], 5, delta=0.08)
        # a screen recording with a variable rate: the zoom onto the white box starts at 6 s, not when frame 180 comes
        ff("-f", "lavfi", "-i", "color=black:s=320x180:r=30:d=8,drawbox=x=150:y=80:w=20:h=20:color=white:t=fill,"
           "select='gt(t,5)+not(mod(n,2))'", "-fps_mode", "vfr", *x264, "screen.mov")
        (work / "zooms.json").write_text(json.dumps([{"at": 0, "box": "full"}, {"at": 6, "box": [140, 75, 40, 30]}]), "utf-8")
        script("screen.py", "zoom", "screen.mov", "zooms.json", cwd=work)
        ff("-i", "screen.mov", filter_flag(), "zoom.txt", *x264, "zoomed.mov")
        level = light("zoomed.mov")
        self.assertAlmostEqual(np.flatnonzero(level > level[0] + 2)[0] / 30, 6.3, delta=0.3)

    def test_43c_steady_rate_for_a_variable_recording(self):
        sys.path.insert(0, str(SCRIPTS))
        try:
            import cutplan as cp
        finally:
            sys.path.remove(str(SCRIPTS))
        for average, nominal, want in (("30/1", "30/1", "30"), ("30000/1001", "30000/1001", "30000/1001"),
                                       ("53160/1777", "30/1", "30"), ("375/19", "30/1", "30"), ("25/1", "50/1", "25"),
                                       ("14/1", "60/1", "60"), ("59/1", "90000/1", "60000/1001"), ("120/1", "120/1", "120"),
                                       ("0/0", "25/1", "25")):
            self.assertEqual(cp.steady_rate(average, nominal), Fraction(want), (average, nominal))

    # ---- the plugin ------------------------------------------------------------------------------

    def test_44_plugin_manifests_match_the_version(self):
        market = json.loads((REPO / ".claude-plugin" / "marketplace.json").read_text("utf-8"))
        entry = next(p for p in market["plugins"] if p["name"] == "video-editor")
        plugin_root = (REPO / entry["source"]).resolve()
        manifest = json.loads((plugin_root / ".claude-plugin" / "plugin.json").read_text("utf-8"))
        self.assertEqual(manifest["name"], "video-editor")
        self.assertEqual(plugin_root / "skills" / "video-editor", ROOT)
        self.assertTrue((ROOT / "SKILL.md").exists())
        version = (ROOT / "VERSION").read_text("utf-8").strip()
        self.assertEqual(manifest["version"], version)                                 # the plugin system sees updates
        self.assertEqual((REPO / "video-editor" / "VERSION").read_text("utf-8").strip(), version)  # old installs too

    def test_97_storyboard_is_approved_scene_by_scene(self):
        script = SCRIPTS / "storyboard.py"
        path = self.dir / "storyboard.json"
        scenes = [{"start": 0.0, "end": 2.4, "say": "Stop doing this", "show": "big title", "job": "hook"},
                  {"start": 2.4, "end": 9.0, "say": "Mistake one", "show": "a 1 badge", "job": "point"},
                  {"start": 9.0, "end": 12.0, "say": "Follow me", "show": "end card", "job": "ask"}]
        path.write_text(json.dumps({"title": "T", "scenes": scenes}), "utf-8")
        run = lambda *a: subprocess.run([sys.executable, "-I", str(script), *a, ], capture_output=True, text=True,
                                        encoding="utf-8")
        table = run("table", str(path))
        self.assertEqual(table.returncode, 0, table.stderr)
        self.assertIn("| 2 | 2.4–9.0 | Mistake one |", table.stdout)
        self.assertIn("Waiting for the user: scenes 1, 2, 3", table.stdout)
        failed = run("check", str(path))
        self.assertEqual(failed.returncode, 1)                                   # nothing approved: no final export
        self.assertIn("scene 1 (0.0–2.4 s): not approved yet", failed.stdout)
        self.assertEqual(run("approve", str(path), "1,2").returncode, 0)
        self.assertEqual(run("check", str(path)).returncode, 1)                  # scene 3 still waiting
        self.assertIn("scene 3", run("check", str(path)).stdout)
        self.assertEqual(run("approve", str(path), "all").returncode, 0)
        ok = run("check", str(path))
        self.assertEqual((ok.returncode, "all 3 scenes" in ok.stdout), (0, True), ok.stdout)
        # a scene that only moved in time (something was added before it) keeps its OK
        data = json.loads(path.read_text("utf-8"))
        for s in data["scenes"][1:]:
            s["start"] += 1.0
            s["end"] += 1.0
        path.write_text(json.dumps(data), "utf-8")
        moved = run("check", str(path))
        self.assertEqual(moved.returncode, 0, moved.stdout + moved.stderr)
        # a scene whose words changed is no longer approved
        data["scenes"][1]["say"] = "Mistake two"
        path.write_text(json.dumps(data), "utf-8")
        stale = run("check", str(path))
        self.assertEqual(stale.returncode, 1)
        self.assertIn("scene 2", stale.stdout)
        self.assertIn("changed after the user's OK", stale.stdout)
        self.assertIn("changed since OK", run("table", str(path)).stdout)
        # a length change counts too, and a change request clears the OK
        run("approve", str(path), "2")
        data = json.loads(path.read_text("utf-8"))
        data["scenes"][2]["end"] += 2.0
        path.write_text(json.dumps(data), "utf-8")
        self.assertIn("scene 3", run("check", str(path)).stdout)
        run("approve", str(path), "3")
        self.assertEqual(run("check", str(path)).returncode, 0)
        self.assertEqual(run("change", str(path), "1", "shorter").returncode, 0)
        asked = run("check", str(path))
        self.assertEqual(asked.returncode, 1)
        self.assertIn("the user asked for a change: shorter", asked.stdout)
        # "export anyway" is recorded and kept
        run("waive", str(path))
        self.assertEqual(run("check", str(path)).returncode, 0)
        self.assertTrue(json.loads(path.read_text("utf-8"))["waived"])
        # no storyboard asked for: nothing to check; a broken one is refused with a reason
        self.assertEqual(run("check", str(self.dir / "none.json")).returncode, 0)
        path.write_text(json.dumps({"scenes": [{"start": 0, "end": 3}, {"start": 2, "end": 5}]}), "utf-8")
        overlap = run("table", str(path))
        self.assertNotEqual(overlap.returncode, 0)
        self.assertIn("before scene 1 ends", overlap.stderr)
        # the instructions send Claude to it before the final export
        skill = (ROOT / "SKILL.md").read_text("utf-8")
        self.assertIn("storyboard.py check", skill)
        self.assertIn("references/storyboard.md", skill)
        ref = (ROOT / "references" / "storyboard.md").read_text("utf-8")
        for kept in ("OK 1, 2, 4; change 3: shorter", "Only the final export is gated", "waive"):
            self.assertIn(kept, ref)

    def test_98_storyboard_page_opens_without_a_server(self):
        work = self.dir / "sbpage"
        work.mkdir()
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "testsrc2=s=270x480:r=25:d=6", "-c:v", "libx264",
                        "-pix_fmt", "yuv420p", str(work / "draft.mp4")], check=True)
        (work / "storyboard.json").write_text(json.dumps({"title": "T", "scenes": [
            {"start": 0, "end": 2, "say": "Hola </script><b>x</b>", "show": "title", "job": "hook"},
            {"start": 2, "end": 6, "say": "", "show": "end card", "job": "ask"}]}), "utf-8")
        script = str(SCRIPTS / "storyboard.py")
        run = lambda *a: subprocess.run([sys.executable, "-I", script, *a], capture_output=True, text=True, encoding="utf-8", cwd=work)
        run("approve", "storyboard.json", "1")
        r = run("page", "storyboard.json", "--video", "draft.mp4")
        self.assertEqual(r.returncode, 0, r.stderr)
        html = (work / "storyboard.html").read_text("utf-8")
        self.assertEqual(html.count("</script>"), 2)                       # the user's words can't close the data block
        data = json.loads(re.search(r'<script id="data" type="application/json">(.*?)</script>', html, re.S).group(1))
        self.assertEqual(data["video"], "draft.mp4")                      # relative: the page works from a double-click
        self.assertEqual([s["status"] for s in data["scenes"]], ["ok", "waiting"])
        self.assertEqual(data["scenes"][0]["say"], "Hola </script><b>x</b>")
        for s in data["scenes"]:
            self.assertTrue((work / s["frame"]).stat().st_size > 500, s["frame"])
        self.assertNotIn("http", html.replace("http-equiv", ""))           # nothing is loaded from the internet
        self.assertIn("Copy my answer", html)
        # the page's words follow --lang: English by default, Spanish for a user who writes in Spanish
        self.assertEqual(json.loads(re.search(r'<script id="data" type="application/json">(.*?)</script>', html, re.S).group(1))["lang"], "en")
        self.assertEqual(run("page", "storyboard.json", "--video", "draft.mp4", "--lang", "es", "--out", "es.html").returncode, 0)
        es = (work / "es.html").read_text("utf-8")
        self.assertEqual(json.loads(re.search(r'<script id="data" type="application/json">(.*?)</script>', es, re.S).group(1))["lang"], "es")
        self.assertIn("Copiar mi respuesta", es)                          # the Spanish words are in the page for JavaScript to use
        self.assertNotEqual(run("page", "storyboard.json", "--lang", "fr").returncode, 0)
        # without a video: still a page, no pictures
        r = run("page", "storyboard.json", "--out", "plain.html")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIsNone(json.loads(re.search(r'id="data" type="application/json">(.*?)</script>',
                                               (work / "plain.html").read_text("utf-8"), re.S).group(1))["video"])
        self.assertEqual(run("page", "storyboard.json", "--video", "nope.mp4").returncode, 1)

    def test_98b_storyboard_page_sends_the_answer_back(self):
        import urllib.error
        import urllib.request
        work = self.dir / "sbsend"
        (work / "build").mkdir(parents=True)
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "testsrc2=s=270x480:r=25:d=2", "-c:v",
                        "libx264", "-pix_fmt", "yuv420p", str(work / "draft ñ.mp4")], check=True)
        (work / "secret.txt").write_text("no", "utf-8")
        (work / "build" / "storyboard.json").write_text(json.dumps({"scenes": [{"start": 0, "end": 2}]}), "utf-8")
        p = subprocess.Popen([sys.executable, "-I", str(SCRIPTS / "storyboard.py"), "page", "build/storyboard.json",
                              "--video", "draft ñ.mp4", "--serve", "--port", "0", "--no-open"], cwd=work,
                             stdout=subprocess.PIPE, text=True, encoding="utf-8")
        try:
            url = p.stdout.readline().split("Page: ")[1].strip()
            base = url.split("/build/")[0]
            get = lambda u, h={}: urllib.request.urlopen(urllib.request.Request(u, headers=h), timeout=10)
            self.assertIn(b'id="send"', get(url).read())
            part = get(base + "/draft%20%C3%B1.mp4", {"Range": "bytes=0-9"})      # the player can seek
            self.assertEqual((part.status, len(part.read())), (206, 10))
            for bad, headers in ((base + "/secret.txt", {}), (url, {"Host": "example.com"})):
                with self.assertRaises(urllib.error.HTTPError):
                    get(bad, headers)
            post = lambda origin: urllib.request.urlopen(urllib.request.Request(
                base + "/build/answer", data="cambia 1: más corta".encode("utf-8"), headers={"Origin": origin}), timeout=10)
            with self.assertRaises(urllib.error.HTTPError):                      # another web page can't answer
                post("http://example.com")
            self.assertEqual(post(base).status, 200)
            self.assertEqual(p.wait(timeout=10), 0)
            self.assertEqual((work / "build" / "storyboard-answer.txt").read_text("utf-8").strip(), "cambia 1: más corta")
        finally:
            p.kill()
            p.stdout.close()

    def test_98c_key_phrase_can_be_level_and_the_product_is_named(self):
        work = self.dir / "straight"
        work.mkdir()
        (work / "captions.json").write_text(json.dumps([]), "utf-8")
        for name, extra in (("tilted", {}), ("level", {"straight": True})):
            (work / f"{name}.json").write_text(json.dumps({"text": "Clave", "start": 0, **extra}), "utf-8")
            script("overlays.py", "highlight", f"{name}.json", "--captions", "captions.json", "--size", "1080x1920",
                   "--fps", "30", "--out", f"{name}-props.json", cwd=work)
            props = json.loads((work / f"{name}-props.json").read_text("utf-8"))
            self.assertEqual(props["straight"], bool(extra))
        self.assertIn("p.straight ? 0", (SCRIPTS / "remotion" / "KeyPhrase.tsx").read_text("utf-8"))
        self.assertIn("What is the video presenting?", (ROOT / "SKILL.md").read_text("utf-8"))

    def test_99_pace_of_a_reference_against_your_edit(self):
        try:
            import numpy  # noqa: F401
        except ImportError:
            self.skipTest("numpy not installed")
        work = self.dir / "pace"
        work.mkdir()
        ff = lambda *a: subprocess.run(["ffmpeg", "-v", "error", "-y", *a], cwd=work, check=True)
        src = ["-f", "lavfi", "-i"]
        # a fast edit (twelve half-second shots), and a picture that never changes
        ff(*src, "testsrc2=s=360x640:r=25:d=0.5", *src, "smptebars=s=360x640:r=25:d=0.5", "-filter_complex",
           "[0:v][1:v]" * 6 + "concat=n=12:v=1:a=0", "-pix_fmt", "yuv420p", "fast.mp4")
        ff(*src, "color=c=gray:s=360x640:r=25:d=6", "-pix_fmt", "yuv420p", "still.mp4")
        pace = lambda *a: subprocess.run([sys.executable, "-I", str(SCRIPTS / "pace.py"), *a], cwd=work,
                                         capture_output=True, text=True, encoding="utf-8")
        said = lambda n, step, first: {"segments": [{"words": [{"start": first + i * step, "word": " w"} for i in range(n)]}]}
        (work / "fast-words.json").write_text(json.dumps(said(18, 0.3, 0.2)), "utf-8")      # about 3.3 words a second
        (work / "slow-words.json").write_text(json.dumps(said(8, 0.7, 1.5)), "utf-8")       # about 1.4 words a second
        r = pace("measure", "fast.mp4", "--transcript", "fast-words.json", "--out", "fast.json")
        self.assertEqual(r.returncode, 0, r.stderr)
        fast = json.loads((work / "fast.json").read_text("utf-8"))
        self.assertEqual(fast["changes"], 11)                                  # the eleven cuts, found
        self.assertLess(fast["longest_still_seconds"], 0.8)
        self.assertAlmostEqual(fast["words_per_second"], 3.33, delta=0.1)
        self.assertAlmostEqual(fast["first_word_seconds"], 0.2)
        r = pace("measure", "still.mp4", "--transcript", "slow-words.json", "--out", "still.json")
        still = json.loads((work / "still.json").read_text("utf-8"))
        self.assertEqual((still["changes"], still["longest_still_seconds"]), (0, 6.0))
        self.assertAlmostEqual(still["words_per_second"], 1.43, delta=0.1)
        # a video against itself is within the tolerance; a slow one against a fast reference is not, and says why
        same = pace("compare", "fast.json", "fast.json")
        self.assertEqual(same.returncode, 0, same.stdout)
        self.assertIn("Within the tolerance", same.stdout)
        far = pace("compare", "fast.json", "still.json")
        self.assertEqual(far.returncode, 1)
        self.assertIn("The picture changes less often than in the reference", far.stdout)
        self.assertIn("longest still stretch is longer", far.stdout)
        self.assertIn("The voice is slower", far.stdout)
        self.assertIn("The first word comes later", far.stdout)
        # no transcript: the picture numbers only
        plain = pace("measure", "fast.mp4", "--out", "plain.json")
        self.assertIn("no transcript given", plain.stdout)
        self.assertEqual(pace("compare", "plain.json", "plain.json").returncode, 0)
        skill = (ROOT / "SKILL.md").read_text("utf-8")
        self.assertIn("references/reference-style.md", skill)
        self.assertIn("pace.py compare", (ROOT / "references" / "reference-style.md").read_text("utf-8"))

    def test_100_finished_steps_are_remembered_and_a_stretch_can_be_previewed(self):
        work = self.dir / "cache"
        work.mkdir()
        stage = lambda *a: subprocess.run([sys.executable, "-I", str(SCRIPTS / "stage.py"), *a], cwd=work,
                                          capture_output=True, text=True, encoding="utf-8")
        (work / "props.json").write_text('{"text": "Hola"}', "utf-8")
        (work / "fonts").mkdir()
        (work / "fonts" / "a.ttf").write_bytes(b"font")
        (work / "title.mov").write_bytes(b"x" * 3000)
        args = ["title", "--out", "title.mov", "--inputs", "props.json", "fonts", "--params", "1080x1920 25fps"]
        first = stage("check", *args)
        self.assertEqual(first.returncode, 1)
        self.assertIn("never made before", first.stdout)
        self.assertEqual(stage("save", *args).returncode, 0)
        hit = stage("check", *args)
        self.assertEqual((hit.returncode, hit.stdout.startswith("HIT")), (0, True), hit.stdout)
        (work / "props.json").write_text('{"text": "Adios"}', "utf-8")                 # an input changed
        miss = stage("check", *args)
        self.assertEqual(miss.returncode, 1)
        self.assertIn("changed: props.json", miss.stdout)
        stage("save", *args)
        (work / "fonts" / "a.ttf").write_bytes(b"other")                                # a file inside a folder input
        self.assertIn("changed: fonts", stage("check", *args).stdout)
        stage("save", *args)
        other = stage("check", "title", "--out", "title.mov", "--inputs", "props.json", "fonts", "--params", "1080x1920 30fps")
        self.assertIn("settings changed: 1080x1920 30fps", other.stdout)                # a setting changed
        stage("save", "title", "--out", "title.mov", "--inputs", "props.json", "fonts", "--params", "1080x1920 30fps")
        args = ["title", "--out", "title.mov", "--inputs", "props.json", "fonts", "--params", "1080x1920 30fps"]
        self.assertEqual(stage("check", *args).returncode, 0)
        (work / "title.mov").write_bytes(b"y" * 3000)                                   # the output was altered
        self.assertIn("output file was changed", stage("check", *args).stdout)
        stage("save", *args)
        (work / "title.mov").unlink()
        self.assertIn("output file is gone", stage("check", *args).stdout)
        self.assertEqual(stage("save", *args).returncode, 1)                            # nothing to record
        (work / "title.mov").write_bytes(b"z" * 3000)
        stage("save", *args)
        self.assertIn("title:", stage("status").stdout)
        self.assertEqual(stage("clear", "title").returncode, 0)
        self.assertEqual(stage("check", *args).returncode, 1)
        self.assertTrue((work / "title.mov").exists())                                  # clear never deletes files
        self.assertEqual(stage("check", "x", "--out", "title.mov", "--inputs", "nope.json").returncode, 1)
        (work / ".stages.json").write_text("{ not json", "utf-8")                       # a damaged record: just redo
        self.assertEqual(stage("check", *args).returncode, 1)

        # a stretch of an edit: ten one-second colours, a red graphic from 5 s to 6 s, a caption from 7.4 s
        colours = ["0x202020", "0x2040ff", "0x20ff40", "0xffff20", "0xff20ff", "0x20ffff", "0x808080", "0xffffff", "0x804000", "0x004080"]
        ins = [x for c in colours for x in ("-f", "lavfi", "-i", f"color=c={c}:s=320x568:r=25:d=1")]
        ff = lambda *a: subprocess.run(["ffmpeg", "-v", "error", "-y", *a], cwd=work, check=True)
        ff(*ins, "-f", "lavfi", "-i", "sine=f=300:d=10", "-filter_complex", "".join(f"[{i}:v]" for i in range(10)) + "concat=n=10:v=1:a=0[v]",
           "-map", "[v]", "-map", "10:a", "-pix_fmt", "yuv420p", "-c:a", "aac", "base.mp4")
        ff("-f", "lavfi", "-i", "color=c=red:s=320x568:r=25:d=1", "-pix_fmt", "yuv420p", "red.mp4")
        section = lambda *a: subprocess.run([sys.executable, "-I", str(SCRIPTS / "section.py"), *a], cwd=work,
                                            capture_output=True, text=True, encoding="utf-8")

        def frames(name):
            raw = subprocess.run(["ffmpeg", "-v", "error", "-i", name, "-vf", "scale=1:1,format=rgb24", "-f", "rawvideo", "-"],
                                 cwd=work, capture_output=True).stdout
            return [tuple(raw[i * 3:i * 3 + 3]) for i in range(len(raw) // 3)]

        red = lambda c: c[0] > 240 and c[1] < 20
        r = section("base.mp4", "--from", "4", "--to", "7", "--overlay", "red.mp4@5", "--out", "p.mp4")
        self.assertEqual(r.returncode, 0, r.stderr)
        fr = frames("p.mp4")                                                           # starts at 3.5 s, first frame 3.52
        self.assertAlmostEqual(len(fr), 100, delta=2)                                  # 4 s of frames: the stretch and 0.5 s each side
        on = [i for i, c in enumerate(fr) if red(c)]
        self.assertAlmostEqual(3.52 + on[0] / 25, 5.0, delta=0.05)                     # the graphic lands at its own second
        self.assertAlmostEqual(3.52 + (on[-1] + 1) / 25, 6.0, delta=0.05)
        self.assertEqual(len(on), on[-1] - on[0] + 1)
        self.assertTrue(fr[10][0] > 200 and fr[10][1] > 200 and fr[10][2] < 80)       # 3.9 s: the base picture, yellow
        info = json.loads(subprocess.run(["ffprobe", "-v", "error", "-show_streams", "-of", "json", str(work / "p.mp4")],
                                         capture_output=True, text=True).stdout)
        self.assertEqual({s["codec_type"] for s in info["streams"]}, {"video", "audio"})
        self.assertEqual(info["streams"][0]["width"], 160)                              # half size
        # a graphic that began before the stretch is picked up where it is
        r = section("base.mp4", "--from", "5.4", "--to", "6.5", "--overlay", "red.mp4@5", "--out", "q.mp4")
        on = [i for i, c in enumerate(frames("q.mp4")) if red(c)]
        self.assertAlmostEqual(4.92 + on[0] / 25, 5.0, delta=0.05)
        self.assertAlmostEqual(4.92 + (on[-1] + 1) / 25, 6.0, delta=0.05)
        # errors say what is wrong
        self.assertIn("--to must be after --from", section("base.mp4", "--from", "5", "--to", "4").stderr)
        self.assertIn("is after its end", section("base.mp4", "--from", "30", "--to", "31").stderr)
        self.assertIn("file@seconds", section("base.mp4", "--from", "1", "--to", "2", "--overlay", "red.mp4").stderr)
        if shutil.which("fc-list") and subprocess.run(["fc-list"], capture_output=True, text=True).stdout.strip():
            (work / "c.ass").write_text("[Script Info]\nScriptType: v4.00+\nPlayResX: 320\nPlayResY: 568\n\n[V4+ Styles]\n"
                                        "Format: Name, Fontname, Fontsize, PrimaryColour, OutlineColour, BackColour, Bold, BorderStyle, Outline, Shadow, Alignment\n"
                                        "Style: Default,DejaVu Sans,40,&H00000000,&H00000000,&H00000000,1,1,0,0,5\n\n[Events]\n"
                                        "Format: Layer, Start, End, Style, Name, MarkerLayer, Effect, Text\n"
                                        "Dialogue: 0,0:00:07.40,0:00:08.00,Default,,0,,HELLO\n", "utf-8")
            r = section("base.mp4", "--from", "6.8", "--to", "8", "--ass", "c.ass", "--out", "c.mp4", "--scale", "1")
            self.assertEqual(r.returncode, 0, r.stderr)
            def darkest(t):
                raw = subprocess.run(["ffmpeg", "-v", "error", "-ss", str(t), "-i", "c.mp4", "-frames:v", "1", "-vf", "format=gray",
                                      "-f", "rawvideo", "-"], cwd=work, capture_output=True).stdout
                return min(raw)
            self.assertEqual(darkest(0.9), 255)                                         # 7.2 s: white, no caption yet
            self.assertLess(darkest(1.4), 100)                                          # 7.7 s: the caption's letters
        skill = (ROOT / "SKILL.md").read_text("utf-8")
        order = skill.split("### Build order", 1)[1].split("## Rule 0", 1)[0]
        at = lambda text: order.index(text)
        # the slowest step, the masks, comes after the cut is final and the draft is approved
        self.assertLess(at("Render the clean edit"), at("Second pass"))
        self.assertLess(at("Second pass"), at("**Draft for approval:**"))
        self.assertLess(at("**Draft for approval:**"), at("Retouch and background blur"))
        self.assertLess(at("Retouch and background blur"), at("Letters behind the speaker"))
        self.assertLess(at("Letters behind the speaker"), at("Final export"))
        spanish = (REPO / "docs" / "es" / "SKILL.es.md").read_text("utf-8").split("## Regla 0", 1)[0]
        self.assertLess(spanish.index("Segunda pasada"), spanish.index("Borrador para aprobar"))
        self.assertLess(spanish.index("Borrador para aprobar"), spanish.index("Retoque y desenfoque de fondo"))
        self.assertIn("references/render-cache.md", skill)
        ref = (ROOT / "references" / "render-cache.md").read_text("utf-8")
        for kept in ("stage.py check", "section.py", "not the deliverable", "final export"):
            self.assertIn(kept, ref)

    def test_101_one_check_with_a_fix_loop(self):
        try:
            import numpy  # noqa: F401
        except ImportError:
            self.skipTest("numpy not installed")
        work = self.dir / "final"
        work.mkdir()
        ff = lambda *a: subprocess.run(["ffmpeg", "-v", "error", "-y", *a], cwd=work, check=True)
        tag = "setparams=color_primaries=bt709:color_trc=bt709:colorspace=bt709"
        tags = ["-color_primaries", "bt709", "-color_trc", "bt709", "-colorspace", "bt709"]
        ff("-f", "lavfi", "-i", "testsrc2=s=320x180:r=25:d=4", "-f", "lavfi", "-i", "sine=f=300:r=48000:d=4", "-vf", tag,
           "-af", "adelay=300:all=1", "-t", "4", "-c:v", "libx264", "-pix_fmt", "yuv420p", *tags, "-c:a", "aac", "good.mp4")
        ff("-f", "lavfi", "-i", "testsrc2=s=320x180:r=25:d=4", "-f", "lavfi", "-i", "sine=f=300:r=48000:d=3.5", "-vf",
           "drawbox=enable='between(n,40,42)':color=black:t=fill", "-c:v", "libx264", "-pix_fmt", "yuv420p", "-c:a", "pcm_s16le", "bad.mov")
        (work / "caps.json").write_text(json.dumps([{"start": 0.3, "end": 1.5, "words": [[0.3, 0.6, "Tres"], [0.6, 1.0, "errores"]]}]), "utf-8")
        final = lambda *a: subprocess.run([sys.executable, "-I", str(SCRIPTS / "finalcheck.py"), *a], cwd=work,
                                          capture_output=True, text=True, encoding="utf-8")
        ok = final("good.mp4", "--captions", "caps.json")
        self.assertEqual(ok.returncode, 0, ok.stdout)
        self.assertIn('The first 3 seconds say: "Tres errores"', ok.stdout)
        self.assertIn("Result: PASS", ok.stdout)
        self.assertIn("not checked", final("good.mp4").stdout)                         # without captions it says so
        # a bad export: every finding comes with what to do, and the same failure three times ends the loop
        first = final("bad.mov", "--captions", "caps.json")
        self.assertEqual(first.returncode, 1)
        for found in ("black picture", "picture 4.00 s but sound 3.50 s", "is clipped"):
            self.assertIn(found, first.stdout)
        self.assertIn("Fix: A piece of picture is missing", first.stdout)
        self.assertIn("Fix: Picture and sound end at different times", first.stdout)
        self.assertIn("2 more tries", first.stdout)
        self.assertEqual(final("bad.mov", "--captions", "caps.json").returncode, 1)
        stuck = final("bad.mov", "--captions", "caps.json")
        self.assertEqual(stuck.returncode, 2)
        self.assertIn("STUCK", stuck.stdout)
        self.assertIn("Stop. Tell the user", stuck.stdout)
        self.assertEqual(final("bad.mov", "--captions", "caps.json", "--fresh").returncode, 1)   # a new record
        # a fixed export passes and the count starts again
        (work / "bad.mov").unlink()
        (work / "good.mp4").replace(work / "bad.mov")
        self.assertEqual(final("bad.mov", "--captions", "caps.json").returncode, 0)
        self.assertEqual(json.loads((work / "bad-rounds.json").read_text("utf-8")), [])
        self.assertTrue((work / "bad-final-check.txt").exists())
        self.assertEqual(final("missing.mp4").returncode, 1)
        # exports are never overwritten, so each try has a new name: the versions of one video count together
        for name, code in (("take.mov", 1), ("take-v2.mov", 1), ("take-v3.mov", 2)):
            ff("-f", "lavfi", "-i", "testsrc2=s=320x180:r=25:d=2", "-f", "lavfi", "-i", "sine=f=300:r=48000:d=1", "-c:v",
               "libx264", "-pix_fmt", "yuv420p", "-c:a", "pcm_s16le", name)
            self.assertEqual(final(name).returncode, code, name)
        skill = (ROOT / "SKILL.md").read_text("utf-8")
        self.assertIn("finalcheck.py", skill)
        self.assertIn("finalcheck.py", (REPO / "docs" / "es" / "SKILL.es.md").read_text("utf-8"))

    def test_102_masks_can_be_built_on_several_cores(self):
        try:
            import numpy  # noqa: F401
        except ImportError:
            self.skipTest("numpy not installed")
        work = self.dir / "maskpar"
        work.mkdir()
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "testsrc2=s=64x48:r=25:d=9.6", "-c:v", "libx264",
                        "-pix_fmt", "yuv420p", str(work / "clean.mp4")], check=True)           # 240 frames
        # a stand-in for mask.py: the same options, and every frame it writes is a flat grey equal to its frame number
        (work / "fakemask.py").write_text(
            "import argparse, os, subprocess, sys\n"
            "p = argparse.ArgumentParser(); p.add_argument('model'); p.add_argument('source'); p.add_argument('--range', nargs=2, type=int)\n"
            "p.add_argument('--warm', type=int, default=40); a = p.parse_args()\n"
            "a0, b0 = a.range\n"
            "if os.environ.get('NEEDS_JSON') and not os.path.exists('retouch.json'): sys.exit('no retouch.json here')\n"
            "if os.environ.get('FAIL_AT') and a0 <= int(os.environ['FAIL_AT']) < b0: sys.exit('boom')\n"
            "for name in ('skin', 'teeth'):\n"
            "    w = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'gray', '-s', '16x16', '-r', '25',\n"
            "                          '-i', '-', '-c:v', 'ffv1', name + '.mkv'], stdin=subprocess.PIPE)\n"
            "    for i in range(a0, b0): w.stdin.write(bytes([i]) * 256)\n"
            "    w.stdin.close(); w.wait()\n"
            "print(f'frames {b0 - a0}, no face 1, found at the frame edge 0, teeth visible 2')\n", "utf-8")
        par = lambda *a, env=None: subprocess.run([sys.executable, "-I", str(SCRIPTS / "retouch" / "maskpar.py"), "model.task", "clean.mp4",
                                                   "--worker", "fakemask.py", *a], cwd=work, capture_output=True, text=True,
                                                  encoding="utf-8", env={**os.environ, **(env or {})})

        def values(name):
            raw = subprocess.run(["ffmpeg", "-v", "error", "-i", name, "-f", "rawvideo", "-pix_fmt", "gray", "-"], cwd=work,
                                 capture_output=True).stdout
            return [raw[i * 256] for i in range(len(raw) // 256)]

        r = par("--jobs", "3")
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertIn("(2 stretches at once)", r.stdout)                    # 240 frames: no stretch under 100 frames
        self.assertIn("frames 240, no face 2,", r.stdout)                    # the counts of both stretches added up
        for name in ("skin.mkv", "teeth.mkv"):
            self.assertEqual(values(work / name), list(range(240)), name)    # every frame once, in order, none lost at the join
        self.assertEqual([p.name for p in work.glob(".maskpar-*")], [])      # its working folder is gone
        one = par("--jobs", "1")
        self.assertIn("(1 stretches at once)", one.stdout)
        self.assertEqual(values(work / "skin.mkv"), list(range(240)))
        # retouch.json is handed to every stretch; a failing stretch leaves the earlier masks as they were
        (work / "retouch.json").write_text("{}", "utf-8")
        self.assertEqual(par("--jobs", "2", env={"NEEDS_JSON": "1"}).returncode, 0)
        (work / "retouch.json").unlink()
        self.assertEqual(par("--jobs", "2", env={"NEEDS_JSON": "1"}).returncode, 1)
        (work / "skin.mkv").write_bytes(b"previous")
        failed = par("--jobs", "2", env={"FAIL_AT": "200"})
        self.assertEqual(failed.returncode, 1)
        self.assertIn("frames 120-239 failed", failed.stdout + failed.stderr)
        self.assertEqual((work / "skin.mkv").read_bytes(), b"previous")
        self.assertEqual([p.name for p in work.glob(".maskpar-*")], [])
        # --verify compares one core with several, frame by frame
        v = par("--verify", "--verify-frames", "240", "--jobs", "2")
        self.assertEqual(v.returncode, 0, v.stdout + v.stderr)
        self.assertIn("Result: OK", v.stdout)
        self.assertIn("skin.mkv: differs by 0.000", v.stdout)

        # mask.py itself: the same masks by default, and with --range only that stretch is written (the warm-up frames
        # are tracked, not written). It runs here on stand-in libraries, since MediaPipe and OpenCV are not needed to
        # check the frame handling; the tracker records the time of every frame it is given.
        fakes = work / "fakes"
        (fakes / "mediapipe" / "tasks" / "python").mkdir(parents=True)
        (fakes / "cv2.py").write_text(
            "import numpy as np, os\n"
            "COLOR_BGR2RGB = COLOR_BGR2YCrCb = MORPH_ELLIPSE = 0\n"
            "CAP_PROP_FRAME_WIDTH, CAP_PROP_FRAME_HEIGHT, CAP_PROP_FPS = 3, 4, 5\n"
            "class VideoCapture:\n"
            "    def __init__(self, path): self.n = 0\n"
            "    def get(self, prop): return {3: 32, 4: 24, 5: 25}[prop]\n"
            "    def read(self):\n"
            "        self.n += 1\n"
            "        return (self.n <= 60), np.zeros((24, 32, 3), np.uint8)\n"
            "    def release(self): pass\n"
            "def cvtColor(frame, code): return frame\n"
            "def getStructuringElement(shape, size): return np.zeros(size, np.uint8)\n", "utf-8")
        (fakes / "mediapipe" / "__init__.py").write_text(
            "class ImageFormat: SRGB = 1\nclass Image:\n    def __init__(self, image_format, data): pass\n", "utf-8")
        (fakes / "mediapipe" / "tasks" / "__init__.py").write_text("", "utf-8")
        (fakes / "mediapipe" / "tasks" / "python" / "__init__.py").write_text("class BaseOptions:\n    def __init__(self, **k): pass\n", "utf-8")
        (fakes / "mediapipe" / "tasks" / "python" / "vision.py").write_text(
            "import os\n"
            "class RunningMode: VIDEO = 1; IMAGE = 2\n"
            "class FaceLandmarkerOptions:\n    def __init__(self, **k): self.k = k\n"
            "class _Result:\n    face_landmarks = []\n"
            "class FaceLandmarker:\n"
            "    @classmethod\n    def create_from_options(cls, options): return cls()\n"
            "    def __enter__(self): return self\n    def __exit__(self, *a): pass\n    def close(self): pass\n"
            "    def detect(self, image): return _Result()\n"
            "    def detect_for_video(self, image, ts):\n"
            "        open(os.environ['TRACK_LOG'], 'a').write(f'{ts}\\n'); return _Result()\n", "utf-8")
        env = {**os.environ, "PYTHONPATH": str(fakes), "TRACK_LOG": str(work / "tracked.txt")}
        mask = lambda *a: subprocess.run([sys.executable, str(SCRIPTS / "retouch" / "mask.py"), "model.task", "clean.mp4", *a],
                                         cwd=work, capture_output=True, text=True, encoding="utf-8", env=env)
        count = lambda name: len(values_raw(name))

        def values_raw(name):
            return subprocess.run(["ffmpeg", "-v", "error", "-i", name, "-f", "rawvideo", "-pix_fmt", "gray", "-"], cwd=work,
                                  capture_output=True).stdout

        r = mask()
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("frames 60,", r.stdout)
        self.assertEqual(count("skin.mkv"), 60 * 32 * 24)
        self.assertEqual(len((work / "tracked.txt").read_text().split()), 60)
        (work / "tracked.txt").unlink()
        r = mask("--range", "30", "45", "--warm", "10")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("frames 15,", r.stdout)
        self.assertEqual(count("skin.mkv"), 15 * 32 * 24)                           # only the stretch is written
        tracked = [int(x) for x in (work / "tracked.txt").read_text().split()]
        self.assertEqual(tracked, [int(i * 1000 / 25) for i in range(20, 45)])       # 10 warm-up frames, then 15; none after
        skin_name = ("maskpar.py", "mask.py")
        text = (REPO / "plugins" / "video-editor" / "skills" / "video-editor" / "references" / "retouch.md").read_text("utf-8")
        for name in skin_name:
            self.assertIn(name, text)

    def test_104_retouched_picture_is_lossless(self):
        doc = (ROOT / "references" / "retouch.md").read_text("utf-8")
        self.assertIn("-c:v libx264 -qp 0 -preset medium -pix_fmt yuv420p retouched.mp4", doc)
        self.assertNotIn("<8-bit in-between encoder> retouched.mp4", doc)
        folder = self.dir / "lossless"
        folder.mkdir(exist_ok=True)
        run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", f"testsrc2=s=320x240:r={FPS}:d=0.5",
             "-c:v", "libx264", "-preset", "ultrafast", "-crf", "12", "clean.mp4"], cwd=folder)
        # The same encode the guide gives for the retouch step, applied to the picture it started from
        run(["ffmpeg", "-v", "error", "-y", "-i", "clean.mp4", "-c:v", "libx264", "-qp", "0", "-preset", "medium",
             "-pix_fmt", "yuv420p", "retouched.mp4"], cwd=folder)
        def frames(name):
            return subprocess.run(["ffmpeg", "-v", "error", "-i", name, "-f", "framemd5", "-"], cwd=folder,
                                  capture_output=True, text=True).stdout
        self.assertTrue(frames("clean.mp4"))
        self.assertEqual(frames("clean.mp4"), frames("retouched.mp4"))           # every frame identical

    def test_103_the_user_manual_is_there(self):
        pdf = REPO / "docs" / "video-editor-manual.pdf"
        self.assertTrue(pdf.read_bytes().startswith(b"%PDF"))
        self.assertGreater(pdf.stat().st_size, 20_000)
        builder = (REPO / "docs" / "manual" / "build_manual.py").read_text("utf-8")
        compile(builder, "build_manual.py", "exec")                              # the builder is valid Python
        self.assertIn("VERSION", builder)                                          # the cover takes the version from the skill
        self.assertIn("docs/video-editor-manual.pdf", (REPO / "README.md").read_text("utf-8"))
        spanish = REPO / "docs" / "video-editor-manual.es.pdf"
        self.assertTrue(spanish.read_bytes().startswith(b"%PDF"))
        self.assertGreater(spanish.stat().st_size, 20_000)
        self.assertIn("docs/video-editor-manual.es.pdf", (REPO / "README.es.md").read_text("utf-8"))
        self.assertIn('L("Contents", "Contenido")', builder)                       # every text is written in both languages

    def test_104_graphics_land_on_the_words_they_belong_to(self):
        sys.path.insert(0, str(SCRIPTS))
        try:
            import moments
        finally:
            sys.path.remove(str(SCRIPTS))
        words = "Hola amigas hoy os cuento tres errores con el retinol el primero es usarlo todos los días y gastar dinero con el Glow Serum este es el secreto de verdad y otra vez dinero".split()
        caps = [{"start": 0.3, "end": 20, "words": [[round(0.3 + i * 0.4, 2), round(0.6 + i * 0.4, 2), w] for i, w in enumerate(words)]}]
        at = lambda w, nth=1: [0.3 + i * 0.4 for i, x in enumerate(words) if x.lower() == w][nth - 1]
        resolved, notes = moments.resolve([
            {"kind": "title", "say": "tres errores", "text": "3 errores"},
            {"kind": "sfx", "say": "dias", "sound": "cash"},                              # accents and case ignored
            {"kind": "emoji", "say": "dinero", "emoji": "X"},
            {"kind": "tag", "say": "glow serum", "name": "Glow Serum", "price": "24,90"},
            {"kind": "zoom", "say": "este es el secreto"},
            {"kind": "emoji", "say": "dinero", "which": 2}], caps, 25, 20)
        by = {m["id"]: m for m in resolved}
        title, emoji, tag, zoom = by["title-1"], by["emoji-3"], by["tag-4"], by["zoom-5"]
        self.assertEqual(title["frame"], round(at("tres") * 25))                            # on a whole frame
        self.assertAlmostEqual(title["start"], round(at("tres") * 25) / 25)
        self.assertEqual(emoji["frame"], round((at("dinero") + 0.10) * 25))                 # 0.1 s after its word
        self.assertEqual(tag["frame"], round((at("glow") + 0.15) * 25))                     # a few frames after the name
        self.assertEqual(zoom["frame"], round((at("este") - 0.10) * 25))                    # a zoom starts just before the stressed words
        self.assertLess(zoom["start"], zoom["word_at"])
        self.assertEqual((tag["props"], emoji["props"]), ({"name": "Glow Serum", "price": "24,90"}, {"emoji": "X"}))
        self.assertEqual([m["start"] for m in resolved], sorted(m["start"] for m in resolved))
        self.assertAlmostEqual(by["emoji-6"]["word_at"], at("dinero", 2))                  # "which": the second time
        self.assertTrue(any('"dinero" is said 2 times' in n for n in notes))                # the first emoji chose without saying which
        self.assertEqual(emoji["sounds"][0]["sound"], "pop")
        self.assertEqual(zoom["sounds"][0]["ms"], round((zoom["start"] - 0.2) * 1000))      # whoosh peaks 0.2 s in: delayed that much less
        self.assertEqual(by["sfx-2"]["sounds"][0]["sound"], "cash")
        self.assertTrue(any("sound effects within" in n for n in notes))                    # four effects in 10 s is busy
        # a phrase that isn't said stops with the closest wording; "also" and "fuzzy" are the ways out
        with self.assertRaises(ValueError) as e:
            moments.resolve([{"kind": "tag", "say": "gloh serum"}], caps, 25)
        self.assertIn("Closest", str(e.exception))
        self.assertIn("glow serum", str(e.exception))
        r, _ = moments.resolve([{"kind": "tag", "say": "gloh serum", "also": ["glow serum"]}], caps, 25)
        self.assertAlmostEqual(r[0]["word_at"], at("glow"))
        r, n = moments.resolve([{"kind": "tag", "say": "glow sirum", "fuzzy": True}], caps, 25)
        self.assertAlmostEqual(r[0]["word_at"], at("glow"))
        self.assertTrue(any("fuzzy" in x for x in n))
        # two moments on one layer too close are refused; a longer overlap is trimmed to end before the next
        with self.assertRaises(ValueError) as e:
            moments.resolve([{"kind": "emoji", "say": "hoy"}, {"kind": "emoji", "say": "os"}], caps, 25)
        self.assertIn("keep one", str(e.exception))
        r, n = moments.resolve([{"kind": "emoji", "say": "cuento", "hold": 3}, {"kind": "emoji", "say": "errores"}], caps, 25)
        self.assertAlmostEqual(r[0]["end"], r[1]["start"] - 1 / 25, places=2)
        self.assertTrue(any("do not overlap" in x for x in n))
        # an exact time works, a sound on the first word is flagged, and nothing may start after the end
        r, n = moments.resolve([{"kind": "sfx", "at": 1.0, "sound": "pop", "id": "hit"}], caps, 25)
        self.assertEqual((r[0]["id"], r[0]["frame"]), ("hit", 25))
        _, n = moments.resolve([{"kind": "sfx", "say": "hola", "sound": "pop"}], caps, 25)
        self.assertTrue(any("first word" in x for x in n))
        with self.assertRaises(ValueError):
            moments.resolve([{"kind": "emoji", "say": "otra vez"}], caps, 25, length=10)
        busy = [{"kind": "tag", "say": "hoy"}, {"kind": "title", "say": "cuento"}, {"kind": "pop", "say": "errores"},
                {"kind": "emoji", "say": "retinol"}]
        _, n = moments.resolve(busy, caps, 25)
        self.assertTrue(any("busy" in x and "graphics" in x for x in n))
        # the command line writes the file
        work = self.dir / "moments"
        work.mkdir()
        (work / "captions.json").write_text(json.dumps(caps), "utf-8")
        (work / "moments.json").write_text(json.dumps([{"kind": "emoji", "say": "retinol", "emoji": "X"}]), "utf-8")
        r = subprocess.run([sys.executable, "-I", str(SCRIPTS / "moments.py"), "moments.json", "--fps", "30"], cwd=work,
                           capture_output=True, text=True, encoding="utf-8")
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        out = json.loads((work / "moments-resolved.json").read_text("utf-8"))
        self.assertEqual(out["fps"], 30)
        self.assertEqual(out["moments"][0]["frame"], round((at("retinol") + 0.10) * 30))
        self.assertIn("setpts=PTS-STARTPTS+<frame>/(30*TB)", r.stdout)
        bad = subprocess.run([sys.executable, "-I", str(SCRIPTS / "moments.py"), "moments.json", "--fps", "30", "--captions", "nope.json"],
                             cwd=work, capture_output=True, text=True, encoding="utf-8")
        self.assertNotEqual(bad.returncode, 0)
        graphics = (ROOT / "references" / "graphics.md").read_text("utf-8")
        self.assertIn("Placing graphics on words", graphics)
        self.assertIn("moments.py", (ROOT / "references" / "sound.md").read_text("utf-8"))

    def test_105_notes_on_a_stretch_change_only_what_was_marked(self):
        sys.path.insert(0, str(SCRIPTS))
        try:
            import review
        finally:
            sys.path.remove(str(SCRIPTS))
        scenes = [{"start": 0, "end": 4.8, "job": "hook"}, {"start": 4.8, "end": 12, "job": "point"}]
        # a range can be written several ways, and a single moment means that second
        self.assertEqual(review.parse_range("0:12-0:18"), (12.0, 18.0))
        self.assertEqual(review.parse_range("12 to 18.5"), (12.0, 18.5))
        self.assertEqual(review.parse_range("1:02:03 – 1:02:10"), (3723.0, 3730.0))
        self.assertEqual(review.parse_range("0:41"), (41.0, 42.0))
        self.assertEqual(review.parse_range("scene 2", scenes), (4.8, 12.0))
        for bad in ("0:18-0:12", "soon", "scene 9"):
            with self.assertRaises(ValueError):
                review.parse_range(bad, scenes)
        with self.assertRaises(ValueError):
            review.parse_range("scene 1")                                              # needs the storyboard
        self.assertEqual(review.parse_line("0:12-0:18 change: caption smaller"), (12.0, 18.0, "change", "caption smaller"))
        self.assertEqual(review.parse_line("0:30-0:36 deja")[2:], ("keep", ""))          # Spanish kinds
        self.assertEqual(review.parse_line("0:41 pregunta: por qué el whoosh?")[2:], ("question", "por qué el whoosh?"))
        with self.assertRaises(ValueError):
            review.parse_line("0:12-0:18 caption smaller")                               # no kind: nothing recorded

        work = self.dir / "review"
        work.mkdir()
        (work / "storyboard.json").write_text(json.dumps({"scenes": scenes}), "utf-8")
        words = [[round(0.3 + i * 0.4, 2), round(0.6 + i * 0.4, 2), w] for i, w in enumerate("uno dos tres cuatro cinco seis siete ocho nueve diez once doce trece catorce quince dieciseis".split())]
        (work / "captions.json").write_text(json.dumps([{"start": 0.3, "end": 7, "words": words}]), "utf-8")
        (work / "moments.json").write_text(json.dumps({"fps": 25, "moments": [{"kind": "emoji", "say": "cinco", "start": 2.0, "end": 3.7}]}), "utf-8")
        run = lambda *a: subprocess.run([sys.executable, "-I", str(SCRIPTS / "review.py"), *a], cwd=work, capture_output=True,
                                        text=True, encoding="utf-8")
        r = run("import", "review.json", "--storyboard", "storyboard.json", "--text",
                "0:03-0:06 change: caption smaller\n0:08 to 0:11 keep\nscene 2 cut\n0:09 question: why the tag?")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("m3  cut      0:04.8-0:12.0", r.stdout)
        self.assertIn("CONFLICT: m3 overlaps keep m2", r.stdout)                         # a cut over a keep: ask which wins
        bad = run("import", "review.json", "--text", "0:20-0:25 caption")                 # nothing is recorded from a bad line
        self.assertNotEqual(bad.returncode, 0)
        self.assertEqual(len(json.loads((work / "review.json").read_text("utf-8"))["marks"]), 4)
        self.assertNotEqual(run("add", "review.json", "0:20-0:22", "change").returncode, 0)   # a change needs a note
        listed = run("list", "review.json", "--captions", "captions.json", "--storyboard", "storyboard.json", "--moments", "moments.json")
        self.assertIn("4 open (1 change, 1 cut, 1 keep, 1 question)", listed.stdout)
        self.assertIn('says: "', listed.stdout)
        self.assertIn("scene 1 (hook)", listed.stdout)
        self.assertIn('emoji "cinco" at 0:02.0', listed.stdout)
        self.assertIn("Leave exactly as they are: 0:08.0-0:11.0 (m2)", listed.stdout)
        # the keep wins here: the cut is replaced by a change that stays clear of it
        self.assertEqual(run("done", "review.json", "m3", "the user kept 0:08 to 0:11, so no cut").returncode, 0)
        # after editing: only inside a change or cut, never touching a keep
        ok = run("touched", "review.json", "0:03.5-0:05")
        self.assertEqual(ok.returncode, 0, ok.stdout)
        out = run("touched", "review.json", "0:03.5-0:05", "0:09-0:10", "0:20-0:21")
        self.assertEqual(out.returncode, 1)
        self.assertIn("touches a keep (m2)", out.stdout)
        self.assertIn("0:20.0-0:21.0 is not inside any open change or cut", out.stdout)
        # statuses: progress, a question is answered not edited, done needs a line, reopen
        self.assertIn("m1: working", run("progress", "review.json", "m1").stdout)
        self.assertEqual(run("done", "review.json", "m1").returncode, 1)                  # the user reads this line
        self.assertEqual(run("reply", "review.json", "m4", "it is on the product named at 0:09").returncode, 0)
        marks = {m["id"]: m for m in json.loads((work / "review.json").read_text("utf-8"))["marks"]}
        self.assertEqual((marks["m4"]["status"], marks["m4"]["reply"]), ("done", "it is on the product named at 0:09"))
        self.assertEqual(run("reply", "review.json", "m1", "bigger or only bolder?").returncode, 0)
        marks = {m["id"]: m for m in json.loads((work / "review.json").read_text("utf-8"))["marks"]}
        self.assertEqual(marks["m1"]["status"], "working")                               # a question back leaves it open
        self.assertEqual(run("done", "review.json", "m1", "caption 20% bigger from 0:03 to 0:06").returncode, 0)
        self.assertEqual(run("reopen", "review.json", "m1").returncode, 0)
        self.assertIn("No mark m9", run("done", "review.json", "m9", "x").stderr)
        # after a cut removes 2 s before 0:08, the later marks follow the video, closed ones too (m4 is done)
        self.assertIn("Moved 2 mark(s)", run("shift", "review.json", "--after", "6", "--by", "-2").stdout)
        marks = {m["id"]: m for m in json.loads((work / "review.json").read_text("utf-8"))["marks"]}
        self.assertEqual((marks["m2"]["start"], marks["m2"]["end"]), (6.0, 9.0))
        self.assertEqual(marks["m4"]["start"], 7.0)                                       # a done mark moved from 0:09
        self.assertEqual(marks["m1"]["start"], 3.0)
        self.assertIn("m4", run("list", "review.json", "--all").stdout)                   # closed marks only with --all
        self.assertNotIn("m4", run("list", "review.json").stdout)
        skill = (ROOT / "SKILL.md").read_text("utf-8")
        self.assertIn("references/review.md", skill)
        ref = (ROOT / "references" / "review.md").read_text("utf-8")
        for kept in ("review.py touched", "keep` marks are promises", "A `question` is never an edit"):
            self.assertIn(kept, ref)

    def test_106_graphics_are_checked_against_the_face(self):
        try:
            import numpy as np
        except ImportError:
            self.skipTest("numpy not installed")
        sys.path.insert(0, str(SCRIPTS))
        try:
            import faceclear
        finally:
            sys.path.remove(str(SCRIPTS))
        # the geometry: the face outline gets room for hair, sides and chin; the share covered is measured on the pixels
        box = faceclear.padded((100, 100, 200, 220), 540, 960)
        self.assertEqual(box, (92, 70, 208, 226))
        alpha = np.zeros((960, 540), np.uint8)
        alpha[0:100, :] = 255                                                     # a bar above the face
        self.assertAlmostEqual(faceclear.covered(alpha, box), 30 / 156, places=3)  # only the hair margin rows 70 to 100
        alpha[:] = 0
        alpha[400:500, 0:300] = 255                                               # below the face, to the left: away from it
        self.assertEqual(faceclear.covered(alpha, box), 0.0)
        alpha[:] = 255
        self.assertEqual(faceclear.covered(alpha, box), 1.0)
        alpha[:] = 0
        alpha[300:400, 100:200] = 255
        self.assertEqual(faceclear.advice(alpha, box), "move it down")
        alpha[:] = 0
        alpha[100:200, 400:540] = 255
        self.assertEqual(faceclear.advice(alpha, box), "move it to the right")
        # the command, on pictures made here and face boxes given by hand (no MediaPipe needed)
        work = self.dir / "faceclear"
        work.mkdir()
        ff = lambda *a: subprocess.run(["ffmpeg", "-v", "error", "-y", *a], cwd=work, check=True)
        ff("-f", "lavfi", "-i", "testsrc2=s=540x960:r=25:d=4", "-pix_fmt", "yuv420p", "base.mp4")

        def graphic(name, x0, x1, y0, y1):
            ff("-f", "lavfi", "-i", f"color=c=black:s=540x960:r=25:d=2,format=rgba,geq=r=255:g=0:b=0:a='if(gte(X,{x0})*lte(X,{x1})*gte(Y,{y0})*lte(Y,{y1}),255,0)'",
               "-c:v", "prores_ks", "-profile:v", "4444", "-pix_fmt", "yuva444p10le", f"{name}.mov")

        graphic("on", 150, 350, 150, 350)             # right on the face
        graphic("clear", 20, 520, 700, 900)           # low in the frame, well away
        graphic("edge", 300, 540, 100, 400)           # overlapping the right side of the face
        ff("-f", "lavfi", "-i", "color=c=red:s=540x960:r=25:d=2", "-pix_fmt", "yuv420p", "solid.mp4")
        (work / "faces.json").write_text(json.dumps({str(t / 4): [0.30, 0.12, 0.60, 0.35] for t in range(0, 17)}), "utf-8")   # a face, 0.30-0.60 wide
        run = lambda *a: subprocess.run([sys.executable, "-I", str(SCRIPTS / "faceclear.py"), "base.mp4", "--boxes", "faces.json", *a],
                                        cwd=work, capture_output=True, text=True, encoding="utf-8")
        bad = run("--overlay", "on.mov@1", "--overlay", "clear.mov@1")
        self.assertEqual(bad.returncode, 1, bad.stdout + bad.stderr)
        self.assertIn("FAIL: on.mov (from 0:01.00) covers", bad.stdout)
        self.assertNotIn("clear.mov (from", bad.stdout)                           # nothing to say about a clear graphic
        self.assertIn("Result: FAIL", bad.stdout)
        good = run("--overlay", "clear.mov@1")
        self.assertEqual((good.returncode, "Result: OK" in good.stdout), (0, True), good.stdout)
        warn = run("--overlay", "edge.mov@1", "--fail", "90")
        self.assertEqual(warn.returncode, 0, warn.stdout)
        self.assertIn("WARN: edge.mov", warn.stdout)
        solid = run("--overlay", "solid.mp4@1")                                   # no transparency: said, not guessed
        self.assertIn("no transparency", solid.stdout)
        self.assertEqual(solid.returncode, 0)
        (work / "none.json").write_text("{}", "utf-8")                            # no face found: skipped and said
        none = subprocess.run([sys.executable, "-I", str(SCRIPTS / "faceclear.py"), "base.mp4", "--boxes", "none.json", "--overlay", "on.mov@1"],
                              cwd=work, capture_output=True, text=True, encoding="utf-8")
        self.assertIn("no face found", none.stdout)
        self.assertEqual(none.returncode, 0)
        self.assertNotEqual(run("--overlay", "on.mov").returncode, 0)            # file@seconds is required
        self.assertNotEqual(subprocess.run([sys.executable, "-I", str(SCRIPTS / "faceclear.py"), "base.mp4", "--overlay", "on.mov@1"],
                                           cwd=work, capture_output=True).returncode, 0)   # needs --model or --boxes
        self.assertIn("faceclear.py", (ROOT / "SKILL.md").read_text("utf-8"))
        self.assertIn("faceclear.py", (REPO / "docs" / "es" / "SKILL.es.md").read_text("utf-8"))

    def test_108_more_sound_effects_with_their_credits(self):
        import struct
        import wave
        sfx = ROOT / "scripts" / "sfx"
        sys.path.insert(0, str(SCRIPTS))
        try:
            import moments
        finally:
            sys.path.remove(str(SCRIPTS))
        # the new files mix like the old ones (16-bit, 48 kHz, stereo) and are loudest where the table says
        for name in ("pop-soft", "whoosh-soft", "shutter", "whoosh", "sparkle"):
            with wave.open(str(sfx / f"{name}.wav")) as w:
                self.assertEqual((w.getsampwidth(), w.getnchannels(), w.getframerate()), (2, 2, 48000), name)
                frames = w.readframes(w.getnframes())
                self.assertLess(w.getnframes() / 48000, 1.0, name)
            values = struct.unpack("<%dh" % (len(frames) // 2), frames)
            loudest = max(range(len(values)), key=lambda i: abs(values[i])) // 2 / 48000
            self.assertAlmostEqual(loudest, moments.PEAK[name], delta=0.02, msg=name)
        credits = (sfx / "CREDITS.md").read_text("utf-8")
        for kept in ("Earshot", "MIT", "pop/soft", "camera/shutter", "CC0"):
            self.assertIn(kept, credits)
        # a sound of your own can be given its loudest moment
        caps = [{"start": 0.3, "end": 3, "words": [[0.3, 0.6, "hola"], [2.0, 2.4, "puerta"]]}]
        moved, _ = moments.resolve([{"kind": "sfx", "say": "puerta", "sound": "knock"}], caps, 25, peaks={"knock": 0.1})
        self.assertEqual(moved[0]["sounds"][0]["ms"], round((moved[0]["start"] - 0.1) * 1000))
        plain, _ = moments.resolve([{"kind": "sfx", "say": "puerta", "sound": "knock"}], caps, 25)
        self.assertEqual(plain[0]["sounds"][0]["ms"], round(plain[0]["start"] * 1000))        # unknown: counted as 0
        shutter, _ = moments.resolve([{"kind": "sfx", "say": "puerta", "sound": "shutter"}], caps, 25)
        self.assertEqual(shutter[0]["sounds"][0]["ms"], round((shutter[0]["start"] - 0.12) * 1000))
        sound = (ROOT / "references" / "sound.md").read_text("utf-8")
        for kept in ("Earshot", "not from PyPI", "pop-soft.wav", "--sfx-peak", "Offer it only when the user wants"):
            self.assertIn(kept.replace("not from PyPI", "**not from PyPI**") if kept == "not from PyPI" else kept, sound)

    def test_109_every_skill_file_has_valid_frontmatter(self):
        # a colon followed by a space inside an unquoted description ends the value early and breaks the whole file
        for skill in sorted((REPO / "plugins").glob("*/skills/*/SKILL.md")):
            front = skill.read_text("utf-8").split("---")[1]
            lines = [l for l in front.splitlines() if l.strip()]
            self.assertTrue(lines[0].startswith("name: "), skill)
            description = next(l for l in lines if l.startswith("description: "))[len("description: "):]
            self.assertNotRegex(description, r":\s", f"{skill.relative_to(REPO)}: write the description without ': ' (or quote it)")
            self.assertTrue(all(re.match(r"^[a-z-]+:", l) for l in lines), f"{skill.relative_to(REPO)}: frontmatter line not 'key: value'")

    def test_95_the_marketplace_has_the_video_editor(self):
        market = json.loads((REPO / ".claude-plugin" / "marketplace.json").read_text("utf-8"))
        self.assertEqual([p["name"] for p in market["plugins"]], ["video-editor"])
        # the plugin submitted to the directory makes no synthetic voices
        for f in (REPO / market["plugins"][0]["source"]).resolve().rglob("*"):
            if f.is_file() and f.suffix in (".md", ".py", ".json", ".tsx", ".ts"):
                self.assertNotRegex(f.read_text("utf-8", errors="ignore").lower(), r"piper|rhubarb|text-to-speech|puppet-video",
                                    str(f.relative_to(REPO)))

    def test_96_listing_icon_fits_the_directory(self):
        try:
            from PIL import Image
        except ImportError:
            self.skipTest("Pillow not installed")
        icon = REPO / "plugins" / "video-editor" / ".claude-plugin" / "icon.png"
        with Image.open(icon) as im:
            self.assertEqual(im.width, im.height)
            self.assertTrue(512 <= im.width <= 2048)
        self.assertLess(icon.stat().st_size, 2 * 1024 * 1024)

    def test_45_updater_leaves_a_plugin_install_alone(self):
        home = self.dir / "upd-plugin"
        skill = home / ".claude" / "plugins" / "cache" / "malenaaza" / "video-editor" / "2.2.0" / "skills" / "video-editor"
        shutil.copytree(ROOT, skill, ignore=shutil.ignore_patterns("__pycache__"))
        (skill / "VERSION").write_text("1.0.0\n", "utf-8")
        result = self._update(skill, home)
        self.assertIn("plugin", result.stdout)
        self.assertEqual((skill / "VERSION").read_text("utf-8").strip(), "1.0.0")     # nothing replaced
        self.assertFalse((home / "backups").exists())
        check = self._update(skill, home, "--check").stdout
        self.assertIn("/plugin", check)
        self.assertNotIn("--remove-old-copy", check)                                   # no move offered to a plugin

    def test_46_old_copy_is_offered_the_move_and_removed_safely(self):
        home, skill = self._installed_copy("upd-move", version="1.0.0")
        self.assertIn("claude plugin install video-editor@malenaaza", self._update(skill, home, "--check").stdout)
        (skill / "my-setup.md").write_text("# settings\n", "utf-8")
        out = script("update_skill.py", "--remove-old-copy", "--old-copy", skill, "--backup-dir", home / "backups",
                     "--settings-dir", home / "settings", cwd=self.dir)
        self.assertIn("Removed the old copy", out)
        self.assertFalse(skill.exists())
        backup = next((home / "backups").iterdir())
        self.assertEqual((backup / "VERSION").read_text("utf-8").strip(), "1.0.0")        # nothing lost
        self.assertEqual((home / "settings" / "my-setup.md").read_text("utf-8"), "# settings\n")
        clone = self.dir / "upd-move-clone"
        shutil.copytree(ROOT, clone / "video-editor", ignore=shutil.ignore_patterns("__pycache__"))
        (clone / ".git").mkdir()
        refused = subprocess.run([sys.executable, "-I", str(SCRIPTS / "update_skill.py"), "--remove-old-copy", "--old-copy",
                                  str(clone / "video-editor"), "--backup-dir", str(home / "b2")], capture_output=True, text=True)
        self.assertNotEqual(refused.returncode, 0)
        self.assertTrue((clone / "video-editor" / "SKILL.md").exists())                 # a developer's clone is never removed

    def test_47_typewriter_clicks_follow_the_letters(self):
        out = script("sfx/typing.py", "--line", "Mi rutina de", "--line", "5 minutos", "--lps", "16", "--start", "0.13",
                     "--out", "typing.wav", cwd=self.dir)
        self.assertIn("9 clicks", out)                     # every other letter, never a space: 17 letters -> 9 clicks
        self.assertIn("typing ends at 1.44 s", out)        # 0.13 + 21 characters / 16
        import wave
        w = wave.open(str(self.dir / "typing.wav"))
        self.assertAlmostEqual(w.getnframes() / w.getframerate(), 1.44 + 0.3, delta=0.01)
        title = (SCRIPTS / "remotion" / "TitleCard.tsx").read_text("utf-8")
        default_props = next(l for l in title.splitlines() if "defaultProps=" in l)
        self.assertNotIn("highlight", default_props)       # a sample highlight would leak into real titles
        self.assertIn('"typewriter"', title)

    def test_48_word_highlight_props_match_the_captions(self):
        words = [("Mi", .2, .35), ("rutina", .35, .75), ("de", .75, .85), ("5", .85, 1.05), ("minutos.", 1.05, 1.5),
                 ("para", 1.65, 1.85), ("una", 1.85, 2.0), ("piel", 2.0, 2.3), ("luminosa", 2.3, 2.9)]
        (self.dir / "wv.json").write_text(json.dumps({"segments": [{"words": [
            {"word": " " + w, "start": s, "end": e} for w, s, e in words]}]}), "utf-8")
        script("captions.py", "wv.json", "--on-cut", "--length", "3", "--font", "DejaVu Sans", "--upper",
               "--no-punctuation", "--two-lines", "12", "--out", "wc.ass", "--remotion-props", "wc-props.json",
               "--accent-color", "#123456", "--fps", "25", "--margin-v", "300", cwd=self.dir)
        caps = json.loads((self.dir / "wc.json").read_text("utf-8"))
        props = json.loads((self.dir / "wc-props.json").read_text("utf-8"))
        self.assertEqual(props["length"], 3)
        self.assertEqual((props["accentColor"], props["fps"], props["bottom"]), ("#123456", 25, 300))
        self.assertEqual(len(props["captions"]), len(caps))
        for c, p in zip(caps, props["captions"]):
            self.assertEqual((c["start"], c["end"]), (p["start"], p["end"]))
            self.assertEqual([w[:2] for w in c["words"]], [w[:2] for w in p["words"]])
            self.assertEqual(" ".join(w[2] for w in p["words"]), c["text"])   # shown as the captions show it
            if len(c["text"]) > 12:                                           # long captions keep their two lines
                self.assertGreater(p["breakAfter"], 0)
        self.assertIn("MINUTOS", [w[2] for p in props["captions"] for w in p["words"]])  # full stop dropped
        tsx = (SCRIPTS / "remotion" / "WordCaptions.tsx").read_text("utf-8")
        default_props = next(l for l in tsx.splitlines() if "defaultProps=" in l)
        self.assertIn("captions: []", default_props)        # sample captions would leak into real videos

    def test_49_a_part_in_black_and_white(self):
        run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "testsrc2=s=160x120:r=25:d=4", "-pix_fmt", "yuv420p",
             "colour.mp4"], cwd=self.dir)
        out = script("mono.py", "--part", "1", "2.5", "--fade", "0.3", "--length", "4", cwd=self.dir)
        self.assertIn("from 1.00 to 2.50 s", out)
        chain = (self.dir / "mono.txt").read_text("utf-8").strip()
        stats = run(["ffmpeg", "-v", "error", "-i", "colour.mp4", "-vf",
                     chain + ",signalstats,metadata=print:key=lavfi.signalstats.SATAVG:file=-", "-f", "null", "-"],
                    cwd=self.dir)
        sat = [float(l.split("=")[1]) for l in stats.splitlines() if "SATAVG" in l]
        self.assertEqual(len(sat), 100)
        at = lambda t: sat[round(t * 25)]
        self.assertGreater(min(at(0.2), at(0.9), at(2.6), at(3.6)), 20)      # colour before and after
        self.assertLess(at(1.75), 1)                                          # grey in the middle
        self.assertTrue(1 < at(1.12) < at(0.9))                               # fading, not switched
        # a phrase from the captions, joined parts, and a part past the end
        (self.dir / "captions.json").write_text(json.dumps([
            {"start": 0.0, "end": 1.2, "words": [[0.1, 0.5, "Antes"], [0.5, 1.0, "tenía"]]},
            {"start": 1.2, "end": 3.0, "words": [[1.3, 1.8, "y"], [1.8, 2.6, "ahora"]]}]), "utf-8")
        out = script("mono.py", "--say", "antes", "--until", "Y AHORA", cwd=self.dir)
        self.assertIn("from 0.10 to 2.60 s", out)
        out = script("mono.py", "--part", "1", "2", "--part", "1.5", "3", "--fade", "0", cwd=self.dir)
        self.assertIn("from 1.00 to 3.00 s", out)
        self.assertIn("gte(t,1.000)*lt(t,3.000)", (self.dir / "mono.txt").read_text("utf-8"))  # --fade 0: a hard switch
        bad = subprocess.run([sys.executable, "-I", str(SCRIPTS / "mono.py"), "--part", "3", "5", "--length", "4"],
                             cwd=self.dir, capture_output=True, text=True)
        self.assertNotEqual(bad.returncode, 0)
        self.assertIn("past the end", bad.stderr)

    def test_50_push_in_is_smooth_and_keeps_the_head(self):
        sys.path.insert(0, str(SCRIPTS))
        import pushin
        W, H = 320, 240
        # geometry: room above the head, a close-up, and no room at all
        face = {"centre_x": 160, "centre_y": 120, "head_top": 40, "forehead": 70, "chin": 190, "mouth": 170}
        z, x0, y0, notes = pushin.aim(dict(face, head_top=100), W, H, 1.2)
        self.assertEqual(z, 1.2)
        self.assertGreaterEqual((100 - y0) * z, pushin.HEAD_ROOM - 0.01)
        z, x0, y0, notes = pushin.aim(face, W, H, 1.2)                         # head cut already: keep the forehead
        self.assertTrue(any("close-up" in n for n in notes))
        self.assertGreaterEqual((70 - y0) * z, pushin.HEAD_ROOM - 0.01)
        z, x0, y0, notes = pushin.aim(dict(face, head_top=70, forehead=70), W, H, 1.3, caption_top=200)
        self.assertLess(z, 1.3)                                                # zoom lowered to fit
        self.assertTrue(any("lowered" in n for n in notes))
        self.assertLessEqual((190 - y0) * z, 200.01)
        self.assertGreaterEqual((70 - y0) * z, pushin.HEAD_ROOM - 0.01)
        z, _, _, notes = pushin.aim(dict(face, forehead=30, head_top=30), W, H, 1.2)
        self.assertIsNone(z)                                                   # no room even for 1.04
        # the filter: untouched before, smooth growth, full zoom held, back to the full frame
        run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i",
             "color=gray:s=320x240:r=25:d=4,drawbox=x=150:y=110:w=20:h=20:color=white:t=fill", "-pix_fmt", "yuv420p",
             "-c:v", "libx264", "-crf", "1", "sq.mp4"], cwd=self.dir)
        line = pushin.filter_line(W, H, 25, 1.0, 3.6, 1.5, 160 / 3, 40, 1.0, 0.4)  # x0, y0 = centre * (1 - 1/1.5)
        raw = subprocess.run(["ffmpeg", "-v", "error", "-i", "sq.mp4", "-vf", line, "-f", "rawvideo", "-pix_fmt",
                              "gray", "-"], cwd=self.dir, capture_output=True).stdout
        import numpy as np
        frames = np.frombuffer(raw, np.uint8).reshape(-1, H, W).astype(float)
        size = np.array([((f - 128).clip(0).sum()) ** 0.5 for f in frames])  # grows with the zoom
        self.assertEqual(len(frames), 100)
        self.assertAlmostEqual(size[10] , size[0], delta=0.5)                 # before the push: the full frame
        self.assertAlmostEqual(size[60] / size[0], 1.5, delta=0.05)           # held at full zoom
        self.assertAlmostEqual(size[95], size[0], delta=0.5)                  # back out at the end
        moving = size[24:52]
        self.assertTrue(np.all(np.diff(moving) > -0.2))                       # never shrinks while moving in
        self.assertLess(np.abs(np.diff(moving, 2)).max(), 2.5)                # no jumps
        ys, xs = np.nonzero(frames[60] > 192)
        self.assertAlmostEqual(xs.mean(), 160, delta=1)                       # moved in on the centre, no drift
        self.assertAlmostEqual(ys.mean(), 120, delta=1)

    def test_51_held_product_zone_reaches_past_the_fingers(self):
        try:
            import cv2  # noqa: F401
        except ImportError:
            self.skipTest("needs OpenCV")
        sys.path.insert(0, str(SCRIPTS / "retouch"))
        from handzone import hand_keep
        import numpy as np
        # a hand at the bottom holding something upwards: wrist low, knuckles above it, fingers higher still
        hand = [(200, 500)] + [(160 + 10 * i, 440 - 4 * i) for i in range(8)] + [(200, 420)] + \
               [(170 + 6 * i, 380 + 3 * i) for i in range(11)]
        shape = (600, 400)
        ring = hand_keep(hand, shape, pad=30, reach=0)
        zone = hand_keep(hand, shape, pad=30, reach=0.4)
        cap = (slice(320, 340), slice(170, 200))                                # above the fingers, where a cap is
        self.assertEqual(ring[cap].max(), 0)                                    # the ring alone misses it
        self.assertEqual(zone[cap].min(), 255)                                  # the stretch keeps it sharp
        self.assertEqual(zone[590:, :].max(), 255 if ring[590:, :].max() else 0)  # no stretch the other way
        self.assertLess(zone.mean(), ring.mean() * 1.8)                         # stays near the hand
        lost = hand_keep(hand, shape, pad=30, reach=0.4, missing=5, grow_lost=6)
        self.assertGreater(lost.mean(), zone.mean())                            # grows while the hand is lost
        self.assertTrue(np.all(lost[zone > 0] == 255))

    def test_52_forced_break_after_a_word_with_a_comma(self):
        words = [("Este", 0.0, 0.3), ("es", 0.3, 0.45), ("el", 0.45, 0.6), ("tono", 0.6, 0.9), ("Hypnotize,", 0.9, 1.34),
                 ("que", 1.44, 1.5), ("es", 1.5, 1.62), ("un", 1.62, 1.76)]
        (self.dir / "fb-voice.json").write_text(json.dumps({"segments": [{"words": [
            {"word": " " + w, "start": s, "end": e} for w, s, e in words]}]}), "utf-8")
        (self.dir / "fb-fix.json").write_text(json.dumps({"hypnotize": "Hypnotize|"}), "utf-8")
        script("captions.py", "fb-voice.json", "--on-cut", "--length", "2", "--font", "DejaVu Sans", "--max-words", "8",
               "--max-chars", "60", "--fix", "fb-fix.json", "--out", "fb-caps.ass", cwd=self.dir)
        caps = [c["text"] for c in json.loads((self.dir / "fb-caps.json").read_text("utf-8"))]
        self.assertEqual(caps, ["Este es el tono Hypnotize,", "que es un"])   # the break holds despite the comma

    def test_53_glow_keeps_the_skin_colour_and_hue(self):
        import numpy as np
        sys.path.insert(0, str(SCRIPTS / "retouch"))
        import beautify

        def lab(rgb):  # sRGB (0-255) to CIE Lab, D65
            c = np.asarray(rgb, float) / 255
            c = np.where(c > 0.04045, ((c + 0.055) / 1.055) ** 2.4, c / 12.92)
            xyz = c @ np.array([[0.4124, 0.3576, 0.1805], [0.2126, 0.7152, 0.0722], [0.0193, 0.1192, 0.9505]]).T
            f = np.cbrt(xyz / [0.95047, 1.0, 1.08883])
            L, a, b = 116 * f[1] - 16, 500 * (f[0] - f[1]), 200 * (f[1] - f[2])
            return L, np.hypot(a, b), np.degrees(np.arctan2(b, a))

        def through(rgb, vf):
            # a little noise, like real skin, so the average isn't one rounded value
            out = subprocess.run(["ffmpeg", "-v", "error", "-f", "lavfi", "-i", "color=0x%02X%02X%02X:s=256x256:d=0.1" % rgb,
                                  "-vf", f"format=yuv444p,noise=alls=6:all_seed=7,{vf},format=rgb24", "-frames:v", "1",
                                  "-f", "rawvideo", "-"],
                                 capture_output=True, check=True).stdout
            return np.frombuffer(out, np.uint8).reshape(-1, 3).mean(0)

        for skin in [(230, 190, 165), (205, 150, 125), (160, 110, 85), (110, 72, 55)]:   # light to deep, rosy to golden
            before = lab(through(skin, "null"))
            for g in (0.012, 0.022, 0.035):                                                # light, medium, strong
                after = lab(through(skin, beautify.glow_filter(g)))
                self.assertGreater(after[0], before[0], (skin, g))                         # lighter
                self.assertGreaterEqual(after[1], before[1] - 0.2, (skin, g))              # not paler or greyer
                self.assertLess(abs(after[2] - before[2]), 1.5, (skin, g))                 # not more orange, not pinker

    def test_54_reframe_holds_still_and_follows(self):
        import numpy as np
        sys.path.insert(0, str(SCRIPTS))
        import reframe
        width, height = 1280, 720
        crop_w = reframe.crop_width(height)
        self.assertEqual(crop_w, 404)
        rng = np.random.default_rng(1)
        times = [i * 0.2 for i in range(60)]                                   # 12 s
        # talking in place: small head movements never move the picture
        still = [(t, 640 + rng.normal(0, 12)) for t in times]
        start, moves, gaps = reframe.plan_path(still, width, crop_w)
        self.assertEqual((moves, gaps), ([], []))
        # a quick lean out and back (0.2 s) is ignored; a real step to the side is followed, eased, once
        lean = [(t, 640 + (90 if 2.0 <= t < 2.2 else 0) + 200 * min(max(t - 6, 0), 1)) for t in times]   # step over 1 s
        start, moves, _ = reframe.plan_path(lean, width, crop_w)
        self.assertEqual(len(moves), 1)
        self.assertGreater(moves[0][1] - moves[0][0], 0.3)                    # eased, not a jump
        self.assertAlmostEqual(reframe.centre_at(11.9, start, moves), 840, delta=1)
        # walking across the room: the face never leaves the picture
        walk = [(t, 300 + max(0.0, min(t - 2, 6)) * 110) for t in times]
        start, moves, _ = reframe.plan_path(walk, width, crop_w)
        for t, x in walk:
            self.assertLess(abs(x - reframe.centre_at(t, start, moves)), crop_w * 0.4, t)
        # a cut to another framing is a cut; the crop stays inside the frame; no face holds still and is listed
        cut = [(t, 300 if t < 4 else (None if t < 6 else 1100)) for t in times]
        start, moves, gaps = reframe.plan_path(cut, width, crop_w)
        self.assertEqual(gaps, [(4.0, 6.0)])
        self.assertEqual(moves[-1][0], moves[-1][1])                           # instant
        self.assertLessEqual(reframe.centre_at(11.9, start, moves), width - crop_w / 2)
        # FFmpeg draws the same path: a box that steps right at 6 s stays in the middle of the vertical video
        box = "overlay=x='if(lt(t,6),600,800)':y=300"   # (drawbox reads t only once, so overlay a red square)
        start, moves, _ = reframe.plan_path([(t, 640 if t < 6 else 840) for t in times], width, crop_w)
        line = reframe.filter_line(height, crop_w, start, moves, 360, 640)
        out = self.dir / "reframed.mp4"
        run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", f"color=gray:s={width}x{height}:r=10:d=12",
             "-f", "lavfi", "-i", "color=red:s=80x80:r=10:d=12", "-filter_complex", f"[0][1]{box},{line}",
             "-c:v", "libx264", "-preset", "ultrafast", out])
        for t in (3, 11):
            raw = subprocess.run(["ffmpeg", "-v", "error", "-ss", str(t), "-i", out, "-frames:v", "1", "-f", "rawvideo",
                                  "-pix_fmt", "rgb24", "-"], capture_output=True, check=True).stdout
            frame = np.frombuffer(raw, np.uint8).reshape(640, 360, 3).astype(int)
            red = np.where((frame[..., 0] > 150) & (frame[..., 1] < 100))[1]
            self.assertAlmostEqual(red.mean(), 180, delta=12, msg=t)

    def test_55_youtube_chapters(self):
        folder = self.dir / "chapters"
        folder.mkdir(exist_ok=True)
        caps = [{"start": 0.0, "end": 3.0, "words": [[0.5, 1.0, "Hola"], [1.0, 1.5, "a todos"]]},
                {"start": 40.0, "end": 44.0, "words": [[41.2, 41.6, "Vale,"], [41.6, 42.0, "empecemos"]]},
                {"start": 3700.0, "end": 3705.0, "words": [[3701.0, 3701.5, "Resumen"]]}]
        (folder / "captions.json").write_text(json.dumps(caps), "utf-8")

        def chapters(entries, *extra):
            (folder / "ch.json").write_text(json.dumps(entries), "utf-8")
            return script("chapters.py", "ch.json", *extra, cwd=folder)

        out = chapters([{"title": "Intro", "at": 4},                       # moved to 0:00
                        {"title": "Qué es un prompt", "say": "vale empecemos"},
                        {"title": "Resumen", "say": "resumen"}], "--length", "3800", "--ffmetadata", "ch.ffmeta")
        self.assertEqual((folder / "chapters.txt").read_text("utf-8").splitlines(),
                         ["0:00 Intro", "0:41 Qué es un prompt", "1:01:41 Resumen"])
        self.assertIn("Wrote ch.ffmeta", out)
        meta = (folder / "ch.ffmeta").read_text("utf-8")
        self.assertIn("START=41200", meta)
        self.assertIn("END=3800000", meta)
        for bad, reason in [([{"title": "A", "at": 0}, {"title": "B", "at": 50}], "at least 3"),
                            ([{"title": "A", "at": 30}, {"title": "B", "at": 50}, {"title": "C", "at": 90}], "0:00"),
                            ([{"title": "A", "at": 0}, {"title": "B", "at": 5}, {"title": "C", "at": 90}], "10 s"),
                            ([{"title": "A", "at": 0}, {"title": "B", "say": "no se dice"}, {"title": "C", "at": 90}],
                             "not said")]:
            with self.assertRaises(AssertionError, msg=reason) as err:
                chapters(bad)
            self.assertIn(reason, str(err.exception))

    def test_56_screen_zoom_and_stack(self):
        import numpy as np
        sys.path.insert(0, str(SCRIPTS))
        import screen
        folder = self.dir / "screen"
        folder.mkdir(exist_ok=True)
        # what changed: a pointer-sized blip is ignored, a typed line is found
        a = np.zeros((90, 160), np.uint8)
        b = a.copy()
        b[10:13, 20:23] = 200
        self.assertIsNone(screen.change_box(a, b))
        b[40:48, 30:90] = 200
        self.assertEqual(screen.change_box(a, b)[1:], (10, 70, 38))
        # typing along one line is one zoom; a new page zooms back out
        changes = [(2.0, (100, 120, 70, 40)), (2.5, (175, 120, 70, 40)), (3.0, (250, 120, 70, 40)),
                   (5.0, (0, 0, 1280, 720)), (6.0, None)]
        self.assertEqual(screen.plan_zooms(changes, 1280, 720),
                         [{"at": 0.0, "box": "full"}, {"at": 2.0, "box": [100, 120, 220, 40]}, {"at": 5.0, "box": "full"}])
        # the visible area keeps the video's shape, stays inside the frame and never zooms past the limit
        left, top, w = screen.fit_box([600, 340, 40, 20], 1280, 720, max_zoom=2.5)
        self.assertAlmostEqual(w, 512)
        self.assertTrue(0 <= left <= 1280 - w and 0 <= top <= 720 - w * 720 / 1280)
        # FFmpeg draws it: a white line in the middle of the screen fills much more of the frame once zoomed
        run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "color=0x303030:s=1280x720:r=10:d=4", "-f", "lavfi",
             "-i", "color=white:s=200x40:r=10:d=4", "-filter_complex", "[0][1]overlay=x=540:y=340,format=yuv420p",
             "-c:v", "libx264", "-preset", "ultrafast", "screen.mp4"], cwd=folder)
        (folder / "zooms.json").write_text(json.dumps([{"at": 0, "box": "full"}, {"at": 1, "box": [540, 340, 200, 40]}]),
                                           "utf-8")
        script("screen.py", "zoom", "screen.mp4", "zooms.json", cwd=folder)
        # screen recorders save a variable rate and the zooms count frames: a steady rate comes first
        self.assertRegex((folder / "zoom.txt").read_text("utf-8"), r"^fps=\d+:start_time=0,perspective=")
        run(["ffmpeg", "-v", "error", "-y", "-i", "screen.mp4", filter_flag(), "zoom.txt", "-c:v", "libx264",
             "-preset", "ultrafast", "zoomed.mp4"], cwd=folder)

        def white_share(t):
            raw = subprocess.run(["ffmpeg", "-v", "error", "-ss", str(t), "-i", folder / "zoomed.mp4", "-frames:v", "1",
                                  "-f", "rawvideo", "-pix_fmt", "gray", "-"], capture_output=True, check=True).stdout
            return (np.frombuffer(raw, np.uint8) > 200).mean()
        self.assertGreater(white_share(3.0), white_share(0.5) * 4)
        # the vertical layout: screen on top, speaker below, 1080x1920, sound from the camera
        run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "color=red:s=1920x1080:r=10:d=2", "-f", "lavfi",
             "-i", "sine=d=2", "-c:v", "libx264", "-preset", "ultrafast", "-c:a", "aac", "-shortest", "camera.mp4"],
            cwd=folder)
        script("screen.py", "stack", "zoomed.mp4", "camera.mp4", "--face-x", "1500", cwd=folder)
        run(["ffmpeg", "-v", "error", "-y", "-i", "zoomed.mp4", "-i", "camera.mp4", filter_flag(), "stack.txt",
             "-map", "[v]", "-map", "[a]", "-t", "2", "-c:v", "libx264", "-preset", "ultrafast", "-c:a", "aac",
             "stacked.mp4"], cwd=folder)
        out = run(["ffprobe", "-v", "error", "-show_entries", "stream=codec_type,width,height", "-of", "csv=p=0",
                   "stacked.mp4"], cwd=folder)
        self.assertIn("1080,1920", out)
        self.assertIn("audio", out)
        self.assertEqual(screen.panel_crop(1920, 1080, 1080, 960, 1800), (1216, 1080, 704, 0))   # kept inside

    def test_57_youtube_thumbnail_template(self):
        tsx = (SCRIPTS / "remotion" / "Thumbnail.tsx").read_text("utf-8")
        default_props = next(l for l in tsx.splitlines() if "defaultProps=" in l)
        self.assertIn("lines: []", default_props)          # sample words would leak into real thumbnails
        self.assertNotIn("highlight", default_props)
        self.assertIn("width={1280}", tsx)
        self.assertIn("height={720}", tsx)
        face_box = (SCRIPTS / "cover" / "face_box.py").read_text("utf-8")
        for prop in ("bgWidth", "bgHeight", "faceX", "faceY", "faceSize"):   # what the template needs
            self.assertIn(f'"{prop}"', face_box)
            self.assertIn(f"{prop}:", tsx)

    def test_58_script_markers_in_both_languages(self):
        sys.path.insert(0, str(SCRIPTS))
        import scriptcut
        text = "\n".join(["# Título", "", "Hola, soy Malena.", "", "## [CAPÍTULO] Qué hace", '[PANTALLA] abrir "Claude"',
                          '[SHORT "El truco"]', "Le pido a Claude", "que quite las pausas.", "", "Y listo.", "[/SHORT]",
                          "## [CHAPTER] End", "> smile", "[GRAPHIC] a list",
                          "[CLIP] red-de-luz: slow push through glowing threads of light", "Thanks for watching!"])
        lines, chapters, shorts, notes = scriptcut.parse(text)
        self.assertEqual(lines, ["Hola, soy Malena.", "Le pido a Claude que quite las pausas.", "Y listo.",
                                 "Thanks for watching!"])                    # a paragraph is one line; > is not said
        self.assertEqual(chapters, [{"title": "Qué hace", "line": 1}, {"title": "End", "line": 3}])
        self.assertEqual(shorts, [{"title": "El truco", "first": 1, "last": 2}])
        self.assertEqual(notes, [{"kind": "screen", "text": 'abrir "Claude"', "line": 1},
                                 {"kind": "graphic", "text": "a list", "line": 3},
                                 {"kind": "clip", "text": "red-de-luz: slow push through glowing threads of light",
                                  "line": 3}])                               # an AI clip is a note for the edit

    def test_59_script_keeps_the_last_good_take(self):
        folder = self.dir / "script"
        folder.mkdir(exist_ok=True)
        (folder / "script.md").write_text("\n".join([
            "Hola, soy Malena y hoy os enseño cómo edito mis vídeos con IA.", "", "## [CAPÍTULO] Qué hace la skill",
            '[SHORT "La IA que me ahorra horas"]', "Le pido a Claude que quite las pausas y los errores.", "",
            "Y en dos minutos tengo el vídeo listo.", "[/SHORT]", "", "Esta línea no la digo nunca en el vídeo.", "",
            "## [CHAPTER] Resultado", "Este es el resultado final, ¿qué os parece?"]), "utf-8")
        said = ("hola soy malena y hoy | Hola, soy Malena y hoy os enseno como edito mis videos con IA. | le pido a "
                "claude que quite las pausas y los errores | bueno esto lo grabo otra vez porque me he liado | le pido "
                "a cloud que quite las pausas y errores | y en dos minutos tengo el video listo | este es el resultado "
                "final que os parece")
        words, t = [], 0.5
        for w in said.split():
            if w == "|":
                t += 1.5
                continue
            words.append({"word": " " + w, "start": round(t, 2), "end": round(t + 0.3, 2)})
            t += 0.35
        (folder / "tr.json").write_text(json.dumps({"segments": [{"words": words}]}), "utf-8")
        (folder / "cuts.json").write_text(json.dumps({"remove": [[50, 51, "a cough"], [1, 2, "script: old entry"]]}),
                                          "utf-8")
        out = script("scriptcut.py", "script.md", "tr.json", cwd=folder)
        self.assertIn("5 lines: 4 found, 1 not said", out)
        report = (folder / "script-report.md").read_text("utf-8")
        self.assertIn("NOT SAID: Esta línea", report)
        self.assertIn("bueno esto lo grabo otra vez", report)                  # kept, for the user to decide
        cuts = json.loads((folder / "cuts.json").read_text("utf-8"))["remove"]
        self.assertIn([50, 51, "a cough"], cuts)                               # the user's own cuts stay
        self.assertNotIn([1, 2, "script: old entry"], cuts)                    # its own earlier entries are replaced
        labels = [c[2] for c in cuts]
        self.assertIn("script: false start of line 1", labels)
        self.assertIn("script: other take of line 2", labels)
        first_take = next(c for c in cuts if c[2] == "script: other take of line 2")
        self.assertAlmostEqual(first_take[0], 9.75, delta=0.06)               # the first take of line 2 goes
        self.assertLess(first_take[1], 15.15)                                  # and the aside after it is kept
        self.assertEqual(json.loads((folder / "chapters.json").read_text("utf-8")),
                         [{"title": "Intro", "at": 0}, {"title": "Qué hace la skill", "say": "le pido a cloud"},
                          {"title": "Resultado", "say": "este es el resultado"}])
        self.assertEqual(json.loads((folder / "shorts.json").read_text("utf-8")),
                         [{"title": "La IA que me ahorra horas", "say": "le pido a cloud",
                           "until": "tengo el video listo"}])
        script("scriptcut.py", "script.md", "tr.json", "--drop-unscripted", cwd=folder)
        labels = [c[2] for c in json.loads((folder / "cuts.json").read_text("utf-8"))["remove"]]
        self.assertIn("script: not in the script", labels)

    def test_60_script_cut_builds_with_cutplan(self):
        (self.dir / "sc-script.md").write_text("Hola amigos.\n\nHoy glow serum es genial.\n", "utf-8")
        script("scriptcut.py", "sc-script.md", "tr.json", "--cuts", "sc-cuts.json", cwd=self.dir)
        cuts = json.loads((self.dir / "sc-cuts.json").read_text("utf-8"))["remove"]
        self.assertEqual(len(cuts), 1)                                         # "Hola amigas" is the earlier take
        self.assertLess(cuts[0][0], 0.5)
        self.assertLess(cuts[0][1], 2.5)
        script("cutplan.py", "build", "src.mp4", "tr.json", "--cuts", "sc-cuts.json", "--out", "sc-plan.json",
               cwd=self.dir)
        frames = json.loads((self.dir / "sc-plan.json").read_text("utf-8"))["frames"]
        self.assertGreaterEqual(frames[0][0] / FPS, 1.5)                       # the first take is cut

    def test_61_shorts_from_the_long_video(self):
        folder = self.dir / "shorts-test"
        folder.mkdir(exist_ok=True)
        caps, t = [], 0.0
        for w in ("hola a todos " + "palabra " * 40 + "le pido a claude " + "que quite " * 30 + "tengo el vídeo listo "
                  + "adiós").split():
            caps.append({"start": t, "end": t + 0.4, "words": [[round(t, 2), round(t + 0.38, 2), w.upper()]]})
            t += 0.4
        (folder / "captions.json").write_text(json.dumps(caps), "utf-8")
        (folder / "shorts.json").write_text(json.dumps([
            {"title": "El truco", "say": "Le pido a Claude", "until": "tengo el video listo"},
            {"title": "Corto", "say": "hola a todos", "until": "hola a todos"},
            {"title": "Falta", "say": "esto no se dice"}]), "utf-8")
        out = script("shorts.py", "shorts.json", "--video", "long.mp4", cwd=folder)
        rng = json.loads((folder / "shorts" / "short-1" / "range.json").read_text("utf-8"))
        self.assertAlmostEqual(rng["start"], 43 * 0.4 - 0.02, delta=0.03)       # never into the word before
        self.assertAlmostEqual(rng["end"], (43 + 4 + 60 + 4) * 0.4, delta=0.03)  # room, but not into "adiós"
        words = json.loads((folder / "shorts" / "short-1" / "words.json").read_text("utf-8"))["segments"][0]["words"]
        self.assertEqual(words[0]["word"], " LE")
        self.assertAlmostEqual(words[0]["start"], 0.02, delta=0.03)            # moved to start at 0
        self.assertEqual(words[-1]["word"], " LISTO")
        self.assertIn("reframe.py", (folder / "shorts" / "short-1" / "steps.txt").read_text("utf-8"))
        self.assertIn("under 15 s", out)                                       # "Corto"
        self.assertIn("Short 3 skipped", out)

    def test_67_background_already_blurred(self):
        import numpy as np
        sys.path.insert(0, str(SCRIPTS / "retouch"))
        import blurcheck
        rng = np.random.default_rng(3)
        sharp = (rng.random((480, 640)) > 0.5).astype(np.float32) * 255   # detail everywhere, face and background
        face = (240, 120, 400, 330)                                          # forehead-to-chin box, mid-frame

        def blur(img, k=15):                                                 # a box blur, k times each way
            out = img.copy()
            for axis in (0, 1):
                out = sum(np.roll(out, s, axis=axis) for s in range(-(k // 2), k // 2 + 1)) / k
            return out
        soft = blur(sharp)
        inner, _ = blurcheck.regions(640, 480, face)
        soft[inner[1]:inner[3], inner[0]:inner[2]] = sharp[inner[1]:inner[3], inner[0]:inner[2]]   # face in focus
        r_sharp, r_soft = blurcheck.ratio(sharp, face), blurcheck.ratio(soft, face)
        self.assertEqual(blurcheck.verdict(r_sharp), "sharp")
        self.assertEqual(blurcheck.verdict(r_soft), "already soft")
        self.assertEqual(blurcheck.verdict(0.5), "a little soft")
        # a close-up with no room beside or above the head has nothing to measure
        self.assertIsNone(blurcheck.ratio(sharp, (5, 5, 635, 475)))

    def test_68_footage_check(self):
        sys.path.insert(0, str(SCRIPTS))
        import footcheck
        # the user's real Blackmagic clip, as ffprobe described it (only the fields the check reads)
        blackmagic = {"format": {"bit_rate": "42000000", "tags": {
            "com.apple.quicktime.software": "Blackmagic Cam 3.5.300023",
            "com.apple.quicktime.model": "Apple iPhone 16 Pro Max Front",
            "com.blackmagic-design.shutterSpeed": "1/613",
            "com.blackmagic-design.camera.lensType": "iPhone 16 Pro Max Front"}},
            "streams": [{"codec_type": "video", "width": 3840, "height": 2160, "r_frame_rate": "24/1",
                         "color_transfer": "bt709", "side_data_list": [{"rotation": 90}]},
                        {"codec_type": "audio", "sample_rate": "16000"}]}
        who, findings = footcheck.check(blackmagic, mains=50, target="wide")
        self.assertEqual((who["app"], who["lens"], who["confirmed"]), ("blackmagic", "front", True))
        found = {f["what"]: f for f in findings}
        self.assertIn("choose 25", found["frame rate"]["fix"])
        self.assertIn("1/50", found["shutter"]["fix"])
        self.assertIn("vertical", found["orientation"]["found"])                 # rotated 90: filmed upright
        self.assertIn("Bluetooth", found["sound"]["fix"])
        self.assertIn("camera", found)
        # a good iPhone recording in Spain: nothing to change; in a 60 Hz country the frame rate is flagged
        iphone = {"format": {"bit_rate": "50000000", "tags": {"com.apple.quicktime.make": "Apple",
                                                              "com.apple.quicktime.model": "iPhone 15"}},
                  "streams": [{"codec_type": "video", "width": 3840, "height": 2160, "r_frame_rate": "25/1"},
                              {"codec_type": "audio", "sample_rate": "48000"}]}
        who, findings = footcheck.check(iphone, mains=50, shorts=True, target="wide")
        self.assertEqual((who["app"], findings), ("apple_camera", []))
        _, findings = footcheck.check(iphone, mains=60)
        self.assertIn("Show PAL Formats", findings[0]["fix"])  # same menu, the fps differs
        self.assertIn("30 fps", findings[0]["fix"])
        # HDR, a 1080p horizontal clip for Shorts, and a squeezed file with no camera details
        hdr = {"format": {"bit_rate": "2000000", "tags": {}},
               "streams": [{"codec_type": "video", "width": 1920, "height": 1080, "r_frame_rate": "30/1",
                            "color_transfer": "arib-std-b67"}, {"codec_type": "audio", "sample_rate": "44100"}]}
        who, findings = footcheck.check(hdr, mains=60, shorts=True)
        self.assertIsNone(who["app"])
        self.assertEqual({f["what"] for f in findings}, {"resolution", "HDR", "quality"})
        # end to end on a real file with Blackmagic-style tags written into it
        run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "testsrc2=s=320x180:r=24:d=1", "-f", "lavfi", "-i",
             "sine=d=1:sample_rate=16000", "-c:v", "libx264", "-preset", "ultrafast", "-c:a", "aac",
             "-movflags", "use_metadata_tags", "-metadata", "com.apple.quicktime.software=Blackmagic Cam 3.5",
             "-metadata", "com.blackmagic-design.shutterSpeed=1/500", "fc.mov"], cwd=self.dir)
        out = script("footcheck.py", "fc.mov", "--mains", "50", cwd=self.dir)
        self.assertIn("Blackmagic Camera app", out)
        self.assertIn("1/50", out)
        self.assertIn("16 kHz", out)

    def test_86_forehead_edge_is_gradual(self):
        try:
            import cv2
            import numpy as np
        except ImportError:
            self.skipTest("OpenCV or numpy not installed")
        sys.path.insert(0, str(SCRIPTS / "retouch"))
        import feather
        import settings
        h, w, face_h = 1000, 600, 750.0
        base = np.zeros((h, w), np.float32)
        base[300:, :] = 1.0                                   # the face area: its top edge is at row 300
        tone = np.ones((h, w), np.float32)
        tone[:150, :] = 0.0                                   # hair and background above the forehead: not skin-coloured
        keep = np.ones((h, w), np.float32)
        keep[600:640, 200:400] = 0.0                          # something protected (an eye) inside the face

        def edge_width(m):
            col = m[:420, 100]                                # the top edge only (the protected eye is elsewhere)
            rows = np.nonzero((col > 0.1) & (col < 0.9))[0]
            return int(rows.max() - rows.min() + 1) if len(rows) else 0

        old = feather.soft_skin(base, tone, keep, face_h, 0)
        new = feather.soft_skin(base, tone, keep, face_h, 0.04)
        self.assertLess(edge_width(old), 30)                                  # the old edge: a few pixels wide
        self.assertGreater(edge_width(new), 2 * edge_width(old))              # now a forehead's worth
        self.assertGreaterEqual(edge_width(new), 0.5 * 0.04 * face_h * 2)
        self.assertTrue(0.0 <= new.min() and new.max() <= 1.0)
        self.assertEqual(float(new[:150, :].max()), 0.0)                      # hair and background aren't smoothed
        self.assertLess(float(new[620, 300]), 0.05)                           # the protected part stays untouched
        self.assertGreater(float(new[800, 300]), 0.99)                        # deep inside the face: full strength
        self.assertEqual(float(np.abs(old - cv2.GaussianBlur(base * keep, (0, 0), 9)).max()), 0.0)   # 0 = as before
        self.assertEqual(settings.DEFAULTS["forehead_feather"], 0.04)
        with tempfile.TemporaryDirectory() as tmp:
            for value, ok in ((0, True), (0.07, True), (-0.1, False), (0.5, False), ("soft", False)):
                (Path(tmp) / "retouch.json").write_text(json.dumps({"forehead_feather": value}), "utf-8")
                result = subprocess.run([sys.executable, "-I", "-c",
                    f"import sys; sys.path.insert(0, r'{SCRIPTS / 'retouch'}'); import settings; settings.load()"],
                    cwd=tmp, capture_output=True, text=True)
                self.assertEqual(result.returncode == 0, ok, f"{value}: {result.stderr[-200:]}")

    def test_87_grain_under_brow_is_smoothed_not_kept_as_hair(self):
        try:
            import cv2
            import numpy as np
        except ImportError:
            self.skipTest("OpenCV or numpy not installed")
        sys.path.insert(0, str(SCRIPTS / "retouch"))
        import spots
        rng = np.random.default_rng(5)
        h, w = 700, 900
        luma = np.full((h, w), 190, np.float32) + rng.normal(0, 1.5, (h, w)).astype(np.float32)
        brow = np.zeros((h, w), np.uint8)
        cv2.ellipse(brow, (450, 200), (150, 22), 0, 0, 360, 255, -1)
        cv2.ellipse(luma, (450, 200), (150, 12), 0, 0, 360, 80, -1)            # the brow's dark hairs
        for x in (330, 400, 470, 540):
            cv2.line(luma, (x, 170), (x + 12, 182), 100, 2)                    # hairs poking out above it
        patch = np.zeros((h, w), bool)
        patch[224:246, 380:450] = True                                          # a grainy, shimmery patch right under it
        for _ in range(60):
            x, y = int(rng.integers(382, 448)), int(rng.integers(226, 244))
            cv2.circle(luma, (x, y), int(rng.integers(1, 3)), 150, -1)          # specks 2-5 px wide, 40 levels darker
        for face_h in (600, 1200):                                              # the bigger the face, the wider the old band
            keep = spots.brow_hair_keep(luma, brow, 14, face_h)
            self.assertGreater(float(keep[150:215, 320:580].max()), 0.9, face_h)          # the brow's own hairs stay sharp
            self.assertGreater(float(keep[170:182, 334:344].max()), 0.9, face_h)         # and so do the strays above it
            self.assertLess(float(keep[patch].mean()), 0.2, face_h)             # the grain is skin: it gets smoothed
        old = cv2.GaussianBlur(luma, (0, 0), 20) - luma > 14                     # the 2.14.1 rule at face_h 1200
        zone = cv2.dilate(brow, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (43, 43))) > 0
        _, labels, stats, _ = cv2.connectedComponentsWithStats((old & zone).astype(np.uint8), connectivity=8)
        grown = cv2.dilate(brow, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (14, 14))) > 0
        touching = {i for i in np.unique(labels[grown]) if i}
        self.assertTrue(any((labels == i)[patch].any() for i in touching))      # that rule did attach it to the brow
        skin = np.ones((h, w), np.float32)
        exclude = (brow > 0) | (spots.brow_hair_keep(luma, brow, 14, 600) > 0.2)
        mask = spots.spot_mask(luma, skin, exclude, 600, 14)
        self.assertGreater(float(mask[patch].max()), 0.5)                      # the specks reach the spot pass

    def test_88_shimmer_specks_are_calmed_not_reflections(self):
        try:
            import cv2
            import numpy as np
        except ImportError:
            self.skipTest("OpenCV or numpy not installed")
        sys.path.insert(0, str(SCRIPTS / "retouch"))
        import settings
        import spots
        rng = np.random.default_rng(7)
        h, w = 700, 900
        luma = np.full((h, w), 180, np.float32) + rng.normal(0, 1.0, (h, w)).astype(np.float32)
        patch = np.zeros((h, w), bool)
        patch[230:256, 380:450] = True                                          # a shimmery patch under a brow
        for _ in range(70):
            cv2.circle(luma, (int(rng.integers(382, 448)), int(rng.integers(232, 254))), int(rng.integers(1, 3)), 205, -1)
        cv2.circle(luma, (700, 400), 9, 255, -1)                                # a real reflection: much brighter
        luma[300:340, 100:200] = 215                                            # a broad highlight: not a speck
        skin = np.ones((h, w), np.float32)
        none = np.zeros((h, w), bool)
        bright = spots.spot_mask(luma, skin, none, 700, 8, bright=True)
        self.assertGreater(float(bright[patch].max()), 0.8)                     # the specks reach the mask
        self.assertGreater(float(bright[patch].mean()), 0.1)
        self.assertEqual(float(bright[395:405, 695:705].max()), 0.0)            # a reflection stays as it is
        self.assertEqual(float(bright[310:330, 120:180].max()), 0.0)            # so does a broad highlight
        dark = spots.spot_mask(luma, skin, none, 700, 14)                       # the dark pass ignores bright specks
        self.assertEqual(float(dark[patch].max()), 0.0)
        self.assertEqual((settings.DEFAULTS["shimmer_calm"], settings.DEFAULTS["shimmer_contrast"]), (0.6, 8))
        with tempfile.TemporaryDirectory() as tmp:
            for value, ok in ((0, True), (1, True), (1.5, False), ("a lot", False)):
                (Path(tmp) / "retouch.json").write_text(json.dumps({"shimmer_calm": value}), "utf-8")
                result = subprocess.run([sys.executable, "-I", "-c",
                    f"import sys; sys.path.insert(0, r'{SCRIPTS / 'retouch'}'); import settings; settings.load()"],
                    cwd=tmp, capture_output=True, text=True)
                self.assertEqual(result.returncode == 0, ok, f"{value}: {result.stderr[-200:]}")

    def test_89_fast_masks_match_full_frame(self):
        try:
            import cv2
            import numpy as np
        except ImportError:
            self.skipTest("OpenCV or numpy not installed")
        sys.path.insert(0, str(SCRIPTS / "retouch"))
        import beauty
        import feather
        import roi
        import spots
        rng = np.random.default_rng(3)

        def scene(h, w, cx, cy, fh):
            frame = np.full((h, w, 3), (150, 170, 210), np.uint8)
            frame = cv2.add(frame, rng.integers(0, 12, (h, w, 3), dtype=np.uint8))
            pts = np.zeros((478, 2), np.float32)
            ang = np.linspace(0, 2 * np.pi, 478, endpoint=False)
            pts[:, 0], pts[:, 1] = cx + 0.38 * fh * np.cos(ang), cy + 0.5 * fh * np.sin(ang)
            for k, eye in enumerate(beauty.EYES):
                ex, ey = cx + (-1 if k == 0 else 1) * 0.17 * fh, cy - 0.08 * fh
                for j, i in enumerate(beauty.EYE_OUTLINE[k]):
                    a = 2 * np.pi * j / len(beauty.EYE_OUTLINE[k])
                    pts[i] = (ex + 0.08 * fh * np.cos(a), ey + 0.03 * fh * np.sin(a))
                for j, i in enumerate(eye["lower"]):
                    pts[i] = (ex - 0.08 * fh + 0.02 * fh * j, ey + 0.03 * fh)
                pts[eye["corners"][0]], pts[eye["corners"][1]] = (ex - 0.08 * fh, ey), (ex + 0.08 * fh, ey)
                pts[eye["iris"][0]] = (ex, ey)
                for j, i in enumerate(eye["iris"][1:]):
                    pts[i] = (ex + 0.025 * fh * np.cos(j * np.pi / 2), ey + 0.025 * fh * np.sin(j * np.pi / 2))
                cv2.circle(frame, (int(ex), int(ey)), int(0.025 * fh), (40, 40, 60), -1)
            luma = cv2.cvtColor(frame, cv2.COLOR_BGR2YCrCb)[..., 0].astype(np.float32)
            for _ in range(int(fh / 4)):                                        # dark and bright specks
                cv2.circle(luma, (int(rng.uniform(cx - 0.3 * fh, cx + 0.3 * fh)), int(rng.uniform(cy - 0.3 * fh, cy + 0.4 * fh))),
                           int(rng.integers(1, 4)), float(rng.choice([150, 215])), -1)
            region = np.zeros((h, w), np.uint8)
            cv2.fillPoly(region, [cv2.convexHull(pts.astype(np.int32))], 255)
            tone = np.ones((h, w), np.float32)
            tone[:max(0, int(cy - 0.6 * fh))] = 0
            brow = np.zeros((h, w), np.uint8)
            cv2.ellipse(brow, (int(cx - 0.17 * fh), int(cy - 0.15 * fh)), (int(0.12 * fh), int(0.02 * fh)), 0, 0, 360, 255, -1)
            cv2.ellipse(luma, (int(cx - 0.17 * fh), int(cy - 0.15 * fh)), (int(0.12 * fh), int(0.01 * fh)), 0, 0, 360, 80, -1)
            return frame, luma, pts, tone, region.astype(np.float32) / 255 * tone, brow

        def both(fn):
            roi.FAST = False
            try:
                ref = np.asarray(fn(), np.float32)
            finally:
                roi.FAST = True
            return ref, np.asarray(fn(), np.float32)

        for h, w, cx, cy, fh in ((1280, 720, 360, 600, 650.0), (1280, 720, 360, 500, 200.0), (1280, 720, 60, 600, 600.0)):
            frame, luma, pts, tone, base, brow = scene(h, w, cx, cy, fh)       # a close-up, a small face, a face at the edge
            keep, none, shape = np.ones((h, w), np.float32), np.zeros((h, w), bool), (h, w)
            for feather_share in (0.04, 0):
                ref, fast = both(lambda: feather.soft_skin(base, tone, keep, fh, feather_share))
                self.assertLess(float(np.abs(ref - fast).max()) * 255, 2.0, (fh, feather_share))   # within 2 levels of 255
            ref, fast = both(lambda: spots.brow_hair_keep(luma, brow, 14, fh))
            self.assertLess(float(np.abs(ref - fast).max()), 0.01, fh)
            mask = feather.soft_skin(base, tone, keep, fh, 0.04)
            for bright, contrast in ((False, 14), (True, 8)):
                ref, fast = both(lambda: spots.spot_mask(luma, mask, none, fh, contrast, bright=bright))
                self.assertLess(float(np.mean((ref > 0.5) != (fast > 0.5))), 0.001, (fh, bright))  # a borderline speck may flip
            for fn in (lambda: beauty.under_eye(pts, shape), lambda: beauty.eye_whites(frame, luma, pts, shape)):
                ref, fast = both(fn)
                self.assertEqual(float(np.abs(ref - fast).max()), 0.0, fh)
            # the eyes' and mouth's protection, dilated only in their box: exactly the whole-frame dilation
            eyes = np.zeros(shape, np.uint8)
            for k in range(2):
                cv2.fillConvexPoly(eyes, cv2.convexHull(pts[beauty.EYE_OUTLINE[k]].astype(np.int32)), 255)
            for size in (25, 15, 9):
                element = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (size, size))
                self.assertTrue(np.array_equal(roi.dilate(eyes, element), cv2.dilate(eyes, element)), (fh, size))
            # mask.py works in the face's box plus roi.face_reach: every helper must give exactly the whole-frame mask
            for feather_share in (0.04, 0.2):
                y0, y1, x0, x1 = roi.face_box(pts, shape, roi.face_reach(fh, feather_share))
                corner = np.array([x0, y0], np.float32)

                def inside(fn_full, fn_box):
                    whole = np.asarray(fn_full(), np.float32)
                    local = np.zeros_like(whole)
                    local[y0:y1, x0:x1] = fn_box()
                    return float(np.abs(whole - local).max())

                c = (slice(y0, y1), slice(x0, x1))
                cshape = (y1 - y0, x1 - x0)
                self.assertEqual(inside(lambda: feather.soft_skin(base, tone, keep, fh, feather_share),
                                        lambda: feather.soft_skin(base[c], tone[c], keep[c], fh, feather_share)), 0.0,
                                 (fh, feather_share))
                self.assertEqual(inside(lambda: spots.brow_hair_keep(luma, brow, 14, fh),
                                        lambda: spots.brow_hair_keep(luma[c], brow[c], 14, fh)), 0.0, fh)
                for bright, contrast in ((False, 14), (True, 8)):
                    self.assertEqual(inside(lambda: spots.spot_mask(luma, mask, none, fh, contrast, bright=bright),
                                            lambda: spots.spot_mask(luma[c], mask[c], none[c], fh, contrast,
                                                                    bright=bright)), 0.0, (fh, bright))
                self.assertEqual(inside(lambda: beauty.under_eye(pts, shape),
                                        lambda: beauty.under_eye(pts - corner, cshape)), 0.0, fh)
                self.assertEqual(inside(lambda: beauty.eye_whites(frame, luma, pts, shape),
                                        lambda: beauty.eye_whites(frame[c], luma[c], pts - corner, cshape)), 0.0, fh)
        self.assertGreater(roi.face_reach(700, 0.2), 4 * 0.2 * 700)          # the widest forehead fade fits
        self.assertGreater(roi.face_reach(-50, 0.04), 20)                    # an odd face height still gets a margin
        corner = np.zeros((60, 80), np.uint8)
        corner[:4, :5] = 255                                    # at the frame's corner: the box is cut by the edge
        element = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (25, 25))
        self.assertTrue(np.array_equal(roi.dilate(corner, element), cv2.dilate(corner, element)))
        self.assertEqual(int(roi.dilate(np.zeros((40, 40), np.uint8), element).max()), 0)      # nothing to dilate
        mask_py = (SCRIPTS / "retouch" / "mask.py").read_text("utf-8")
        self.assertNotIn("cv2.dilate(", mask_py)                # every mask.py dilation works in its box
        self.assertIn("teeth[my0:my1, mx0:mx1]", mask_py)      # and the teeth only around the mouth
        self.assertIn("roi.face_box(", mask_py)                # and each frame's masks only in the face's box
        empty = np.zeros((100, 100), np.float32)
        self.assertEqual(float(feather.soft_skin(empty, empty, empty + 1, 80, 0.04).max()), 0.0)   # no face: nothing
        self.assertEqual(float(spots.spot_mask(empty, empty, empty > 0, 80).max()), 0.0)
        self.assertIn("ms a frame", (SCRIPTS / "retouch" / "mask.py").read_text("utf-8"))    # mask.py reports its speed

    def test_90_letters_behind_the_speaker(self):
        try:
            import numpy as np
            from PIL import ImageFont  # noqa: F401
        except ImportError:
            self.skipTest("needs numpy and Pillow")
        font = next((p for p in ("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", "C:/Windows/Fonts/arialbd.ttf",
                                 "/System/Library/Fonts/Supplemental/Arial Bold.ttf") if Path(p).exists()), None)
        if not font:
            self.skipTest("no bold font found")
        folder = self.dir / "behind"
        folder.mkdir(exist_ok=True)
        run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "color=gray:s=540x960:r=30:d=3", "-f", "lavfi", "-i",
             "sine=d=3", "-c:v", "libx264", "-preset", "ultrafast", "-pix_fmt", "yuv420p", "-c:a", "aac",
             "retouched.mp4"], cwd=folder)
        run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "color=white:s=270x480:r=30:d=3", "-vf",   # half size
             "drawbox=x=135:y=0:w=135:h=480:color=black:t=fill,format=gray", "-c:v", "ffv1", "bgmask.mkv"], cwd=folder)
        (folder / "captions.json").write_text(json.dumps([{"start": 0.5, "end": 2.5, "text": "la inteligencia artificial",
            "words": [[0.5, 0.7, "la"], [0.7, 1.4, "inteligencia"], [1.4, 2.5, "artificial"]]}]), "utf-8")
        out = script("behindtext.py", "HOLA|IA", "--say", "inteligencia artificial", "--font", font, "--color",
                     "#FF0000", "--fade", "0", cwd=folder)
        self.assertIn("from 0.70 to 2.50 s", out)                              # to the end of that caption
        self.assertIn("scaled to 540x960", out)
        run(["ffmpeg", "-v", "error", "-y", "-i", "retouched.mp4", "-i", "bgmask.mkv", "-loop", "1", "-framerate", "30",
             "-i", "behindtext.png", filter_flag(), "behindtext.txt", "-map", "[v]", "-map", "0:a?", "-c:v", "libx264",
             "-preset", "ultrafast", "-pix_fmt", "yuv420p", "-c:a", "copy", "behind.mp4"], cwd=folder)
        frames = run(["ffprobe", "-v", "error", "-count_frames", "-select_streams", "v:0", "-show_entries",
                      "stream=nb_read_frames", "-of", "csv=p=0", "behind.mp4"], cwd=folder)
        self.assertEqual(int(frames.strip()), 90)                              # no frame lost or added

        def red_at(t):
            raw = subprocess.run(["ffmpeg", "-v", "error", "-ss", str(t), "-i", "behind.mp4", "-frames:v", "1", "-f",
                                  "rawvideo", "-pix_fmt", "rgb24", "-"], cwd=folder, capture_output=True).stdout
            f = np.frombuffer(raw, np.uint8).reshape(960, 540, 3).astype(int)
            red = (f[..., 0] > 180) & (f[..., 1] < 80)
            return red[:, :260].sum(), red[:, 280:].sum()

        self.assertEqual(red_at(0.3), (0, 0))                                  # not yet
        left, right = red_at(1.6)
        self.assertGreater(left, 2000)                                         # the letters show in the background
        self.assertEqual(right, 0)                                             # and never over the speaker
        self.assertEqual(red_at(2.8), (0, 0))                                  # gone again

    def test_90b_things_circle_the_speaker(self):
        try:
            import numpy as np
            from PIL import Image, ImageDraw
        except ImportError:
            self.skipTest("needs numpy and Pillow")
        folder = self.dir / "orbit"
        folder.mkdir(exist_ok=True)
        w, h, face = 540, 960, (185, 240, 355, 480)
        for name, back, body in (("shot", (128, 128, 128), (60, 60, 160)), ("mask", (255,) * 3, (0,) * 3)):
            img = Image.new("RGB", (w, h), back)
            d = ImageDraw.Draw(img)
            d.ellipse(face, fill=body)
            d.rectangle((235, 440, 305, 530), fill=body)
            d.rounded_rectangle((90, 505, 450, 1100), radius=85, fill=body)
            img.save(folder / f"{name}.png")
        Image.new("RGBA", (80, 80), (255, 0, 0, 255)).save(folder / "photo.png")
        dot = Image.new("RGBA", (80, 80), (0, 0, 0, 0))
        ImageDraw.Draw(dot).ellipse((5, 5, 75, 75), fill=(0, 255, 0, 255))
        dot.save(folder / "dot.png")
        ff = lambda *a: run(["ffmpeg", "-v", "error", "-y", *a], cwd=folder)
        ff("-loop", "1", "-framerate", "30", "-t", "6", "-i", "shot.png", "-f", "lavfi", "-i", "sine=d=6", "-c:v", "libx264",
           "-crf", "10", "-pix_fmt", "yuv420p", "-c:a", "aac", "retouched.mp4")
        ff("-loop", "1", "-framerate", "30", "-t", "6", "-i", "mask.png", "-vf", "scale=270:480,format=gray", "-c:v", "ffv1",
           "bgmask.mkv")
        out = script("orbit.py", "dot.png", "--at", "1", "--until-at", "5", cwd=folder)
        self.assertNotIn("WARN", out)
        self.assertTrue((folder / "orbit-check.png").exists())
        ff("-i", "retouched.mp4", "-i", "bgmask.mkv", "-i", "orbit-back.mov", "-i", "orbit-front.mov", filter_flag(),
           "orbit.txt", "-map", "[v]", "-map", "0:a?", "-c:v", "libx264", "-crf", "10", "-c:a", "copy", "orbit.mp4")
        raw = subprocess.run(["ffmpeg", "-v", "error", "-i", "orbit.mp4", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"],
                             cwd=folder, capture_output=True, check=True).stdout
        f = np.frombuffer(raw, np.uint8).reshape(-1, h, w, 3).astype(int)
        self.assertEqual(len(f), 180)                                          # no frame lost or added
        green = (f[..., 1] > 140) & (f[..., 0] < 90) & (f[..., 2] < 90)
        self.assertFalse(green[:30].any() or green[150:].any())                # only in its stretch
        yy, xx = np.mgrid[:h, :w]
        inside = ((xx - 270) / 79) ** 2 + ((yy - 360) / 114) ** 2 < 1          # the face, less a soft edge
        self.assertFalse(green[:, inside & (yy < 455)].any())                  # never over the face
        area = green.sum(axis=(1, 2))
        self.assertEqual(area[90], 0)                                          # half a turn: hidden behind the head
        xs = lambda n: np.flatnonzero(green[n].any(axis=0)).mean()
        self.assertLess(xs(60), 160)                                           # out at one side, then at the other
        self.assertGreater(xs(120), 380)
        self.assertGreater(area[45], area[60])                                 # bigger when nearer
        # items of each kind; mistakes are explained
        sys.path.insert(0, str(SCRIPTS))
        try:
            import orbit
        finally:
            sys.path.remove(str(SCRIPTS))
        card = orbit.load_item(str(folder / "photo.png"), 100, None, "#FF0000")
        self.assertEqual((card.size, card.getpixel((0, 0))[3]), ((100, 100), 0))   # a photo gets rounded corners
        self.assertIsNone(orbit.plan_path((50, 0, 490, 900), w, h, 108)[0])        # a close-up: no room, it says so
        path, _ = orbit.plan_path((186, 240, 354, 467), w, h, 108, caption_top=560)
        self.assertLessEqual(path["cy"] + path["ry"] + 54, 560)                    # above the captions
        for args, said in ((["nothing.png"], "is not a file"), (["text:IA"], "needs --font"), (["dot.png"] * 7, "too many")):
            bad = subprocess.run([sys.executable, "-I", str(SCRIPTS / "orbit.py"), *args, "--at", "1", "--until-at", "5"],
                                 cwd=folder, capture_output=True, text=True, encoding="utf-8")
            self.assertNotEqual(bad.returncode, 0)
            self.assertIn(said, bad.stderr)

    def test_90b2_floating_screens_change_places_and_keep_the_face_clear(self):
        try:
            import numpy as np
            from PIL import Image, ImageDraw
        except ImportError:
            self.skipTest("needs numpy and Pillow")
        folder = self.dir / "screens"
        folder.mkdir(exist_ok=True)
        w, h = 270, 480
        for name, back, body in (("shot", (128, 128, 128), (60, 60, 160)), ("mask", (255,) * 3, (0,) * 3)):
            img = Image.new("RGB", (w, h), back)
            d = ImageDraw.Draw(img)
            d.ellipse((95, 170, 175, 280), fill=body)
            d.rounded_rectangle((50, 285, 220, 550), radius=40, fill=body)
            img.save(folder / f"{name}.png")
        for name, color in (("red", (255, 0, 0)), ("green", (0, 255, 0))):
            Image.new("RGB", (160, 100), color).save(folder / f"{name}.png")
        ff = lambda *a: run(["ffmpeg", "-v", "error", "-y", *a], cwd=folder)
        ff("-loop", "1", "-framerate", "30", "-t", "6", "-i", "shot.png", "-f", "lavfi", "-i", "sine=d=6", "-c:v", "libx264",
           "-crf", "10", "-pix_fmt", "yuv420p", "-c:a", "aac", "retouched.mp4")
        ff("-loop", "1", "-framerate", "30", "-t", "6", "-i", "mask.png", "-vf", "format=gray", "-c:v", "ffv1", "bgmask.mkv")
        (folder / "captions.json").write_text(json.dumps([{"start": 1.6, "end": 2.2, "text": "subtítulos",
                                                          "words": [[1.6, 2.2, "subtítulos"]]}]), "utf-8")
        out = script("screens.py", "red.png@0.5", "green.png@1.6", "--until-at", "4.6", cwd=folder)
        self.assertNotIn("WARN", out)
        self.assertIn("1 change(s) of place", out)
        self.assertTrue((folder / "screens-check.png").exists())
        ff("-i", "retouched.mp4", "-i", "bgmask.mkv", "-i", "screens-back.mov", "-i", "screens-front.mov", filter_flag(),
           "screens.txt", "-map", "[v]", "-map", "0:a?", "-c:v", "libx264", "-crf", "10", "-c:a", "copy", "screens.mp4")
        raw = subprocess.run(["ffmpeg", "-v", "error", "-i", "screens.mp4", "-vf", "scale=in_color_matrix=bt709", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"],
                             cwd=folder, capture_output=True, check=True).stdout
        f = np.frombuffer(raw, np.uint8).reshape(-1, h, w, 3).astype(int)
        self.assertEqual(len(f), 180)
        seen = [(f[..., c] > 150) & (f[..., 1 - c] < 90) for c in (0, 1)]              # red, green
        self.assertFalse((seen[0] | seen[1])[:15].any() or (seen[0] | seen[1])[156:].any())
        self.assertFalse((seen[0] | seen[1])[:, 190:255, 112:158].any())               # never over the eyes or the mouth
        side = lambda s, n: np.flatnonzero(s[n].any(axis=0)).mean()
        self.assertLess(side(seen[0], 80), 90)                                         # they change sides, and sizes
        self.assertGreater(side(seen[0], 132), 180)
        self.assertGreater(side(seen[1], 80), 180)
        self.assertLess(side(seen[1], 132), 90)
        self.assertGreater(seen[0][80].sum(), 1.4 * seen[0][132].sum())
        self.assertTrue(seen[0][85:130, 280:].any())                                   # in front of the chest on the way
        r, g, _ = f[80, int(np.flatnonzero(seen[0][80].any(axis=1)).mean()), int(side(seen[0], 80))]
        self.assertTrue(200 < r < 250 and 10 < g < 60, (r, g))                         # a little of the wall shows through
        out = script("screens.py", "red.png@0.5", "green.png@subtítulos", "--until-at", "4.6", "--behind", cwd=folder)
        self.assertIn("0.50, 1.60, 4.60", out)                                         # the word says when
        for args, said in ((["red.png"], "say when it comes out"), (["none.png@1"], "is not a file"),
                           (["red.png@1", "--head", "10,60,260,400"], "no room")):
            bad = subprocess.run([sys.executable, "-I", str(SCRIPTS / "screens.py"), *args, "--until-at", "4.6"],
                                 cwd=folder, capture_output=True, text=True, encoding="utf-8")
            self.assertNotEqual(bad.returncode, 0)
            self.assertIn(said, bad.stderr)

    def make_take(self, folder, name, color, seconds, snap=None, cover=None, move=(0, 0), light=1.0, rate="30000/1001"):
        """A drawn take: shelves behind a figure in `color`, a voice-like tone, a snap at `snap`, the lens covered."""
        import numpy as np
        rng = np.random.default_rng(5)
        fps = eval(rate)
        w, h = 270, 480
        room = np.full((h + 120, w + 120, 3), 170.0)
        for _ in range(140):
            x, y = int(rng.integers(0, w + 90)), int(rng.integers(0, h + 80))
            room[y:y + int(rng.integers(8, 40)), x:x + int(rng.integers(6, 24))] = rng.integers(60, 210, 3)
        room[180:560, 130:260] = color
        x0, y0 = 60 + move[0], 60 + move[1]
        shot = np.clip(room[y0:y0 + h, x0:x0 + w] * light, 0, 255).astype(np.uint8)
        t = np.arange(int(seconds * 48000)) / 48000
        sound = 0.002 * rng.standard_normal(len(t))
        for s0 in np.arange(0.3, seconds - 0.4, 0.5):
            if snap is None or abs(s0 + 0.15 - snap) > 0.5:
                on = (t > s0) & (t < s0 + 0.3)
                sound[on] += 0.3 * np.sin(2 * np.pi * 210 * t[on]) * np.sin(np.pi * (t[on] - s0) / 0.3)
        if snap is not None:
            k = int(snap * 48000)
            sound[k:k + 2400] += 0.6 * np.exp(-np.arange(2400) / 280) * rng.standard_normal(2400)
        (folder / f"{name}.pcm").write_bytes((np.clip(sound, -1, 1) * 32000).astype("<i2").tobytes())
        frames = b"".join((shot // 20 if cover and cover[0] <= n / fps < cover[1] else shot).tobytes()
                          for n in range(round(seconds * fps)))
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{w}x{h}", "-r", rate, "-i",
                        "-", "-f", "s16le", "-ar", "48000", "-ac", "1", "-i", f"{name}.pcm", "-c:v", "libx264", "-crf", "8",
                        "-pix_fmt", "yuv420p", "-c:a", "pcm_s16le", f"{name}.mov"], input=frames, cwd=folder, check=True)

    def gray_frames(self, path, w=270, h=480):
        import numpy as np
        raw = subprocess.run(["ffmpeg", "-v", "error", "-i", str(path), "-f", "rawvideo", "-pix_fmt", "rgb24", "-"],
                             capture_output=True, check=True).stdout
        return np.frombuffer(raw, np.uint8).reshape(-1, h, w, 3).astype(int)

    def test_90c_the_look_changes_on_the_snap(self):
        try:
            import numpy as np
        except ImportError:
            self.skipTest("needs numpy")
        folder = self.dir / "snapchange"
        folder.mkdir(exist_ok=True)
        fps = 30000 / 1001
        self.make_take(folder, "one", (200, 40, 40), 3.0, snap=2.2)
        self.make_take(folder, "two", (40, 200, 40), 3.0, snap=0.95)
        self.make_take(folder, "mid", (40, 40, 200), 4.0, snap=0.95)
        (folder / "cuts.json").write_text(json.dumps({"remove": [[0.1, 0.2, "um"]], "protect": [[2.5, 2.6, "mine"]]}), "utf-8")
        script("snapchange.py", "find", "one.mov", "two.mov", cwd=folder)
        takes = json.loads((folder / "snaps.json").read_text("utf-8"))["takes"]
        self.assertAlmostEqual(takes[0]["to_frame"], int(2.2 * fps), delta=1)          # the snap, not the voice
        self.assertAlmostEqual(takes[1]["from_frame"], int(0.95 * fps), delta=1)
        self.assertTrue((folder / "snap-check.png").exists())
        out = script("snapchange.py", "build", cwd=folder)
        f = self.gray_frames(folder / "snapped.mov")
        change = takes[0]["to_frame"]
        self.assertEqual(len(f), change + round(3.0 * fps) - takes[1]["from_frame"])
        body = f[:, 300:400, 90:180].mean(axis=(1, 2))
        self.assertGreater(body[change - 1][0], body[change - 1][1] + 80)                # one look up to the frame before,
        self.assertGreater(body[change][1], body[change][0] + 80)                        # the next one from the very next frame
        self.assertLess(np.abs(f[change, :, :60] - f[change - 1, :, :60]).mean(), 2)     # and the room doesn't move
        cuts = json.loads((folder / "cuts.json").read_text("utf-8"))
        self.assertEqual(len(cuts["protect"]), 2)                                        # added to what was there
        self.assertEqual(cuts["remove"], [[0.1, 0.2, "um"]])
        a, b, _ = cuts["protect"][1]
        self.assertTrue(a < change / fps < b)
        run(["ffmpeg", "-v", "error", "-y", "-i", "snapped.mov", "snapped.wav"], cwd=folder)
        self.assertAlmostEqual(probe_audio(folder / "snapped.wav")[2], len(f) / fps, delta=0.05)
        # three takes with times by hand; the middle one is used between its two
        script("snapchange.py", "find", "one.mov", "mid.mov", "two.mov", "--at", "2.2", "0.95", "3.0", "0.95", cwd=folder)
        script("snapchange.py", "build", "--out", "three.mov", "--cuts", "c3.json", cwd=folder)
        self.assertEqual(len(json.loads((folder / "c3.json").read_text("utf-8"))["protect"]), 2)
        f3 = self.gray_frames(folder / "three.mov")
        self.assertGreater(f3[change + 20, 300:400, 90:180, 2].mean(), 150)
        # the lens covered: the cut is inside the dark, so the change is never seen
        self.make_take(folder, "c1", (200, 40, 40), 3.0, cover=(2.0, 3.0))
        self.make_take(folder, "c2", (40, 200, 40), 3.0, cover=(0.0, 0.8))
        script("snapchange.py", "find", "c1.mov", "c2.mov", "--by", "cover", cwd=folder)
        script("snapchange.py", "build", "--out", "covered.mov", "--cuts", "c4.json", cwd=folder)
        covered = self.gray_frames(folder / "covered.mov")
        n = json.loads((folder / "snaps.json").read_text("utf-8"))["takes"][0]["to_frame"]
        self.assertLess(covered[n - 1:n + 1].mean() if n else 0, 90)
        # a take without a snap is said, not guessed
        self.make_take(folder, "none", (200, 40, 40), 3.0)
        bad = subprocess.run([sys.executable, "-I", str(SCRIPTS / "snapchange.py"), "find", "none.mov", "two.mov"], cwd=folder,
                             capture_output=True, text=True, encoding="utf-8")
        self.assertIn("no clear snap", bad.stderr)
        try:
            import cv2  # noqa: F401
        except ImportError:
            self.assertIn("no OpenCV", out)
            return
        # a camera that moved and a darker room: lined up and evened out
        self.make_take(folder, "moved", (40, 200, 40), 3.0, snap=0.95, move=(7, -5), light=0.92)
        script("snapchange.py", "find", "one.mov", "moved.mov", cwd=folder)
        out = script("snapchange.py", "build", "--out", "lined.mov", "--cuts", "c5.json", cwd=folder)
        self.assertIn("lined up", out)
        self.assertIn("evened out", out)
        f = self.gray_frames(folder / "lined.mov")
        self.assertLess(np.abs(f[change, :, :60] - f[change - 1, :, :60]).mean(), 7)
        script("snapchange.py", "build", "--out", "plain.mov", "--cuts", "c6.json", "--no-align", "--no-light", cwd=folder)
        p = self.gray_frames(folder / "plain.mov")
        self.assertGreater(np.abs(p[change, :, :60] - p[change - 1, :, :60]).mean(), 14)  # what it would look like without
        # moved too far: it says to film again and leaves the picture alone
        self.make_take(folder, "far", (40, 200, 40), 3.0, snap=0.95, move=(50, 0))
        script("snapchange.py", "find", "one.mov", "far.mov", cwd=folder)
        self.assertIn("moved too much", script("snapchange.py", "build", "--out", "far-out.mov", "--cuts", "c7.json", cwd=folder))

    def test_90d_the_result_first_then_a_rewind(self):
        try:
            import numpy as np
        except ImportError:
            self.skipTest("needs numpy")
        folder = self.dir / "rewind"
        folder.mkdir(exist_ok=True)
        fps, total, w, h = 30000 / 1001, 240, 270, 480
        frames = b"".join(np.full((h, w, 3), 20 + n * 200 // total, np.uint8).tobytes() for n in range(total))   # brighter with time
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{w}x{h}", "-r", "30000/1001",
                        "-i", "-", "-f", "lavfi", "-i", f"sine=f=400:d={total / fps}", "-c:v", "libx264", "-crf", "4", "-pix_fmt",
                        "yuv420p", "-c:a", "pcm_s16le", "clean.mov"], input=frames, cwd=folder, check=True)
        run(["ffmpeg", "-v", "error", "-y", "-i", "clean.mov", "voice.wav"], cwd=folder)
        (folder / "cut.json").write_text(json.dumps({"language": "es", "segments": [{"id": 0, "start": 0.5, "end": 1.0, "words": [
            {"word": " hola", "start": 0.5, "end": 1.0}]}]}), "utf-8")
        for look in ("clean", "tape"):
            (folder / "rewind.json").unlink(missing_ok=True)
            script("rewind.py", "clean.mov", "--result", "6", "--voice", "voice.wav", "--transcript", "cut.json", "--look", look,
                   cwd=folder)
            f = self.gray_frames(folder / "clean-rw.mov")
            held, back = 30, 27
            self.assertEqual(len(f), total + held + back, look)                          # not one frame more or less
            level = f.mean(axis=(1, 2, 3))
            original = self.gray_frames(folder / "clean.mov").mean(axis=(1, 2, 3))
            self.assertAlmostEqual(level[0], original[180], delta=1.5)                  # opens on the result
            self.assertLess(np.abs(level[held + back:] - original).max(), 1.5)           # then the whole video from its first frame
        self.assertGreater(np.abs(f[held + 5] - f[held + 5].mean()).max(), 40)           # the tape look is there,
        script("rewind.py", "clean.mov", "--result", "6", "--look", "clean", "--out", "plain.mov", cwd=folder)
        level = self.gray_frames(folder / "plain.mov").mean(axis=(1, 2, 3))[held:held + back]
        self.assertTrue((np.diff(level) < 0.5).all())                                    # the plain one only goes backwards,
        self.assertGreater(level[0] - level[-1], 140)                                    # over the whole video,
        self.assertGreater(abs(level[14] - level[13]), 1.5 * abs(level[1] - level[0]))   # and slower at its ends
        shift = json.loads((folder / "rewind.json").read_text("utf-8"))["shift"]
        self.assertAlmostEqual(shift, (held + back) / fps, places=3)
        said = json.loads((folder / "cut-rw.json").read_text("utf-8"))
        self.assertAlmostEqual(said["segments"][0]["words"][0]["start"], 0.5 + shift, places=2)
        self.assertEqual(said["segments"][0]["id"], 0)
        self.assertAlmostEqual(probe_audio(folder / "voice-rw.wav")[2], total / fps + shift, delta=0.03)
        for args, message in ((["--result", "0.2"], "too close to the start"), (["--result", "60"], "after the video ends"),
                              (["--result", "6", "--voice", "short.wav"], "same cut")):
            run(["ffmpeg", "-v", "error", "-y", "-i", "voice.wav", "-t", "2", "short.wav"], cwd=folder)
            bad = subprocess.run([sys.executable, "-I", str(SCRIPTS / "rewind.py"), "clean.mov", "--out", "bad.mov", *args],
                                 cwd=folder, capture_output=True, text=True, encoding="utf-8")
            self.assertNotEqual(bad.returncode, 0)
            self.assertIn(message, bad.stderr)

    def test_90e_freeze_and_pop_out(self):
        try:
            import numpy as np
            from PIL import Image, ImageDraw
        except ImportError:
            self.skipTest("needs numpy and Pillow")
        font = next((p for p in ("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", "C:/Windows/Fonts/arialbd.ttf",
                                 "/System/Library/Fonts/Supplemental/Arial Bold.ttf") if Path(p).exists()), None)
        if not font:
            self.skipTest("no bold font found")
        folder = self.dir / "freeze"
        folder.mkdir(exist_ok=True)
        w, h, fps = 270, 480, 30000 / 1001
        for name, back, body in (("shot", (120, 170, 120), (60, 60, 160)), ("mask", (255,) * 3, (0,) * 3)):
            img = Image.new("RGB", (w, h), back)
            d = ImageDraw.Draw(img)
            d.ellipse((92, 120, 178, 240), fill=body)
            d.rounded_rectangle((45, 252, 225, 560), radius=42, fill=body)
            d.rectangle((118, 220, 152, 265), fill=body)
            img.save(folder / f"{name}.png")
        ff = lambda *a: run(["ffmpeg", "-v", "error", "-y", *a], cwd=folder)
        ff("-loop", "1", "-framerate", "30000/1001", "-t", "4", "-i", "shot.png", "-f", "lavfi", "-i", "sine=d=4", "-vf",
           "scale=out_color_matrix=bt709:out_range=tv,format=yuv420p", "-c:v", "libx264", "-crf", "6", "-c:a", "pcm_s16le", "in.mov")
        ff("-loop", "1", "-framerate", "30000/1001", "-t", "4", "-i", "mask.png", "-vf", "format=gray", "-c:v", "ffv1", "bgmask.mkv")
        ff("-i", "in.mov", "voice.wav")
        words = [["soy", 1.0, 1.3], ["Sofía", 1.3, 1.9], ["y", 2.4, 2.5]]
        (folder / "cut.json").write_text(json.dumps({"segments": [{"start": 1.0, "end": 2.5, "words": [
            {"word": x, "start": s, "end": e} for x, s, e in words]}]}), "utf-8")
        (folder / "captions.json").write_text(json.dumps([{"start": 1.0, "end": 2.5, "text": "soy Sofía y",
                                                           "words": [[s, e, x] for x, s, e in words]}]), "utf-8")
        args = ["in.mov", "--say", "soy sofia", "--title", "SOFÍA", "--line", "24,90 €", "--font", font, "--hold", "1.2",
                "--accent-color", "#FF0000", "--voice", "voice.wav", "--transcript", "cut.json", "--out", "freeze.mov"]
        script("freeze.py", *args, "--check", cwd=folder)
        self.assertTrue((folder / "freeze-check.png").exists())
        self.assertFalse((folder / "freeze.mov").exists())
        script("freeze.py", *args, cwd=folder)
        info = json.loads((folder / "freeze.json").read_text("utf-8"))
        cut, added = round(info["at"] * fps), round(1.2 * fps)
        self.assertTrue(1.9 < info["at"] < 2.4)                                        # after the phrase, before the next word
        before, f = self.gray_frames(folder / "in.mov"), self.gray_frames(folder / "freeze.mov")
        self.assertEqual(len(f), len(before) + added)
        self.assertLess(np.abs(f[:cut] - before[:cut]).mean(), 1.5)                     # untouched before and after
        self.assertLess(np.abs(f[cut + added:] - before[cut:]).mean(), 1.5)
        held = f[cut + added // 2]
        self.assertLess(held[20:60, 10:60].mean(), 0.75 * before[0][20:60, 10:60].mean())    # the room went dark,
        self.assertLess(np.abs(held[190:200, 125:145] - before[0][190:200, 125:145]).mean(), 8)   # the person didn't,
        self.assertGreater((held[100:235] > 235).all(axis=2).sum(), 100)                # they have a white outline,
        red = (held[..., 0] > 200) & (held[..., 1] < 70) & (held[..., 2] < 70)
        self.assertGreater(red.sum(), 300)                                             # and the label is there,
        self.assertFalse(red[:235].any())                                              # below the face
        said = json.loads((folder / "cut-fz.json").read_text("utf-8"))["segments"][0]
        self.assertEqual([x["start"] for x in said["words"][:2]], [1.0, 1.3])
        self.assertAlmostEqual(said["words"][2]["start"], 2.4 + info["shift"], places=2)
        self.assertEqual(said["start"], 1.0)
        self.assertAlmostEqual(said["end"], 2.5 + info["shift"], places=2)
        self.assertAlmostEqual(probe_audio(folder / "voice-fz.wav")[2], 4 + info["shift"], delta=0.05)
        bad = subprocess.run([sys.executable, "-I", str(SCRIPTS / "freeze.py"), "in.mov", "--at", "3.99", "--title", "X", "--font", font],
                             cwd=folder, capture_output=True, text=True, encoding="utf-8")
        self.assertIn("too close to its end", bad.stderr)
        # a face that fills the picture: the label goes over the head
        for name, back, body in (("near", (120, 170, 120), (60, 60, 160)), ("nearcut", (0,) * 4, (60, 60, 160, 255))):
            img = Image.new("RGBA" if len(back) == 4 else "RGB", (w, h), back)
            d = ImageDraw.Draw(img)
            d.ellipse((40, 170, 230, 430), fill=body)
            d.rectangle((0, 420, w, h), fill=body)
            img.save(folder / f"{name}.png")
        ff("-loop", "1", "-framerate", "30", "-t", "2", "-i", "near.png", "-vf", "format=yuv420p", "near.mp4")
        script("freeze.py", "near.mp4", "--at", "1", "--cutout", "nearcut.png", "--title", "SOFÍA", "--line", "24,90 €", "--font", font,
               "--accent-color", "#FF0000", "--hold", "1.2", "--sound", "none", "--out", "near-fz.mp4", cwd=folder)
        held = self.gray_frames(folder / "near-fz.mp4")[31 + 20]
        red = (held[..., 0] > 200) & (held[..., 1] < 70) & (held[..., 2] < 70)
        self.assertGreater(red.sum(), 300)
        self.assertFalse(red[165:].any())
        self.assertFalse((held[:45] > 235).all(axis=2).any())                           # below Instagram's own buttons

    def test_90f_clones_in_one_shot(self):
        try:
            import cv2  # noqa: F401
            import numpy as np
        except ImportError:
            self.skipTest("needs numpy and OpenCV")
        folder = self.dir / "clones"
        folder.mkdir(exist_ok=True)
        w, h, fps, secs = 270, 480, 30, 7

        def take(name, color, middle, says, half=45, move=0):
            rng = np.random.default_rng(5)
            room = np.full((h, w + 20, 3), 170, np.uint8)
            for _ in range(140):
                x, y = int(rng.integers(0, w)), int(rng.integers(0, h - 40))
                room[y:y + int(rng.integers(8, 40)), x:x + int(rng.integers(6, 24))] = rng.integers(60, 210, 3)
            room = room[:, 10 + move:10 + move + w]
            frames = []
            for n in range(secs * fps):
                shot, sway = room.copy(), int(6 * np.sin(n / 9))
                shot[190 + sway // 2:, middle - half + sway:middle + half + sway] = color
                shot[230 + sway:240 + sway, middle - 10 + sway:middle + 10 + sway] = 255 - np.array(color)
                frames.append(shot.tobytes())
            t = np.arange(secs * 48000) / 48000
            sound = 0.001 * rng.standard_normal(len(t))
            for a, b in says:
                sound[(t > a) & (t < b)] += 0.3 * np.sin(2 * np.pi * 220 * t[(t > a) & (t < b)])
            (folder / f"{name}.pcm").write_bytes((sound * 32000).astype("<i2").tobytes())
            subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{w}x{h}", "-r", "30", "-i", "-",
                            "-f", "s16le", "-ar", "48000", "-ac", "1", "-i", f"{name}.pcm", "-c:v", "libx264", "-preset", "veryfast",
                            "-crf", "8", "-pix_fmt", "yuv420p", "-c:a", "pcm_s16le", f"{name}.mov"], input=b"".join(frames), cwd=folder,
                           check=True)

        take("l", (200, 40, 40), 65, [(0.6, 1.8), (3.6, 4.6)])
        take("r", (40, 40, 200), 205, [(2.3, 3.9), (5.1, 6.0)])                         # answers a little too soon
        out = script("clones.py", "r.mov", "l.mov", cwd=folder)                         # given the wrong way round
        self.assertIn("From left to right: l.mov, r.mov", out)
        self.assertNotIn("WARN", out)                                                  # shifted until nobody talks over the other
        f = self.gray_frames(folder / "clones.mov")
        self.assertGreater(len(f), 5 * fps)
        red, blue = (f[..., 0] > 160) & (f[..., 2] < 90), (f[..., 2] > 160) & (f[..., 0] < 90)
        self.assertGreater(red[:, 260:, :110].mean(axis=(1, 2)).min(), 0.6)            # both whole, in every frame,
        self.assertGreater(blue[:, 260:, 160:].mean(axis=(1, 2)).min(), 0.6)
        alone = self.gray_frames(folder / "l.mov")
        self.assertLess(np.abs(f[10, :150] - alone[10, :150]).mean(), 3)               # in a room without a join
        # one recording, a stretch for each; three clones are ordered too
        run(["ffmpeg", "-v", "error", "-y", "-i", "l.mov", "-i", "r.mov", "-filter_complex", "[0:v][0:a][1:v][1:a]concat=n=2:v=1:a=1[v][a]",
             "-map", "[v]", "-map", "[a]", "-c:v", "libx264", "-crf", "8", "-c:a", "pcm_s16le", "day.mov"], cwd=folder)
        out = script("clones.py", "day.mov@0-7", "day.mov@7-14", "--check", cwd=folder)
        self.assertIn("clones-check.png", out)
        self.assertTrue((folder / "clones-check.png").exists())
        # people who touch are said, and so is a take in which nobody moves
        take("wide", (40, 40, 200), 150, [(2.3, 3.4)], half=70)
        self.assertIn("touch or cross", script("clones.py", "l.mov", "wide.mov", "--check", cwd=folder))
        run(["ffmpeg", "-v", "error", "-y", "-loop", "1", "-framerate", "30", "-t", "7", "-i", "clones-check.png", "-vf", f"scale={w}:{h}",
             "-pix_fmt", "yuv420p", "still.mov"], cwd=folder)
        bad = subprocess.run([sys.executable, "-I", str(SCRIPTS / "clones.py"), "l.mov", "still.mov"], cwd=folder, capture_output=True,
                             text=True, encoding="utf-8")
        self.assertIn("nobody moves", bad.stderr)

    def test_60_cutout_keeps_ready_made_cutouts(self):
        from PIL import Image, ImageDraw
        folder = self.dir / "cutout"
        folder.mkdir(exist_ok=True)
        ready = Image.new("RGBA", (200, 300), (0, 0, 0, 0))
        ImageDraw.Draw(ready).rectangle((60, 40, 140, 260), fill=(200, 30, 60, 255))
        ready.save(folder / "ready.png")
        Image.new("RGB", (200, 300), (250, 250, 250)).save(folder / "photo.png")
        cli = lambda *a: run([sys.executable, "-I", SCRIPTS / "cover" / "cutout.py", *a], cwd=folder)
        out = cli("ready.png", "ready-out.png", "--check", "ready-check.png", "--pad", "10")
        self.assertIn("already a cutout", out)
        done = Image.open(folder / "ready-out.png")
        self.assertEqual(done.size, (81 + 20, 221 + 20))                # trimmed to the product, plus the padding
        self.assertEqual(done.getpixel((50, 50))[:3], (200, 30, 60))    # the colours are untouched
        self.assertTrue((folder / "ready-check.png").exists())
        sys.path.insert(0, str(SCRIPTS / "cover"))
        import cutout
        self.assertFalse(cutout.already_cut_out(Image.open(folder / "photo.png")))
        self.assertFalse(cutout.already_cut_out(Image.new("RGBA", (50, 50), (1, 2, 3, 255))))  # alpha channel, all solid

    def test_33_docs_point_to_files_that_exist(self):
        text = (ROOT / "SKILL.md").read_text("utf-8")
        for ref in set(re.findall(r"references/[\w-]+\.md", text)):
            self.assertTrue((ROOT / ref).exists(), ref)
        docs = text + "".join(p.read_text("utf-8") for p in (ROOT / "references").glob("*.md"))
        for path in set(re.findall(r"<skill>/(scripts/[\w/.-]+\.\w+|[\w-]+\.md)", docs)):
            if path != "my-setup.md":
                self.assertTrue((ROOT / path).exists(), path)

    def test_33b_the_two_skills_fit_together(self):
        text = (PHOTO / "SKILL.md").read_text("utf-8")
        docs = text + "".join(p.read_text("utf-8") for p in (PHOTO / "references").glob("*.md"))
        for home, name in ((PHOTO, "skill"), (ROOT, "editor")):                         # every file a guide names is where it says
            found = set(re.findall(rf"<{name}>/((?:scripts|references)/[\w/.-]+\.\w+|[\w-]+\.md)", docs))
            self.assertTrue(found)
            for path in found:
                self.assertTrue((home / path).is_file(), f"<{name}>/{path}")
        for path in set(re.findall(r"(?<![>/])\b((?:scripts|references)/[\w/.-]+\.\w+)", docs)):
            self.assertTrue((PHOTO / path).is_file(), f"{path}: write <editor>/ when it belongs to video-editor")
        for ref in (PHOTO / "references").glob("*.md"):
            self.assertIn(f"references/{ref.name}", text)
        # each one sends the user to the other for what it doesn't do
        self.assertIn("video-editor skill", text.split("---")[1])
        editor = (ROOT / "SKILL.md").read_text("utf-8")
        self.assertIn("photo-reels", editor.split("---")[1])
        self.assertIn("photo-reels", editor.split("### Build order", 1)[0].split("## How this skill", 1)[1])
        tree = (REPO / "docs" / "architecture.md").read_text("utf-8")
        for f in PHOTO.rglob("*"):
            if f.is_file() and "__pycache__" not in f.parts:
                self.assertIn(f.name, tree)
        # alone, it says what is missing instead of failing halfway
        alone = self.dir / "alone" / "photo-reels"
        shutil.copytree(PHOTO, alone, ignore=shutil.ignore_patterns("__pycache__"))
        done = subprocess.run([sys.executable, "-I", str(alone / "scripts" / "stickerreel.py"), "build", "x.json"], capture_output=True, text=True)
        self.assertNotEqual(done.returncode, 0)
        self.assertIn("video-editor skill isn't next to", done.stderr)

    def test_34_batch_guide_is_linked_and_keeps_shared_files_safe(self):
        skill = (ROOT / "SKILL.md").read_text("utf-8")
        batch = (ROOT / "references" / "batch.md").read_text("utf-8")
        self.assertIn("references/batch.md", skill)
        self.assertIn("references/batch.md", (REPO / "README.md").read_text("utf-8") + skill)
        for rule in ("Two videos at a time at most", "One project folder per video",
                     "Agents never write shared files", "A failed video stops alone"):
            self.assertIn(rule, batch)
        self.assertIn("nothing here changes it", batch)          # one video at a time is unchanged

    def test_35_batch_is_offered_once_not_forced(self):
        skill = (ROOT / "SKILL.md").read_text("utf-8")
        self.assertIn("**Offer a batch once, at the start.**", skill)
        self.assertIn("don't ask again in this session", skill)
        self.assertIn("If it's only this one", skill)

    def test_36_local_generation_verdict_from_gpu_memory(self):
        sys.path.insert(0, str(SCRIPTS))
        try:
            import detect_setup
        finally:
            sys.path.remove(str(SCRIPTS))
        card = lambda gb, kind="nvidia": [{"name": "Test GPU", "vram_gb": gb, "kind": kind}]
        self.assertEqual(detect_setup.local_generation([])[0], "no")          # no usable GPU: never offered
        self.assertEqual(detect_setup.local_generation(card(6))[0], "no")
        self.assertEqual(detect_setup.local_generation(card(12))[0], "limited")
        self.assertEqual(detect_setup.local_generation(card(24))[0], "yes")
        self.assertEqual(detect_setup.local_generation(card(8) + card(24))[0], "yes")   # the best card counts
        self.assertEqual(detect_setup.local_generation(card(15.9))[0], "yes")  # a "16 GB" card reports 15.9 GB
        # the encoder speed test: a hardware encoder's first run also starts its driver, so a warm second run is used,
        # and a speed is never the thousands of fps that a near-zero difference gave
        timings = iter([2.0, 0.3, 1.3])                    # 1 frame cold, 1 frame warm, 49 frames
        real_run, real_time = detect_setup.run, detect_setup.time.time
        clock = [0.0]

        def fake_run(cmd, timeout=120):
            clock[0] += next(timings)
            open(cmd[-1], "wb").write(b"x")
            return 0, ""
        detect_setup.run, detect_setup.time.time = fake_run, lambda: clock[0]
        try:
            ok, fps, _ = detect_setup.test_encoder(["-c:v", "h264_nvenc"], False, str(self.dir))
        finally:
            detect_setup.run, detect_setup.time.time = real_run, real_time
        self.assertTrue(ok)
        self.assertEqual(fps, 48.0)                        # 48 frames in 1.3 - 0.3 s, not 48 / (1.3 - 2.0)
        out = subprocess.run([sys.executable, "-I", str(SCRIPTS / "detect_setup.py"), "--json"],
                             capture_output=True, text=True, encoding="utf-8").stdout
        report = json.loads(out)
        self.assertIsInstance(report["gpu_memory"], list)
        self.assertIn(report["local_generation"]["verdict"], ("no", "limited", "yes"))
        self.assertIn("GPU memory", (ROOT / "setup-template.md").read_text("utf-8"))

    def test_36b_whisper_finds_the_pip_cuda_libraries(self):
        # an RTX 5060 Ti on Windows: CTranslate2 saw the card, the check said yes, and the first GPU transcription
        # failed for cublas64_12.dll, because Windows doesn't search the folders pip puts NVIDIA's libraries in
        out = subprocess.run([sys.executable, "-I", str(SCRIPTS / "gpulibs.py")], capture_output=True, text=True).stdout
        self.assertRegex(out, r"^devices \d+ libraries (ok|missing: .+)$")   # the line detect_setup.py reads
        nv = self.dir / "fake-site" / "nvidia"
        for pkg in ("cublas", "cudnn"):
            (nv / pkg / ("bin" if sys.platform == "win32" else "lib")).mkdir(parents=True, exist_ok=True)
        code = ("import sys; sys.path[:0] = [sys.argv[1], sys.argv[2]]; import gpulibs, os; "
                "print(len(gpulibs._pip_folders())); missing = gpulibs.prepare(); "
                "print(all(f in os.environ['PATH'] for f in gpulibs._pip_folders()) if sys.platform == 'win32' else True); "
                "print(gpulibs.cuda_ready() if missing else 'loaded')")
        lines = subprocess.run([sys.executable, "-I", "-c", code, str(SCRIPTS), str(nv.parent)], capture_output=True,
                               text=True).stdout.split()
        self.assertEqual(lines[0], "2")                     # both packages' folders found
        self.assertEqual(lines[1], "True")                  # and on PATH, where cuDNN looks for its parts
        self.assertIn(lines[2], ("False", "loaded"))        # libraries that don't load: never "ready"
        transcribe = (SCRIPTS / "transcribe.py").read_text("utf-8")
        self.assertLess(transcribe.index("gpulibs.prepare()"), transcribe.index("from faster_whisper import"))
        self.assertIn("starting again on the CPU", transcribe)   # auto mode never stops on a GPU failure
        self.assertIn("gpulibs.cuda_ready()", (SCRIPTS / "asr.py").read_text("utf-8"))
        self.assertIn("gpulibs.py", (SCRIPTS / "detect_setup.py").read_text("utf-8"))
        self.assertIn('nvidia-cudnn-cu12==9.*', (ROOT / "references" / "setup.md").read_text("utf-8"))

    def test_37_clip_generator_question_names_the_options(self):
        script = (ROOT / "references" / "script.md").read_text("utf-8")
        for option in ("Google Flow", "Another online generator", "ComfyUI"):
            self.assertIn(option, script)
        self.assertIn("on `no`, don't offer it", script)       # ComfyUI only where the GPU can run it

    def test_37b_comfyui_clips_are_optional_and_set_up_once(self):
        import threading
        from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
        folder = self.dir / "comfy"
        folder.mkdir(exist_ok=True)
        run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "testsrc2=s=160x96:r=16:d=1", "-c:v", "libx264",
             "-pix_fmt", "yuv420p", "fake.mp4"], cwd=folder)
        clip = (folder / "fake.mp4").read_bytes()
        queued = []

        class FakeComfy(BaseHTTPRequestHandler):                        # answers like ComfyUI's HTTP API
            def log_message(self, *a):
                pass

            def send(self, body, kind="application/json"):
                data = body if isinstance(body, bytes) else json.dumps(body).encode()
                self.send_response(200)
                self.send_header("Content-Type", kind)
                self.send_header("Content-Length", str(len(data)))
                self.end_headers()
                self.wfile.write(data)

            def do_GET(self):
                if self.path == "/system_stats":
                    self.send({"system": {"comfyui_version": "0.3.99"},
                               "devices": [{"name": "Test GPU", "vram_total": 12 * 1024 ** 3}]})
                elif self.path.startswith("/history/"):
                    pid = self.path.rsplit("/", 1)[1]
                    self.send({pid: {"status": {"status_str": "success", "completed": True},
                                     "outputs": {"9": {"images": [{"filename": f"out_{pid}.mp4", "subfolder": "video",
                                                                   "type": "output"}]}}}})
                elif self.path.startswith("/view?"):
                    self.send(clip, "video/mp4")
                else:
                    self.send_error(404)

            def do_POST(self):
                body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
                queued.append(body["prompt"])
                self.send({"prompt_id": f"p{len(queued)}", "number": len(queued), "node_errors": {}})

        server = ThreadingHTTPServer(("127.0.0.1", 0), FakeComfy)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        url = f"http://127.0.0.1:{server.server_address[1]}"
        try:
            # a Wan-style image-to-video graph: the prompt reaches the sampler through another node
            wf = {"6": {"class_type": "CLIPTextEncode", "inputs": {"text": "placeholder", "clip": ["38", 0]}},
                  "7": {"class_type": "CLIPTextEncode", "inputs": {"text": "blurry, text", "clip": ["38", 0]}},
                  "50": {"class_type": "WanImageToVideo", "inputs": {"positive": ["6", 0], "negative": ["7", 0],
                                                                     "width": 832, "height": 480, "length": 81}},
                  "3": {"class_type": "KSampler", "inputs": {"seed": 1, "positive": ["50", 0], "negative": ["50", 1]}},
                  "9": {"class_type": "SaveVideo", "inputs": {"video": ["8", 0], "filename_prefix": "video/x"}}}
            (folder / "wf-api.json").write_text(json.dumps(wf), "utf-8")
            (folder / "wf-ui.json").write_text(json.dumps({"nodes": [], "links": []}), "utf-8")
            cfg = ["--config", folder / "settings" / "comfyui.json"]
            not_set = subprocess.run([sys.executable, "-I", str(SCRIPTS / "comfyclip.py"), *map(str, cfg), "make", "a",
                                      "b"], cwd=folder, capture_output=True, text=True)
            self.assertNotEqual(not_set.returncode, 0)
            self.assertIn("isn't set up", not_set.stdout)                   # optional: nothing happens until set up
            ui = subprocess.run([sys.executable, "-I", str(SCRIPTS / "comfyclip.py"), *map(str, cfg), "setup",
                                 "--workflow", "wf-ui.json"], cwd=folder, capture_output=True, text=True)
            self.assertIn("Export (API)", ui.stdout)                         # the editable format is explained
            out = script("comfyclip.py", *cfg, "setup", "--workflow", "wf-api.json", "--url", url, cwd=folder)
            self.assertIn("Prompt goes in node 6", out)                     # the positive one, not the negative
            self.assertIn("ComfyUI 0.3.99 is running", out)
            saved = json.loads((folder / "settings" / "comfyui.json").read_text("utf-8"))
            self.assertEqual((saved["prompt_node"], saved["url"]), ("6", url))
            self.assertTrue(Path(saved["workflow"]).exists())

            out = script("comfyclip.py", *cfg, "make", "red-de-luz", "glowing threads, 16:9, no text", "--versions", "2",
                         "--seed", "10", "--size", "480x272", cwd=folder)
            self.assertTrue((folder / "clips" / "red-de-luz-v1.mp4").exists())
            self.assertTrue((folder / "clips" / "red-de-luz-v2.mp4").exists())
            # a local model reads "no text, no people" as words to show: the shape and the "no ..." parts are dropped
            self.assertEqual([q["6"]["inputs"]["text"] for q in queued], ["glowing threads"] * 2)
            self.assertIn("without the shape", out)
            self.assertEqual([q["7"]["inputs"]["text"] for q in queued], ["blurry, text"] * 2)    # negative untouched
            self.assertEqual([q["3"]["inputs"]["seed"] for q in queued], [10, 11])           # each version differs
            self.assertEqual((queued[0]["50"]["inputs"]["width"], queued[0]["50"]["inputs"]["height"]), (480, 272))
            self.assertIn("keep the best one", out)

            (folder / "script.md").write_text("# T\n\n[CLIP] red-de-luz-v1: already made\nHola.\n\n"
                                              "[CLIP] ciudad: a city of servers, 16:9, no text, no people\nAdiós.\n",
                                              "utf-8")
            out = script("comfyclip.py", *cfg, "make", "--script", "script.md", cwd=folder)
            self.assertIn("red-de-luz-v1: already in clips, skipped", out)    # never made twice or overwritten
            self.assertTrue((folder / "clips" / "ciudad.mp4").exists())
            self.assertEqual(queued[-1]["6"]["inputs"]["text"], "a city of servers")
            self.assertEqual(len(queued), 3)
            out = script("comfyclip.py", *cfg, "make", "ciudad", "again", cwd=folder)
            self.assertTrue((folder / "clips" / "ciudad-2.mp4").exists())       # a new name, the old file kept
        finally:
            server.shutdown()
        down = subprocess.run([sys.executable, "-I", str(SCRIPTS / "comfyclip.py"), "check", "--url", url],
                              capture_output=True, text=True)
        self.assertNotEqual(down.returncode, 0)
        self.assertIn("not answering", down.stdout)                          # a plain message, not a traceback
        script_md = (ROOT / "references" / "script.md").read_text("utf-8")
        self.assertIn("scripts/comfyclip.py", script_md)
        self.assertIn("**Prompts for ComfyUI** name one concrete thing", script_md)
        self.assertIn("ComfyUI:", (ROOT / "setup-template.md").read_text("utf-8"))
        sys.path.insert(0, str(SCRIPTS))
        try:
            import comfyclip
        finally:
            sys.path.remove(str(SCRIPTS))
        for given, sent in (("slow drift over glowing threads, cinematic, 9:16, no text, no people",
                             "slow drift over glowing threads, cinematic"),
                            ("a city without people, at night", "a city without people, at night"),  # "without" inside
                            ("night city, Without text", "night city"),
                            ("no text, no people", "no text, no people"),          # nothing left: sent as it is
                            ("snow on pine trees, nothing else", "snow on pine trees, nothing else")):
            self.assertEqual(comfyclip.local_prompt(given), sent, given)

    def test_38_recent_hashtag_list_is_reused(self):
        skill = (ROOT / "SKILL.md").read_text("utf-8")
        posting = (ROOT / "references" / "posting.md").read_text("utf-8")
        self.assertIn("**Reuse a recent list**", skill)
        self.assertIn("7 days ago or less", skill)
        self.assertIn("look them up", skill)                    # an old list or a new topic still searches
        self.assertIn("references/posting.md", skill)
        self.assertIn("**Reuse a recent list:**", posting)       # the full rule is where it is read before choosing hashtags
        self.assertIn("7 days ago or less", posting)
        self.assertIn("In a batch, search once", posting)

    def test_39_spanish_readme_is_linked_both_ways(self):
        en = (REPO / "README.md").read_text("utf-8")
        es = (REPO / "README.es.md").read_text("utf-8")
        self.assertIn("(README.es.md)", en)
        self.assertIn("(README.md)", es)
        self.assertIn("/plugin install video-editor@malenaaza", es)   # the install commands are kept as they are
        self.assertIn("Google Flow u otro generador", es)                # the AI clip line matches the English one

    def test_40_ideas_title_and_caption_choices(self):
        skill = (ROOT / "SKILL.md").read_text("utf-8")
        script = (ROOT / "references" / "script.md").read_text("utf-8")
        self.assertIn("offer 2 or 3 wordings", skill)
        self.assertIn("write 2 or 3 versions in different tones", skill)
        self.assertIn("If the user already gave the wording, use it", skill)       # never override the user's own words
        self.assertIn("Suggest five video ideas", script)
        self.assertIn("not a claim that a topic is trending", script)             # no invented popularity
        self.assertIn("Don't write a script until they choose", script)
        self.assertIn("Video ideas:", (ROOT / "setup-template.md").read_text("utf-8"))

    def test_91_menu_lists_every_explaining_graphic(self):
        skill = (ROOT / "SKILL.md").read_text("utf-8")
        menu = skill.split("## What I can do", 1)[1].split("\n## ", 1)[0]
        in_menu = {"BrowserPage": "a web page", "StatTiles": "number tiles", "BeforeAfter": "before and after",
                   "Checklist": "a checklist", "ProgressSteps": "steps for a process", "LowerThird": "a name bar",
                   "QuoteCard": "a quote card", "Countdown": "a countdown", "ProgressRing": "filling ring",
                   "BarChart": "bars for numbers", "KeyPhrase": "a key phrase", "SubscribeReminder": "a subscribe button",
                   "ChapterTitle": "section titles", "Notifications": "notifications", "PictureInPicture": "picture in picture",
                   "ToolCard": "tool cards", "ChatWindow": "AI chat window", "Explainer": "animated explanations"}
        line = next(l for l in skill.splitlines() if "`scripts/overlays.py` with the" in l)
        templates = set(re.findall(r"`([A-Z]\w+)`", line.split("templates", 1)[0]))
        templates |= {"ToolCard", "ChatWindow", "Explainer"}
        for name in templates:                       # a new template in Rule 5 needs a menu entry too
            self.assertIn(name, in_menu, f"add {name} to the menu in What I can do and to this test")
            self.assertIn(in_menu[name], menu, name)

    def test_94_skill_file_stays_lean_and_links_every_reference(self):
        skill = (ROOT / "SKILL.md").read_text("utf-8")
        # Claude reads all of SKILL.md on every edit: detail for an optional step belongs in references/
        self.assertLess(len(skill.encode("utf-8")), 52_000, "move detail for an optional step to references/")
        table = skill.split("## How this skill is organized", 1)[1].split("### Build order", 1)[0]
        for ref in sorted((ROOT / "references").glob("*.md")):
            self.assertIn(f"references/{ref.name}", table, f"add {ref.name} to the table in SKILL.md")
            first = ref.read_text("utf-8").split("\n## ", 1)[0]
            self.assertTrue(first.startswith("# "), ref.name)
        readme = (REPO / "README.md").read_text("utf-8") + (REPO / "docs" / "architecture.md").read_text("utf-8")
        for name in ("feedback.md", "look.md", "youtube.md", "posting.md", "brand-defaults.md"):
            self.assertIn(name, readme)      # the file tree lives in docs/architecture.md
        feedback = (ROOT / "references" / "feedback.md").read_text("utf-8")
        for kept in ("Status: open", "report.py", "never include frames"):   # the moved steps came along whole
            self.assertIn(kept, feedback)

    def test_97_app_buttons_on_vertical_video(self):
        sys.path.insert(0, str(SCRIPTS))
        try:
            import safezones as sz
        finally:
            sys.path.remove(str(SCRIPTS))
        all3 = list(sz.PLATFORMS)
        self.assertEqual(sz.clear_area(1080, 1920, all3), (0, 210, 960, 1390))        # the strictest of each side
        self.assertEqual(sz.clear_area(720, 1280, ["tiktok"]), (0, 140, 640, 927))    # scaled to the video
        ass = ("[Script Info]\nPlayResX: 1080\nPlayResY: 1920\n\n[V4+ Styles]\nFormat: Name, Fontname, Fontsize, "
               "PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, "
               "ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding\n"
               "Style: Cap,Montserrat,64,&H00FFFFFF,&H00FFFFFF,&H00000000,&H00000000,0,0,0,0,100,100,0,0,1,4,0,2,90,90,"
               "{mv},1\n\n[Events]\nFormat: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text\n"
               "Dialogue: 0,0:00:00.00,0:00:01.00,Cap,,0,0,0,,HOLA A TODAS\\NHOY TOCA SÉRUM\n")
        low = sz.ass_caption_box(ass.format(mv=250), 1080, 1920)
        self.assertEqual(low[1] + low[3], 1920 - 250)                                # bottom of the captions
        warns = sz.check([("the captions", low)], 1080, 1920, all3)
        self.assertTrue(any("bottom" in w and "raise it" in w for w in warns), warns)
        high = sz.ass_caption_box(ass.format(mv=520), 1080, 1920)
        self.assertEqual(sz.check([("the captions", high)], 1080, 1920, all3), [])   # the default margin is clear
        self.assertTrue(any("right" in w for w in sz.check([("tag", (900, 800, 170, 120))], 1080, 1920, all3)))
        under_bar = sz.check([("handle", (300, 150, 480, 60))], 1080, 1920, ["tiktok"])    # inside TikTok's search bar
        self.assertTrue(any("top" in w for w in under_bar), under_bar)
        self.assertEqual(sz.check([("handle", (300, 230, 480, 60))], 1080, 1920, ["tiktok"]), [])  # just below it
        folder = self.dir / "safezones"
        folder.mkdir(exist_ok=True)
        run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "color=c=gray:s=540x960:r=30", "-t", "1", folder / "v.mp4"])
        (folder / "c.ass").write_text(ass.format(mv=250), "utf-8")
        out = script("safezones.py", "v.mp4", "--ass", "c.ass", "--box", "title:60,40,400,100", cwd=folder)
        self.assertIn("WARN the captions", out)                                     # scaled to 540x960 too
        self.assertIn("WARN title", out)
        self.assertTrue((folder / "safezones.png").exists())
        run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "color=c=gray:s=640x360:r=30", "-t", "1", folder / "w.mp4"])
        wide = subprocess.run([sys.executable, "-I", str(SCRIPTS / "safezones.py"), str(folder / "w.mp4")],
                              capture_output=True, text=True)
        self.assertNotEqual(wide.returncode, 0)                                     # wide video: not for it
        self.assertIn("safezones.py", (ROOT / "SKILL.md").read_text("utf-8"))

    def test_98_shorts_are_ranked_and_checked(self):
        folder = self.dir / "shorts-rank"
        folder.mkdir(exist_ok=True)
        text = ("Hola a todos. " + "relleno de contexto " * 10 + "Y además esto sirve " + "para mucho " * 20
                + "lo que aprendí. " + "El secreto es dormir " + "bien cada noche " * 12 + "y nada más. Adiós.")
        caps, t = [], 0.0
        for w in text.split():
            if w == "El":
                t += 1.6                                                             # a long pause before it
            caps.append({"start": t, "end": t + 0.4, "words": [[round(t, 2), round(t + 0.38, 2), w]]})
            t += 0.4
        (folder / "captions.json").write_text(json.dumps(caps), "utf-8")
        (folder / "shorts.json").write_text(json.dumps([
            {"title": "El secreto", "say": "el secreto es dormir", "until": "y nada más", "why": "promises a secret",
             "format": "4:5"},
            {"title": "Para mucho", "say": "y además esto sirve", "until": "lo que aprendí"},
            {"title": "Con pausa", "say": "lo que aprendí", "until": "dormir bien"}]), "utf-8")
        out = script("shorts.py", "shorts.json", "--video", "long.mp4", cwd=folder)
        ranking = (folder / "shorts" / "ranking.txt").read_text("utf-8")
        self.assertIn('1. "El secreto"', ranking)
        self.assertIn("promises a secret", ranking)
        self.assertIn("4:5", ranking)
        self.assertIn('starts on "Y"', ranking)                                      # mid-thought
        self.assertIn("pause", ranking.split("3.")[1])                               # 1.6 s of dead air inside
        self.assertIn("no full stop", ranking.split("3.")[1])                        # stops on "bien"
        self.assertNotIn("warning", ranking.split("2.")[0])                          # the first one is clean
        steps1 = (folder / "shorts" / "short-1" / "steps.txt").read_text("utf-8")
        self.assertIn("--size 1080x1350", steps1)
        self.assertIn("--height 1350", steps1)
        rng = json.loads((folder / "shorts" / "short-1" / "range.json").read_text("utf-8"))
        self.assertEqual((rng["rank"], rng["format"]), (1, "4:5"))
        self.assertIn("ranking.txt", out)
        sys.path.insert(0, str(SCRIPTS))
        try:
            import reframe
        finally:
            sys.path.remove(str(SCRIPTS))
        self.assertEqual(reframe.crop_width(2160), 1216)                             # 9:16 as before
        self.assertEqual(reframe.crop_width(2160, 1080 / 1350), 1728)                # 4:5
        self.assertEqual(reframe.crop_width(2160, 1.0), 2160)                        # square

    def test_99_captions_people_can_read(self):
        sys.path.insert(0, str(SCRIPTS))
        try:
            import captions
        finally:
            sys.path.remove(str(SCRIPTS))
        fine = [{"start": 0.0, "end": 1.4, "text": "HOLA A TODAS"}, {"start": 1.4, "end": 1.8, "text": "VALE."}]
        self.assertEqual(captions.readability(fine, 64, 1080, 90), [])               # one quick word is readable
        quick = [{"start": 0.0, "end": 0.5, "text": "HOY TOCA"}]
        self.assertIn("under 0.8 s", captions.readability(quick, 64, 1080, 90)[0])
        fast = [{"start": 0.0, "end": 1.0, "text": "una frase con muchísimas letras"}]
        self.assertTrue(any("characters a second" in w for w in captions.readability(fast, 64, 1080, 90)))
        tall = [{"start": 0.0, "end": 6.0, "text": "una frase larguísima que no cabe en dos líneas de un vídeo vertical"}]
        self.assertTrue(any("two lines" in w for w in captions.readability(tall, 64, 1080, 90)))

    def test_99d2_photo_reel_from_six_pictures_and_one_voice(self):
        np = self._numpy()
        try:
            from PIL import Image, ImageDraw
            import scipy  # noqa: F401
        except ImportError:
            self.skipTest("needs Pillow and scipy")
        folder = self.dir / "photoreel"
        for d in ("faces", "cut", "transcript"):
            (folder / d).mkdir(parents=True, exist_ok=True)
        # three drawn people of different sizes and places
        for i, (x, y, r) in enumerate(((300, 260, 110), (340, 300, 90), (280, 240, 120)), 1):
            cut = Image.new("RGBA", (600, 720), (0, 0, 0, 0))
            d = ImageDraw.Draw(cut)
            d.ellipse((x - r, y - 1.3 * r, x + r, y + 1.3 * r), fill=(200, 150, 120, 255))
            d.rectangle((x - r // 3, y + r, x + r // 3, y + 2 * r), fill=(200, 150, 120, 255))
            d.rounded_rectangle((x - 2.2 * r, y + 1.7 * r, x + 2.2 * r, 760), 60, fill=(20, 80, 90, 255))
            photo = Image.new("RGBA", cut.size, (170, 170, 168, 255))
            photo.alpha_composite(cut)
            photo.convert("RGB").save(folder / "faces" / f"p{i}.png")
            cut.save(folder / "cut" / f"p{i}.png")
        prepare = ["photoreel.py", "prepare", "--photos", "faces", "--cut", "cut", "--to", "assets", "--names"]
        script(*prepare, "talking,pointing,laughing", cwd=folder)
        info = json.loads((folder / "assets" / "photos.json").read_text("utf-8"))
        self.assertEqual((info["names"], info["freeze"]), (["talking", "pointing", "laughing"], "pointing"))
        tops, widths = [], []
        for n in info["names"]:
            a = np.asarray(Image.open(folder / "assets" / f"{n}.png"))
            self.assertEqual(a.shape, (1240, 1160, 4))
            skin = (a[..., 3] > 250) & (abs(a[..., 0].astype(int) - 200) < 12) & (abs(a[..., 2].astype(int) - 120) < 12)
            tops.append(int(np.flatnonzero(skin.any(axis=1))[0]))
            widths.append(int(skin.sum(axis=1).max()))
            self.assertGreater(int(a[-1, :, 3].max()), 250)                            # the body reaches the bottom
        self.assertLess(max(tops) - min(tops), 12, tops)                               # no jump between expressions
        self.assertLess(max(widths) - min(widths), 30, widths)
        with Image.open(folder / "assets" / "freeze.jpg") as page:
            self.assertEqual(page.size, (1080, 1920))
        self.assertGreaterEqual(info["hair"], 600)                                     # room for the name
        with self.assertRaises(AssertionError) as c:
            script(*prepare, "talking,pointing", cwd=folder)
        self.assertIn("3 photos", str(c.exception))

        # the voice: a quiet first phrase, long pauses, and a number the transcriber writes as a digit
        said = [("Wait,", 0.2, 0.6), ("I", 1.6, 1.7), ("didn't", 1.75, 2.0), ("film", 2.05, 2.3), ("this.", 2.35, 2.7),
                ("Just", 4.0, 4.2), ("3", 4.25, 4.5), ("photos,", 4.55, 5.0), ("my", 5.1, 5.3), ("voice.", 5.35, 5.8),
                ("I", 7.0, 7.1), ("freeze", 7.15, 7.6), ("and", 7.7, 7.9), ("say", 7.95, 8.2), ("hi.", 8.25, 8.6),
                ("Around", 10.0, 10.4), ("the", 10.45, 10.5), ("world.", 10.55, 11.0),
                ("Typing", 12.0, 12.4), ("to", 12.45, 12.5), ("clod.", 12.55, 13.0),
                ("Comment", 14.0, 14.4), ("skill", 14.45, 14.9), ("now.", 15.0, 15.4)]
        rate = 16000
        x = np.zeros(16 * rate)
        for _, a, b in said:
            n = np.arange(int(a * rate), int(b * rate))
            x[n] = (0.03 if a < 1 else 0.3) * np.sin(2 * np.pi * 220 * n / rate)
        self._wav(folder / "voice.wav", x, rate)
        # the transcriber hears the first word late and stretches words over the pause after them
        late = [(w, 0.55 if i == 0 else a, said[i + 1][1] if w in ("Wait,", "freeze", "world.") else b) for i, (w, a, b) in enumerate(said)]
        (folder / "transcript" / "voice.json").write_text(json.dumps({"segments": [{"words": [
            {"word": " " + w, "start": a, "end": b} for w, a, b in late]}]}), "utf-8")
        spec = {"voice": "voice.wav", "name": "ANA", "handle": "@ana", "scenes": [
            {"kind": "hook", "says": "Wait, I didn't film this.", "title": "WAIT!", "until": "I", "cross": "didn't", "faces": ["talking"]},
            {"kind": "photos", "says": "Just three photos, my voice.", "voice": "my voice"},
            {"kind": "freeze", "says": "I freeze and say hi.", "after": "freeze"},
            {"kind": "globe", "says": "Around the world.", "faces": ["laughing"]},
            {"kind": "chat", "says": "Typing to Claude.", "message": "Make it", "reply": "Done"},
            {"kind": "cta", "says": "Comment SKILL now.", "lines": ["COMMENT", "SKILL", "now"], "handle": "@ana",
             "faces": ["pointing", {"face": "laughing", "say": "now"}]}]}
        (folder / "spec.json").write_text(json.dumps(spec), "utf-8")
        build = ["--assets", "assets", "--out", "props.json"]
        out = script("photoreel.py", "build", "spec.json", *build, cwd=folder)
        self.assertIn('"Claude." was heard as "clod."', out)
        props = json.loads((folder / "props.json").read_text("utf-8"))
        scenes = {s["kind"]: s for s in props["scenes"]}
        self.assertEqual([w[0] for w in scenes["photos"]["words"]], ["Just", "three", "photos,", "my", "voice."])
        for a, b in zip(props["scenes"], props["scenes"][1:]):
            self.assertAlmostEqual(a["to"], b["from"], places=2)
        words = [w for s in props["scenes"] for w in s["words"]]
        self.assertTrue(all(a[2] <= b[1] + 1e-6 for a, b in zip(words, words[1:])))    # in order, never over each other
        hook, freeze = scenes["hook"], scenes["freeze"]
        self.assertAlmostEqual(hook["words"][0][2] - hook["words"][0][1], 0.4, delta=0.05)          # the whole word, not its end
        self.assertLess(hook["words"][1][1] - hook["words"][0][2], 0.6)                # the 1 s pause is shorter
        self.assertAlmostEqual(hook["until"], hook["words"][1][1], places=2)
        self.assertGreater(freeze["freeze"], freeze["words"][1][2])                    # it stops after the word, not on it
        self.assertLess(freeze["freeze"], freeze["words"][2][1] - 0.3)
        self.assertEqual(scenes["cta"]["handle"], "@ana")
        self.assertEqual(scenes["cta"]["lines"][1]["at"], scenes["cta"]["words"][1][1])
        # every word is heard where the props say, and the quiet phrase came up
        raw = subprocess.run(["ffmpeg", "-v", "error", "-i", str(folder / "voice.m4a"), "-ac", "1", "-ar", "16000", "-f", "f32le", "-"],
                             capture_output=True, check=True).stdout
        y = np.frombuffer(raw, np.float32)
        level = [float(np.sqrt((y[int((a + 0.03) * rate):int((b - 0.03) * rate)] ** 2).mean())) for _, a, b in words if b - a > 0.15]
        self.assertGreater(min(level), 0.35 * max(level), level)
        self.assertAlmostEqual(probe_audio(folder / "audio.m4a")[2], props["total"], delta=0.2)
        # what can't work is refused in plain words
        for change, message in (({"after": "nothing"}, "is not in its words"), ({"kind": "dance"}, '"kind" is one of')):
            bad = json.loads(json.dumps(spec))
            bad["scenes"][2].update(change)
            (folder / "bad.json").write_text(json.dumps(bad), "utf-8")
            with self.assertRaises(AssertionError) as c:
                script("photoreel.py", "build", "bad.json", *build, cwd=folder)
            self.assertIn(message, str(c.exception))
        # the template draws every kind of scene the script knows
        tsx = (PHOTO_SCRIPTS / "remotion" / "PhotoReel.tsx").read_text("utf-8")
        for kind in scenes:
            self.assertRegex(tsx, rf"\b{kind}: [A-Z]")

    def test_99d3_paper_doll_fits_any_face_on_any_pose(self):
        np = self._numpy()
        try:
            import cv2
        except ImportError:
            self.skipTest("needs OpenCV")
        folder = self.dir / "paperdoll"
        (folder / "cut").mkdir(parents=True, exist_ok=True)
        # a sheet with four drawn bodies: standing, waving, and two strides; green top, blue trousers, skin-coloured hands
        sheet = np.full((700, 1600, 3), 232, np.uint8)
        green, blue, skin = (70, 120, 40), (200, 140, 90), (130, 170, 230)
        for i, (hand, stride) in enumerate((((-85, 330), 0), ((-110, 90), 0), ((-85, 330), 85), ((-85, 330), 55))):
            x = 200 + 400 * i
            for foot in (-1, 1):
                cv2.line(sheet, (x + foot * 27, 330), (x + foot * (27 + stride), 610), blue, 44)
                cv2.ellipse(sheet, (x + foot * (27 + stride), 635), (30, 14), 0, 0, 360, (40, 40, 40), -1)
            cv2.rectangle(sheet, (x - 50, 330), (x + 50, 430), blue, -1)
            cv2.rectangle(sheet, (x - 55, 130), (x + 55, 330), green, -1)
            cv2.rectangle(sheet, (x - 25, 100), (x + 25, 140), green, -1)
            cv2.line(sheet, (x - 50, 160), (x + hand[0], hand[1] - 10), green, 26)
            cv2.circle(sheet, (x + hand[0], hand[1]), 18, skin, -1)
        cv2.imwrite(str(folder / "bodies.png"), sheet)
        # two people of different sizes: hair, face, neck, clothes
        faces = {}
        for name, x, y, r in (("1", 300, 260, 100), ("2", 340, 300, 80)):
            cut = np.zeros((720, 600, 4), np.uint8)
            cv2.ellipse(cut, (x, y - r // 5), (int(1.2 * r), int(1.5 * r)), 0, 0, 360, (30, 40, 50, 255), -1)
            cv2.rectangle(cut, (x - r // 3, y + r), (x + r // 3, y + 2 * r), (*skin, 255), -1)
            cv2.rectangle(cut, (x - 2 * r, y + int(1.7 * r)), (x + 2 * r, 719), (160, 60, 160, 255), -1)
            cv2.ellipse(cut, (x, y), (r, int(1.3 * r)), 0, 0, 360, (*skin, 255), -1)
            cv2.imwrite(str(folder / "cut" / f"{name}.png"), cut)
            faces[name] = (x, y, r)
        (folder / "run.py").write_text(
            "import sys, numpy as np\n"
            f"sys.path.insert(0, {str(PHOTO_SCRIPTS)!r})\n"
            "import paperdoll as d\n"
            f"faces = iter({[faces['1'], faces['2']]!r})\n"
            "def find(picture, model):\n"                      # MediaPipe isn't needed for the test: the face is an ellipse
            "    x, y, r = next(faces)\n"
            "    p = np.zeros((478, 2), np.float32) + (x, y)\n"
            "    for i, n in enumerate(d.OVAL):\n"
            "        a = 2 * np.pi * i / len(d.OVAL)\n"
            "        p[n] = (x + r * np.sin(a), y - 1.3 * r * np.cos(a))\n"
            "    return p\n"
            "d.find_face = find\n"
            "d.main()\n", "utf-8")
        go = [sys.executable, "run.py", "bodies.png", "--faces", "cut", "--names", "calm,happy", "--to", "assets", "--poses"]
        out = run([*go, "stand,wave,walk1,walk2"], cwd=folder)
        self.assertNotIn("WARN", out)
        info = json.loads((folder / "assets" / "doll.json").read_text("utf-8"))
        self.assertEqual(info["walk"], ["walk1", "step", "walk2", "step"])                 # the step in between is made
        self.assertEqual((info["hands"], info["faces"]), (["wave"], ["calm", "happy"]))    # only the raised hand goes over the hair
        for left, right in info["eyes"].values():                                         # where the tears come from
            self.assertTrue(left[0] == right[0] and 200 < left[1] < info["neck"][1])      # (the drawn face has both in its middle)
        self.assertEqual(set(info["paint"]), {"calm", "happy"})                           # where the makeup goes
        self.assertEqual({k: len(v) for k, v in info["paint"]["calm"].items()}, {"lips": 20, "mouth": 20, "lids": 2, "eyes": 2, "cheeks": 2, "skin": 36})
        before = (folder / "assets" / "doll-stand.png").read_bytes()
        run([*go, "stand,wave,walk1,walk2", "--outfit", "work"], cwd=folder)
        more = json.loads((folder / "assets" / "doll.json").read_text("utf-8"))
        self.assertEqual((more["poses"], more["outfits"]["work"]["walk"]), (info["poses"], info["walk"]))
        self.assertTrue((folder / "assets" / "doll-work-stand.png").is_file())
        self.assertEqual((folder / "assets" / "doll-stand.png").read_bytes(), before)     # the first clothes stay
        load = lambda n: cv2.imread(str(folder / "assets" / f"{n}.png"), cv2.IMREAD_UNCHANGED).astype(int)
        spread = {}
        for pose in info["poses"]:
            a = load(f"doll-{pose}")
            rows = np.flatnonzero(((a[..., 3] > 128) & (a[..., 1] > a[..., 2] + 40)).sum(axis=1) > 60)
            self.assertAlmostEqual(int(rows[0]), info["neck"][1], delta=8, msg=pose)       # every collar in the same place
            self.assertAlmostEqual(int(np.flatnonzero((a[..., 3] > 128).any(axis=1))[-1]), info["foot"], delta=14, msg=pose)
            low = np.flatnonzero((a[info["foot"] - 60:, :, 3] > 128).any(axis=0))
            spread[pose] = int(low[-1] - low[0])
        self.assertLess(spread["step"], 0.75 * spread["walk2"], spread)                    # its legs are together
        step = load("doll-step")[..., 3] > 128
        middle = step[info["neck"][1]:info["foot"] - 400, info["neck"][0] - 30:info["neck"][0] + 31]
        self.assertTrue(middle.any(axis=1).all())                                          # no gap at the waist
        for name in info["faces"]:
            a = load(f"head-{name}")
            on = a[..., 3] > 128
            flesh = on & (a[..., 2] > 200)
            self.assertAlmostEqual(int(flesh.sum(axis=1).max()), 0.31 * 945, delta=16)     # the same size for everybody
            self.assertAlmostEqual(int(np.flatnonzero(flesh.any(axis=1))[-1]), info["neck"][1] + 0.07 * 945, delta=12)     # chin, no neck
            self.assertFalse((on & (a[..., 0] > 120) & (a[..., 1] < 100)).any())           # no clothes
            self.assertTrue((on & (a[..., 2] < 80)).sum() > 5000)                          # the hair stays
        # hanging poses in one colour, sleeves and gloves too: standing, both arms up, one arm up
        sheet = np.full((900, 1200, 3), 232, np.uint8)
        for i, arms in enumerate(((), (-1, 1), (-1,))):
            x = 200 + 400 * i
            for foot in (-1, 1):
                cv2.line(sheet, (x + foot * 27, 500), (x + foot * 27, 820), green, 44)
                hand = (x + foot * 70, 90) if foot in arms else (x + foot * 85, 520)
                cv2.line(sheet, (x + foot * 45, 335), hand, green, 28)
                cv2.circle(sheet, hand, 20, green, -1)
            cv2.rectangle(sheet, (x - 55, 320), (x + 55, 600), green, -1)
            cv2.rectangle(sheet, (x - 25, 290), (x + 25, 330), green, -1)
        cv2.imwrite(str(folder / "spy.png"), sheet)
        run([sys.executable, "run.py", "spy.png", "--faces", "cut", "--names", "calm,happy", "--to", "assets", "--poses", "stand,hang,slip",
             "--outfit", "spy"], cwd=folder)
        spy = json.loads((folder / "assets" / "doll.json").read_text("utf-8"))["outfits"]["spy"]
        self.assertEqual((len(spy["grips"]["hang"]), len(spy["grips"]["slip"]), spy["hands"]), (2, 1, []))
        hair = int(np.flatnonzero((load("head-calm")[..., 3] > 128).any(axis=1))[0])
        for pose in ("hang", "slip"):
            on = load(f"doll-spy-{pose}")[..., 3] > 128
            for gx, gy in spy["grips"][pose]:
                self.assertTrue(on[round(gy) - 8:round(gy) + 9, round(gx) - 8:round(gx) + 9].all(), pose)              # the hand is there
                self.assertGreater(abs(gx - info["neck"][0]), 200)                                                      # beside the hair
                self.assertLess(gy, hair + 60)                                                                          # and by its top
            self.assertTrue(on[info["neck"][1] + 6, info["neck"][0]], pose)                                             # the collar, not a hand
        # the head leans only when it points; a wave stays straight (the same drawing, named both ways)
        self.assertEqual(info["tilts"], {})
        run([*go, "stand,point,walk1,walk2", "--outfit", "finger"], cwd=folder)
        self.assertGreater(json.loads((folder / "assets" / "doll.json").read_text("utf-8"))["outfits"]["finger"]["tilts"]["point"], 5)
        # a hand held no higher than the collar still goes over the hair
        sheet = np.full((700, 800, 3), 232, np.uint8)
        for i, hand in enumerate(((-85, 330), (-110, 124))):
            x = 200 + 400 * i
            for foot in (-1, 1):
                cv2.line(sheet, (x + foot * 27, 330), (x + foot * 27, 620), blue, 44)
            cv2.rectangle(sheet, (x - 55, 130), (x + 55, 340), green, -1)
            cv2.rectangle(sheet, (x - 25, 100), (x + 25, 140), green, -1)
            cv2.polylines(sheet, [np.int32([(x - 50, 160), (x - 105, 230), (x + hand[0], hand[1])])], False, green, 24)
            cv2.circle(sheet, (x + hand[0], hand[1]), 18, skin, -1)
        cv2.imwrite(str(folder / "low.png"), sheet)
        run([sys.executable, "run.py", "low.png", "--faces", "cut", "--names", "calm,happy", "--to", "assets", "--poses", "stand,wave",
             "--outfit", "low"], cwd=folder)
        self.assertEqual(json.loads((folder / "assets" / "doll.json").read_text("utf-8"))["outfits"]["low"]["hands"], ["wave"])
        # an outfit with its own faces (makeup) leaves the doll's first faces alone
        plain = (folder / "assets" / "head-calm.png").read_bytes()
        run([*go, "stand,wave,walk1,walk2", "--outfit", "gala", "--own-faces"], cwd=folder)
        gala = json.loads((folder / "assets" / "doll.json").read_text("utf-8"))["outfits"]
        self.assertTrue(gala["gala"]["ownFaces"] and "ownFaces" not in gala["work"])
        self.assertTrue((folder / "assets" / "head-gala-calm-edge.png").is_file())
        self.assertEqual((folder / "assets" / "head-calm.png").read_bytes(), plain)
        # one photo (a towel on the head) stands in for every expression of that outfit
        (folder / "one").mkdir(exist_ok=True)
        shutil.copy(folder / "cut" / "2.png", folder / "one" / "1.png")
        same = (folder / "run.py").read_text("utf-8").replace(repr([faces["1"], faces["2"]]), repr([faces["2"]] * 2))
        (folder / "run_one.py").write_text(same, "utf-8")
        run([sys.executable, "run_one.py", "bodies.png", "--faces", "one", "--names", "towel", "--to", "assets", "--poses", "stand,wave,walk1,walk2",
             "--outfit", "robe", "--own-faces"], cwd=folder)
        self.assertEqual((folder / "assets" / "head-robe-calm.png").read_bytes(), (folder / "assets" / "head-robe-happy.png").read_bytes())
        self.assertEqual((folder / "assets" / "head-calm.png").read_bytes(), plain)
        # a belt that cuts a dress in two: the collar is still at the top in every pose
        sheet = np.full((700, 800, 3), 232, np.uint8)
        for i, hips in enumerate((False, True)):
            x = 200 + 400 * i
            cv2.rectangle(sheet, (x - 25, 100), (x + 25, 140), green, -1)
            cv2.rectangle(sheet, (x - 50, 130), (x + 50, 250), green, -1)
            cv2.rectangle(sheet, (x - 65, 262), (x + 65, 520), green, -1)
            cv2.rectangle(sheet, (x - 50, 250), (x + 50, 262), (60, 180, 220), -1)
            for side in (-1, 1):
                arm = [(x + side * 45, 145), (x + side * 120, 210), (x + side * 55, 256)] if hips else [(x + side * 45, 145), (x + side * 85, 300)]
                cv2.polylines(sheet, [np.int32(arm)], False, green, 22)
                cv2.line(sheet, (x + side * 27, 520), (x + side * 27, 640), skin, 30)
        cv2.imwrite(str(folder / "dress.png"), sheet)
        run([sys.executable, "run.py", "dress.png", "--faces", "cut", "--names", "calm,happy", "--to", "assets", "--poses", "stand,hips",
             "--outfit", "dress"], cwd=folder)
        feet = json.loads((folder / "assets" / "doll.json").read_text("utf-8"))["outfits"]["dress"]["feet"]
        self.assertAlmostEqual(feet["hips"], feet["stand"], delta=14)
        # a dress of one colour has no waist: the step between the strides is joined under its hem
        sheet = np.full((700, 1200, 3), 232, np.uint8)
        for i, stride in enumerate((0, 60, 90)):
            x = 200 + 400 * i
            for foot in (-1, 1):
                cv2.line(sheet, (x + foot * 27, 440), (x + foot * (27 + stride), 625), skin, 28)
                cv2.ellipse(sheet, (x + foot * (27 + stride), 640), (22, 10), 0, 0, 360, (40, 40, 40), -1)
                cv2.line(sheet, (x + foot * 45, 150), (x + foot * 95, 330), green, 22)
            cv2.rectangle(sheet, (x - 25, 100), (x + 25, 140), green, -1)
            cv2.rectangle(sheet, (x - 55, 130), (x + 55, 460), green, -1)
        cv2.imwrite(str(folder / "gown.png"), sheet)
        out = run([sys.executable, "run.py", "gown.png", "--faces", "cut", "--names", "calm,happy", "--to", "assets", "--poses",
                   "stand,walk1,walk2", "--outfit", "gown"], cwd=folder)
        self.assertNotIn("WARN", out)
        self.assertEqual(json.loads((folder / "assets" / "doll.json").read_text("utf-8"))["outfits"]["gown"]["walk"], ["walk1", "step", "walk2", "step"])
        wide = {}
        for pose in ("step", "walk2"):
            on = load(f"doll-gown-{pose}")[..., 3] > 128
            low = np.flatnonzero(on[info["foot"] - 70:].any(axis=0))
            wide[pose] = int(low[-1] - low[0])
            self.assertTrue(on[info["neck"][1] + 10:].any(axis=1)[:info["foot"] - info["neck"][1] - 40].all(), pose)   # no gap at the hem
        self.assertLess(wide["step"], 0.75 * wide["walk2"], wide)
        # pyjamas, top and trousers in one colour with an open collar of another: the drawn edge of the jacket is the waist
        pink, line, inside = (200, 180, 240), (50, 30, 80), (150, 120, 205)
        sheet = np.full((700, 2000, 3), (200, 230, 215), np.uint8)
        for i, (stride, hand) in enumerate(((0, (-85, 330)), (0, (-110, 90)), (75, (-85, 330)), (55, (-85, 330)), (0, None))):
            x = 200 + 400 * i
            for foot in (-1, 1):
                ends = (x + foot * 27, 330), (x + foot * (27 + stride), 610)
                cv2.line(sheet, *ends, line, 48)
                cv2.line(sheet, *ends, pink, 42)
                cv2.line(sheet, *[(a + foot * 17, b) for a, b in ends], (255, 255, 255), 7)            # a side stripe
                cv2.ellipse(sheet, (x + foot * (27 + stride), 635), (30, 14), 0, 0, 360, (225, 235, 240), -1)
            cv2.rectangle(sheet, (x - 48, 330), (x + 48, 420), pink, -1)
            for side in (-1, 1):
                end = (x + hand[0], hand[1]) if hand and side < 0 else (x + 85, 330)
                arm = [(x + side * 45, 150), end] if hand else [(x + side * 45, 150), (x + side * 120, 220), (x + side * 60, 290)]
                cv2.polylines(sheet, [np.int32(arm)], False, line, 30)
                cv2.polylines(sheet, [np.int32(arm)], False, pink, 24)
                cv2.circle(sheet, arm[-1], 15, skin, -1)
            cv2.fillPoly(sheet, [np.int32([(x - 28, 100), (x + 28, 100), (x + 58, 135), (x + 58, 330), (x - 58, 330), (x - 58, 135)])], pink)
            cv2.fillPoly(sheet, [np.int32([(x - 22, 104), (x + 22, 104), (x, 190)])], inside)
            cv2.line(sheet, (x - 58, 330), (x + 58, 330), line, 5)
        cv2.imwrite(str(folder / "home.png"), sheet)
        out = run([sys.executable, "run.py", "home.png", "--faces", "cut", "--names", "calm,happy", "--to", "assets", "--poses",
                   "stand,wave,walk1,walk2,hips", "--outfit", "home"], cwd=folder)
        self.assertNotIn("WARN", out)
        home = json.loads((folder / "assets" / "doll.json").read_text("utf-8"))["outfits"]["home"]
        self.assertEqual((home["walk"], home["hands"]), (["walk1", "step", "walk2", "step"], ["wave"]))     # no shoulder over the hair
        step = load("doll-home-step")
        stripe = ((step[..., :3].min(axis=2) > 240) & (step[..., 3] > 128))[info["foot"] - 420:info["foot"] - 120].sum(axis=1)
        self.assertGreater(int(stripe.min()), 8)                                           # the stripes go all the way up
        for pose in home["poses"]:
            on = load(f"doll-home-{pose}")[info["neck"][1] + 12, :, 3] > 128
            left = right = info["neck"][0]
            while on[left]:
                left -= 1
            while on[right]:
                right += 1
            self.assertAlmostEqual((left + right) / 2, info["neck"][0], delta=8, msg=pose)                     # the head is over the collar
        # the prompt for the body goes to the user without asking
        self.assertIn("give them the prompt below in the same answer", (PHOTO / "references" / "photo-reel.md").read_text("utf-8"))
        with self.assertRaises(AssertionError) as c:
            run([*go, "stand,wave"], cwd=folder)
        self.assertIn("4 bodies found", str(c.exception))

    def test_99d5_photo_touch_up_softens_lines_and_keeps_moles(self):
        np = self._numpy()
        try:
            import cv2
        except ImportError:
            self.skipTest("needs OpenCV")
        sys.path.insert(0, str(PHOTO_SCRIPTS))
        import paperdoll
        import softface
        face = np.full((600, 500, 3), (150, 175, 215), np.uint8)
        cv2.line(face, (190, 150), (310, 150), (125, 150, 190), 2)                         # a line on the forehead
        cv2.circle(face, (165, 360), 5, (50, 70, 110), -1)                                 # a mole
        points = np.full((478, 2), (250, 300), np.float32)
        for i, n in enumerate(paperdoll.OVAL):
            a = 2 * np.pi * i / len(paperdoll.OVAL)
            points[n] = (250 + 150 * np.sin(a), 300 - 200 * np.cos(a))
        before = face.copy()
        light, medium = (softface.soften(face, points, level).astype(int) for level in ("light", "medium"))
        self.assertTrue((face == before).all())                                            # the original isn't changed
        line = lambda p: 175 - int(p[150, 250, 1])
        self.assertLess(line(light), 0.85 * line(face.astype(int)))
        self.assertLess(line(medium), line(light))
        self.assertGreater(line(medium), 0)
        self.assertLess(abs(medium[360, 165] - before[360, 165].astype(int)).max(), 4)     # the mole stays
        self.assertTrue((medium[:80] == before[:80]).all())                                # nothing outside the face
        # makeup: red on the lips, nothing on the teeth, the forehead or the chin
        ring = lambda ids, rx, ry, cy: [points.__setitem__(n, (250 + rx * np.cos(2 * np.pi * i / len(ids)), cy + ry * np.sin(2 * np.pi * i / len(ids))))
                                        for i, n in enumerate(ids)]
        ring(softface.LIPS, 60, 32, 400)
        ring(softface.MOUTH, 40, 14, 400)
        for lid, brow, x, way in ((*pair, x, way) for pair, x, way in zip(zip(softface.LIDS, softface.BROWS), (215, 285), (-1, 1))):
            for i, n in enumerate(lid):
                points[n] = (x + way * 6 * i, 250 - 10 * np.sin(np.pi * i / 8))
            for i, n in enumerate(brow):
                points[n] = (x + way * 12 * i, 215)
        for ids, x, way in zip(softface.UNDER, (215, 285), (-1, 1)):
            for i, n in enumerate(ids[1:-1], 1):
                points[n] = (x + way * 6 * i, 250 + 8 * np.sin(np.pi * i / 8))
        points[50], points[280] = (160, 320), (340, 320)
        glam = softface.make_up(face, points, "glam").astype(int)
        lashes = (glam[226:236, 160:220].sum(axis=2) < 300).any(axis=0)                    # separate dark lashes over the lid
        self.assertGreater(int((np.diff(lashes.astype(int)) == 1).sum()), 2)
        self.assertGreater(glam[424, 250, 2] - glam[424, 250, 1], 80)
        self.assertLess(abs(glam[400, 250] - before[400, 250].astype(int)).max(), 3)
        self.assertTrue((glam[:150] == before[:150]).all() and (glam[470:] == before[470:]).all())
        for guide in ("photo-reel.md", "cutout-presenter.md"):
            self.assertIn("softface.py", (PHOTO / "references" / guide).read_text("utf-8"))
        self.assertIn("Offer all the outfits at the start", (PHOTO / "references" / "photo-reel.md").read_text("utf-8"))

    def test_99d4_paper_doll_scenes_follow_the_words(self):
        self._numpy()
        sys.path.insert(0, str(PHOTO_SCRIPTS))
        import photoreel
        doll = {"size": [760, 1560], "neck": [380, 560], "foot": 1505, "faces": ["calm", "happy"], "poses": ["stand", "wave", "hips"],
                "hands": ["wave"], "walk": ["stand"], "eyes": {"calm": [[300, 360], [450, 360]], "happy": [[300, 360], [450, 360]]},
                "outfits": {"work": {"poses": ["stand"], "hands": [], "walk": ["stand"]}}}
        assets = {"names": ["other"], "hair": 600, "doll": doll}
        words = [[w, i * 1.0, i * 1.0 + 0.5] for i, w in enumerate("one two three four".split())]
        placed = {"words": words, "from": 0.0, "to": 6.0}
        props = lambda **scene: photoreel.scene_props({"says": "one two three four", **scene}, placed, assets, {}, "Scene 1")[0]
        drive = props(kind="drive", signs=[{"text": "A", "say": "two"}, "B"], brake="four", stop="STOP", faces=["calm", {"face": "happy", "say": "four"}])
        self.assertEqual((drive["signs"][0]["at"], drive["signs"][1]["at"], drive["brake"]), (1.0, 2.0, 3.0))
        self.assertEqual([(f["pose"], f["at"]) for f in drive["faces"]], [("stand", 0.0), ("stand", 3.0)])
        lift = props(kind="lift", close="three", faces=[{"face": "calm", "pose": "hips"}])
        self.assertEqual((lift["close"], lift["faces"][0]["pose"]), (2.0, "hips"))
        carpet = props(kind="carpet", title="3K", at="three", faces=["happy"])
        self.assertEqual((carpet["titleAt"], carpet["faces"][0]["pose"]), (2.0, "wave"))
        self.assertLess(props(kind="walk", faces=["calm"])["stop"], 2.0)
        self.assertEqual(props(kind="walk", follow={"big": "FOLLOW", "handle": "@me"}, faces=["calm"])["follow"],
                         {"big": "FOLLOW", "small": "", "handle": "@me", "at": 3.6})                        # after the last word
        tears = props(kind="tears", cry="two", faces=["calm"])
        self.assertTrue(tears["cry"] == 1.0 < tears["ring"] < 6.0)
        self.assertEqual(props(kind="pile", start="three", faces=["calm"])["start"], 2.0)
        table = props(kind="vanity", points=[{"text": "YES", "say": "two", "item": "cream"}, {"text": "NO", "say": "three", "mark": "no"}], faces=["calm"])
        self.assertEqual([(p["at"], p["item"], p["mark"]) for p in table["points"]], [(1.0, "cream", "yes"), (2.0, "cream", "no")])
        self.assertIsNone(props(kind="pile", start="one", faces=["calm"])["sweep"])
        swept = props(kind="pile", start="one", sweep="four", items=["final_v2.mp4"], faces=["calm"])
        self.assertEqual((swept["sweep"], swept["book"]), (3.0, "SKILL"))
        # "three" is said twice: the folder takes the one after the folder before it, and so do the things that go in
        again = {"words": [[w, i * 2.0, i * 2.0 + 0.5] for i, w in enumerate("three folders one raw two three done".split())], "from": 0.0, "to": 16.0}
        desk = {"kind": "folders", "faces": ["calm"], "folders": [{"text": "RAW", "say": "one", "items": ["clip", {"item": "eh", "say": "raw"}]},
                {"text": "B-ROLL", "say": "two"}, {"text": "DONE", "say": "three", "items": [{"item": "reel", "say": "done"}], "out": True}]}
        filed = photoreel.scene_props(desk, again, assets, {}, "Scene 1")[0]["folders"]
        self.assertEqual([(d["at"], d["until"], d["out"]) for d in filed], [(4.0, 8.0, False), (8.0, 10.0, False), (10.0, 16.0, True)])
        self.assertEqual((filed[0]["items"][1], filed[2]["items"]), ({"what": "eh", "at": 6.0}, [{"what": "reel", "at": 12.0}]))
        with self.assertRaises(SystemExit):
            photoreel.scene_props({**desk, "folders": desk["folders"][:1]}, again, assets, {}, "Scene 1")
        asked = {"kind": "hook", "says": "one two three four", "title": "ONE\nTWO?", "until": "three", "icon": "cream", "faces": ["other"]}
        out, sounds = photoreel.scene_props({**asked, "cross": False}, placed, assets, {}, "Scene 1")
        self.assertIsNone(out["cross"])                                                                     # a question isn't crossed out
        self.assertNotIn("whoosh-soft", [q[0] for q in sounds])
        self.assertEqual(photoreel.scene_props(asked, placed, assets, {}, "Scene 1")[0]["cross"], 2.5)
        drawn = (PHOTO_SCRIPTS / "remotion" / "PhotoReel.tsx").read_text("utf-8")
        for top in re.findall(r"<Captions [^>]*?top=\{(\d+)\}", drawn):
            self.assertGreaterEqual(int(top), 236)                                                          # under Instagram's menu
        self.assertIn("left: p.x + round, top: y", drawn)                                                   # falling things go round the face
        for thing in photoreel.THINGS:
            self.assertIn(f"  {thing}: (k", drawn)
        for product in photoreel.PRODUCTS:
            self.assertIn(f"  {product}: (k, n) =>", drawn)
            self.assertIn(f'"{product}"', (PHOTO_SCRIPTS / "photoreel.py").read_text("utf-8"))
        game = props(kind="game", obstacles=[{"text": "A", "say": "two"}, {"text": "B", "say": "three"}], title="WIN", at="four", faces=["calm"])
        self.assertEqual(([o["at"] for o in game["obstacles"]], game["win"]), ([1.0, 2.0], 3.0))
        change = props(kind="change", at="three", before={"outfit": "work", "label": "X"}, faces=["calm"])
        self.assertEqual((change["change"], change["before"]["outfit"], change["after"]["outfit"]), (2.0, "work", ""))
        self.assertEqual(props(kind="lift", close="three", outfit="work", faces=["calm"])["outfit"], "work")
        # in bed: the alarm in the morning, and at night the light goes out after the word and then it asks to follow
        day = {"says": "one two three four", "faces": ["calm"]}
        wake, rings = photoreel.scene_props({**day, "kind": "bed", "alarm": True, "title": "GRWM"}, placed, assets, {}, "Scene 1")
        self.assertEqual((wake["alarm"], wake["night"], wake["off"], wake["title"]), (True, False, None, "GRWM"))
        self.assertIn("ding:1.00", [q[0] for q in rings])
        sleep = props(kind="bed", off="four", follow={"big": "FOLLOW", "handle": "@me"}, faces=["calm"])
        self.assertEqual((sleep["night"], sleep["off"], sleep["follow"]["at"]), (True, 3.65, 4.15))
        street = props(kind="walk", place="street", shop="SHOP", snow=True, faces=["calm"])
        self.assertEqual((street["place"], street["shop"], street["snow"]), ("street", "SHOP", True))
        self.assertNotIn("place", props(kind="walk", faces=["calm"]))
        for place in photoreel.PLACES:
            self.assertIn(f's.place === "{place}"', drawn)
        # the made-up face of another outfit, from a word
        doll["outfits"]["gala"] = {"poses": ["stand"], "hands": [], "walk": ["stand"], "ownFaces": True}
        made_up = props(kind="vanity", points=["A"], faces=["calm", {"face": "happy", "say": "three", "look": "gala"}])["faces"]
        self.assertEqual([(f["face"], f["at"], f.get("look")) for f in made_up], [("calm", 0.0, None), ("happy", 2.0, "gala")])
        # the action scenes
        doll["outfits"]["spy"] = {"poses": ["stand", "hang", "slip", "star"], "hands": [], "walk": [],
                                  "grips": {"hang": [[158, 135], [602, 135]], "slip": [[158, 135]]}, "feet": {"star": 1176}}
        fly = props(kind="helicopter", outfit="spy", slip="two", shout="A", faces=["calm", {"face": "happy", "say": "two"}])
        self.assertEqual((fly["slip"], fly["grab"], [f["pose"] for f in fly["faces"]]), (1.0, 2.3, ["hang", "hang"]))
        sounds = photoreel.scene_props({"kind": "helicopter", "says": "one two three four", "outfit": "spy", "faces": ["calm"]}, placed, assets, {}, "Scene 1")[1]
        self.assertEqual(sounds, [("helicopter:6.00", 0.0, 0.26)])                                         # the rotor lasts the scene
        script("sfx/action.py", "helicopter", "--seconds", "3", "--out", "rotor.wav", cwd=self.dir)
        self.assertAlmostEqual(probe_audio(self.dir / "rotor.wav")[2], 3.0, places=2)
        import numpy as np
        with wave.open(str(self.dir / "rotor.wav")) as w:
            loud = np.abs(np.frombuffer(w.readframes(w.getnframes()), "<i2").astype(float))[48000:96000].reshape(-1, 480).mean(axis=1)
        beat = np.abs(np.fft.rfft(loud - loud.mean()))
        self.assertIn(int(np.argmax(beat)), (11, 22))                                                       # 11 chops a second
        sounds = photoreel.scene_props({"kind": "fuse", "says": "one two three four", "title": "T", "at": "three", "faces": ["other"]}, placed, assets, {}, "Scene 1")[1]
        self.assertEqual(sounds[0], ("fuse:2.00", 0.0, 0.36))                                               # it burns until the word
        script("sfx/action.py", "fuse", "--seconds", "2", "--out", "fuse.wav", cwd=self.dir)
        with wave.open(str(self.dir / "fuse.wav")) as w:
            loud = np.abs(np.frombuffer(w.readframes(w.getnframes()), "<i2").astype(float)).reshape(-1, 480).mean(axis=1)
        self.assertEqual(int(np.argmax(np.diff(loud) > 3000)) + 1, 200)                                      # and the boom is on it
        names = lambda **scene: [q[0] for q in photoreel.scene_props({"says": "one two three four", "faces": ["calm"], **scene}, placed, assets, {}, "Scene 1")[1]]
        self.assertIn("lasers:6.00", names(kind="lasers", outfit="spy", stop="three"))
        self.assertIn("ticking:2.90", names(kind="countdown", cut="four"))                                  # it stops when the wire is cut
        driving = photoreel.scene_props({"kind": "drive", "says": "one two three four", "signs": ["A"], "brake": "four", "faces": ["calm"]}, placed, assets, {}, "Scene 1")[1]
        self.assertEqual([q[:2] for q in driving], [("car:3.00", 0.0), ("screech:0.55", 3.0)])               # the engine stops when it brakes
        self.assertLess({"ding:1.00", "doors:0.85", "descent:3.15"}, set(names(kind="lift", close="three", shout="HELP")))    # shut at 2.85 of 6
        self.assertIn("rubber:0.42", names(kind="mask", pull="two", under="happy"))
        for name, long in (("lasers", 2.0), ("ticking", 2.0), ("rubber", 2.6), ("car", 2.0), ("screech", 2.0), ("ding", 2.0), ("doors", 2.4), ("descent", 2.0), ("water", 2.0), ("chime", 2.0), ("fireworks", 2.0),
                           ("wind", 2.0), ("fire", 2.0), ("thump", 2.0)):
            script("sfx/action.py", name, "--seconds", "2", "--out", f"{name}.wav", cwd=self.dir)
            self.assertAlmostEqual(probe_audio(self.dir / f"{name}.wav")[2], long, places=2)
        lasers = props(kind="lasers", outfit="spy", stop="three", faces=["calm"])
        self.assertEqual((lasers["stop"], lasers["faces"][0]["pose"]), (2.0, "star"))
        count = props(kind="countdown", cut="four", wires=["A", "B"], faces=["calm"])
        self.assertEqual((count["cut"], count["seconds"]), (3.0, 10))
        self.assertEqual(props(kind="mask", pull="two", under="happy", faces=["calm"])["pull"], 1.0)
        self.assertEqual(props(kind="fuse", title="T", at="two", faces=["other"])["at"], 1.0)                # the photos, not the doll
        for scene, message in (({"kind": "helicopter", "faces": [{"face": "calm", "pose": "stand"}]}, '"hang" pose'),
                               ({"kind": "helicopter", "outfit": "spy", "shout": "A", "faces": ["calm"]}, '"slip"'),
                               ({"kind": "mask", "pull": "two", "under": "other", "faces": ["calm"]}, "no face called"),
                               ({"kind": "countdown", "cut": "two", "wires": ["A"], "faces": ["calm"]}, "two labels"),
                               ({"kind": "lift", "faces": ["calm"]}, '"close"'), ({"kind": "walk", "faces": ["other"]}, "no photo called"),
                               ({"kind": "walk", "faces": [{"face": "calm", "pose": "dance"}]}, "no pose called"),
                               ({"kind": "drive", "stop": "STOP", "faces": ["calm"]}, '"brake"'),
                               ({"kind": "lift", "close": "two", "outfit": "party", "faces": ["calm"]}, "no outfit called"),
                               ({"kind": "change", "at": "two", "before": {"outfit": "work"}, "faces": [{"face": "calm", "pose": "wave"}]}, "no pose called"),
                               ({"kind": "walk", "place": "beach", "faces": ["calm"]}, "home, street"),
                               ({"kind": "bed", "faces": [{"face": "calm", "look": "work"}]}, "faces of its own"),
                               ({"kind": "change", "at": "two", "faces": ["calm"]}, "different outfits")):
            with self.assertRaises(SystemExit) as c:
                props(**scene)
            self.assertIn(message, str(c.exception))
        assets["doll"] = None
        with self.assertRaises(SystemExit) as c:
            props(kind="walk", faces=["calm"])
        self.assertIn("paperdoll.py", str(c.exception))
        tsx = (PHOTO_SCRIPTS / "remotion" / "PhotoReel.tsx").read_text("utf-8")
        for kind in photoreel.KINDS:
            self.assertRegex(tsx, rf"\b{kind}: [A-Z]")

    def test_99d6_paper_doll_everyday_scenes_follow_the_words(self):
        sys.path.insert(0, str(PHOTO_SCRIPTS))
        import photoreel
        doll = {"size": [760, 1560], "neck": [380, 560], "foot": 1505, "faces": ["calm", "happy"], "poses": ["stand", "hips"], "hands": [], "walk": ["stand"],
                "outfits": {"work": {"poses": ["stand", "hips"]}, "home": {"poses": ["stand"]}, "gala": {"poses": ["stand"], "ownFaces": True}}}
        assets = {"names": [], "doll": doll}
        placed = {"words": [[w, i * 1.0, i * 1.0 + 0.5] for i, w in enumerate("one two this this four".split())], "from": 0.0, "to": 8.0}

        def both(language="es", **scene):
            return photoreel.scene_props({"says": "one two this this four", "faces": ["calm"], **scene}, placed, assets, {"language": language}, "Scene 1")

        def props(**scene):
            return both(**scene)[0]
        shower, sounds = both(kind="shower", outfit="home", out="this", title="NEW")
        self.assertEqual((shower["out"], shower["outfit"], shower["before"], shower["title"]), (2.0, "home", "", "NEW"))
        self.assertIn(("water:2.00", 0.0, 0.16), sounds)                                                     # it stops when the curtain opens
        call = props(kind="call", outfit="work", legs="home", open="two")
        self.assertEqual((call["open"], call["outfit"], call["legs"]), (1.0, "work", "home"))
        # the same word twice: each outfit takes the one after the outfit before it
        looks = props(kind="fitting", looks=[{"outfit": "work", "say": "this", "score": 5}, {"outfit": "gala", "say": "this", "score": "10"}])["looks"]
        self.assertEqual(looks, [{"outfit": "work", "at": 2.0, "score": "5"}, {"outfit": "gala", "at": 3.0, "score": "10"}])
        shop = props(kind="shop", items=[{"item": "serum", "say": "two", "price": 24.9}, "cream"], at="four", shout="OH")
        self.assertEqual([(q["item"], q["price"]) for q in shop["items"]], [("serum", 24.9), ("cream", 0)])
        self.assertTrue(shop["items"][0]["at"] == 1.0 and shop["items"][1]["at"] < shop["at"] == 4.0)
        self.assertEqual((shop["comma"], both("en", kind="shop", items=["cream"])[0]["comma"]), (True, False))     # 24,90 or 24.90
        box = props(kind="unboxing", open="two", items=["cream", {"item": "spf", "say": "one"}, {"item": "serum", "say": "four", "text": "S"}])["items"]
        self.assertEqual([(q["item"], q["at"], q["text"]) for q in box], [("cream", 1.08, ""), ("spf", 1.08, ""), ("serum", 4.0, "S")])   # never before it opens
        split = props(kind="split", at="two", before={"label": "A"}, after={"look": "gala", "label": "B"})
        self.assertEqual((split["at"], split["before"]["look"], split["after"]), (1.0, "", {"outfit": "", "look": "gala", "label": "B"}))
        self.assertEqual(props(kind="coffee", wake="four")["wake"], 4.0)
        run_ = props(kind="treadmill", points=[{"text": "A", "say": "two"}, "B"], at="four")
        self.assertEqual((run_["points"][0]["at"], run_["at"]), (1.0, 4.0))
        self.assertIsNone(props(kind="treadmill", points=["A"])["at"])
        dinner = props(kind="dinner", bill="two", total="87")
        self.assertEqual((dinner["bill"], dinner["total"], dinner["label"]), (1.0, "87", ""))
        sofa, sounds = both(kind="sofa", late="four")
        self.assertEqual((sofa["start"], sofa["end"], sofa["late"]), (22 * 60, 26 * 60, 4.0))                 # past midnight
        self.assertIn("ticking:3.60", [q[0] for q in sounds])
        self.assertEqual(props(kind="sofa", late="four", start="9:30", end="11:00")["end"], 660)
        for scene, message in (({"kind": "shower"}, '"out"'), ({"kind": "call", "open": "two", "outfit": "work", "legs": "work"}, "different outfits"),
                               ({"kind": "call", "open": "two", "outfit": "home", "legs": "work"}, '"hips"'),
                               ({"kind": "fitting", "looks": [{"outfit": "work", "say": "one"}]}, "two to six"),
                               ({"kind": "fitting", "looks": [{"outfit": "party", "say": "one"}, {"say": "two"}]}, "no outfit called"),
                               ({"kind": "shop", "items": ["car"]}, '"item" is one of'), ({"kind": "shop", "items": ["cream"] * 7}, "room for 6"),
                               ({"kind": "shop", "items": ["cream"], "shout": "OH"}, '"at"'),
                               ({"kind": "split", "at": "two"}, "need a different"), ({"kind": "split", "at": "two", "after": {"look": "work"}}, "faces of its own"),
                               ({"kind": "treadmill", "points": list("ABCDE")}, "up to four"), ({"kind": "dinner", "bill": "two"}, '"total"'),
                               ({"kind": "sofa", "late": "two", "end": "25:00"}, "is a time")):
            with self.assertRaises(SystemExit) as c:
                props(**scene)
            self.assertIn(message, str(c.exception))

    def test_99d7_paper_doll_editor_scenes_follow_the_words(self):
        sys.path.insert(0, str(PHOTO_SCRIPTS))
        import photoreel
        doll = {"size": [760, 1560], "neck": [380, 560], "foot": 1505, "faces": ["calm"], "poses": ["stand"], "hands": [], "walk": ["stand"], "outfits": {}}
        placed = {"words": [[w, i * 1.0, i * 1.0 + 0.5] for i, w in enumerate("one two this this four".split())], "from": 0.0, "to": 8.0}

        def both(language="es", **scene):
            return photoreel.scene_props({"says": "one two this this four", "faces": ["calm"], **scene}, placed, {"names": [], "doll": doll}, {"language": language}, "Scene 1")

        def props(**scene):
            return both(**scene)[0]
        line, sounds = both(kind="timeline", clips=["A", {"text": "EH", "say": "this"}, "B", {"text": "UM", "say": "this"}], long="1:05", short="0:20")
        self.assertEqual([q["at"] for q in line["clips"]], [None, 2.0, None, 3.0])                         # the same word twice, in order
        self.assertEqual((line["long"], line["short"]), (65, 20))
        self.assertEqual([q[1] for q in sounds if q[0] == "shutter"], [2.0, 3.0])
        ask = props(kind="prompt", message="cut it", send="two")
        self.assertEqual((ask["send"], ask["message"], ask["who"]), (1.0, "cut it", "Claude"))
        takes = props(kind="takes", takes=[{"number": 1, "say": "this"}, {"number": 27, "say": "this"}], good="four", title="YES")
        self.assertEqual((takes["takes"], takes["good"]), ([{"number": "1", "at": 2.0}, {"number": "27", "at": 3.0}], 4.0))
        bar, sounds = both(kind="rendering", label="EXPORT", stuck="two", done="four")
        self.assertEqual((bar["stuck"], bar["done"]), (1.0, 4.0))
        self.assertIn(("ticking:2.80", 1.2, 0.16), sounds)                                                 # until it is done
        self.assertIsNone(props(kind="rendering", label="EXPORT", stuck="two")["done"])
        crash = props(kind="crash", crash="two", message="NO", back="four", title="YES")
        self.assertEqual((crash["crash"], crash["back"]), (1.0, 4.0))
        grade = props(kind="grade", at="two", before="A", after="B", text="C")
        self.assertEqual((grade["at"], grade["before"], grade["after"], grade["text"]), (1.0, "A", "B", "C"))
        green = props(kind="greenscreen", places=[{"place": "paris", "say": "this"}, {"place": "moon", "say": "this", "text": "M"}])["places"]
        self.assertEqual([(q["place"], q["at"], q["text"]) for q in green], [("paris", 2.0, ""), ("moon", 3.0, "M")])
        self.assertEqual(props(kind="nocamera", away="two")["away"], 1.0)
        client = props(kind="client", messages=[{"text": "bigger", "say": "one"}, {"text": "smaller", "say": "two"}])
        self.assertEqual(client["files"], ["final.mp4", "final_v2.mp4", "final_v3.mp4"])
        viral = props(kind="viral", at="two", end=5000)
        self.assertEqual((viral["at"], viral["start"], viral["end"], viral["comma"]), (1.0, 3, 5000, True))
        self.assertFalse(both("en", kind="viral", at="two", end=5000)[0]["comma"])                         # 5.000 or 5,000
        drawn = (PHOTO_SCRIPTS / "remotion" / "PhotoReel.tsx").read_text("utf-8")
        for together in ("list", "clips", "points", "items"):                                              # texts seen together share one size
            self.assertIn(f"fitAll({together}.map((q) => q.text)", drawn)
        for place in photoreel.BACKDROPS:
            self.assertIn(f"  {place}: (t) =>", drawn)
        for scene, message in (({"kind": "timeline", "clips": ["A", "B", "C"]}, "three to six clips"),
                               ({"kind": "timeline", "clips": ["A", "B", {"text": "C", "say": "one"}], "long": "90"}, "is a length"),
                               ({"kind": "prompt", "message": "x" * 61, "send": "two"}, "60 at most"),
                               ({"kind": "takes", "takes": [{"number": 1}]}, '"say"'), ({"kind": "takes", "takes": [{"say": "one"}], "title": "A"}, '"good"'),
                               ({"kind": "rendering", "label": "A", "stuck": "four", "done": "two"}, 'after "stuck"'),
                               ({"kind": "crash", "crash": "two", "message": "A", "back": "four"}, 'needs a "title"'),
                               ({"kind": "greenscreen", "places": [{"place": "mars", "say": "one"}]}, "paris, beach"),
                               ({"kind": "client", "messages": [{"text": "A", "say": "one"}] * 5}, "1 to 4"),
                               ({"kind": "viral", "at": "two", "end": 2}, "whole numbers"), ({"kind": "nocamera"}, '"away"')):
            with self.assertRaises(SystemExit) as c:
                props(**scene)
            self.assertIn(message, str(c.exception))

    def test_99d8_paper_doll_beauty_and_new_year_scenes_follow_the_words(self):
        sys.path.insert(0, str(PHOTO_SCRIPTS))
        import photoreel
        doll = {"size": [760, 1560], "neck": [380, 560], "foot": 1505, "faces": ["calm"], "poses": ["stand"], "hands": [], "walk": ["stand"],
                "outfits": {"gala": {"poses": ["stand"], "hands": [], "walk": ["stand"], "ownFaces": True}, "plain": {"poses": ["stand"], "hands": [], "walk": ["stand"]}}}
        placed = {"words": [[w, i * 1.0, i * 1.0 + 0.5] for i, w in enumerate("one two this this four".split())], "from": 0.0, "to": 8.0}

        def both(**scene):
            return photoreel.scene_props({"says": "one two this this four", "faces": ["calm"], **scene}, placed, {"names": [], "doll": doll}, {"language": "es"}, "Scene 1")

        def props(**scene):
            return both(**scene)[0]
        cream, serum = {"item": "cream", "text": "A", "say": "this"}, {"item": "serum", "text": "B", "say": "this"}
        mask, sounds = both(kind="facemask", ring="two", shout="DING")
        self.assertEqual((mask["ring"], mask["shout"]), (1.0, "DING"))
        self.assertIn("ding:1.00", [q[0] for q in sounds])
        self.assertIsNone(props(kind="facemask")["ring"])
        routine = props(kind="routine", steps=[cream, serum], night=True)
        self.assertEqual(([(q["item"], q["at"]) for q in routine["steps"]], routine["night"]), ([("cream", 2.0), ("serum", 3.0)], True))
        self.assertEqual(props(kind="shield", block="two")["block"], 1.0)
        scales = props(kind="balance", left={"item": "cream", "price": 60}, right={"item": "serum", "price": "9 €"}, at="four", winner="right")
        self.assertEqual((scales["left"]["price"], scales["right"]["price"], scales["winner"], scales["at"]), ("60", "9 €", "right", 4.0))
        podium = props(kind="podium", places=[{**cream, "say": "one"}, {**serum, "say": "two"}, {"item": "spf", "text": "C", "say": "four"}])["places"]
        self.assertEqual([q["at"] for q in podium], [0.0, 1.0, 4.0])
        label = props(kind="magnifier", item="serum", name="S", points=[{"text": "A", "say": "one"}, {"text": "B", "mark": "no", "say": "two"}])
        self.assertEqual([q["mark"] for q in label["points"]], ["yes", "no"])
        old = props(kind="expired", open="this", items=[{**cream, "text": 2019}, {**serum, "say": "four"}])
        self.assertEqual([(q["text"], q["at"]) for q in old["items"]], [("2019", 2.25), ("B", 4.0)])          # after the drawer opens
        case = props(kind="suitcase", items=["cream", "serum"], close="this", burst="four")
        self.assertEqual((case["close"], case["burst"]), (2.0, 4.0))
        self.assertTrue(all(q["at"] < case["close"] for q in case["items"]))
        wheel = props(kind="wheel", options=[{"text": "A"}, {"text": "B", "look": "gala", "outfit": "gala"}], stop="four", result="B")
        self.assertEqual((wheel["result"], wheel["stop"], wheel["options"][1]["look"]), (1, 4.0, "gala"))
        live = props(kind="live", label="LIVE", questions=[{"name": "Ana", "text": "Hi", "say": "two"}], end=1340)
        self.assertEqual((live["questions"][0]["at"], live["end"]), (1.0, 1340))
        grapes, sounds = both(kind="grapes", start="one", twelve="four")
        strokes = [q[1] for q in sounds if q[0].startswith("chime:")]
        self.assertIn(("fireworks:3.88", 4.12, 0.34), sounds)                                                # to the end of the scene
        self.assertEqual((len(strokes), strokes[0], round(strokes[-1], 3)), (12, 0.0, 4.0))                    # twelve, the last on its word
        year, sounds = both(kind="newyear", at="two", year=2027)
        self.assertIn("fireworks:6.95", [q[0] for q in sounds])
        self.assertEqual((year["old"], year["year"], year["at"]), (2026, 2027, 1.0))
        goals = props(kind="resolutions", title="T", points=[{"text": "A", "say": "one"}, {"text": "B", "mark": "no", "say": "two"}])["points"]
        self.assertEqual([(q["at"], q["until"]) for q in goals], [(0.0, 0.75), (1.0, 1.75)])
        drawn = (PHOTO_SCRIPTS / "remotion" / "PhotoReel.tsx").read_text("utf-8")
        for kind in "facemask routine shield balance podium magnifier expired suitcase wheel live grapes newyear resolutions".split():
            self.assertIn(f" {kind}: ", drawn[drawn.index("const DRAW: "):])
        for scene, message in (({"kind": "facemask", "shout": "A"}, '"ring"'), ({"kind": "routine", "steps": [cream]}, "2 to 5"),
                               ({"kind": "routine", "steps": [cream, {"item": "soap", "say": "four"}]}, "lipstick"),
                               ({"kind": "balance", "left": cream, "right": serum, "at": "two"}, "left or right"),
                               ({"kind": "podium", "places": [cream, serum]}, "3"),
                               ({"kind": "magnifier", "item": "serum", "points": [{"text": "A", "mark": "maybe", "say": "one"}]}, "yes, no or ask"),
                               ({"kind": "suitcase", "items": ["cream"], "close": "four", "burst": "one"}, 'after "close"'),
                               ({"kind": "wheel", "options": [{"text": "A"}, {"text": "B"}], "stop": "two", "result": "C"}, "one option"),
                               ({"kind": "wheel", "options": [{"text": "A"}, {"text": "B", "look": "plain"}], "stop": "two", "result": "A"}, "own-faces"),
                               ({"kind": "grapes", "start": "four", "twelve": "one"}, 'after "start"')):
            with self.assertRaises(SystemExit) as c:
                props(**scene)
            self.assertIn(message, str(c.exception))

    def test_99d9_paper_doll_cabin_and_beauty_shop_scenes_follow_the_words(self):
        sys.path.insert(0, str(PHOTO_SCRIPTS))
        import photoreel
        doll = {"size": [760, 1560], "neck": [380, 560], "foot": 1505, "faces": ["calm"], "poses": ["stand"], "hands": [], "walk": ["stand"], "outfits": {}}
        placed = {"words": [[w, i * 1.0, i * 1.0 + 0.5] for i, w in enumerate("one two this this four".split())], "from": 0.0, "to": 8.0}

        def both(**scene):
            return photoreel.scene_props({"says": "one two this this four", "faces": ["calm"], **scene}, placed, {"names": [], "doll": doll}, {"language": "es"}, "Scene 1")

        def props(**scene):
            return both(**scene)[0]
        cabin, sounds = both(kind="cabin", fall="four", name="N")
        self.assertEqual((cabin["fall"], cabin["name"]), (4.0, "N"))
        self.assertIn(("thump:0.60", 4.0, 0.4), sounds)
        self.assertIsNone(props(kind="cabin")["fall"])
        self.assertIn(("fire:7.00", 1.0, 0.2), both(kind="fireplace", light="two")[1])                      # from the word to the end
        ice = props(kind="frozen", freeze="two", thaw="four", item="cream")
        self.assertEqual((ice["freeze"], ice["thaw"], ice["item"]), (1.0, 4.0, "cream"))
        man = props(kind="snowman", parts=[{"what": "nose", "say": "this"}, {"what": "lips", "say": "this"}])
        self.assertEqual([(q["what"], q["at"]) for q in man["parts"]], [("nose", 2.0), ("lips", 3.0)])
        self.assertEqual(props(kind="sled", crash="four")["crash"], 4.0)
        self.assertEqual(props(kind="snowedin", open="two")["open"], 1.0)
        shop = props(kind="storefront", name="SHOP", open="two")
        self.assertEqual((shop["name"], shop["open"]), ("SHOP", 1.0))
        arm = props(kind="swatches", shades=[{"text": "A", "color": "#c8102e", "say": "this"}, {"text": "B", "color": "#c08070", "say": "this"}], at="four", pick="B")
        self.assertEqual((arm["pick"], arm["at"], [q["at"] for q in arm["shades"]]), (1, 4.0, [2.0, 3.0]))
        self.assertEqual(props(kind="perfumes", sprays=["one", "this", "this"])["sprays"], [0.0, 2.0, 3.0])
        bill, sounds = both(kind="receipt", items=[{"text": "A", "price": 25, "say": "one"}], at="four", total=25)
        self.assertEqual((bill["items"][0]["price"], bill["total"], bill["at"]), ("25", "25", 4.0))
        self.assertIn("cash", [q[0] for q in sounds])
        self.assertEqual([q["at"] for q in props(kind="bags", bags=[{"text": "A", "say": "one"}, {"text": "B", "say": "two"}])["bags"]], [0.0, 1.0])
        self.assertEqual(props(kind="soldout", item="lipstick", gone="four", title="T")["gone"], 4.0)
        drawn = (PHOTO_SCRIPTS / "remotion" / "PhotoReel.tsx").read_text("utf-8")
        for kind in "cabin fireplace frozen snowman sled snowedin storefront swatches perfumes receipt bags soldout".split():
            self.assertIn(f" {kind}: ", drawn[drawn.index("const DRAW: "):])
        for part in photoreel.SNOWMAN:
            self.assertIn(f'{{part("{part}"', drawn)
        for scene, message in (({"kind": "frozen", "freeze": "four", "thaw": "two", "item": "cream"}, 'after "freeze"'),
                               ({"kind": "snowman", "parts": [{"what": "wig", "say": "one"}]}, "body, head"),
                               ({"kind": "snowman", "parts": [{"what": "nose", "say": "one"}, {"what": "head", "say": "two"}]}, "before the nose"),
                               ({"kind": "swatches", "shades": [{"text": "A", "color": "red", "say": "one"}]}, "#c8102e"),
                               ({"kind": "swatches", "shades": [{"text": "A", "color": "#c8102e", "say": "one"}], "at": "two", "pick": "B"}, "one shade"),
                               ({"kind": "perfumes", "sprays": ["one"]}, "2 to 5"),
                               ({"kind": "receipt", "items": [{"text": "A", "say": "four"}], "at": "one", "total": 1}, "after the last item"),
                               ({"kind": "soldout", "item": "soap", "gone": "two", "title": "T"}, "lipstick")):
            with self.assertRaises(SystemExit) as c:
                props(**scene)
            self.assertIn(message, str(c.exception))

    def test_99d10_paper_doll_tries_colours_on_from_the_app_to_the_shop(self):
        sys.path.insert(0, str(PHOTO_SCRIPTS))
        import photoreel
        doll = {"size": [760, 1560], "neck": [380, 560], "foot": 1505, "faces": ["calm"], "poses": ["stand"], "hands": [], "walk": ["stand"], "outfits": {}, "paint": {"calm": {}}}
        placed = {"words": [[w, i * 1.0, i * 1.0 + 0.5] for i, w in enumerate("one two this this four".split())], "from": 0.0, "to": 8.0}

        def props(made=doll, **scene):
            return photoreel.scene_props({"says": "one two this this four", "faces": ["calm"], **scene}, placed, {"names": [], "doll": made}, {"language": "es"}, "Scene 1")[0]
        order = {"kind": "shopapp", "name": "S", "button": "B", "done": "D", "items": [{"item": "cream", "text": "A", "price": 9, "say": "this"}, {"item": "serum", "text": "B", "say": "this"}]}
        app = props(**order, order="four")
        self.assertEqual(([(q["item"], q["price"], q["at"]) for q in app["items"]], app["order"]), ([("cream", "9", 2.0), ("serum", "", 3.0)], 4.0))
        pick = props(kind="pickup", name="S", number=27, wait="W", ready="four", label="L")
        self.assertEqual((pick["number"], pick["ready"]), ("27", 4.0))
        shades = [{"text": "A", "lips": "#c8102e", "say": "one"}, {"text": "B", "lips": "#c8102e", "lids": "#2563ff", "say": "two", "mark": "no"}]
        seen = props(kind="mirror", shades=shades)["shades"]
        self.assertEqual([(q["dot"], q["mark"], q["at"]) for q in seen], [("#c8102e", "yes", 0.0), ("#2563ff", "no", 1.0)])
        self.assertNotIn("mark", props(kind="appshade", shades=shades)["shades"][0])
        dream = props(kind="imagine", name="S", shades=[{**shades[0], "price": 25}, {**shades[1], "item": "blush"}])
        self.assertEqual(([(q["item"], q["price"]) for q in dream["shades"]], dream["dream"], dream["name"]), ([("lipstick", "25"), ("blush", "")], "calm", "S"))
        both = props(kind="reality", at="two", left={"label": "A", "lips": "#c8102e"}, right={"label": "B", "skin": "#e8812f"})
        self.assertEqual((both["at"], both["left"]["lips"], both["right"]["skin"]), (1.0, "#c8102e", "#e8812f"))
        wipe = props(kind="wipe", color="#d81b52", rubs=["this", "this"])
        self.assertEqual((wipe["color"], wipe["rubs"]), ("#d81b52", [2.0, 3.0]))
        paid = {"kind": "checkout", "name": "S", "price": 25, "pay": "two", "label": "L"}
        till = props(**paid, wears={"lips": "#b4506a"}, follow={"big": "F", "handle": "@x"})
        self.assertEqual((till["price"], till["pay"], till["wears"]["lips"], till["follow"]["at"]), ("25", 1.0, "#b4506a", 5.15))
        self.assertIsNone(props(**paid, made={**doll, "paint": {}})["wears"])
        drawn = (PHOTO_SCRIPTS / "remotion" / "PhotoReel.tsx").read_text("utf-8")
        for kind in "shopapp pickup appshade imagine mirror reality wipe checkout".split():
            self.assertIn(f" {kind}: ", drawn[drawn.index("const DRAW: "):])
        for scene, message in (({**order, "order": "one"}, "after the last thing"), ({"kind": "mirror", "shades": [{"text": "A", "say": "one"}]}, "each shade needs a colour"),
                               ({"kind": "imagine", "shades": shades, "dream": "sad"}, "one of the doll's faces"), ({"kind": "wipe", "color": "red", "rubs": ["one"]}, "#c8102e"),
                               ({"kind": "wipe", "made": {**doll, "paint": {}}, "color": "#d81b52", "rubs": ["one"]}, "make it again")):
            with self.assertRaises(SystemExit) as c:
                props(**scene)
            self.assertIn(message, str(c.exception))

    def test_99e_voiceless_takes_from_a_phone_stay_upright_and_lose_hdr(self):
        folder = self.dir / "quickcuts_phone"
        folder.mkdir(exist_ok=True)
        # A vertical phone take is stored sideways with a rotation flag; iPhones also record HDR (HLG) by default.
        run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "testsrc=s=320x180:r=25:d=2", "-pix_fmt", "yuv420p",
             folder / "flat.mp4"])
        run(["ffmpeg", "-v", "error", "-y", "-display_rotation", "90", "-i", folder / "flat.mp4", "-c", "copy",
             folder / "phone.mp4"])
        run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "testsrc=s=180x320:r=25:d=2", "-vf",
             "format=yuv420p,setparams=color_primaries=bt2020:color_trc=arib-std-b67:colorspace=bt2020nc",
             "-c:v", "libx264", folder / "hdr.mp4"])
        script("quickcuts.py", "plan", "phone.mp4", "hdr.mp4", "--opener", "0", cwd=folder)
        out = script("quickcuts.py", "build", "quickcuts.json", cwd=folder)
        info = run(["ffprobe", "-v", "error", "-select_streams", "v", "-show_entries",
                    "stream=width,height,r_frame_rate,color_transfer", "-of", "default=nw=1", "quickcuts.mp4"],
                   cwd=folder)
        self.assertIn("width=180\n", info)                 # upright, not sideways
        self.assertIn("height=320", info)
        self.assertIn("r_frame_rate=25/1", info)           # the footage's own frame rate
        if "HDR NOT converted" not in out:                 # an FFmpeg without zscale says so instead
            self.assertIn("color_transfer=bt709", info)

    def test_99d_cutout_presenter_reel_is_timed_to_the_voice(self):
        folder = self.dir / "stickerreel"
        (folder / "vo").mkdir(parents=True, exist_ok=True)
        (folder / "transcript").mkdir(exist_ok=True)
        for name, secs, words in (("a", 2.0, [("Hola", 0.1, 0.4), ("pausas.", 0.6, 1.0)]),
                                  ("b", 3.0, [("Antes", 0.1, 0.4), ("moletillas", 0.5, 1.1), ("subtítulos", 1.4, 2.0)]),
                                  ("c", 1.5, [("Sígueme", 0.1, 0.8)])):
            run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", f"sine=f=300:d={secs}", folder / "vo" / f"{name}.wav"])
            (folder / "transcript" / f"{name}.json").write_text(json.dumps({"segments": [{"words": [
                {"word": " " + w, "start": a, "end": b} for w, a, b in words]}]}), "utf-8")
        spec = {"handle": "@x", "fixes": {"moletillas": "muletillas"}, "scenes": [
            {"bg": "lilac", "face": "img/me/face1.png", "lines": ["vo/a.wav"], "items": [
                {"kind": "emoji", "e": "x", "at": 0.25}, {"kind": "tape", "text": "T", "say": "pausas", "offset": 0.1}]},
            {"bg": "pink", "lines": ["vo/b.wav", "vo/c.wav"], "items": [
                {"kind": "checklist", "title": "t", "rows": [{"text": "M", "say": "muletillas"}, {"text": "S", "say": "subt"}]},
                {"kind": "chat", "user": "Hi", "reply": "ok", "at": 1.0, "sfx": "none"}]}],
            "end": {"bg": "lilac", "items": [{"kind": "button", "text": "Go", "doneText": "Done", "doneIn": 1.5, "at": 0.5}]}}
        (folder / "spec.json").write_text(json.dumps(spec), "utf-8")
        out = script("stickerreel.py", "build", "spec.json", "--out", "props.json", cwd=folder)
        self.assertIn("3 scenes", out)
        props = json.loads((folder / "props.json").read_text("utf-8"))
        first, second, end = props["scenes"]
        # lead 0.4 s: the first line starts at 0.4, so "pausas." is said at 0.4 + 0.6
        tape = next(i for i in first["items"] if i["kind"] == "tape")
        self.assertAlmostEqual(tape["at"], 0.4 + 0.6 + 0.1, places=2)
        self.assertAlmostEqual(first["items"][0]["at"], 0.25, places=2)              # "at" is from the scene's start
        # line b starts after a (2.0 s) and a 0.6 s gap: 3.0; the words of c follow b after 0.35 s
        rows = next(i for i in second["items"] if i["kind"] == "checklist")["rows"]
        self.assertAlmostEqual(rows[0]["at"], 3.0 + 0.5, places=2)
        self.assertAlmostEqual(rows[1]["at"], 3.0 + 1.4, places=2)
        words = [w["w"] for w in props["words"]]
        self.assertIn("muletillas", words)                                             # the transcriber's typo is repaired
        self.assertNotIn("moletillas", words)
        self.assertAlmostEqual(second["from"], 3.0 - 0.1, places=2)
        self.assertFalse(end.get("captions", True))                                    # the end card has no captions
        button = end["items"][0]
        self.assertAlmostEqual(button["doneAt"] - button["at"], 1.5, places=2)
        self.assertAlmostEqual(props["total"], end["to"], places=2)
        self.assertGreater(props["total"], end["from"] + 2.9)                          # held for end_hold
        self.assertTrue((folder / "audio.m4a").exists() and (folder / "voice.m4a").exists())
        self.assertAlmostEqual(probe_audio(folder / "audio.m4a")[2], props["total"], delta=0.2,
                               msg=f"audio.m4a is {probe_audio(folder / 'audio.m4a')[2]:.2f} s, voice.m4a is "
                                   f"{probe_audio(folder / 'voice.m4a')[2]:.2f} s, the reel {props['total']:.2f} s")
        # a sticker tied to a word nobody says is refused, naming the words
        spec["scenes"][0]["items"][1]["say"] = "nunca"
        (folder / "bad.json").write_text(json.dumps(spec), "utf-8")
        bad = subprocess.run([sys.executable, "-I", str(PHOTO_SCRIPTS / "stickerreel.py"), "build", "bad.json", "--out", "bad-props.json"],
                             cwd=folder, capture_output=True, text=True, encoding="utf-8")
        self.assertNotEqual(bad.returncode, 0)
        self.assertIn("nunca", bad.stderr + bad.stdout)
        tsx = (PHOTO_SCRIPTS / "remotion" / "StickerReel.tsx").read_text("utf-8")
        # an orbit: built with its sound, and refused when it can't be drawn
        orbit = {"kind": "orbit", "at": 0.2, "around": {"emoji": "x"}, "things": [{"image": "img/car.png", "turns": True}]}
        for change, scene, said in (({}, 1, None), ({"things": []}, 1, "at least one"), ({"around": "face"}, 1, 'no "face"'),
                                    ({"around": "face"}, 0, None), ({"around": {}}, 1, "a centre"), ({"turn": 0}, 1, "more than 0")):
            spec["scenes"][0]["items"], spec["scenes"][1]["items"] = [], []
            spec["scenes"][scene]["items"] = [{**orbit, **change}]
            (folder / "orbit.json").write_text(json.dumps(spec), "utf-8")
            done = subprocess.run([sys.executable, "-I", str(PHOTO_SCRIPTS / "stickerreel.py"), "build", "orbit.json", "--out",
                                   "orbit-props.json", "--audio", ""], cwd=folder, capture_output=True, text=True, encoding="utf-8")
            if said:
                self.assertIn(said, done.stderr)
            else:
                self.assertEqual(done.returncode, 0, done.stderr)
                made = json.loads((folder / "orbit-props.json").read_text("utf-8"))["scenes"][scene]
                self.assertAlmostEqual(made["items"][0]["at"], made["from"] + 0.2, places=2)
        self.assertIn('it.kind === "orbit"', tsx)
        for kind in ("emoji", "tape", "pill", "cross", "checklist", "chat", "phone", "button"):
            self.assertIn(f'case "{kind}"', tsx)
        voice = (PHOTO / "references" / "voice.md").read_text("utf-8")
        self.assertIn("about 4 seconds", voice)                                     # short voice lines
        self.assertIn("soft sound effects from the first", voice)
        self.assertIn("cutout-presenter.md", (PHOTO / "SKILL.md").read_text("utf-8"))
        try:
            from PIL import Image
        except ImportError:
            return
        import importlib.util
        spec_ = importlib.util.spec_from_file_location("presenter_cutout", SCRIPTS / "cutout.py")   # not cover/cutout.py
        cutout = importlib.util.module_from_spec(spec_)
        spec_.loader.exec_module(cutout)
        img = Image.new("RGBA", (40, 40), (200, 100, 50, 255))
        px = img.load()
        for x in range(40):
            for y in range(40):
                px[x, y] = (200, 100, 50, 80 if x < 5 else 255)                       # a faint, semi-transparent band
        sheet = Image.new("RGB", (300, 400), (250, 250, 250))                        # 2 x 3 pictures with light gutters
        colors = [(200, 30, 30), (30, 200, 30), (30, 30, 200), (200, 200, 30), (30, 200, 200), (200, 30, 200)]
        for n, color in enumerate(colors):
            c, r = n % 2, n // 2
            sheet.paste(Image.new("RGB", (120, 110), color), (c * 150 + 15, r * 133 + 12))
        cells = cutout.split_sheet(sheet, 2, 3)
        self.assertEqual(len(cells), 6)
        for cell, color in zip(cells, colors):                                         # reading order, gutters trimmed
            self.assertEqual(cell.getpixel((cell.size[0] // 2, cell.size[1] // 2)), color)
            self.assertLessEqual(abs(cell.size[0] - 120), 2)
            self.assertLessEqual(abs(cell.size[1] - 110), 2)
        sheet.save(folder / "sheet.png")
        script("cutout.py", "sheet.png", "--split", "2x3", "--split-only", "--out", "faces", cwd=folder)
        self.assertEqual(sorted(p.name for p in (folder / "faces").iterdir()), [f"sheet-{n}.png" for n in range(1, 7)])
        alpha = cutout.clean_alpha(img).split()[3]
        self.assertEqual(alpha.getpixel((1, 20)), 0)                                   # the stray band is gone
        self.assertEqual(alpha.getpixel((25, 20)), 255)                                # the person stays
        try:
            import cv2
            import numpy as np
            import scipy  # noqa: F401
        except ImportError:
            return
        rng = np.random.default_rng(3)                                                 # dark hair on a light wall
        art = np.full((800, 700, 4), (190, 188, 184, 0), np.uint8)
        body = np.zeros((800, 700), np.uint8)
        cv2.ellipse(body, (330, 400), (150, 260), 0, 0, 360, 255, -1)
        body[600:, 100:560] = 255
        clean = body > 0
        for y in range(300, 600, 24):                                                  # ragged ends, crumbs, a pinhole
            x = int(np.flatnonzero(body[y])[-1])
            cv2.line(body, (x - 4, y), (x + int(rng.integers(8, 26)), y + 3), 255, 9)
        cv2.circle(body, (610, 300), 6, 255, -1)
        cv2.circle(body, (330, 250), 2, 0, -1)
        cv2.line(body, (540, 640), (640, 420), 255, 12)                                # a brush in the hand
        art[body > 0] = (50, 35, 30, 255)
        rim = (body > 0) & (cv2.erode(body, np.ones((9, 9), np.uint8)) == 0)
        art[rim, :3] = (150, 146, 142)                                                 # the wall's tint on the edge
        done = np.asarray(cutout.clean_alpha(Image.fromarray(art)))
        rough = np.asarray(cutout.clean_alpha(Image.fromarray(art), smooth=False))
        turns = lambda a: sum(cv2.arcLength(c, True) for c in cv2.findContours(np.uint8(a[250:600, 330:520, 3] > 127), cv2.RETR_LIST,
                                                                             cv2.CHAIN_APPROX_NONE)[0])
        self.assertLess(turns(done), 0.8 * turns(rough))                               # one smooth line
        self.assertEqual(done[290:311, 600:621, 3].max(), 0)                            # the crumb is gone,
        self.assertEqual(done[250, 330, 3], 255)                                       # the hole is filled,
        self.assertGreater(done[460:475, 600:640, 3].max(), 200)                        # the brush stays,
        self.assertGreater((done[..., 3] > 127)[clean].mean(), 0.95)                   # and so does the person,
        self.assertEqual(done[799, 300, 3], 255)                                       # down to the frame's edge
        self.assertLess(done[..., :3][(done[..., 3] > 200) & clean].mean(), 60)          # with no wall left on them

    def test_99c_voiceless_takes_are_cut_to_three_seconds(self):
        folder = self.dir / "quickcuts"
        folder.mkdir(exist_ok=True)
        size = "s=320x180:r=30"
        # A: 4 s of a still picture, then 3 s of movement. B: 2 s. C: 5 s of movement, with sound.
        run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", f"color=c=gray:{size}:d=4", "-f", "lavfi", "-i",
             f"testsrc={size}:d=3", "-filter_complex", "[0:v][1:v]concat=n=2:v=1:a=0[v]", "-map", "[v]", "-pix_fmt",
             "yuv420p", folder / "a.mp4"])
        run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", f"testsrc={size}:d=2", "-pix_fmt", "yuv420p",
             folder / "b.mp4"])
        run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", f"testsrc={size}:d=5", "-f", "lavfi", "-i",
             "sine=f=440:d=5", "-shortest", "-pix_fmt", "yuv420p", "-c:a", "aac", folder / "c.mp4"])
        out = script("quickcuts.py", "plan", "a.mp4", "b.mp4", "c.mp4", cwd=folder)
        self.assertIn("none over 3 s", out)
        plan = json.loads((folder / "quickcuts.json").read_text("utf-8"))
        takes = plan["takes"]
        self.assertEqual([t["role"] for t in takes], ["opener", "take", "take", "take"])     # the last take opens it too
        self.assertTrue(all(t["length"] <= 3.0 + 0.05 for t in takes))
        self.assertEqual(takes[0]["file"], "c.mp4")
        self.assertAlmostEqual(takes[0]["length"], 2.0, places=2)
        self.assertAlmostEqual(takes[0]["start"], takes[3]["start"] + takes[3]["length"] - 2.0, places=2)
        a_take, b_take = takes[1], takes[2]
        self.assertGreaterEqual(a_take["start"], 3.5)              # skipped the still picture, kept the movement
        self.assertTrue(a_take["cut"])
        self.assertFalse(b_take["cut"])                            # already short: kept whole
        self.assertAlmostEqual(b_take["length"], 2.0, places=2)
        script("quickcuts.py", "build", "quickcuts.json", "--out", "draft.mp4", cwd=folder)
        frames, video_s, audio_s = probe("draft.mp4", folder)
        self.assertAlmostEqual(video_s, 2 + 3 + 2 + 3, delta=0.4)
        self.assertAlmostEqual(audio_s, video_s, delta=0.4)        # the take with no sound got silence
        plan["takes"][1]["length"] = 4.0                           # a plan with a long take is refused
        (folder / "long.json").write_text(json.dumps(plan), "utf-8")
        bad = subprocess.run([sys.executable, "-I", str(SCRIPTS / "quickcuts.py"), "build", "long.json"],
                             cwd=folder, capture_output=True, text=True)
        self.assertNotEqual(bad.returncode, 0)
        self.assertIn("longer than 3 s", bad.stderr)
        none = script("quickcuts.py", "plan", "a.mp4", "c.mp4", "--opener", "0", "--out", "n.json", cwd=folder)
        self.assertEqual(len(json.loads((folder / "n.json").read_text("utf-8"))["takes"]), 2)

    def test_93_filler_prompt_for_each_way_of_naming_a_language(self):
        sys.path.insert(0, str(SCRIPTS))
        try:
            import filler_prompts as fp
        finally:
            sys.path.remove(str(SCRIPTS))
        for name in ("es", "ES", "es_ES", "es-MX", "spanish", "Spanish (Spain)", "español"):
            self.assertEqual(fp.prompt_for(name), fp.PROMPTS["es"], name)
        self.assertEqual(fp.prompt_for("en_GB"), fp.PROMPTS["en"])
        for unknown in ("nl", "", None):                       # no prompt for the language: the neutral one
            self.assertEqual(fp.prompt_for(unknown), fp.DEFAULT)
        for lang, prompt in fp.PROMPTS.items():                 # each prompt is mostly fillers, in its own words
            self.assertEqual(len(lang), 2)
            self.assertGreaterEqual(prompt.count(","), 4, lang)
            self.assertNotEqual(prompt, fp.PROMPTS["en"] if lang != "en" else "", lang)

    def test_92_spanish_copies_keep_up_with_the_english(self):
        names = lambda t: set(re.findall(r"[\w/-]+\.py\b", t)) | set(re.findall(r"`([A-Z][a-z]+(?:[A-Z][a-z]+)+)`", t))
        en = (ROOT / "SKILL.md").read_text("utf-8")
        es = (REPO / "docs" / "es" / "SKILL.es.md").read_text("utf-8")
        self.assertEqual(names(en) - names(es), set(), "update docs/es/SKILL.es.md")
        menu = lambda t, head: re.findall(r"^- \*\*", t.split(head, 1)[1].split("\n## ", 1)[0], re.M)
        self.assertEqual(len(menu(en, "## What I can do")), len(menu(es, "## Qué puedo hacer")))

        def bullets(path, head):                     # What it does / Qué hace, one item per feature
            part = path.read_text("utf-8").split(head, 1)[1].split("\n## ", 1)[0]
            return re.findall(r"^- .*(?:\n  .*)*", part, re.M)
        en_items, es_items = bullets(REPO / "README.md", "## What it does"), bullets(REPO / "README.es.md", "## Qué hace")
        self.assertEqual(len(en_items), len(es_items), "README.es.md needs the same features as README.md")
        for e, s in zip(en_items, es_items):         # Spanish runs longer: a much shorter item missed an addition
            self.assertGreater(len(s), 0.85 * len(e), f"README.es.md is behind on: {e[:80]}")


if __name__ == "__main__":
    unittest.main(verbosity=2)
