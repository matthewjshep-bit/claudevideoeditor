"""Composite transparent ProRes graphics onto a cut in one ffmpeg pass, with a continuous music bed ducked under speech.
placement entries: {file, at, dur, name, rect?, hold?}  hold=true keeps the last frame of a shorter render up until at+dur.
usage: composite.py <cut.mp4> <placement.json> <renders_dir> <out.mp4> [--bed track1 --bed track2 ...] [--bed-db -22] [--duck-db 8]
       [--extra file:at:dur] [--dry-run]
Music: the --bed tracks are concatenated with crossfades, looped to the cut's length, faded in/out, set to --bed-db (dBFS gain
applied after normalising each track to -18 LUFS), then ducked by --duck-db whenever speech is present (sidechain compressor)."""
import json, subprocess, sys, os, argparse
ap=argparse.ArgumentParser(); ap.add_argument('cut'); ap.add_argument('placement'); ap.add_argument('renders'); ap.add_argument('out')
ap.add_argument('--bed',action='append',default=[],help='music track(s) for the continuous bed, in order')
ap.add_argument('--bed-db',type=float,default=-9.0,help='gain on the -18 LUFS-normalised bed before ducking (default -9 => about -27 LUFS under speech)')
ap.add_argument('--duck-db',type=float,default=7.0,help='extra attenuation while speech is present')
ap.add_argument('--extra',action='append',default=[],help='file:at:dur extra layers')
ap.add_argument('--bed-only',action='store_true',help='write only the ducked bed as a wav (for measuring its level)'); ap.add_argument('--dry-run',action='store_true'); ap.add_argument('--preset',default='medium'); ap.add_argument('--crf',default='18')
a=ap.parse_args()
plan=json.load(open(a.placement))
for e in a.extra:
    f,at,d=e.split(':'); plan.append(dict(file=f,at=float(at),dur=float(d),name=f))
missing=[p['file'] for p in plan if not os.path.exists(os.path.join(a.renders,p['file']))]
if missing: print('MISSING layers:',missing)
plan=[p for p in plan if os.path.exists(os.path.join(a.renders,p['file']))]
dur=float(subprocess.check_output(['ffprobe','-v','error','-show_entries','format=duration','-of','csv=p=0',a.cut]).decode().strip())
cmd=['ffmpeg','-y','-loglevel','error','-stats','-i',a.cut]
fc=[]; last='[0:v]'
for i,p in enumerate(plan,1):
    cmd+=['-itsoffset',f"{p['at']:.3f}",'-i',os.path.join(a.renders,p['file'])]
    end=p['at']+p['dur']
    fc.append(f"[{i}:v]format=rgba,trim=duration={p['dur']:.3f},setpts=PTS-STARTPTS+{p['at']:.3f}/TB[l{i}]")
    eof='repeat' if p.get('hold') else 'pass'   # hold: a short render whose last frame stays up for the whole dur
    fc.append(f"{last}[l{i}]overlay=eof_action={eof}:format=auto:enable='between(t,{p['at']:.3f},{end:.3f})'[v{i}]"); last=f'[v{i}]'
fc.append(f"{last}format=yuv420p[vout]")
ai=len(plan)+1
if a.bed:
    # the bed is built first as one WAV (scripts/make_bed.py), then ducked under speech and mixed
    bedwav=os.path.splitext(a.out)[0]+'_bed.wav'
    subprocess.run([sys.executable,os.path.join(os.path.dirname(os.path.abspath(__file__)),'make_bed.py'),f'{dur:.3f}',bedwav]+a.bed,check=True)
    cmd+=['-i',bedwav]
    ratio=max(1.5, 10**(a.duck_db/20))
    if a.bed_only:
        afc=f"[{ai}:a]volume={a.bed_db}dB[bed];[bed][0:a]sidechaincompress=threshold=0.02:ratio={ratio:.1f}:attack=60:release=600:makeup=1:level_sc=1[ducked]"
        cmd=['ffmpeg','-y','-loglevel','error','-i',a.cut,'-i',bedwav,'-filter_complex',afc.replace(f'[{ai}:a]','[1:a]'),'-map','[ducked]','-vn',a.out]
        print('bed-only ->',a.out); subprocess.run(cmd,check=True); sys.exit()
    fc.append(f"[{ai}:a]volume={a.bed_db}dB[bed]")
    fc.append("[0:a]asplit=2[sp][key]")
    fc.append(f"[bed][key]sidechaincompress=threshold=0.02:ratio={ratio:.1f}:attack=60:release=600:makeup=1:level_sc=1[ducked]")
    fc.append("[sp][ducked]amix=inputs=2:normalize=0:duration=first[aout]")
else:
    fc.append("[0:a]anull[aout]")
cmd+=['-filter_complex',';'.join(fc),'-map','[vout]','-map','[aout]','-c:v','libx264','-preset',a.preset,'-crf',a.crf,'-pix_fmt','yuv420p','-g','48','-c:a','aac','-b:a','192k','-movflags','+faststart',a.out]
print(len(plan),'layers, duration',dur,'bed tracks',len(a.bed))
if a.dry_run: print(' '.join(cmd)[:4000]); sys.exit()
subprocess.run(cmd,check=True)
