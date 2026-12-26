"""python crew/where.py [begin of name | folder] ...   box of each built part, mm, frame nacelle (world for tower and transition), from the last builds"""
import os, json, sys, pathlib, numpy as np
R = pathlib.Path(os.environ.get('CREW_DIR', os.path.expanduser('~/scratch/crew')))/'mod'; want = tuple(sys.argv[1:])
for d in sorted(R.glob('*/closed')):
    f = d/'parts.json'
    if not f.exists(): continue
    for p in json.loads(f.read_text()):
        if want and not p['name'].startswith(want) and d.parent.name not in want: continue
        V = np.load(d/(p['name']+'.npz'))['V'].astype(float); lo, hi = np.full(3, 9e9), np.full(3, -9e9)
        for m in p['matrices']: m = np.array(m); W = V@m[:3, :3].T+m[:3, 3]; lo = np.minimum(lo, W.min(0)); hi = np.maximum(hi, W.max(0))
        z = 0 if p['frame'][0] == 'world' else 144.386; lo, hi = (lo-[0, 0, z])*1000, (hi-[0, 0, z])*1000; own = V.min(0)*1000, V.max(0)*1000
        print(f"{d.parent.name:10s} {p['name']:28s} {p['frame'][0]:13s} n{len(p['matrices']):5d}  x {lo[0]:.0f}..{hi[0]:.0f}  y {lo[1]:.0f}..{hi[1]:.0f}  z {lo[2]:.0f}..{hi[2]:.0f}   own frame x {own[0][0]:.0f}..{own[1][0]:.0f} y {own[0][1]:.0f}..{own[1][1]:.0f} z {own[0][2]:.0f}..{own[1][2]:.0f}")
