# Scene types in assets/reel-kit/compositions (variables: theme, lead, emphasis, accent, props as JSON)

| type | Centre visual | props | Use when the speaker is talking about |
|---|---|---|---|
| `aroll` | none: punch-in of the face, optional top text (`aroll-text.html`) | none | transitional statements, emotional lines, the opener or closer |
| `card` | a real thing in a 20 px card, -2 deg, slow push-in; `phone:true` for a reel in a phone frame | `src, caption, phone` | a document, screenshot, product, a video or reel |
| `listicle` | stacked rows with number circles; `active` row turns accent | `items[], active, numbered, stagger, activeAt` | "three things", steps, lists |
| `pipeline` | nodes joined by drawn connectors, last or `accent:true` node is the focus | `nodes[{label,kind:tile/user,accent}], direction, step` | systems, workflows, "you do X then Y", an exchange between two users |
| `graph` | big accent count-up number, label, line chart that draws | `number, prefix, suffix, label, values[], dur` | growth, results, statistics |
| `prompt` | AI prompt box typing on, send pill, optional response card | `prompt, model, response, typeDur` | a prompt, Claude, an AI tool, something they built with AI |
| `users` | 9x9 field of user glyphs rippling out; `redRatio` turns a share accent; `select` closes a circle on a group with a `buyer` pill | `cols, rows, redRatio, redAt, select{x,y,r,at}, buyer` | audiences, customers, people, how they react |
| `cta` | tilted lead-magnet card and a pulsing "Comment WORD" pill | `word, label, src` | the end of a video that has a call to action |

| `funnel` | narrowing stages; `isolate` fades the others and lifts the chosen stage | `labels[], active, isolate, isolateAt, stagger` | frameworks with stages, chapters (bring it back later with `isolate`) |
| `script` | a script box with window dots and a title, lines type on, keywords in accent | `title, lines[], highlight[], lineDur` | storytelling, hooks, scripts, writing |
| `selector` | option rows with radio circles; a cursor moves to the choice, which gets the accent | `options[], select, selectAt` | options, choices, "pick one" |
| `roadmap` | a vertical track that fills down past step cards; reached dots turn accent | `steps[], reached, dur` | journeys, story arcs, processes over time |
| `calendar` | a month grid (or `unit: months`); marked cells turn accent in sequence | `month, days, unit, mark[] or "all", stepDur` | consistency, schedules, deadlines |
| `calc` | a running sum: label and amount per row, each landing on its spoken number, `total` row in accent (one per scene) | `rows[{l,a,t,total}]` | deal math, offers, what something costs, before and after |

Planned next: `orbit` and `rings` (avatars around a centre),
`brain` (glowing centre with orbiting icons), `illustration` (bullseye, road, stairs), `profile` (a social profile
card with a counting follower number). Build any of these from the primitives in `_reel.css` and `_reel.js`
and register the name here.
