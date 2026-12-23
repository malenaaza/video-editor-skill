# Animated graphics: Remotion templates and emojis

Part of the video-editor skill. `<skill>` is the folder that holds SKILL.md; rule numbers refer to SKILL.md.

Graphics are made with Remotion, run through `npx`, and the ready-made templates below: use a template whenever one fits, because each is tested with this skill's scripts. Other motion-graphics tools the user may have installed (HyperFrames, for example) are only for a graphic no template covers, and only when the user asks for that tool. If Remotion doesn't work, build the graphic with FFmpeg and say so. Remotion's own Agent Skills (`/remotion-best-practices` and others), when installed, help write new Remotion code; this file still decides which template is used and how it's placed.

Remotion builds motion graphics from React code: intros, outros, lower thirds, animated titles and charts, not cutting footage. Cuts, captions and export stay in FFmpeg. Add each graphic as a new composition in `src/Root.tsx`, and don't change or remove existing ones unless asked. Copy logos and images into its `public` folder first.

Licensing: Remotion is free for individuals, non-profits, and for-profit organizations with up to 3 employees. Larger for-profit organizations need a paid Company License. Ask the user once, if a video is for a business, and save the answer in `my-setup.md`.

Use the brand's colors, font and logos (Rule 5), and match the resolution and frame rate of the video the graphic goes into. Render overlays with a transparent background, and full-screen pieces (intro, outro) as normal video:

```
npx remotion render src/index.ts <composition-id> out/overlay.mov --codec=prores --prores-profile=4444 --pixel-format=yuva444p10le --image-format=png
npx remotion render src/index.ts <composition-id> out/intro.mp4 --codec=h264 --crf=16
```

Then bring the result into FFmpeg and do the final export as in Rule 6. Look at a few rendered frames before using it.

**On vertical video, keep every graphic inside the area the apps leave clear:** TikTok, Reels and Shorts cover
roughly the bottom 300 to 320 px, the top 235 px (Instagram's "Reels / Friends" menu; TikTok's "Find related content" search bar covers a handle there) and 85 to 120 px on the right (at 1080x1920) with their
buttons and text. `scripts/safezones.py` draws those areas on a frame and checks the captions and any box you give it
(`--box "title:x,y,w,h"`); run it on the export with a box for each graphic.

## Ready-made templates

Use these before writing a new graphic from scratch. Each renders one short transparent clip; register its composition in `src/Root.tsx` once (the import line is at the top of each file). Write the props to a JSON file and pass `--props=<file>.json`, so quotes, emoji and currency symbols survive on Windows. Fill the brand's colors from `my-setup.md`, and the font by its name plus `fontFile`, a path inside the project's `public` folder (copy the brand's font file to `public/fonts/` first). A missing font file stops the render with an error instead of falling back to another font. Always pass the video's `fps`, `width` and `height`.

| Template | Use it for | Main props | Default length |
|---|---|---|---|
| `TitleCard` | The hook title in the first seconds | `lines` (1 to 3 short lines), `highlight` (one word in the accent color), `top`, `animation` (`"pop"` or `"typewriter"`), `lettersPerSecond`, `cursor` | 2.5 s (longer for a long typewriter title) |
| `ProductTag` | Product name and price when a product is shown | `name`, `price` (written as it should appear, e.g. `€24,90`), `note` (e.g. "Link in bio"), `side`, `top` | 3.5 s |
| `EmojiPop` | Emojis on words (see Animated emojis below) | `emoji`, `left`, `top` | 43 frames |
| `CoverCard` | Cover image with the products (see `references/cover.md`) | `background`, `products` (one `image` each), `faceX`/`faceY`/`faceSize`, `lines` | a still: `npx remotion still` |
| `Thumbnail` | YouTube thumbnail, 1280x720: the face big on one side, a few huge words on the other (see `references/cover.md`) | `background`, `bgWidth`/`bgHeight`, `faceX`/`faceY`/`faceSize`, `lines` | a still: `npx remotion still` |
| `WordCaptions` | Word highlight captions: a box in the accent colour behind each word as it's said (see below) | written by `captions.py --remotion-props` | the whole video |
| `Explainer` | An animated explanation in an educational video: boxes, arrows and a moving dot showing how something works, each piece appearing as the speaker names it (see Animated explanations below) | written by `explainer.py` | the stretch it explains |
| `ChatWindow` | An AI chat in a video about AI: the prompt types, is sent, the assistant thinks and answers word by word (see AI chat window below) | written by `chatwindow.py` | the stretch it shows |
| `ToolCard` | A tool's logo and name when the speaker names it, in videos about AI; tools named in a row stack (see Tool cards below) | written by `toolcards.py` | about 2.5 s a group |
| `BrowserPage` | A real web page in a browser window, scrolling, with boxes on what's mentioned (see Web page, numbers, before and after below) | written by `overlays.py browser` | the stretch it shows |
| `StatTiles` | Two to four numbers that belong together, counting up as they're said | written by `overlays.py stats` | the stretch it shows |
| `BeforeAfter` | A before and an after (images or texts: a weak prompt and a good one), the after sweeping in | written by `overlays.py beforeafter` | the stretch it shows |
| `ProgressSteps` | Three to six steps of a process in a row (a column on vertical video), each lighting up as it's said, the one before turning into a tick | written by `overlays.py steps` | the stretch it shows |
| `LowerThird` | A name and a role on a bar sliding in from the left, when someone is introduced | written by `overlays.py lowerthird` | 4 s |
| `QuoteCard` | A quotation with its author, the words fading in as the speaker reads them | written by `overlays.py quote` | the stretch it shows |
| `Countdown` | Big numbers counting down (3, 2, 1) with a ring, then an optional word ("¡YA!") | written by `overlays.py countdown` | the numbers plus the word |
| `ProgressRing` | One number out of a maximum (a percentage) as a ring that fills while the number counts up | written by `overlays.py ring` | the stretch it shows |
| `BarChart` | Two to five bars to compare, each growing as its value is said | written by `overlays.py barchart` | the stretch it shows |
| `KeyPhrase` | A short phrase the speaker stresses, big on a marker sweep | written by `overlays.py highlight` | 2.5 s |
| `SubscribeReminder` | A subscribe button that slides in, gets pressed and turns into "subscribed" | written by `overlays.py subscribe` | 4 s |
| `ChapterTitle` | The title of a section on screen, with its number and lines growing out from it | written by `overlays.py chapter` | 3 s |
| `Notifications` | Message notifications stacking in a corner, each sliding in as it's said | written by `overlays.py notify` | the stretch it shows |
| `PictureInPicture` | A picture or a short muted video in a framed window in a corner while the speaker keeps talking | written by `overlays.py pip` | the stretch it shows |
| `Checklist` | Two to five items appearing one by one as they're said, each ticking off ("three things": 1, 2, 3) | written by `overlays.py checklist` | the stretch it shows |
| `ProductPop` | The product's B-roll photo or clip popping in beside the speaker when they name it (see Product pop-in below) | `image` (a cut-out) or `clip` + `clipStart`, `side`, `top`, `size`, optional `name`, `price`, `note` | 2.6 s |

Shared style props: `font`, `fontFile`, `fontSize`, `textColor`, `boxColor` (`transparent` for no box), `accentColor`, `seconds`.

- **TitleCard:** keep it under about 6 words. Start it on the first frame, or a few frames in if the video opens on a word. Keep it below the app's top bar and off the face (see Titles and captions in Rule 10). When the brand's title style in `my-setup.md` is a still title, use that instead unless the user asks for an animated one.
- **TitleCard as a typewriter** (`"animation": "typewriter"`): each line's box wipes in as its first letter arrives, the letters are typed one by one (`lettersPerSecond`, default 16: a 20-letter title in about 1.3 s) with a blinking cursor in the accent colour, and the title gives a small bounce when it's complete. Letters not typed yet are already in place, so nothing shifts while typing. The clip lasts long enough to finish typing and be read for about a second. Keep typewriter titles short (about 25 letters): the typing delays the hook. Use it when the brand's `Title:` line says typewriter, or when the user asks. **Key clicks** (optional, as the brand's line says): `python -I <skill>/scripts/sfx/typing.py --line "<line 1>" --line "<line 2>" --lps <lettersPerSecond> --start <typingStart>` writes `typing.wav`, timed to the same letters; mix it like the other sound effects, delayed to the title's start, at about 0.3 to 0.45 under the voice. Checked on a real frame: the letters, cursor, highlight word and clicks lined up, and the frame count stayed the same.
- **WordCaptions (word highlight captions):** when the brand's `Captions:` line says word highlight, or the user asks. The captions are the same as the normal ones (same grouping, timing, size, position and line breaks), but each word gets a rounded box in the accent colour that wipes in from the left while it is said and fades as it ends; the words never move. Run `captions.py` as usual and add `--remotion-props word-captions.json --accent-color "<accent>" --fps <fps>` (with the video's `--width`/`--height`); add `"fontFile"` to that JSON if the font comes from a file. Render `WordCaptions` with `--props=word-captions.json` to a transparent `.mov` the length of the video, and place it from frame 0 in the captions' layer **instead of** burning `captions.ass` (never both). It renders the whole video, so it takes longer than the other templates (about 5 s per second of a 960x948 video in a test; a 3-minute Reel takes several minutes). Without Node and Remotion, use the normal captions and tell the user. Check a frame mid-word: the box sits behind the right word and the caption stays off the face.
- **ProductTag:** show it when the product is first named or held up, starting a few frames after the name is said (`moments.py` finds the frame). Use it only for the main products, once each, unless asked for more. Keep it above the caption area from `my-setup.md` and on the side away from the speaker's face and the product. Put the price only if the user gave it or it's said in the video; never guess a price.
- **Placing:** the same as emojis: `setpts=PTS-STARTPTS+<frame>/(<fps>*TB)` and `overlay=0:0:format=rgb:eof_action=pass`, with `format=rgba` on both inputs.
- **Check:** look at one frame mid-animation and one fully shown for each graphic, on the real footage: text readable, nothing covering the face, product, captions or logo. **The face is measured, not only looked at:** `<face python> -I <skill>/scripts/faceclear.py <retouched.mp4 or clean.mp4> --model "<face_landmarker.task>" --overlay <graphic.mov>@<start second> ...` (the same pairs as `section.py`) finds the face at several moments while each graphic is on and says how much of it the graphic covers: `FAIL` at 4% or more, with which way to move it. Run it on titles, tags, emojis, pop-ins and the explaining graphics; not on the letters behind the speaker, which are meant to sit behind the face. A graphic with no transparency can't be measured: look at it.

## Animated explanations

For a part of an educational video that explains how something works (how an MCP connects Claude to Gmail, how a
request travels, the steps of a process): boxes, arrows between them and an accent-coloured dot that travels the
path, each piece appearing as the speaker names it. The voice goes on underneath. It comes from the script's
`[GRAPHIC]` notes (`references/script.md`: Claude proposes them when writing the script), or from a part the user
points at after filming. Without a script, after reading the transcript, suggest one or two passages that would
explain better as an animation, in one line each, and make them only if the user wants them.

1. **Write `explainer.json`** in the build folder, from the transcript of the cut: the title, where it starts and
   ends (`start_say`/`end_say`, phrases the speaker says, or seconds), up to 6 boxes (`nodes`: `id`, a short
   `label`, an optional `icon` emoji, and the phrase that brings it in, `say`), the arrows (`links`: `from`, `to`,
   an optional one- or two-word `label`, `both` for a two-way arrow, `say`) and the dot's trips (`flows`: a `path`
   of box ids, there and back for a request and its answer, `say`). The full format is at the top of
   `<skill>/scripts/explainer.py`. Keep labels short: two or three words fit in a box.
2. **Make the props:** `python -I <skill>/scripts/explainer.py explainer.json --captions captions.json --size
   <video size> --fps <video fps>` with the brand's colours and font (`--palette` with the brand's colours for the boxes, in
   turn, `--background`/`--background2` for the gradient, `--accent`, `--line`, `--font`, `--font-file`; `--background transparent` lays it over the speaker instead of
   filling the screen). It lays the boxes out (a row in a wide video, a column in a vertical one, with room for
   the arrows and their labels), works out when each piece appears from the captions, and prints that timeline
   and anything it couldn't find. A link never appears before its boxes, nor the dot before its path.
3. **Show the user** the timeline in one short message, then render a few stills before the whole clip
   (`npx remotion still src/index.ts Explainer out/f.png --props=explainer-props.json --frame=<n>`): one with
   every box, one with the dot halfway. Then render it and place it with the FFmpeg line it prints.
   It also writes `explainer-sfx.wav`, the graphic's sound effects timed to its frames: by default a soft pop per
   box and one sparkle when the dot gets home, each placed so its loudest moment lands on its cause. Mix it under
   the voice from the graphic's start with the other effects (`references/sound.md`). A sound needs a cause on
   screen: a whoosh per arrow and a tick per box the dot passed made 10 sounds in 17 s, which was too busy, so
   those are only in `--sounds-style lively`, when the user asks for more. `--sounds-style none` for a brand
   without sound effects. Each piece appears 0.2 s before the phrase that names it, which reads as in time.
4. **Check** on the real video: every piece appears as it's named, nothing covers the captions (put the captions
   over the explanation, or raise them), and the text is readable on a phone.

The template only draws what `explainer.py` computed, so a different diagram never needs a change to
`Explainer.tsx`. For something it can't show (a chart, a screen, a photo), use the other templates or a screen
recording.

## AI chat window

For videos about AI, when the speaker says what they asked an assistant and what it answered: a clean chat window in
the brand's colours. The prompt types into the box with key clicks, it's sent, three dots "think", and the answer
appears word by word (lines starting with `- ` show as a list). Cleaner than a screen recording of a real chat, and
the same every time. For a real tool's real interface, use a screen recording instead (`screen.py`, Rule 6).

1. **Write `chat.json`** in the build folder: `app` (the name in the top bar), an optional `logo` (from the brand's
   press kit, copied into the Remotion project's `public` folder), `start_say`/`end_say` (or seconds), the
   `placeholder` in the video's language, and the `messages` in order, each with `role` (`user` or `assistant`),
   `text` and the phrase that starts it (`say`). Keep prompts to one line and answers short (two to five lines):
   it's read in seconds. The full format is at the top of `<skill>/scripts/chatwindow.py`.
2. **Make the props:** `python -I <skill>/scripts/chatwindow.py chat.json --captions captions.json --size <video
   size> --fps <video fps>` with the brand's `--accent`, `--font`, `--font-file`, `--theme light`, `dark` or `warm` (for Claude:
   a cream page, the prompt in a light bubble, the answer as serif text, a coral send button), and the
   background (`--background transparent` lays the window over the speaker). It prints when each prompt types and
   each answer finishes, and makes the window longer if an answer couldn't be read before it goes.
3. **Render a still** of the finished answer, then the clip, and place it with the FFmpeg line it prints. Mix
   `chat-sfx.wav` (key clicks while the prompt types, nothing for the answer) from the window's start.
4. **Don't imitate a company's interface, and show the real answer:** the window is a generic chat design with the
   app's name (`warm` evokes Claude's look without its logo or exact layout). Say what it shows in the voice ("le
   pregunté a Claude…"), and use a logo only from the brand's press kit. The answer must be what the assistant
   really answered, copied (shortened with "…" if needed), never written for it: the closer it looks to the real
   app, the more viewers take it as a screenshot.

## Tool cards

For videos about AI: when the speaker names a tool (Claude, ChatGPT, Gmail, Notion...), a white card with its logo
and name slides in from the side a beat before the word and leaves on its own, with a soft pop as it lands. Tools
named one after another stack into one group, each appearing on its own word.

1. **Write `tools.json`**: the video's tools from the transcript, each with its `name` and, when the user has it,
   a `logo` from the brand's own press kit, copied into the Remotion project's `public/logos/` (never a logo
   downloaded from an image search). Add `say` for other ways the transcript spells a name ("noción" for Notion).
   Without a logo the card shows a badge with the initial in the brand's colour.
2. **Make the cards:** `python -I <skill>/scripts/toolcards.py tools.json --captions captions.json --size <video
   size> --fps <video fps>` with the brand's `--accent`, `--font`, `--font-file`, and `--side` away from the
   speaker's face. A tool shown in the last 20 s isn't shown again (`--repeat`): a logo every time it's said wears
   thin. It writes one props file per group and `toolcards-sfx.wav`, and prints each group's time.
3. **Render each group** (the command it prints, as ProRes 4444) and overlay it from its time. Mix the pops from 0 s.
4. **Check** a frame of each group on the real video: off the face, above the captions, readable on a phone.

## Web page, numbers, before and after, checklist, steps, lower third, quote, countdown, ring, bars, key phrase, subscribe, chapter title, notifications, picture in picture

Fifteen graphics for educational videos, all made with `python -I <skill>/scripts/overlays.py <browser|stats|beforeafter|checklist|steps|lowerthird|quote|countdown|ring|barchart|highlight|subscribe|chapter|notify|pip>
<spec.json> --captions captions.json --size <video size> --fps <video fps>` and the brand's `--accent`, `--font`,
`--font-file` and background (`--background transparent` lays one over the speaker). Each spec starts and ends on
phrases (`start_say`, `end_say`), and each part happens 0.2 s before its own `say`. The formats are at the top of
`<skill>/scripts/overlays.py`. They make no sound: nothing on screen would.

- **Web page** (`browser`, template `BrowserPage`): when the speaker talks about a page (a tool's site, an article,
  a post). Take a full-page screenshot of a public page into the Remotion project's `public/pages/`, with Chrome
  without a window: `"<chrome>" --headless --hide-scrollbars --screenshot=<project>/public/pages/<name>.png
  --window-size=1440,2600 <url>` (raise the height for a long page; add `--no-sandbox` only where Chrome refuses to
  start). Never a page behind a login or with someone's private details. Look at the screenshot to place each
  `highlight` box (in the screenshot's own pixels); a rough box is enough, because it is fitted to the text or
  picture inside it (run `overlays.py` with a Python that has Pillow, such as the cutout one, or it says the boxes
  stay as given). It shows as a fine outline with room around the words while the rest of the page dims, like a
  spotlight. A box out of view scrolls the page to it first, so `scroll` is only for moving around without
  highlighting. Show the user a still with the box before rendering.
- **Numbers** (`stats`, template `StatTiles`): two to four numbers that belong together ("un 40 % más rápido, tres
  horas a la semana"), written the Spanish way. Only numbers the speaker says, never one made up or rounded up.
- **Before and after** (`beforeafter`, template `BeforeAfter`): a weak prompt and a good one, a draft and the AI's
  version, a photo before and after. Each side is a `text` or an `image`; the after sweeps in at `reveal_say`.
- **Checklist** (`checklist`, template `Checklist`): when the speaker announces a number of things ("si estás
  decidido a terminar tres cosas…", "tres errores", "cuatro pasos") and then goes through them. Two to five items,
  each appearing on its own `say` with its number turning into a tick. An item with a `text` shows those words (only
  what the speaker names, never invented labels); one without shows just 1, 2, 3, so it works when the speaker
  counts without naming. The `title` ("3 cosas") pops in big with its number in the accent colour; `done` (`true` for
  "DONE", or the word you want, such as "HECHO") slams a stamp onto the list at `done_say`, or after the last item. Watch the transcript for these moments and offer it, with the phrases for each item.
- **Steps** (`steps`, template `ProgressSteps`): a process told in order ("primero investigas, luego diseñas, por último
  lanzas"): three to six steps, each lighting up on its `say` while the one before turns into a tick and a line fills
  between them. Use it for stages that follow one another; use the checklist for things that are all to be done.
- **Lower third** (`lowerthird`, template `LowerThird`): when the speaker introduces someone or themselves ("mi invitada,
  Ana Pérez, directora de IA"): `name` and `role` on a bar from the left, 4 s by default (`seconds`). Only a name and
  role the speaker or the user gave. It sits at 70 % of the height (64 % on vertical video): `top` moves it so it
  stays off the captions and the face.
- **Quote** (`quote`, template `QuoteCard`): when the speaker reads out someone's words. The words fade in one by one over
  the time it takes to read them and the `author` follows at `author_say` (or after the quote). Only a quote the speaker
  or the user gave, word for word, never one remembered from elsewhere.
- **Countdown** (`countdown`, template `Countdown`): when the speaker counts down ("en tres, dos, uno…"): `from` (2 to 10),
  `every` (seconds per number, 1 if left out) and an optional `go` word. Put the first number's phrase in
  `start_say`, so the 3 lands on it; if the speaker counts at their own pace, set `every` to match and check the
  timing on the video.
- **Ring** (`ring`, template `ProgressRing`): one number the speaker stresses as a share of something ("un ochenta por
  ciento"): a ring that fills while the number counts up, `value` out of `max` (100 if left out). For two to four
  numbers together, use the stat tiles; only numbers the speaker says.
- **Bar chart** (`barchart`, template `BarChart`): two to five numbers the speaker compares ("antes diez horas, con IA
  tres"): each bar grows on its own `say` with its number counting up, in the same unit (`suffix`). `max` is the full
  length of a bar (the biggest value if left out). For numbers that don't compare, use the stat tiles. Only numbers
  the speaker says.
- **Key phrase** (`highlight`, template `KeyPhrase`): a few words the speaker stresses ("esto es clave"): big on a marker
  sweep, 2.5 s by default (`seconds`), in the middle of the picture (`top` moves it, so it stays off the face and the
  captions). It is slightly tilted, like a marker: `"straight": true` when the user wants it level. Use it a few times per video at most, or nothing stands out. Only words the speaker says.
- **Subscribe** (`subscribe`, template `SubscribeReminder`): where the speaker asks to subscribe: a button that slides in
  from the left, gets pressed and turns into `done_text` ("Suscrito") with a tick, 4 s by default. Once per video, at
  the moment it's asked or near the end.
- **Chapter title** (`chapter`, template `ChapterTitle`): when the speaker starts a new part of a longer video ("vamos con
  los ejemplos"): `title`, and optionally `number` and `label` ("Capítulo"), 3 s by default (`seconds`). Use the same
  titles as `chapters.py` (the YouTube chapters in the description) so the two match; that script only writes the
  timestamps, so this is what shows them on screen. Short titles read better; it warns above 60 characters.
- **Notifications** (`notify`, template `Notifications`): when the speaker lists things arriving ("te llega un pedido, una
  factura, un aviso", an automation reporting back): two to eight toasts in the top right corner (top centre on
  vertical video), each on its own `say`, the newest on top; four show at once and a fifth pushes the first out. The
  `app` is shown as its first letter in an accent-coloured tile, never a real logo. Texts the speaker says or the user
  gave, never invented messages that look like a real person's.
- **Picture in picture** (`pip`, template `PictureInPicture`): a second picture next to the speaker: a tool's screen, a
  result, a photo, or a short video (muted, so the speaker stays the only voice; `video_start` is where in it to
  begin). Copy the file into the Remotion project's `public/pip/` first. `corner` defaults to top right because the
  captions are low; `size` is its width as a share of the video's (0.32), `ratio` its shape (16/9: the picture is cropped
  to fill it). Put it where it doesn't cover the face. For a long screen recording with the speaker small in a
  corner, or the screen above the speaker in a Short, use `screen.py` instead. Only pictures and videos the user owns
  or may use, and nothing with other people's private details.

## Letters behind you

Big words in the background with the speaker in front of them, partly covering them (the "text behind subject"
effect): the hook word of a YouTube intro ("IA", "3 ERRORES"), a Short's title, a key term as it's said. Use it
once or twice per video at most, on a word that matters; suggest it for a strong one- to three-word hook. It needs
the speaker's mask, `bgmask.mkv`, from the background blur (`references/retouch.md`, Background blur): build it on
`clean.mp4` even when the video gets no blur, and check a frame of it first (`bg/blurtest.png`), because a hand or
hair the mask misses shows the letters through it. With a held product, use `blurmask_hands.py`, so the product
stays in front too.

1. **Pick the words and the moment** with the user: one to three words, short lines ("|" starts a new line), in
   capitals usually, the brand's heading font and its accent colour or white. The letters show from the phrase
   that names them to the end of that caption, or to `--until`.
2. **Build:** `python -I <skill>/scripts/behindtext.py "NO USES|CHATGPT ASÍ" --say "no uses chatgpt" --font
   <brand font file> --color "<accent>" --encoder "<in-between encoder from my-setup.md>"` from the build folder
   (with `retouched.mp4`, `bgmask.mkv` and `captions.json`; `--at` and `--until-at` take seconds instead). The
   letters fill `--width 0.88` of the frame, with their top at `--top 0.06` of its height, so they sit behind the
   head and shoulders; they fade in over 0.35 s while rising a little, and fade out. `--edge 2` firms up the
   mask's soft edge so the letters don't show through the speaker's outline. It writes `behindtext.png` and
   `behindtext.txt` and prints the FFmpeg command, which renders `behind.mp4`, the sound copied.
3. **Look at a frame from the middle** of it, with the user: the speaker in front, the letters readable around
   them. If the head covers most of a word, lower `--top`, use fewer words, or a smaller `--width`; if the letters
   show through the hair, rebuild the mask with a bigger head area (`crown` in `retouch.json`).
4. **Then the rest of step 9 on `behind.mp4`:** a push in or black and white (they take the letters with the
   picture, which looks right: the letters are in the scene), then title, captions and end card on top. Keep a
   title off the same seconds, since the letters already are the title there.

## Orbit: things circling you

One to six things (product cut-outs, logos, emojis, short words) go round the speaker, in front of the chest and then
behind the head. It suits a list of favourites, the tools or ingredients just named, or a launch. Once per video, for 3
to 6 seconds, with three or four items: more is hard to follow. It needs `bgmask.mkv`, as the letters above do, built
and checked the same way (`blurmask_hands.py` when a product is held).

1. **Pick the items and the moment** with the user. Use pictures they own, cut out first with
   `scripts/cover/cutout.py`; a photo left whole becomes a rounded card with a white edge. Choose a stretch where the
   speaker stays fairly still and shows head and shoulders: in a tight close-up there is no room for the circle.
2. **Build**, from the build folder: `python -I <skill>/scripts/orbit.py serum.png cream.png "✨" "text:VITAMINA C"
   --say "mis tres favoritos" --until "y ahora" --font <brand font file> --accent-color "<accent>" --caption-top
   <caption area from my-setup.md> --encoder "<in-between encoder from my-setup.md>"` (`--at` and `--until-at` take
   seconds instead). It measures the head on the mask and sets the path round it. After letters behind the speaker, add
   `--video behind.mp4`.
3. **Look at `orbit-check.png` with the user** before the render: nothing over the face, items hidden by the head at the
   back, nothing over the captions. Act on the WARN lines. If the circle is in the wrong place (a raised hand, a big
   hat), give the head's box with `--head x0,y0,x1,y1`. `--size` (0.2) and `--turn` (4 s a circle) change the size and
   the pace; `--reverse` turns the other way.
4. **Render** with the command it prints: `orbit.mp4`, the sound copied, the same number of frames. Then the rest of
   step 9 on it. Keep product tags, emojis and titles off those seconds. If the user wants a sound, one soft whoosh as
   the items come in is enough (`references/sound.md`).

Tested on a drawn figure, not yet on real footage: check the hair and the shoulders closely the first time. For a cut-out
presenter Reel (the **photo-reels** skill; the presenter circling a globe, or stickers circling them), use the `orbit` item instead
(its `references/cutout-presenter.md`).

## Floating screens: out of the laptop, changing places

One to four small see-through screens (screenshots, screen recordings, finished videos) fly out of the speaker's laptop on
the words they say, float beside their head, change places in front of the chest, bigger or smaller in each place, and
go back in. It suits "all the things I do by hand" and then one answer. Once per video, 5 to 10 seconds, two or three
screens. It needs `bgmask.mkv`, like the orbit above.

1. **The shot:** a still camera, head and shoulders with free wall at both sides (and over the head for a third screen),
   a laptop or phone in view. In a close-up there is no room, and the script says so.
2. **The screens:** the user's own, saved from their computer. Look at each for private things (emails, names, keys)
   before using it. Large and simple reads best: these are small on a phone.
3. **Build**, from the build folder: `python -I <skill>/scripts/screens.py timeline.mp4@cortar chat.png@subtítulos
   "reel.mp4@buscar música" --until "se lo pido a Claude" --laptop <x,y of the laptop> --caption-top <caption area from
   my-setup.md> --encoder "<in-between encoder from my-setup.md>"`. After the `@` goes a phrase from `captions.json` or
   seconds. `--swap` (2 s) is the time between changes of place, `--no-swap` keeps them still, `--behind` sends them
   behind the head, `--opacity` (0.8) and `--size` change the look, `--stay` fades them out instead of sending them back in.
4. **Look at `screens-check.png` with the user** before the render: eyes and mouth free, screens readable. Act on the
   WARN lines. A raised hand or a hat: give the head's box with `--head`.
5. **Render** with the command it prints: `screens.mp4`, the sound copied. A soft whoosh at the times it prints is
   enough (`references/sound.md`). No product tags, emojis or titles in those seconds.

Tested on a cut-out picture behind a drawn laptop, not yet on real footage.

## Product pop-in from B-roll

When the speaker names a product, its photo or a short clip from their B-roll pops in beside them for about 2.6 s while they keep talking, with a pop sound. Use it when the brand's `Product pop-in:` line says so, or when the user asks; suggest it when a product is named and the B-roll has it.

1. **Index the B-roll** (the `B-roll folder:` in `my-setup.md`, or a `B-roll kit` folder): `python -I <skill>/scripts/broll.py index "<B-roll folder>"`. It lists every photo and clip, makes search words from the file and folder names, and writes `broll-index.json` and `broll-sheet.png`, a numbered contact sheet with one thumbnail per file. Look at the sheet.
2. **Find the moments and the files:** once `captions.json` exists (Rule 3), run `python -I <skill>/scripts/broll.py match --product "<name as said>" [--product ...]` for the main products. It prints when each is first said (times in the finished video, accents and plurals ignored) and the files whose names match best, and writes `broll-matches.json`.
3. **Choose the right one:** a file name only suggests. When there is no match, a tie, or only camera names (`IMG_2041.jpg`), compare the contact sheet with a frame of the video where the product is shown or held, by shape, colour and label, and pick the file that is the same product and shade. Prefer a photo for a still product and a clip for swatches or texture.
4. **Ask before rendering:** show the user one line per product (name, chosen file, the minute it appears), with the sheet. Nothing is rendered before they say OK. If no file is the product, say so and leave that one out; don't use a look-alike.
5. **Prepare it:** a photo is cut out with `<skill>/scripts/cover/cutout.py` (as for the cover, with its check image; a see-through cut-out looks broken). A clip needs a 2 to 3 s stretch where the product is clear: set `clipStart`. Copy the file into the Remotion project's `public/` folder.
6. **Render** `ProductPop` with `image` or `clip`, the brand's colours and font, and the video's `fps`, `width` and `height`. Add `name` (and `price` only if the user gave it or it's said) to show the name too; then don't add a separate `ProductTag` for that moment.
7. **Place it beside the temple, never over the product in the hand.** Extract the frame where it starts and run `<face python> -I <skill>/scripts/popplace.py <frame.png> <face_landmarker.task> --hands <hand_landmarker.task> --image <cut-out.png> [--clip] [--label] --caption-top <caption area from my-setup.md>`. It centres the pop-in at temple height right beside the face, on the side with more room. It never covers a hand or the product it holds: if they are in the way it goes smaller and lifts above them, or uses the other side, or leaves out the name under the picture, and it says what it did. It prints `side`, `margin`, `top` and `size` for the props; if it prints `"name": null`, leave the name out. If it says there's no room, skip that pop-in and tell the user. Then place the clip like the emojis, starting a few frames after the name is said. Never over the logo or the captions either. Tested on three real frames (a lipstick held up on the only free side, a turned head with a brush in the hand, a face cut by the frame edge): the picture sat beside the head every time and covered neither the face nor what was in the hand.
8. **Sound:** `pop.wav` on its first frame (`references/sound.md`, Sound effects), at the usual 0.36 to 0.54.
9. **Check** one frame mid-pop and one fully shown on the real footage, and confirm the video's frame count didn't change.

Use it for the main products, once each, unless the user asks for more. Tested: a photo and a clip popped in and out cleanly on a real frame, the frame count stayed the same, and the pop sound landed on the first frame.

Without Remotion, the FFmpeg fallback grows the cut-out in over 0.2 s and overlays it (tested; the frame count stays the same). Give the cut-out as the second input with `-loop 1 -t <seconds> -itsoffset <start>`, then:

```
[1:v]format=rgba,scale=w='trunc(<width>*min(1,max(0.05,(t-<start>)*5))/2)*2':h=-1:eval=frame[p];
[0:v][p]overlay=x=<x>:y=<y>:eval=frame:enable='between(t,<start>,<end>)',format=yuv420p[v]
```

It has no bounce, tilt, label or clip card, so say that it's a simpler animation.

## Placing graphics on words (`moments.py`)

Titles, product tags, emojis, product pop-ins, zooms and sound effects belong to a word the speaker says. Don't read their times off the captions by eye: write them as a list of moments from the transcript and let `moments.py` find each one.

```
python -I <skill>/scripts/moments.py moments.json --captions captions.json --fps <the video's frame rate> [--length <seconds>]
```

```
[{"kind": "title", "say": "tres errores", "text": "3 errores con el retinol"},
 {"kind": "emoji", "say": "dinero", "emoji": "💰"},
 {"kind": "tag", "say": "glow serum", "also": ["gloh serum"], "name": "Glow Serum", "price": "€24,90"},
 {"kind": "zoom", "say": "este es el secreto"},
 {"kind": "emoji", "say": "dinero", "which": 2}]
```

- `captions.json` is the finished cut's, so the times already follow the cuts and the speed-up. **Run it again after any change to the cut, the fillers or the speed**, and use its output, not the old times.
- Each moment starts on a **whole frame**, a set time after its word: title 0, tag +0.15 s, emoji +0.1 s, product pop +0.05 s, zoom 0.1 s before. `lead` and `hold` change them for one moment. The output (`moments-resolved.json`) has the word's time, the start, the frame to put in `setpts=PTS-STARTPTS+<frame>/(<fps>*TB)`, how long it stays, and the props you gave (`text`, `emoji`, `name`, `price`...) for the template.
- A phrase said several times: it uses the first and says so; add `"which": 2` to choose. A transcript spelling of a name goes in `"also"`. If the phrase isn't said it stops and shows the closest wording; `"fuzzy": true` accepts the closest words and says what it took.
- Two moments of one kind closer than 0.5 s are refused (keep one); a longer overlap ends the first a frame before the next. It warns when more than 3 graphics start within 10 s, and when more than 2 sound effects do.
- Sound effects: each moment lists its sound (emoji and product pop: `pop`; zoom: `whoosh`) with `ms`, the `adelay` time for the mix, already reduced by where that effect peaks (`references/sound.md`). Add `"sfx": null` to leave a moment silent, or `{"kind": "sfx", "say": "...", "sound": "cash"}` for an effect on a word. It warns when an effect lands on the video's first word.
- It places things in time only. Where a graphic goes on the picture (off the face, above the captions) is still checked on a frame, as everywhere else in this file.

## Animated emojis

Add these when the user asks; don't ask them to supply emoji files.

- **Source:** Remotion with `<skill>/scripts/remotion/EmojiPop.tsx`. It renders one short 43-frame clip per emoji in full color, with the emoji and position passed in `--props`. FFmpeg's `ass` filter doesn't show color emoji reliably, so don't use captions for these. Use Noto Color Emoji (free to reuse) or the system emoji font; don't use Apple's emoji, which can't be reused freely. Twemoji requires credit.
- **Placing:** FFmpeg places each clip with `setpts=PTS-STARTPTS+<frame>/(<fps>*TB)` and `overlay=...:eof_action=pass`. That's much faster than one transparent overlay as long as the whole video.
- **Timing:** `moments.py` (below) finds each emoji from the word it illustrates, so you don't read times off the captions by eye. It starts the emoji 0.1 s after the word, on a whole frame, and ends it before the next emoji.
- **Look:** 150 px, a spring pop, a small wobble, a soft shadow. Keep it off the face and away from captions, logos and text. Pick a clear spot for each video, away from where the speaker moves: spots near head height can touch the hair when the speaker leans.
- **Layer order:** footage, retouch, title, product tags, emojis, then captions (or the word highlight captions) and handle, and finally the end card.
- **Choosing:** match literal words in the speech. Offer to pick them if the user only asks for "emojis". Use them only occasionally unless asked for more, and say which ones you'd remove first if it feels busy.
- **Check:** look at one frame per emoji to confirm full color and that nothing important is covered.
