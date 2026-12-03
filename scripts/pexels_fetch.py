"""Fetch licensed B-roll from Pexels by search term and log it in assets/broll/SOURCES.md.
usage: pexels_fetch.py "coworking space" [--n 3] [--min 6] [--max 30] [--orientation landscape|portrait] [--no-people]
       pexels_fetch.py --shotlist edit/broll_shots.json      ([{"query": "...", "n": 2}, ...])

API key: env PEXELS_API_KEY, or the first line of ~/.config/pexels/key (free at pexels.com/api; keep it out of
the project folder). Licence: Pexels License, free for commercial use, attribution not required; we still log
creator and URL. Pexels does not guarantee model releases: prefer clips without identifiable faces for anything
that implies endorsement (--no-people biases the query toward places, objects and hands).
Downloads the best file at or under 1920 px wide (2560 for portrait) to assets/broll/pexels/<id>-<slug>.mp4.
Rate limit: 200 requests per hour by default; one search = one request.
"""
import sys, os, json, re, argparse, urllib.request, urllib.parse
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ap = argparse.ArgumentParser(); ap.add_argument('query', nargs='?'); ap.add_argument('--shotlist')
ap.add_argument('--n', type=int, default=3); ap.add_argument('--min', type=float, default=6); ap.add_argument('--max', type=float, default=30)
ap.add_argument('--orientation', default='landscape'); ap.add_argument('--no-people', action='store_true')
a = ap.parse_args()
key = os.environ.get('PEXELS_API_KEY')
kf = os.path.expanduser('~/.config/pexels/key')
if not key and os.path.exists(kf): key = open(kf).read().strip().splitlines()[0]
if not key:
    raise SystemExit('No Pexels API key. Get a free key at https://www.pexels.com/api/ and save it to ~/.config/pexels/key')
jobs = json.load(open(a.shotlist)) if a.shotlist else [dict(query=a.query, n=a.n)]
out_dir = os.path.join(ROOT, 'assets/broll/pexels'); os.makedirs(out_dir, exist_ok=True)
src = os.path.join(ROOT, 'assets/broll/SOURCES.md')
logged = open(src).read()
def get(url):
    req = urllib.request.Request(url, headers={'Authorization': key, 'User-Agent': 'broll-fetch/1.0'})
    with urllib.request.urlopen(req, timeout=60) as r: return r.read()
for j in jobs:
    q = j['query'] + (' no people' if a.no_people else '')
    data = json.loads(get('https://api.pexels.com/v1/videos/search?' + urllib.parse.urlencode(
        dict(query=q, per_page=30, orientation=j.get('orientation', a.orientation), size='medium'))))
    got = 0
    for v in data.get('videos', []):
        if got >= j.get('n', a.n): break
        if not (a.min <= v['duration'] <= a.max): continue
        limit = 2560 if a.orientation == 'portrait' else 1920
        files = sorted([f for f in v['video_files'] if f.get('width') and f['width'] <= limit and f.get('file_type') == 'video/mp4'],
                       key=lambda f: (f['width'], f.get('fps') or 0), reverse=True)
        if not files: continue
        f = files[0]
        slug = re.sub(r'[^a-z0-9]+', '-', j['query'].lower()).strip('-')[:40]
        name = f"{v['id']}-{slug}.mp4"; path = os.path.join(out_dir, name)
        if not os.path.exists(path):
            open(path, 'wb').write(get(f['link']))
        rel = f'assets/broll/pexels/{name}'
        if rel not in logged:
            line = f"| {rel} | Pexels, by {v['user']['name']} ({f['width']}x{f['height']}, {v['duration']} s) | Pexels License (free commercial use, no attribution required) | {v['url']} |\n"
            with open(src, 'a') as fh: fh.write(line)
            logged += line
        print(f"{rel}  {f['width']}x{f['height']} {v['duration']}s  {v['url']}"); got += 1
    if not got: print(f"no clip for '{j['query']}' between {a.min} and {a.max} s")
