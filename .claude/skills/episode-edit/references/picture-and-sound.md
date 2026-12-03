# Picture and sound stage

Scripts run with `~/.local/share/video-ml/bin/python` when they import numpy or cv2 (shot_map, punch_plan,
multicam); the rest run with the plain `python3`. All were tested on the Garrett Michael call (13 Nov, 54 min,
Zoom active speaker, three people) on 2026-12-03.

## shot_map.py: who is on screen

- Layout per half-second: `cam` (one face at least 25 percent of frame height), `gallery` (two or more), `share`.
  Phone feeds are detected by their black side bars and use a 12 percent face threshold.
- Identity = background colour histogram with the person masked out. Same-room clusters merge below `--merge2`
  (default 0.42). Measured on Garrett: same person 0.18 to 0.32 apart, Matt vs Garrett 0.54. If two people
  share a room or a virtual background, they merge: raise nothing, lower `--merge2` to 0.3 and check the sheet.
- A phone feed never merges with a webcam. Clusters under 8 s fold into the nearest person of the same kind.
- `grade` per person: faces moved halfway toward the group median skin balance (red and blue gains within
  6 percent) and brightness (gamma 0.85 to 1.25). Garrett's backlit face (luma 0.29 vs Matt 0.51) gets gamma 1.25.
- Flicker = a camera shot under 2 s between two other shots. Garrett call: 67 flickers in 54 min.

## punch_plan.py: punch-ins

- Emphasis (1.35x): number, money, percent, or a signal phrase. Stale (1.2x): 20 s without a change.
- Sentences over 12 s are split at commas into clauses so run-on talkers still punch on the number.
- At least 8 s between punches; 2.5 to 12 s each; eyes near the upper third with headroom above the cap or hair;
  crop never includes the bottom 6 percent (Zoom label strip).
- Garrett test excerpt: 5 punches in 139 s of camera, all on numbers ("80% leverage", "20 to 25% down").
- Too many? Raise `--gap` to 12 or drop `--strong` to 1.25. Webcam 720p sources look soft past 1.35x.

## picture_pass.py: one encode

- Grades apply only while that person is on camera (timeline `enable`), so shares are untouched.
- Base crop 1.06x on every webcam shot removes Zoom name labels (`--label-crop 1` turns it off). Lower thirds
  must then name everyone.
- Phone feeds: their strip is enlarged, blurred (sigma 30), darkened 8 percent and placed behind the sharp strip.
- Speed: about 9x real time on this Mac (150 s excerpt in 17 s at preset veryfast; medium is slower).
- For shorts, run it without `--punch` so the vertical reframing starts from an unpunched picture.

## multicam.py: gallery recordings

- Needs Zoom's gallery-view file (see `docs/recording-setup.md`). With per-person audio it is reliable; without,
  mouth-band motion is a fallback that confuses nodding and laughing with talking, so read the shot list.
- Audio floor = quietest 5 percent of each track, capped at -50 dBFS, so a guest who never pauses still counts.
- Tested on a synthetic two-person gallery: 8 shots in 60 s, wide opener 3 s, no shot under 3.5 s.
- Tiles are cropped and scaled up to full frame: a 2-person Zoom gallery tile is about 960x540, so singles are
  2x upscales. Fine for a talking head, soft for text. Per-person local recordings remove this limit.

## voice_enhance.py

- Zoom already denoises: the Garrett source floor was -75 dB, so the denoiser barely moves it. The gain comes
  from the EQ and compression: loudness range 4.7 to 2.2 LU, peaks from +0.1 to -1.5 dBFS.
- `--strength normal` (afftdn nr 14) for a fan or street noise; `strong` only when the noise is worse than the
  artefacts. Listen to 10 s of each before choosing.
- DeepFilterNet: installing it was blocked by the permission classifier on 2026-12-03. If Matt installs the
  `deep-filter` binary, the script uses it automatically.

## tighten_plan.py

- Needs a transcript made with the disfluency prompt; without it, whisper silently drops most "um"s.
- Garrett excerpt (150 s): 9 cuts, 5.1 s saved (6 fillers, 2 repeats, 1 restart), all correct on review.
- Restarts never span a sentence end; repeats skip words that are legitimately doubled ("that that", "very very").

## pexels_fetch.py

- Key in `~/.config/pexels/key` (never in the project). Each clip is logged in `assets/broll/SOURCES.md`.

## Lessons from episode 2 (Garrett Michael)
- Check overlays against the punched picture with each graphic's measured alpha box, not the placement estimate:
  punched Zoom close-ups make face boxes 0.3 x 0.7 of the frame. Move a graphic by side first, then by time
  (projects/garrett-michael-2026-11-13/edit/fix_overlaps.py is the template). chapter.html now takes `side`.
- Measure the music bed after compositing: bed = composite audio minus picture audio (invert and amix). Target
  9 to 12 dB under speech; fix a miss with an audio-only remix, video stream-copied.
