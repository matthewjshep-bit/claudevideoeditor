# Source this before working in this project:  source scripts/env.sh
# Puts the user-local toolchain on PATH without touching ~/.zshrc.
export PATH="$HOME/.local/bin:$HOME/.local/node24/bin:$PATH"   # ffmpeg, ffprobe, python3.12, whisper-cli, Node 24
export MAKEMYCLIP_WHISPER_MODEL="$HOME/models/ggml-base.en.bin"
export MAKEMYCLIP_WORKSPACE="$(cd "$(dirname "${BASH_SOURCE:-$0}")/.." && pwd)/projects"

# Kokoro TTS for `npx hyperframes tts` (faceless narration); venv made with uv, kokoro-onnx + soundfile
export HYPERFRAMES_PYTHON="$HOME/.local/venvs/kokoro/bin/python"
