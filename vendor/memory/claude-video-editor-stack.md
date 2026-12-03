---
name: claude-video-editor-stack
description: Chosen stack for the ClaudeVideoEditor project (MakeMyClip cut layer, HyperFrames graphics, ffmpeg-skill export) and the repos rejected, decided 2026-11-30
metadata:
  type: project
---

Decision 2026-11-30: ClaudeVideoEditor uses three layers: MakeMyClip/editor for the long-form cut and
`clip timeline short` for shorts, HyperFrames (HeyGen) skills for graphics/captions/B-roll/music, and
kajisho5/ffmpeg-skill for verified platform exports. Research table is in `docs/research-claude-code-video-editing.md`.

**Why:** No single repo covered long-form + B-roll + music + graphics + shorts. video-use (31k stars) needs an
ElevenLabs key; claude-youtube-editor needs AssemblyAI/ElevenLabs/Gemini; claude-shorts is stale and NVIDIA-oriented;
OpenShorts is Docker-heavy. Matt wants a local, free-first pipeline.

**How to apply:** Follow the pipeline in the project CLAUDE.md. Suggest OpenShorts only if Matt wants hands-off moment
detection at volume; suggest ElevenLabs only for SFX/music generation or if whisper quality disappoints. See [[mac-user-local-toolchain]].
