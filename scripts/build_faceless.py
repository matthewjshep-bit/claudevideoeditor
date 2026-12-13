"""Build a faceless narrated video from a script plan: local Kokoro voiceover per scene, HyperFrames scene
compositions timed to the voice, word-highlight captions, whoosh SFX on cuts, a licensed music bed measured
under the voice, -14 LUFS, platform export and check.

usage: python3 scripts/build_faceless.py <plan.json> <out_dir> [--stills] [--only N[,N..]]
  --stills   render scenes and a preview sheet only (no audio mix or export): the quick look before approval
  --only     re-render just these scene indexes (others are reused from out_dir)

plan.json
{
  "format": "9x16",                          (9x16 uses assets/reel-kit; 16x9 is the flagship explainer kit, TODO)
  "voice": "am_michael", "speed": 1.0,       (Kokoro voice id; `npx hyperframes tts --list`)
  "accent": "#c9a227", "glow": "rgba(201,162,39,.22)",
  "palette": {"dark": {"bg": "#0f1c30", "surface": "#16294a"}, "light": {}},   (per theme CSS vars, optional)
  "captions": true, "caption_y": 1580,
  "music": {"file": "assets/music/incompetech/Deliberate Thought.mp3", "under_db": 12},
  "waive": {"length": "why"},                 (9x16 only: allow a Short over 45 s)
  "pad": [0.12, 0.30],                        (silence before / after each scene's line, seconds)
  "scenes": [
    {"type": "roadmap", "theme": "dark", "lead": "Washington foreclosure", "emphasis": "has a clock",
     "say": "Narration for this scene.", "props": {...}, "caption": "optional caption text if it differs from say"}
  ]
}
Scene length = the scene's narration + pads (or "hold": seconds for a scene with no narration).
Narration is spoken text: write numbers the way they should be said if Kokoro misreads them, and give the
on-screen spelling in "caption".
"""
import sys, os, json, hashlib, subprocess, shutil, math, re, difflib, argparse

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
KITS = {'9x16': os.path.join(ROOT, 'assets/reel-kit'), '16x9': os.path.join(ROOT, 'assets/explainer-kit')}
SIZE = {'9x16': (1080, 1920), '16x9': (1920, 1080)}
SFX = os.path.join(ROOT, 'assets/sfx')
SKILL = os.path.expanduser('~/.claude/skills/ffmpeg-skill/scripts')
WHISPER_MODEL = os.path.expanduser('~/models/ggml-small.en.bin')

ap = argparse.ArgumentParser()
ap.add_argument('plan'); ap.add_argument('out'); ap.add_argument('--stills', action='store_true'); ap.add_argument('--only')
a = ap.parse_args()
plan = json.load(open(a.plan)); out = os.path.abspath(a.out); os.makedirs(out, exist_ok=True)
fmt = plan.get('format', '9x16'); KIT = KITS[fmt]; W, H = SIZE[fmt]; fps = plan.get('fps', 30)
if not os.path.isdir(os.path.join(KIT, 'compositions')):
    raise SystemExit(f'No scene kit for {fmt} at {KIT}')
voice_id = plan.get('voice', 'am_michael'); speed = plan.get('speed', 1.0)
accent = plan.get('accent', '#c9a227'); pre, post = plan.get('pad', [0.12, 0.30])
scenes = plan['scenes']; only = set(int(x) for x in a.only.split(',')) if a.only else None
env = dict(os.environ); env.setdefault('HYPERFRAMES_PYTHON', os.path.expanduser('~/.local/venvs/kokoro/bin/python'))

def sh(cmd, **kw): subprocess.run(cmd, check=True, **kw)
def ff(*args): sh(['ffmpeg', '-y', '-loglevel', 'error'] + list(args))
def dur(p): return float(subprocess.check_output(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', p]).decode())

# 1. voice per scene (cached by text + voice + speed), padded to the scene length
os.makedirs(f'{out}/tts', exist_ok=True)
lines = []
for i, s in enumerate(scenes):
    say = s.get('say', '').strip()
    if not say:
        lines.append(dict(wav=None, d=float(s.get('hold', 2.0)))); continue
    key = hashlib.sha1(f'{voice_id}|{speed}|{say}'.encode()).hexdigest()[:12]
    raw = f'{out}/tts/{i:02d}_{key}.wav'
    if not os.path.exists(raw):
        txt = raw[:-4] + '.txt'; open(txt, 'w').write(say)
        r = subprocess.run(['npx', 'hyperframes', 'tts', '--text-file', txt, '--voice', voice_id, '--speed', str(speed), '-o', raw],
                           cwd=KIT, env=env, capture_output=True, text=True)
        if not os.path.exists(raw): raise SystemExit(f'TTS failed on scene {i}: {r.stdout[-400:]} {r.stderr[-400:]}')
    padded = f'{out}/tts/{i:02d}_pad.wav'
    ff('-i', raw, '-af', f'aresample=48000,adelay={int(pre*1000)}:all=1,apad=pad_dur={post}', '-ac', '2', padded)
    lines.append(dict(wav=padded, d=dur(padded), say=say, cap=s.get('caption', say)))
starts = [0.0]
for l in lines: starts.append(starts[-1] + l['d'])
total = starts[-1]
print(f'voice: {len(scenes)} scenes, {total:.1f} s', flush=True)
if fmt == '9x16':   # Shorts rules (docs/shorts-playbook.md): 45 s limit, the headline complete on frame 1
    sys.path.insert(0, os.path.join(ROOT, 'scripts')); from shorts_check import length_problem
    p_ = length_problem(total, plan.get('waive'))
    if p_: raise SystemExit('not building: ' + p_)
    if not (scenes[0].get('lead') or scenes[0].get('emphasis')): raise SystemExit('not building: scene 0 needs the headline in lead/emphasis')
    scenes[0]['props'] = dict({'instant': True}, **scenes[0].get('props', {}))
# YouTube chapters: 0:00 + every scene with "chapter", or a kicker like "Step 2 · Days 1 to 30"
chap = [(0.0, plan.get('intro_chapter', 'Intro'))]
for i, s in enumerate(scenes):
    k = s.get('chapter') or (s.get('props', {}).get('kicker', '').split('·', 1)[1].strip() if '·' in s.get('props', {}).get('kicker', '') else None)
    if k and i > 0: chap.append((starts[i], k))
open(f'{out}/chapters.txt', 'w').write(''.join(f'{int(t//60)}:{int(t%60):02d} {k}\n' for t, k in chap))

# 1b. word timings: whisper on each scene's voice, aligned to the script words (script spelling wins)
def norm(w): return re.sub(r'[^a-z0-9]', '', w.lower())
def esc(t): return t.replace('\\', '\\\\').replace('{', '(').replace('}', ')')
def asstime(t):
    t = max(0, t); h = int(t // 3600); m = int(t % 3600 // 60); s = t % 60
    return f'{h}:{m:02d}:{s:05.2f}'
if True:
    sys.path.insert(0, os.path.join(ROOT, 'scripts')); import words as W_
    words = []
    for i, l in enumerate(lines):
        if not l['wav']: continue
        a16 = f'{out}/tts/{i:02d}_16k.wav'
        if not os.path.exists(a16[:-4] + '.json') or os.path.getmtime(a16[:-4] + '.json') < os.path.getmtime(l['wav']):
          ff('-i', l['wav'], '-ar', '16000', '-ac', '1', a16)
          sh(['whisper-cli', '-m', WHISPER_MODEL, '-f', a16, '-ml', '1', '-sow', '-oj', '-of', a16[:-4], '-np'], capture_output=True)
        heard = W_.load(a16[:-4] + '.json'); script = l['cap'].split()
        sm = difflib.SequenceMatcher(a=[norm(x) for x in script], b=[norm(x['w']) for x in heard], autojunk=False)
        times = [None] * len(script)
        for blk in sm.get_matching_blocks():
            for k in range(blk.size): times[blk.a + k] = (heard[blk.b + k]['s'], heard[blk.b + k]['e'])
        t0, t1 = pre, l['d'] - post  # fill gaps by interpolating between known neighbours
        known = [(k, t) for k, t in enumerate(times) if t]
        for k in range(len(script)):
            if times[k]: continue
            prev = max([x for x in known if x[0] < k], default=None, key=lambda x: x[0])
            nxt = min([x for x in known if x[0] > k], default=None, key=lambda x: x[0])
            ps, pk = (prev[1][1], prev[0]) if prev else (t0, -1)
            ns, nk = (nxt[1][0], nxt[0]) if nxt else (t1, len(script))
            step = (ns - ps) / (nk - pk); times[k] = (ps + step * (k - pk - 1), ps + step * (k - pk))
        for w, (s_, e_) in zip(script, times): words.append(dict(w=w, s=starts[i] + s_, e=starts[i] + e_, scene=i))

def cue_times(i, cues, lead=0.15):
    """First time (scene-relative) each cue word is spoken in scene i, in order; None if not found."""
    ws = [w for w in words if w['scene'] == i]; out_, k0 = [], 0
    for c in cues:
        if c is None: out_.append(None); continue
        toks = [norm(x) for x in str(c).split()]; hit = None
        for k in range(k0, len(ws)):
            if all(k + j < len(ws) and norm(ws[k + j]['w']).startswith(t) for j, t in enumerate(toks)): hit = k; break
        if hit is None: print(f'  cue not found in scene {i}: {c!r}', flush=True); out_.append(None); continue
        out_.append(round(max(0.2, ws[hit]['s'] - starts[i] - lead), 2)); k0 = hit + 1
    return out_

# 1c. footage scenes: licensed stock shots cut on cue words, one grade, push-in / drift, graphic overlaid on top
sys.path.insert(0, os.path.join(ROOT, 'scripts'))
GRADE = plan.get('grade', 'eq=contrast=1.06:saturation=0.86:brightness=-0.015,'
                 'colorbalance=rs=-0.04:gs=-0.01:bs=0.05:rh=0.04:gh=0.015:bh=-0.03,vignette=angle=PI/4.6,noise=alls=7:allf=t')
BMAP = f'{out}/broll_map.json'; bmap = json.load(open(BMAP)) if os.path.exists(BMAP) else {}
DEFAULT_SCRIM = {'words': 'left' if fmt == '16x9' else 'top', 'statement': 'full'}

def probe_wh(p):
    w_, h_ = subprocess.check_output(['ffprobe', '-v', 'error', '-select_streams', 'v:0', '-show_entries', 'stream=width,height', '-of', 'csv=p=0', p]).decode().strip().split(',')[:2]
    return int(w_), int(h_)

def footage_scene(i, s, l, props, theme, name):
    from broll_search import find_clip, fetch_pick
    shots = s['shots']; d = l['d']; nf = int(round(d * fps))
    # shot boundaries: cue word if given, otherwise spread evenly between known boundaries
    at = cue_times(i, [sh_.get('at') for sh_ in shots]); at[0] = 0.0
    known = [k for k, t in enumerate(at) if t is not None] + [len(shots)]; bounds = list(at) + [d]
    for a_, b_ in zip(known, known[1:]):
        for k in range(a_ + 1, b_): bounds[k] = bounds[a_] + (bounds[b_] - bounds[a_]) * (k - a_) / (b_ - a_)
    frames = [int(round(bounds[k] * fps)) for k in range(len(shots))] + [nf]
    orient = 'landscape' if fmt == '16x9' else 'portrait'
    used = {m['id'] for m in bmap.values() if m.get('id')}
    clips = []
    for j, shot in enumerate(shots):
        dj = (frames[j + 1] - frames[j]) / fps; key = f"{i}:{j}:{shot.get('clip') or shot.get('pick') or shot.get('q')}"
        if shot.get('clip'):
            p_ = shot['clip'] if os.path.isabs(shot['clip']) else os.path.join(ROOT, shot['clip']); clips.append((p_, dj)); continue
        if key in bmap and os.path.exists(bmap[key]['path']): clips.append((bmap[key]['path'], dj)); continue
        if shot.get('pick'): p_, m_ = fetch_pick(shot['pick'], shot['q'], orient)  # chosen on the casting sheet
        else: p_, m_ = find_clip(shot['q'], orient, dj + 1.0, used)
        if not p_ and fmt == '9x16': p_, m_ = find_clip(shot['q'], 'landscape', dj + 1.0, used)  # crop a landscape clip
        if not p_:
            print(f"  no footage for scene {i} shot {j}: {shot['q']!r}; falling back to the full-frame graphic", flush=True); return False
        bmap[key] = dict(m_, path=p_); used.add(m_['id']); json.dump(bmap, open(BMAP, 'w'), indent=1); clips.append((p_, dj))
    parts_ = []
    for j, (p_, dj) in enumerate(clips):
        n_ = frames[j + 1] - frames[j]
        if n_ <= 0: continue
        sw, sh2 = probe_wh(p_); src_d = dur(p_)
        k = max(W / sw, H / sh2) * 1.10; bw = int(math.ceil(sw * k / 2) * 2)
        move = shots[j].get('move') or ['in', 'out', 'left', 'right'][(i + j) % 4]
        T = f'(t/{dj:.3f})'
        if move in ('in', 'out'):
            z = f'(1+0.07*{T})' if move == 'in' else f'(1.07-0.07*{T})'
            mv = f"scale=w='trunc({bw}*{z}/2)*2':h=-2:eval=frame,crop={W}:{H}"
        else:
            x = f"(iw-{W})*{T}" if move == 'right' else f"(iw-{W})*(1-{T})"
            mv = f"crop={W}:{H}:x='{x}':y='(ih-{H})/2'"
        whip = ",gblur=sigma=24:steps=1:enable='lt(t,0.1)'" if (j == 0 and i > 0) else ''
        off = shots[j].get('from', min(1.0, max(0.0, (src_d - dj) / 3)))
        o_ = f'{out}/shots/{i:02d}_{j:02d}.mp4'; os.makedirs(f'{out}/shots', exist_ok=True)
        # -stream_loop: a clip shorter than its slot loops instead of ending early
        ff('-stream_loop', '-1', '-ss', f'{off:.3f}', '-i', p_, '-vf', f'fps={fps},scale={bw}:-2,{mv},{GRADE}{whip},setsar=1,format=yuv420p',
           '-frames:v', str(n_), '-an', '-c:v', 'libx264', '-crf', '17', '-preset', 'veryfast', '-r', str(fps), o_)
        parts_.append(o_)
    lst_ = f'{out}/shots/{i:02d}_list.txt'; open(lst_, 'w').write(''.join(f"file '{p}'\n" for p in parts_))
    montage = f'{out}/shots/{i:02d}_montage.mp4'; ff('-f', 'concat', '-safe', '0', '-i', lst_, '-c', 'copy', montage)
    typ = s.get('type')
    if not typ or typ == 'footage':
        shutil.copy(montage, name); return True
    ov_props = dict(props, overlay=True, scrim=s.get('scrim', DEFAULT_SCRIM.get(typ, 'left' if fmt == '16x9' else 'top')))
    v = {'theme': 'dark', 'lead': s.get('lead', ''), 'emphasis': s.get('emphasis', ''), 'accent': accent, 'props': json.dumps(ov_props)}
    ov = f'{out}/shots/{i:02d}_overlay.mov'
    sh(['npx', 'hyperframes', 'render', '-c', f'compositions/{typ}.html', '--format', 'mov', '--end', f'{d:.3f}', '--fps', str(fps),
        '-o', ov, '--quiet', '--variables', json.dumps(v)], cwd=KIT, capture_output=True)
    ff('-i', montage, '-i', ov, '-filter_complex', '[1:v]format=rgba[o];[0:v][o]overlay=0:0:eof_action=repeat,format=yuv420p',
       '-frames:v', str(nf), '-c:v', 'libx264', '-crf', '17', '-preset', 'veryfast', '-r', str(fps), name)
    return True

# 2. scenes
parts = []
for i, (s, l) in enumerate(zip(scenes, lines)):
    name = f'{out}/scene_{i:02d}.mp4'; parts.append(name)
    if only is not None and i not in only and os.path.exists(name): continue
    theme = s.get('theme', 'dark'); props = dict(s.get('props', {}))
    pal = plan.get('palette', {}).get(theme)
    if pal: props.setdefault('palette', pal)
    if plan.get('glow'): props.setdefault('glow', plan['glow'])
    if 'cues' in props: props['times'] = cue_times(i, props.pop('cues'))
    if 'selectCue' in props: t_ = cue_times(i, [props.pop('selectCue')])[0]; props['selectAt'] = t_ if t_ is not None else props.get('selectAt', 1.6)
    if 'activeCue' in props: t_ = cue_times(i, [props.pop('activeCue')])[0]; props['activeAt'] = t_
    if s.get('shots') and footage_scene(i, s, l, props, theme, name):
        print('scene', i, 'footage', len(s['shots']), 'shots', '+ ' + s.get('type', '') if s.get('type') else '', f"{l['d']:.2f}s", flush=True); continue
    v = {'theme': theme, 'lead': s.get('lead', ''), 'emphasis': s.get('emphasis', ''), 'accent': accent, 'props': json.dumps(props)}
    sh(['npx', 'hyperframes', 'render', '-c', f"compositions/{s['type']}.html", '--format', 'mp4', '--end', f"{l['d']:.3f}",
        '--fps', str(fps), '-o', name, '--quiet', '--variables', json.dumps(v)], cwd=KIT, capture_output=True)
    print('scene', i, s['type'], f"{l['d']:.2f}s", flush=True)
lst = f'{out}/list.txt'; open(lst, 'w').write(''.join(f"file '{p}'\n" for p in parts))
video = f'{out}/video.mp4'; ff('-f', 'concat', '-safe', '0', '-i', lst, '-c', 'copy', video)

def sheet(src, dst):
    mids = [0] * (fmt == '9x16') + [starts[i] + lines[i]['d'] * 0.75 for i in range(len(scenes))]   # Shorts: frame 1 first
    sel = '+'.join(f'eq(n,{int(round(m*fps))})' for m in mids); cols = min(6, len(mids)); rows = math.ceil(len(mids) / cols)
    ff('-i', src, '-vf', f"select='{sel}',scale={W//4}:-1,tile={cols}x{rows}", '-frames:v', '1', '-fps_mode', 'vfr', dst)

# 3. narration track
narr = f'{out}/narration.wav'
ins, fc = [], []
for j, l in enumerate(lines):
    if l['wav']: ins += ['-i', l['wav']]
    else: ins += ['-f', 'lavfi', '-t', f"{l['d']:.3f}", '-i', 'anullsrc=r=48000:cl=stereo']
    fc.append(f'[{j}:a]')
ff(*ins, '-filter_complex', ''.join(fc) + f'concat=n={len(lines)}:v=0:a=1[a]', '-map', '[a]', narr)

ass = None
if plan.get('captions', True):
    # phrases of up to 3 words, broken at punctuation and scene edges
    groups, cur = [], []
    for k, w in enumerate(words):
        cur.append(w)
        nxt = words[k + 1] if k + 1 < len(words) else None
        if len(cur) == 3 or re.search(r'[.,!?;:]$', w['w']) or not nxt or nxt['scene'] != w['scene']: groups.append(cur); cur = []
    hi = accent.lstrip('#'); hi = f'&H00{hi[4:6]}{hi[2:4]}{hi[0:2]}&'
    y = plan.get('caption_y', 1580 if fmt == '9x16' else 960); fs = plan.get('caption_size', 76 if fmt == '9x16' else 58)
    ev = []
    for gi, g in enumerate(groups):
        nxt_s = groups[gi + 1][0]['s'] if gi + 1 < len(groups) else total
        sc_ = scenes[g[0]['scene']]; light = sc_.get('theme', 'dark') == 'light' and not sc_.get('shots')
        base = '&H002E2017&' if light else '&H00FFFFFF&'   # ink #17202e on light scenes, white on dark
        style = (r'\c' + base + r'\3c&H00FFFFFF&\bord3\shad0') if light else ''
        for k, w in enumerate(g):
            end = g[k + 1]['s'] if k + 1 < len(g) else min(w['e'] + 0.25, nxt_s)
            txt = ' '.join((r'{\c' + hi + '}' + esc(x['w']) + r'{\c' + base + '}') if x is w else esc(x['w']) for x in g)
            ev.append(f'Dialogue: 0,{asstime(w["s"])},{asstime(end)},Cap,,0,0,0,,{{\\an5\\pos({W//2},{y}){style}}}{txt}')
    ass = f'{out}/captions.ass'
    open(ass, 'w').write(f"""[Script Info]
ScriptType: v4.00+
PlayResX: {W}
PlayResY: {H}
WrapStyle: 0

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Cap,Inter,{fs},&H00FFFFFF,&H00FFFFFF,&H00301C0F,&H80000000,-1,0,0,0,100,100,0,0,1,6,2,5,60,60,0,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
""" + '\n'.join(ev) + '\n')
    json.dump(words, open(f'{out}/words.json', 'w'), indent=0)

if a.stills:
    pv = video
    if ass:
        pv = f'{out}/video_cap.mp4'; ff('-i', video, '-vf', f"subtitles='{ass}'", '-c:v', 'libx264', '-crf', '20', '-preset', 'veryfast', pv)
    sheet(pv, f'{out}/preview.png'); print('stills ->', f'{out}/preview.png'); sys.exit(0)

# 5. sfx: whoosh on every cut after the first
cues = [(starts[i], 'whoosh.wav', 0.35) for i in range(1, len(scenes))] + [(c['at'], c['file'], c.get('volume', 0.4)) for c in plan.get('sfx', [])]
ins = ['-f', 'lavfi', '-i', f'anullsrc=r=48000:cl=stereo:d={total:.3f}']; fc = []; lab = ['[0:a]']
for j, (at, f, vol) in enumerate(cues, 1):
    ins += ['-i', os.path.join(SFX, f)]; ms = int(at * 1000)
    fc.append(f'[{j}:a]aformat=sample_rates=48000:channel_layouts=stereo,volume={vol},adelay={ms}|{ms}[s{j}]'); lab.append(f'[s{j}]')
fc.append(''.join(lab) + f'amix=inputs={len(lab)}:normalize=0:duration=first[x]')
sfxw = f'{out}/sfx.wav'; ff(*ins, '-filter_complex', ';'.join(fc), '-map', '[x]', sfxw)

# 6. music bed set from measured loudness: under_db below the narration
def lufs(p):
    r = subprocess.run(['ffmpeg', '-hide_banner', '-nostats', '-i', p, '-af', 'ebur128', '-f', 'null', '-'], capture_output=True, text=True).stderr
    return float(re.findall(r'I:\s+(-?[\d.]+) LUFS', r)[-1])
mix_in = ['-i', narr, '-i', sfxw]; n = 2
if plan.get('music'):
    m = plan['music']; mf = m['file'] if os.path.isabs(m['file']) else os.path.join(ROOT, m['file'])
    bed = f'{out}/bed.wav'
    ff('-stream_loop', '-1', '-i', mf, '-t', f'{total:.3f}', '-af', f'aformat=sample_rates=48000:channel_layouts=stereo,afade=t=out:st={max(0,total-2):.2f}:d=2', bed)
    gain = (lufs(narr) - m.get('under_db', 12)) - lufs(bed)
    mix_in += ['-i', bed]; n = 3
    fc2 = f'[2:a]volume={gain:.2f}dB[m];[0:a][1:a][m]amix=inputs=3:normalize=0:duration=first[a]'
else:
    fc2 = '[0:a][1:a]amix=inputs=2:normalize=0:duration=first[a]'
aud = f'{out}/audio.wav'; ff(*mix_in, '-filter_complex', fc2, '-map', '[a]', aud)

# 7. picture + captions (captions last), loudness, export, check
master = f'{out}/master.mp4'
vf = ['-vf', f"subtitles='{ass}'"] if ass else []
ff('-i', video, '-i', aud, '-map', '0:v', '-map', '1:a', *vf, '-c:v', 'libx264', '-crf', '16', '-preset', 'medium', '-c:a', 'aac', '-b:a', '256k', '-shortest', master)
preset = 'shorts' if fmt == '9x16' else 'youtube'
sh(['python3', f'{SKILL}/loudness.py', master, '-I', '-14', '--tp', '-1', '-o', f'{out}/master_loud.mp4', '--overwrite', '--json-brief'])
sh(['python3', f'{SKILL}/export.py', f'{out}/master_loud.mp4', '--preset', preset, '-o', f'{out}/final.mp4', '--overwrite', '--json-brief'])
subprocess.run(['python3', f'{SKILL}/check.py', f'{out}/final.mp4', '--platform', preset])
if plan.get('music'):
    print(f'bed check: narration {lufs(narr):.1f} LUFS, bed after gain {lufs(bed) + gain:.1f} LUFS (target {m.get("under_db", 12)} dB under)')
sheet(f'{out}/final.mp4', f'{out}/preview.png')
print('done ->', f'{out}/final.mp4', 'preview', f'{out}/preview.png')
