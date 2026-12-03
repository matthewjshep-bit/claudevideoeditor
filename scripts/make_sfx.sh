#!/bin/zsh
# Synthesise a rights-free SFX kit with ffmpeg (no downloads). usage: make_sfx.sh <out_dir>
set -e; O=${1:-assets/sfx}; mkdir -p $O
F(){ ffmpeg -y -loglevel error "$@"; }
# whoosh: filtered noise sweep, 0.45 s
F -f lavfi -i "anoisesrc=c=pink:r=48000:a=0.8:d=0.45" -af "bandpass=f=900:w=800,afade=t=in:st=0:d=0.08,afade=t=out:st=0.2:d=0.25,volume=0.9" $O/whoosh.wav
# snap: short click + low thump, 0.12 s
F -f lavfi -i "sine=f=180:d=0.12" -f lavfi -i "anoisesrc=c=white:r=48000:a=0.5:d=0.03" -filter_complex "[0:a]afade=t=out:st=0.02:d=0.1[a];[1:a]highpass=f=3000[b];[a][b]amix=inputs=2:normalize=0,volume=0.9" $O/snap.wav
# pop: pitched blip, 0.09 s
F -f lavfi -i "sine=f=720:d=0.09" -af "afade=t=in:st=0:d=0.005,afade=t=out:st=0.02:d=0.07,volume=0.7" $O/pop.wav
# click: 15 ms tick
F -f lavfi -i "anoisesrc=c=white:r=48000:a=0.7:d=0.015" -af "highpass=f=4000,afade=t=out:st=0.003:d=0.012,volume=0.8" $O/click.wav
# type: 25 ms key
F -f lavfi -i "anoisesrc=c=white:r=48000:a=0.5:d=0.025" -af "bandpass=f=2500:w=1500,afade=t=out:st=0.005:d=0.02,volume=0.6" $O/type.wav
# riser: rising sweep 0.9 s
F -f lavfi -i "sine=f=200:d=0.9" -af "asetrate=48000*1.0,aformat=sample_rates=48000,afade=t=in:st=0:d=0.3,afade=t=out:st=0.7:d=0.2,volume=0.5" $O/riser_base.wav
F -f lavfi -i "anoisesrc=c=pink:r=48000:a=0.6:d=0.9" -i $O/riser_base.wav -filter_complex "[0:a]lowpass=f=400,afade=t=in:st=0:d=0.6,afade=t=out:st=0.7:d=0.2[n];[n][1:a]amix=inputs=2:normalize=0,volume=0.8" $O/riser.wav; rm -f $O/riser_base.wav
# ding: bell 0.7 s (two partials)
F -f lavfi -i "sine=f=1318:d=0.7" -f lavfi -i "sine=f=2637:d=0.7" -filter_complex "[0:a]afade=t=out:st=0.05:d=0.65[a];[1:a]volume=0.3,afade=t=out:st=0.02:d=0.4[b];[a][b]amix=inputs=2:normalize=0,volume=0.6" $O/ding.wav
# cash: two quick coin-like clicks, 0.25 s
F -f lavfi -i "sine=f=2200:d=0.06" -f lavfi -i "sine=f=2900:d=0.06" -filter_complex "[0:a]afade=t=out:st=0.01:d=0.05[a];[1:a]adelay=110|110,afade=t=out:st=0.01:d=0.05[b];[a][b]amix=inputs=2:normalize=0,apad=whole_dur=0.25,volume=0.6" $O/cash.wav
ls -la $O | awk '{print $5,$9}'
