# Script first (YouTube, longer videos and Reels or TikToks)

Part of the video-editor skill. `<skill>` is the folder that holds SKILL.md; rule numbers refer to SKILL.md.

Read this when the user asks for a script, or brings one, for a video they're going to film. The script is the plan
for everything that follows: Claude writes it with markers, the user films it, `scriptcut.py` keeps the right take
of every line, and the markers become the chapters and the Shorts.

## 1. Write the script

**No topic yet?** Don't ask the user to invent one. Suggest five video ideas from the brand's niche (`Niche and hashtags:` in `my-setup.md`), each in one line: a working title, the hook line it would open with, and why it suits this audience. Mix a few kinds (a how-to, a mistake to avoid, a before and after, a myth, a question viewers ask), and skip any idea listed in the brand's `Video ideas:` line, which holds what has been made or shown before. These are suggestions from the niche, not a claim that a topic is trending: say so, and only say a topic is popular if you searched for it and have the source. When the user picks one, save it in `Video ideas:` with the date, and write the script. Don't write a script until they choose. **For short videos the user may pick several** ("I'll film 3 of these"): ask the length and the questions below once for all of them, save every pick in `Video ideas:`, and write one script per video, each in its own `script.md` in its own project folder, with different hooks so the videos don't repeat each other.

Ask only what's missing: the topic, who it's for, the length (8 to 12 minutes is typical for a YouTube tutorial),
and the call to action. Write in the language and variant in `my-setup.md` (`Languages:`), for example Spanish from
Spain ("vídeo", "ordenador", "vosotros"), in the brand's voice (Rule 5). Research any fact, tool, price or feature you
mention, and don't state what you couldn't check.

Save it as `script.md` in the project folder (never overwrite an existing one), in this format:

```
# Edité mis vídeos con IA: así funciona

Hola, soy Malena y hoy os enseño cómo edito mis vídeos con IA.

## [CHAPTER] Qué hace la skill
[SCREEN] Claude Code: escribir "edita este vídeo para Reels" y esperar el resultado
[SHORT "La IA que me ahorra dos horas"]
Le pido a Claude que quite las pausas y los errores.

Y en dos minutos tengo el vídeo listo.
[/SHORT]

## [CHAPTER] El resultado
> mirar a cámara, sonreír
Este es el resultado final. ¿Qué os parece?
```

- **One paragraph per spoken line,** with a blank line between. Short sentences, said the way the speaker talks, not
  written prose: if a line is hard to say in one breath, split it.
- **Markers on their own lines,** in English or Spanish (`[CHAPTER]`/`[CAPÍTULO]`, `[SCREEN]`/`[PANTALLA]`,
  `[GRAPHIC]`/`[GRÁFICO]`, `[CLIP]` (the same in both), `[SHORT "Title"]`/`[/SHORT]`). `>` lines are directions to the speaker, never spoken.
- **The opening:** the first line is the hook, said within 5 seconds: the promise or the question, not a greeting. After the export, `scripts/hookcheck.py` checks it (SKILL.md, Rule 11): it prints the words said in the first 3 seconds, to judge with the user against this.
  The intro (before the first chapter) stays under 30 seconds.
- **A short video (a Reel or a TikTok):** write one part, with no chapters and no `[SHORT]` markers. If the user doesn't say
  how long it is, ask (15 to 60 seconds is typical), and write to that length. The first line is the hook, said within 3 seconds.
- **Chapters (longer videos):** 3 to 8, each covering one idea, with short titles (under 40 characters) that viewers would search for.
- **Shorts (longer videos):** mark 3 to 5 passages, each 30 to 60 seconds when said (about 75 to 150 words in Spanish or English),
  that work with no context: the first line is its own hook, no "as I said before", and it ends on a complete idea.
  Give each a title that works as the Short's hook on screen.
- **Screen recordings and graphics:** a `[SCREEN]` line before the line it illustrates, saying exactly what to show;
  a `[GRAPHIC]` line for a diagram or a list to animate. Switch between the speaker and screen or graphics every 20
  to 40 seconds, so the video keeps moving.
- **In a video about AI, show the prompts:** when the speaker says what they ask an assistant, mark it
  `[GRAPHIC] chat: <app>; prompt "..."; answer "..."` so it becomes an AI chat window (`references/graphics.md`),
  and write the line so it names the asking and the answer ("le pido a Claude que…", "y me dice…").
- **Propose the animated explanations yourself:** don't wait to be asked. In an educational video, look for the
  passages where the speaker explains how something works that can't be filmed: how parts connect (Claude, an MCP
  server and Gmail), how a request goes and comes back, the steps of a process, what talks to what. Mark one to
  three of them per video (not every passage: they lose their effect), each as a `[GRAPHIC]` line with the boxes in
  order, the arrows and the dot's trip, for example
  `[GRAPHIC] explanation: Claude 🤖, Servidor MCP 🔌, Gmail 📧; Claude -> Servidor MCP "pide"; Servidor MCP -> Gmail
  "conecta"; dot: Claude > Gmail > Claude`. Then **write the lines under it so they name each piece once, clearly,
  in the order it should appear** ("Por un lado está Claude. Por otro, un servidor MCP. Claude le pide algo al
  servidor, y este habla con tu Gmail..."): those words are what bring each box in (`say` in `explainer.json`,
  `references/graphics.md`, Animated explanations), so the animation follows the voice with no extra work. Keep a
  passage like that to 10 to 30 seconds and up to 6 boxes.
- **Propose AI clips for atmosphere, never for facts.** A clip made with an AI video generator (Google Flow by
  default, or the `AI clips:` tool in `my-setup.md`) suits what can't be filmed and doesn't need to be exact: a
  visual metaphor (data flowing, a brain made of light, a city of servers), the channel's intro scene, a short
  break in a long talking-head stretch. Never use one for anything the viewer has to read or trust: text, a
  diagram, an app's screen, a real product, a real person, numbers. Those are a `[SCREEN]`, an animated
  explanation, a chat window or a tool card, which are always exact. Mark one to three per video, each on its own
  line before the line it covers: `[CLIP] <file-name>: <prompt>`, for example
  `[CLIP] red-de-luz: slow push-in through a dark space full of glowing threads of light connecting small nodes,
  soft blue and teal light, shallow depth of field, cinematic, 16:9, no text, no people`. The file name is short,
  lowercase, with hyphens, and unique in the video: the user saves the clip under that name. Write the prompt in
  English (generators follow it best), in one sentence that says the subject, the camera move, the light and the
  look, and always ends with the shape (16:9 for YouTube, 9:16 for a vertical-only video), "no text" (generators
  write garbled letters) and "no people" unless a person is the point. End every prompt in a video with the same
  look words, from the brand's `AI clip style:` line when it has one, so the clips match each other. A clip covers
  4 to 8 seconds of voice: write the line under it so that much of it can play over the clip.
- **The end:** the takeaway in one line, then the call to action.

Show the user the script and adjust it with them before they film. Point out the animated explanations you
marked, in one line each ("At 'cómo funciona un MCP' an animation: Claude, the MCP server and Gmail with arrows"), so
they can drop or add one. Do the same for the AI clips ("At 'una red de neuronas' an AI clip: threads of light
connecting nodes"). The first time a script has one, ask once which generator they use, naming the real options, and save the answer in the
`AI clips:` line of `my-setup.md`:
  - **Google Flow**: the best quality of these, with free daily credits; you paste each prompt and save the clip.
  - **Another online generator** (Runway, Kling, Veo and others): the same paste-and-save steps; credits and prices vary.
  - **ComfyUI, on this computer**: free for each clip and private, but local models make shorter clips of lower
    quality, need a strong GPU and are slow. Say it only when the GPU line in `my-setup.md` says `yes` or `limited`
    (see `references/setup.md`); on `no`, don't offer it. It stays optional: nobody needs ComfyUI for anything
    else. When they choose it, set it up once with them (`references/setup.md`, ComfyUI) and save `ComfyUI` in
    `AI clips:`; then the clips are made with `scripts/comfyclip.py` (shot list, below).
    **Prompts for ComfyUI** name one concrete thing to film: an object, a material, a close-up, a place ("macro
    shot of a glowing fibre-optic network, thin threads of light linking tiny bright nodes, slowly drifting closer,
    deep black background"), never only a mood or an empty space ("a dark space full of light"): local models fill
    a vague, empty frame with a person, and saying "no people" doesn't stop it (they read "people" as something to
    show). Leave out the shape and "no text, no people" for them; `comfyclip.py` drops those parts anyway if a
    prompt has them.

Then ask once, for the brand, whether to
keep a look for every clip (for example "soft blue and teal light, dark background, cinematic"), and save it in the
brand's `AI clip style:` line.

## 2. The shot list

Write `shotlist.md` next to it, for filming in one sitting:
1. **Camera:** every spoken line in order, numbered, with the `>` directions. Remind the user to repeat a line from
   its start when they trip (the last complete take is kept), to film horizontal in 4K with the speaker in the middle
   third if Shorts will be cut (Rule 6), and to pause a second before each line.
   When the user films some parts with a second camera (an iPhone for the hook, the ending or a side view), add
   which camera films each line, `[main]` or `[iPhone]`. Filming at the same time, the `[iPhone]` marks say when to
   have it recording; in separate takes, group the iPhone lines so the phone is set up once. Two or three parts per
   video are plenty. The settings to match are in `references/cameras.md`, Two cameras.
2. **Screen recordings:** every `[SCREEN]` note as a separate short clip to record, with the tips in Rule 6
   (bigger text, Do Not Disturb, nothing private on screen).
3. **Graphics:** the `[GRAPHIC]` notes, made later in the edit.
4. **AI clips to generate:** every `[CLIP]` as a numbered item with its file name, the prompt ready to paste, the
   shape and the length (8 s, the usual longest; it's cut to fit later). Tell the user to make two or three versions
   of each and keep the best, to download it as MP4 at the best quality the plan allows, and to save it in the
   project's `clips/` folder (or next to the recording) under the file name given, for example `red-de-luz.mp4`.
   **Make them yourself when you can.** When `AI clips:` is Google Flow and a browser on the user's computer is
   available in this session (the Claude desktop app's built-in browser, or Claude in Chrome), generate the clips
   there instead of handing over the list, once the user has approved the script: open Flow
   (https://labs.google/fx/tools/flow), paste each prompt, make two or three versions, look at them, keep the one
   with no stray letters or odd details, and download it as MP4 into the project's `clips/` folder under its file
   name. Never type a password: if Google asks to sign in, stop and ask the user to sign in themselves in that
   browser, then carry on. If the daily credits run out, keep what's done and give the rest of the list. Afterwards,
   tell the user in one line which clips are ready and which, if any, are left. With no such browser, give the list
   as above.
   **With ComfyUI** (`AI clips: ComfyUI` and its `ComfyUI:` line in `my-setup.md` says set up), make them on the
   user's computer once they approve the script, from the project folder:
   `python -I <skill>/scripts/comfyclip.py make --script script.md --versions 2 --out clips`. It makes every
   `[CLIP]` that has no file in `clips/` yet, two versions each (`<name>-v1.mp4`, `<name>-v2.mp4`), and never
   overwrites a file. ComfyUI must be running first: check with `comfyclip.py check`, and if it isn't answering, ask
   the user to start it. Local clips are slow (minutes each, more on a `limited` GPU): say so before starting, and
   on a laptop run the power check first (`references/setup.md`, Power). Look at a frame from each version, keep
   the one with no stray letters or odd details, and rename it to `<name>.mp4`. The local model sets the shape:
   pass `--size` (for example `832x480` for 16:9, `480x832` for 9:16; both divisible by 16) when the workflow's
   own size doesn't match the video. If a clip fails, say which and why in one line (a missing model is the usual
   reason: it names the node), and offer the prompt to paste into an online generator instead.
   Two notes, once per video in one line each: when a clip looks real (a realistic person or place), YouTube asks
   for it to be labelled as altered or synthetic content when uploading; and if the channel earns money, check that
   the generator's plan allows commercial use.

**Teleprompter.** Don't assume one. If `my-setup.md` has no `Teleprompter:` line, or it says `not asked yet`, ask
once when you show the first script: "Do you read from a teleprompter when you film? On which camera?" Save
`none`, `on the main camera` or `on every camera`. When they use one, also write `teleprompter.txt`, plain text that
any teleprompter app can open:
- only the words they say, in order, one line per paragraph, with a blank line between lines;
- no markers (`[CHAPTER]`, `[SCREEN]`, `[SHORT]`...) and no numbers: they would be read out;
- the `>` directions on their own line, in capitals and brackets, so they stand out and aren't read: `(LOOK AT THE
  CAMERA, SMILE)`, in the script's language;
- a line `(PAUSE)` where a chapter ends, so there's a natural place to stop and restart.
The teleprompter holds every line the user reads from it. Ask where the second camera points:
- **from the side, while they keep reading the main camera's teleprompter** (the usual way): every line goes in
  `teleprompter.txt`, and an `(IPHONE)` line before each `[iPhone]` passage reminds them to have it recording;
- **at them, as a second front-on angle without a teleprompter:** those lines are said into the iPhone, so put them
  at the top of the shot list to learn instead (they are short);
- **at them, with a teleprompter on each camera:** write `teleprompter-main.txt` and `teleprompter-iphone.txt`.

## 3. After filming: follow the script

Transcribe the camera recording (Rule 3), then in the build folder:

```
python -I <skill>/scripts/scriptcut.py script.md <transcript.json> --cuts cuts.json
```

With a second camera filming at the same time, run this on `angles.mov` (`references/cameras.md`), which has every
line. In separate takes, run it on each camera's recording: the `[iPhone]` lines are expected to show as not said in
the main camera's report, and the other way round, so only report lines missing from both.

It keeps the last take that says at least 80% of each line, removes the other takes and the false starts (two or
more words, then a restart), and writes `script-report.md`. Read the report and tell the user, briefly:
- **lines not said** (they record them, or you rewrite around them);
- **incomplete takes** (check the line still makes sense);
- **talk not in the script:** it's kept until the user decides. An ad-lib can be the best moment; a "this I'll
  record again" aside should go. Add the ones to drop to `cuts.json` as `remove` ranges, or run again with
  `--drop-unscripted` when none should stay.

Then the edit goes on as usual: `cutplan.py build` with that `cuts.json`, the fillers passes (Rule 3), retouch,
captions. `scriptcut.py` also wrote:
- `chapters.json`: run `chapters.py chapters.json` once `captions.json` exists (Rule 11, Chapters);
- `shorts.json`: the Shorts, for `shorts.py` (below);
- `edit-notes.json`: where each screen recording and graphic goes (before which words). Place the zoomed screen
  clips (`screen.py`, Rule 6) and the graphics there, while the speaker's voice continues over them where it fits.
  **AI clips** (`"kind": "clip"`; the file name is the text before the colon): find each one in `clips/`, and say
  in one line which are missing before going on (the edit can go ahead without them and add them later). Make each
  one match the camera first: `python -I <skill>/scripts/conform.py clips/<name>.mp4 --like <camera recording>`
  (same frame rate, size and colour tags; `references/cameras.md`). Then cut it into the wide edit like a screen
  clip, starting at the words in `before`, for the length of the voice it covers (at most the clip's own length,
  usually 4 to 8 s), with the speaker's voice over it and the clip's own sound left out, unless the user wants it
  quiet underneath. Don't zoom, retouch or blur it, and keep captions on top of it as everywhere else. Look at a
  frame from each placed clip, because a generated clip can carry stray letters or an odd detail: if one does, tell
  the user and offer to drop it or to place a different version.

Without a script, Claude can still write `shorts.json` after reading the transcript of the finished video: 3 to 5
moments that stand alone, each with a title, a phrase where it starts (`say`) and one where it ends (`until`).

**Choosing the moments** (with or without a script):
- **Start on the hook itself:** the promise, the question, the surprising result. Not on the setup before it, and
  not on a word that links back ("y", "pero", "entonces", "so", "and"): someone scrolling has none of that context.
- **End just after the point lands:** the answer, the result, the punchline. No trailing "bueno…", no lead-in to
  the next topic.
- **It must make sense alone:** no "as I said before", no "this one" pointing at something shown earlier. If it
  needs one line of context, the title can carry it.
- **Rank them:** list them strongest opening first, each with `why`, one line on what makes its first seconds
  work. `shorts.py` writes `shorts/ranking.txt`: show it to the user with its warnings, and let them pick which to
  make. Don't make all five if the last ones are weak.
- **Choose the shape:** `"format": "9:16"` by default. When a vertical crop would cut off what matters (two people
  side by side, a product held out to the side, a wide shot of a room), use `"4:5"` (1080x1350, the Instagram feed,
  also fine on TikTok and Shorts) or `"1:1"`: a weaker shape that shows everything beats a vertical crop that
  doesn't.

## 4. The Shorts

On the finished long video **without** captions or titles (they're made again for the vertical size):

```
python -I <skill>/scripts/shorts.py shorts.json --video <wide video without captions> --captions captions.json
```

For each Short it writes `shorts/short-N/` with its times, its words (for vertical captions with
`captions.py --on-cut`) and `steps.txt`, the commands in order: cut the piece, reframe it to vertical
(`reframe.py`), captions, the hook title and a closing line pointing to the full video ("Vídeo completo en mi
canal"), and the final export. Follow the steps, check a frame from the start, the middle and the end of each Short,
and give each its own ready-to-post pack (Rule 11). It flags a Short under 15 s or over 60 s, one that starts on a
linking word, a pause of more than 1 s inside it, and an ending with no full stop: adjust its phrases and run it
again. Check each vertical Short with `safezones.py` (SKILL.md, Rule 6).
