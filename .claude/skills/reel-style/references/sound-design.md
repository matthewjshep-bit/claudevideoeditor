# Sound design (after the visuals are approved)

1. Cue sheet, one row per on-screen event: time from the reel start, event, file, volume. Save as `cue-sheet.md`.
2. Put it in the plan as `"sfx": [{"at": 0.0, "file": "whoosh.wav", "volume": 0.45}, ...]`. With `"auto_sfx": true`
   the builder also adds a whoosh at every animation scene start and a snap at every `aroll` start; set it false
   once the cue sheet is complete.

SFX kit (`assets/sfx`, made by `scripts/make_sfx.sh`): whoosh (cut into an animation scene, big slides), snap (cut
back to a-roll), pop (element entrances; at most one per 4 frames), click (underline draws, selections), type
(typing, every 3 to 4 frames at 0.2), riser (graphs climbing, selection closing in), ding (payoff, CTA), cash
(money appears).

Mix: voice is king. SFX 0.3 to 0.5. Music, if any, 0.05 to 0.1 (`"music": {"file": ..., "volume": 0.08}`), licensed
only. Never stack more than two SFX within 3 frames. Leave a silent beat before a key line.
