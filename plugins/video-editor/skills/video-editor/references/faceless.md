# A video with no one on camera

Read this when the user wants a video without filming themselves: on-screen text, graphics, pictures and a voiceover.
Animated characters that say a script are a different thing (the `puppet-video` plugin). AI video clips are in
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
4. **Graphics** from the templates in `references/graphics.md` (title card, chat window, before and after, checklist,
   key phrase, subscribe button...). If Remotion isn't installed, say so and ask to install it; don't quietly draw your
   own instead. Render pictures for scenes with a free local generator when there is one, never a real person's face.
5. **Time each scene to its voice file:** voice length plus about 0.6 s. Show what a line talks about while it says it:
   an example the viewer can see or hear beats a label naming it.
6. **Assemble** in FFmpeg over a background that is clearly a colour (a brand gradient, not near-black: the gaps while
   one graphic leaves and the next arrives would read as black frames), then captions from a transcription of the mixed
   voice (`captions.py --on-cut`). Give two graphics of the same kind different `--out` names, or the second overwrites
   the first.
7. **Sound:** level as in `references/sound.md`. No music unless asked.
8. **Storyboard** before the final render: `references/storyboard.md`.
9. **Check** as for every export (`checkexport.py`, frames, a transcription) and finish as in Rule 11. Say plainly that
   you haven't heard it. If the pictures or voice are made with AI, remind them to use the platform's AI label.
