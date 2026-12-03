"""Filler and stumble finder: proposes word ranges to remove inside kept passages, for approval.
usage: tighten_plan.py words.json out.json [--md out.md] [--aggressive]

Flags (removal is proposed, never applied here; feed approved ranges to the cut as gaps):
  filler   um, uh, erm, hmm, ah                                        always proposed
  repeat   the same word twice in a row ("your, your", "the the")      first copy proposed
  restart  1 to 3 words then the same opening again ("what can you, how much can you")  first attempt proposed
  phrase   "you know", "I mean", "kind of", "sort of", sentence-initial "like" / "so"   only with --aggressive
Each item carries the cut times: from the end of the previous word to the start of the next one, padded so
the edit lands in the gap, with the gap kept natural (min 0.08 s of air left). Items shorter than 0.12 s are skipped.
"""
import sys, json, argparse, os
sys.path.insert(0, os.path.dirname(__file__))
from words import load, norm
ap = argparse.ArgumentParser(); ap.add_argument('words'); ap.add_argument('out'); ap.add_argument('--md'); ap.add_argument('--aggressive', action='store_true')
a = ap.parse_args()
W = load(a.words); N = [norm(x['w']) for x in W]
FILL = {'um', 'uh', 'erm', 'hmm', 'ah', 'umm', 'uhh', 'mm'}
items = []
def add(i0, i1, kind):
    s = W[i0 - 1]['e'] + 0.04 if i0 > 0 else W[i0]['s']
    e = W[i1 + 1]['s'] - 0.04 if i1 + 1 < len(W) else W[i1]['e']
    if e - s < 0.12: return
    items.append(dict(kind=kind, i0=i0, i1=i1, start=round(s, 3), end=round(e, 3),
                      text=' '.join(W[j]['w'] for j in range(i0, i1 + 1)),
                      context=' '.join(W[j]['w'] for j in range(max(0, i0 - 5), min(len(W), i1 + 6)))))
i = 0
while i < len(W):
    if N[i] in FILL: add(i, i, 'filler'); i += 1; continue
    if i + 1 < len(W) and N[i] and N[i] == N[i + 1] and N[i] not in {'that', 'had', 'very', 'no', 'yeah', 'bye'}:
        add(i, i, 'repeat'); i += 1; continue
    done = False
    for L in (3, 2):   # restart: words i..i+L-1 end on a comma, then a fresh clause sharing the last word
        if i + 2 * L <= len(W) and W[i + L - 1]['w'].endswith(',') and N[i + L - 1] in N[i + L:i + 2 * L + 1] and N[i] in {'what', 'how', 'i', 'we', 'you', 'it', 'the', 'and', 'so', 'if', 'they'} \
                and not any(W[j]['w'][-1] in '.?!' for j in range(i, min(len(W), i + 2 * L + 1))):
            add(i, i + L - 1, 'restart'); i += L; done = True; break
    if done: continue
    if a.aggressive:
        two = N[i] + ' ' + (N[i + 1] if i + 1 < len(W) else '')
        if two in ('you know', 'i mean', 'kind of', 'sort of'): add(i, i + 1, 'phrase'); i += 2; continue
        if N[i] in ('like', 'so') and (i == 0 or W[i - 1]['w'][-1] in '.?!,') and W[i]['w'].endswith(','): add(i, i, 'phrase')
    i += 1
json.dump(dict(items=items, seconds=round(sum(x['end'] - x['start'] for x in items), 2)), open(a.out, 'w'), indent=1)
if a.md:
    with open(a.md, 'w') as f:
        f.write('| # | kind | at | removes | context |\n|---|---|---|---|---|\n')
        for k, x in enumerate(items): f.write(f"| {k} | {x['kind']} | {x['start']:.2f} | {x['text']} | {x['context']} |\n")
from collections import Counter
print(f"{len(items)} items, {sum(x['end'] - x['start'] for x in items):.1f} s: " + ', '.join(f'{k} {v}' for k, v in Counter(x['kind'] for x in items).items()))
