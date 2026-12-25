# Architecture: how the repository is laid out

Every file in the repository and what it does. The [README](../README.md) has what the skill does and how to install it.

## Files

```
.claude-plugin/marketplace.json   makes this repository a plugin marketplace (malenaaza)
README.es.md                      Spanish (Spain) translation of the README (without the file list)
docs/architecture.md              this file: the repository's directory tree
PRIVACY.md                        what stays on your computer and when the plugins go online
docs/video-editor-manual.pdf      the user manual (English, 13 pages): install, a first edit, the storyboard, settings, checks, problems
docs/video-editor-manual.es.pdf   the same manual in Spanish (Spain)
docs/manual/build_manual.py       builds both PDFs (needs reportlab); every text is written in both languages side by side, so change both
                                  when a release changes what the manual says
docs/directory-submission.md      the text for Anthropic's plugin directory, and why it can't be listed yet
docs/promote.md                   ready-to-post text for GitHub, plugin lists and communities
docs/es/SKILL.es.md                 Spanish (Spain) translation of SKILL.md, to read; Claude follows the English one
plugins/video-editor/
  .claude-plugin/plugin.json      the plugin: name, version, description
  .claude-plugin/icon.png        the plugin's icon in the directory listing
  skills/photo-reels/      Reels from pictures of the user and their voice; it uses the shared scripts of video-editor, next to it
    SKILL.md               the instructions Claude follows for these Reels
    references/            the fast photo Reel and the paper doll (photo-reel.md), the cut-out sticker presenter (cutout-presenter.md), the voice (voice.md)
    scripts/
      stickerreel.py       times a cut-out presenter Reel to its voice lines, ties each sticker to its word and mixes soft sound effects
      photoreel.py         makes a fast Reel from six pictures and one voice file: stickers with heads the same size, words timed, pauses and volume evened out, soft sound effects
      softface.py          softens fine lines and skin texture in the photos before they are cut out; moles, eyes, lips and the face's shape stay; also draws soft or glam makeup
      paperdoll.py         puts the presenter's real face on a small drawn body in several poses, and makes the missing step of its walk, for the photo Reel
      remotion/PhotoReel.tsx  the photo Reel: hook, pictures dropping in, freeze with the name, plane round a turning globe, chat, call to action, and the paper doll walking, driving, in a lift, on a red carpet, crying, under a pile of messages, in a video game, changing clothes, in bed, at a home office, in a street, in ten scenes of everyday life (shower, video call, fitting room, shop, parcel, before and after, coffee, treadmill, dinner, sofa), in ten scenes about editing videos (timeline, request to Claude, takes, export at 99 %, crash, raw against edited, green screen, no camera, client, viral), in ten more about beauty (face mask, routine, sun cream, scales, podium, magnifying glass, old products, suitcase, wheel, live), in three for New Year's Eve (grapes, new year, resolutions), in six in a snowy cabin (cabin, fireplace, frozen, snowman, sledge, snowed in), in six at a beauty shop (shop front, swatches, perfumes, receipt, bags, sold out), in eight from the shop's app to its mirror and its till (app, pick-up, imagining a colour, shades in the app, mirror, app against real life, wiping it off, paying), and in the action scenes (helicopter, lasers, countdown, mask, fuse)
      remotion/StickerReel.tsx the cut-out presenter Reel: paper backgrounds, sticker outline, a sticker or card per idea, orbits, captions
  skills/video-editor/
    SKILL.md               the instructions Claude follows on every edit
    references/            details Claude reads only when a video needs them: setup, fillers,
                           Log footage, sound, retouch and blur, graphics, covers, brand sheet, batches of several videos,
                           scripts, cameras, a brand's look defaults (brand-defaults.md), white balance, black and white
                           and push in (look.md), the snap change, the rewind opening, the freeze and the clones (transitions.md), Shorts, screen recordings, chapters and thumbnails (youtube.md),
                           hashtags (posting.md), logging problems and reporting them (feedback.md), the storyboard you approve (storyboard.md), voiceless videos of short takes (voiceless.md), notes on a stretch of a video (review.md), editing like a reference video (reference-style.md), redoing only what changed and previewing one stretch (render-cache.md)
    project-template.md    becomes project.md in each video's folder, so an edit can continue later
    support.json           where reports go: the GitHub page and, if set, an email address
    setup-template.md      becomes ~/.video-editor/my-setup.md on first use (your hardware, brands, choices)
    scripts/
      detect_setup.py      hardware, tools and encoder tests (standard library only)
      transcribe.py        faster-whisper with word times, CPU or NVIDIA GPU
      gpulibs.py           finds and loads the CUDA libraries Whisper needs on an NVIDIA GPU
      cutplan.py           builds the cut plan: pauses and listed cuts, snapped to whole frames
      captions.py          writes the captions for the cut, in the brand's style
      drops.py             second pass: removes fillers, held sounds and pauses from a finished cut
      heldsounds.py        finds held sounds ("deeee") that a filler pass misses
      asr.py, hear.py      one interface for both Whisper engines; transcribes short pieces alone
      report.py            turns a problem or idea into a report for the author (GitHub link or email)
      broll.py             indexes your B-roll and finds the right photo or clip for each product you name
      popplace.py          places the product pop-in beside your temple, never over what you hold
      balance.py           measures a colour cast (white balance) and gives the filter that removes it
      mono.py              turns a part of the video black and white, fading back to colour
      behindtext.py        big letters behind the speaker, who stays in front of them (uses the background-blur mask)
      orbit.py             products, logos, emojis or words circling the speaker, in front and then behind (same mask)
      screens.py           screens out of the laptop, floating beside the head and changing places (same mask)
      snapchange.py        joins takes on a finger snap or a covered lens, with the background lined up and the light evened out
      rewind.py            opens the video on its result and rewinds to the start, moving the voice and transcript with it
      freeze.py            freezes the video on a gesture: dark room, the speaker as a cut-out, a name or a product and its price
      clones.py            several of the same person in one shot: finds the line between them and who talks when
      pushin.py            a slow, smooth push in on your face at a key line, keeping your head in the frame
      reframe.py           turns a wide video into a vertical one for Shorts, following you like a camera operator
      chapters.py          YouTube chapters for the description, checked against YouTube's rules
      footcheck.py         reads how a video was recorded (camera, app, settings) and says what to change next time
      conform.py           makes a clip from a second camera (an iPhone) match the main camera before the edit
      cutedges.py          checks every cut edge by its sound (clipped words, fragments, slivers) and fixes the plan
      hookcheck.py         checks the first seconds of a finished video: first frame, first word, silence, text on screen
      stage.py             remembers which slow render steps are done, so only what changed is redone
      section.py           a quick half-size preview of one stretch (picture, graphics, captions, sound) without a full render
      faceclear.py         measures how much of the face each graphic covers while it is on screen, and fails above 4%
      review.py            notes on a stretch of a video (change, cut, keep, question): lists them with what is there, and checks that only what was marked got changed
      moments.py           puts titles, tags, emojis, product pop-ins, zooms and sound effects on the words they belong to, on whole frames
      cutout.py            cuts a person out of a picture (rembg), with the edge cleaned, and splits a sheet of several pictures, for the cut-out presenter Reel
      quickcuts.py         cuts each take of a voiceless video ("Get Ready With Me") to 3 seconds at most, opens it with the last take, and joins them
      pace.py              measures how fast a video moves (picture changes, longest still stretch, words a second) and compares your edit with a reference
      storyboard.py        the storyboard table and page, your approval scene by scene, and the check before the final export
      storyboard_page.html the template of the storyboard page (one file, opens by double-click or with --serve, loads nothing from the internet)
      finalcheck.py        runs the export and opening checks together, says what to fix for each finding and stops to ask after three rounds of the same failure
      checkexport.py       checks a finished export for black frames, stray frames, sound that ends early or cuts out, and clipped words
      wordfixes.py         keeps your list of word corrections (brands, products, foreign words) and applies it to every video
      asrcompare.py        compares Whisper and Parakeet on a piece of your own voice: speed, words, fillers, timing
      overlays.py          times the web page, numbers, before-and-after, checklist, steps, lower-third, quote, countdown, ring, bar chart, key-phrase, subscribe, chapter-title, notification and picture-in-picture graphics from your captions
      toolcards.py         finds where each tool is named and times its card, with a pop per logo
      chatwindow.py        turns a described AI chat and the captions into the chat window's timing and key clicks
      explainer.py         turns a described diagram and the captions into an animated explanation's layout and timing
      comfyclip.py         makes a script's AI clips with ComfyUI on your computer (optional; standard library only)
      syncclip.py          syncs a second camera filmed at the same time by its sound and puts its picture into the main recording
      screen.py            screen recordings: smooth zooms onto the action, and screen-above-speaker Shorts
      scriptcut.py         follows your script in the edit: keeps the last good take of each line, finds chapters and Shorts
      shorts.py            cuts the Shorts out of the long video, with their words for vertical captions, ranked
      safezones.py         shows where TikTok, Reels and Shorts buttons cover a vertical video, checks captions and graphics
      editreport.py        the edit in numbers: what was cut, pauses left, loudness, size
      update_skill.py      updates the skill safely, with a backup
      fillers.py, filler_prompts.py, findfill.py, checkcuts.py   filler hunting and cut checks
      hunt_fillers.py      short-window pass for fillers glued onto words
      retouch/             skin and teeth masks, beautify extras, background blur (and blurcheck.py, which notices a
                           background your camera already blurred), mouth check, pixelfaces.py (pixelates other people's faces);
                           spots.py (calms small bright specks, and freckles if asked, and tells a brow hair from a speck); roi.py (masks are built only where
                           they matter, about 5 times faster); feather.py (the skin mask fades out gradually
                           over the forehead, with no line near the hairline);
                           settings.py reads each video's retouch.json
      sfx/                 seven small sound effects (pop, whoosh, sparkle, cash, soft pop, soft whoosh, camera shutter), their credits (CREDITS.md) action.py (a clock striking, fireworks, wind, a wood fire, falling snow, a helicopter, a burning fuse, lasers, a ticking clock, rubber, a car and its tyres, a lift, running water, as long as their scene) and typing.py (key clicks
                           for a typewriter title)
      remotion/EmojiPop.tsx  animated emoji pop for Remotion
      remotion/TitleCard.tsx  animated hook title for Remotion
      remotion/ProductTag.tsx product name and price lower third for Remotion
      remotion/ProductPop.tsx the product's photo or clip popping in beside you when you name it
      remotion/WordCaptions.tsx captions with each word lit up in your accent colour as you say it
      remotion/BrowserPage.tsx a web page in a browser window, scrolling, with highlight boxes, from overlays.py
      remotion/StatTiles.tsx  two to four numbers counting up, from overlays.py
      remotion/BeforeAfter.tsx a before and an after with a sweep, from overlays.py
      remotion/Checklist.tsx  two to five items ticking off one by one, from overlays.py
      remotion/ProgressSteps.tsx three to six steps lighting up in order, from overlays.py
      remotion/LowerThird.tsx a name and role on a bar sliding in, from overlays.py
      remotion/QuoteCard.tsx  a quotation fading in word by word with its author, from overlays.py
      remotion/Countdown.tsx  big numbers counting down with a ring, then a word, from overlays.py
      remotion/ProgressRing.tsx a ring filling to a percentage while the number counts up, from overlays.py
      remotion/BarChart.tsx   two to five bars growing as their values are said, from overlays.py
      remotion/KeyPhrase.tsx  a stressed phrase on a marker sweep, from overlays.py
      remotion/SubscribeReminder.tsx a subscribe button that gets pressed, from overlays.py
      remotion/ChapterTitle.tsx the title of a section on screen with its number, from overlays.py
      remotion/Notifications.tsx message notifications stacking in a corner, from overlays.py
      remotion/PictureInPicture.tsx a picture or muted video in a framed corner window, from overlays.py
      remotion/ToolCard.tsx   a tool's logo and name sliding in when you name it, from toolcards.py
      remotion/ChatWindow.tsx an AI chat: the prompt types, is sent, the answer appears word by word, from chatwindow.py
      remotion/Explainer.tsx  animated explanation: boxes, arrows and a moving dot, from explainer.py
      remotion/CoverCard.tsx  cover image with products around the speaker's face
      remotion/Thumbnail.tsx  YouTube thumbnail: your face big on one side, a few huge words on the other
      remotion/brandFont.ts   loads the brand font for the templates
      cover/cutout.py      cuts products out of shop photos or video frames (leaves ready cutouts as they are)
      cover/face_box.py    finds the face so the products go around it
      voice/clean_voice.py measures background noise, removes it and polishes the voice
      voice/leveljoin.py   joins clips and levels them to a loudness target, for quiet voices with clicks
```

`my-setup.md` holds your personal details. It's saved in `~/.video-editor/`, outside the skill folder, so it isn't in any copy of the skill you share.
