# ClaudeVideoEditor

Claude Code is the video editor here. Input is a long-form talking-head recording. Output is a finished
YouTube video (B-roll, music, graphics) plus vertical Shorts/Reels cut from the same edit.

## Toolchain (user-local, no Homebrew)

Run `source scripts/env.sh` at the start of every shell, or prefix commands with the paths below.

| Tool | Where | Used for |
|---|---|---|
| ffmpeg / ffprobe 7.0 (static-ffmpeg via uv, arm64) | `~/.local/bin` | all rendering. Upgrade to 8.x via `brew install ffmpeg-full` once Homebrew is available |
| python3 3.12 (uv-managed; uv itself is at `~/Library/Python/3.9/bin/uv`) | `~/.local/bin/python3` | ffmpeg-skill scripts |
| whisper-cli (built from `~/src/whisper.cpp`) + `~/models/ggml-base.en.bin` | `~/.local/bin` | local transcription for MakeMyClip and HyperFrames |
| Node 24 | `~/.local/node24/bin` | MakeMyClip needs it. Default Node is 22. Always call MakeMyClip through the `clip` wrapper in `~/.local/bin`, never bare `npx -y @makemyclip/editor` |
| Skills | `~/.claude/skills/` | `ffmpeg-skill`, `editor` (MakeMyClip), `hyperframes`, `hyperframes-cli`, `hyperframes-registry`, `media-use`, `reverse-any-video`, `style-sampling` |

## Pipeline

The full house standard, the value scale and the sensitivity sweep live in the project skill
`.claude/skills/episode-edit/SKILL.md`. Invoke it for any new recording. Shorts are built in the cinematic
talking-head grammar by `.claude/skills/reel-style/SKILL.md` (scene library in `assets/reel-kit/`, builder
`scripts/build_reel.py`, SFX kit in `assets/sfx/`). The summary below is the short form.

1. **Ingest.** Copy the recording into `raw/`. Never modify files in `raw/`. Create `projects/<slug>/`.
2. **Long-form cut (MakeMyClip, `editor` skill).** `clip timeline new` → `add-media` → `transcribe` →
   `remove-retakes` → `silence` → `check`. Save the word-level transcript to `projects/<slug>/transcript/`.
   Show the proposed cuts and wait for approval before rendering.
2b. **Picture and sound.** `scripts/voice_enhance.py` on the cut, then `scripts/shot_map.py` + `scripts/punch_plan.py`
   + `scripts/picture_pass.py` (per-person colour match, Zoom labels cropped, punch-ins, phone feeds filled). With a
   Zoom gallery recording, `scripts/multicam.py` first. Fillers via `scripts/tighten_plan.py`; a cold open teaser.
   How to record calls for this: `docs/recording-setup.md`.
3. **Graphics and B-roll (HyperFrames).** Plan a shot list from the transcript: which spoken lines get a
   lower third, a title card, a chart, or B-roll. Render each graphic as a short overlay clip in
   `projects/<slug>/graphics/`, never the whole video. Use `hyperframes-registry` blocks before building by hand.
   B-roll comes from `assets/broll/` (own footage or licensed stock) and must have a line in `assets/broll/SOURCES.md`;
   `scripts/pexels_fetch.py` downloads Pexels clips and writes that line.
4. **Music.** Pick from `assets/music/`, each track listed in `assets/music/LICENSES.md`. Duck music 12 to 15 dB
   under speech. Never use music without a license line.
5. **Master export (ffmpeg-skill).** Composite overlays over the cut, loudness -14 LUFS, `export.py --preset youtube`,
   then `check.py --platform youtube`. Output to `projects/<slug>/exports/youtube/`.
6. **Shorts.** Follow `docs/shorts-playbook.md` (rules from the Dec 2026 audit). Read the transcript, propose the 2 to 5
   moments that pass its four filters, 22 to 40 s, each with 2 titles and the proof to show, wait for approval, then `clip timeline short` per moment (9:16, captions, -14 LUFS).
   Finish with ffmpeg-skill `render.py --template shorts` into `projects/<slug>/exports/shorts/`: one vertical file per
   short, used as-is on YouTube Shorts, Instagram Reels and TikTok. No separate per-platform versions.

## Rules

- Every Short: 45 s at most, a face plus the full headline on frame 1 (faceless series: readable footage plus the
  headline), proof by second 10, captions on, no hashtags in the title, one posted per day. Run `scripts/shorts_check.py`.
- Propose, then wait for approval, before any render longer than a preview.
- Value only, chronological: score passages 0 to 3, keep the 3s (see the skill). A 40-minute call becomes about 15 minutes.
- Text never covers a face: run `scripts/face_map.py` and `scripts/overlay_check.py` on the punched picture; zero overlap or move the graphic.
- Long-form is footage-led, not a slideshow: 30 to 40% B-roll cast by eye, no hold over 10 s, numbers over footage;
  `scripts/pacing_check.py` must pass (interview grammar in the episode-edit skill). No Zoom name labels or black phone bars in a master.
- Music is a continuous licensed bed, 9 to 12 dB under speech, measured after the render.
- Re-transcribe the delivered master with `scripts/verify_transcript.py` against `edit/banned_terms.txt` before export.
- Probe before you cut; verify after you render (duration, frame size, loudness). Report measured values.
- Stream-copy when no filter is applied. Re-encode once, at the end.
- Captions last in the filter chain, after overlays.
- Keep every intermediate in `projects/<slug>/`, nothing in `raw/`.
- No B-roll or music without a license line. YouTube downloads via yt-dlp are not licensed B-roll.

## Layout

```
raw/                 source recordings (read-only)
assets/broll/        own clips + licensed stock, SOURCES.md
assets/music/        licensed tracks, LICENSES.md
assets/brand/        fonts, colours, logo, lower-third template
projects/<slug>/     transcript/ edit/ graphics/ exports/{youtube,shorts}/
docs/                research and notes
scripts/env.sh       PATH + env for the toolchain
```
