# A video with no one on camera

Read this when the user wants a video without filming themselves: on-screen text, graphics, pictures and a voiceover.
AI video clips are in
`references/script.md`.

## Order

1. **Ask** what's missing from Rule 1 (who it's for, where it goes, what the viewer should do) plus the topic and the
   language, and what the video is presenting if it shows the user's own product or work: say it by name in the video.
2. **Script first.** A table: time, what is said, what is on screen. One idea per scene, about 3 to 6 seconds each. Only
   true claims, from what the user said or what happened. Wait for their OK.
3. **Voiceover**, unless they want text only. Ask which voice: their own recording, their cloned voice, or a stock one.
   A voice service uses their credits, so say so first. For a language other than English, pick a voice native to the
   country they publish in: a multilingual English voice sounds foreign. Make one file per scene. **The first and the
   last line carry the video:** make 2 or 3 takes of each and let the user choose (you can't hear them). The last one
   must fall like an ending: no "..." and no trailing comma.
   **Keep each line short: about 4 seconds, 10 to 12 words, one idea.** A generated voice has no breath: an 8-second
   list ("cuts the silences, removes the fillers, adds the captions, improves the voice and even...") sounded to the
   user like gasping. Split a long sentence into 2 or 3 files with about 0.35 s between them, and tick or show the
   items as each is said. When the user says a line sounds strange, don't re-record it the same way: send 3 takes (a
   freer voice setting, the words changed a little, and slower and steadier) as audio files and let them pick.
4. **Graphics** from the templates in `references/graphics.md` (title card, chat window, before and after, checklist,
   key phrase, subscribe button...). If Remotion isn't installed, say so and ask to install it; don't quietly draw your
   own instead. Render pictures for scenes with a free local generator when there is one, never a real person's face.
5. **Time each scene to its voice file:** voice length plus about 0.6 s. Show what a line talks about while it says it:
   an example the viewer can see or hear beats a label naming it.
6. **Assemble** in FFmpeg over a background that is clearly a colour (a brand gradient, not near-black: the gaps while
   one graphic leaves and the next arrives would read as black frames), then captions from a transcription of the mixed
   voice (`captions.py --on-cut`). Give two graphics of the same kind different `--out` names, or the second overwrites
   the first.
7. **Sound:** level as in `references/sound.md`. No music unless asked. **Add soft sound effects from the first
   draft**, each with a cause on screen (a pop when a sticker or card appears, a tick for each checked item, typing
   under a chat message, a sparkle on the key word, a whoosh before the end card), and say you did. A draft with only
   a voice reads as unfinished: a user once asked for them in the first review. Keep them soft, and offer to keep
   only the main ones if it feels busy.
8. **Storyboard** before the final render: `references/storyboard.md`.
9. **Check** as for every export (`checkexport.py`, frames, a transcription) and finish as in Rule 11. Say plainly that
   you haven't heard it. If the pictures or voice are made with AI, remind them to use the platform's AI label.

## When the user wants to appear in it

A cut-out presenter (the user's face as a sticker over paper backgrounds, a sticker or card for each idea) is made from
photos or images of them, not filmed, and so are the fast Reel from six pictures and a voice, and the paper doll. All three are the
**photo-reels** skill, in this same plugin: use it (`<skill>/../photo-reels/SKILL.md`).
