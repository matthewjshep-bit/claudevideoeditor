# What high-performing faceless explainers do (measured 2026-12-11)

Question: our ep01 was judged "a narrated slide show". What do faceless explainers that actually perform do differently?
Method: first 5 minutes of four high-view housing/money explainers and one low performer on our exact topic, pulled at
360p for analysis only (deleted after; never used as footage). Hard cuts counted with ffmpeg scene detection
(threshold 0.30); one frame every 5 s sampled to see what is on screen.

| Video (channel, views) | Cuts / min | Median shot | What's on screen |
|---|---|---|---|
| Why American Houses Are So Flimsy (Wendover, 0.78M) | 10.8 | 3.1 s | ~70% real footage literally matching the words (foundations, framing, crews, aerials), ~30% clean navy blueprint graphics |
| How the US made affordable homes illegal (Vox, 2.0M) | 10.6 | 3.5 s | Screen captures as proof (Zillow, Google, headlines pinned to a map), tabletop footage, charts, short interview inserts |
| The Dark Truth About Airbnb (MagnatesMedia, 1.3M) | 16.0 | 2.7 s | Cinematic stock + archival under one heavy grade (black/red, smoke, grain), kinetic type over footage, chapter cards |
| Why Housing May Never Be Affordable Again (Economics Explained, 2.4M) | 2.0* | 9.5 s* | Stock and archival footage, drone aerials, simple data cards, chapter cards over footage (*dissolves and moving shots, which the cut counter misses) |
| How the Foreclosure Process Works (6.4k views) | 0.3 | 189 s | One static frame |
| **Our ep01 v1** | **1.9** | **31 s** | Motion-graphic slides on flat backgrounds, no footage |

Published benchmarks (vendor blogs, not YouTube data; directional only): average percentage viewed for 5 to 10 min
educational videos is about 30 to 55%; the biggest drop is in the first 30 to 60 s; a new visual every 3 to 8 s is the
common advice; Shorts average ~74% viewed (vidIQ).

## The house standard this produced (`.claude/skills/faceless-series`, "Cinematic grammar")
1. **Footage first.** 60 to 75% of runtime is real footage (licensed stock or generated shots). Graphics ride *over*
   footage (kinetic words, lower thirds, side panels) or are short inserts (map, document, chart) of 3 to 8 s.
   No flat-background slide longer than 8 s.
2. **A new shot every 2 to 4 s** (median ~3 s). Cut on the word that names the thing.
3. **Literal matching.** Every shot shows what is being said: "change the locks" = a hand turning a key in a lock.
4. **Proof objects.** Statute text from leg.wa.gov, document close-ups (always marked "sample"), maps of Washington /
   King County, real public headlines with the outlet visible, charts with a source line.
5. **One look.** Single grade on all footage (cool navy shadows, warm highlights, slightly lowered saturation), soft
   vignette, light film grain, slow push-in or drift on every shot.
6. **Sound like a film.** Music bed that changes per chapter with hits on chapter cards, risers into reveals, whooshes
   on cuts, room tone under footage. Voice always on top.
7. **Structure for retention.** 0 to 15 s cold open (the emotional situation in footage + the promise), title at
   ~15 to 20 s, chapter card every 45 to 75 s, an open loop ("the most expensive mistake is last").

## Sources
- Benchmark videos: youtube.com/watch?v=VuliaG_-uao, 0Flsg_mzG-M, CTra8NnPD1I, nUFZ1_fC3Kw, RX93IZxK3Ns (analysed, not reused)
- vidIQ retention: https://vidiq.com/blog/post/increase-audience-retention-youtube/
- TubeLab retention guide: https://tubelab.net/blog/youtube-audience-retention
- Fluxnote faceless retention: https://fluxnote.io/guides/faceless-channel-retention-strategies-2026
- Framesail high-retention faceless: https://framesail.com/blog/high-retention-faceless-youtube-videos
- Versely documentary workflow: https://www.versely.studio/blog/faceless-documentary-channel-ai-workflow-2026
