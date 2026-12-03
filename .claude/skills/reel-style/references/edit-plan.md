# plan.json for scripts/build_reel.py

```json
{
  "raw": "reel/<name>/raw.mp4",         "matted": "reel/<name>/matted.mov",   "fps": 30,  "accent": "#E5322D",
  "focus_x": 0.5,                         (fallback face centre if detection finds nothing)
  "auto_sfx": true,
  "music": {"file": "assets/music/incompetech/Wallpaper.mp3", "volume": 0.08},   (optional)
  "sfx": [{"at": 12.4, "file": "riser.wav", "volume": 0.35}],
  "scenes": [
    {"type": "aroll",    "from": 0.0,  "to": 8.29,  "lead": "The ad tool with", "emphasis": "the worst name"},
    {"type": "pipeline", "from": 8.29, "to": 15.39, "theme": "dark", "lead": "Claude plugged into", "emphasis": "an image API",
     "props": {"direction": "horizontal", "nodes": [{"label": "Claude"}, {"label": "Runware", "accent": true}]}},
    {"type": "cta", "from": 41.0, "to": 45.8, "theme": "light", "lead": "Want the prompt?", "emphasis": "Comment ADS", "props": {"word": "ADS", "label": "The 40-ad prompt"}}
  ]
}
```
Rules: times are seconds in `raw`; scenes contiguous and in order; cut on word boundaries; every animation scene
has lead and emphasis; props per `scene-types.md`. Output: `out/final.mp4` (Shorts spec, -14 LUFS), `out/preview.png`.
