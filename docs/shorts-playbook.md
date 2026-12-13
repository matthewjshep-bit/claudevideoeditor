# Shorts playbook (from the 12 Dec 2026 audit)

Every new Short follows this. Source: public view counts for 39 Shorts on the business channel, plus a frame-by-frame
check of our own exports. Goal: engagement. Re-check after each audit, and change the rules here first;
`scripts/shorts_check.py` holds the measured limits.

**The formula: a face + one specific result or number + Claude or a real deal as the proof, in 22 to 40 seconds.**

## What the numbers say
| Pattern | Median views with | without | What we do |
|---|---|---|---|
| 45 s or shorter | 89 to 94 | 19 | Target 22 to 40 s. 45 s is the limit, enforced by the builders |
| Claude in the title | 145 | 32 | Claude doing something tangible (ads, a video, software), never Claude as philosophy |
| First person (I, my, me) | 103 | 34 | "I [did X] with Claude", "My [buyers, lender] [did Y] at $[Z]" |
| Number or dollar figure in the title | 103 | 39 | One real number in the title and on screen |
| Broad business frame | 96 to 115 | 4 to 14 (niche lessons) | Niche lessons stay in the long-form |

The best Short (1,159 views, 43 s): "I make 40 Facebook ads with one Claude prompt". One input, a countable output,
named tools, and a genuine reaction at the end.

How sure this is: small samples, not adjusted for age, and the patterns overlap (Claude titles are also first person).
Length is the strongest signal: the shorter Short won 39 of 50 match-ups inside the same batch. A headline card and
captions did not separate that winner from the rest of its batch, because all six had both. They are standard because
they are cheap and make the promise readable with the sound off.

## Choosing the moment (four filters, all must pass)
1. **One input, X output.** It can be said as "1 [prompt, call, list] → [number] [things]", or as a real deal with a
   dollar figure and a consequence. No such sentence, no Short.
2. **Proof we can show by second 10**: the ads, the software, the comps, the invoice line.
3. **Starts on the stack or the result.** If the first 5 seconds are setup, cut in later. If it makes no sense without
   the setup, drop it.
4. **Broad hook, deal as the example.** AI, marketing or business growth pulls people in; real estate is the proof
   inside. Pure land, strip-center or underwriting lessons are not Shorts. From those calls, take only the moment with
   a dollar figure.

A moment can be a 3 for the long-form and still fail here. Deliver the 2 to 5 that pass, not a quota.
Deal numbers sell, but the sensitivity sweep still applies: propose the number to Matt, use it only after he says yes.
Every number must be true and said or shown in the source. Never write a figure into a title to fill the pattern.

## Building it
- **Frame 1 = a face plus the headline, complete.** 4 to 8 words, the same promise as the title, held for 3 to 5 s.
  None of the 25 Shorts exported before this audit had its headline on frame 1: it always faded or popped in.
- Proof scene by second 10, sooner is better. One claim, one proof, one line of takeaway; cut everything else.
- Word-by-word captions on, active word in gold, never over the face.
- End on the payoff or a real reaction, ideally one that leads back into the opening line.

## Titles
- First-person result with a number, 70 characters or fewer. No hashtags (they go in the description).
- No metaphors or topic labels: "AI is just electricity" (23 views), "The Entrepreneurial Roller-Coaster, Explained" (21).
- A known name that is actually in the clip helps: "Hormozi" got 497 against about 81 for its neighbours.
- Don't repeat an idea: the remake of "Claude Code edited this video" got 42 against 625. A sequel needs a new result.

## Posting
- **One Short a day, same time each day. Never a batch.** In every batch one Short took 39 to 83% of the views.
- Offer 2 title options per Short when showing the plan; Matt picks.

## Long-form
The channel's top two videos are also Claude doing something tangible. Same title rule: the result first, then who it
is for. Guest and niche lessons belong here, where searchers find them.

## Next audit (19 Dec 2026, then monthly)
Views alone can't say why a Short stalled. From YouTube Studio, per Short: **Viewed vs. swiped away** (weak hook) and
**average percentage viewed** (weak middle). Update the table above and the limits in `shorts_check.py`.

## The check
`python3 scripts/shorts_check.py projects/<slug> --channel shep-hq --start YYYY-MM-DD` reads `exports/shorts.md`
(per Short: `## N. file.mp4`, `**Title:** ...`, a blank line, the description; `---` between Shorts) and the files in
`exports/shorts/`. It fails on length, title hashtags and missing files, warns on the rest, writes
`exports/first-frames.jpg` and prints a one-a-day schedule. Check title ideas early with `--title "..."`.
