"""Check overlay rectangles against a face map; suggest a side. usage: overlay_check.py facemap.json placement.json
Each placement entry may carry "rect": [x,y,w,h] in frame fractions (the opaque part of the graphic). Prints, per entry,
how many sampled seconds a face intersects the rect, and which side (left/right) is free of faces for that window."""
import json,sys
fm=json.load(open(sys.argv[1])); plan=json.load(open(sys.argv[2]))
def inter(r,f):
    return not (f['x']>r[0]+r[2] or f['x']+f['w']<r[0] or f['y']>r[1]+r[3] or f['y']+f['h']<r[1])
for p in plan:
    if not p.get('rect'): continue  # full-frame covers carry rect None
    s,e=p['at'],p['at']+p['dur']; samples=[o for o in fm if s<=o['t']<e]
    hits=sum(1 for o in samples if any(inter(p['rect'],f) for f in o['faces']))
    cx=[f['x']+f['w']/2 for o in samples for f in o['faces']]
    side='left' if cx and sum(cx)/len(cx)>0.5 else 'right'
    print(f"{p['name']:16s} {s:7.1f}-{e:7.1f} face-overlap {hits}/{len(samples)}s  faces avg x={sum(cx)/len(cx) if cx else float('nan'):.2f}  free side: {side}")
