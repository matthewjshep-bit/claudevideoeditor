"""Planning doc for a reel-style edit: splits a word-level transcript into ~2.5 s script blocks and suggests a scene
type per block from what is said. Output is a Markdown table Matt edits and approves, then edit_plan.py turns it into a plan.
usage: planning_doc.py words.json out.md [--start s] [--end s] [--block 2.5]
words.json: MakeMyClip transcript ({"words":[{text,startSec,endSec}]}) or a list of such words."""
import json, sys, argparse, re
ap=argparse.ArgumentParser(); ap.add_argument('words'); ap.add_argument('out'); ap.add_argument('--start',type=float,default=0); ap.add_argument('--end',type=float,default=1e9); ap.add_argument('--block',type=float,default=2.5)
a=ap.parse_args()
d=json.load(open(a.words)); w=d['words'] if isinstance(d,dict) else d
w=[x for x in w if x['startSec']>=a.start and x['endSec']<=a.end]
RULES=[ # (regex on the block text, scene type)
 (r'\b(document|contract|screenshot|pdf|offer|product|page)\b','object'),(r'\b(video|reel|short|clip|content|post)\b','phone'),
 (r'\b(creators?|examples?|lots of|many|all these)\b','orbit'),(r'\b(three|3|four|4|five|5|steps?|things|list)\b','listicle'),
 (r'\b(framework|stages?|chapters?|phases?)\b','funnel'),(r'\b(script|hook|story|writing|words)\b','script'),
 (r'\b(\d{2,}|percent|%|grew|growth|results?|revenue|followers|views|numbers?)\b','graph'),(r'\b(brand|account|profile|followers)\b','profile'),
 (r'\b(prompt|claude|chatgpt|ai|automation|agent)\b','prompt'),(r'\b(system|pipeline|workflow|funnel|then|outreach|send|flow)\b','pipeline'),
 (r'\b(options?|choose|pick|either|or)\b','selector'),(r'\b(people|customers?|audience|buyers?|agents?|members?|everyone)\b','users'),
 (r'\b(mind|think|psychology|attention|feel|brain)\b','brain'),(r'\b(network|reach|circle|relationship)\b','rings'),
 (r'\b(journey|road|path|over time|years?|months? later|eventually)\b','roadmap'),(r'\b(days?|weeks?|months?|daily|every day|consistent)\b','calendar'),
 (r'\b(aim|target|climb|hill|mountain|ladder)\b','illustration'),(r'\b(comment|dm|link in bio|subscribe)\b','cta')]
blocks=[]; cur=[]; t0=None
for x in w:
    if t0 is None: t0=x['startSec']
    cur.append(x)
    if x['endSec']-t0>=a.block and re.search(r'[.?!,]$',x['text']) or x['endSec']-t0>=a.block*1.6:
        blocks.append(cur); cur=[]; t0=None
if cur: blocks.append(cur)
lines=["# Planning doc","","Fill the empty columns. Scene types: aroll, object, phone, orbit, listicle, funnel, script, graph, profile, prompt, pipeline, selector, users, brain, rings, roadmap, calendar, illustration, cta.","Rule of thumb: about 28% aroll, the rest animation; one red focus object per scene; cinematic text is 6 to 7 words that paraphrase the line, emphasis phrase last.","","| # | From | To | Script | Suggested scene | Scene | Theme | Cinematic text (lead \\| emphasis) | Build (what appears, in what order) |","|---|---|---|---|---|---|---|---|---|"]
for i,b in enumerate(blocks,1):
    txt=' '.join(x['text'] for x in b).replace('|','/')
    sug=[t for rx,t in RULES if re.search(rx,txt,re.I)]
    sug=sug[0] if sug else 'aroll'
    lines.append(f"| {i} | {b[0]['startSec']:.2f} | {b[-1]['endSec']:.2f} | {txt} | {sug} |  |  |  |  |")
open(a.out,'w').write('\n'.join(lines)); print(len(blocks),'blocks ->',a.out)
