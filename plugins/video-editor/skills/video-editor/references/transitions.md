# Big effects: snap change, rewind, freeze and pop-out, clones

Read this when the user wants their look, outfit or product to change on a snap (or as they cover the lens), or a video
that opens on the result and rewinds to the start, a freeze with their name or a product, or several of them in one shot.
One of them is enough for a video; the first two work together when the
rewind opens a video whose payoff is the snap change.

## The snap change

You snap your fingers and on that frame everything about you changes while the room stays still. It needs two takes.

**Before filming,** tell the user once, in a short list:
- phone on a tripod or a fixed stand, and don't touch it between takes (start and stop with a watch, a remote or the
  timer); exposure and focus locked (press and hold on the screen), the same light in both takes: away from a window if
  the change takes an hour;
- **take 1:** say the line, snap next to the face, hold still for a second. **Take 2,** with the new look: stand in the same
  place (a mark on the floor), the same hand in the same position, snap, then react and carry on;
- to cover the lens instead: end take 1 by bringing the palm to the lens until the picture is dark, and start take 2 with the palm on
  the lens and pull it away. This hides a camera that moved;
- a background with something on it (shelves, a picture, a door frame) lets the skill line the takes up; a bare wall doesn't.

**In the edit, before transcribing:**

1. Run `conform.py` on each take after the first (`references/cameras.md`, Two cameras).
2. `<face python> -I <skill>/scripts/snapchange.py find take1.mov take2.mov` finds the snap in the sound of each (`--by cover`
   finds the covered lens in the picture). More takes work the same way: a middle one starts and ends on a snap. **Look at
   `snap-check.png`:** the three frames before the change and the three after it. When it picked another noise, give the
   times: `--at <end of take 1> <start of take 2>`.
3. `<face python> -I <skill>/scripts/snapchange.py build --encoder "<in-between encoder from my-setup.md>"` writes
   `snapped.mov`. It lines the background up (with a small zoom), evens out a small change of light, and says what it did.
   Tell the user its WARN lines: a camera that moved too far or a very different light can't be hidden, and filming
   take 2 again is quicker than fighting it.
4. Use `snapped.mov` as the main recording from here on. The change is in `cuts.json` under `protect`; don't cut inside it.
   Look at the frames on each side of the change again in the finished video, after the retouch.

A soft `sparkle.wav` on the change is enough (`references/sound.md`); the snap itself is already heard, once.

## Result first, then rewind

The video opens on the finished result for a second, rewinds to the start like an old tape, and plays. Nothing extra to
film. It suits a transformation, a recipe, a drawing, a demonstration of an effect: anything where the end looks different
from the beginning. Don't use it when the two look the same, or when the first line is already a strong hook.

1. **When:** once the cut is final (after `drops.py`), before the draft, the retouch and the captions. Run it on the clean
   edit, never on a video with captions on it: they would rewind too.
2. **Pick the moment** with the user, from two or three frames near the end: the result clear, eyes open, nothing said to the
   camera yet. Then:
   `python -I <skill>/scripts/rewind.py clean.mp4 --result <seconds> --voice <leveled voice.wav> --transcript <cut voice.json>
   --encoder "<in-between encoder from my-setup.md>"` (`--say "<phrase>"` finds it in `captions.json`).
3. Go on with the files it writes: `clean-rw.mp4` in place of `clean.mp4`, the `-rw` voice, and the `-rw` transcript for
   `captions.py --on-cut`. **Everything else is later by the "shift" in `rewind.json`,** also what `cutplan.py to-output` says:
   add it to titles, product tags, emojis, zooms and sound effects.
4. **Put a title on the opening** ("Look at the end. This is how I did it"): it is silent for about 2 seconds. `--sound keep`
   leaves what is said over the result, if it makes sense alone. `--hold` (1 s) and `--back` (0.9 s) change the lengths;
   keep the two together under 2.5 s. `--look clean` is a plain rewind without the tape look.
5. **Check** the opening frame (it is also the first thing seen in the feed) and that the first word after the rewind is whole.

## Freeze and pop-out

On a gesture (pointing at the camera, holding a product up) everything stops: the room goes dark and grey, the speaker becomes
a cut-out with a white outline, and a name or a product and its price slams in. Then it all moves again. One normal take is
enough. Never guess a price.

1. **When:** in step 9, on `retouched.mp4` (or after the letters behind the speaker and the orbit, on their file), before the
   captions: they would freeze too. For the draft, run the same command on `clean.mp4`.
2. **Pick the moment** with the user: between two words, eyes open, the gesture complete, some room visible around them. Leave a
   short pause after the line that names it.
3. `<face python> -I <skill>/scripts/freeze.py retouched.mp4 --say "soy Sofía" --title "SOFÍA" --line "Makeup & IA"
   --font <brand font file> --accent-color "<accent>" --caption-top <caption area> --voice <leveled voice.wav> --transcript
   <cut voice.json> --encoder "<in-between encoder>" --check` writes `freeze-check.png`. Look at the hair, the hands and the
   label with the user, then run it without `--check`. The label goes beside the head, under the chin, or over the head when the
   face fills the picture; `--side` chooses.
4. **Rough hair or a missing hand?** `freeze.py still retouched.mp4 --at <the second it printed>` writes the frame;
   cut it out with `<cutout python> -I <skill>/scripts/cutout.py <still> --out cut/` (`references/setup.md`, Installing) without trimming it, and add `--cutout <file>`.
5. Go on with `freeze.mp4` and the `-fz` voice and transcript. **What comes after the freeze is later** by the "shift" in
   `freeze.json`; what comes before it isn't. The camera shutter and the pop are already in the sound (`--sound none` leaves
   them out). No captions during the freeze.

## Clones

Two to four of the same person in one shot, talking to each other ("me before coffee, me after").

**Before filming,** tell the user once: tripod, focus, exposure and white balance locked, light that doesn't change (no sun and
clouds); one take per clone, each in their own place, with a hand's width of empty wall between them that nobody enters, not even
with a shadow. Act the listening too: look at where the other one will be. **Leave silence for the others' lines:** read them
in your head, or play them in an earphone. One long recording, moving from place to place, works as well. Different clothes
make it clearer.

1. If the brand retouches the skin or blurs the background, do it on each take before joining: both follow one face only. Run
   `conform.py` on each take after the first.
2. `<face python> -I <skill>/scripts/clones.py left.mov right.mov --check` (or `day.mov@4.0-21.5 day.mov@30-48`). It finds the
   line between them, shifts the takes so they talk over each other as little as possible, and prints who talks when. Look at
   `clones-check.png` and act on the WARN lines: where they touch the line, somebody will look cut; leave that moment out or
   film again. `--delay` sets the shifts by hand.
3. Run it without `--check`, watch the result once whole, and use `clones.mov` as the main recording: transcribe and cut as
   usual. The pauses between lines come out for everyone at once, which is what makes the dialogue quick. Don't use `reframe.py`,
   a push in or an orbit on it: they follow one person.

## Showing an effect off

When the video is about the effect itself: open on the effect at its best in the first second, then the same moment without it
("this is what I filmed"), then the effect again, with one line on how to ask for it. Render that stretch once with and once
without the effect from the same cut, so nothing else differs. One effect per video.

All four were tested on drawn clips (a camera that moved, a change of light, several takes), not yet on real footage.
