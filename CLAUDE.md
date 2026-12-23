# Working on this repository

Two kinds of session use this repo. Keep them apart so they never overwrite each other.

- **Using the skill** (editing a video): users install it as the `video-editor` plugin (marketplace `malenaaza`); the
  owner's development computer reads it from `~/.claude/skills/video-editor`, a link to the clone. Do not change skill files
  during an edit. If something is wrong, say what and where, and fix it as a separate task in the repository.
- **Changing the skill** (this repository): follow the rules below.

## Rules for changing the skill

1. **One place edits at a time.** Before editing, run `git fetch` and `git status`. If the branch is behind, `git pull` first.
   If another session (cloud or local) is working on the same branch, wait or use your own branch.
2. **Each session has its own branch.** A cloud session pushes only to its own `claude/...` branch. A session on the user's
   computer pushes to `local/<topic>`. Never push to a branch another session owns. Changes meet in a pull request, not by
   pushing to the same branch.
3. **The installed skill is the repository, not a copy.** On the owner's development computer `~/.claude/skills/video-editor`
   should be a link to `plugins/video-editor/skills/video-editor` in a clone of this repository, and `~/.claude/skills/photo-reels`
   a link to the `photo-reels` folder next to it (don't also install the
   plugin there, or Claude finds the skill twice), so changes show up in `git status` and are never lost
   or overwritten. If it is a plain copy, say so and offer to replace it with a link.
4. **Commit small and push often**, so work is never only on one machine.
5. **Tests must pass** before pushing: `python tests/test_skill.py`. Add a test for each new script or setting.
6. **Personal data stays out of the repository:** no videos, audio, transcripts, photos or frames of the user's face,
   `my-setup.md`, or paths that contain a name. The user's settings live in `~/.video-editor/`.
7. **When asked to fix the skill without a specific problem,** read `~/.video-editor/skill-issues.md` on the user's computer
   (open entries, newest first), pick the most useful one, find the cause with the saved frame and the build folder it names,
   fix it, add a test, and set `Status: fixed in <pull request or commit>`. A cloud session can't see that file: the user
   pastes the entry and attaches the frame.
8. **Releases:** the version lives in three places that must match (a test checks): the skill's `VERSION`
   (`plugins/video-editor/skills/video-editor/VERSION`), `plugins/video-editor/.claude-plugin/plugin.json` (the plugin
   system only updates when it changes) and the stub `video-editor/VERSION` (old copies still read it). Raise them
   together when a change should reach users (a fix, a new tool), in the same change as the code, so "update my skill" notices it. People install from `main`,
   so only merge what is ready for them.
9. **Users' bugs and ideas arrive as GitHub issues** (labels `bug` and `enhancement`, from `scripts/report.py` or the issue
   templates). When asked what to work on, read the open issues. Reports from users have no frames or personal data; if a
   problem needs one, ask the user who sent it to share it themselves. A fix goes in a pull request whose description says
   `Fixes #<issue>`, and raises `VERSION`, so the reporter gets it with "update my skill".
10. Update `CHANGELOG.md` and the docs in `video-editor/references/` in the same change as the code. Update
    `README.md` too: a new feature goes in **What it does** (the list people read first), not only in the file
    list, and every new script or template goes in the file tree in `docs/architecture.md`. The user manuals
    (`docs/video-editor-manual.pdf` and `.es.pdf`) are built by `python docs/manual/build_manual.py` (needs
    `reportlab`): when a change alters what a user does or sees, edit its text there (every text is written in English
    and Spanish side by side), rebuild both PDFs and commit them with the change. `SKILL.md` stays under 52 KB: put
    detail for a step only some videos need in `references/`.
11. **Before opening a pull request,** fetch `main` and merge it into the branch, so the pull request shows only this
    branch's changes and never seems to undo something the owner changed on `main` (for example a README edit made
    on GitHub).
