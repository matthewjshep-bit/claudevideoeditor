"""Build a reel-style vertical short from an edit plan (see .claude/skills/reel-style/references/edit-plan.md).
usage: build_reel.py plan.json out_dir   (run inside projects/<slug>/; paths in the plan are relative to it)
Scenes are contiguous ranges of the raw clip. aroll scenes are a face-centred 9:16 punch-in of the raw video with
optional cinematic text; every other scene renders a reel-kit composition (top text + centre visual) with the speaker
composited into the bottom zone (matted alpha clip when available, otherwise a fade-masked crop).
House rules from docs/shorts-playbook.md are enforced before anything renders: 45 s limit, an opening face shot of 3 s
or more carrying the headline (complete on frame 1), word-by-word captions on. "waive": {"length"|"hook": "why"} skips one."""
import json, os, sys, subprocess, math, shutil, re
KIT=os.path.expanduser('~/ClaudeVideoEditor/assets/reel-kit'); SFX=os.path.expanduser('~/ClaudeVideoEditor/assets/sfx')
SCRIPTS=os.path.dirname(os.path.abspath(__file__)); PY=os.path.expanduser('~/.local/share/video-ml/bin/python')
plan=json.load(open(sys.argv[1])); out=sys.argv[2]; os.makedirs(out,exist_ok=True)
raw=plan['raw']; matted=plan.get('matted'); fps=plan.get('fps',30); accent=plan.get('accent','#E5322D')
sc=plan['scenes']; T0=sc[0]['from']; T1=sc[-1]['to']
for a,b in zip(sc,sc[1:]):
    assert abs(a['to']-b['from'])<0.01, f"scenes must be contiguous: {a['to']} vs {b['from']}"
sys.path.insert(0,SCRIPTS)
from shorts_check import length_problem
waive=plan.get('waive',{}); problems=[length_problem(T1-T0,waive)]
if not waive.get('hook'):
    h=sc[0]; hd=h['to']-h['from']
    if h['type']!='aroll' or not (h.get('lead') or h.get('emphasis')): problems.append('scene 0 must be "aroll" with the headline in lead/emphasis: a face plus the promise on frame 1')
    elif hd<3: problems.append(f'scene 0 is {hd:.1f} s: the headline must hold for 3 s or more')
    if not any(s['type']!='aroll' and s['from']-T0<10 for s in sc): problems.append('no proof scene starts in the first 10 s')
if any(problems): sys.exit('not building:\n  '+'\n  '.join(p for p in problems if p))
captions=plan.get('captions',True)
def sh(cmd): subprocess.run(cmd,check=True)
def ff(*args): sh(['ffmpeg','-y','-loglevel','error']+list(args))
# 1. voice
voice=f'{out}/voice.wav'; ff('-ss',f'{T0:.3f}','-to',f'{T1:.3f}','-i',raw,'-vn','-ac','2','-ar','48000',voice)
# 2. face centre of the whole passage
seg=f'{out}/seg.mp4'; ff('-ss',f'{T0:.3f}','-to',f'{T1:.3f}','-i',raw,'-an','-c:v','libx264','-crf','20','-preset','veryfast',seg)
sh([PY,'-I',f'{SCRIPTS}/face_map.py',seg,f'{out}/faces.json','--fps','2'])
fm=json.load(open(f'{out}/faces.json')); cx=[f['x']+f['w']/2 for o in fm for f in o['faces']]
CX=sum(cx)/len(cx) if cx else plan.get('focus_x',0.5)
chins=sorted(f['y']+f['h'] for o in fm for f in o['faces']); CHIN=min(1.0,chins[int(len(chins)*.95)]) if chins else 0.8   # low end of the chin, for punches and captions
# speaker fade mask for the fallback (no matte)
mask=f'{out}/mask.png'; ff('-f','lavfi','-i','color=c=white:s=1080x864:d=1,format=gray','-vf',"geq=lum='if(lt(Y,220),255*Y/220,255)'",'-frames:v','1',mask)
parts=[]; cues=[]
for i,s in enumerate(sc):
    d=s['to']-s['from']; name=f'{out}/scene{i:02d}'; typ=s['type']
    lead=s.get('lead',''); emph=s.get('emphasis','')
    if typ=='aroll':
        punch=plan.get('punch',1.06) if (sum(1 for x in sc[:i] if x['type']=='aroll')%2==1) else 1.0
        w=int(608/punch)//2*2; h=int(1080/punch)//2*2; x=int(max(0,min(1920-w, CX*1920-w/2))); y=int(min(1080-h,CHIN*(1080-h)))   # same ratio in both directions; the chin stays put
        base=f'{name}_base.mp4'
        fit=plan.get('aroll_fit')   # {"scale":0.8,"y":190}: a speaker who sits close to the camera, shown smaller over a blurred fill, so headline and captions clear the face
        if fit:
            fh=int(1920*fit['scale'])//2*2; fw=int(608/fit['scale'])//2*2; fx=int(max(0,min(1920-fw,CX*1920-fw/2))); fy=fit['y']; fm_=f'{out}/fitmask.png'
            ff('-f','lavfi','-i',f'color=c=white:s=1080x{fh}:d=1,format=gray','-vf',f"geq=lum='255*min(1,min(Y/90,({fh}-Y)/110))'",'-frames:v','1',fm_)
            ff('-ss',f"{s['from']:.3f}",'-to',f"{s['to']:.3f}",'-i',raw,'-loop','1','-i',fm_,'-an','-filter_complex',f'[0:v]crop={fw}:1080:{fx}:0,fps={fps},split[a][b];[a]scale=1080:1920,gblur=sigma=50,eq=brightness=-0.12[bg];[b]scale=1080:{fh},format=rgba[f];[1:v]format=gray[m];[f][m]alphamerge[fg];[bg][fg]overlay=0:{fy}:shortest=1,format=yuv420p','-c:v','libx264','-crf','17','-preset','fast',base)
        else:
            ff('-ss',f"{s['from']:.3f}",'-to',f"{s['to']:.3f}",'-i',raw,'-an','-vf',f'crop={w}:{h}:{x}:{y},scale=1080:1920,fps={fps}','-c:v','libx264','-crf','17','-preset','fast',base)
        if lead or emph:
            ov=f'{name}_text.mov'
            subprocess.run(['npx','hyperframes','render','-c','compositions/aroll-text.html','--format','mov','--end',f'{d:.3f}','--fps',str(fps),'-o',os.path.abspath(ov),'--quiet','--variables',json.dumps({'lead':lead,'emphasis':emph,'accent':accent,'props':json.dumps(dict({'instant':i==0},**({'shade':plan['shade']} if plan.get('shade') else {})))})],cwd=KIT,check=True,capture_output=True)
            ff('-i',base,'-i',ov,'-filter_complex','[1:v]format=rgba[t];[0:v][t]overlay=0:0:eof_action=pass,format=yuv420p','-c:v','libx264','-crf','17','-preset','fast',f'{name}.mp4')
        else: shutil.copy(base,f'{name}.mp4')
        cues.append((s['from']-T0,'snap.wav',0.45))
    else:
        bg=f'{name}_bg.mp4'
        vars_={'theme':s.get('theme','dark'),'lead':lead,'emphasis':emph,'accent':accent,'props':json.dumps(dict({'capzone':bool(captions),'instant':i==0},**s.get('props',{})))}
        subprocess.run(['npx','hyperframes','render','-c',f'compositions/{typ}.html','--format','mp4','--end',f'{d:.3f}','--fps',str(fps),'-o',os.path.abspath(bg),'--quiet','--variables',json.dumps(vars_)],cwd=KIT,check=True,capture_output=True)
        # speaker band: crop 1350x1080 around the face, scale to 1080x864, bottom of frame
        x=int(max(0,min(1920-1350, CX*1920-675)))
        if matted:
            ff('-i',bg,'-ss',f"{s['from']:.3f}",'-to',f"{s['to']:.3f}",'-i',matted,'-filter_complex',f'[1:v]format=rgba,crop=1350:1080:{x}:0,scale=1080:864,fps={fps}[sp];[0:v][sp]overlay=0:1056:eof_action=pass,format=yuv420p','-c:v','libx264','-crf','17','-preset','fast',f'{name}.mp4')
        else:
            ff('-i',bg,'-ss',f"{s['from']:.3f}",'-to',f"{s['to']:.3f}",'-i',raw,'-i',mask,'-filter_complex',f'[1:v]crop=1350:1080:{x}:0,scale=1080:864,fps={fps},format=rgba[c];[2:v]format=gray,scale=1080:864[m];[c][m]alphamerge[sp];[0:v][sp]overlay=0:1056:eof_action=pass,format=yuv420p','-c:v','libx264','-crf','17','-preset','fast',f'{name}.mp4')
        cues.append((s['from']-T0,'whoosh.wav',0.45))
    parts.append(f'{name}.mp4'); print('scene',i,typ,round(d,2),'s',flush=True)
# 3. concat video
lst=f'{out}/list.txt'; open(lst,'w').write(''.join(f"file '{os.path.abspath(p)}'\n" for p in parts))
video=f'{out}/video.mp4'; ff('-f','concat','-safe','0','-i',lst,'-c','copy',video)
total=T1-T0
# 4. sfx
if plan.get('auto_sfx',True): sfx=cues+[(c['at'],c['file'],c.get('volume',0.4)) for c in plan.get('sfx',[])]
else: sfx=[(c['at'],c['file'],c.get('volume',0.4)) for c in plan.get('sfx',[])]
sfx=[c for c in sfx if 0<=c[0]<total]
inputs=['-f','lavfi','-i',f'anullsrc=r=48000:cl=stereo:d={total:.3f}']; fc=[]; labels=['[0:a]']
for j,(at,f,v) in enumerate(sfx,1):
    inputs+=['-i',os.path.join(SFX,f)]; ms=int(at*1000)
    fc.append(f'[{j}:a]aformat=sample_rates=48000:channel_layouts=stereo,volume={v},adelay={ms}|{ms}[s{j}]'); labels.append(f'[s{j}]')
fc.append(''.join(labels)+f'amix=inputs={len(labels)}:normalize=0:duration=first[sfx]')
sfxw=f'{out}/sfx.wav'; ff(*inputs,'-filter_complex',';'.join(fc),'-map','[sfx]',sfxw)
# 4b. captions: whisper words on the passage, placed by scene. Animation scenes: above the speaker's head. Face scenes: under the chin.
ass=None
if captions:
    from captions import write_ass
    import words as W_
    v16=f'{out}/voice16k.wav'; ff('-i',voice,'-ar','16000','-ac','1',v16)
    sh(['whisper-cli','-m',os.path.expanduser('~/models/ggml-small.en.bin'),'-f',v16,'-ml','1','-sow','-oj','-of',f'{out}/voice16k','-np','--prompt',plan.get('caption_prompt','Claude Code, GoHighLevel, Runware, Hormozi, Shep Flips.')])
    ws=[w for w in W_.load(f'{out}/voice16k.json') if re.search(r'\w',w['w'])]; fixes=plan.get('caption_fixes',{})
    for w in ws:
        for a_,b_ in fixes.items(): w['w']=re.sub(rf'\b{re.escape(a_)}\b',b_,w['w'])
    for a_,b_ in plan.get('caption_phrases',{}).items():   # misheard phrases: the replacement words share the span evenly
        key=[re.sub(r"[^\w%$']",'',x.lower()) for x in a_.split()]; toks=[re.sub(r"[^\w%$']",'',w['w'].lower()) for w in ws]
        for i in range(len(ws)-len(key),-1,-1):
            if toks[i:i+len(key)]==key:
                t0,t1,nw=ws[i]['s'],ws[i+len(key)-1]['e'],b_.split(); st=(t1-t0)/len(nw)
                ws[i:i+len(key)]=[dict(ws[i],w=x,s=t0+k*st,e=t0+(k+1)*st) for k,x in enumerate(nw)]
    def scene_at(t): return next((s for s in reversed(sc) if s['from']-T0<=t+0.05),sc[0])
    ya,yb=plan.get('caption_y',[max(1620,min(1740,int(CHIN*1920)+50)),1235])   # face scenes, animation scenes
    ass=f'{out}/captions.ass'
    gs=write_ass(ws,ass,lambda t: ya if scene_at(t)['type']=='aroll' else yb,breaks=[s['from']-T0 for s in sc[1:]])
    open(f'{out}/captions.txt','w').write('\n'.join(' '.join(w['w'] for w in g) for g in gs)+'\n')
# 5. mix voice + sfx (+ music), loudness, export
mix_in=['-i',voice,'-i',sfxw]; mix='[0:a][1:a]'; n=2
if plan.get('music'):
    mix_in+=['-stream_loop','-1','-i',plan['music']['file']]; fc2=f"[2:a]aformat=sample_rates=48000:channel_layouts=stereo,volume={plan['music'].get('volume',0.08)},atrim=duration={total:.3f}[m];[0:a][1:a][m]amix=inputs=3:normalize=0:duration=first[a]"
else: fc2='[0:a][1:a]amix=inputs=2:normalize=0:duration=first[a]'
master=f'{out}/master.mp4'
aud=f'{out}/audio.wav'; ff(*mix_in,'-filter_complex',fc2,'-map','[a]',aud)
vcodec=['-vf',f"subtitles='{ass}'",'-c:v','libx264','-crf','16','-preset','medium'] if ass else ['-c:v','copy']
ff('-i',video,'-i',aud,'-map','0:v','-map','1:a',*vcodec,'-c:a','aac','-b:a','192k','-shortest',master)
S=os.path.expanduser('~/.claude/skills/ffmpeg-skill/scripts')
sh(['python3',f'{S}/loudness.py',master,'-I','-14','--tp','-1','-o',f'{out}/master_loud.mp4','--overwrite','--json-brief'])
sh(['python3',f'{S}/export.py',f'{out}/master_loud.mp4','--preset','shorts','-o',f'{out}/final.mp4','--overwrite','--json-brief'])
subprocess.run(['python3',f'{S}/check.py',f'{out}/final.mp4','--platform','shorts'])
# 5b. captions against faces, measured on the finished picture
if ass:
    sh([PY,'-I',f'{SCRIPTS}/face_map.py',video,f'{out}/faces_final.json','--fps','2'])
    hits=[]
    for o in json.load(open(f'{out}/faces_final.json')):
        if any(abs(o['t']-(s['from']-T0))<0.3 for s in sc[1:]): continue   # samples are 0.5 s apart: at a cut they may show the other scene
        y=(ya if scene_at(o['t'])['type']=='aroll' else yb)/1920
        if any(w['s']<=o['t']<=w['e']+0.25 for w in ws) and any(f['y']<y+36/1920 and f['y']+f['h']>y-36/1920 for f in o['faces']): hits.append(o['t'])
    print('captions over a face: '+(f'{len(hits)} samples at {hits[:8]} s -> set "caption_y" or use an animation scene there' if hits else 'none'))
    print('proofread',f'{out}/captions.txt','(fix names with "caption_fixes")')
# 6. preview sheet: frame 1, then the midpoint of each scene
mids=[0]+[(s['from']-T0)+(s['to']-s['from'])/2 for s in sc]
sel='+'.join(f"eq(n,{int(round(m*fps))})" for m in mids)
cols=min(6,len(mids)); rows=math.ceil(len(mids)/cols)
ff('-i',f'{out}/final.mp4','-vf',f"select='{sel}',scale=270:-1,tile={cols}x{rows}",'-frames:v','1','-vsync','vfr',f'{out}/preview.png')
print('done ->',f'{out}/final.mp4','preview',f'{out}/preview.png')
