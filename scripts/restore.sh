#!/bin/sh
# Rebuild a working setup from a fresh clone. See docs/SETUP.md for the toolchain (ffmpeg, whisper, Node 24).
#   git clone https://github.com/matthewjshep-bit/claudevideoeditor.git ~/ClaudeVideoEditor
#   cd ~/ClaudeVideoEditor && sh scripts/restore.sh
# Will not overwrite a skill or memory note that already exists unless you pass --force.
set -e
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
FORCE=""; [ "$1" = "--force" ] && FORCE=1
MEMDIR="$HOME/.claude/projects/$(echo "$ROOT" | sed 's#[/.]#-#g')/memory"

mkdir -p "$HOME/.claude/skills" "$MEMDIR" "$HOME/.local/bin" "$ROOT/raw" "$ROOT/projects" "$ROOT/exports"
for d in "$ROOT"/vendor/skills/*/; do
  s=$(basename "$d"); dest="$HOME/.claude/skills/$s"
  if [ -e "$dest" ] && [ -z "$FORCE" ]; then echo "skip skill $s (exists)"; continue; fi
  rsync -a --delete "$d" "$dest/"; echo "skill $s"
done
for f in "$ROOT"/vendor/memory/*.md; do
  n=$(basename "$f"); dest="$MEMDIR/$n"
  if [ -e "$dest" ] && [ -z "$FORCE" ]; then echo "skip memory $n (exists)"; continue; fi
  cp "$f" "$dest"; echo "memory $n"
done
[ -e "$HOME/.local/bin/clip" ] && [ -z "$FORCE" ] || { cp "$ROOT/tools/clip" "$HOME/.local/bin/clip"; chmod +x "$HOME/.local/bin/clip"; }
chmod +x "$ROOT"/scripts/*.sh "$ROOT"/scripts/*.py 2>/dev/null || true
echo "Done. Project skills (.claude/skills) load automatically from the repo. Next: docs/SETUP.md."
