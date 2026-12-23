# A photo Reel: six pictures and a voice

Read this when the user wants a fast, funny Reel of themselves without filming, from a few pictures and one voice recording: "make a
Reel with my 6 photos and my voice". It is about 20 seconds: a hook in huge letters, the pictures dropping in, a freeze with their name, a
flight round a turning globe, a chat request and a call to action. For a longer talk-over Reel with a sticker for each idea, use
`references/cutout-presenter.md`.

## 1. The pictures

Six pictures of the user with different expressions, head and shoulders, the same clothes and light, a plain wall behind: talking, surprised,
worried, smiling, pointing at the camera, laughing. Only the user, or a person who agreed. Three to nine work.

Photos they take are best. If they only have one or two photos, they can make the rest in an image generator such as Google Flow, with
those photos as the reference: **one expression at a time**, 6 to 8 images in total. This prompt was used in Google Flow for a real Reel;
give it to them ready to paste, once per expression:

> Same woman as the reference photos, same face, hair and skin texture. Head and shoulders, facing the camera, plain light grey background,
> soft even light. Expression: [talking with open mouth]. Natural skin with visible pores, no filter.

The expressions: talking with open mouth / surprised, eyebrows up / worried / big smile / pointing at the camera / laughing. Change "woman"
to fit the person. If the clothes change from one image to another, name them in the prompt ("wearing a dark green sweater"). Check every
face against a real photo, and leave out any that doesn't clearly look like them. **Ask how the pictures were made** and remember it for
the script and the AI label (step 5).

Put the pictures in `faces/`, numbered in the order of the names below. If the generator returned one sheet with several faces, split it
first (the first line; `2x3` is 2 columns and 3 rows, so a wide sheet of six is `3x2`). Then cut them out without trimming, so both files keep the same size:

```
<cutout python> -I <skill>/scripts/cutout.py sheet.jpg --split 2x3 --split-only --out faces/
<cutout python> -I <skill>/scripts/cutout.py faces/*.png --out cut/
```

Then make the stickers. Heads come out the same size and in the same place, so a change of expression doesn't jump:

```
<cutout python> -I <skill>/scripts/photoreel.py prepare --photos faces/ --cut cut/ --names talking,surprised,worried,smiling,pointing,laughing --to remotion/public/photoreel
```

Look at `photoreel-check.png` with the user: the hair, the hands, bits of wall. Keep all of this in the project folder, never in a repository.

## 2. The script and the voice

Six short lines, one per scene, 35 to 45 words in all. Write them with the user in their language, about their own subject, and get them
approved before any voice is made. The kinds of scene can go in another order, repeat or be left out:

| Scene | The line | Example |
|---|---|---|
| `hook` | One word that stops people, then a claim | Wait. I didn't film this video. |
| `photos` | What it is made of | It's just six pictures of me, and my voice. |
| `freeze` | Something, a pause, the name | I can freeze... and introduce myself. |
| `globe` | Something big | I can even fly around the world. |
| `chat` | How it was made | And I made it by typing to Claude. |
| `cta` | One thing to do | Comment SKILL, and I'll send it to you. |

- **It must be true.** Pictures made with AI are "six pictures of me" or "six AI pictures of me", not "six photos I took". Say "comment and I'll
  send it" only if they will.
- **One voice file** with the whole script: recorded on their phone, or generated with their own voice (`references/faceless.md`). Paste the
  script with an empty line between the lines, so there is a pause to cut on. The pauses and the volume of each phrase are evened out for you.

## 3. Build

1. Write `spec.json` (the format is at the top of `scripts/photoreel.py`): `says` is each line as it is spoken; `accent` and `font` (a heavy
   one, in `remotion/public/fonts/`) come from the brand in `my-setup.md`.
2. `<speech python> -I <skill>/scripts/photoreel.py build spec.json --assets remotion/public/photoreel` writes `photoreel-props.json`,
   `audio.m4a` (voice and soft sound effects) and `voice.m4a`. A `WARN` names words that were heard differently: check them. The captions show the
   script's spelling, so brand names are right.
3. Once per Remotion project: `npm i d3-geo topojson-client world-atlas` (the globe; ask first), copy `scripts/remotion/PhotoReel.tsx`
   and `brandFont.ts` into `src/`, and register `PhotoReelComposition` in `src/Root.tsx`.
4. **Show stills first**, one or two per scene: `npx remotion still src/index.ts PhotoReel still.png --frame=N --props=photoreel-props.json`.
   Check that no text touches the face and that accents and capitals are right.
5. Render, then join the sound:

```
npx remotion render src/index.ts PhotoReel out/reel.mp4 --props=photoreel-props.json --codec=h264 --crf=14
ffmpeg -i out/reel.mp4 -i audio.m4a -filter_complex "[0:v]format=yuv420p,setparams=color_primaries=bt709:color_trc=bt709:colorspace=bt709[v]" -map "[v]" -map 1:a -c:v libx264 -preset slow -crf 16 -c:a copy -movflags +faststart reel.mp4
```

## 4. Check

As for every export: `checkexport.py`, frames of every scene, and a new transcription of the finished file. If a word is heard differently
there but not in the voice alone, a sound effect covers it: move the scene's `hold`, or use `--no-effects`. Say that you haven't heard it.

## 5. Before posting

- **The AI label** of the platform, when the voice or the pictures were made with AI.
- No music is added. They can put a trending sound very low in the app.
- The freeze line after the pause has no captions, because the name takes their place.
