"""Multicam edit from a Zoom GALLERY-VIEW recording: cut to whoever is talking, wide shot for cross-talk.
usage: multicam.py gallery.mp4 out_dir [--audio NAME=track.m4a ...] [--tiles x,y,w,h;x,y,w,h] [--render] [--names A,B]

Inputs, best first:
  1. gallery.mp4 + one audio file per participant (Zoom: "Save audio file of each participant separately"):
     activity comes from each person's own track, which is reliable.
  2. gallery.mp4 alone: activity comes from mouth-region motion in each tile (works, noisier; check the plan).
Tiles are found automatically (lit area of the frame split into a row of N equal tiles, N = faces seen;
4 people = 2x2). Override with --tiles in pixels, left to right.

Switching rules (podcast grammar):
  * cut to a person after they have talked for 1.2 s; hold every single shot at least 3.5 s
  * both talking inside the same 2 s, or nobody clearly leading: wide (the whole gallery)
  * a single shot longer than 25 s gets a 3 s wide (reaction) at the next sentence-sized pause
  * the first shot is wide for 3 s so viewers see who is in the conversation
Writes out_dir/multicam.json (shots, tiles) and, with --render, out_dir/multicam.mp4 (one encode, audio copied).
The rendered file then goes through the normal pipeline (cut, picture_pass for grade and punches, graphics).
"""
import sys, json, argparse, subprocess, os
import numpy as np, cv2
ap = argparse.ArgumentParser(); ap.add_argument('video'); ap.add_argument('out')
ap.add_argument('--audio', action='append', default=[]); ap.add_argument('--tiles'); ap.add_argument('--render', action='store_true')
ap.add_argument('--names'); ap.add_argument('--hop', type=float, default=0.25)
ap.add_argument('--switch', type=float, default=1.2); ap.add_argument('--hold', type=float, default=3.5)
ap.add_argument('--max-single', type=float, default=25); ap.add_argument('--crf', type=int, default=17)
a = ap.parse_args(); os.makedirs(a.out, exist_ok=True)
pr = lambda k, f=a.video: subprocess.check_output(['ffprobe', '-v', 'error', '-select_streams', 'v:0', '-show_entries', f'stream={k}', '-of', 'csv=p=0', f]).decode().strip()
W, H = int(pr('width')), int(pr('height')); fps = pr('r_frame_rate')
dur = float(subprocess.check_output(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', a.video]).decode())
sw, sh = 480, int(480 * H / W) // 2 * 2; sx = W / sw
det = cv2.FaceDetectorYN.create(os.path.expanduser('~/models/yunet/face_detection_yunet_2023mar.onnx'), '', (sw, sh), score_threshold=0.7, nms_threshold=0.3, top_k=20)

def frames(rate):
    p = subprocess.Popen(['ffmpeg', '-loglevel', 'error', '-i', a.video, '-vf', f'fps={rate},scale={sw}:{sh}', '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-'], stdout=subprocess.PIPE)
    while True:
        b = p.stdout.read(sw * sh * 3)
        if len(b) < sw * sh * 3: break
        yield np.frombuffer(b, np.uint8).reshape(sh, sw, 3)

# --- tiles ---
if a.tiles:
    tiles = [tuple(int(v) for v in t.split(',')) for t in a.tiles.split(';')]
else:
    counts, lits = [], []
    for k, img in enumerate(frames(0.2)):
        _, f = det.detect(img); counts.append(0 if f is None else len(f))
        lit = img.mean(axis=2) > 14; lits.append(lit)
        if k > 60: break
    n = int(np.median([c for c in counts if c] or [1]))
    lit = np.mean(lits, axis=0) > 0.5; ys, xs = np.where(lit)
    x0, x1, y0, y1 = xs.min() * sx, (xs.max() + 1) * sx, ys.min() * sx, (ys.max() + 1) * sx
    if n == 4: cols, rows = 2, 2
    else: cols, rows = max(n, 1), 1
    tw, th = (x1 - x0) / cols, (y1 - y0) / rows
    tiles = [(int(x0 + c * tw), int(y0 + r * th), int(tw), int(th)) for r in range(rows) for c in range(cols)]
names = a.names.split(',') if a.names else [f'P{i + 1}' for i in range(len(tiles))]
steps = int(dur / a.hop)

# --- activity per person per hop ---
act = np.zeros((len(tiles), steps))
if a.audio:
    for i, spec in enumerate(a.audio[:len(tiles)]):
        path = spec.split('=', 1)[-1]
        raw = subprocess.check_output(['ffmpeg', '-loglevel', 'error', '-i', path, '-ac', '1', '-ar', '8000', '-f', 's16le', '-'])
        x = np.frombuffer(raw, np.int16).astype(np.float32) / 32768; hop = int(8000 * a.hop)
        m = min(steps, len(x) // hop)
        rms = 20 * np.log10(np.sqrt((x[:m * hop].reshape(m, hop) ** 2).mean(axis=1)) + 1e-6)
        floor = min(np.percentile(rms, 5), -50)       # quietest 5 percent, never above -50 dBFS (a talker who never pauses)
        act[i, :m] = np.clip((rms - floor - 10) / 20, 0, 1)         # 0 at 10 dB over the floor, 1 at 30 dB
    source = 'audio'
else:
    prev = None
    for k, img in enumerate(frames(1 / a.hop)):
        if k >= steps: break
        g = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY).astype(np.float32)
        if prev is not None:
            for i, (tx, ty, tw, th) in enumerate(tiles):
                x0, y0, x1, y1 = int(tx / sx), int(ty / sx), int((tx + tw) / sx), int((ty + th) / sx)
                _, f = det.detect(np.ascontiguousarray(img[y0:y1, x0:x1])) if False else (None, None)
                # mouth band: middle-lower part of the tile where a seated speaker's mouth sits
                mb = (slice(y0 + int((y1 - y0) * 0.45), y0 + int((y1 - y0) * 0.75)), slice(x0 + int((x1 - x0) * 0.3), x0 + int((x1 - x0) * 0.7)))
                act[i, k] = np.abs(g[mb] - prev[mb]).mean()
        prev = g
    for i in range(len(tiles)):
        v = act[i]; lo, hi = np.percentile(v, 30), np.percentile(v, 95)
        act[i] = np.clip((v - lo) / max(hi - lo, 1e-3), 0, 1)
    source = 'motion'
# smooth over 0.75 s
kern = np.ones(3) / 3
act = np.array([np.convolve(v, kern, mode='same') for v in act])

# --- switching ---
WIDE = -1
def lead(k):
    v = act[:, k]; o = np.argsort(v)[::-1]
    if v[o[0]] < 0.35: return None                      # nobody talking: keep the current shot
    if len(o) > 1 and v[o[1]] > 0.35 and v[o[1]] > 0.6 * v[o[0]]: return WIDE   # cross-talk
    return int(o[0])
shots = [dict(start=0.0, who=WIDE)]; cand, since = None, 0
need = int(a.switch / a.hop)
for k in range(steps):
    t = k * a.hop; cur = shots[-1]
    L = lead(k)
    if L is None or L == cur['who']: cand, since = None, 0
    else:
        if L != cand: cand, since = L, 0
        since += 1
        ns = round(t - (need - 1) * a.hop, 3)          # cut back to where they started talking...
        if since >= need and ns - cur['start'] >= (3.0 if cur['who'] == WIDE and len(shots) == 1 else a.hold):
            shots.append(dict(start=ns, who=cand)); cand, since = None, 0   # ...but never shorten the shot before
            continue
    if cur['who'] != WIDE and t - cur['start'] > a.max_single and act[:, k].max() < 0.2:
        shots.append(dict(start=round(t, 3), who=WIDE, reason='reaction'))
for i, s in enumerate(shots):
    s['end'] = shots[i + 1]['start'] if i + 1 < len(shots) else round(dur, 3)
    s['name'] = 'wide' if s['who'] == WIDE else names[s['who']]
json.dump(dict(video=os.path.abspath(a.video), source=source, tiles=tiles, names=names, shots=shots), open(os.path.join(a.out, 'multicam.json'), 'w'), indent=1)
from collections import Counter
c = Counter(); [c.update({s['name']: s['end'] - s['start']}) for s in shots]
print(f"{len(tiles)} tiles {tiles}, activity from {source}; {len(shots)} shots: " + ', '.join(f'{k} {v:.0f}s' for k, v in c.items()))
if a.render:
    def nest(key, default):
        e = default
        for s in reversed(shots):
            if s['who'] != WIDE: e = f"if(between(it,{s['start']:.3f},{s['end']:.3f}),{key(tiles[s['who']])},{e})"
        return e
    # zoom so the tile's width fills the frame; centre vertically on the tile
    z = nest(lambda t: f'{W / t[2]:.4f}', '1'); x = nest(lambda t: str(t[0]), '0')
    y = nest(lambda t: f'{max(0, t[1] + t[3] / 2 - H * t[2] / W / 2):.1f}', '0')
    vf = f"zoompan=z='{z}':x='{x}':y='{y}':d=1:s={W}x{H}:fps={fps},format=yuv420p"
    out = os.path.join(a.out, 'multicam.mp4')
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', a.video, '-filter_script:v', '/dev/stdin', '-map', '0:v', '-map', '0:a?',
                    '-c:v', 'libx264', '-crf', str(a.crf), '-preset', 'medium', '-c:a', 'copy', out], input=vf.encode(), check=True)
    print('wrote', out)
