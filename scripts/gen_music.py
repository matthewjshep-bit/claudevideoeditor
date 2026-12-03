"""Generate royalty-free music beds locally with facebook/musicgen-small. Usage: python gen_music.py out_dir"""
import sys, os, torch, numpy as np, soundfile as sf
from transformers import AutoProcessor, MusicgenForConditionalGeneration
out = sys.argv[1]; os.makedirs(out, exist_ok=True)
dev = "mps" if torch.backends.mps.is_available() else "cpu"
proc = AutoProcessor.from_pretrained("facebook/musicgen-small")
model = MusicgenForConditionalGeneration.from_pretrained("facebook/musicgen-small").to(dev)
sr = model.config.audio_encoder.sampling_rate
jobs = {
 "intro-upbeat": ("upbeat modern indie electronic intro, bright synth plucks, warm bass, light percussion, optimistic, 110 bpm, clean mix, no vocals", 20),
 "bed-calm-a": ("calm minimal lo-fi hip hop bed, soft electric piano, mellow bass, gentle brushed drums, 85 bpm, background music for a podcast, no vocals", 28),
 "bed-calm-b": ("warm ambient cinematic underscore, soft pads, subtle piano motif, slow, thoughtful, no drums, no vocals", 28),
 "outro-warm": ("warm uplifting acoustic guitar and piano outro, hopeful, gentle percussion, 95 bpm, no vocals", 20),
}
for name,(prompt,secs) in jobs.items():
    inputs = proc(text=[prompt], padding=True, return_tensors="pt").to(dev)
    tokens = int(secs * 50)
    with torch.no_grad():
        audio = model.generate(**inputs, do_sample=True, guidance_scale=3.0, max_new_tokens=tokens)
    a = audio[0, 0].cpu().numpy().astype(np.float32)
    a = a / max(1e-6, np.abs(a).max()) * 0.9
    sf.write(os.path.join(out, name + ".wav"), a, sr)
    print("wrote", name, round(len(a)/sr,1), "s", flush=True)
