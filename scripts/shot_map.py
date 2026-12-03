"""Shot map of a Zoom-style recording: what is on screen every sample, who it is, where their face is,
which switches are flickers, and a per-person colour correction so every camera matches.

usage: shot_map.py video.mp4 out.json [--fps 2] [--sheet people.png] [--flicker 2.0] [--merge 0.35]

Layouts per sample:
  cam      one large face fills the frame (Zoom active-speaker view, or a solo camera)
  gallery  two or more large faces side by side (Zoom gallery view)
  share    no large face: a screen share, usually with a small speaker thumbnail
Identity: cam samples are clustered by background colour (the room behind a person is the most stable
fingerprint a webcam gives). Clusters are labelled P1, P2... in order of first appearance; --sheet writes
one still per person so the editor can name them (edit the "names" map in the JSON, then re-run nothing).

Output JSON:
  samples: [{t, layout, who, face:[x,y,w,h] frame fractions or null}]
  runs:    [{start, end, layout, who, flicker, portrait}]  portrait = [x0, x1] lit columns of a phone feed   consecutive samples merged; flicker = a cam run shorter
           than --flicker seconds sandwiched between runs of a different person (Zoom switching on a "yeah")
  people:  {P1: {first_t, seconds, face_luma, rgb_mean, grade}}   grade = ffmpeg filter that matches this
           camera to the group target (white balance gains clamped to +-8 percent, gamma clamped 0.85-1.2)
  names:   {P1: "P1", ...}   edit to real names
"""
import sys, json, argparse, subprocess, os
import numpy as np, cv2

ap = argparse.ArgumentParser()
ap.add_argument('video'); ap.add_argument('out')
ap.add_argument('--fps', type=float, default=2.0)
ap.add_argument('--sheet')
ap.add_argument('--flicker', type=float, default=2.0)
ap.add_argument('--merge', type=float, default=0.35, help='histogram distance under which two samples are the same person')
ap.add_argument('--merge2', type=float, default=0.42, help='second pass: person clusters closer than this are one person')
ap.add_argument('--min-person', type=float, default=8.0, help='seconds; smaller clusters fold into the nearest person')
a = ap.parse_args()

def probe(k):
    return subprocess.check_output(['ffprobe', '-v', 'error', '-select_streams', 'v:0', '-show_entries', f'stream={k}',
                                    '-of', 'csv=p=0', a.video]).decode().strip().split(',')[0]
W, H = int(probe('width')), int(probe('height'))
sw, sh = 384, int(384 * H / W) // 2 * 2
det = cv2.FaceDetectorYN.create(os.path.expanduser('~/models/yunet/face_detection_yunet_2023mar.onnx'), '', (sw, sh),
                                score_threshold=0.7, nms_threshold=0.3, top_k=20)
p = subprocess.Popen(['ffmpeg', '-loglevel', 'error', '-i', a.video, '-vf', f'fps={a.fps},scale={sw}:{sh}',
                      '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-'], stdout=subprocess.PIPE)
fb = sw * sh * 3
samples, feats, stats, thumbs = [], [], [], []
n = 0
while True:
    buf = p.stdout.read(fb)
    if len(buf) < fb: break
    img = np.frombuffer(buf, np.uint8).reshape(sh, sw, 3)
    _, faces = det.detect(img)
    # phone participants arrive as a vertical strip with black bars: find the lit columns
    lit = np.where(img.mean(axis=(0, 2)) > 14)[0]
    content = (lit[0] / sw, (lit[-1] + 1) / sw) if len(lit) else (0, 1)
    portrait = 0.2 < content[1] - content[0] < 0.7 and img[:, :max(int(content[0] * sw) - 2, 1)].mean() < 8
    big = []
    if faces is not None:
        for f in faces:
            x, y, w, h = [float(v) for v in f[:4]]
            if h / sh >= (0.12 if portrait else 0.25): big.append((x / sw, y / sh, w / sw, h / sh))
    t = round(n / a.fps, 3); n += 1
    if len(big) >= 2: layout = 'gallery'
    elif len(big) == 1: layout = 'cam'
    else: layout = 'share'
    face = max(big, key=lambda b: b[2] * b[3]) if big else None
    feat = None; st = None
    if layout == 'cam':
        mask = np.full((sh, sw), 255, np.uint8)
        fx, fy, fw, fh = face
        # blank out the person (face box widened down to the shoulders) so only the room is compared
        cv2.rectangle(mask, (int((fx - fw * 0.8) * sw), int((fy - fh * 0.4) * sh)), (int((fx + fw * 1.8) * sw), sh), 0, -1)
        hsv = cv2.cvtColor(img, cv2.COLOR_BGR2HSV)
        hist = cv2.calcHist([hsv], [0, 1, 2], mask, [12, 6, 6], [0, 180, 0, 256, 0, 256])
        feat = cv2.normalize(hist, None).flatten()
        roi = img[int(fy * sh):int((fy + fh) * sh), int(fx * sw):int((fx + fw) * sw)]
        if roi.size:
            st = dict(face_luma=float(cv2.cvtColor(roi, cv2.COLOR_BGR2GRAY).mean()) / 255,
                      rgb=[float(roi[..., 2].mean()), float(roi[..., 1].mean()), float(roi[..., 0].mean())])
    samples.append(dict(t=t, layout=layout, who=None, face=[round(v, 4) for v in face] if face else None,
                        portrait=[round(content[0], 3), round(content[1], 3)] if (portrait and layout == 'cam') else None))
    feats.append(feat); stats.append(st); thumbs.append(img if layout == 'cam' else None)
p.wait()
dt = 1 / a.fps

# --- cluster cam samples by background histogram (online, then fold tiny clusters) ---
cents, counts, members, cpor = [], [], [], []
for i, f in enumerate(feats):
    if f is None: continue
    por = bool(samples[i]['portrait'])          # a phone feed and a webcam are never the same camera
    d = [cv2.compareHist(c.astype(np.float32), f.astype(np.float32), cv2.HISTCMP_BHATTACHARYYA) if cp == por else 9
         for c, cp in zip(cents, cpor)]
    if d and min(d) < a.merge:
        k = int(np.argmin(d)); counts[k] += 1; members[k].append(i)
        cents[k] = cents[k] + (f - cents[k]) / counts[k]
    else:
        cents.append(f.copy()); counts.append(1); members.append([i]); cpor.append(por)
big_k = [k for k in range(len(cents)) if counts[k] * dt >= a.min_person]
for por in (False, True):   # each kind of camera keeps at least its largest cluster as a person
    same = [k for k in range(len(cents)) if cpor[k] == por]
    if same and not any(cpor[k] == por for k in big_k): big_k.append(max(same, key=lambda k: counts[k]))
# second pass: union big clusters whose centroids are close (same room, different lighting or framing)
def dist(i, j): return cv2.compareHist(cents[i].astype(np.float32), cents[j].astype(np.float32), cv2.HISTCMP_BHATTACHARYYA)
root = {k: k for k in big_k}
def find(k):
    while root[k] != k: k = root[k]
    return k
for i in sorted(big_k, key=lambda k: -counts[k]):
    for j in big_k:
        if i != j and cpor[i] == cpor[j] and find(i) != find(j) and dist(i, j) < a.merge2:
            ri, rj = find(i), find(j)
            if counts[ri] >= counts[rj]: root[rj] = ri
            else: root[ri] = rj
label_of = {}
for k in range(len(cents)):
    if k in big_k: label_of[k] = find(k)
    else:
        cand = [j for j in big_k if cpor[j] == cpor[k]]
        d = [cv2.compareHist(cents[j].astype(np.float32), cents[k].astype(np.float32), cv2.HISTCMP_BHATTACHARYYA) for j in cand]
        label_of[k] = find(cand[int(np.argmin(d))])
# name by first appearance
order = sorted(set(label_of.values()), key=lambda k: min(i for kk in range(len(cents)) if label_of[kk] == k for i in members[kk]))
if os.environ.get('SHOTMAP_DEBUG'):
    print('cluster distances:', [[round(dist(i, j), 2) for j in big_k] for i in big_k], 'counts', [counts[k] for k in big_k])
pname = {k: f'P{j + 1}' for j, k in enumerate(order)}
for kk in range(len(cents)):
    for i in members[kk]: samples[i]['who'] = pname[label_of[kk]]

# --- runs and flickers ---
runs = []
for s in samples:
    key = (s['layout'], s['who'], bool(s['portrait']))
    if runs and (runs[-1]['layout'], runs[-1]['who'], bool(runs[-1]['portrait'])) == key: runs[-1]['end'] = round(s['t'] + dt, 3)
    else: runs.append(dict(start=s['t'], end=round(s['t'] + dt, 3), layout=s['layout'], who=s['who'], flicker=False, portrait=s['portrait']))
# a face lost for a moment (head tipped back, hand over face) is not a screen share
merged = []
for i, r in enumerate(runs):
    if (r['layout'] == 'share' and r['end'] - r['start'] < 1.5 and 0 < i < len(runs) - 1
            and runs[i - 1]['layout'] == 'cam' and runs[i + 1]['layout'] == 'cam' and runs[i - 1]['who'] == runs[i + 1]['who']):
        r = dict(runs[i - 1], start=r['start'], end=r['end'])
    if merged and (merged[-1]['layout'], merged[-1]['who'], bool(merged[-1]['portrait'])) == (r['layout'], r['who'], bool(r['portrait'])):
        merged[-1]['end'] = r['end']
    else: merged.append(dict(r))
runs = merged
for i in range(1, len(runs) - 1):
    r = runs[i]
    if r['layout'] == 'cam' and r['end'] - r['start'] < a.flicker and runs[i - 1]['who'] != r['who']:
        r['flicker'] = True

# --- per-person colour and grade ---
people = {}
for k in order:
    idx = [i for kk in range(len(cents)) if label_of[kk] == k for i in members[kk] if stats[i]]
    if not idx: continue
    fl = float(np.median([stats[i]['face_luma'] for i in idx]))
    rgb = np.median(np.array([stats[i]['rgb'] for i in idx]), axis=0)
    people[pname[k]] = dict(first_t=samples[idx[0]]['t'], seconds=round(len(idx) * dt, 1),
                            face_luma=round(fl, 3), rgb_mean=[round(float(v), 1) for v in rgb])
if people:
    # Match faces, not rooms: move each camera halfway toward the group's median skin balance and face
    # brightness. Halfway keeps each room's character; clamps stop a bad face detection from wrecking a shot.
    target_luma = float(np.clip(np.median([v['face_luma'] for v in people.values()]), 0.42, 0.55))
    ratios = np.array([[v['rgb_mean'][0] / v['rgb_mean'][1], v['rgb_mean'][2] / v['rgb_mean'][1]] for v in people.values()])
    tr, tb = np.median(ratios, axis=0)
    for v in people.values():
        r, g, b = v['rgb_mean']
        gr = float(np.clip(1 + 0.5 * ((tr * g) / r - 1), 0.94, 1.06))
        gb = float(np.clip(1 + 0.5 * ((tb * g) / b - 1), 0.94, 1.06))
        L = min(max(v['face_luma'], 0.05), 0.95)
        full = np.log(L) / np.log(target_luma)          # gamma that would land exactly on target
        gamma = float(np.clip(1 + 0.5 * (full - 1), 0.85, 1.25))
        v['grade'] = f'colorchannelmixer=rr={gr:.3f}:bb={gb:.3f},eq=gamma={gamma:.3f}'
        v['target_face_luma'] = round(target_luma, 3)

res = dict(video=os.path.abspath(a.video), fps=a.fps, width=W, height=H, samples=samples, runs=runs,
           people=people, names={k: k for k in people})
json.dump(res, open(a.out, 'w'), indent=1)

if a.sheet and people:
    tiles = []
    for k in order:
        P = pname[k]
        idx = [i for kk in range(len(cents)) if label_of[kk] == k for i in members[kk]]
        im = thumbs[idx[len(idx) // 2]].copy()
        cv2.putText(im, f'{P}  {people.get(P, {}).get("seconds", 0)}s', (8, 24), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 255), 2)
        tiles.append(im)
    cv2.imwrite(a.sheet, np.hstack(tiles))

lay = {}
for s in samples: lay[s['layout']] = lay.get(s['layout'], 0) + dt
fl = [r for r in runs if r['flicker']]
print(f'{len(samples)} samples. layout seconds: ' + ', '.join(f'{k} {v:.0f}' for k, v in lay.items()))
print('people: ' + ', '.join(f'{k} {v["seconds"]}s from {v["first_t"]}s' for k, v in people.items()))
print(f'{len(runs)} runs, {len(fl)} flicker switches (cam shots under {a.flicker}s)')
