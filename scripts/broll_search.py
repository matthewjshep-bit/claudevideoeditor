"""Find and download a licensed stock clip for one shot. Pexels (free key) first, Pixabay (free key) as fallback.
Every download is logged in assets/broll/SOURCES.md. Search results are cached in assets/broll/.cache/.

  python3 scripts/broll_search.py "hand turning key in front door lock" --orientation landscape --min 4
  from broll_search import find_clip; path, meta = find_clip(query, 'landscape', 4.0, used_ids)

Keys: ~/.config/pexels/key and ~/.config/pixabay/key (first line), or env PEXELS_API_KEY / PIXABAY_API_KEY.
Both are free: pexels.com/api and pixabay.com/api/docs. Keep keys out of the project folder.
Pexels License and Pixabay Content License both allow commercial use without attribution; we still log creator + URL.
Neither guarantees model releases: prefer shots without identifiable faces for anything that could imply endorsement.
"""
import os, sys, json, re, hashlib, urllib.request, urllib.parse

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BROLL = os.path.join(ROOT, 'assets/broll'); CACHE = os.path.join(BROLL, '.cache'); SRC = os.path.join(BROLL, 'SOURCES.md')

def _key(name, env):
    if os.environ.get(env): return os.environ[env]
    f = os.path.expanduser(f'~/.config/{name}/key')
    return open(f).read().strip().splitlines()[0] if os.path.exists(f) else None

def have_source(): return bool(_key('pexels', 'PEXELS_API_KEY') or _key('pixabay', 'PIXABAY_API_KEY'))

def _get(url, headers=None, tries=6):
    import time, urllib.error
    req = urllib.request.Request(url, headers=dict({'User-Agent': 'broll-search/1.0'}, **(headers or {})))
    for k in range(tries):
        try:
            with urllib.request.urlopen(req, timeout=60) as r: return r.read()
        except urllib.error.HTTPError as e:  # 429: Pixabay allows 100 requests a minute per key
            if e.code != 429 or k == tries - 1: raise
            wait = int(e.headers.get('X-RateLimit-Reset') or 0) or 20 * (k + 1)
            print(f'  rate limited, waiting {wait} s', file=sys.stderr, flush=True); time.sleep(min(wait + 1, 65))

def _cached(tag, url, headers=None):
    os.makedirs(CACHE, exist_ok=True)
    p = os.path.join(CACHE, tag + '-' + hashlib.sha1(url.encode()).hexdigest()[:16] + '.json')
    if os.path.exists(p): return json.load(open(p))
    d = json.loads(_get(url, headers)); json.dump(d, open(p, 'w')); return d

def _log(rel, credit, lic, url):
    logged = open(SRC).read() if os.path.exists(SRC) else ''
    if rel in logged: return
    with open(SRC, 'a') as fh: fh.write(f'| {rel} | {credit} | {lic} | {url} |\n')

def _pexels(query, orientation, min_dur, used, key):
    d = _cached('pexels', 'https://api.pexels.com/v1/videos/search?' + urllib.parse.urlencode(
        dict(query=query, per_page=40, orientation=orientation, size='medium')), {'Authorization': key})
    limit = 2560 if orientation == 'portrait' else 1920
    for v in d.get('videos', []):
        vid = f"pexels-{v['id']}"
        if vid in used or v['duration'] < min_dur: continue
        files = sorted([f for f in v['video_files'] if f.get('width') and f['width'] <= limit and f.get('file_type') == 'video/mp4'
                        and (f['height'] >= 1080 if orientation == 'landscape' else f['width'] >= 1080)],
                       key=lambda f: (f['width'], f.get('fps') or 0), reverse=True)
        if not files: continue
        f = files[0]; slug = re.sub(r'[^a-z0-9]+', '-', query.lower()).strip('-')[:40]
        rel = f'assets/broll/pexels/{v["id"]}-{slug}.mp4'; path = os.path.join(ROOT, rel)
        if not os.path.exists(path):
            os.makedirs(os.path.dirname(path), exist_ok=True); open(path, 'wb').write(_get(f['link']))
        _log(rel, f"Pexels, by {v['user']['name']} ({f['width']}x{f['height']}, {v['duration']} s)",
             'Pexels License (free commercial use, no attribution required)', v['url'])
        return path, dict(id=vid, w=f['width'], h=f['height'], dur=v['duration'], url=v['url'])
    return None, None

BAD_TAGS = {'green screen', 'chroma key', 'chroma', 'greenscreen', 'blue screen', 'animation', 'cartoon', '3d', '3d render', 'cgi', 'ai generated'}

def _pix_rendition(v, orientation):
    """Smallest rendition whose short side is >= 1080 and orientation matches, else None."""
    fs = [f for f in v['videos'].values() if f.get('url') and f.get('width')]
    fs = [f for f in fs if ((f['height'] > f['width']) == (orientation == 'portrait')) and min(f['width'], f['height']) >= 1080]
    return min(fs, key=lambda f: f['width'] * f['height']) if fs else None

def _pix_ok(v, orientation, min_dur):
    tags = {t.strip() for t in v.get('tags', '').lower().split(',')}
    return (v['duration'] >= min_dur and not v.get('isAiGenerated') and not v.get('isLowQuality')
            and v.get('type', 'film') == 'film' and not (tags & BAD_TAGS) and _pix_rendition(v, orientation))

def _pix_search(query, key, page=1):
    return _cached('pixabay', 'https://pixabay.com/api/videos/?' + urllib.parse.urlencode(
        dict(key=key, q=query[:100], per_page=50, safesearch='true', video_type='film', page=page)))

def _pix_download(v, query, orientation):
    f = _pix_rendition(v, orientation); query = query.split('|')[0]
    slug = re.sub(r'[^a-z0-9]+', '-', query.lower()).strip('-')[:40]
    rel = f'assets/broll/pixabay/{v["id"]}-{slug}.mp4'; path = os.path.join(ROOT, rel)
    have = [x for x in os.listdir(os.path.dirname(path)) if x.startswith(f'{v["id"]}-')] if os.path.isdir(os.path.dirname(path)) else []
    if have: path = os.path.join(os.path.dirname(path), have[0]); rel = os.path.relpath(path, ROOT)
    elif not os.path.exists(path):
        os.makedirs(os.path.dirname(path), exist_ok=True); open(path, 'wb').write(_get(f['url']))
    _log(rel, f"Pixabay, by {v.get('user')} ({f['width']}x{f['height']}, {v['duration']} s)",
         'Pixabay Content License (free commercial use, no attribution required)', v['pageURL'])
    return path, dict(id=f"pixabay-{v['id']}", w=f['width'], h=f['height'], dur=v['duration'], url=v['pageURL'])

def _pixabay(query, orientation, min_dur, used, key):
    for v in _pix_search(query, key).get('hits', []):
        if f"pixabay-{v['id']}" in used or not _pix_ok(v, orientation, min_dur): continue
        return _pix_download(v, query, orientation)
    return None, None  # (find_clip uses the first variant only)

def candidates(query, orientation='landscape', min_dur=3.0, used=(), n=12):
    """Pixabay hits that pass the quality filters. query may hold variants split by '|'; results are interleaved."""
    key = _key('pixabay', 'PIXABAY_API_KEY')
    if not key: raise SystemExit('No Pixabay key in ~/.config/pixabay/key')
    lists = []
    for q in [x.strip() for x in query.split('|') if x.strip()]:
        lists.append([v for v in _pix_search(q, key).get('hits', [])
                      if f"pixabay-{v['id']}" not in used and _pix_ok(v, orientation, min_dur)])
    out, seen = [], set()
    for k in range(max([len(l) for l in lists] + [0])):
        for l in lists:
            if k < len(l) and l[k]['id'] not in seen:
                v = l[k]; seen.add(v['id']); f = _pix_rendition(v, orientation)
                out.append(dict(id=f"pixabay-{v['id']}", thumb=v['videos'].get('small', f).get('thumbnail') or f.get('thumbnail'),
                                dur=v['duration'], tags=v.get('tags', ''), w=f['width'], h=f['height'], hit=v))
    return out[:n]

def fetch_pick(pick, query, orientation='landscape'):
    """Download a chosen clip id (e.g. 'pixabay-11285'), found in the cached search for query or looked up by id."""
    src, _, num = pick.partition('-')
    if src != 'pixabay': raise ValueError(f'unsupported pick {pick}')
    key = _key('pixabay', 'PIXABAY_API_KEY')
    hit = next((v for q in query.split('|') for v in _pix_search(q.strip(), key).get('hits', []) if str(v['id']) == num), None)
    if not hit:
        d = _cached('pixabay', 'https://pixabay.com/api/videos/?' + urllib.parse.urlencode(dict(key=key, id=num)))
        hit = d['hits'][0]
    if not _pix_rendition(hit, orientation):  # e.g. a landscape pick for a 9:16 short: crop it
        orientation = 'landscape' if orientation == 'portrait' else 'portrait'
    return _pix_download(hit, query, orientation)

def find_clip(query, orientation='landscape', min_dur=3.0, used=()):
    """Return (local_path, meta) for the first unused clip matching query, or (None, None)."""
    used = set(used)
    for name, env, fn in (('pexels', 'PEXELS_API_KEY', _pexels), ('pixabay', 'PIXABAY_API_KEY', _pixabay)):
        k = _key(name, env)
        if not k: continue
        try:
            p, m = fn(query, orientation, min_dur, used, k)
            if p: return p, m
        except Exception as e: print(f'  {name} search failed for {query!r}: {e}', file=sys.stderr)
    return None, None

if __name__ == '__main__':
    import argparse
    ap = argparse.ArgumentParser(); ap.add_argument('query'); ap.add_argument('--orientation', default='landscape'); ap.add_argument('--min', type=float, default=3.0)
    a = ap.parse_args()
    if not have_source(): raise SystemExit('No stock key: save a free Pexels key to ~/.config/pexels/key (pexels.com/api)')
    print(find_clip(a.query, a.orientation, a.min))
