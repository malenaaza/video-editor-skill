# Sound effects

`pop.wav`, `whoosh.wav`, `sparkle.wav`, `cash.wav`, `typing.py` and `action.py` (a helicopter, a burning fuse, lasers, a ticking clock, rubber, a car and its tyres, a lift) were generated with FFmpeg and Python for this skill.

`pop-soft.wav`, `whoosh-soft.wav` and `shutter.wav` were made with Earshot 1.0.0 (https://github.com/Leonxlnx/earshot,
MIT licence), from the requests "a soft pop", "a whoosh" and "a camera shutter click" (the designs `pop/soft`,
`whoosh/soft` and `camera/shutter`), and saved as 16-bit 48 kHz stereo WAV. Earshot's licence says what it renders belongs
to whoever rendered it and is free for any use, commercial too, without credit. `camera/shutter` is rendered from
recordings in the public domain (CC0), credited in Earshot's own files (`earshot/data/resyn/CREDITS.md`): among them
cabled_mess, BigSoundBank, roachpowder, Kodack and Kinoton. CC0 asks for no credit; it is given here anyway.

Where each sound is loudest (seconds into the file), measured on the file's loudest sample, as `moments.py` uses it:
`whoosh` 0.20, `sparkle` 0.16, `pop-soft` 0.025, `whoosh-soft` 0.24, `shutter` 0.12.
