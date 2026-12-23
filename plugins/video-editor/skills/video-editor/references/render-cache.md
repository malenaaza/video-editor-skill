# Don't redo what hasn't changed, and look at one stretch

Read this before a **re-render after a change** ("make the title bigger", "move the product tag", "the caption on that line
is wrong") and whenever a render step is slow: the retouch, a Remotion graphic, the letters behind the speaker. Two small
tools: `stage.py` remembers which steps are already done, and `section.py` shows one stretch of the edit quickly.

## 1. Remember finished steps (`stage.py`)

Around each **slow** step that makes one file, ask first, then make it if needed, then record it. Use the same arguments in
both calls: everything the step reads (`--inputs`) and the settings it is made with (`--params`).

```
python -I <skill>/scripts/stage.py check title --out out/title.mov --inputs title-props.json src/TitleCard.tsx fonts --params "1080x1920 25fps prores4444"
#  HIT: use out/title.mov, skip the render.     MISS (it says why): render it, look at a frame, then:
python -I <skill>/scripts/stage.py save  title --out out/title.mov --inputs title-props.json src/TitleCard.tsx fonts --params "1080x1920 25fps prores4444"
```

- One name per step: `clean`, `retouch`, `behind`, `orbit`, `title`, `tag-glow`, `emoji-12s`. A step that reads another step's
  output lists that file as an input, so a change flows downstream by itself: change the title's text and only the title
  and the final composite are redone; the retouch is a HIT.
- **List everything the step reads.** An input or a setting you leave out is a change nobody notices, and a stale file
  goes into the video. When in doubt, list it. A wrong MISS only costs time; a wrong HIT costs a wrong video.
- Never skip the **final export** (Rule 6) or the checks after it: make them every time.
- A HIT doesn't excuse looking at the result. The first time a step is made, look at it as the rest of the skill says.
- Reasons you may see: `never made before`, `the output file is gone`, `the output file was changed after it was made`,
  `changed: <input>`, `settings changed: …`. `stage.py status` lists what is recorded; `stage.py clear <name>` (or `all`)
  forgets a step, so the next check says MISS. It never deletes your files.
- The record is `.stages.json` in the folder you run it from: the project's build folder. It holds file names and short
  fingerprints only.
- After a new original, a changed cut plan or a changed grade, upstream files change, so the steps that read them say MISS
  on their own. When a result looks stale anyway, `clear all` and make it again.

## Masks go last

The retouch, background blur and beautify masks are built frame by frame on `clean.mp4`, and they are the slowest step.
Anything that changes `clean.mp4` afterwards (a cut, the grade, a zoom, a filler removed) makes them wrong, and they are
built again from the start. So the build order (SKILL.md) settles all of that first, shows a draft **without** retouch
or blur for approval, and only then builds the masks. Graphics, captions and sound don't change the masks, so they can
still change after. Record the masks as a step: `stage.py check retouch --out retouched.mp4 --inputs clean.mp4
retouch.json --params "<levels>"`.

Two things keep the old order: when anyone but the speaker is recognisable (their face is pixelated before anything is
shown), and when the speaker later asks for a different cut, in which case the masks are rebuilt and `stage.py` says so.

## 2. Look at one stretch (`section.py`)

To judge a change (timing, position, sound) without a full render:

```
python -I <skill>/scripts/section.py build/retouched.mp4 --from 12 --to 18 \
    --overlay out/title.mov@12.4 --overlay out/tag-glow.mov@14 --ass captions.ass --fontsdir fonts --audio build/mixed.wav
```

- It makes `preview-12-18.mp4` next to the base video: half size, quick, with half a second either side and sound.
- Give it what the final video is made of, in the layer order of Rule 5 (title, product tags, emojis, then captions): the
  base picture, every graphic that is **in or near** the stretch with the second it starts, the captions, and the mixed
  sound (`--audio`) if the sound is mixed separately; without it you hear the base video's own sound.
- A graphic that started before the stretch is picked up where it is, and the preview starts on the stretch's real time, so
  a caption at 13.0 s is at 13.0 s.
- It is a preview of the stretch, **not the deliverable**: the real picture still gets the full export, `checkexport.py`
  and the look at frames. Say "preview" when you show it, and don't hand it over as the finished video.
- `--scale 1` for full size when judging small type or a face edge.
- For a change to one graphic: render only that graphic (`stage.py` makes the others a HIT), then a `section.py` of the
  stretch it sits in. A change to the cut plan moves everything after it, so preview from the first change onward.

Tell the user how long the full render will take only when you know; the preview exists so they don't have to wait for it.
