"""Word-by-word burned captions (white, the spoken word in gold, navy outline) as an ASS file, for build_reel.py.
words: [{w, s, e}] in seconds. y_at(t) -> centre y of the caption line at time t, so it can sit clear of the face."""
import re


def _t(t):
    t = max(0, t); return f'{int(t // 3600)}:{int(t % 3600 // 60):02d}:{t % 60:05.2f}'


def _bgr(h):
    h = h.lstrip('#'); return f'&H00{h[4:6]}{h[2:4]}{h[0:2]}&'


def groups(words, breaks=(), n=3):
    """Phrases of up to n words, broken at punctuation and wherever a scene changes (breaks)."""
    out, cur = [], []
    for k, w in enumerate(words):
        cur.append(w); nxt = words[k + 1] if k + 1 < len(words) else None
        if (len(cur) == n or re.search(r'[.,!?;:]$', w['w']) or not nxt or nxt['s'] - w['e'] > 0.6
                or any(w['s'] < b <= nxt['s'] for b in breaks)):
            out.append(cur); cur = []
    return out


def write_ass(words, path, y_at, breaks=(), size=72, highlight='#c9a227', outline='#0f1c30', W=1080, H=1920):
    gs = groups(words, breaks); ev = []; hi, white = _bgr(highlight), '&H00FFFFFF&'
    esc = lambda s: s.replace('\\', '').replace('{', '(').replace('}', ')')
    for gi, g in enumerate(gs):
        nxt = gs[gi + 1][0]['s'] if gi + 1 < len(gs) else g[-1]['e'] + 0.25
        y = int(y_at(g[0]['s']))
        for k, w in enumerate(g):
            end = g[k + 1]['s'] if k + 1 < len(g) else min(w['e'] + 0.25, nxt)
            txt = ' '.join(f'{{\\c{hi}}}{esc(x["w"])}{{\\c{white}}}' if x is w else esc(x['w']) for x in g)
            ev.append(f'Dialogue: 0,{_t(w["s"])},{_t(end)},Cap,,0,0,0,,{{\\an5\\pos({W // 2},{y})}}{txt}')
    open(path, 'w').write(f"""[Script Info]
ScriptType: v4.00+
PlayResX: {W}
PlayResY: {H}
WrapStyle: 2

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Cap,Inter,{size},{white},{white},{_bgr(outline)},&H80000000,-1,0,0,0,100,100,0,0,1,6,2,5,60,60,0,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
""" + '\n'.join(ev) + '\n')
    return gs
