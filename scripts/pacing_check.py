#!/usr/bin/env python3
"""Pacing check for a talking-head long-form, run on the plan before anything renders.

  python3 scripts/pacing_check.py edit/placement.json edit/shotmap.json [--punch edit/punch.json] [--duration S]

Counts what the viewer sees change: camera switches, punch-ins, graphics coming on, B-roll shots (a 'shots' list of
cuts inside one B-roll entry counts each cut). Targets come from the interview grammar in the episode-edit skill
(learnt from the 16 Dec 2026 episode, judged "a slideshow": 8% B-roll, 47% of runtime under panels on a static webcam,
holds up to 30 s):
  B-roll + full-frame inserts  >= 30% of runtime
  median time between changes  <= 5 s
  longest hold without change  <= 10 s
  panels over a plain webcam   <= 20% of runtime (put numbers over B-roll or as full-frame inserts instead)
FAIL lines must be fixed before rendering. Prints the 10 longest holds with their times so you know where to add.
"""
import json, sys, argparse

ap = argparse.ArgumentParser()
ap.add_argument('placement'); ap.add_argument('shotmap')
ap.add_argument('--punch'); ap.add_argument('--duration', type=float)
a = ap.parse_args()
pl = json.load(open(a.placement)); sm = json.load(open(a.shotmap))
runs = sm['runs']; dur = a.duration or max([r['end'] for r in runs] + [p['at'] + p['dur'] for p in pl])
punches = json.load(open(a.punch))['punches'] if a.punch else []

FULL = ('title', 'outro', 'stack', 'cover', 'insert', 'card')         # names (or prefixes) of full-frame graphics
is_br = lambda p: p['name'].startswith('br-')
is_full = lambda p: p['name'].startswith(FULL) or p.get('full')
is_label = lambda p: p['name'].startswith(('tag', 'ch', 'lt', 'fz', 'rz'))   # captions on footage, chapter, lower third, patches

ev = [r['start'] for r in runs[1:]]
for x in punches: ev += [x['start'], x['end']]
for p in pl:
    if p['name'].startswith(('tag', 'fz', 'rz')): continue
    ev.append(p['at'])
    if is_br(p) or is_full(p): ev.append(p['at'] + p['dur'])
    for s in p.get('shots', []): ev.append(p['at'] + s)           # cuts inside a B-roll montage, seconds from 'at'
ev = sorted(e for e in set(round(e, 2) for e in ev) if 0 < e < dur)
pts = [0.0] + ev + [dur]
holds = sorted(((b - a_, a_) for a_, b in zip(pts, pts[1:])), reverse=True)
gaps = sorted(h for h, _ in holds if h > 0.3)

cover = [(p['at'], p['at'] + p['dur']) for p in pl if is_br(p) or is_full(p)]
def covered(t): return any(s <= t < e for s, e in cover)
step = 0.25; grid = [i * step for i in range(int(dur / step))]
footage = sum(step for t in grid if covered(t)) / dur
panels = [(p['at'], p['at'] + p['dur']) for p in pl if not (is_br(p) or is_full(p) or is_label(p))]
panel_head = sum(step for t in grid if not covered(t) and any(s <= t < e for s, e in panels)) / dur
med = gaps[len(gaps) // 2] if gaps else dur

res = [('B-roll + full-frame share', footage * 100, '%', footage >= .30, '>= 30%'),
       ('median time between changes', med, 's', med <= 5, '<= 5 s'),
       ('longest hold', holds[0][0], 's', holds[0][0] <= 10, '<= 10 s'),
       ('panels over plain webcam', panel_head * 100, '%', panel_head <= .20, '<= 20%')]
for name, v, u, ok, tgt in res:
    print(f"  {'PASS' if ok else 'FAIL'} {name:30s} {v:6.1f} {u}   (target {tgt})")
print(f"  {len(ev)} changes in {dur/60:.1f} min ({len(ev)/(dur/60):.1f} per min)")
print('  longest holds:', ', '.join(f'{s:.0f}s+{h:.0f}' for h, s in holds[:10]))
sys.exit(0 if all(r[3] for r in res) else 1)
