# Changelog

What each update of the video-editor skill brings. Newest first.

## 2026-12-25 · version 2.43.0

### Added
- **Ten more beauty scenes for the paper doll:** a face mask with cucumber until the doorbell rings (`facemask`), the order of a routine, step by step
  (`routine`), sun cream that sends the sun's rays back (`shield`), two products on the scales (`balance`), a podium for your three favourites
  (`podium`), a magnifying glass that marks what is on a label (`magnifier`), the drawer of out-of-date products (`expired`), a suitcase that will not
  close (`suitcase`), a wheel that picks the look and changes the makeup (`wheel`) and a live video with questions (`live`).
- **Three scenes for New Year's Eve:** the twelve grapes with the twelve strokes (`grapes`), the year turning over with a toast and fireworks
  (`newyear`), and the list of resolutions, with the ones that will not last crossed out (`resolutions`).
- **Six scenes in a mountain cabin with snow:** the snow on the roof that comes down on it (`cabin`), a cold room until the fire is lit (`fireplace`), a
  block of ice that a cream breaks (`frozen`), a snowman with lipstick (`snowman`), a sledge and a pile of snow (`sled`), and a door that opens on a
  wall of snow (`snowedin`).
- **Six scenes at a beauty shop,** with the name you write: "I'm only looking" (`storefront`), shades of lipstick on the arm (`swatches`), one perfume too
  many (`perfumes`), the receipt (`receipt`), the bags (`bags`) and the last one on the shelf (`soldout`).
- **Eight scenes from the shop's app to the shop:** filling the bag and ordering (`shopapp`), picking the order up (`pickup`), imagining a colour on (`imagine`), trying shades on in the app
  (`appshade`) and in the shop's mirror (`mirror`), the same shade in the app and in real life (`reality`), a lipstick that will not come off (`wipe`), and
  paying for the one that did look good, which can end the video (`checkout`).
  The colours go on the doll's own lips, lids, cheeks and skin: `paperdoll.py` now writes down where they are, so a doll made before has to be made again.
- **Five new sounds:** the stroke of a big clock (`chime`), fireworks with a bang for each one on screen (`fireworks`), wind (`wind`), a wood fire (`fire`)
  and a heap of snow landing (`thump`).

## 2026-12-25 · version 2.42.0

### Added
- **Ten scenes for people who edit videos, with the paper doll:** walking on a timeline while the "ehs" are cut out and the video gets shorter
  (`timeline`), a request typed to Claude that puts the clips in order (`prompt`), take 1, take 9, take 27 (`takes`), an export stuck at 99 % with
  cobwebs (`rendering`), a crash without saving and the copy that comes back (`crash`), raw against edited with a switch (`grade`), a green screen
  that takes you to Paris, a beach, the moon or a city (`greenscreen`), the camera and the lights flying off to leave your pictures and your voice
  (`nocamera`), a client's messages while the file name grows (`client`), and three views that become a million (`viral`).

## 2026-12-25 · version 2.41.0

### Added
- **Ten scenes of everyday life for the paper doll:** singing in the shower and coming out in the bathrobe (`shower`), a video call with pyjama
  trousers under the desk (`call`), a fitting room with marks out of ten (`fitting`), a trolley and a total that keeps going up (`shop`), a parcel
  that bursts open (`unboxing`), a before and after with a line that crosses your face (`split`), the first coffee (`coffee`), tips on the treadmill
  (`treadmill`), a candlelit dinner until the bill arrives (`dinner`) and "five more minutes" on the phone until 2 a.m. (`sofa`).
- **A new sound,** running water, for the shower and the coffee.

## 2026-12-24 · version 2.40.0

### Added
- **A whole "get ready with me" day for the paper doll.** A bedroom (`bed`): it pops up from under the duvet when the alarm rings, and at night the
  lamp goes out, a sleep mask covers its eyes and "follow me" appears with your handle.
- **Two places to walk in:** a home office with a laptop, and a street with a shop whose name you choose, with snow if you like.
- **Five more products,** drawn without a brand: sun cream, mascara, blush, micellar water and cotton pads.
- **Makeup that goes on during the video:** from the word you choose, the doll wears the made-up face of another outfit (`look`).

### Fixed
- At the dressing table, the tick no longer covers the end of a long word.

## 2026-12-24 · version 2.39.0

### Added
- **A touch-up for your photos** (`softface.py`): before cutting them out, Claude offers to soften fine lines and skin texture, light or medium, and
  shows you the before and after. Moles, eyes, brows, lips and the shape of your face stay as they are.
- **Makeup for the dressier outfits:** soft (rose lips, fine eyeliner) or glam (red lips, smoky eyes, a wing), with mascara. It follows every expression and stays on
  the outfit you choose, so the doll in a hoodie keeps a natural face.
- **A wardrobe for the paper doll:** the prompts for eleven outfits (everyday, work, dress, spy, home, sport, winter, beauty, chef, detective, party)
  come all together at the start, so you have plenty to choose from.
- **An outfit with one photo of its own:** a towel round your hair after the shower, or a hat. One picture is enough for that outfit.

### Changed
- **The prompt comes without asking:** when the paper doll has no body, or a Reel needs a picture you don't have, Claude gives you the prompt at once,
  ready to paste in Google Flow, which is free. It no longer offers generators that spend credits unless you ask.
- **The doll's head leans** away from the raised arm when it points a finger up, as it already did when it hangs by one arm. It stays straight in the
  other poses.

### Fixed
- **Walking in a dress:** the step with the legs together is now made for dresses, skirts and long coats too, joined under the hem, so the walk is smooth.
- **Pyjamas, tracksuits and open collars:** with top and trousers in one colour, or a collar with trimmings, the head sat off centre, a shoulder could
  show over the hair and the walk missed its middle step. The collar is now found from the body's outline,
  and side stripes stay whole in that step.
- **Long hair with highlights** came out in ragged locks, with bits of the shirt. Each side is now one smooth, round lock.
- **A dress with a belt, and the action poses:** the head could land on the waist or beside the collar. The collar is now found by its drawing.
  To get this in a doll you already have, run `paperdoll.py` again and copy the new `PhotoReel.tsx` into your Remotion project.

## 2026-12-23 · version 2.38.0

### Added
- **Floating screens** (`screens.py`): in a video you film, one to four of your screenshots or videos fly out of the laptop on the words you say,
  float half see-through beside your head, change places in front of you, growing or shrinking, and go back in. Your eyes and mouth stay clear.

## 2026-12-23 · version 2.37.1

### Added
- **"Follow me" in letters at the end of a photo Reel:** a `walk` scene can end with a big word, a line under it and your handle (`follow`), without
  saying it aloud. Useful for a series.
- **It tells you when you're not on your own computer:** Claude Code can also run on a temporary machine in the cloud, where your folders can't be
  seen and files are erased later. Both skills now notice it by themselves and say so in plain words before starting. On your computer, nothing
  changes.

## 2026-12-23 · version 2.37.0

### Added
- **Folders in the photo Reel** (`folders`): two to four folders land on a desk in front of the paper doll. Each opens at its word and fills with
  what you name (a raw clip, a photo, a logo, a product), or a finished video jumps out of it.
- **A pile of video files, swept away:** the falling things of `pile` can be files ("final_v2.mp4"), and at the `sweep` word a big manual lands
  and throws them all out, for "until I found this".

## 2026-12-23 · version 2.36.0

### Added
- **Beauty products in the photo Reel:** lipsticks, creams, perfumes, serums and nail polish, drawn without a brand, fall on the paper doll
  (`"items": ["lipstick", "cream"]` in a `pile` scene), or one of them is the picture in the hook.
- **A dressing table** (`vanity`): the paper doll sits at a lit mirror, and at each word a product jumps up with your text and a tick, a cross or
  a question mark.
- The hook's title can have two lines, and its picture can stay without being crossed out (`"cross": false`), for a question.
- **Nothing is hidden by Instagram on a tall phone:** the captions of every photo Reel scene start under its menu and stay clear of the sides it cuts
  off (about 55 px each), measured on a published Reel.
- A whole phrase said after the freeze is captioned, for people who watch without sound.

## 2026-12-23 · version 2.35.1

### Changed
- **The car in the photo Reel sounds like a car:** a soft engine that changes gear under the voice, and a tyre screech when it brakes, in place of
  the general whoosh.
- **So does the lift:** a ding, the doors rolling shut with a thud, then the motor going down with knocks from inside.

## 2026-12-23 · version 2.35.0

### Added
- **Action scenes for the photo Reel**, like in a spy film. `helicopter`: the paper doll hangs over a city, a hand slips and it holds on again.
  `lasers`: it comes down on a cable between laser beams and stops just above the floor. `countdown`: the timer runs down until a wire is cut
  at 00:01. `mask`: its face stretches off like rubber, with another expression under it. `fuse`: a spark burns to your title,
  which explodes; no doll needed.
- **Each action scene has its own sound**, quiet under the voice: the rotor, the hiss and a soft boom, the hum of the lasers, a clock that ticks
  faster and faster, and stretching rubber that snaps (`sfx/action.py`, made for this skill, free to use).
- `paperdoll.py` takes poses that hang by their hands (`hang`, `slip`): the arms are made longer, so the hands show above the hair. It also
  finds the collar when the arms are up in long sleeves or gloves of the same colour. The prompt for the action outfit is in the guide.

### Removed
- **Videos with no one on camera** (a voiceover over text and graphics): it was only a short guide, less finished than the rest. Its advice on
  voices is now in the `photo-reels` skill. Graphics for explainers, voiceless "Get Ready With Me" videos and photo Reels work as before.

## 2026-12-23 · version 2.34.0

### Changed
- **Two skills in one install.** `video-editor` is for videos you film (and voiceovers with no one on camera). The new `photo-reels` is for
  videos you don't film: the Reel from your pictures and voice, the paper doll and the cut-out sticker presenter. Claude picks the right one
  from what you ask, and a photo Reel no longer loads all the talking-head instructions first. The install commands, your settings and "update
  my skill" stay the same, and nothing was removed.
  A copy installed the old way gets the second skill from the updater: if you make photo Reels, say "update my skill" once more after this
  update. A linked clone needs a second link, to `plugins/video-editor/skills/photo-reels`.

## 2026-12-23 · version 2.33.0

### Added
- **Four more scenes for the paper doll:** it cries fountains until the room floods and it floats in a rubber ring (`tears`); comments, hearts
  and envelopes fall on it up to the eyes (`pile`); it jumps over your points in a video game, wins coins and passes the level (`game`);
  and it spins into other clothes (`change`).
- **More than one set of clothes:** `paperdoll.py --outfit work` adds a second body picture to a doll you already have, and any doll scene can
  wear it.
  If you made a doll with 2.32.0, run `paperdoll.py` again (the tears need to know where the eyes are) and copy the new `PhotoReel.tsx` into
  your Remotion project.

## 2026-12-23 · version 2.32.0

### Added
- **You as a paper doll.** Your real face, big, on a small drawn body that walks, waves and points. `paperdoll.py` takes one picture of a
  headless body in several poses (the guide has the prompt for an image generator) and the cut-outs of your expressions, and fits every
  face to every pose. If the two walking poses are almost the same, it makes the step between them itself.
- **Four new photo Reel scenes for the doll:** it walks in and acts; it drives past signs with your points on them and brakes; the doors of a
  lift close on it; and it walks a red carpet with camera flashes. They mix with the other scenes, follow your voice and take your colours.
  The call to action can show your handle.
  If you use the `PhotoReel` template already, copy the new file into your Remotion project.

## 2026-12-23 · version 2.31.2

### Fixed
- **Photo Reel: the first word could lose its start.** The transcriber sometimes puts a word half a second late, or stretches it over
  the pause after it, and the voice was cut there. `photoreel.py` now moves every word next to a pause to where the voice really starts
  and stops, so words stay whole and the captions and the freeze land on time. If you made a photo Reel before, build it again.

## 2026-12-23 · version 2.31.1

### Changed
- **Photo Reel: a tried prompt for the expressions.** The guide now gives the prompt that was used in Google Flow for a real Reel, one
  expression at a time, in place of an untested one that asked for all six in one image.

## 2026-12-23 · version 2.31.0

### Added
- **A Reel from six pictures and your voice.** Ask for "make a Reel with my 6 photos and my voice". About 20 seconds, with six
  kinds of scene: a hook in huge letters with something crossed out, your pictures dropping in with the waves of your voice, a freeze
  with your name, you flying a small plane round a turning globe, a chat request being typed, and a call to action with confetti.
  `photoreel.py` makes the stickers with every head the same size, finds each word in the voice, shortens the pauses, evens out the
  volume of each phrase and adds soft sound effects; the new `PhotoReel` template draws it in your colours and font. The guide
  (`references/photo-reel.md`) has a prompt to make the expressions in an image generator. The globe needs three small
  free packages in the Remotion project (`d3-geo`, `topojson-client`, `world-atlas`).

## 2026-12-23 · version 2.30.1

### Removed
- **The puppet-video plugin.** This repository is now only about editing videos. If you had installed it, the copy on your
  computer isn't kept up to date any more; to remove it: `/plugin uninstall puppet-video@malenaaza`. Its last version is in the
  repository's history (2.30.0). Your settings in `~/.video-editor/` aren't touched, and the video editor works as before.

## 2026-12-23 · version 2.30.0

### Added
- **Things circling you (the orbit effect).** Up to six product pictures, logos, emojis or short words go round you, in
  front of your chest and then behind your head, growing and brightening as they come forward. `orbit.py` finds your head on the
  background-blur mask, keeps the circle off your face and above the captions, and shows six moments of the result before
  the render. Ask for "make my products orbit around me". Tested on a drawn figure, not yet on real footage.
- **Orbit in cut-out presenter Reels.** Your cut-out (in a car, for example) comes out from behind a globe, crosses in front
  with a gold trail and goes behind again; or stickers circle you. A new `orbit` item in `StickerReel` and `stickerreel.py`,
  with a soft whoosh. Copy the new `StickerReel.tsx` into your Remotion project to use it.
- **Snap change.** Snap your fingers (or cover the lens) and your look, outfit or product changes on that frame.
  `snapchange.py` finds the snap in the sound of two or more takes, joins them on the exact frame, lines the background up
  when the camera moved a little, evens out a small change of light, and says when a take has to be filmed again.
- **Result first, then rewind.** `rewind.py` opens the video on its result for a second, rewinds to the first frame with an
  old-tape look, and moves the voice and the transcript with the picture, so captions stay on their words.
- **Freeze and pop-out.** The video stops on a gesture, the room goes dark and grey, and you stand out as a cut-out with a white
  outline while your name, or a product and its price, slams in (`freeze.py`): beside you, under your chin, or over your head in a close-up. The voice and the transcript move with it.
- **Clones.** Two to four of you in one shot, talking to each other (`clones.py`). It finds a line between the takes that nobody
  crosses, says when somebody does, and shifts the takes so they talk over each other as little as possible.
- A guide for these four, with what to film and how to show an effect off in a video: `references/transitions.md`. They were
  tested on drawn clips, not yet on real footage.

### Changed
- **Cleaner hair in cut-outs.** `cutout.py` rounds the ragged ends of long hair into one smooth line, removes crumbs and pinholes, and
  takes the last of the old wall off the edge. Fine flyaway hairs go too; `--raw-edge` leaves this step out.

## 2026-12-23 · version 2.29.4

### Fixed
- **Picture and sound could come apart in videos from a phone or a screen recorder.** They save a variable frame rate, and
  the cut picked frames by number as if the rate were steady (up to 0.9 s off in a test clip). `cutplan.py` now puts the
  picture on a steady rate first, and says which. Zooms on screen recordings (`screen.py zoom`) get the same fix.
- **Word endings clipped when the sound starts a little after the picture** (some phones): the pause finder was early by
  that delay. Recordings where the picture starts after the sound were off by the delay too. Both now cut exactly.
- **Camera `.ts` and `.MTS` files:** `cutedges.py` no longer reports false problems, and the second camera lands where it should.
- **The final check stops after three equal failures even though each export has a new name** (`-v2`, `-v3`). Before,
  each name started the count again, so it never stopped to ask you.
- **Word fixes can change only the capitals** ("chatgpt" to "ChatGPT"). They were refused as "the same word".
- **The edit report counts better:** a false start counts as a retake, and notes with words like "behind" or "human" no
  longer count as fillers.

If a video was already cut from such a recording, build its plan again; steady recordings give the same cut as before.

## 2026-12-22 · version 2.29.3

### Fixed
- **Get Ready With Me videos from a phone:** vertical takes that the phone stores sideways now come out upright, not as a
  landscape picture with bars, and HDR takes (iPhones record HDR by default) are converted to normal colour instead of
  looking washed out. The video keeps your footage's frame rate (up to 60) instead of always 30.

### Changed
- The marketplace description now says the plugin also makes videos without filming (a voiceover, or a cut-out sticker
  presenter), not only talking-head edits.

## 2026-12-20 · version 2.29.2

### Fixed
- **The cut-out reel's voice track could still end about 3.5 seconds early** on some FFmpeg 8 runs (the automatic tests caught it, in
  the voice file itself). The track's length now comes from a silent track as long as the reel, mixed in under the voices,
  instead of from padding the end, so the end scene keeps its sound.

## 2026-12-20 · version 2.29.1

### Fixed
- **The cut-out reel's sound could end about 3.5 seconds early** with FFmpeg 8 (seen in the automatic tests). The voice track is
  now padded to the reel's full length after the loudness step, not before it, so the end scene keeps its sound
  whatever the FFmpeg version.

## 2026-12-18 · version 2.29.0

### Added
- **You as a cut-out sticker presenter, from photos.** A new guide, `references/cutout-presenter.md`, and a new template,
  `StickerReel.tsx`: your face (from photos, or AI images made from them) cut out with a white sticker outline over paper
  backgrounds, a sticker or card for each idea (emoji, tape label, checklist that ticks as you say each item, chat window
  that types, phone with the draft, red cross), word captions and a closing card with a follow button.
  `stickerreel.py build` times the scenes to the voice lines, ties each sticker to the word that says it and writes the
  props, the leveled voice and a mix with soft sound effects. `cutout.py` cuts the faces out with rembg and cleans the
  hair edge (small blocks and a tint of the old background). `--split 2x3` first cuts a sheet of several generated
  expressions into one picture each, trimming the light gutters.

### Changed
- **The manuals have a new chapter 13, "Videos you don't film"** (English and Spanish): the no-camera video and the cut-out
  sticker presenter, step by step. The quick reference is now chapter 14 and has a row for it.
- **The skill's description, the README title and the plugin description now say it also makes videos without filming**
  (a voiceover, or you as a cut-out sticker presenter), not only talking-head edits, so people and Claude find it.
- **Voiceover lines are kept short** (`references/faceless.md`): about 4 seconds and 10 to 12 words each. An 8-second
  list in one go sounded like gasping. A line that sounds strange gets 3 different takes to choose from, not the same one
  again.
- **Videos with no one on camera get soft sound effects from the first draft**, each with a cause on screen, and the
  skill says so and offers to keep only the main ones. Before, a draft with only a voice was an "unfinished" first review.

## 2026-12-14 · version 2.28.0

### Added
- **Videos with no voice, made of short takes** ("Get Ready With Me"). `quickcuts.py` cuts every take down to 3 seconds
  at most, keeping the stretch with the most movement (a take already short stays whole), opens the video with the last
  2 seconds of the last take (the finished look) and joins them into a draft. It refuses a plan with a take over the
  limit. A new guide, `references/voiceless.md`, covers the order of work, the text on screen and the checks.

## 2026-12-14 · version 2.27.1

### Fixed
- **Your handle is no longer hidden by TikTok's search bar.** The check treated the top of a TikTok video as 110 px, but
  the "Find related content" bar reaches about 200 px down, so a handle there passed the check and was covered. The top
  strip is now 210 px (like Reels), so `safezones.py` warns about a handle, title or product name placed under it. The
  setup template says to place the handle below it.

## 2026-12-14 · version 2.27.0

### Added
- **Send to Claude on the storyboard page.** `storyboard.py page --serve` opens the page with a button that sends your
  answer straight back, so there is nothing to copy and paste. It only listens on your own computer. Opening the file by
  double-click still works, with Copy my answer.
- **Videos with no one on camera:** a guide (`references/faceless.md`) for a video built from a script, a voiceover and
  graphics.

### Changed
- **The storyboard is offered for every new video,** not only when you ask for one.
- **Claude asks what the video is presenting** (your product, service or skill) when it isn't clear, and names it in the
  video.
- **Bigger text in Before and after:** a word or a short line now fills the panel; long prompts still fit. Labels are
  larger too.
- **The key phrase can be level:** `"straight": true` removes its marker tilt.

### Changed
- **The retouched picture is lossless.** `retouched.mp4` was written with the in-between encoder, so the picture lost
  detail before the beautify pass and the final export. It is now written with `libx264 -qp 0`, which is pixel-exact:
  the frames match the filter's output. It is large (about 0.8 GB per minute of 1080p in a noisy test clip, less for
  real footage), so delete it after the final export. Beautify still makes one in-between encode, as before.
  Guide: `references/retouch.md`, step 3.

## 2026-12-10 · version 2.26.1

### Fixed
- **Transcription on an NVIDIA GPU works on Windows.** With the CUDA libraries installed by pip, Whisper saw the card
  and the setup check said `Whisper on GPU: yes`, but the first transcription stopped with "Library cublas64_12.dll
  is not found": Windows doesn't look where pip puts them. The new `scripts/gpulibs.py` finds and loads them first;
  if they still don't load, the transcription runs on the CPU instead of stopping, and the setup check says what to
  install. Tested on an RTX 5060 Ti: 2 minutes of speech in 6 s on the GPU against 26 s on the CPU, the same words.
- **The setup check's encoder speeds.** A hardware encoder's first run also starts its driver, which made NVIDIA
  H.264 read as 4800 fps; the check now warms it up first. And a graphics card sold as 16 GB (it reports 15.9 GB)
  counted as only `limited` for local video generation, although it runs Wan 2.2 14B in about 2 minutes a clip:
  it now counts as enough.

### Changed
- **Tested on NVIDIA.** The NVENC settings for in-between renders were checked against the CPU ones on a real clip:
  1.8 to 4 times faster, the same quality (PSNR 52 to 56 dB). The README says what was tested.

## 2026-12-09 · version 2.26.0

### Added
- **AI clips made with ComfyUI on your own computer (optional).** ComfyUI was already named as an option for a
  script's AI clips, but nothing made them. Now a user who picks it sets it up once with Claude (a text-to-video
  workflow they ran in ComfyUI, exported with Workflow > Export (API)), and `scripts/comfyclip.py` makes every
  `[CLIP]` of the script: two versions each by default, a new seed for each, never overwriting a file, and an MP4
  even when the workflow saves WebM or WebP. It stays optional: it's only offered when the GPU check says `yes` or
  `limited`, nothing else needs it, and Google Flow and online generators work as before. Setup steps are in
  `references/setup.md` (ComfyUI); the settings live in `~/.video-editor/comfyui.json`.
  Tested with Wan 2.2 14B on an RTX 5060 Ti (16 GB): about 2 minutes for a 5-second vertical clip with the 4-step
  speed LoRAs on, 18 without. Local models fill a vague, empty frame with a person, even with "no people" in the
  prompt, so ComfyUI prompts name one concrete thing to film, and `comfyclip.py` drops the shape and the
  "no text, no people" ending that prompts for online generators carry.

### Changed
- **Retouch masks faster, the same to the pixel.** Each frame's masks were worked out over the whole frame; now
  only in the box around the face and neck, plus the furthest any step reaches, and the teeth and the protection
  around the eyes, lips and brows in their own smaller boxes. Checked against the old code on a 1080x1920 clip,
  a wide shot, a face at the frame edge and every extra switched on: every mask file identical, frame by frame.
  A vertical close-up went from about 117 to 90 ms a frame (a 2-minute video with `maskpar.py`: 186 s to 137 s),
  and a wide shot from 105 to 36 ms.

## 2026-12-04 · version 2.25.1

### Fixed
- **Notes on a stretch follow the video after a cut.** `review.py shift` moved only the open marks, so a closed mark kept its
  old time after a cut earlier in the video. Closed marks now move too, with their replies unchanged.

## 2026-11-30 · version 2.25.0

### Changed
- **Less in the instructions Claude reads on every edit** (51.7 KB to 50.0 KB): the weekly update wording, the notes on Reels
  over 3 minutes and on changes after export (new `after-export.md`), and some repeated detail moved to the files Claude
  reads before those steps. Nothing changes in how it edits.

### New
- **Three more sound effects, and more on request.** A soft pop, a soft whoosh and a camera shutter, made with Earshot (a
  free, open-source sound-effect maker; credited in `scripts/sfx/CREDITS.md`). If you install Earshot (optional, about
  350 MB, on your own computer, nothing sent anywhere), Claude can make more from a few words: a door, a coin, typing.
  Every effect is delayed by where it is loudest, so it lands on the word.
- **Graphics are checked against your face.** For each title, tag, emoji or pop-in, `faceclear.py` finds your face at several
  moments while the graphic is on screen and measures how much of it the graphic covers. Four per cent or more fails, with
  which way to move it. It looks at the real pictures, not at where a graphic was meant to sit.
- **Notes on a stretch of a video.** After a draft, mark a range and say what to do there: `0:12 to 0:18 change: caption
  smaller`, `0:30 to 0:36 keep`, `0:41 question: why the whoosh?`, or `scene 3 cut`. Only the marked stretches are changed.
  A `keep` is a promise: nothing in it changes. A question gets an answer and no edit. A change that overlaps a keep is
  flagged for you to decide. After editing, `review.py touched` checks that nothing outside the marks was touched, and
  after a cut the later marks move with the video. Each closed mark has a one-line reply saying exactly what changed.

## 2026-11-30 · version 2.24.0

### New
- **Graphics land on their words.** Titles, product tags, emojis, product pop-ins, zooms and sound effects used to be
  placed by reading times off the captions by eye. Now a list of moments is matched to the words of the finished cut
  (`moments.py`): each one starts a set time after its word, on a whole frame, and follows the cut when you change it. It
  stops and shows the closest wording when a phrase isn't said, refuses two emojis or tags too close together, and warns
  when it gets busy (more than 3 graphics, or 2 sound effects, in 10 seconds). Sound effects get the right delay for
  where each one peaks, so the pop or whoosh is loudest on the word.

## 2026-11-30 · version 2.23.0

### New
- **A user manual in PDF**, in English (`docs/video-editor-manual.pdf`, 13 pages) and Spanish (`docs/video-editor-manual.es.pdf`): installing, a first edit step by step, the
  storyboard, editing like another video, quicker changes, several videos at once, your settings, what is checked, updates,
  reporting problems, privacy, and what to do when something goes wrong.
- **Changes redo only what changed, and you can preview one stretch.** The skill remembers which slow render steps are
  already done (the retouch, each graphic, the letters behind you), so changing a title doesn't redo the retouch. And it
  can show one stretch of the edit as a quick half-size preview with the graphics, captions and sound in place, so you
  don't wait for a full render to judge a change. The final export is always made in full and checked.
- **Retouch masks on several cores.** Building the masks is the slowest part of a retouch and used one core.
  `maskpar.py` splits the video into stretches, builds them at the same time and joins them: about twice as fast on 4 cores
  in a test (31 s to 16 s for 600 frames). The masks are not bit-identical where the tracker loses the face, so it has a
  `--verify` that compares both ways on your own footage first, and the old `mask.py` is unchanged by default.
- **One check for a finished export, with a fix loop.** `finalcheck.py` runs the export check and the opening check
  together, says what to fix for each problem (a stray frame, a clipped first word, picture and sound ending apart),
  and counts the rounds. After three rounds of the same failure it stops and asks you, instead of trying again on its own.
- **The slowest step now comes last.** Retouch and background blur are built frame by frame, and any later change to the
  cut, the grade or a filler removed made them wrong and started them again. Now the cut is settled and a draft without
  retouch is shown for your approval first, and only then are the masks built. If anyone but you is recognisable in the
  footage, the old order stays, so no draft shows their face.
- **Edit "like this video", with numbers.** Give a reel or video as a reference: Claude studies the look, measures its
  pace (how often the picture changes, the longest stretch with nothing changing, words a second, when the first word
  comes), and after the edit measures yours and says where it differs and what to try. Only the format, type and pace
  are borrowed, never the creator's lines or footage.
- **A storyboard you approve scene by scene.** Ask for a storyboard and Claude shows a table: the time, what is said,
  what is on screen and what each scene is for (hook, point, proof, ask). Reply like "OK 1, 2, 4; change 3: shorter".
  Only the scenes you name are approved, and only the scenes you marked get changed.
- **A page for the storyboard.** With a draft video, Claude makes `storyboard.html`: double-click it and your draft plays
  in a phone frame, each scene has a picture, and you press 👍 OK or ✎ Change (and say what) on each one. It can show
  roughly where the app buttons and the search bar sit. Press "Copy my answer" and paste it in the chat. It needs no
  server and loads nothing from the internet; the pictures stay in the project folder.
- **The final export waits for your OK.** An approval is tied to the scene as you saw it, so a scene changed afterwards
  asks again, and `storyboard.py check` stops the final export until every scene is approved. Moving a scene in time
  doesn't count as a change; making it longer or shorter does. Say "export anyway" and it carries on and remembers.
  Test renders and previews are never held up, and an edit without a storyboard works exactly as before.

## 2026-11-28 · version 2.22.0

### New
- **Nothing hidden under the app buttons.** TikTok, Reels and Shorts cover the bottom of a vertical video, a column
  on the right and a strip at the top with their buttons and text, each a little differently. A new check
  (`safezones.py`) draws those areas on a frame of your export and warns when the captions, the title, a product tag
  or your handle sits under them, with what to move.
- **Shorts ranked, and checked before they're made.** Shorts cut from a long video now come strongest first, each
  with a line on why its opening works (`shorts/ranking.txt`), so you choose which to make. Each one is checked for
  starting mid-thought (on "y", "pero", "so"...), a long pause inside it, and stopping before the point lands. A
  moment that a vertical crop would spoil (two people, a product held out to the side) can be made in 4:5 or square
  instead.
- **Captions people can read in time.** Captions now warn when two or more words flash by in under 0.8 s, when a
  caption goes faster than about 21 letters a second, or when one would wrap to more than two lines, with the times
  and what to change.
## 2026-11-28 · version 2.21.0

### Changed
- **Puppet videos are now their own plugin.** If you make puppet videos, install it once:
  `/plugin install puppet-video@malenaaza`, then restart Claude Code. Your puppet settings, voices and characters
  in `~/.video-editor/` stay as they are. If you ask the video editor for a puppet video without it, it tells you
  this line. The video editor itself is unchanged; this lets it be submitted to Anthropic's plugin directory, which
  doesn't list plugins that make synthetic voices.

### New
- **A privacy page** (`PRIVACY.md`): what stays on your computer and when the plugins go online, and an icon for the
  directory listing.

## 2026-11-28 · version 2.20.1

### Changed
- **The instructions Claude reads on every edit are a fifth shorter** (61 KB to 49 KB), so the rules that matter on
  every video are easier to follow. Detail for steps only some videos need moved, unchanged, to the files Claude
  reads before that step: first setup, links and the skill installed twice (`setup.md`), logging problems and
  reports to the author (new `feedback.md`), white balance, black and white and push in (new `look.md`), Shorts,
  screen recordings, chapters and thumbnails (new `youtube.md`), hashtags (new `posting.md`), and a brand's first
  zoom and look questions (new `brand-defaults.md`). The Spanish reading copy follows. A test keeps the file under
  52 KB and every reference file in its table.

### Fixed
- **The menu shows the explaining graphics.** "What can you do?" now has an **Explaining things** line: the checklist,
  steps, name bar, quote card, countdown, ring, bars, key phrase, subscribe button, section titles, notifications,
  picture in picture, web page, number tiles, before and after, tool cards, AI chat window and animated
  explanations. They worked when asked for, but new users never saw them offered. A test now fails when a new
  graphic is added without its menu entry.
- **The Spanish README and the Spanish copy of the skill** have the 2.20.0 graphics, and a test now fails when they
  fall behind the English ones.
- **Fillers are kept in the transcript whatever way the language is written.** The filler prompt (which makes
  Whisper write "eh", "mmm" down) was only found for a bare code like `es`; with `spanish`, `es_ES` or
  "Spanish (Spain)" it fell back to the neutral English one, and more fillers slipped through. Now all of those find it.

## 2026-11-27 · version 2.20.0

### New
- **A checklist for "three things".** When you announce a number of things and go through them ("si estás decidido a
  terminar tres cosas…"), the skill can show a checklist (`overlays.py checklist`, new template `Checklist`): two to
  five items, each appearing as you say it, with its number turning into a tick. Items show the words you name, or
  just 1, 2, 3 when you only count. The title ("3 cosas") pops in big with its number highlighted, and a
  "DONE" stamp can slam onto the list when you finish.
- **Steps for a process told in order** (`overlays.py steps`, new template `ProgressSteps`): three to six steps in a
  row (a column on vertical video), each lighting up as you say it while the one before turns into a tick.
- **A name bar and a quote card** (`overlays.py lowerthird` and `quote`, new templates `LowerThird` and `QuoteCard`): a
  name and role on a bar that slides in when you introduce someone, and a quotation whose words fade in as you read
  it out, with the author after.
- **A countdown and a progress ring** (`overlays.py countdown` and `ring`, new templates `Countdown` and
  `ProgressRing`): big numbers counting down with a ring that empties, then a word such as "¡YA!", and one percentage
  as a ring that fills while its number counts up.
- **Bars, a key phrase and a subscribe button** (`overlays.py barchart`, `highlight` and `subscribe`, new templates
  `BarChart`, `KeyPhrase` and `SubscribeReminder`): two to five bars that grow as you say their values, a phrase you
  stress on a marker sweep, and a subscribe button that slides in, gets pressed and turns into "subscribed".
- **Section titles and notifications** (`overlays.py chapter` and `notify`, new templates `ChapterTitle` and
  `Notifications`): the title of each part of a longer video on screen, with its number, and message notifications
  that stack up in a corner as you list them.
- **Picture in picture** (`overlays.py pip`, new template `PictureInPicture`): a picture or a short video (muted) in a
  framed window in a corner while you keep talking, on the phrase you choose. While editing, the skill now looks for these moments in the transcript and
  offers it.

## 2026-11-26 · version 2.19.0

### New
- **Five video ideas when you have no topic.** Ask for a script without a topic and the skill suggests five ideas from
  your niche, each with a working title, the hook it would open with and why it suits your audience, and writes the
  script for the one you pick. It remembers the ideas in your settings (`Video ideas:`) so it doesn't repeat them,
  and doesn't claim a topic is trending unless it searched and has the source.
- **Choices for the hook and the caption.** The animated title now comes in two or three wordings to pick from, each
  with a line on why it works, and the post caption in the ready-to-post pack comes in two or three tones. If you
  already gave a wording, or only want one caption, it uses that.

## 2026-11-25 · version 2.18.0

### New
- **The setup check now reports GPU memory and whether your computer could generate video locally.** It reads the
  video memory of an NVIDIA card (or the shared memory of an Apple Silicon Mac) and says `no`, `limited` or `yes`,
  saved in `my-setup.md`. Nothing uses it yet; it lets a future feature that needs a strong GPU skip asking and stay
  out of your menu when your computer can't run it.

### Changed
- **Hashtags aren't searched for every video.** If the brand's saved hashtag list was checked 7 days ago or less and the
  video is on the same topic, the skill reuses it and adds one or two specific tags; otherwise (older list, new topic,
  or you ask for fresh ones) it searches as before. In a batch it searches once and shares the result.
- **The AI clip question names the options.** When a script has AI clips, the skill used to ask "which generator do
  you use?" and mention only Google Flow. It now lists Google Flow, other online generators and ComfyUI (local, only
  offered when your GPU can run it), with a line on what each is like.

## 2026-11-23 · version 2.17.1

### Fixed
- **Batch editing is now offered at the start.** Version 2.17.0 only used the batch guide when a request already named two
  or more videos, so someone starting with one video never heard about it. Now, at the start of the first edit in a
  session, the skill asks once, in one line, whether there are more videos waiting and offers to edit them together. If
  it's only one video, or you say no, it edits one video at a time and doesn't ask again in that session.

## 2026-11-23 · version 2.17.0

### New
- **Several videos in one request.** `references/batch.md` explains how to edit two or more videos together: you answer
  the questions once for all of them, each video gets its own project folder, at most two run at the same time (they
  share the computer's processor), and you see all the cut plans and draft exports in one list and approve each before
  the final export. Shared files (`my-setup.md`, `skill-issues.md`) are written only by the main session. Editing one
  video at a time is unchanged.

## 2026-11-23 · version 2.16.0

### Changed
- **Graphics always start from your Remotion templates.** The guide used to say to use HyperFrames first whenever its
  skills were installed, so installing them for something else could make Claude build graphics from scratch instead
  of using the tested templates. Now Remotion and the templates come first; another tool such as HyperFrames is only
  used when you ask for it, for a graphic no template covers. Remotion's own Agent Skills, if you install them, help
  write new Remotion code.

### New
- **Letters behind you.** Big words in the background with you in front of them, partly covering them (the
  "text behind subject" effect), for a hook word or a title: `scripts/behindtext.py` draws them in the brand's font
  and colour, times them from the phrase that names them, and uses the background-blur mask (`bgmask.mkv`) to keep
  you, and anything you hold, in front. Guide: `references/graphics.md`, Letters behind you.
- **AI clips in scripts.** For educational videos, the script can now mark one to three clips made with an AI video
  generator (Google Flow by default, which has free daily credits) as `[CLIP] <file-name>: <prompt>`: visual metaphors,
  an intro scene, a break in a long talking-head stretch, never text, diagrams, app screens or real people (those stay
  screen recordings and animated graphics, which are exact). The prompts are written in English, end with the shape,
  "no text" and the brand's `AI clip style:` look, so the clips match. The shot list gets an "AI clips to generate"
  list ready to paste; after filming, `scriptcut.py` puts the clips in `edit-notes.json`, and the edit matches each one
  to the camera with `conform.py` and places it under the voice. It asks once which generator you use (`AI clips:`
  in `my-setup.md`) and reminds you about YouTube's label for realistic AI footage and about commercial use.
  When your computer is connected (the desktop app's built-in browser or Claude in Chrome), it makes the clips in
  Flow itself, keeps the best version of each and saves it in `clips/`; you only sign in to Google yourself, once.
  Guide: `references/script.md`.

## 2026-11-23 · version 2.15.0

### New
- **Choose the cover while you edit.** Once the cuts are settled, the skill shows 2 or 3 candidate frames from footage that
  survives the cuts and you pick the one you like (or name a moment). It is saved in `project.md`, and at the end only the
  title and the products are added to it. Before, the cover frame was picked at the end, without you.
- **Product images in the B-roll are noted at the start.** What is in the folder belongs to this video; an empty folder means
  the cover goes to shop websites or a video frame, as before.
- **Images that are already cutouts are used as they are.** `cutout.py` recognizes a transparent PNG (transparent all along the
  edge), only trims and pads it and still writes the check image; `--recut` cuts it out again. Photos are cut out as before.

## 2026-11-23 · version 2.14.6

### Faster
- **Building the masks is about 5 times faster** (the mask work on a close-up: 400 ms a frame before, 80 ms now,
  on a test frame; face tracking not included). Each part now works only where it matters (the face, the brows, each
  eye) instead of the whole frame, and the wide blurs (the forehead fade, the spot search) are done on a smaller copy:
  the masks come out the same, within a level or two out of 255 (`scripts/retouch/roi.py`). `mask.py` now prints its
  speed at the end. Three of the slow parts came in with 2.14.2 to 2.14.5. No need to rebuild masks you already have.

## 2026-11-22 · version 2.14.5

### Fixed
- **A grainy patch under the eyebrow in close-ups.** A patch of small bright specks (shimmery eyeshadow or
  highlighter, or a dry or bumpy patch of skin) is kept by the smoothing, so it stood out next to the smooth skin ("still some texture
  around the eyebrows"). The spot pass (`spots.mkv`) now also finds small bright specks and calms them
  (`shimmer_calm` in `retouch.json`, default 0.6; 0 turns it off; `shimmer_contrast`, default 8). Real reflections,
  eyes, lips and brows are never touched. **Rebuild your masks** (`mask.py`). Guide: `references/retouch.md`,
  Bright specks.

## 2026-11-22 · version 2.14.4

### Fixed
- **Eye whites looked grey and blotchy after Beautify.** The whites step lifted only the brighter half of each eye
  white and took the colour out of it, so a white with veins, spots, a shadow or a yellow tint came out in patches.
  Now the whole white is covered (not the iris or the lashes), a median takes out veins and small spots inside it,
  and it is lifted and de-coloured in one piece (`eye_white` still sets how much: 0.05, 0.09, 0.13 in the
  presets; 0 turns it off). **Rebuild your masks** (`mask.py`): `eyewhite.mkv` changed. Guide:
  `references/retouch.md`, Beautify.

## 2026-11-22 · version 2.14.3

### Fixed
- **Texture left under the eyebrows in close-ups.** The rule that keeps the brow's own hairs sharp also protected
  the skin next to them, and the band it protected grew with the face's size, so on a big close-up a strip of skin
  right under the brow (a shimmery lid, stubble, pores) stayed unsmoothed next to smooth skin. Now only a dark patch
  that is mostly inside the brow outline, or that is as thin as a hair, is kept; wider patches and round specks
  outside it are skin and are smoothed. The brow's hairs stay as sharp as before. The freckle pass from 2.14.1
  is now **off by default** (`spot_calm` 0, was 0.55): that diagnosis was wrong for the reporter, whose freckles
  never looked like dirt, and the skill shouldn't change a face's natural features unasked; set `spot_calm` to 0.55
  to turn it on (`spot_contrast` is now 14, was 18). **Rebuild your masks** (`mask.py`). If a band is still visible:
  `"brow_mode": "margin", "protect_brows": 10` in `retouch.json`. Guide: `references/retouch.md`, Grain under the brow.

## 2026-11-22 · version 2.14.2

### Fixed
- **A line across the forehead in close-ups.** The face outline the retouch follows ends in the middle of the
  forehead, and the skin mask faded out there over a fixed 9 px, so on a close-up the skin below was smooth and the skin
  above kept its fine texture and baby hairs, with a visible line between them that crawled as the head moved. Now the
  mask's outer edge fades over a share of the face's height (`forehead_feather` in `retouch.json`, default 0.04; 0 is
  the old edge), only into skin-coloured pixels, so hair and background aren't smoothed. **Rebuild your masks**
  (`mask.py`) for the fix to show. Guide: `references/retouch.md`, Hairline and forehead.

## 2026-11-22 · version 2.14.1

### Fixed
- **Freckles looked like dirt in close-ups.** A close-up smooths the skin twice, and a smoothing filter keeps small
  dark spots, so the freckles were the only texture left: "little black stains around the eyebrow", worst on the
  side of the face closer to the camera. Now a freckle keeps about half its contrast (`spot_calm` in `retouch.json`,
  default 0.55; 0 keeps spots as before, 1 smooths them away): the new mask `spots.mkv` and a last pass in
  `retouch.txt` do it, and moles, eyes, lips and brows are never touched. The eyebrow rule also stopped mistaking a
  freckle beside the brow for a brow hair (it kept it sharp and dark), and its distances now scale with the face's
  height. **Rebuild your masks** (`mask.py`) before the next retouch: the filter files take `spots.mkv` as input 4,
  and `retouch-blur.txt` takes the background mask as input 5. Guide: `references/retouch.md`, Freckles and spots.

## 2026-11-22 · version 2.14.0

### New
- **A saved list of word fixes** (`scripts/wordfixes.py`). Transcribers misspell brand names, products and foreign
  words the same way in every video ("sefora" for Sephora, "cupillon" for the French "goupillon"), and fixing them
  per video meant fixing them again every time. Now the fix is saved once, in `~/.video-editor/word-fixes.json`
  (your settings, outside the skill, so an update never touches it) and `captions.py` applies it to every video; a
  video's own `--fix` file wins, and `--no-personal-fixes` leaves it out. The skill asks once, "remember it for every
  video?", when you correct a word. With Whisper the right spellings also go to the model as a hint
  (`transcribe.py`); Parakeet takes no hints, so for it the list is the only fix. Guide: `references/setup.md`, Word fixes.

## 2026-11-22 · version 2.13.0

### New
- **AI chat window** for videos about AI: when you say what you asked an assistant, a clean chat window shows it.
  Your prompt types into the box with soft key clicks, it's sent, three dots "think", and the answer appears word
  by word, with lists as bullet points. Each turn starts as you say it. `scripts/chatwindow.py` works out the timing
  from your captions, and the new Remotion template `ChatWindow.tsx` draws it in your brand's colours, light, dark
  or warm (a theme that evokes Claude's look: cream, the answer in serif type, a coral send button), wide or vertical, full screen or over you. It's a generic chat design with the app's name (and its
  press-kit logo, if you have one), not a copy of any company's interface. Scripts mark prompts for it. Guide:
  `references/graphics.md`, AI chat window. The key clicks come from the same sound as the typewriter title.
- **Tool cards** for videos about AI: when you name a tool (Claude, Gmail, Notion...), a card with its logo and name
  slides in a beat before the word and leaves on its own, with a soft pop. Tools named in a row stack; a tool shown
  in the last 20 seconds isn't shown again. `scripts/toolcards.py` finds the names in your captions; the new
  Remotion template `ToolCard.tsx` draws them. Logos come from each brand's press kit; without one, a badge with
  the initial. Guide: `references/graphics.md`, Tool cards.
- **Web page, numbers, before and after** for educational videos (`scripts/overlays.py`, new templates
  `BrowserPage`, `StatTiles`, `BeforeAfter`): a real web page in a browser window that scrolls to what you mention
  and highlights it: a fine outline fitted to the words, with the rest of the page dimmed like a spotlight (a first
  version with a thick, tinted box hugging the text across the whole column looked crude), and a box out of view
  scrolls the page to it first; two to four numbers that count up as you say
  them, written the Spanish way; and a before and an after, images or texts, with the after sweeping in as you say
  it. Guide: `references/graphics.md`, Web page, numbers, before and after.

## 2026-11-22 · version 2.12.0

### New
- **Every cut checked by its sound** (`scripts/cutedges.py`), before the cut is rendered. Word times from a transcript
  are often 50 to 100 ms off, so a cut can land inside a word. It looks at the recording around every edge and lists
  cuts that start or end in the middle of a sound, scraps of removed words left at an edge, and pieces too short to
  see. `--fix` writes a corrected plan: a word cut in two is kept whole when most of it was kept and dropped whole
  otherwise (moving to "the quietest moment nearby" left half a word in a first test).
- **The opening checked** (`scripts/hookcheck.py`) on every finished video: a black or blank first frame, a clipped
  first word, more than half a second of silence before you speak, a sound effect on your first word, nothing
  written on screen in the first 1.5 seconds (most people start muted), and the words of the first 3 seconds, to
  judge whether they're the promise or the question.

## 2026-11-22 · version 2.11.0

### New
- **Every export is checked before it's delivered** (`scripts/checkexport.py`): black frames in the middle of the
  video, a single stray frame left by a cut (one frame unlike both its neighbours, which no contact sheet shows),
  picture and sound that end apart, sound that drops to digital silence, missing colour tags (some players then show
  faces darker and redder), and, with a transcript of the export, words clipped at a cut. A failure means fix and
  export again. The idea of checking the file itself came from comparing with another editing skill.

### Fixed
- **The final export now tags its colours as Rec.709.** It had no colour tags, so some players guessed and showed
  faces darker and redder. On FFmpeg 7 and later the tags have to be set on the frames (`setparams` at the end of
  the filter chain), because those versions ignore `-color_primaries` and the like; both are now in the export line.

### Changed
- **Calmer sound effects on animated explanations:** a soft pop as each box appears and one sparkle when the dot gets
  home, nothing on the arrows. The first version made 10 sounds in 17 seconds, which was too busy; it's still there
  as `--sounds-style lively`. Each sound now lands with its loudest moment on its cause (the sparkle used to sound
  0.16 s late), and each piece appears 0.2 s before you name it, which reads as in time. `references/sound.md` has
  the rule for every effect: a sound needs a cause on screen, never a whoosh under text.

## 2026-11-22 · version 2.10.0

### New
- **Parakeet, a second transcription engine:** NVIDIA's Parakeet v3 (through `onnx-asr`, no NVIDIA software
  needed) understands Spanish, English and 23 more European languages. On a computer without a graphics card it
  was about 5 times faster than Whisper in a first test, with the same words but for one. `transcribe.py
  --engine parakeet` writes the same transcript as Whisper, so the rest of the edit doesn't change; `hear.py`,
  `checkcuts.py` and `hunt_fillers.py` take it too. Whisper stays the default.
- **`scripts/asrcompare.py`** compares the two on a piece of your own voice: speed, text, the words where they
  disagree, the fillers each wrote, and how close each one's word times are to where your speech really starts
  after a pause (measured on the sound, since cuts are made there). Your choice is saved as `Transcription
  engine:` in your settings. Guide: `references/setup.md`, Transcription engines.

## 2026-11-21 · version 2.9.0

### New
- **Animated explanations** for educational videos: boxes, arrows and a dot that travels between them, showing how
  something works (how an MCP connects Claude to your Gmail, how a request goes and comes back). Each piece appears
  when you name it: Claude writes what the diagram has and the phrase that brings in each piece, and
  `scripts/explainer.py` finds those phrases in the captions, lays the boxes out (a row in a wide video, a column
  in a vertical one, with room for the arrows and their labels) and prints the timeline. The new Remotion template
  `Explainer.tsx` draws it in your brand's colours and font: each box in its own colour on a soft gradient, boxes
  pop in, arrows draw themselves and keep moving dashes along them, a glowing dot with a short trail travels the
  path and each box lights up as it passes. It comes with its own sound effects, timed to the picture: a
  pop as each box appears, a soft whoosh for each arrow and as the dot sets off, a tick at each box it reaches and
  a sparkle when it arrives (`explainer-sfx.wav`, mixed under your voice). Full screen, or over you with a transparent background. Guide:
  `references/graphics.md`, Animated explanations. When Claude writes a script it proposes them itself: one to three
  passages per educational video where something is explained that can't be filmed, marked with the boxes and
  arrows, and the lines written to name each piece once and in order, so the animation follows your voice. Without a
  script, it suggests passages after reading the transcript.

## 2026-11-21 · version 2.8.0

### New
- **A second camera for some lines:** film most of a video with your main camera and a few lines (the hook, the
  ending, a close-up) with your iPhone. `scripts/conform.py` makes each iPhone clip match the main camera before
  the edit: the same frame rate at a steady rate (phones record a variable one, which makes the sound drift), the
  same size (a clip filmed the other way round is cropped to fill, or put on bars), HDR turned into normal video,
  Rec.709 colour tags, and the same sound settings. `--check` only says what differs. The colour of the two
  cameras is still matched by eye in the grade. Guide: `references/cameras.md`, Two cameras.
- **Second camera at the same time:** when the main camera keeps recording and the iPhone films some parts from the
  side, `scripts/syncclip.py find` finds where each iPhone clip starts in the main recording by comparing their
  sound (to about a millisecond; a clip that doesn't clearly match is reported, not used, and drifting clocks are
  flagged), and proposes using its picture for the whole time it recorded. `build` then writes one recording with
  the iPhone's picture in those stretches and the main camera's sound throughout, so the voice never changes and
  the rest of the edit works on it unchanged. The skill asks once how you film with a second camera (at the same
  time or in separate takes) and saves it as `Second camera:`.
- **Shot list:** when some lines go on a second camera, the shot list says which camera films each line and groups
  the iPhone lines, so the phone is set up once.
- **Teleprompter:** with the first script the skill asks once whether you read from a teleprompter and on which
  camera, and saves it (`Teleprompter:` in your settings). If you do, it also writes `teleprompter.txt`: only the
  words you say, no markers or numbers, directions in capitals and brackets so you don't read them out, and a pause
  where each chapter ends. When the iPhone films from the side while you keep reading the main camera's
  teleprompter, every line is in it, with an `(IPHONE)` reminder before the iPhone parts; lines said into a front-on
  iPhone without a teleprompter go in the shot list to learn; with one on every camera, there is a file per camera.

### Fixed
- `conform.py`: on newer FFmpeg (7 and later) the conformed clip came out with no colour tags, because FFmpeg now
  takes them from the frames; they are now set on the frames too.
- `voice/leveljoin.py` (joining clips at one loudness) stopped with an error on FFmpeg 8 and later, which removed
  the `-filter_complex_script` option it used. It now passes the filter directly, which works on every version.
- With a second camera, the script's report is read per camera: lines filmed on the other camera are expected to be
  missing.

## 2026-11-21 · version 2.7.0

### New
- **Pixelate the faces of other people:** `scripts/retouch/pixelfaces.py` hides bystanders, customers or children
  and keeps the speaker sharp. `scan` finds and follows every face (with the face model the skill already uses) and
  writes a sheet with the speaker in green and everyone else in red; `build` makes the mask and prints the FFmpeg
  command; `verify` looks for any face still visible in the result. The detector misses faces under a tenth of the frame, so the scan searches the whole frame and overlapping squares
  (`--thorough` adds half-size squares, for faces of about 50 px). A face the detector loses for up to 1.5 s is
  covered by moving the box between the sightings, the box is held 0.4 s before and after, and the lost stretches
  are listed so you can look at them. Faces the detector misses (small, side-on, turned away) are added with
  `pixel_extra`; the speaker can be changed with `pixel_keep`. New settings `pixel_*` in `retouch.json`. Guide:
  `references/retouch.md`. It hides faces only: voices, name tags and licence plates stay.
- The mask is applied with alpha, not `maskedmerge`: `maskedmerge` squeezes a gray mask into video levels, and in a
  test 11,644 of 32,000 pixels of a pixelated face still held some of the original.

## 2026-11-19 · version 2.6.1

### New
- **Work folder at setup:** the first-use questions now ask where to keep working files (suggesting `~/video-work`),
  and `detect_setup.py folder [path]` checks it: it says whether it is inside OneDrive, iCloud, Dropbox or Google
  Drive (big videos time out there; Windows often syncs Documents and Desktop) and how much space is free. Claude
  creates the work folder, each video's project folder and its `build` folder itself. Older setups without a work
  folder are asked once.

### Fixed
- **Updates for a linked clone:** when `~/.claude/skills/video-editor` is a link or junction into a clone of this
  repository (how the skill's developer runs it), the weekly notice and `update_skill.py --check` now say to run
  `git pull` in that clone, and name the folder. Before, the notice said "update my skill", which then refused.
  The clone is also found from the skill's new place deep inside the repository.

## 2026-11-19 · version 2.6.0

### Changed
- **Grown-up puppets:** Lola, Max and Pixel are redrawn as adults in a flat editorial style, from the chest up behind
  a table on a warm neutral background, instead of round cartoon creatures on pink. Smaller almond eyes, thin brows,
  a nose, real hair (Lola: shoulder-length with a fringe and earrings; Max: short hair, beard and thin glasses) and
  calmer movement. `colour=` is now the clothes colour, and the new `skin=` and `hair=` set a person's skin tone and
  hair, so the characters can look like the people the video is for. Dialogues written before still work.

## 2026-11-19 · version 2.5.0

### New
- **Camera check:** the first time a video comes from a new camera, phone or app, `scripts/footcheck.py` reads how it
  was recorded and the skill tells you once what to change for the next recordings, in that app's own words: the
  frame rate for your country's lights (25 fps in Spain), the shutter (Blackmagic Camera records it: 1/50 at 25 fps),
  4K when Shorts will be cut from a horizontal video, Bluetooth sound (16 kHz, call quality), HDR, the front camera,
  and files squeezed by social or messaging apps. It recognises Blackmagic Camera (confirmed on a real file), the
  iPhone Camera app, Final Cut Camera, Android phones, Sony, GoPro and DJI; when it can't tell, it asks once. Results
  are saved per camera in your setup. Guide: `references/cameras.md`.

## 2026-11-19 · version 2.4.0

### New: puppet videos
- A second skill in the plugin, **puppet-video**: animated videos with no one on camera. One or two original
  cartoon characters (Lola, Max and the robot Pixel, drawn in code and recoloured with your brand's palette) say a
  script with a free voice made on your computer (Piper; Spanish from Spain and British English voices included),
  with mouth shapes matched to every sound (Rhubarb Lip Sync), blinking, breathing, expressions, and leaning in when
  they talk. Captions show the script's exact words (Whisper only gives the timing), and an optional translation
  goes under each line for language students. Use it for a helper character inside your videos or for short
  dialogues for students. `credits.txt` lists each voice's license and the credit line to add when it asks for one.

### New: background already blurred
- Before offering background blur, the skill now checks whether your camera already blurred the background (a
  phone's Cinematic or Portrait mode, or a lens wide open) with `scripts/retouch/blurcheck.py`, and doesn't add more.
  It also reminds you to check that a product held up wasn't blurred by that mode, which can't be fixed afterwards.

### New: for YouTube
- **Script first:** ask for a script and Claude writes it with chapters, screen recordings, graphics and Shorts
  marked, plus a shot list for filming in one sitting (`references/script.md`). After filming,
  `scripts/scriptcut.py` keeps the last good take of every line, removes the other takes and false starts, tells you
  which lines you didn't say and which talk isn't in the script, and turns the markers into the chapters and the
  Shorts. `scripts/shorts.py` then cuts each Short out of the long video with its words for vertical captions and the
  steps to finish it.
- **Shorts from your horizontal video:** `scripts/reframe.py` turns a wide video into a vertical one that follows
  you like a camera operator: still while you talk, a smooth move when you shift, keeping up when you walk, and a cut
  when the footage cuts. Film once in 4K, and get the YouTube video and the Shorts from the same recording.
- **Screen recordings for tutorials:** `scripts/screen.py` finds where the action is on the screen (typing, a menu,
  a result appearing), suggests zooms you can check on a contact sheet, and draws smooth zooms onto them. For Shorts
  it puts the screen on top and you below, centred on your face.
- **Chapters:** `scripts/chapters.py` turns the topics Claude marks in the transcript into the chapter lines for the
  YouTube description, with times that follow the cuts, checked against YouTube's rules (first at 0:00, at least 3,
  each at least 10 seconds). It can also embed them in the video file.
- **Thumbnails:** a new Remotion template, `Thumbnail.tsx`: your face big on one side and two to four huge words
  on the other, in your brand's colours, kept clear of the corner where YouTube shows the length, and checked at
  phone size. `face_box.py` now also prints the frame's size for it.

## 2026-11-18 · version 2.3.1

### Fixed
- Beautify no longer makes skin look grey. The glow lifted the skin's brightness but not its colour, so at
  `medium` the cheeks came out lighter and paler, and next to the original the face looked washed out. The glow
  now gives back, on the skin only, the colour the lift takes away, leaning very slightly to red so rosy cheeks
  stay rosy instead of turning orange (a whole-picture colour boost did that). The hue stays within about a degree
  of the original on light to deep skin tones, and a test checks it.

## 2026-11-17 · version 2.3.0

### Changed
- The skill is now a Claude Code plugin, "Video Editor for Creators". Install it with
  `/plugin marketplace add malenaaza/video-editor-skill` and `/plugin install video-editor@malenaaza`; updates come
  through the plugin system (turn on auto-update once). The skill itself works exactly as before, and your settings
  in `~/.video-editor/` are not touched.
- The skill moved to `plugins/video-editor/skills/video-editor/` in the repository. A `video-editor/VERSION` stub stays
  at the old place so copies installed the old way still learn about new versions.

### New
- A typewriter animation for the hook title (`"animation": "typewriter"` in `TitleCard`): letters typed one by
  one with a blinking cursor in the accent colour and a small bounce at the end, and `scripts/sfx/typing.py` for
  matching soft key clicks. Also fixed: the template's sample highlight word no longer leaks into real titles.
- Word highlight captions: a rounded box in the brand's accent colour wipes in behind each word while it's said,
  TikTok-style. Same captions, timing and position as the normal ones: `captions.py --remotion-props` writes the
  props for the new Remotion template `WordCaptions.tsx`, which renders them as a transparent overlay. Choose it in
  the `Captions:` line of your setup, or ask for it. (The look was tried first with a HyperFrames registry piece;
  the template is our own code.)
- A part in black and white: `scripts/mono.py` turns one or more parts of the video grey (a "before", a
  flashback), with a short fade out of and back into colour and a touch more contrast. Give the times, or a phrase
  you say ("from 'antes' until 'y ahora'"). Captions, titles and graphics stay in colour on top.
- A slow push in on your face at a key line, like a camera moving closer: `scripts/pushin.py` finds your face,
  eases in (1.15 by default), holds and eases back out, by times or by a phrase you say. It keeps your head in the
  frame (in a close-up, the forehead) and your mouth clear of the captions, lowering the zoom when there isn't
  room. Drawn with sub-pixel precision, so a slow zoom doesn't shake; captions and graphics stay still on top.
- Moving from the old install: "update my video-editor skill" brings an old copy up to date, then offers the move to
  the plugin; `update_skill.py --remove-old-copy` backs the old folder up and removes it (never a developer's clone).
  The updater never replaces a plugin install, and the skill warns once if it finds itself installed twice.

### Fixed
- A forced caption break (`|` at the end of a fix in `fixes.json`) was ignored when the transcript had a comma
  after that word ("Hypnotize," stayed in one caption with the next word).
- The background blur kept blurring the top of a product held in the hand (a serum's cap: 72% blurred with the
  old setting, up to 9% with the current one). The area kept sharp now also stretches past the fingers along the
  direction the hand holds the product (`hand_reach` in `retouch.json`), a hand the tracker misses is looked for
  again before its last place is used, and the area grows while it's lost. On the same frame the cap stayed sharp
  and most of the background was still blurred.

## 2026-11-17 · version 2.2.0

### New
- Product pop-in from B-roll: when you name a product, its photo (cut out) or a short clip from your B-roll pops
  in beside you for about 2.6 s, with a pop sound and, if you want, its name and price. `scripts/broll.py`
  indexes the B-roll folder (photos and clips, with a numbered contact sheet) and finds when each product is said
  and which file matches it (accents and plurals ignored); Claude checks the choice against the video and asks you
  before rendering. New Remotion template `ProductPop.tsx`, and a tested FFmpeg fallback without Remotion.
  `scripts/popplace.py` puts it beside the temple and never over the product in your hand: it finds the face
  and the hands, and goes smaller, lifts above them, uses the other side or drops the name when they're in the way.
  New lines in the setup: `B-roll folder:` and `Product pop-in:`.
- White balance measured, not judged by eye: `scripts/balance.py` finds the white and grey parts of the picture (or a
  region you point at), names the cast ("noticeable cool (blue) cast, 4.9%") and gives the filter that removes it. The
  user sees the frame as it is, with half and with the full correction, and decides. With the brand's colour boost
  it offers half first (`--strength 0.5`): the full correction plus the boost made skin clearly warmer on a real frame.
- The edit in numbers: `scripts/editreport.py` reports the length before and after, pieces kept, retakes and fillers
  removed, pauses left, loudness and true peak, and the picture details, and saves it next to the export.
- The cut plan offers 2 or 3 openings and endings to choose from, the brand's usual one first.
  (These three ideas come from comparing with another reels plugin; the code is our own.)

## 2026-11-17 · version 2.1.0

### New
- Users can send bugs and ideas to the author. When a user says something looks wrong, or wishes the
  skill did something it doesn't, Claude offers to send it: `scripts/report.py` writes a report in the
  user's language, adds the skill version and system, removes the home path and user name, saves it in
  `~/.video-editor/reports/`, and prints a link that opens a GitHub issue already filled in (and an email
  link if `video-editor/support.json` has an address). Nothing is sent without the user, and frames or
  videos are never included. New GitHub issue templates for bugs and ideas.

## 2026-11-17 · version 2.0.0

### New
- Updating without Git: say "update my video-editor skill" and `scripts/update_skill.py` checks the
  `VERSION`, backs up the installed skill to `~/.video-editor/backups/`, moves a `my-setup.md` that an
  older version kept inside the skill folder to `~/.video-editor/`, installs the latest version, and
  restores the old one if anything fails. It reports which files had been changed by hand, and never
  touches a skill that is linked to a Git repository. This is version 2.0.0 (`video-editor/VERSION`).
- Asking to update works in any language: the skill's description now mentions updating (so a request like
  "actualiza mi skill" loads it), and Rule 0 says to answer in the user's language.
- An optional weekly reminder: with `Update check: weekly` in `my-setup.md` (asked once), a session
  starts by checking quietly whether a newer version exists (`update_skill.py --weekly`), at most
  once every 7 days, and says one line if so.
- Problems the user notices while editing ("the skin looks bad at 3:32") are logged in
  `~/.video-editor/skill-issues.md` with the saved frame, the step and the settings in force, so
  the skill can be fixed later from the log and not from memory. `CLAUDE.md` tells a fixing session
  to start there.

## 2026-11-16

### New
- `beautify` in `retouch.json` (off, light, medium, strong): one setting for skin softening plus a
  soft glow, brighter under-eyes and whiter eye whites (`retouch/beautify.py`, `beauty.py`).
  No makeup and no reshaping, by design. Checked on real frames: the effects stay inside the skin,
  under-eye and eye-white areas.

### New (from a five-clip, 4:45 edit on real footage)
- `drops.py`: a second pass that removes fillers, held sounds and extra pauses from a finished cut
  without rebuilding masks. Every drop is a whole number of frames, picture and voice are cut
  together, and a time map moves the captions. `--list-pauses` audits a joined voice.
- `heldsounds.py`: finds held sounds ("deeee") with a strict spectrum test that clipped no word
  (an earlier detector clipped 12 of 27 cuts).
- `voice/leveljoin.py`: joins clips and levels them to a target that `loudnorm` can't reach on a
  quiet voice with clicks (it stopped at -13 LUFS when -11 was asked).
- `hear.py` transcribes short pieces alone; `asr.py` gives `hear.py`, `checkcuts.py` and
  `hunt_fillers.py` one `--engine` (openai or faster) and `--model` option. `hunt_fillers.py` also
  takes `--step`.
- `captions.py --on-cut` builds captions from a transcript of the cut voice (word times on a long
  source were up to 1 s off around pauses), `--drops` follows `drops.py`, `--two-lines` and
  `--dangling` break captions better.
- `crown` in `retouch.json` keeps a tall headband or hair above the head sharp in the background blur.

### Fixed (from the same edit)
- `cutplan.py` finds pauses by loudness against the voice's peaks instead of a fixed level, so
  pauses with a breath or click in them are removed (48 were left in a 4:45 cut), and it never
  cuts a whispered word as a pause.
- `cutplan.py filter` splits a long cut into several selects of 40 terms: FFmpeg stopped with
  "Cannot allocate memory" on one select with 128 terms.
- The instructions now say to run the filler hunt last, on the final joined voice (it found 8
  real fillers only there), to check cuts with the `medium` model, and to build blur masks on the
  render the colour keys were sampled on when the grade changes.

## 2026-11-15

**If you're updating from an earlier version:** copy `video-editor/my-setup.md` out before you
replace the folder, and put it back afterwards. The skill then moves it to
`~/.video-editor/my-setup.md`, where later updates can't delete it.

### New
- `cutplan.py` builds the cut plan: it finds the pauses, applies the retakes and fillers listed
  in `cuts.json`, snaps every cut to whole frames, and writes the FFmpeg filter that makes the cut.
- `captions.py` writes the captions for the cut in the brand's style, with a fixes file for
  misspelt product names.
- Each video's folder gets a `project.md` that records what's done, so an edit can continue in a
  new conversation without transcribing, cutting or building masks again.
- Retouch and blur levels for one video go in a `retouch.json` in that video's folder. The
  scripts are no longer edited per video. Colour keys for clothing and held objects are written
  as data there.
- A test suite (`tests/test_skill.py`) that GitHub runs on every push.

### Changed
- `SKILL.md` is about half its old size. Details for optional steps moved to
  `video-editor/references/` and are read only when a video needs them. A build order near the
  top shows the steps of an edit in sequence.
- Returning users get a one-line confirmation instead of four questions when the brand, its
  platforms and its usual call to action are already saved.
- `my-setup.md` is saved in `~/.video-editor/` instead of the skill folder.
- The background blur scripts keep only the head, neck and skin sharp by default. The cardboard
  box and red sweater keys that were built in as examples are now examples in `settings.py`.

### Fixed
- Products held up in the hand stay sharp when they stick out past the fingers: the area kept
  sharp around a hand is larger (`hand_pad` 120 instead of 60; the top of a lipstick was being
  blurred).
- The skin around the eyebrows and on the lid below them is smoothed like the rest of the face.
  The brows are protected by their own dark hairs instead of a 25 px margin around the whole
  brow, and the margin around the eyes is 15 px (`brow_mode`, `brow_contrast`, `protect_eyes` in
  `retouch.json`).
- Skin softening covers the far cheek when the head is turned: the tracker's outline ran through
  the middle of that cheek, so its outer strip kept every freckle. `mask.py` now adds the
  skin-coloured area that touches the face (`region_grow` in `retouch.json`).
- Skin softening and background blur work on faces cut in half by the frame edge. In a tight
  close-up the face tracker found no face, so the mask was empty and the skin was left
  unsoftened. The scripts now retry with the visible half mirrored across the edge
  (`facetrack.py`; `edge_faces` in `retouch.json`).
- Retouch and background blur can run together: `retouch-blur.txt` does both in one pass (the
  two separate filter files clashed).
- `blurmask.py` reads `clean.mp4`, as the instructions say.
- `hunt_fillers.py` accepts any audio or video and converts it itself; it gave wrong results on
  audio that wasn't 16 kHz.
- `checkcuts.py` stops when FFmpeg fails instead of reporting an empty transcript.
- `findfill.py` reads `plan.json` and allows for the speed-up.
- The setup template has the fields the skill saves: cutout Python, noise removal paths,
  Remotion license, usual call to action.
