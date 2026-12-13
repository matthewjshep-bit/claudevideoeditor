#!/bin/zsh
# usage: finish_short.sh <id> <hook>  : re-burn captions from the corrected SRT, add the hook (on screen from frame 1 to 5 s), loudness, export, check
set -e
S=~/.claude/skills/ffmpeg-skill/scripts; ID=$1; HOOK=$2; W=shorts/work; O=shorts/out
# 45 s limit for every Short (docs/shorts-playbook.md); ALLOW_LONG="why" skips it
[ -n "$ALLOW_LONG" ] || python3 -c "import sys; sys.path.insert(0,'/Users/mattshepherd/ClaudeVideoEditor/scripts'); from shorts_check import *; sys.exit(length_problem(duration('$W/${ID}_v.mp4')))"
python3 /Users/mattshepherd/ClaudeVideoEditor/scripts/fix_srt.py $W/${ID}.srt >/dev/null
python3 $S/caption.py $W/${ID}_v.mp4 --srt $W/${ID}.srt --animate pop --karaoke --platform shorts --font Inter --bold --color ffffff --highlight-color c9a227 --outline-color 0f1c30 --max-lines 2 --codec h264 --quality 17 -o $W/${ID}_cap.mp4 --overwrite --json-brief >/dev/null
python3 $S/overlay.py $W/${ID}_cap.mp4 --text "$HOOK" --position top --platform shorts --start 0 --end 5 --fade 0 --font Inter --font-size 60 --font-color ffffff --box --box-color 16294a@0.92 --codec h264 --quality 17 -o $W/${ID}_hook.mp4 --overwrite --json-brief >/dev/null
python3 $S/loudness.py $W/${ID}_hook.mp4 -I -14 --tp -1 -o $W/${ID}_loud.mp4 --overwrite --json-brief >/dev/null
python3 $S/export.py $W/${ID}_loud.mp4 --preset shorts -o $O/${ID}.mp4 --overwrite --json-brief >/dev/null
python3 $S/check.py $O/${ID}.mp4 --platform shorts 2>&1 | grep -E 'FAIL|checks'
python3 $S/probe.py $O/${ID}.mp4 --compact
