# The storyboard: approve the plan scene by scene

Read this when the user asks for a storyboard or a plan to approve, before a final export when a
`build/storyboard.json` exists, and for **every new video**: one built from a script, a topic or graphics rather than
trimmed from footage (`references/faceless.md`). For a new video, offer it in one line before the final render ("Do you
want to approve it scene by scene?") and make it unless they say no. A quick edit of footage nobody asked a storyboard
for doesn't need one: don't add a step.

## Write it

After the cut plan is settled (Rule 3) and before the slow renders, write `build/storyboard.json` in the project folder,
one scene per beat of the finished video (a sentence or a short run of sentences, never one per cut):

```json
{"title": "3 mistakes with retinol",
 "scenes": [
  {"start": 0.0, "end": 2.4, "say": "Stop doing this to your skin", "show": "close-up, big title", "job": "hook"},
  {"start": 2.4, "end": 9.0, "say": "Mistake one: using it every day", "show": "caption highlight, a 1 badge", "job": "point"}]}
```

- Times are seconds **in the finished video** (after the cuts), in order, with no overlaps.
- `say` is the spoken line, as it will be heard. `show` is what the viewer sees besides the speaker: the title, the
  graphic, the product tag, the zoom, the end card.
- `job` says what the scene is for: hook, point, proof, demo, turn, payoff, ask. A scene that has no job is a
  candidate to cut: say so.
- Take every number and name from the transcript. Never invent either.

## Show it

`python -I <skill>/scripts/storyboard.py table build/storyboard.json` prints the table with each scene's status. Paste it
into the chat as it is, then ask once, in the user's language: **"Reply like: OK 1, 2, 4; change 3: shorter."**

### A page to look at, not only a table

When there is a draft video, make the page too:

`python -I <skill>/scripts/storyboard.py page build/storyboard.json --video <draft video> --serve`

**Run it in the background.** It opens the page in the user's browser with a **Send to Claude** button, waits, and when
they press it prints the answer, saves it as `build/storyboard-answer.txt` and ends. Act on that answer, then start it
again for the next round. Don't ask them to copy and paste.

- The draft must be the video **as it will be finished** (after the cuts), so each scene's times match. Text and graphics
  don't need to be on it yet: the page is for judging the plan. Without `--video` the page still opens, with no pictures.
- The page's words are English by default. When the user writes in Spanish, add `--lang es` (the scene texts stay as
  written). The answer is the same kind of line either way: `OK 1, 2; change 3: shorter` in English,
  `cambia 3: más corta` in Spanish, and `OK todas` when every scene is OK.
- It plays the draft in a phone frame, shows a picture per scene, can show roughly where the app buttons and the search
  bar sit (**Show safe zone**), and has 👍 OK and ✎ Change (with a box for what to change) on every scene.
- **It stays on this computer.** The page is only reachable at `127.0.0.1`, only it can send an answer, and only the
  page, the draft and the scene pictures can be read. Nothing goes to the internet.
- **When the user is on another device** (remote control, a phone), `--serve` can't reach them: leave it out, which
  writes `build/storyboard.html` to open by double-click, and ask them to press **Copy my answer** and paste it, or just
  to type their changes. Use the table in the chat too.
- Scenes already approved show as approved, and a changed one is flagged.
- The pictures are frames of the user's video: they stay in `build/` (`storyboard-frames/`), never in a report or issue.
- Make the page again after every change, so it shows the current plan.

Then stop and wait. Don't render the final export while you wait.

## Record the answers

- "OK 1, 2, 4" (or "all good"): `storyboard.py approve build/storyboard.json 1,2,4` (or `all`).
- "Change 3: shorter, no product tag": `storyboard.py change build/storyboard.json 3 "shorter, no product tag"`, make the
  change, update the scene in the file, show the table again.
- "OK" means **only the scenes named**. Silence, or a thumbs-up on something else, approves nothing.
- Change **only** the scenes marked for change. A scene that was OK stays as it is.

Each scene carries a fingerprint of its length, spoken line and `show` text. If you edit a scene after the OK, the
table shows it as "changed since OK" and it needs a new OK. Captions style, loudness, colour and retouch levels aren't
part of the fingerprint: tune them without asking again.

Save what was approved in `project.md`, under Choices and approvals, in one dated line.

## Before the final export

`python -I <skill>/scripts/storyboard.py check build/storyboard.json`

- Exit 0: go on.
- Exit 1 (`FAIL`, listing the scenes): **don't make the final export.** Show the table and ask for those scenes.
- **Only the final export is gated.** Test renders, previews, section checks and check frames never need it, so keep
  trying things while the user decides.
- If the user says to export anyway ("just do it, I trust you"), run `storyboard.py waive build/storyboard.json` and
  carry on. It stays in the file, so the next session doesn't ask again.
- No `storyboard.json` means no storyboard was asked for: nothing to check, the export goes through as before.
- **Batch** (`references/batch.md`): the user's approval of each draft there already counts. Write one storyboard per
  video and ask once per video, not twice.
- **A cut that shifts later scenes** only changes their `start` and `end`: update them in the file. Their approvals stay,
  because the fingerprint uses the scene's length, not where it sits. A scene made longer or shorter needs a new OK.
