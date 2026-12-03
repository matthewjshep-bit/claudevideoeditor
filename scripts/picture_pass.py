"""Picture pass: per-person colour match plus punch-ins, one encode, audio stream-copied.
usage: picture_pass.py in.mp4 shotmap.json out.mp4 [--punch punch.json] [--no-grade] [--crf 17]

shotmap.json comes from shot_map.py run on in.mp4 (so its times match). Each person's 'grade' filter is
applied only while that person is on camera (timeline 'enable'), so shares and other people are untouched.
Punch-ins use zoompan with a per-frame zoom that is 1.0 outside the punch windows: hard cuts in and out,
no drift. Run this on the cut BEFORE face_map/overlay placement: punching moves faces.
"""
import json, argparse, subprocess, os, sys
ap = argparse.ArgumentParser(); ap.add_argument('inp'); ap.add_argument('shots'); ap.add_argument('out')
ap.add_argument('--punch'); ap.add_argument('--no-grade', action='store_true'); ap.add_argument('--crf', type=int, default=17)
ap.add_argument('--preset', default='medium')
ap.add_argument('--label-crop', type=float, default=1.06, help='base zoom on every camera shot, anchored top, so Zoom name labels drop out; 1 to disable')
a = ap.parse_args()
SM = json.load(open(a.shots)); W, H = SM['width'], SM['height']
fps = subprocess.check_output(['ffprobe', '-v', 'error', '-select_streams', 'v:0', '-show_entries', 'stream=r_frame_rate', '-of', 'csv=p=0', a.inp]).decode().strip()
chain = []
if not a.no_grade:
    for P, v in SM['people'].items():
        spans = [(r['start'], r['end']) for r in SM['runs'] if r['who'] == P and r['layout'] == 'cam']
        if not spans or 'grade' not in v: continue
        en = '+'.join(f'between(t,{s:.3f},{e:.3f})' for s, e in spans)
        for f in v['grade'].split(','):
            chain.append(f"{f}:enable='{en}'")
P = json.load(open(a.punch))['punches'] if a.punch else []
cams = [(r['start'], r['end']) for r in SM['runs'] if r['layout'] == 'cam' and not r.get('portrait')]
if P or (a.label_crop > 1 and cams):
    if True:
        def nest(key, default):
            e = default
            for p in reversed(P):
                e = f"if(between(it,{p['start']:.3f},{p['end']:.3f}),{key(p)},{e})"
            return e
        lc = a.label_crop
        cam_en = '+'.join(f'between(it,{s:.3f},{e:.3f})' for s, e in cams) or '0'
        z = nest(lambda p: p['scale'], f"if({cam_en},{lc},1)")
        x = nest(lambda p: f"{p['x'] * W:.1f}", f"if({cam_en},{W * (1 - 1 / lc) / 2:.1f},0)")
        y = nest(lambda p: f"{p['y'] * H:.1f}", '0')
        chain.append(f"zoompan=z='{z}':x='{x}':y='{y}':d=1:s={W}x{H}:fps={fps}")
chain.append('format=yuv420p')
vf = ','.join(chain)
# phone participants: fill the black bars with a blurred, enlarged copy of their own strip
por = [r for r in SM['runs'] if r.get('portrait')]
if por:
    x0 = min(r['portrait'][0] for r in por); x1 = max(r['portrait'][1] for r in por)
    cw = int((x1 - x0) * W) // 2 * 2; cx = int(x0 * W) // 2 * 2
    en = '+'.join(f"between(t,{r['start']:.3f},{r['end']:.3f})" for r in por)
    vf = (f"split=3[m][s][b];[b]crop={cw}:{H}:{cx}:0,scale={W}:-2,crop={W}:{H},gblur=sigma=30,eq=brightness=-0.08[bg];"
          f"[s]crop={cw}:{H}:{cx}:0[fg];[bg][fg]overlay=(W-w)/2:0[fill];[m][fill]overlay=0:0:enable='{en}',{vf}")
    # label crop and punches must not touch the filled frames: they are cam runs only when not portrait

cmd = ['ffmpeg', '-y', '-loglevel', 'error', '-stats', '-i', a.inp, '-filter_script:v', '/dev/stdin', '-map', '0:v', '-map', '0:a?',
       '-c:v', 'libx264', '-crf', str(a.crf), '-preset', a.preset, '-c:a', 'copy', '-movflags', '+faststart', a.out]
subprocess.run(cmd, input=vf.encode(), check=True)
d = lambda f: float(subprocess.check_output(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', f]).decode())
print(f'wrote {a.out}: {d(a.out):.2f} s (input {d(a.inp):.2f} s), {len(chain) - 1} filters')
