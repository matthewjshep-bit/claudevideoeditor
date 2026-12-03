"""Load word-level transcripts from either MakeMyClip ({words:[{text,startSec,endSec}]}) or whisper-cli
(-ml 1 -sow -oj: {transcription:[{text, offsets:{from,to}}]} in ms) into [{w, s, e}] seconds, plus sentences.

Transcribe for editing with the disfluency prompt so fillers survive (whisper drops "um" and repeats otherwise):
  whisper-cli -m ~/models/ggml-small.en.bin -f audio16k.wav -ml 1 -sow -oj -of out --prompt "$DISFLUENCY_PROMPT"
"""
import json, re
DISFLUENCY_PROMPT = "Umm, uh, so, like, you know, I mean, we, we did the, uh, the deal."

def load(path):
    d = json.load(open(path))
    out = []
    if isinstance(d, dict) and 'words' in d:
        for x in d['words']:
            out.append(dict(w=x['text'].strip(), s=float(x['startSec']), e=float(x['endSec'])))
    elif isinstance(d, dict) and 'transcription' in d:
        for x in d['transcription']:
            t = x['text'].strip()
            if t: out.append(dict(w=t, s=x['offsets']['from'] / 1000, e=x['offsets']['to'] / 1000))
    elif isinstance(d, list):
        for x in d: out.append(dict(w=x.get('w', x.get('text', '')).strip(), s=float(x.get('s', x.get('start'))), e=float(x.get('e', x.get('end')))))
    return [x for x in out if x['w'] and x['w'] != '-']

def sentences(words):
    out, cur = [], []
    for i, x in enumerate(words):
        cur.append(i)
        if re.search(r'[.?!]["\')]?$', x['w']):
            out.append(cur); cur = []
    if cur: out.append(cur)
    return [dict(i0=c[0], i1=c[-1], s=words[c[0]]['s'], e=words[c[-1]]['e'],
                 text=' '.join(words[j]['w'] for j in c)) for c in out]

def norm(w): return re.sub(r"[^a-z0-9%$']", '', w.lower())
