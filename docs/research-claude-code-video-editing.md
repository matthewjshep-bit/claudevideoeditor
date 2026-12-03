# Claude Code video editing: repo research (30 Nov 2026)

Goal: edit long-form talking-head video in Claude Code with B-roll, music and graphics,
then cut Shorts/Reels from the same source. Machine: macOS, Node 22.23, Python 3.9, no ffmpeg yet.

Stars and dates below were read from the GitHub API on 30 Nov 2026.

## Shortlist

| Repo | Stars | Last push | License | What it is | Fit |
|---|---:|---|---|---|---|
| [heygen-com/hyperframes](https://github.com/heygen-com/hyperframes) | 93.5k | 1 Dec 2026 | Apache-2.0 | HTML-to-MP4 video engine + Studio app + 9 Claude Code skills (`/hyperframes`, `/media-use`, registry of ~450 blocks: captions, overlays, titles, charts). Edits own footage, podcast edit, music/SFX via free local tools or HeyGen. | Graphics, captions, music layer. Slow renders (independent test: 23.5 min for a 15 s brief). |
| [kajisho5/ffmpeg-skill](https://github.com/kajisho5/ffmpeg-skill) | 13.1k | 1 Dec 2026 | MIT | 41 typed FFmpeg tools with verification, MCP server. Cut, silence removal, 9:16 reframe, captions, loudness, `render.py --template all` exports TikTok/Reels/Shorts/YouTube from one edit with platform safe zones. No API keys. | Mechanical edits and platform export. Does not decide what to cut. |
| [browser-use/video-use](https://github.com/browser-use/video-use) | 31.8k | 8 Oct 2026 | MIT | Skill: transcribe (ElevenLabs Scribe), cut fillers/dead air, colour grade, overlays via HyperFrames/Remotion, burn subtitles, self-eval loop, session memory. | Strong long-form cut craft. Needs ElevenLabs API key; cloud version coming, repo quieter since Oct. |
| [MakeMyClip/editor](https://github.com/MakeMyClip/editor) | 63 | 1 Dec 2026 | MIT | Skill + CLI + MCP + browser timeline. Local whisper.cpp, remove silence and repeated takes, cut by transcript, captions, `clip timeline short` cuts vertical shorts from the long timeline, export FCPXML/Premiere XML. | Best local long-form -> shorts flow. Young project, needs Node 24. |
| [mutonby/openshorts](https://github.com/mutonby/openshorts) | 10.1k | 1 Dec 2026 | MIT | Docker app: AI moment detection (Gemini or local Ollama), face tracking, split-screen for two speakers, captions, hook text, MCP server. | Automated "find the best moments" shorts. Heavy setup (Docker, 8 GB RAM, 5 to 8 min per 8 min video on CPU). |
| [petergyang/video-short](https://github.com/petergyang/video-short) | 248 | 20 Nov 2026 | MIT | Skill on HyperFrames + local Parakeet transcription: raw take -> polished 9:16 short with B-roll (own footage + yt-dlp), HTML motion graphics, captions, optional Gemini music. Frame-level review page. | Polished individual shorts. |
| [hassancs91/claude-youtube-editor](https://github.com/hassancs91/claude-youtube-editor) | 397 | 5 Nov 2026 | MIT | 8 skills: transcript cut, Remotion TSX visuals synced to words, voice cleanup, SFX, thumbnails, YouTube upload, brand setup. | Closest to a full long-form YouTube pipeline. Paid APIs: AssemblyAI, ElevenLabs, Gemini. |
| [AgriciDaniel/claude-shorts](https://github.com/AgriciDaniel/claude-shorts) | 641 | 11 Jul 2026 | MIT | Skill: faster-whisper, Claude scores 8-12 segments on a rubric, boundary snapping, Remotion captions, platform export. | Good idea, but stale since July and tuned for NVIDIA GPUs. |
| [remotion-dev/skills](https://github.com/remotion-dev/skills) | 8.5k | 30 Nov 2026 | none stated | Remotion's official agent skills (create, markup, captions, render, elements). | Alternative graphics engine to HyperFrames; faster renders, plainer default look. |
| [zhuyansen/awesome-claude-video-skills](https://github.com/zhuyansen/awesome-claude-video-skills) | 3.1k | 30 Nov 2026 | n/a | Directory of 180 repos by type, security graded, 16 tested end to end. | Use to find niche skills later. |

Also seen, not chosen: pireel (1.5k, AGPL, embeddable editor, AI needs a host), OpenChatCut (3.4k, AGPL,
timeline app), FireRed-OpenStoryline (3.8k, stale since July), ghost-editor (980, reels only),
appariciojunior/video-editor-skills (DaVinci Resolve, CC BY-NC so no commercial use), DaVinci Resolve MCP
servers (need Resolve installed, several need Studio).

## Recommendation

No single repo covers the whole brief well. Use three layers that already reference each other:

1. **Cut layer: MakeMyClip/editor.** Local transcription, silence and retake removal, transcript cuts,
   and `clip timeline short` for shorts cut from the already-cleaned long timeline. Fallback if it proves
   too young: browser-use/video-use (needs an ElevenLabs key).
2. **Graphics, captions, B-roll, music layer: HyperFrames.** Install as a Claude Code plugin. Use
   `/hyperframes` for lower thirds, titles, charts and overlays, and `/media-use` for music, SFX and
   B-roll sourcing with free local tools. Remotion official skills are the alternative if render time hurts.
3. **Export layer: kajisho5/ffmpeg-skill.** Reframe, loudness (-14 LUFS), and one-command export to
   YouTube, Shorts, Reels and TikTok with platform safe zones, each output probed and verified.

For shorts specifically: start with MakeMyClip `short` + ffmpeg-skill templates, where Claude reads the
transcript and proposes the moments. Add OpenShorts later only if you want fully automated moment
detection and face tracking across many videos.

## Setup on this Mac

```bash
brew install ffmpeg whisper-cpp yt-dlp
npx ffmpeg-skill setup                       # installs skill into ~/.claude/skills and checks ffmpeg
claude plugin marketplace add heygen-com/hyperframes
claude plugin install hyperframes@hyperframes
# MakeMyClip needs Node 24:
nvm install 24 && nvm use 24                 # or fnm / volta
npx skills add MakeMyClip/editor
# whisper model for MakeMyClip (download ggml-base.en.bin from huggingface.co/ggerganov/whisper.cpp)
export MAKEMYCLIP_WHISPER_MODEL=~/models/ggml-base.en.bin
```

## Proposed project layout

```
ClaudeVideoEditor/
  CLAUDE.md          pipeline rules: ingest -> long-form cut -> graphics -> export -> shorts
  raw/               source recordings (never modified)
  assets/
    broll/           own clips and licensed stock (Pexels, Pixabay)
    music/           licensed tracks; note license per file
    brand/           fonts, colours, logo, lower-third template
  projects/<video>/
    transcript/      word-level transcript from whisper.cpp
    edit/            MakeMyClip timeline, EDL, FCPXML
    graphics/        HyperFrames compositions
    exports/         youtube/ shorts/ reels/ tiktok/
```

## Watch-outs

- B-roll pulled from YouTube via yt-dlp is usually not licensed for reuse. Prefer own footage, Pexels,
  Pixabay or paid stock. Same for music: keep a license note next to each track.
- HTML-rendered graphics (HyperFrames) are slow to render. Render graphics as short overlay clips,
  not whole 20-minute videos.
- Aggregator star counts and rankings (SkillsLLM, agentskillshub) differ from GitHub; the table above
  uses GitHub API values.
