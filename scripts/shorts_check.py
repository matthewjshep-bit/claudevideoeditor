#!/usr/bin/env python3
"""The Shorts rules from docs/shorts-playbook.md as a check. Run it on the finished Shorts before they go to Matt.

  python3 scripts/shorts_check.py <episode_dir> --channel shep-hq|homeowner [--start YYYY-MM-DD]
  python3 scripts/shorts_check.py --title "I make 40 Facebook ads with one Claude prompt" --channel shep-hq

Reads <episode_dir>/exports/shorts.md ("## N. file.mp4", then "**Title:** ...", a blank line, the description) and the
files in exports/shorts/. FAIL lines must be fixed; WARN lines are judgement calls. Writes exports/first-frames.jpg
(frame 1 of every Short at phone size: the headline has to be readable there) and, with --start, prints one post a day.

Also imported by build_reel.py, build_faceless.py (length limit) and publish_social.py (titles, length, spacing).
A plan can waive the length limit with "waive": {"length": "why"}.
"""
import os, re, sys, argparse, subprocess, datetime as dt

MAX_S, TARGET = 45, (22, 40)          # over 45 s: median 19 views against about 90 for shorter ones (Dec 2026 audit)
NUMBER = re.compile(r'\d|\b(two|three|four|five|six|seven|eight|nine|ten|half|double)\b', re.I)
PHONE = re.compile(r'\(?\d{3}\)?[ -]\d{3}-(?:\d{4}|HOME)')
HOTLINE = '877-894'                   # Washington Homeownership Hotline: free help comes before any other number
FORECLOSURE = re.compile(r'foreclos|notice of default|trustee.s sale|behind on (your )?(mortgage|payments)|mediation', re.I)


def length_problem(seconds, waive=None):
    """Message if a Short is over the limit and the plan doesn't waive it, else None."""
    if round(seconds, 1) <= MAX_S: return None
    if (waive or {}).get('length'):
        print(f"length waived at {seconds:.1f} s: {waive['length']}"); return None
    return (f'{seconds:.1f} s is over the {MAX_S} s limit for Shorts (aim for {TARGET[0]} to {TARGET[1]}). Cut to one claim and its '
            f'proof, or set "waive": {{"length": "why"}} in the plan.')


def duration(path):
    return float(subprocess.check_output(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', path]))


def parse(md):
    """[(number, file, title, description)] from the upload notes."""
    return [(int(m[1]), m[2].strip(), m[3].strip(), m[4].strip()) for m in re.finditer(
        r'^## (\d+)\. (.+?\.mp4).*?\n\*\*Title:\*\* (.+?)\n\n(.+?)(?=\n---|\Z)', md, re.M | re.S)]


def check_title(t, channel):
    bad, warn = [], []
    if '#' in t: bad.append('hashtag in the title: move it to the description')
    if len(t) > 100: bad.append(f'title is {len(t)} characters; YouTube stops at 100')
    elif len(t) > 70: warn.append(f'title is {len(t)} characters: shorten it so the feed does not cut it off')
    if re.search(r'\bexplained\b', t, re.I): warn.append('"explained" names a topic, not a result')
    if channel == 'shep-hq':
        if not NUMBER.search(t): warn.append('no number or dollar figure in the title')
        if not re.search(r"\b(I|I'm|I've|my|me|we|our)\b", t, re.I): warn.append('not first person (I, my, me)')
        if not re.search(r'claude|\$\d', t, re.I): warn.append('names neither Claude nor a dollar figure')
    elif not (NUMBER.search(t) or '?' in t):
        warn.append("neither the viewer's situation as a question nor a number or deadline")
    return bad, warn


def check_description(title, d, channel):
    if channel != 'homeowner': return []
    phones = PHONE.findall(d); first = d.split('\n')[0]
    if FORECLOSURE.search(title) and not (phones and HOTLINE in first):
        return ['foreclosure Short: line 1 must be the free hotline, before any other number']
    if not PHONE.search(first): return ['no phone number on line 1 of the description']
    return []


def check_post(title, description, path, channel):
    bad, warn = check_title(title, channel)
    bad += check_description(title, description, channel)
    if not os.path.exists(path): return bad + [f'missing {path}'], warn, 0
    s = duration(path); p = length_problem(s)
    if p: bad.append(p.split(' Cut to')[0])
    elif not TARGET[0] <= s <= TARGET[1]: warn.append(f'{s:.0f} s is outside the {TARGET[0]} to {TARGET[1]} s target')
    return bad, warn, s


def first_frames(paths, out):
    n = len(paths)
    fc = ''.join(f'[{i}:v]trim=end_frame=1,scale=270:480,setsar=1[v{i}];' for i in range(n)) + ''.join(f'[v{i}]' for i in range(n))
    subprocess.run(['ffmpeg', '-v', 'error', '-y', *[x for p in paths for x in ('-i', p)], '-filter_complex',
                    fc + (f'hstack={n}' if n > 1 else 'null'), '-frames:v', '1', '-q:v', '2', out], check=True)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('episode_dir', nargs='?'); ap.add_argument('--channel', required=True, choices=['shep-hq', 'homeowner'])
    ap.add_argument('--title', action='append'); ap.add_argument('--start')
    a = ap.parse_args(); failed = False
    if not a.title and not a.episode_dir: ap.error('give an episode_dir or --title')
    for t in a.title or []:
        bad, warn = check_title(t, a.channel); failed |= bool(bad); print(t)
        for k, v in [('FAIL', x) for x in bad] + [('WARN', x) for x in warn]: print(f'  {k} {v}')
        if not bad + warn: print('  ok')
    if a.episode_dir:
        ex = os.path.join(a.episode_dir, 'exports'); notes = os.path.join(ex, 'shorts.md')
        if not os.path.exists(notes): raise SystemExit(f'missing {notes}')
        posts = parse(open(notes).read()); day = dt.date.fromisoformat(a.start) if a.start else None
        if not posts: raise SystemExit(f'no "## N. file.mp4" sections with a **Title:** in {notes}')
        for i, (n, f, t, d) in enumerate(posts):
            bad, warn, s = check_post(t, d, os.path.join(ex, 'shorts', f), a.channel); failed |= bool(bad)
            print((f'{day + dt.timedelta(days=i)}  ' if day else '') + f'{n}. {s:.0f} s  {t}')
            for k, v in [('FAIL', x) for x in bad] + [('WARN', x) for x in warn]: print(f'     {k} {v}')
        have = [p for p in (os.path.join(ex, 'shorts', f) for _, f, _, _ in posts) if os.path.exists(p)]
        if have:
            first_frames(have, f'{ex}/first-frames.jpg'); print(f'look at {ex}/first-frames.jpg: is every headline readable on frame 1?')
    sys.exit(1 if failed else 0)


if __name__ == '__main__':
    main()
