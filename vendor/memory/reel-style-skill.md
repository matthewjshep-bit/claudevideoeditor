---
name: reel-style-skill
description: Matt wants shorts in the cinematic talking-head "Kallaway" grammar from Joseph's breakdown video; the reel-style skill, scene library and builder were built 2026-12-01
metadata:
  type: project
---

On 2026-12-01 Matt asked to emulate the YouTube breakdown "I Trained Claude on the Most Addictive Editing Style"
(Joseph | Video Editing, TxiP5B4TzTU): three-zone layout (cinematic text top, visual centre, masked speaker bottom),
one accent focus object per scene, dark/light sections, 17 scene types chosen from what is said, a new element every
0.5 to 1 s, planning doc with human approval, cue-sheet SFX. Built as `.claude/skills/reel-style` + `assets/reel-kit`
(13 HyperFrames scene compositions) + `scripts/build_reel.py` + `scripts/planning_doc.py` + `scripts/make_sfx.sh`.
Speaker cutout via `npx hyperframes remove-background` (CoreML, ~0.1 s/frame). Demo: `projects/michael-henry-2026-11-12/reel/ads/out/final.mp4`.

**Why:** Matt judged the first episode's plain captioned shorts as fluff-heavy and wants the retention-oriented style for every future short.

**Update 2026-12-12:** length, opening and captions now follow [[shorts-performance-rules]] (captions on by default).

**How to apply:** For shorts, use reel-style (episode-edit step 11 points to it). Keep the accent red unless Matt asks for brand gold. The Remotion source in the Abiraj128 PR has no licence; we re-implemented, never copy it. See [[michael-henry-episode-pipeline]].
