---
name: reel-style
description: Build a high-retention vertical short (9:16) in the "cinematic talking-head" style - top cinematic text with an accent underline, a motion-graphic scene in the centre, the speaker cut out at the bottom, dark and light themes, one accent focus object per scene, a new element every 0.5 to 1 s, snap cuts and cue-sheet sound design. Use for any short, reel or TikTok cut from a long-form recording, and whenever Matt says "reel style", "Kallaway style", "animated short" or "make the shorts look like the breakdown video".
---

# Reel style

The method has three phases, each with a human stop: **study** (done, this skill), **plan** (a planning doc
Matt approves), **build** (an edit plan rendered by `scripts/build_reel.py`, stills approved, then sound design).
The planning principle: **every scene does a job for the viewer**: make the idea visible, show proof, or re-hook.
Decoration is not a job.

**Read `docs/shorts-playbook.md` first: it decides which moments become Shorts, the title, the length and the opening.**
Read before building: `references/design-rules.md`, `references/scene-types.md`, `references/psychology.md`,
`references/sound-design.md`, `references/edit-plan.md`. The scene library is `assets/reel-kit/compositions/`
(HyperFrames), the SFX kit is `assets/sfx/` (synthesised, rights-free), the builder is `scripts/build_reel.py`.

## Phase 1: the passage

A reel is one claim and its proof, 22 to 40 s (45 s is the limit; the builder refuses more), chosen from the score-3
passages by the four filters in `docs/shorts-playbook.md`, under the same sensitivity sweep. Cut any setup off the front:
the first words are the result or the tool. Cut it on sentence edges from the word-level transcript. Extract the passage to
`reel/<name>/raw.mp4` (video and audio) and remove the speaker's background:
`npx hyperframes remove-background raw.mp4 -o matted.mov` (ProRes 4444, about 0.1 s per frame on this Mac).
Without a matte the builder falls back to a fade-masked crop, which reads as masked at phone size but is weaker.

## Phase 2: plan

1. `scripts/planning_doc.py words.json plan.md --start <s> --end <s>` splits the passage into about 2.5 s script
   blocks with a suggested scene type per block.
2. Fill the table: scene type, theme, cinematic text (lead | emphasis), and what appears in what order. Merge
   or split blocks so each scene is 1.5 to 4 s and something new appears every 0.5 to 1 s.
3. Put the title (2 options, run through `scripts/shorts_check.py --title`), the opening headline, the length and the
   second the proof appears above the table. Show Matt the table. He edits or approves. If he says "you plan it", write it all, then show it before building.

Choosing a scene from what is being said: `references/psychology.md` has the mapping. Roughly 28 percent of the
runtime is `aroll` (the face, for transitional and emotional lines), the rest is animation scenes.

## Phase 3: build

1. Write `reel/<name>/plan.json` (`references/edit-plan.md`). Scenes are contiguous: `to` of one equals `from` of
   the next. Boundaries come from word timings, never guesses.
2. `python3 scripts/build_reel.py reel/<name>/plan.json reel/<name>/out` checks the house rules, renders every scene, composites the
   speaker into the bottom zone, concatenates, mixes voice + SFX (+ optional music at 0.05 to 0.1), normalises
   to -14 LUFS, burns the captions, exports for Shorts and runs the platform check. It writes `preview.png` (frame 1, then
   one frame per scene) and `captions.txt`.
3. Look at `preview.png` before anything else, and proofread `captions.txt` (names go in `caption_fixes`). Fix: a first
   frame whose headline can't be read at phone size, captions over a face (the builder measures it), text wider than the frame, two accent objects in one scene,
   a visual that overlaps the speaker's face (faces sit at about y 1350 to 1600), a scene with nothing new in it.
4. Sound design after the visuals are approved: write a cue sheet (`references/sound-design.md`), put it in the
   plan as `sfx`, set `auto_sfx` false if the sheet replaces the defaults, rebuild. Voice stays on top.
5. Deliver to `exports/shorts/` with `exports/shorts.md` in the playbook's format, then run `scripts/shorts_check.py` with
   `--start` and look at `first-frames.jpg`. Give Matt the one-a-day schedule with the files.
   Captions are on by default (Matt, 2026-12-12); `"captions": false` only if he asks.

## Non-negotiables
- Zones on every animation scene: text (y 130 to 500), visual (500 to 1180), captions (1200 to 1270), speaker (1260 to 1920). The
  visual never covers the face. The face map and `overlay_check.py` still apply to anything added by hand.
- Cinematic text is 6 to 7 words that paraphrase the line, emphasis phrase last with the underline. It is not a caption.
- One accent object per scene. The emphasis underline is the only exception.
- Themes switch per section, not per scene; the switch is a re-hook.
- Something new on screen every 0.5 to 1 s; entrances fast, exits are cuts.
- Scene 0 is `aroll`: a face plus the whole headline on frame 1, held 3 s or more. The proof is on screen by second 10. End on `cta` only when there is a real call to action.
- Sensitivity rules from episode-edit apply unchanged: nothing non-public appears, on screen or in the text.
