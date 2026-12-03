# Resources worth adopting next (sweep of 2026-12-01)

Editing and clipping skills
- aiwithremy/podcast-clipping: Claude skill that builds each short around one point with a hook and an ending, from a long interview. Compare its clip-selection prompt with ours. https://github.com/aiwithremy/podcast-clipping
- RealAdii clipper-skill: local Whisper, Claude picks moments, ffmpeg cuts on word boundaries, QA per cut. Same shape as our shorts pipeline. https://www.claudepluginhub.com/plugins/realadii-clipper
- enderahmetyurt/podcast-studio: transcripts, show notes, final mix, captioned vertical clips, post copy. Show-notes generation is the piece we lack. https://github.com/enderahmetyurt/podcast-studio
- mariafffernanda/podcast-editing: full pipeline including per-guest social clips and a private guest gallery (a guest-approval flow would fit Michael's "give me final cut"). https://github.com/mariafffernanda/podcast-editing
- luoyuweidu1/podcastcut-skills: transcription, content edit, rough and fine cut, polish, as separate skills. https://github.com/luoyuweidu1/podcastcut-skills
- ur-grue interview-transcript-editor: pull-quote extraction and broadcast-ready transcript modes, useful for descriptions. https://www.skillsdirectory.com/skills/ur-grue-interview-transcript-editor

Face-aware placement (what we built scripts/face_map.py from)
- kajisho5/subtitle-skill PR 29: captions placed top or bottom per cue from face boxes, burned via ffmpeg-skill. Adopt for burned captions on shorts. https://github.com/kajisho5/subtitle-skill/pull/29
- Obediko/VideoCraft PR 30: YuNet face tracks per asset, caption below the face when there is room. https://github.com/Obediko/VideoCraft/pull/30
- ivanadp-19/reel-agent PR 64: one caption position per take, checked on rendered pixels. https://github.com/ivanadp-19/reel-agent/pull/64

Speaker-aware cutting for Zoom recordings
- jain-eshan/cutroom: single-camera recordings, works out who is talking and reframes on them. Try on a Zoom gallery recording. https://github.com/jain-eshan/cutroom
- chaotictoejam/darkroom: Claude-generated EDL from Whisper speaker assignments, browser review, ffmpeg render. https://github.com/chaotictoejam/darkroom
- nmbrthirteen/podcli: podcast clipper with face tracking and multicam mode (AGPL). https://github.com/nmbrthirteen/podcli
- iamfatness/CoreVideo: OBS plugin that records each Zoom participant as an isolated source with ISO audio. Recording this way next time gives clean per-speaker tracks and makes reframing trivial. https://github.com/iamfatness/CoreVideo

Music and B-roll sources (free, commercial use)
- Kevin MacLeod / incompetech: CC BY 4.0, credit line in description. In use.
- Pixabay Music: CC0-style licence, no attribution; download by hand (no official API). https://pixabay.com/music/
- YouTube Audio Library: free for YouTube; needs a signed-in download, so Matt pulls tracks into assets/music/.
- Pexels API: free key, 200 requests/hour; `pexel-downloader` (PyPI) is a CLI for photos and videos. Attribution link requested. https://pypi.org/project/pexel-downloader/ and https://www.pexels.com/api/
- Avoid: MusicGen weights (CC BY-NC), YouTube rips via yt-dlp.

Thumbnails
- danielgatis/rembg: background removal for face cutouts (pip). Pair with our thumb compositions for the cut-out-face look. https://github.com/danielgatis/rembg
- REMvisual/podcast-thumbnail-extractor: picks frames and faces for thumbnails, optional rembg cutout. https://github.com/remvisual/podcast-thumbnail-extractor
- amajorai/backstage: desktop thumbnail editor with background removal (open-source build model is non-commercial). https://github.com/amajorai/backstage

Adopted 2026-12-03 (see picture-and-sound.md): shot map, punch-ins, colour match, multicam for gallery
recordings, voice chain, filler planner, Pexels fetcher, recording setup guide. Still worth trying:
- WyattBlue/auto-editor: cuts on loudness or motion and exports Premiere/Resolve timelines; a hand-edit fallback.
  https://github.com/wyattblue/auto-editor
- Rikorose/DeepFilterNet (or the deepfilternet-rs wheel): better denoiser than afftdn for noisy rooms; install is
  Matt's step. https://github.com/rikorose/deepfilternet

Next improvements, in order of payoff
1. Face-aware caption placement on shorts (subtitle-skill approach) so captions dodge chins on tight crops.
2. Record Zoom with isolated tracks (CoreVideo) or ask guests for a local recording: cleaner audio, per-speaker cuts.
3. Show-notes and pull-quote generation from the transcript for descriptions and posts.
4. rembg face cutouts in thumbnails.
5. A guest-review link (publish a private review page) before anything goes live.
