---
name: episode-edit
description: Turn a raw long-form conversation recording (Zoom call, interview, podcast) into a value-first YouTube cut plus vertical shorts. Use whenever a recording lands in raw/ and Matt wants it edited, cut down, de-fluffed, made safe for publishing, or turned into shorts. Encodes the house standard - value scoring, chronological order, confidentiality sweep, face-safe graphics, audible music bed, verified delivery.
---

# Episode edit: the house standard

Input: one recording in `raw/`. Output: a value-first cut at 35 to 45 percent of the source runtime (a 40-minute call
becomes 14 to 18 minutes), 2 to 5 shorts that pass `docs/shorts-playbook.md`, thumbnails, description. Everything is verified by measurement, not by eye.
Source toolchain and folder layout: the project `CLAUDE.md`. Scripts live in `scripts/`. Run `source scripts/env.sh` first.

## The scale: what stays and what goes

Score every passage of the transcript 0 to 3 and keep only 3s, in the order they were spoken.

| Score | Meaning | Examples |
|---|---|---|
| 3 | Actionable value: a method, a number the viewer can use, a decision rule, a lesson with the reasoning | "40 ads from one prompt, here is the pipeline", "new, better or more", the transition curve |
| 2 | Useful context a 3 depends on | the two sentences that set up a story whose payoff is a 3 |
| 1 | Colour: fun, human, but teaches nothing | the MacBook, the laptop lease, "that's so sick" |
| 0 | Fluff or sensitive | catch-up chat, scheduling, crosstalk, anything in the sensitivity list |

Rules of the cut:
- Chronological. Never reorder passages. The one exception is the **cold open**: a 8 to 15 s teaser, the single
  strongest line of the episode (a surprising number, a strong claim, a story payoff), played before the title card.
  It is a copy: the line still plays in its place later. It must make sense with no context and must not be sensitive.
- Each kept passage starts on the first word of a sentence and ends on the last word of one. Word boundaries come
  from the word-level transcript, never from guessed timecodes. Pad 0.15 s before, 0.2 s after.
- A kept passage shorter than 8 seconds is suspicious. Either extend it to the whole thought or drop it.
- The opener after the title must be a 3. If the first minute of the source is a 0 or 1, the video starts later.
- Length is a result, not a target: when the 3s add up to 9 minutes, the video is 9 minutes.
- Show Matt the scored list (passage, score, one-line reason) before cutting. He decides edge cases.

## Sensitivity sweep (do this before scoring)

Remove, without being asked, anything that is non-public about a participant's business or life:

1. Numbers of the guest's business: members, customers, revenue, pricing targets, ad spend, conversion rates,
   capacity, growth goals, dates for targets. (Public list prices are a judgment call: flag them.)
2. Strategy: expansion plans, locations, competitors by name in a strategic context, investor or funding talks,
   partner or employee matters, hiring and firing, customer disputes.
3. Matt's own deal numbers and counts (purchase, ARV, rehab, spread, deals closed, income), unless he says keep. Real deal
   figures make the best non-AI Shorts, so list the strongest ones in the plan and ask; never use one unasked.
4. Third parties: named friends, family, clients, agents, their events, photos, messages, phone numbers, addresses.
5. Health, relationships, family, where someone lives, money troubles.
6. Anything on a shared screen: CRM contacts, inboxes, tables with names or addresses, lockbox codes, browser tab
   titles and URLs (tabs leak addresses even when the page is safe). Cover the whole shared-screen area with a
   graphic card unless a window is verified safe frame by frame; mask the browser chrome in safe windows.
7. The guest's explicit requests on the recording ("don't mention the member counts") are binding.
8. Meta talk about the recording and the edit.

Write the removed items into `edit/banned_terms.txt` as regexes (see `references/banned_terms_example.txt`). After
the master is rendered, `scripts/verify_transcript.py master.mp4 edit/banned_terms.txt out.srt` re-transcribes the
finished file and must come back with zero real hits. Scan text lines only, not timecodes.

## Procedure

1. **Ingest.** `probe.py` the file. Contact sheet with `look.py --tiles 4x4`. Check which Zoom layout it is:
   active speaker (one face full frame, Zoom switches), gallery (everyone tiled), or separate files per person
   (see `docs/recording-setup.md`). A folder with per-participant audio or a gallery file unlocks step 6b.
2. **Shot map** of the source: `scripts/shot_map.py raw.mp4 edit/shotmap_src.json --sheet edit/people.png`
   (run with `~/.local/share/video-ml/bin/python`, about 30 s per hour). Look at `people.png`, write real names into
   the JSON `names` map, and note anyone unexpected (the 13 Nov call had a third person, Daniel Shepherd, on a phone).
   It also gives camera/share seconds and Zoom's flicker switches.
3. **Transcribe** with the small English model and the disfluency prompt, so fillers and repeats survive (whisper
   drops them otherwise): `MAKEMYCLIP_WHISPER_MODEL=~/models/ggml-small.en.bin clip timeline transcribe <clipId>` for
   the cut, and for tightening `whisper-cli -m ~/models/ggml-small.en.bin -f audio16k.wav -ml 1 -sow -oj -of words
   --prompt "Umm, uh, so, like, you know, I mean, we, we did the, uh, the deal."` (prompt kept in `scripts/words.py`).
   Do not run `transcribe --sentences` afterwards without the same model: word indices change.
4. **Screen-share map.** The shot map lists share stretches; tile one frame every 10 s across each, one per second
   at the boundaries. Record safe windows to the half-second. Default is "cover everything".
5. **Plan, then wait for Matt.** Into `edit/cut-plan.md`, in this order:
   a. Sensitivity sweep (below the scale), b. value scoring, c. the **cold open** pick (one line, with a backup),
   d. tightening: `scripts/tighten_plan.py words.json edit/tighten.json --md edit/tighten.md` proposes fillers,
   repeats and restarts inside kept passages (add `--aggressive` for "you know", "I mean"); list the count and
   seconds saved, e. flickers inside kept passages (from the shot map) and the fix for each: drop the interjection
   if it is a backchannel ("yeah", "right"); a cut to a nodding listener while the speaker keeps talking is a
   reaction shot and stays; under 1 s, cover it with the next graphic or B-roll. f. Anything the guest asked for on
   the recording ("send it to me first") goes at the top of the plan as a binding condition. g. **Shorts candidates**:
   every moment that passes the four filters in `docs/shorts-playbook.md`, with its "1 input → X output" line, 2 titles, the
   length and the proof to show.
   During a screen share, Zoom's speaker thumbnail (about 480x270 at the right edge) is clean enough to use as a
   picture-in-picture inside the cover cards: crop it with `scripts/shot_map.py`'s face box of the share samples.
6. **Cut.** Word indices to times; subtract the approved tightening ranges as extra gaps. The body is cut alone
   so `timemap.py` stays valid (it assumes forward order). `cut.py --segments --accurate`, then `silence.py --timemap`
   (threshold -35, min-silence 0.7, margins 0.15/0.3). Map times with `scripts/timemap.py`.
   6b. **Multicam (only with a gallery recording).** `scripts/multicam.py gallery.mp4 edit/mc --audio Name=track.m4a
   ... --names A,B --render` before cutting: talker on screen after 1.2 s of speech, 3.5 s minimum shot, wide for
   cross-talk, a wide reaction after 25 s on one person. Without per-person audio it uses mouth motion: check the
   shot list. Then cut `edit/mc/multicam.mp4` instead of the raw file.
7. **Voice.** `scripts/voice_enhance.py cut.mp4 cut_voice.mp4` (light by default; `--strength normal` for a noisy
   room; DeepFilterNet is used automatically if `deep-filter` is installed). Report noise floor and loudness range
   before and after. With per-person tracks, run it per track before mixing.
8. **Picture pass.** `shot_map.py cut_voice.mp4 edit/shotmap.json`, copy the names over, then
   `punch_plan.py edit/shotmap.json cut_words.json edit/punch.json --md edit/punch.md` (punch-ins on sentences with
   numbers or signal phrases at 1.35x, a 1.2x punch whenever a shot has held 20 s, never on shares or flickers).
   Punches need the cut, so this is the second stop: show Matt the punch list plus stills. Then `picture_pass.py cut_voice.mp4 edit/shotmap.json pic.mp4
   --punch edit/punch.json`: per-person colour match (faces moved halfway to the group's skin tone and brightness),
   a 1.06x base crop that removes Zoom's name labels, punches as hard cuts, blurred fill behind phone feeds.
   One encode, audio copied. Check frames: every person, every punch (headroom, no half labels), a phone shot.
9. **Face map** on `pic.mp4` (never on the pre-punch cut: punches move faces). `scripts/face_map.py pic.mp4
   edit/facemap.json`. Every graphic gets a `rect`; `scripts/overlay_check.py` must report zero face overlap for
   every panel, callout, lower third and chapter card. Fix by choosing the free side, narrowing, or moving.
10. **Graphics and B-roll** (HyperFrames, brand from `assets/brand/`): title, lower thirds on first appearance
    (they replace the Zoom labels the picture pass removed, so every person gets one), a chapter card per kept topic,
    explainer panels where the speaker lists steps, cover cards over unsafe screen shares, an outro. B-roll:
    `scripts/pexels_fetch.py "<query>" --n 3` or `--shotlist edit/broll_shots.json`; it logs each clip in
    `assets/broll/SOURCES.md`. Prefer places, objects and hands over identifiable people.
    **Interview grammar (required).** Matt judged the 16 Dec 2026 episode "more like a slideshow": 8% B-roll, ledger
    panels sitting on a static webcam for 47% of the runtime, holds up to 24 s. The WA Home Answers series
    (`.claude/skills/faceless-series`, "Cinematic grammar"; `docs/research-retention-benchmarks.md`) is the model:
    - **B-roll first.** 30 to 40% of the runtime is footage with the speaker as voice-over. Lay it in runs of 2 to 4
      shots, 2 to 4 s each, cut on the word that names the thing, literally matching what is said (a "$30 lead" = a
      phone lighting up with a notification, not a generic office). Every story, process and number goes over footage.
      Come back to the face for opinions, reactions, jokes and the payoff line.
    - **Graphics ride on footage.** Numbers and steps go in a panel over B-roll (scrim on the panel side) or a
      full-frame insert of 3 to 8 s. Panels over a plain webcam: 20% of runtime at most.
    - **No hold over 10 s.** When a face is on screen for longer, alternate punch-in / punch-out. Keep punches under
      panels (the face map runs after punches anyway); never drop punches just because a graphic is there.
    - **One look on footage:** the `GRADE` filter from `scripts/build_faceless.py` (navy shadows, warm highlights,
      vignette, grain) on every B-roll shot, a slow push-in or drift on each, a whip blur plus whoosh on a run's first cut.
    - **Sound:** whoosh into each B-roll run, a hit on chapter cards, a music change per chapter or two.
    - **Cold open in footage:** the cold-open line plays over B-roll that shows it, then the face for the payoff.
    - **Cast every shot by eye, never the first hit.** Write `edit/broll_plan.json` in the faceless plan shape
      (`scenes[].shots[{q, at}]`, one scene per run, queries as `|` tag variants) and use `scripts/broll_cast.py
      sheets` / `pick` (Pixabay). Log every clip in `assets/broll/SOURCES.md`, no repeats in an episode; hands,
      places and objects for money-trouble lines. Pixabay file names often lie (a "call-center" clip was climbers):
      look at the frames.
    - **Check before rendering:** `scripts/pacing_check.py edit/placement.json edit/shotmap.json --punch
      edit/punch.json` must PASS (B-roll + full-frame >= 30%, median change <= 5 s, longest hold <= 10 s, panels on
      webcam <= 20%). Then render the first ~90 s as a preview and get Matt's OK before the full composite.
11. **Composite** in one pass: `scripts/composite.py pic.mp4 placement.json renders master.mp4 --bed <tracks...>
    --bed-db -2 --duck-db 6`, then chrome masks in a second pass if a safe screen window exists.
12. **Music** is a continuous bed, not an intro sting. Licensed tracks only (`assets/music/LICENSES.md`); YouTube
    Audio Library tracks (no attribution, YouTube only) are the first choice for the long-form once Matt has pulled
    some into `assets/music/youtube-audio-library/`. Measure after the render: bed 9 to 12 dB under speech (about -26
    to -28 LUFS against -16 LUFS dialogue). Below -32 LUFS it is inaudible: raise `--bed-db`.
13. **Cold open and deliver.** Cut the cold-open line on its own (`cut.py --segments a-b --accurate`), give it the
    same voice and picture pass, then `join.py cold.mp4 master.mp4 --transition fadeblack --duration 0.4 -o joined.mp4`: the title
    card starts the body as before. Chapter times in the description shift by the cold open's length. Then `loudness.py -I -14 --tp -1`, `check.py --platform youtube` must pass, `verify_transcript.py` must be
    clean, review frames at every graphic and punch with `look.py --at`, copy to `exports/youtube/` with a
    description (chapters from the placement times, music and B-roll credit lines).
14. **Shorts.** `docs/shorts-playbook.md` decides which moments, titles, length (22 to 40 s, 45 at most) and opening.
    Default style is `reel-style`: invoke that skill for each short. The plain captioned cut is the fallback:
    `scripts/build_short.sh` then `scripts/finish_short.sh`. Write `exports/shorts.md`, run `scripts/shorts_check.py --start`,
    and hand over a one-a-day schedule, never a batch.
    Shorts are cut from the voice-enhanced, colour-matched `pic.mp4` timeline (without the long-form punches).
15. **Title and thumbnail.** Title: the concrete result first, in first person with a number when there is one, no
    metaphors. Thumbnail: Three variants from the thumb compositions: a smiling, eyes-open frame per speaker, 2 to 4 words
    of headline, no brand logo unless asked.
16. **Memory.** Note anything non-obvious about the guest, the recording, or Matt's decisions in the auto-memory.

## Non-negotiables

- Text never covers a face. Measured with the face map, not assumed.
- Music is present and audible for the whole video, and never over the voice.
- Nothing from the sensitivity list survives: verified by re-transcription.
- Chronological order (plus one cold-open copy), value only, boundaries on sentence edges, CRF 17 to 18 per pass.
- No Zoom name labels, black phone bars or uncorrected camera mismatch in the delivered master.
- B-roll for 30 to 40% of the runtime, nothing on screen unchanged for more than 10 s: `scripts/pacing_check.py` passes.
- Shell gotchas: zsh does not word-split `$var`; pass lists through Python or `${=var}`. Never `set -- $M`.

References: `references/picture-and-sound.md` (the new stage: what each script decides and how to tune it),
`references/value-rubric.md` (worked scoring from the first episode), `references/sensitivity.md`
(the categories with examples), `references/resources.md` (repos and tools worth adopting next).
