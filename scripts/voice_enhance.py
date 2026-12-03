"""Voice enhancement for Zoom dialogue: denoise, de-mud, presence, de-ess, compress. Video is stream-copied.
usage: voice_enhance.py in.mp4 out.mp4 [--strength light|normal|strong] [--denoiser auto|afftdn|deepfilter]
       voice_enhance.py person.m4a out.wav ...        (works on a per-participant audio file too)

Chain (order matters):
  1. highpass 75 Hz           rumble, desk knocks, HVAC
  2. denoise                  DeepFilterNet 3 when `deep-filter` (or python deepfilternet_rs) is installed, else
                              ffmpeg afftdn with noise tracking. Zoom already suppresses noise, so 'light' is default.
  3. EQ                       -2.5 dB at 300 Hz (boxy laptop mics), +2 dB at 3.2 kHz (intelligibility), -1.5 dB at 6.5 kHz
  4. deesser                  sibilance the presence lift exposes
  5. acompressor 3:1          evens out leaning toward / away from the mic
  6. lowpass 15 kHz, alimiter -1.5 dBFS       safety only; final loudness is set later by loudness.py (-14 LUFS)
Prints noise floor and loudness before and after. Run it on the CUT (so the music bed ducks against clean voice),
before composite.py. Never on music or the final master.
"""
import argparse, subprocess, shutil, os, re, tempfile, importlib.util
ap = argparse.ArgumentParser(); ap.add_argument('inp'); ap.add_argument('out')
ap.add_argument('--strength', default='light', choices=['light', 'normal', 'strong'])
ap.add_argument('--denoiser', default='auto', choices=['auto', 'afftdn', 'deepfilter'])
a = ap.parse_args()
NR = dict(light=8, normal=14, strong=22)[a.strength]
has_df = bool(shutil.which('deep-filter')) or importlib.util.find_spec('deepfilternet_rs') is not None
use_df = a.denoiser == 'deepfilter' or (a.denoiser == 'auto' and has_df)
if a.denoiser == 'deepfilter' and not has_df: raise SystemExit('deep-filter not installed; use --denoiser afftdn')
video = a.out.lower().endswith(('.mp4', '.mov', '.mkv'))
tmp = tempfile.mkdtemp()
src = a.inp
if use_df:   # DeepFilterNet wants 48 kHz WAV
    w = os.path.join(tmp, 'in48.wav'); subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', a.inp, '-vn', '-ac', '1', '-ar', '48000', w], check=True)
    dn = os.path.join(tmp, 'dn.wav')
    if shutil.which('deep-filter'):
        subprocess.run(['deep-filter', '--atten-lim', str(NR * 2), '-o', tmp, w], check=True); dn = os.path.join(tmp, 'in48.wav') if not os.path.exists(dn) else dn
        dn = os.path.join(tmp, os.path.basename(w)) if os.path.exists(os.path.join(tmp, os.path.basename(w))) else dn
    else:
        import deepfilternet_rs as dfr  # noqa
        raise SystemExit('python deepfilternet_rs found: call its CLI per its README, then re-run with --denoiser afftdn on the result')
    src = dn
den = '' if use_df else f'afftdn=nr={NR}:nf=-42:tn=1,'
af = (f'highpass=f=75,{den}equalizer=f=300:t=q:w=1.2:g=-2.5,equalizer=f=3200:t=q:w=1.4:g=2,'
      f'equalizer=f=6500:t=q:w=2:g=-1.5,deesser=i=0.35:m=0.5:f=0.5,'
      f'acompressor=threshold=-22dB:ratio=3:attack=8:release=120:makeup=2.5,lowpass=f=15000,alimiter=limit=0.84:level=false')
if video:
    cmd = ['ffmpeg', '-v', 'error', '-y', '-i', a.inp] + (['-i', src] if src != a.inp else []) + \
          ['-map', '0:v', '-map', f'{1 if src != a.inp else 0}:a', '-af', af, '-c:v', 'copy', '-c:a', 'aac', '-b:a', '256k', '-ar', '48000', a.out]
else:
    cmd = ['ffmpeg', '-v', 'error', '-y', '-i', src, '-af', af, '-ar', '48000', a.out]
subprocess.run(cmd, check=True)
def meas(f):
    o = subprocess.run(['ffmpeg', '-hide_banner', '-i', f, '-map', '0:a', '-af', 'astats=reset=0:measure_overall=Noise_floor+RMS_level,ebur128', '-f', 'null', '-'], capture_output=True, text=True).stderr
    nf = re.findall(r'Noise floor dB: (-?[\d.]+)', o); I = re.findall(r'I:\s+(-?[\d.]+) LUFS', o)
    return (float(nf[-1]) if nf else None, float(I[-1]) if I else None)
b, c = meas(a.inp), meas(a.out)
print(f"denoiser {'deepfilter' if use_df else 'afftdn nr=' + str(NR)}; noise floor {b[0]} -> {c[0]} dB; loudness {b[1]} -> {c[1]} LUFS; wrote {a.out}")
