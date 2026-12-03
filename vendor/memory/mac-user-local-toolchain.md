---
name: mac-user-local-toolchain
description: Matt's Mac has no Homebrew or admin install path; video toolchain lives in user-local dirs, and the permission classifier blocks ~/.zshrc edits and third-party binary downloads
metadata:
  type: project
---

Matt's machine (Apple Silicon, macOS 27) has no Homebrew, no `claude` CLI on PATH, Node 22 user-local in
`~/.local/node`. On 2026-11-30 the video toolchain was installed user-locally: ffmpeg/ffprobe 7.0 via the
`static-ffmpeg` uv tool (linked in `~/.local/bin`), Python 3.12 via uv (`~/Library/Python/3.9/bin/uv`),
whisper.cpp built in `~/src/whisper.cpp`, Node 24 in `~/.local/node24`, MakeMyClip through the `~/.local/bin/clip` wrapper.

**Why:** The auto-mode classifier denied editing `~/.zshrc`, piping remote install scripts to sh, and
downloading ad-hoc binaries from third-party sites. Package-manager routes (npm, pip/uv, git clone + build) were allowed.

**How to apply:** Use `source scripts/env.sh` in the ClaudeVideoEditor project for PATH, not shell-profile edits.
Prefer npm/uv/pip packages or source builds over curl-to-shell or binary zips. Call MakeMyClip via `clip`, never bare
`npx -y @makemyclip/editor` (default Node is 22). Related: [[claude-video-editor-stack]].
