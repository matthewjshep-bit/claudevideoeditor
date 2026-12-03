---
name: picture-sound-stage
description: Long-form "picture and sound" stage added to episode-edit 2026-12-03 (shot map, punch-ins, colour match, multicam, voice chain, fillers, cold open)
metadata:
  type: project
---
Added 2026-12-03 after Matt asked how to make the main video "well edited". Scripts: shot_map.py, punch_plan.py,
picture_pass.py, multicam.py, voice_enhance.py, tighten_plan.py, words.py, pexels_fetch.py; tuning notes in
`.claude/skills/episode-edit/references/picture-and-sound.md`; recording advice in `docs/recording-setup.md`.

**Why:** Zoom active-speaker recordings have only one angle, so real speaker switching needs Zoom gallery view or
per-person recordings next time; on existing files we grade, crop labels, punch in and smooth instead.

**How to apply:** cv2/numpy scripts run with `~/.local/share/video-ml/bin/python`. Cold open is joined in front of
the finished master (timemap.py assumes forward segments). Installing DeepFilterNet (pip) was blocked by the
permission classifier; voice_enhance falls back to afftdn. Pexels key goes in ~/.config/pexels/key (Matt's step).
punch_plan frames on the head's extremes over the sentence (lean-ins cropped heads on the first Garrett run).
Related: [[garrett-michael-recording]], [[michael-henry-episode-pipeline]], [[mac-user-local-toolchain]].
