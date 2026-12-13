"""Cast stock footage for a faceless-series plan: candidate contact sheets per scene, then picks written into the plan.

  python3 scripts/broll_cast.py sheets <plan.json> <sheet_dir> [--scenes 1-4] [--n 6]
      one PNG per scene: a row per shot (scene.shot, cue word, query), up to 12 candidate thumbnails labelled a..l (two rows)
      with duration. Candidates pass the filters in broll_search (no green screen, AI-generated, low quality,
      animation; orientation and >=1080 short side). Clips already picked elsewhere in the plan are excluded.
  python3 scripts/broll_cast.py pick <plan.json> <sheet_dir> 1.0=a 1.3=c 4.2="q:hand signing contract"
      =letter stores shot['pick'] from the sheet; ="q:..." replaces the query (variants split by |) and clears the pick (re-run sheets).

Scene numbers are 1-based as in the script; shot numbers are 0-based. Picks are what build_faceless.py downloads.
"""
import os, sys, json, subprocess, urllib.request, hashlib

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'scripts'))
from broll_search import candidates, CACHE

FONT = '/System/Library/Fonts/Supplemental/Arial.ttf'
TW, TH, COLS = 316, 178, 6
LET = 'abcdefghijkl'

def thumb(url):
    d = os.path.join(CACHE, 'thumbs'); os.makedirs(d, exist_ok=True)
    p = os.path.join(d, hashlib.sha1(url.encode()).hexdigest()[:16] + '.jpg')
    if not os.path.exists(p):
        req = urllib.request.Request(url, headers={'User-Agent': 'broll-cast/1.0'})
        open(p, 'wb').write(urllib.request.urlopen(req, timeout=60).read())
    return p

def parse_range(r, n):
    if not r: return list(range(1, n + 1))
    out = []
    for part in r.split(','):
        a, _, b = part.partition('-'); out += list(range(int(a), int(b or a) + 1))
    return out

def sheets(plan_p, sheet_dir, scenes_r=None, n=12, open_only=False):
    plan = json.load(open(plan_p)); orient = 'landscape' if plan.get('format', '16x9') == '16x9' else 'portrait'
    os.makedirs(sheet_dir, exist_ok=True)
    listing_p = os.path.join(sheet_dir, 'candidates.json')
    listing = json.load(open(listing_p)) if os.path.exists(listing_p) else {}
    picked = {sh['pick'] for s in plan['scenes'] for sh in s.get('shots', []) if sh.get('pick')}
    for si in parse_range(scenes_r, len(plan['scenes'])):
        s = plan['scenes'][si - 1]; shots = s.get('shots', [])
        if not shots or (open_only and all(sh_.get('pick') for sh_ in shots)): continue
        inputs, fc, rows, tmp = [], [], [], []
        for j, sh in enumerate(shots):
            if open_only and sh.get('pick'): continue
            key = f'{si}.{j}'
            cands = candidates(sh['q'], orient, 3.0, picked - {sh.get('pick')}, n)
            listing[key] = dict(q=sh['q'], ids=[c['id'] for c in cands], tags=[c['tags'] for c in cands])
            label = f"{key}  [{sh.get('at') or 'start'}]  {sh['q']}" + (f"   PICKED {sh['pick']}" if sh.get('pick') else '') + \
                    ('   (no candidates)' if not cands else '')
            tf = os.path.join(sheet_dir, f'.t{si}_{j}.txt'); open(tf, 'w').write(label); tmp.append(tf)
            fc.append(f"color=c=0x1b2433:s={COLS * (TW + 4)}x40,drawtext=fontfile={FONT}:textfile='{tf}':x=10:y=9:fontsize=22:fontcolor=white[h{j}]")
            nrow = max(1, -(-min(len(cands), n) // COLS)); rlabs = []
            for r in range(nrow):
                cells = []
                for k in range(r * COLS, (r + 1) * COLS):
                    lab = f'r{j}c{k}'
                    if k < len(cands):
                        idx = len(inputs) // 2; inputs += ['-i', thumb(cands[k]['thumb'])]
                        mark = cands[k]['id'] == sh.get('pick')
                        txt = f"{LET[k]}  {cands[k]['dur']}s" + ('  *' if mark else '')
                        fc.append(f"[{idx}:v]scale={TW}:{TH}:force_original_aspect_ratio=decrease,pad={TW}:{TH}:(ow-iw)/2:(oh-ih)/2,"
                                  f"pad={TW + 4}:{TH + 4}:2:2:color={'0xc9a227' if mark else '0x000000'},"
                                  f"drawbox=x=2:y=2:w=86:h=30:color=black@0.7:t=fill,"
                                  f"drawtext=fontfile={FONT}:text='{txt}':x=8:y=6:fontsize=20:fontcolor=white[{lab}]")
                    else:
                        fc.append(f"color=c=0x0b0f16:s={TW + 4}x{TH + 4}[{lab}]")
                    cells.append(f'[{lab}]')
                fc.append(''.join(cells) + f'hstack=inputs={COLS}[row{j}_{r}]'); rlabs.append(f'[row{j}_{r}]')
            if len(rlabs) > 1: fc.append(''.join(rlabs) + f'vstack=inputs={len(rlabs)}[row{j}]')
            else: fc[-1] = fc[-1].replace(f'[row{j}_0]', f'[row{j}]')
            rows += [f'[h{j}]', f'[row{j}]']
        fc.append(''.join(rows) + f'vstack=inputs={len(rows)}[out]')
        if not inputs:  # nothing to show: a 1-frame lavfi input so the graph still runs
            inputs = ['-f', 'lavfi', '-i', 'color=c=black:s=16x16:d=0.04']
        out_png = os.path.join(sheet_dir, f'scene_{si:02d}.png')
        subprocess.run(['ffmpeg', '-v', 'error', '-y', *inputs, '-filter_complex', ';'.join(fc), '-map', '[out]',
                        '-frames:v', '1', '-update', '1', out_png], check=True)
        for tf in tmp: os.remove(tf)
        print(out_png, flush=True)
    json.dump(listing, open(listing_p, 'w'), indent=1)

def pick(plan_p, sheet_dir, specs):
    plan = json.load(open(plan_p)); listing = json.load(open(os.path.join(sheet_dir, 'candidates.json')))
    for spec in specs:
        key, _, val = spec.partition('='); si, _, j = key.partition('.'); sh = plan['scenes'][int(si) - 1]['shots'][int(j)]
        if val.startswith('q:'):
            sh['q'] = val[2:].strip(); sh.pop('pick', None); print(f'{key}: new query {sh["q"]!r}')
        else:
            ids = listing[key]['ids']; k = LET.index(val.strip())
            if listing[key]['q'] != sh['q']: raise SystemExit(f'{key}: sheet is stale (query changed); re-run sheets')
            sh['pick'] = ids[k]; print(f'{key}: {ids[k]}')
    json.dump(plan, open(plan_p, 'w'), indent=1, ensure_ascii=False)

if __name__ == '__main__':
    import argparse
    ap = argparse.ArgumentParser(); ap.add_argument('cmd', choices=['sheets', 'pick']); ap.add_argument('plan'); ap.add_argument('sheet_dir')
    ap.add_argument('specs', nargs='*'); ap.add_argument('--scenes'); ap.add_argument('--n', type=int, default=12); ap.add_argument('--open', action='store_true', help='only shots without a pick')
    a = ap.parse_args()
    if a.cmd == 'sheets': sheets(a.plan, a.sheet_dir, a.scenes, a.n, a.open)
    else: pick(a.plan, a.sheet_dir, a.specs)
