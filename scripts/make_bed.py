"""Build a continuous music bed WAV of a given length from licensed tracks: each track normalised to -18 LUFS,
crossfaded (4 s), repeated as needed, trimmed, faded in and out. usage: make_bed.py <seconds> <out.wav> track1 [track2 ...]"""
import subprocess, sys, os, math, tempfile
secs=float(sys.argv[1]); out=sys.argv[2]; tracks=sys.argv[3:]
tmp=tempfile.mkdtemp()
# 1) one pass of all tracks crossfaded
fc=[]; labels=[]
for j,t in enumerate(tracks):
    fc.append(f"[{j}:a]aformat=sample_rates=48000:channel_layouts=stereo,loudnorm=I=-18:TP=-2:LRA=9[b{j}]"); labels.append(f'[b{j}]')
cur=labels[0]
for j in range(1,len(labels)):
    fc.append(f"{cur}{labels[j]}acrossfade=d=4:c1=tri:c2=tri[x{j}]"); cur=f'[x{j}]'
one=os.path.join(tmp,'one.wav')
subprocess.run(['ffmpeg','-y','-loglevel','error']+[a for t in tracks for a in ('-i',t)]+['-filter_complex',';'.join(fc)+f';{cur}anull[o]','-map','[o]',one],check=True)
d=float(subprocess.check_output(['ffprobe','-v','error','-show_entries','format=duration','-of','csv=p=0',one]).decode())
reps=max(1,math.ceil(secs/d))
# 2) repeat with crossfades between repeats, trim, fades
inputs=[]; fc=[]
for r in range(reps): inputs+=['-i',one]
cur='[0:a]'
for r in range(1,reps):
    fc.append(f"{cur}[{r}:a]acrossfade=d=4:c1=tri:c2=tri[r{r}]"); cur=f'[r{r}]'
fc.append(f"{cur}atrim=duration={secs:.3f},asetpts=N/SR/TB,afade=t=in:st=0:d=2,afade=t=out:st={max(0,secs-6):.3f}:d=6[o]")
subprocess.run(['ffmpeg','-y','-loglevel','error']+inputs+['-filter_complex',';'.join(fc),'-map','[o]',out],check=True)
print('bed',round(secs,1),'s from',len(tracks),'tracks x',reps,'->',out)
