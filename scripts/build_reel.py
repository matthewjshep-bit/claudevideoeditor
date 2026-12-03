"""Build a reel-style vertical short from an edit plan (see .claude/skills/reel-style/references/edit-plan.md).
usage: build_reel.py plan.json out_dir   (run inside projects/<slug>/; paths in the plan are relative to it)
Scenes are contiguous ranges of the raw clip. aroll scenes are a face-centred 9:16 punch-in of the raw video with
optional cinematic text; every other scene renders a reel-kit composition (top text + centre visual) with the speaker
composited into the bottom zone (matted alpha clip when available, otherwise a fade-masked crop)."""
import json, os, sys, subprocess, math, shutil
KIT=os.path.expanduser('~/ClaudeVideoEditor/assets/reel-kit'); SFX=os.path.expanduser('~/ClaudeVideoEditor/assets/sfx')
SCRIPTS=os.path.dirname(os.path.abspath(__file__)); PY=os.path.expanduser('~/.local/share/video-ml/bin/python')
plan=json.load(open(sys.argv[1])); out=sys.argv[2]; os.makedirs(out,exist_ok=True)
raw=plan['raw']; matted=plan.get('matted'); fps=plan.get('fps',30); accent=plan.get('accent','#E5322D')
sc=plan['scenes']; T0=sc[0]['from']; T1=sc[-1]['to']
for a,b in zip(sc,sc[1:]):
    assert abs(a['to']-b['from'])<0.01, f"scenes must be contiguous: {a['to']} vs {b['from']}"
def sh(cmd): subprocess.run(cmd,check=True)
def ff(*args): sh(['ffmpeg','-y','-loglevel','error']+list(args))
# 1. voice
voice=f'{out}/voice.wav'; ff('-ss',f'{T0:.3f}','-to',f'{T1:.3f}','-i',raw,'-vn','-ac','2','-ar','48000',voice)
# 2. face centre of the whole passage
seg=f'{out}/seg.mp4'; ff('-ss',f'{T0:.3f}','-to',f'{T1:.3f}','-i',raw,'-an','-c:v','libx264','-crf','20','-preset','veryfast',seg)
sh([PY,'-I',f'{SCRIPTS}/face_map.py',seg,f'{out}/faces.json','--fps','2'])
fm=json.load(open(f'{out}/faces.json')); cx=[f['x']+f['w']/2 for o in fm for f in o['faces']]
CX=sum(cx)/len(cx) if cx else plan.get('focus_x',0.5)
# speaker fade mask for the fallback (no matte)
mask=f'{out}/mask.png'; ff('-f','lavfi','-i','color=c=white:s=1080x864:d=1,format=gray','-vf',"geq=lum='if(lt(Y,220),255*Y/220,255)'",'-frames:v','1',mask)
parts=[]; cues=[]
for i,s in enumerate(sc):
    d=s['to']-s['from']; name=f'{out}/scene{i:02d}'; typ=s['type']
    lead=s.get('lead',''); emph=s.get('emphasis','')
    if typ=='aroll':
        punch=1.12 if (sum(1 for x in sc[:i] if x['type']=='aroll')%2==1) else 1.0
        w=int(608/punch); x=int(max(0,min(1920-w, CX*1920-w/2)))
        base=f'{name}_base.mp4'
        ff('-ss',f"{s['from']:.3f}",'-to',f"{s['to']:.3f}",'-i',raw,'-an','-vf',f'crop={w}:1080:{x}:0,scale=1080:1920,fps={fps}','-c:v','libx264','-crf','17','-preset','fast',base)
        if lead or emph:
            ov=f'{name}_text.mov'
            subprocess.run(['npx','hyperframes','render','-c','compositions/aroll-text.html','--format','mov','--end',f'{d:.3f}','--fps',str(fps),'-o',os.path.abspath(ov),'--quiet','--variables',json.dumps({'lead':lead,'emphasis':emph,'accent':accent})],cwd=KIT,check=True,capture_output=True)
            ff('-i',base,'-i',ov,'-filter_complex','[1:v]format=rgba[t];[0:v][t]overlay=0:0:eof_action=pass,format=yuv420p','-c:v','libx264','-crf','17','-preset','fast',f'{name}.mp4')
        else: shutil.copy(base,f'{name}.mp4')
        cues.append((s['from']-T0,'snap.wav',0.45))
    else:
        bg=f'{name}_bg.mp4'
        vars_={'theme':s.get('theme','dark'),'lead':lead,'emphasis':emph,'accent':accent,'props':json.dumps(s.get('props',{}))}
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
# 5. mix voice + sfx (+ music), loudness, export
mix_in=['-i',voice,'-i',sfxw]; mix='[0:a][1:a]'; n=2
if plan.get('music'):
    mix_in+=['-stream_loop','-1','-i',plan['music']['file']]; fc2=f"[2:a]aformat=sample_rates=48000:channel_layouts=stereo,volume={plan['music'].get('volume',0.08)},atrim=duration={total:.3f}[m];[0:a][1:a][m]amix=inputs=3:normalize=0:duration=first[a]"
else: fc2='[0:a][1:a]amix=inputs=2:normalize=0:duration=first[a]'
master=f'{out}/master.mp4'
aud=f'{out}/audio.wav'; ff(*mix_in,'-filter_complex',fc2,'-map','[a]',aud)
ff('-i',video,'-i',aud,'-map','0:v','-map','1:a','-c:v','copy','-c:a','aac','-b:a','192k','-shortest',master)
S=os.path.expanduser('~/.claude/skills/ffmpeg-skill/scripts')
sh(['python3',f'{S}/loudness.py',master,'-I','-14','--tp','-1','-o',f'{out}/master_loud.mp4','--overwrite','--json-brief'])
sh(['python3',f'{S}/export.py',f'{out}/master_loud.mp4','--preset','shorts','-o',f'{out}/final.mp4','--overwrite','--json-brief'])
subprocess.run(['python3',f'{S}/check.py',f'{out}/final.mp4','--platform','shorts'])
# 6. preview sheet: midpoint of each scene
mids=[(s['from']-T0)+(s['to']-s['from'])/2 for s in sc]
sel='+'.join(f"eq(n,{int(round(m*fps))})" for m in mids)
cols=min(6,len(sc)); rows=math.ceil(len(sc)/cols)
ff('-i',f'{out}/final.mp4','-vf',f"select='{sel}',scale=270:-1,tile={cols}x{rows}",'-frames:v','1','-vsync','vfr',f'{out}/preview.png')
print('done ->',f'{out}/final.mp4','preview',f'{out}/preview.png')
