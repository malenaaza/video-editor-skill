# Notes on a stretch: change only what was marked

Read this when the user reviews a draft or a finished video and marks stretches of it ("at 0:12 to 0:18 the caption is too
small", "keep the part from 0:30", "why is there a whoosh at 0:41?"), or answers a draft with times in it. This is for changes
to **this video**. A problem the skill itself should handle (the skin looks wrong, a word got cut) is also logged for the
author: `references/feedback.md`.

The notes live in `build/review.json`, kept by `scripts/review.py`. A mark is a range of the **finished** video (the cut's
own clock, the one `captions.json` and the draft use), a kind, and a note:

| Kind | Meaning | What you do |
|---|---|---|
| `change` | something there should be different | change it, only there |
| `cut` | remove that stretch | cut it, then `shift` the later marks |
| `keep` | that stretch is right | leave it exactly as it is |
| `question` | the user wants an answer | answer with `reply`; no edit |

## 1. Take the notes down

Record the user's own lines, with `import`, so nothing is paraphrased away. A line is a range, a kind and a note:

```
python -I <skill>/scripts/review.py import build/review.json --storyboard build/storyboard.json --text "0:12-0:18 change: caption smaller
0:30-0:36 keep
0:41 question: why the whoosh?
scene 3 cut"
```

- A range is `0:12-0:18`, `12-18`, `0:12 to 0:18`, one moment (`0:41`, which means that second), or `scene 3` (the storyboard's
  times for that scene, with `--storyboard`). The kind can be written in Spanish too (cambia, corta, deja, pregunta).
- A line it can't read is named and nothing is recorded: ask the user what they meant. A `change` or a `question` needs a
  note. When the user only gives a time ("the caption at 0:12 is wrong"), record it as a `change` with their words.
- `list build/review.json` shows each open mark with what is said there, the storyboard scene, and the planned graphics and
  sounds (add `--captions captions.json --storyboard build/storyboard.json --moments moments-resolved.json`). It also lists
  the keeps to leave alone.
- **A change or cut that overlaps a keep** is flagged `CONFLICT`. Don't guess: ask the user which one wins, then record
  their answer (`done` the one that loses, with their words as the reply).

## 2. Do each mark

For each open mark, one at a time:

1. `review.py progress build/review.json m3` (you are on it).
2. Change **only that stretch**, and only what the note asks. Everything else stays. Graphics, captions, sound effects and
   zooms that sit in the range come from `moments.py`: run it again if the cut or the words moved
   (`references/graphics.md`).
3. Redo only what depends on it (`references/render-cache.md`: `stage.py` says which steps are still good), and look at the
   result with `section.py` of that stretch. A change that moves the cut moves everything after it: preview from the first
   change onward.
4. After editing, check you stayed inside the marks: `review.py touched build/review.json 0:12-0:18` with every range you
   actually changed. `FAIL` means a range lies outside every open change or cut, or touches a keep: put it back.
5. After a `cut` removed seconds, `review.py shift build/review.json --after <the cut's end> --by -<seconds removed>`, so the later
   marks follow the video. The captions, `moments.py` and the storyboard times move too.
6. Close it: `review.py done build/review.json m3 "what you changed"`. Say exactly what changed, in the user's language: they
   read this line.

- **`keep` marks are promises.** Nothing in a keep changes, not a frame and not a caption. If a requested change can't avoid
  one (a cut before it moves it in time but doesn't change it: that is fine; changing its content is not), say so and ask.
- **A `question` is never an edit.** Answer it: `review.py reply build/review.json m4 "the whoosh is on the zoom at 0:41..."`.
  If the answer shows something is wrong, offer to make it a `change`; don't make the change yourself.
- **A mark you can't do** (not enough information, or it would break something): `reply` with a question back. The mark stays
  open until the user answers.
- Look at the result before `done`. If it isn't right, fix it first.

## 3. Then

- All marks done: show the user the changed stretches (the previews), and tell them the full video is made again, in full, and
  checked, as always (`references/render-cache.md`; the export is never skipped).
- A change to a scene the user approved on the storyboard: update the scene's file entry. The fingerprint changes, so
  `storyboard.py` asks again before the final export (`references/storyboard.md`). A note from the user on that scene counts as
  their answer for that scene; don't ask twice.
- Save in `project.md` (Choices and approvals) one dated line per closed mark.
- `list --all` also shows the closed marks and their replies.
