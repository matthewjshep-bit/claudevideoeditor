#!/bin/zsh
# usage: build_short.sh <id> <segments a-b,c-d> <hook text>   (run inside projects/<slug>/, source.mp4 present)
# Face-aware vertical framing: a 4:5 window centred on the detected face, placed on a blurred fill, so captions
# (bottom) and the hook card (top) never touch the face.
set -e
S=~/.claude/skills/ffmpeg-skill/scripts; ID=$1; SEGS=$2; HOOK=$3; W=shorts/work; O=shorts/out; mkdir -p $W $O
PY=~/.local/share/video-ml/bin/python; SC=/Users/mattshepherd/ClaudeVideoEditor/scripts
python3 $S/cut.py source.mp4 --segments "$SEGS" --accurate --codec h264 --quality 17 -o $W/${ID}_cut.mp4 --overwrite --json-brief >/dev/null
python3 $S/silence.py $W/${ID}_cut.mp4 --threshold -35 --min-silence 0.5 --margin-lead 0.12 --margin-tail 0.25 --codec h264 --quality 17 -o $W/${ID}_tight.mp4 --overwrite --json-brief >/dev/null
$PY -I $SC/face_map.py $W/${ID}_tight.mp4 $W/${ID}_faces.json --fps 2 >/dev/null 2>&1
RECT=$(python3 - "$W/${ID}_faces.json" <<'PYEOF'
import json,sys
fm=json.load(open(sys.argv[1])); cx=[f['x']+f['w']/2 for o in fm for f in o['faces']]; cy=[f['y']+f['h']/2 for o in fm for f in o['faces']]
mx=sum(cx)/len(cx) if cx else 0.5; my=sum(cy)/len(cy) if cy else 0.45
W,H=1920,1080; w=1350; h=1080
x=int(max(0,min(W-w, mx*W-w/2))); print(f"{w}:{h}:{x}:0")
PYEOF
)
python3 $S/fit.py $W/${ID}_tight.mp4 --rect $RECT --codec h264 --quality 17 -o $W/${ID}_rect.mp4 --overwrite --json-brief >/dev/null
python3 $S/fit.py $W/${ID}_rect.mp4 --aspect 9:16 --fit blur --width 1080 --codec h264 --quality 17 -o $W/${ID}_v.mp4 --overwrite --json-brief >/dev/null
python3 $S/caption.py $W/${ID}_v.mp4 --transcribe --engine whisper.cpp --model ~/models/ggml-small.en.bin --write-srt $W/${ID}.srt --animate pop --karaoke --platform shorts --font Inter --bold --color ffffff --highlight-color c9a227 --outline-color 0f1c30 --max-lines 2 --codec h264 --quality 17 -o $W/${ID}_cap.mp4 --overwrite --json-brief >/dev/null
echo "rect $RECT"
