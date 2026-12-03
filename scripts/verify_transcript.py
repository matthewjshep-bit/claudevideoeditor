"""Transcribe a finished video with whisper.cpp and flag banned terms. usage: verify_transcript.py video.mp4 banned.txt out.txt"""
import subprocess, sys, os, re, tempfile
video, banned_file, out = sys.argv[1:4]
tmp = tempfile.mkdtemp()
wav = os.path.join(tmp, 'a.wav')
subprocess.run(['ffmpeg','-y','-loglevel','error','-i',video,'-ac','1','-ar','16000','-vn',wav],check=True)
subprocess.run([os.path.expanduser('~/.local/bin/whisper-cli'),'-m',os.path.expanduser('~/models/ggml-small.en.bin'),'-f',wav,'-otxt','-of',os.path.join(tmp,'t'),'-np'],check=True,capture_output=True)
subprocess.run([os.path.expanduser('~/.local/bin/whisper-cli'),'-m',os.path.expanduser('~/models/ggml-small.en.bin'),'-f',wav,'-osrt','-of',os.path.join(tmp,'t'),'-np'],check=True,capture_output=True)
srt=open(os.path.join(tmp,'t.srt')).read()
open(out,'w').write(srt)
terms=[l.strip() for l in open(banned_file) if l.strip() and not l.startswith('#')]
blocks=re.split(r'\n\n+', srt.strip())
hits=0
for b in blocks:
    lines=b.split('\n')
    if len(lines)<3: continue
    text=' '.join(lines[2:])
    for t in terms:
        if re.search(t, text, re.I):
            hits+=1; print('HIT', t, '|', lines[1], '|', text)
print('checked',len(blocks),'cues;',hits,'hits')
