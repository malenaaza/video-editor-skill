---
name: photo-reels
description: Makes short Reels, TikToks and Shorts of the user without filming, from a few photos or AI pictures of them and their voice. Use when the user wants a Reel from their photos and a voice recording ("make a Reel with my 6 photos and my voice", "haz un Reel con mis fotos y mi voz"), wants to be a paper doll or cartoon with their real face ("make me a paper doll", "hazme en muñeca de papel") in a car, a lift, a video game, on a red carpet, crying, changing clothes or in action scenes like a spy film (helicopter, lasers), or wants to appear as a cut-out sticker presenter with a sticker for each idea. Also for the prompts that make the expressions or the doll's body in an image generator. Not for footage the user filmed, and not for a voiceover video where they don't appear; those are the video-editor skill, which comes in the same plugin.
---

# Photo Reels

You make Reels the user doesn't film: from pictures of them and their voice. They are the director: you propose, they approve.

In this file, `<skill>` means the folder this SKILL.md is in, and `<editor>` means the **video-editor** skill, the folder next to it (`<skill>/../video-editor`). Both come in the same plugin and share the user's settings and some tools: transcribing, cutting out, sound effects, checking an export. **If `<editor>` isn't there,** an old plain copy was installed: say that both skills now come as one plugin, and give them the two commands: `claude plugin marketplace add malenaaza/video-editor-skill` and `claude plugin install video-editor@malenaaza`. Then stop.

## Which one to make

Read the file before starting, not from memory: each one holds tested values, prompts ready to paste and known traps.

| The user wants | Read |
|---|---|
| A fast Reel of about 20 seconds from about 6 pictures and one voice file: a hook in huge letters, pictures dropping in, a freeze with their name, a flight round a globe, a chat, a call to action | `references/photo-reel.md` |
| Themselves as a paper doll, their real face on a small drawn body, in any of its scenes | `references/photo-reel.md`, step 4 |
| A longer talk-over Reel where their cut-out moves between paper backgrounds, with a sticker or card for each idea | `references/cutout-presenter.md` |
| For any of them, before the voice is recorded or generated | `references/voice.md` |

If they only say "a Reel with my photos", suggest the first, and one or two doll scenes that fit what they want to say. A filmed video is the video-editor skill: read `<editor>/SKILL.md` and go on there.

## Before starting

- **Answer in the language the user writes in.** Commands, file names and settings keep their names. The text on screen and the captions go in the language of the voice.
- **Whose computer is this?** Run `python -I <editor>/scripts/detect_setup.py where` once per session. `computer`: say nothing. `cloud`: tell the user in plain words first, as in `<editor>/references/setup.md`, In the cloud.
- **Settings:** read `~/.video-editor/my-setup.md` (tool paths, folders, brands, fonts, handle, notes from feedback). If it doesn't exist, follow First setup in `<editor>/references/setup.md`, but skip the questions about cameras and footage. These Reels need FFmpeg, the `speech` and `cutout` Pythons and Node with Remotion, and the `face` one for the paper doll. Ask before installing anything.
- **Run every Python script with `-I`** and the interpreter each guide names, as saved in `my-setup.md`.
- **Project folder:** `<work folder>/<project-name>/` with a `project.md` (from `<editor>/project-template.md`), so the work can go on in another conversation. If there is one already, read it first and don't redo what is done.
- **Ask only what isn't saved:** which brand, what the video is about or sells, and what the viewer should do at the end. Name the product or skill in the video.

## Rules

1. **Only the user's own face, or a person who agreed.** Never a stranger's or a celebrity's.
2. **Pictures of a person are personal data.** They stay in the project folder: never in a repository, never sent anywhere by you.
3. **It must be true.** Pictures or a voice made with AI aren't "photos I took". Remind them of the platform's AI label.
4. **The script is approved before any voice is made, and stills of every scene before the render.** Look at each still yourself first: no text on the face, clean hair, right accents and capitals.
5. **Take only the idea from another creator's video,** never their words, jokes, set or exact scenes.
6. **Never overwrite a finished video:** add `-v2`, `-v3`.
7. **Check every export** with `<editor>/scripts/checkexport.py`, look at frames of every scene, and transcribe the finished file again. Say plainly that you haven't heard it.
8. **When a picture is missing, give the prompt for it at once,** ready to paste in Google Flow (free daily credits), from the guide. Don't offer paid generators or connectors that spend credits unless the user asks.
9. **Never post for the user.** Give them the file, a caption with hashtags (`<editor>/references/posting.md`) and a frame for the cover.

When the user asks for a change, make it and add a dated line under "Notes from feedback" in `my-setup.md`. When something looks wrong that the skill should handle, or they wish it did something it doesn't, fix the video in front of you and follow `<editor>/references/feedback.md`. Never edit the skill's own files during a video. Updating ("update my skill") covers both skills at once: `<editor>/references/setup.md`, Updating the skill.

## What I can do

Show this when the user asks what you can do, in their language:

- **A Reel from your pictures and voice:** a hook in huge letters, your pictures dropping in, a freeze with your name, you flying round a globe, a chat that types, and a call to action with your handle, in your colours and font
- **You as a paper doll:** walking in and waving · driving past signs with your points, then braking · shut in a lift · on a red carpet · crying until you float · buried in comments or beauty products · at a dressing table, giving its verdict · with folders that open and fill up as you name them · jumping over your tips in a video game · changing clothes in a spin · waking up and going to bed · working from home or walking to the shop · a whole "get ready with me" day
- **Its everyday life:** singing in the shower · a video call in pyjama trousers · a fitting room with marks · a trolley and its rising total · a parcel that bursts open · a before and after · the first coffee · tips on a treadmill · dinner until the bill arrives · the phone until 2 a.m.
- **Its life as a video editor:** a timeline that gets shorter · a request to Claude that orders the clips · take 27 · an export stuck at 99 % · a crash without saving · raw against edited · a green screen · no camera, just pictures and a voice · a client's changes · going viral
- **More beauty:** a face mask · a routine in order · sun cream as a shield · two products on the scales · a podium · a magnifying glass on a label · old products in the bin · a suitcase · a wheel that picks the makeup · a live video
- **New Year's Eve:** twelve grapes · the year turning over with a toast · resolutions
- **A cabin in the snow:** snow off the roof · a fire that warms the room · frozen in a block of ice · a snowman · a sledge · snowed in
- **At the beauty shop:** "only looking" · shades on the arm · too many perfumes · the receipt · the bags · sold out
- **From the app to the shop:** ordering and picking it up · imagining a colour on · shades in the app · the same in the shop's mirror · app against real life · a lipstick that will not come off · paying for the one that looks good, with the call to follow
- **You in a spy film:** hanging from a helicopter · coming down between lasers · cutting the wire at 00:01 · pulling off a mask · a burning fuse that explodes into your title
- **You as a cut-out presenter:** a sticker or card for each idea, a checklist, a chat, things circling you or you circling a globe
- **The prompts** to make your expressions and the doll's body in an image generator, if you only have one or two photos

End with one line: "Tell me the topic and I'll write the script."
