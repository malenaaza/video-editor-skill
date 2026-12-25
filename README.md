# Video Editor for Creators: a Claude Code plugin for talking-head videos, and videos made without filming

**English** · [Español](README.es.md)



https://github.com/user-attachments/assets/aa4c613b-1997-4f54-aed8-40265f171824




<img width="1080" height="960" alt="cover-before-after" src="https://github.com/user-attachments/assets/63d6c838-5fdb-4293-abb4-8a602d206b84" />




A plugin for [Claude Code](https://claude.com/claude-code) that edits short-form and YouTube talking-head videos on your own computer with FFmpeg and Whisper. It also makes videos you don't film: Reels from a few pictures of you and your voice.

It installs **two skills**, and Claude picks the right one from what you ask:

| Skill | For | Say something like |
|---|---|---|
| `video-editor` | Videos you film | "edit this video for Reels" |
| `photo-reels` | Reels made from pictures of you and your voice | "make a Reel with my 6 photos and my voice", "make me a paper doll" |

You stay the director: it asks before it decides anything that's a judgment call.

## What it does

A user manual in PDF is in [docs/video-editor-manual.pdf](docs/video-editor-manual.pdf) (English) and [docs/video-editor-manual.es.pdf](docs/video-editor-manual.es.pdf) (Spanish).

### Cuts, speed and sound

- Removes retakes, pauses, fillers ("um", "uh", hums) and silent stretches, using word-level transcription, a filler-hunting second pass, and a mouth-movement check
- Speeds up delivery slightly (optional) while keeping your pitch
- Vertical (Reels, TikTok, Shorts) and wide (YouTube) exports, splitting long recordings into several videos
- Background noise and hum removal, voice polish and leveling, sound effects, animated emojis, titles and product tags (via Remotion), dark-footage fixes
- Sound effects: the skill ships pop, whoosh, sparkle, cash register and, new, a soft pop, a soft whoosh and a camera shutter (made with the free open-source Earshot, credited), and it can use Earshot, if you install it, to make more from a few words (a door, a coin, typing) on your own computer, free for any use; each effect is delayed so it is loudest on the word
- A choice of transcription engine: Whisper, or NVIDIA Parakeet (several times faster on a computer without a graphics card), with a tool that compares both on your own voice before you switch

### Captions, brand style and posting

- Captions (plain, or with each word lit up as you say it), titles, handle, end card and logos in your brand's colors and fonts, saved once and reused, with a warning when a caption flashes by too quickly to read
- A list of word corrections that's saved once and applied to every video: brand names, products and foreign words that a transcriber always misspells are fixed in your captions (and, with Whisper, given to the transcriber as a hint)
- Big letters behind you (the "text behind subject" effect): a hook word or a title in the background, with you in front of it, fading in as you say it
- New: things circling you (the orbit effect): products, logos, emojis or words go round you, in front of your chest and then behind your head, without crossing your face; in cut-out videos, you can circle a globe too
- New: floating screens: your screenshots and videos fly out of your laptop on the words you say, float half see-through beside your head, change places and size in front of you, and go back in
- New: your look, outfit or product changes on a finger snap (or when you cover the lens): two takes joined on the exact frame, with the background lined up and the light evened out if the camera moved a little
- New: open on the result, then rewind to the start like an old tape, so people see where the video is going
- New: freeze and pop-out: the video stops on a gesture, the room goes dark and you stand out as a cut-out with your name, or a product and its price, like the introduction of a film
- New: clones: two to four of you in one shot, talking to each other, joined along a line nobody crosses and shifted so they don't talk over each other
- A ready-to-post pack for each video: caption, hashtags and cover frame, or a cover with pictures of your products (you choose the cover frame while you edit; product images already cut out are used as they are)

### Look, retouch and cameras

- Face-tracked skin softening (face and neck, stronger on close-ups), an optional light beautify (soft glow, brighter under-eyes and eye whites, never makeup or reshaping) and teeth whitening, background blur that keeps held products sharp (and isn't added when your camera already blurred the background), a part in black and white, a slow push in on your face at a key line
- Pixelates the faces of other people in the shot (bystanders, customers, children) and keeps yours sharp: it follows every face, shows you a sheet to check, covers moments the detector loses, and checks the result for any face left visible. People who are small or far away (shop staff and customers in the background) need the thorough search; it hides faces only, not voices or name tags
- A second camera for some parts: your main camera films the whole video and your iPhone films a few parts from another angle. Filmed at the same time, it syncs them by their sound and switches to the iPhone's picture for those parts while your voice stays the main camera's; filmed as separate takes, it joins them. Either way it makes the iPhone clips match first (same frame rate, at a steady rate, same size, HDR turned into normal video) and marks in the shot list which parts go on which camera
- Log footage (Apple Log, S-Log and others) converted with the camera maker's official LUT
- Checks how each video was recorded (Blackmagic Camera, the iPhone Camera app, Android phones, Sony, GoPro, DJI) and tells you once what to change for better footage: frame rate for your country's lights, shutter, 4K, Bluetooth sound, HDR, front camera

### YouTube and Shorts

- For YouTube: Shorts cut from your horizontal video that follow you like a camera operator, ranked by how strong their opening is and checked for starts mid-thought and endings before the point (in 4:5 or square when a vertical crop would cut something off), screen recordings with smooth zooms onto the action (and a screen-above-you layout for Shorts), chapters for the description, and thumbnails with your face and a few big words

### Reels from your photos (the `photo-reels` skill)

- A 20-second Reel from six pictures of you and your voice: a hook in huge letters, a freeze with your name, you flying a small plane round a turning globe, a chat that types and a call to action, in your colours and font
- You as a paper doll, with your real face, big, on a small drawn body: it walks in and waves, drives past signs with your points and brakes, gets shut in a lift, walks a red carpet, cries until it floats, disappears under your comments (or under beauty products), gives its verdict at a dressing table, fills folders with what you name, gets rid of a pile of "final" files, jumps over your tips in a video game, changes clothes in a spin, wakes up with the alarm, works from home, walks to the shop in the snow or goes to bed: a whole "get ready with me" day
- The paper doll's everyday life: singing in the shower, a video call in pyjama trousers, a fitting room with marks, a shopping trolley whose total keeps going up, a parcel that bursts open, a before and after, the first coffee, tips on a treadmill, a dinner until the bill arrives, and "five more minutes" on the phone until 2 a.m.
- The paper doll as a video editor: a timeline that gets shorter as the "ehs" are cut, a request to Claude that puts the clips in order, take 27, an export stuck at 99 %, a crash without saving, raw against edited, a green screen (Paris, a beach, the moon, a city), no camera at all, a client's endless changes, and a video that goes viral
- More beauty scenes for the paper doll: a face mask until the doorbell rings, a routine in order, sun cream as a shield, two products on the scales, a podium of favourites, a magnifying glass on a label, the drawer of old products, a suitcase that will not close, a wheel that picks the makeup, and a live video
- New Year's Eve: twelve grapes with twelve strokes, the year turning over with a toast and fireworks, and the resolutions that will not last
- A cabin in the snow: snow sliding off the roof, a fire that warms the room, a block of ice that a cream breaks, a snowman with lipstick, a sledge ride and a door blocked by snow
- A trip to the beauty shop: "I'm only looking", lipstick shades on the arm, too many perfumes, the receipt, the bags and the last one on the shelf
- From the app to the shop: ordering on the phone and picking it up, and trying colours on the doll's own lips, eyes and skin, lovely in the app and awful in the mirror
- You in a spy film: hanging from a helicopter until a hand slips, coming down between lasers, cutting the wire at 00:01, pulling off a rubber mask with another of your faces under it, or a burning fuse that explodes into your title
- A light touch-up of your photos before they become a Reel, a paper doll or stickers: softer lines and skin, with your moles and features as they are, and soft or glam makeup for the dressier outfits
- You as a cut-out sticker presenter made from photos, with a sticker per idea, captions and soft sound effects (a paper-scrapbook look)

### Videos with no voice

- Videos with no voice, made of many short takes ("Get Ready With Me"): each take is cut down to 3 seconds at most, keeping the moment with the most movement, and the video opens with the last take (the finished look) as the hook

### Graphics for explainers and AI videos

- For educational videos: a real web page in a browser window that scrolls to what you mention and highlights it, two to four numbers counting up as you say them, and a before and after with a sweep (a weak prompt and a good one), and a checklist that ticks off "three things" one by one as you say them (with the items you name, or just 1, 2, 3), and a row of steps that light up one by one for a process told in order, a name-and-role bar when you introduce someone, a quote card that fades in the words you read out, a countdown for "in three, two, one", a ring that fills to the percentage you say, bars that grow as you compare numbers, a marker-style highlight for the phrase you stress, a subscribe button that gets pressed, section titles on screen, message notifications that stack up as you list them, and a picture or short video in a corner window while you talk
- Tool cards for videos about AI: when you name a tool, its logo and name slide in, tools named in a row stack, and a tool isn't shown again for a while
- An AI chat window for videos about AI: your prompt types with key clicks, it's sent, the assistant thinks and answers word by word, in your brand's colours, wide or vertical
- Animated explanations for educational videos: boxes, arrows and a moving dot that show how something works (how an MCP connects Claude to your Gmail, how a request travels), each appearing as you name it, in your brand's colours, wide or vertical, with pops and whooshes timed to the picture
- Graphics, emojis, product tags, zooms and sound effects are placed on the word they belong to, not by eye: a list of moments is matched to the words of the finished cut (accents and case ignored), each lands on a whole frame, and it says when a phrase isn't said, two things are too close, or it is getting busy

### Plan, approve and reuse

- Script first: ask for a script and it writes one (with no topic yet, it suggests five ideas, each with a hook, and writes the one you pick) with chapters, screen recordings and Shorts marked, and one to three AI clips for atmosphere (a visual metaphor, an intro scene) with prompts ready to paste into Google Flow or another generator (or, if you choose to set it up, made for you on your own computer with ComfyUI: optional, and only offered when your graphics card can run it), all in the same look and never for text, diagrams or real people; after filming it matches each clip to your camera and places it under your voice, plus a clean text for your teleprompter if you use one (it asks once); after you film it, it keeps the last good take of each line, tells you what you missed, and cuts the chapters and Shorts from it
- A storyboard you approve scene by scene, offered for every new video: a page in your browser with a Send to Claude button (it stays on your computer; you can also open the file and copy your answer), with your draft playing in a phone frame, a picture per scene, an optional app safe zone and 👍 or ✎ Change on each scene, or a table in the chat, with what is said, what is on screen and what each scene is for, so you can reply "OK 1, 2, 4; change 3: shorter". An approval only holds for the scene as you saw it: change a scene afterwards and it asks again, and the final export stops until every scene is approved (or you say to export anyway). Previews and test renders are never held up.
- Notes on a stretch: after a draft you mark a range ("0:12 to 0:18 change: caption smaller", "0:30 to 0:36 keep", "0:41 question: why the whoosh?") and only that gets changed. Keep marks are promises, questions get an answer and no edit, a change that overlaps a keep is flagged for you to decide, and after editing it checks that nothing outside the marks was touched
- Edit "like this video": give it a reel or video as a reference and it studies the look, then measures the pace (how often the picture changes, the longest still stretch, words a second, when the first word comes) and, after the edit, measures yours and says where it differs, so a "like this" edit doesn't end up at a different speed. It borrows the format, type and pace only, never the creator's lines or footage
- Several videos in one request: you answer the questions once for all of them, each video gets its own folder and runs the normal edit (two at a time, so the computer isn't overloaded), and you see every cut plan and draft together and approve each before the final export. One video at a time works exactly as before
- Notices when it runs on a temporary machine in the cloud and not on your computer, and tells you in plain words that it can't see your folders and that you need to download your videos
- Makes its own folders: at first setup it asks where to keep working files (suggesting `~/video-work`), checks that the folder isn't in OneDrive, iCloud, Dropbox or Google Drive (where big videos time out), and creates it and a folder for each video. You never make folders by hand

### Quality checks and fast previews

- Checks every cut by its sound before rendering (a word clipped in half, a scrap of a removed word, a cut that flashes by) and fixes it, keeping or dropping the word whole
- Checks the opening of every video: a black first frame, a clipped first word, silence before you speak, a sound effect on your first word, nothing to read with the sound off, and what the first 3 seconds say
- Checks every export before it's delivered: black frames, a stray single frame left by a cut, picture and sound that end apart, sound that cuts out, missing colour tags, words clipped at a cut, and captions, titles or tags hidden under TikTok, Reels or Shorts buttons
- Runs the export and opening checks in one command that names what to fix for each problem, re-checks after each fix, and stops to ask you when the same failure comes back three times
- Graphics are checked against the face: for each title, tag, emoji or pop-in it finds the face at several moments while the graphic is on, measures how much of it is covered, and fails at 4% or more with which way to move the graphic
- Faster changes: it remembers which slow render steps are already done (the retouch, each graphic, the letters behind you), so changing one title doesn't redo the retouch, the masks can be built on several cores at once (about twice as fast on 4 cores in a test), and the retouch itself now comes last, after you have approved a draft without it, and it can show you one stretch of the edit as a quick half-size preview with the graphics, captions and sound in place. The final export is always made in full and checked

You don't need to remember this list: ask the skill "what can you do?" for a menu, and before each edit it suggests the extras that fit that video.

## Publish to Instagram

The skill can post a finished video to Instagram as a Reel, with a Story, and with hashtags. The script is `plugins/video-editor/skills/video-editor/scripts/instagram/publish_reel.py` (standard library only).

- **Accounts stay on your computer.** Each account's token is saved in its own environment variable, and the skill never asks for it in chat.
- **You approve each post.** It runs a dry run first, then shows the account, video, caption and hashtags, and waits for your yes.
- **Set up once per account:** a Professional Instagram account, added as a tester of a Meta app you control. the skill's instructions list the steps.

## Adjusts to your computer

On first use it runs `scripts/detect_setup.py`, which checks your CPU and GPU and **test-encodes video with every hardware encoder your FFmpeg has**: NVIDIA (NVENC), Intel (Quick Sync), AMD (AMF) and Apple (VideoToolbox). It recommends the fastest one that actually works, checks whether Whisper can use an NVIDIA GPU, and reads your GPU memory to say whether the computer could generate AI video locally. Then it asks you the few things it can't detect: your cameras, whether you shoot Log, your languages, your brands and where finished videos go. Everything is saved to `~/.video-editor/my-setup.md`, so it never asks twice.

Working renders use the hardware encoder for speed. The final export always uses `libx264` at high quality, so the result looks the same on any computer.

## Install

The skill is a Claude Code plugin. In Claude Code, type these two commands (or paste them in a terminal with `claude` in front, without the slash):

```
/plugin marketplace add malenaaza/video-editor-skill
```

```
/plugin install video-editor@malenaaza
```

That installs both skills. Restart Claude Code, then ask for an edit ("edit this video for Reels: ..."). The first time, it checks your computer and asks a
few setup questions.

**Already installed it the old way** (a `video-editor` folder copied into `~/.claude/skills/`)? Say "update my video-editor skill" (or *actualiza mi skill*). Claude brings that copy up to date and then moves you to the plugin: it installs the plugin, makes a backup of the old folder and removes it, so Claude doesn't find the skill twice. Your settings in `~/.video-editor/` stay as they are.

It runs on your computer, so it's meant for Claude Code (the terminal, IDE extensions, or the Code tab in the Claude desktop app). In a regular Claude.ai chat it can't reach your files or your installed tools.

### Updating

Plugin updates come through Claude Code's plugin system. Type `/plugin`, open **Marketplaces**, choose **malenaaza**, and update, or turn on **auto-update** there once so new versions arrive by themselves. Then start a new Claude Code session. If you allow it (it asks once), Claude also checks once a week and tells you in one line when there is a new version; it only contacts GitHub and sends nothing about you.

- **Your settings are safe.** They live in `~/.video-editor/my-setup.md`, outside the skill, and an update never touches them. Each video's own settings (`retouch.json`) are in that video's folder.
- **Please don't edit the skill's own files.** Preferences go in your settings, and Claude saves them there when you ask for a change ("less blur", "always put my logo here").
- **Want your own version of the skill?** Make a copy of the repository on GitHub (a "fork") and add your copy as the marketplace instead.
- **Without the plugin system:** you can still copy the two folders in `plugins/video-editor/skills` into `~/.claude/skills/` and say "update my video-editor skill" to update it. A developer's clone linked there is updated with `git pull`.

### What it installs on first use

On first use it walks you through installing what's missing:

- FFmpeg 7+ and yt-dlp
- Python 3.10–3.12 with `openai-whisper` and `faster-whisper`
- For retouch, blur and the mouth check: `mediapipe` and `opencv-python`, plus Google's MediaPipe face and hand models
- Optional: Node 20+ for Remotion graphics, rembg for product cutouts on covers, and an RNNoise model (or DeepFilterNet's `deep-filter`) for noise removal
- If you shoot Log: your camera maker's official LUT, which you download yourself



## What's tested

It was developed and used on Windows 11 with an Intel laptop (Intel Arc graphics, Quick Sync), on Spanish and English videos. NVIDIA was tested on a Windows 11 desktop with an RTX 5060 Ti (16 GB): the NVENC settings for in-between renders (1.8 to 4 times faster than the CPU, the same quality), Whisper on the GPU (about 4 times faster, the same words) and ComfyUI clips. The AMD and Apple encoder settings and the macOS / Linux commands are included but haven't been tested on real hardware yet. Every encoder is test-encoded before it's used, so a setting that doesn't work on your machine is never picked. Reports and fixes are welcome.

The skin mask's colour thresholds were tuned on light-to-medium skin. The skill tells Claude to check the mask and adjust them on the first retouch for each person (see `skin_cr_min` in `scripts/retouch/settings.py`). Values for one video go in a `retouch.json` in that video's folder, so the scripts themselves are never edited.

## Files

The full directory tree, with one line on what every script, template and guide does, is in [docs/architecture.md](docs/architecture.md). The main parts: `plugins/video-editor/skills/video-editor/` (the skill: `SKILL.md`, `references/`, `scripts/`), `tests/test_skill.py`, `docs/` (the manuals) and `CHANGELOG.md`.

## Found a bug, or have an idea?

Tell Claude, in your own words: "the skin looks bad at 3:32", "I wish it could add music". It keeps a note on your computer, and offers to send it to the author. If you say yes, it writes a short report (with no names, personal folders, frames or videos), shows it to you, and gives you a link that opens it on GitHub, already filled in: you just click Submit (you need a free GitHub account). If an email address is set, you can send it by email instead.

Fixes and new ideas reach you when you update: "Update my video-editor skill" (or "Actualiza mi skill").

## Tests and changes

`tests/test_skill.py` runs the cut plan, captions and filter files on a small generated clip (it needs Python, FFmpeg and numpy; the colour key test also needs OpenCV). GitHub runs it on every push. `CHANGELOG.md` lists what each update brings.

```bash
python tests/test_skill.py
```

## Licenses

The skill, scripts and sound effects are under the MIT License (see `LICENSE`). Tools it uses have their own licenses: FFmpeg (LGPL/GPL), OpenAI Whisper (MIT), faster-whisper (MIT), MediaPipe and its models (Apache 2.0), yt-dlp (Unlicense). Remotion is free for individuals and companies of up to 3 people; larger companies need a paid license. Camera LUTs belong to their makers and aren't included.

Only edit and download videos you own or have the right to use.
