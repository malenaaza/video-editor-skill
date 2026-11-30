# Sound: voice cleaning, leveling and sound effects

Part of the video-editor skill. `<skill>` is the folder that holds SKILL.md; rule numbers refer to SKILL.md.

## Clean the voice

Background noise (fans, air conditioning, fridge hum, street noise) and mains hum stay under the words unless they're removed. Use `<skill>/scripts/voice/clean_voice.py`, run with any Python that has numpy (the `speech` environment works).

1. **Measure** each original recording, before any cuts, while it still has its pauses: `python -I clean_voice.py measure <original>`. It gives the noise floor, the gap between speech and noise, any mains hum (50 or 60 Hz) and a suggested strength: none (gap 45 dB or more), light, or strong (gap under 30 dB).
2. **Ask once per brand,** the first time a recording needs cleaning, and save the answer in the brand's `Voice cleaning:` line: "Should I remove background noise and polish your voice? **Automatic** (suggested: only when a recording needs it, at the strength it needs), always light, always strong, or never?" Polish is part of it: rumble cut, gentle evening out of loud and quiet words, softer "s" sounds and a little clarity. If the user only wants noise removal, add `--no-polish`.
3. **Clean** the cut voice track, after cuts and speed-up and before leveling: `python -I clean_voice.py clean <voice.wav> <voice-clean.wav> --strength <light|strong> [--hum <50|60>]`, with `--hum` when the measure found hum. With "automatic", skip cleaning when the suggestion is none, but still offer the polish once. The script picks the best engine installed and says which it used. If it reports that an engine made the voice quieter, it already retried more gently or fell back; mention it to the user.
4. **Check:** compare the "Before" and "After" lines it prints: the gap should grow and the hum should be gone. Transcribe the cleaned voice with `medium` and compare it with the transcript of the uncleaned cut: if any word changed or dropped, clean again one step lighter (strong, light, then `--no-polish` or no cleaning) and say so. You can't hear the result, so ask the user to listen to the first cleaned video and say if the voice sounds too processed (hollow, watery, robotic) or still noisy, then save the answer in `Voice cleaning:`.
5. Clean only the voice: sound effects are mixed in afterwards (Sound effects below), and never run cleaning on music.

## Level each voice

If a video mixes voices (an AI voice and the user, an off-camera interviewer), level each one on its own. Use the transcript to mark which time ranges belong to which voice, and run `loudnorm` on each separately (two passes for accuracy), with the brand's loudness target from `my-setup.md` (default `loudnorm=I=-14:TP=-1:LRA=11` for social video). Join them, then verify with `ebur128` that the voices match within about 1 LU. Never cut an off-camera voice's pauses as silence.

### A quiet voice with clicks

`loudnorm` won't reach a loud target when the voice is quiet and has clicks or breaths: in one edit the raw voice was about -32 LUFS with peaks near 0 dB, and `loudnorm` stopped at -13 LUFS when the brand wanted -11. `<skill>/scripts/voice/leveljoin.py` does what worked: a gain per clip so the clips match, one big gain for the whole voice, and a fast limiter (`alimiter=limit=0.84:attack=3:release=40:level=disabled`) that takes the clicks down instead:

```
python -I <skill>/scripts/voice/leveljoin.py voice-leveled.wav clip1.wav clip2.wav --target -11 --durations <each clip's picture length in seconds>
```

It measures each clip, adjusts the whole-voice gain up to four times until the result is within 0.3 LU of the target, and prints the loudness and true peak. `--durations` pads or trims each clip's voice to exactly its picture, so sync holds at every join. If it says the target wasn't reached, the limiter is holding the peaks: say so and take the target down a little, or clean the voice first. A true peak above -1 dBFS gets a warning (lower `--limit`). Use plain `loudnorm` when it reaches the target; use this when it doesn't, or when several clips must be joined and matched.

## Sound effects

**A sound needs a cause on screen.** Silence is the default: a pop when something appears, a click when a cursor
clicks, typing when someone types, the cash sound for money. Never a whoosh under text, and no more than one or two
effects in a 10-second stretch: more reads as busy, not lively. Place each effect so its loudest moment, not the
start of its file, lands on what causes it (`whoosh.wav` peaks 0.2 s in, `sparkle.wav` 0.16 s): delay it by its
time minus that, in milliseconds.

Add these when the user asks; don't ask them to supply sounds.

- **Source:** `<skill>/scripts/sfx/`: `pop.wav`, `whoosh.wav`, `sparkle.wav`, `cash.wav`. They were generated with FFmpeg and are free to use. Don't download music or effects unless the user asks and the license allows it.
- **Where:** `pop` on each emoji, handle pop and product pop-in, soft key clicks under a typewriter title (`sfx/typing.py`, see `references/graphics.md`), the animated
  explanation's own track (`explainer-sfx.wav` from `explainer.py`, one input delayed to the graphic's start), `whoosh` just before a zoom or end card (start about 0.15 s early so it peaks on the cut), `sparkle` on the title and handle, `cash` on money moments.
- **When:** for an effect tied to a graphic or a word, take the `adelay` milliseconds from `moments.py` (`references/graphics.md`, Placing graphics on words): it finds the word and subtracts the effect's peak. It also warns about too many effects in 10 s.
- **Mix:** copy `sfx-mix-example.txt` and change the `adelay` times (milliseconds), the number of `asplit` outputs, the `amix` input count, and `whole_dur`. Volumes of about 0.36 to 0.54 sit under the voice; 0.20 to 0.30 was too quiet in testing. Finish with `alimiter=limit=0.89:level=false`.

```
ffmpeg -i voice-final.wav -i pop.wav -i whoosh.wav -i sparkle.wav -i cash.wav -/filter_complex sfx-mix.txt -map "[a]" -ar 48000 -c:a pcm_s16le voice-sfx.wav
```

- **Build order:** clean the voice and level it first, mix in the effects, then mux with `-c:v copy`.
- **New sounds** with `aevalsrc`: use `gt(t,0.08)` instead of `t>0.08`, which FFmpeg rejects.
- **Check:** confirm loudness with `ebur128` and transcribe the opening with `medium`, with and without effects. Speech must stay the same. You can't hear the mix, so ask the user to listen and say if the effects are too loud or quiet.
