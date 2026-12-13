#!/bin/sh
# Snapshot everything this project depends on into the repo, then commit and push.
#   scripts/backup.sh ["commit message"]
# Copies the user-level skills (~/.claude/skills) into vendor/skills and the general Claude memory notes into
# vendor/memory. Episode memory notes (they describe guest calls) are skipped; the repo is public.
set -e
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
SKILLS="editor ffmpeg-skill hyperframes hyperframes-cli hyperframes-registry media-use reverse-any-video style-sampling"
MEMDIR="$HOME/.claude/projects/$(echo "$ROOT" | sed 's#[/.]#-#g')/memory"
MEMORY_PUBLIC="mac-user-local-toolchain claude-video-editor-stack reel-style-skill picture-sound-stage shorts-performance-rules"

mkdir -p "$ROOT/vendor/skills" "$ROOT/vendor/memory"
for s in $SKILLS; do
  rsync -a --delete --exclude .git --exclude node_modules --exclude .DS_Store "$HOME/.claude/skills/$s/" "$ROOT/vendor/skills/$s/"
done
[ -f "$HOME/.agents/.skill-lock.json" ] && cp "$HOME/.agents/.skill-lock.json" "$ROOT/vendor/skills/skill-lock.json"
for m in $MEMORY_PUBLIC; do
  [ -f "$MEMDIR/$m.md" ] && cp "$MEMDIR/$m.md" "$ROOT/vendor/memory/"
done
: > "$ROOT/vendor/memory/MEMORY.md"
for m in $MEMORY_PUBLIC; do grep "($m.md)" "$MEMDIR/MEMORY.md" >> "$ROOT/vendor/memory/MEMORY.md" || true; done
cp "$HOME/.local/bin/clip" "$ROOT/tools/clip"

cd "$ROOT"
git add -A
if git diff --cached --quiet; then echo "Nothing changed."; exit 0; fi
git commit -q -m "${1:-Backup $(date '+%Y-%m-%d %H:%M')}"
git push -q origin main
echo "Pushed $(git rev-parse --short HEAD)."
# Files kept off the public repo on purpose are listed in .git/info/exclude (local only): say so on every backup.
HELD="$(grep -v "^#" .git/info/exclude 2>/dev/null | grep . || true)"
[ -z "$HELD" ] || printf "NOT backed up (held back, only on this machine):\n%s\n" "$HELD"
