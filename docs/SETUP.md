# Setting up a new machine

This rebuilds the ClaudeVideoEditor setup from the GitHub repo. It assumes an Apple Silicon Mac without Homebrew;
everything installs into your home folder.

## 1. Clone and restore skills and memory

```sh
git clone https://github.com/matthewjshep-bit/claudevideoeditor.git ~/ClaudeVideoEditor
cd ~/ClaudeVideoEditor
sh scripts/restore.sh
```

`restore.sh` copies `vendor/skills/*` into `~/.claude/skills/`, the general memory notes into Claude's project
memory, and the `clip` wrapper into `~/.local/bin/`. The project skills (`episode-edit`, `reel-style`) live in
`.claude/skills/` and load automatically. Clone to the same path (`~/ClaudeVideoEditor`) so the memory folder matches.

## 2. Toolchain

| Tool | Install |
|---|---|
| uv | `python3 -m pip install --user uv` (lands in `~/Library/Python/3.9/bin/uv`) |
| Python 3.12 | `uv python install 3.12`, link `python3` into `~/.local/bin` |
| ffmpeg / ffprobe | `uv tool install static-ffmpeg`, run `static_ffmpeg_paths` once, link `ffmpeg` and `ffprobe` into `~/.local/bin`. Or `brew install ffmpeg-full` if Homebrew is available |
| whisper-cli | `git clone https://github.com/ggml-org/whisper.cpp ~/src/whisper.cpp`, `cmake -B build && cmake --build build -j --config Release`, copy `build/bin/whisper-cli` to `~/.local/bin` |
| Whisper models | `sh ~/src/whisper.cpp/models/download-ggml-model.sh base.en` and `small.en`, move both `.bin` files to `~/models/` |
| Face model | `mkdir -p ~/models/yunet && cp vendor/models/face_detection_yunet_2023mar.onnx ~/models/yunet/` |
| Node 24 | Official tarball from nodejs.org extracted to `~/.local/node24` (MakeMyClip needs it; call it through `clip`) |
| video-ml venv | `uv venv ~/.local/share/video-ml --python 3.12 && uv pip install --python ~/.local/share/video-ml/bin/python -r vendor/requirements-video-ml.txt` |
| gh, yt-dlp | `uv tool install yt-dlp`; gh from its GitHub release |
| Pexels key | Free at pexels.com/api, saved to `~/.config/pexels/key`. Never in this repo |

Then `source scripts/env.sh` in every shell.

## 3. What is not in the repo

- `raw/`, `projects/`, `exports/`: source recordings, renders and per-episode work (55 GB+, and transcripts of
  private calls). Back these up to an external drive or cloud storage separately.
- Episode memory notes (they describe guest calls).
- Secrets.

## Updating the backup

```sh
sh scripts/backup.sh "what changed"
```

This re-copies the user-level skills and general memory notes into `vendor/`, then commits and pushes everything.
To upgrade a third-party skill, reinstall it from its source (below) and run `backup.sh` again.

| Skill | Source | License |
|---|---|---|
| editor | MakeMyClip/editor (GitHub) | MIT |
| ffmpeg-skill | kajisho5/ffmpeg-skill (GitHub) | MIT |
| hyperframes, hyperframes-cli, hyperframes-registry, media-use, reverse-any-video, style-sampling | heygen-com/hyperframes v0.10.4 | Apache-2.0 (`vendor/HYPERFRAMES-LICENSE`) |

`vendor/skills/skill-lock.json` records the exact refs.
