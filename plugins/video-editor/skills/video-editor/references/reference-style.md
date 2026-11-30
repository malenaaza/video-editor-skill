# Editing "like this one"

Read this when the user gives a reference for the **look and pace** of an edit: a video, a reel link, "make it like
this creator's". A reference sets how fast the video moves as well as how it looks, so measure it; don't judge it by eye.
(A brand's one-time study of an account for its brand sheet is in `references/brand-sheet.md`; this is for one edit.)

**Borrow the format, type and pace only.** Never reuse the creator's lines, titles, music or footage. Only download
what the user may study, for private study, into `<work folder>/<project>/reference/`, and offer to delete it when the
edit is done. A link: `yt-dlp` as in `references/setup.md`, Links.

## 1. Look at it

1. Contact sheets that cover the whole reference, two frames a second, and again around the cuts:
   `ffmpeg -i ref.mp4 -vf "fps=2,scale=270:-2,tile=6x4" ref-sheet-%02d.jpg`. Open every sheet.
2. Write down what you see in `build/reference.md`: the colours and backgrounds, the type (case, weight, size, where it
   sits), how captions highlight words, the layouts (full frame, cards, split), what graphics appear and what they show,
   how it opens and ends, and where the cuts and zooms land.
3. Say in one line which of the brand's saved looks fits, and what differs. Don't change the brand's colours or fonts
   because of a reference unless the user says so.

## 2. Measure it

```
<speech python> -I <skill>/scripts/transcribe.py ref.mp4 transcript
<speech python> -I <skill>/scripts/pace.py measure ref.mp4 --transcript transcript/ref.json --out build/reference-pace.json
```

It reports how often the picture changes a second, the longest stretch with no change, words a second and when the
first word comes. These are the pace of the picture and the voice, not a verdict on quality. Copy the numbers into
`reference.md`. A reference with no speech still gives the picture numbers.

## 3. Edit toward it, then measure yours

Use the numbers where they matter: if the reference changes the picture once a second, a plan with one change every four
seconds will feel slow however good it looks. Plan the zooms, graphics and layout switches on stressed words
(`captions.json` has the times). When the edit is rendered (the clean cut with its text and graphics, not the raw take):

```
<speech python> -I <skill>/scripts/pace.py measure <your render> --transcript <your transcript> --out build/your-pace.json
<speech python> -I <skill>/scripts/pace.py compare build/reference-pace.json build/your-pace.json
```

- Exit 0: within 20% on every number. Say so in one line.
- Exit 1: it lists what differs and what to try. Fix what is cheap (more changes on stressed words, something on screen
  inside the longest still stretch), measure again. Don't chase the numbers against what the user asked for: if a
  difference is deliberate (they want it calmer), say so and move on.
- Don't compare a raw take, or a reference of a very different kind of video (a talking head against a montage).
- Show the user the two sets of numbers in a few lines, in their language, with the end-of-edit report.

Save the choice in `project.md` (Choices and approvals): which reference, and the numbers it was held to.
