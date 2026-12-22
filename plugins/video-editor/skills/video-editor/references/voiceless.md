# A video with no voice, made of short takes ("Get Ready With Me")

Read this when the user wants a video with no one speaking, where they show their makeup (or a product, a routine) in
many short takes. Nothing in it can be cut by words, so it is cut by the length and the movement of each take.
Text on screen, captions, sound and export follow the usual steps; a video with a voiceover is `references/faceless.md`.

## Order

1. **Ask** only what is missing: the title (for "Get Ready With Me" keep it in English, the format's name, and write the
   caption and the on-screen text in the language of the audience), whether the product names show on screen, and the
   sound: no music unless asked, and the sound of the products (kept, levelled as in `references/sound.md`).
2. **Takes:** many short takes, one action each, in the order they appear on screen. The last one is the finished look.
   They can be filmed longer than 3 seconds: the tool cuts them.
3. **Plan:** `python -I <skill>/scripts/quickcuts.py plan <take> <take> ... --out quickcuts.json`. Each take is cut to
   at most 3 seconds (`--max`), keeping the stretch with the most movement, and a take already short stays whole.
   **The video opens with the last 2 seconds of the last take** (the finished look as the hook; `--opener` changes the
   length, `--opener-from` the start, `--opener 0` leaves it out). The finished look also stays at the end. Use a
   different moment for the opener than for the end when the take is long enough, so it doesn't feel like a loop.
4. **Look at the plan.** Movement is a guess at the interesting moment, not a judgement of the makeup, so show the user a
   frame from each kept stretch (the storyboard page, `references/storyboard.md`) and change a take's `start` in
   `quickcuts.json` when it kept the wrong moment. Say which takes were cut and from how long.
5. **Build:** `python -I <skill>/scripts/quickcuts.py build quickcuts.json --out quickcuts.mp4`. It refuses a plan with a
   take over the limit, and gives a take with no sound silence. It keeps phone footage upright, keeps the first
   stretch's frame rate, and converts HDR takes to normal colour (it says so if this FFmpeg can't).
6. **Text and graphics** (`references/graphics.md`): the title on the first take, a short product name on each step,
   the handle at the end. Keep them off the face and clear of the app's buttons and search bar (`safezones.py`; the top
   210 px of a TikTok video are covered). Don't guess a product name: use what the user said or the label in the take.
7. **Check** as for every export (`checkexport.py`, frames). Say plainly that you haven't heard it. If the pictures or
   voice are made with AI, remind them to use the platform's AI label.
