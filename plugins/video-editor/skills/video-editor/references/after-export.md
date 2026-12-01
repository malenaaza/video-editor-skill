# Longer videos, and changes after the export

Read this for a Reel over 3 minutes, or when the user asks to remove lines after the video has been exported (SKILL.md, Rule 10).

**Reels over 3 minutes:** Reels allow up to 3:00 including the end card; TikTok allows longer. Offer two versions: the full one for TikTok and a trimmed one for Reels, with the trims listed in the storyboard. Do the slow work (clean render, retouch, blur) once on the full cut, then cut the other versions from that footage by output frame ranges, so masks never need rebuilding. Captions, emojis, sound and the end card are built per version.

**Changes after export that only remove lines:** don't rebuild masks or retouch. For fillers, held sounds and pauses, `drops.py` does it (`references/fillers.md`): whole frames, voice and picture together, with a time map for the captions. For whole lines, add the cuts to the plan, map each kept source frame to its index in the finished retouched footage, trim that footage, then rebuild the voice, captions, emoji times and sound effects. Drop captions whose words fell inside a removed stretch, put back any kept word dropped by mistake, and remove an emoji and its sound if its line was cut. To fix a clipped word after masks are built, splice the missing frames in instead of rebuilding everything.
