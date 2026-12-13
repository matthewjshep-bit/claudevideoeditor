# plan.json for scripts/build_reel.py

```json
{
  "raw": "reel/<name>/raw.mp4",         "matted": "reel/<name>/matted.mov",   "fps": 30,  "accent": "#E5322D",
  "focus_x": 0.5,                         (fallback face centre if detection finds nothing)
  "auto_sfx": true,
  "captions": true, "caption_y": [1620, 1235],   (defaults; y on face scenes, y on animation scenes)
  "caption_fixes": {"Clod": "Claude"},           (optional, whole words)
  "waive": {"length": "why", "hook": "why"},     (optional; only with Matt's OK)
  "music": {"file": "assets/music/incompetech/Wallpaper.mp3", "volume": 0.08},   (optional)
  "sfx": [{"at": 12.4, "file": "riser.wav", "volume": 0.35}],
  "scenes": [
    {"type": "aroll",    "from": 0.0,  "to": 4.1,  "lead": "40 Facebook ads from", "emphasis": "one Claude prompt"},
    {"type": "pipeline", "from": 4.1, "to": 9.6, "theme": "dark", "lead": "Claude plugged into", "emphasis": "an image API",
     "props": {"direction": "horizontal", "nodes": [{"label": "Claude"}, {"label": "Runware", "accent": true}]}},
    {"type": "cta", "from": 33.0, "to": 37.5, "theme": "light", "lead": "Want the prompt?", "emphasis": "Comment ADS", "props": {"word": "ADS", "label": "The 40-ad prompt"}}
  ]
}
```
Rules: 45 s or less in total; scene 0 is `aroll`, 3 s or more, with the headline in lead/emphasis (drawn complete on
frame 1); a proof scene starts within 10 s. The builder stops otherwise. Times are seconds in `raw`; scenes contiguous and in order; cut on word boundaries; every animation scene
has lead and emphasis; props per `scene-types.md`. Output: `out/final.mp4` (Shorts spec, -14 LUFS), `out/preview.png`.
