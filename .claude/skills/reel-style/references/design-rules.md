# Design rules (the five fundamentals, as implemented in assets/reel-kit)

1. **Layout, three zones, 1080x1920.** Text 130 to 500; visual 500 to 1180; captions 1200 to 1270;
   speaker 1260 to 1920 (cap at about 1290, face 1360 to 1750). With captions off: text 150 to 570, visual 560 to 1380. Side padding 80. `aroll` breaks the layout on purpose: full-frame face with optional top text
   over a gradient; consecutive `aroll` scenes alternate a 1.0 and 1.12 punch-in.
2. **Cinematic text.** One sans (Inter). 1 or 2 lead lines at weight 600 and 74 px, then the emphasis phrase at
   weight 800 and 82 px with a 9 px rounded accent underline that draws left to right. Centred, letter-spacing
   -0.02em, line-height 1.12. Words pop in with a 0.1 s stagger, rising 24 px and un-blurring,
   except the opening headline, which is complete on frame 1.
3. **Colour.** Dark: bg #161616, surface #232323, ink #F2F0EB. Light: bg #F4F2ED, surface #FFFFFF, ink #1A1A1A.
   Muted is ink at 50 to 55 percent. Accent #E5322D (the plan's `accent` can change it; the brand gold #c9a227
   is allowed when Matt wants Shep Flips colours). **One accent object per scene.**
4. **Backgrounds, only two.** Dark: 28 px dot texture plus a strong vignette. Light: fine grid (120 px) that
   fades out toward the middle. Switch per section of the story.
5. **Shapes.** Circle = people (avatars, users). Rounded rectangle, 20 px radius = everything else (cards, tiles,
   documents, UI). Pill = emphasis (buttons, tags, CTA). Strokes 2 px and low contrast; the focus object may add
   an accent stroke with a soft halo. Soft shadows only. No gradients on UI.

Motion vocabulary (`_reel.js`): `pop` (scale 0.6 to 1 with one overshoot, 0.35 s), `slideUp` (120 px, 0.45 s),
`draw` (stroke draws, 0.5 s), `cinematic` (word pops + underline), `settle` (every scene starts at 1.05 and lands
at 1 in 0.2 s so each cut feels like a snap). Stagger siblings 0.1 to 0.3 s. No spins, no 3D flips, no fades
longer than 0.25 s except to isolate. Nothing moves in the speaker zone but the speaker.
