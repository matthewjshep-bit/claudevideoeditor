# Sensitivity categories, with the regexes that caught them

| Category | Examples from episode 1 | Regex ideas |
|---|---|---|
| Counts and metrics | 270 pre-sold, 200 members, 25 at a time, 35 sign-ups, 3 a day, $50 ad spend | `\b\d{2,4} (paying )?members`, `members? a day`, `ad spend`, `spent like a` |
| Targets and capacity | 325/400 capacity, 400 by February 1st | `\b(325|400)\b`, `by February` |
| Strategy and money | investors, debt-only, 2 to 3 locations, Cleveland/Detroit/Pittsburgh, Switchyard | `investor`, `debt.only`, city names, competitor names |
| People matters | removed two members, partner quit his job | `bad eggs`, `business partner` |
| Private life | girlfriend and her mom, where they live | `girlfriend`, `her mom` |
| Third parties | Trevor, Carolyn, engagement photos, Cody's 10K MRR | names, `MRR`, `10,000` |
| Matt's own numbers | $336k, $530k, $60k, $11k, four deals, pay my bills | `\$?\d{2,3},?\d{3}`, `four deals`, `pay my bills` |
| On screen | CRM inbox with agent names, phone numbers, lockbox code, deal tables, tab titles with addresses | visual: cover the share, mask the chrome |
| Meta | "tell it not to mention the member counts", "I'll give you final cut" | `member counts`, `final cut` |

Verification: re-transcribe the delivered master and scan text lines only (timecodes contain digits that false-match).
Judge each hit in context: "assign the contract to an investor" is a method, "talked to investors" is strategy.
