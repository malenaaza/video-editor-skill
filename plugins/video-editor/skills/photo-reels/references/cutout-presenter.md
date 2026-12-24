# A cut-out presenter Reel

Read this when the user wants to appear in a video without filming: their face (from photos, or AI images made from
their photos) cut out as a sticker, moving between paper-style scenes, with a sticker or card for each idea. It is the
"scrapbook" look of many talk-over Reels. Take the format only (cut-out presenter, a sticker per idea, a progress or
checklist card); never copy another creator's words, stickers, logo or footage. Start from `references/voice.md`
(script, voice, approval) and come back here for the pictures and the build.

A fast 20-second Reel from six pictures and one voice file has its own template, also with the presenter as a paper doll (big real head, small drawn body): `references/photo-reel.md`.

## 1. The pictures of the presenter

- Only the user's own face, or a person who agreed. Never a stranger's or a celebrity's.
- **8 to 10 pictures**, head and shoulders, facing the camera, a plain light background, soft even light, in focus,
  hair and face clear (no filter, no sunglasses): talking with an open mouth, surprised, worried, a big smile, a soft
  smile, pointing at the camera, thinking, neutral.
- The user has a few real photos but not the expressions? They can make more in an image generator from them (Google
  Flow, for example). Give a short prompt to paste, with 1 or 2 of their photos as the reference, one expression per
  image: *"Same woman as the reference photos, same face, hair and skin texture. Head and shoulders, facing the camera,
  plain light grey background, soft even light. Expression: [talking with open mouth]. Natural skin with visible pores,
  no filter."* Check each against their real photos and keep only the ones that clearly look like them. If they
  come on one sheet (a generator often returns six expressions in one picture), split it with
  `<editor>/scripts/cutout.py sheet.jpg --split 2x3 --split-only --out faces/` and look at the pictures before cutting them out.
- Put them in the project folder (never in the repository): a person's photos are personal data.

## 2. Cut them out

`<editor>/scripts/cutout.py` (`<editor>/references/setup.md`, Cutout Python: rembg and pillow in `~/.video-editor/cutout`). Ask
before installing: rembg downloads a model of about 180 MB from GitHub the first time, and runs on this computer only.
Save the path in `my-setup.md`.

```
<cutout python> -I <editor>/scripts/cutout.py face1.png face2.png --out cut/
```

**Offer a touch-up first,** every time (light, medium or none): `softface.py`, as in `references/photo-reel.md`, step 1.

It cleans the edge: small blocks and crumbs in the hair, ragged ends of long hair and the tint of the old background go,
and the outline becomes one smooth line, as on a sticker. Fine flyaway hairs go too; `--raw-edge` keeps more of them, for a
picture used without the outline. The white sticker outline is added by the template. **Look at the results on a coloured background** before building, and say
what is left on the edge. Copy them into the Remotion project's `public/img/me/`.

## 3. Script, voice and effects

As in `references/voice.md`: the script table approved first, the voice in short lines (about 4 seconds each,
split a long one), 3 takes of the first and last line. Plan one **sticker or card for each idea**, shown when the voice
says it: an emoji sticker (✂️ ⏰ 💬 ✅), a tape label, a pill, a checklist card ticking as each item is said, a chat
window typing the request, a phone with the draft and OK / change buttons, a red cross over what is dropped, an orbit
(below). Pick a
different expression and background for each scene (lilac grid, pink or green stripes, blue dots, navy dots), and end on
a card with the handle and a follow button. Leave the top 235 px and the bottom 320 px free of text, and 75 px on each side: on a tall phone Instagram fills the screen by cutting about 55 px from
both sides, and its buttons cover x > 920 from y 1240 down.

**Orbit** (`"kind": "orbit"`, the format is at the top of `scripts/stickerreel.py`), once per video, in a scene of 4 s or
more. Two ways:

- **The presenter circles something:** their cut-out in a car, a plane or on a scooter comes out from behind a globe (or a
  product, a logo), crosses in front with a gold trail and goes behind again: "I went round the world", "known
  everywhere". Leave `face` out of that scene, so they aren't there twice. The vehicle is one transparent picture that looks to the
  right, with the presenter's cut-out in it, made from pictures the user owns or generated for them; `"turns": true`
  turns it at the sides. Give it `"size"` 350 to 450, and the centre about 560.
- **Things circle the presenter:** three or four stickers go behind their head and pass in front below the chin. If one
  touches the mouth on the still, raise the number in `y` (lower on screen) or make `faceWidth` smaller.

(For filmed talking-head videos the orbit is `<editor>/scripts/orbit.py`, `<editor>/references/graphics.md`.)

## 4. Build

1. Write `spec.json` (the format is at the top of `scripts/stickerreel.py`): one entry per scene with its voice files and
   items; `say` ties an item to a word, so the sticker appears as it is spoken.
2. `<speech python> -I <skill>/scripts/stickerreel.py build spec.json --out stickerreel-props.json` transcribes each line,
   times the scenes to the voice, writes the props, `voice.m4a` (leveled) and `audio.m4a` (voice and soft sound effects
   with a cause on screen). Fix a word the transcriber wrote wrong with `"fixes"` in the spec.
3. Copy `scripts/remotion/StickerReel.tsx` into the Remotion project (register it in `src/Root.tsx`) and render:
   `npx remotion render src/index.ts StickerReel out/reel.mp4 --props=stickerreel-props.json --codec=h264 --crf=14`.
4. Mux with the audio, tagging the colours: `ffmpeg -i out/reel.mp4 -i audio.m4a -filter_complex
   "[0:v]format=yuv420p,setparams=color_primaries=bt709:color_trc=bt709:colorspace=bt709[v]" -map "[v]" -map 1:a
   -c:v libx264 -preset slow -crf 16 -pix_fmt yuv420p -c:a copy -movflags +faststart reel.mp4`.
5. Check as for every export (`<editor>/scripts/checkexport.py`, frames of every scene, `<editor>/scripts/safezones.py`) and say you haven't heard it.
   The sound effects are more than the usual one or two in 10 seconds: say so and offer to keep only the main ones.

A **cover** in the same look is one more still of the same template (the presenter, the title in big serif letters, a
sticker): keep the title inside the middle of the picture, and ask whether the profile grid is 3:4 or square before
choosing what to keep clear. If the pictures or voice are made with AI, remind them to use the platform's AI label.
