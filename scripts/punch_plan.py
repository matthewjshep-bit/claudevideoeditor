"""Punch-in plan for a talking-head cut: when to cut in tighter, how far, and where, for approval.
usage: punch_plan.py shotmap.json words.json out.json [--md out.md] [--stale 20] [--gap 8]

Both inputs are in the timeline of the video being punched (run shot_map.py and transcribe on the cut).
Rules (the retention grammar for long-form talking heads):
  * Punch on a whole sentence, cut in at its first word and out after its last: hard cuts, no animated zoom.
  * Emphasis sentences get 1.35x: a number, money, a percentage, or a signal phrase ("the key", "the
    biggest", "most important", "mistake", "the secret", "here's", "never", "always", "number one").
  * Stale rule: if the picture has not changed for --stale seconds (same person, no punch, no graphic),
    the best sentence 12 to 20 s into that stretch gets a 1.2x punch so no shot runs past about 20 s.
  * Never on a share, a flicker, or across a switch; 2.5 to 12 s long; at least --gap s between punches.
  * Framing: the median face box over the sentence; eyes on the upper third; the crop stays inside the frame.
Graphics placed later still go through face_map/overlay_check on the punched video.
"""
import sys, json, argparse, os, re
import numpy as np
sys.path.insert(0, os.path.dirname(__file__))
from words import load, sentences
ap = argparse.ArgumentParser(); ap.add_argument('shots'); ap.add_argument('words'); ap.add_argument('out')
ap.add_argument('--md'); ap.add_argument('--stale', type=float, default=20); ap.add_argument('--gap', type=float, default=8)
ap.add_argument('--strong', type=float, default=1.35); ap.add_argument('--soft', type=float, default=1.2)
a = ap.parse_args()
SM = json.load(open(a.shots)); W = load(a.words); S = sentences(W)
runs = [r for r in SM['runs'] if r['layout'] == 'cam' and not r['flicker']]
NUM = re.compile(r"(\d|\$|%|percent|hundred|thousand|million|billion|\b(one|two|three|four|five|six|seven|eight|nine|ten|twenty|fifty)\b)", re.I)
SIG = re.compile(r"\b(the key|biggest|most important|mistake|secret|here's|never|always|number one|the trick|the rule|lesson|game.?changer|the reason)\b", re.I)
def run_of(s):
    for r in runs:
        if r['start'] <= s['s'] - 0.1 and s['e'] + 0.1 <= r['end']: return r
def face_box(s, e):
    """Median face plus the extremes it reaches during the sentence (people lean in and sway)."""
    fs = [x['face'] for x in SM['samples'] if s - 0.5 <= x['t'] <= e + 0.5 and x['layout'] == 'cam' and x['face']]
    if not fs: return None
    A = np.array(fs); med = np.median(A, axis=0)
    return dict(med=med, top=float(A[:, 1].min()), left=float(A[:, 0].min()), right=float((A[:, 0] + A[:, 2]).max()),
                h=float(A[:, 3].max()))
def frame(fb, z):
    """Crop origin for zoom z that keeps the whole head in frame for the entire sentence.
    Returns (x0, y0, z); z is lowered when the movement does not fit."""
    x, y, w, h = fb['med']
    span = fb['right'] - fb['left'] + 0.08
    z = min(z, max(1.0, 1 / span))                      # sways too wide for this zoom: zoom less
    cw = ch = 1 / z
    cx = (fb['left'] + fb['right']) / 2
    x0 = min(max(cx - cw / 2, 0), 1 - cw)
    eye = y + h * 0.4
    y0 = min(eye - ch * 0.38, fb['top'] - fb['h'] * 0.35)  # headroom above the highest the head gets (cap, hair)
    y0 = min(max(y0, 0), 1 - ch - 0.06 / z)              # keep the Zoom name strip (bottom 6 percent) out of frame
    return round(x0, 4), round(y0, 4), round(z, 3)
def clauses(s):
    """A sentence over 12 s is split at commas into clauses of at least 2.5 s, so run-ons still punch."""
    if s['e'] - s['s'] <= 12: return [s]
    out, i0 = [], s['i0']
    for j in range(s['i0'], s['i1'] + 1):
        if (W[j]['w'].endswith(',') or j == s['i1']) and W[j]['e'] - W[i0]['s'] >= 2.5:
            out.append(dict(i0=i0, i1=j, s=W[i0]['s'], e=W[j]['e'], text=' '.join(W[k]['w'] for k in range(i0, j + 1)))); i0 = j + 1
    return out
cands = []
for s0 in S:
    for s in clauses(s0):
        if not (2.5 <= s['e'] - s['s'] <= 12): continue
        r = run_of(s)
        if not r: continue
        cands.append(dict(s, run=r, strong=bool(NUM.search(s['text']) or SIG.search(s['text']))))
chosen = []
def ok(c): return all(c['s'] >= p['e'] + a.gap or c['e'] <= p['s'] - a.gap for p in chosen)
for c in cands:
    if c['strong'] and ok(c): chosen.append(dict(c, scale=a.strong, reason='emphasis'))
# stale rule: inside each run, any span between changes longer than --stale gets a soft punch
for r in runs:
    for _ in range(100):
        pts = sorted([r['start'], r['end']] + [t for p in chosen if p['run'] is r for t in (p['s'], p['e'])])
        gaps = [(pts[k], pts[k + 1]) for k in range(len(pts) - 1) if pts[k + 1] - pts[k] > a.stale]
        added = False
        for g0, g1 in gaps:
            pool = [c for c in cands if c['run'] is r and g0 + 12 <= c['s'] and c['e'] <= g1 and c['s'] <= g0 + a.stale and ok(c)] \
                or [c for c in cands if c['run'] is r and g0 + 6 <= c['s'] and c['e'] <= g1 - 2 and ok(c)]
            if pool:
                c = min(pool, key=lambda c: abs(c['s'] - (g0 + 15)))
                chosen.append(dict(c, scale=a.soft, reason='stale')); added = True; break
        if not added: break
out = []
for c in sorted(chosen, key=lambda c: c['s']):
    fb = face_box(c['s'], c['e'])
    if fb is None: continue
    x0, y0, z = frame(fb, c['scale'])
    if z < 1.1: continue                              # too much movement to punch cleanly
    out.append(dict(start=round(c['s'] - 0.05, 3), end=round(c['e'] + 0.15, 3), scale=z, x=x0, y=y0,
                    who=c['run']['who'], reason=c['reason'], text=c['text']))
json.dump(dict(punches=out), open(a.out, 'w'), indent=1)
if a.md:
    with open(a.md, 'w') as f:
        f.write('| # | start | end | zoom | who | why | sentence |\n|---|---|---|---|---|---|---|\n')
        for k, p in enumerate(out): f.write(f"| {k} | {p['start']:.1f} | {p['end']:.1f} | {p['scale']} | {p['who']} | {p['reason']} | {p['text']} |\n")
cam = sum(r['end'] - r['start'] for r in runs)
print(f"{len(out)} punches ({sum(p['reason']=='emphasis' for p in out)} emphasis, {sum(p['reason']=='stale' for p in out)} stale) over {cam:.0f} s of camera")
