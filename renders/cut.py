#!/usr/bin/env python
"""The machine opened for a picture, from the CAD solids. Run in the cad environment:  python renders/cut.py [--azimuth DEG] [out folder] [part ...]
Writes one <part>.npz a part (V metres in the part's own frame, F, cut = 1 on a section face) and parts.json (material, frame, world matrix of every copy).
Vertices are not shared between CAD faces, so smooth shading keeps every edge sharp.

What is taken away, looking along the shaft from upwind, angles from straight up towards +y:
  turning parts (shaft, outer rings, drum, rim, brake ring)      0 to 90 degrees
  stator frame, with the laminations and coils that lie there    0 to 60: whole segments and whole coils, never a sawn one
  hub casting, spinner, fixed pitch ring of blade 1              0 to 60, so the cut runs down the middle of the upper blade's boss
  nacelle cover                                                  the half with y > 0, above the floor
  transformer tank                                               its near wall and lid
With --azimuth the rotor is turned about its own x axis first (the matrices in parts.json are the turned ones) and the gaps stay where they are in space:
stator 0 to 75, spinner 0 to 90, hub casting 0 to 90 but only behind the blade bosses, and the downwind half of the fixed pitch ring nearest the gap.
Nose, inner rings, cages, rollers, bolts, bedplate and blades stay whole. Copies that lie wholly in a gap are left out."""
import sys, json, math, pathlib, time, warnings; warnings.filterwarnings('ignore')
HERE = pathlib.Path(__file__).resolve().parent; sys.path.insert(0, str(HERE.parent/'cad'))
import numpy as np
from build123d import *
from params import make
from assembly import all_parts, frames, world_loc
from OCP.BRepMesh import BRepMesh_IncrementalMesh
from OCP.BRepTools import BRepTools
from OCP.BRep import BRep_Tool
from OCP.TopLoc import TopLoc_Location
from OCP.TopAbs import TopAbs_Orientation

TURN, STAT, HUB = (0., 90.), (0., 60.), (0., 60.)
CUT = {**{n: TURN for n in ('main_shaft', 'front_sleeve', 'outer_spacer', 'shaft_end_cover', 'shaft_clamp_liner', 'shaft_clamp_band', 'carb_outer', 'srb_outer', 'gen_rotor_disc', 'gen_rotor_skin', 'gen_rotor_box_ring', 'gen_rotor_rim', 'gen_seal', 'brake_disc')},
       'stator_frame': STAT, 'hub_casting': HUB, 'spinner': HUB, 'pitch_ring_fixed': HUB, 'pitch_web_plate': HUB, 'nacelle_cover_upper': 'cover', 'nacelle_cover_lower': 'cover', 'transformer_tank': 'tank'}
DROP = {**{n: TURN for n in ('magnet_n', 'magnet_s', 'gen_rotor_web', 'disc_stud', 'hub_stud', 'end_cover_bolt')}, **{n: STAT for n in ('stator_segment', 'coil_u', 'coil_v', 'coil_w', 'slot_wedge', 'brake_caliper', 'brake_cylinder', 'brake_hose')}, 'pitch_hub_bolt': HUB}
HIDDEN = ('core_', 'inner_skin_', 'te_uni', 'le_uni', 'spar_cap', 'web_0', 'web_1')      # inside the closed blades
M = lambda l: np.array([[l.wrapped.Transformation().Value(r, c) for c in range(1, 5)] for r in range(1, 4)]+[[0, 0, 0, 1.]])

def wedge(a0, a1, s0=-9000., s1=9000., R=13000.):
    """solid sector round the shaft, shaft frame; and its flat sides as (point, normal)"""
    a = np.radians(np.linspace(a0, a1, 5)); pts = [Vector(s0, 0, 0)]+[Vector(s0, R*math.sin(t), R*math.cos(t)) for t in a]
    f = make_face(Polyline(*pts, close=True)); s = extrude(f, s1-s0, dir=(1, 0, 0))
    return s.solids()[0], [((0, 0, 0), (0, math.cos(t), -math.sin(t))) for t in (a[0], a[-1])]
def box(x0, x1, y0, y1, z0, z1):
    b = Solid.make_box(x1-x0, y1-y0, z1-z0).moved(Location((x0, y0, z0)))
    return b, [((x0, 0, 0), (1, 0, 0)), ((x1, 0, 0), (1, 0, 0)), ((0, y0, 0), (0, 1, 0)), ((0, y1, 0), (0, 1, 0)), ((0, 0, z0), (0, 0, 1)), ((0, 0, z1), (0, 0, 1))]
def mesh(s, planes):
    """triangles of a solid; planes in the part's own frame"""
    bb = s.bounding_box(); d = max(bb.size); w = s.wrapped; BRepTools.Clean_s(w); BRepMesh_IncrementalMesh(w, 5. if d > 5000 else 2. if d > 300 else .5, False, .2 if d > 300 else .3, True)
    V, F, n = [], [], 0
    for f in s.faces():
        l = TopLoc_Location(); t = BRep_Tool.Triangulation_s(f.wrapped, l)
        if t is None: continue
        T = l.Transformation(); v = np.array([(p.X(), p.Y(), p.Z()) for p in (t.Node(i).Transformed(T) for i in range(1, t.NbNodes()+1))])
        q = np.array([t.Triangle(i).Get() for i in range(1, t.NbTriangles()+1)])-1
        if f.wrapped.Orientation() == TopAbs_Orientation.TopAbs_REVERSED: q = q[:, ::-1]
        V.append(v); F.append(q+n); n += len(v)
    V, F = np.vstack(V), np.vstack(F); c = np.zeros(len(F), np.uint8)
    for o, m in planes: h = np.abs((V-np.array(o))@np.array(m)) < .05; c |= h[F].all(1).astype(np.uint8)
    return V, F, c
def inside(V, a0, a1):
    a = np.degrees(np.arctan2(V[:, 1], V[:, 2])); return a.min() > a0-.05 and a.max() < a1+.05
def main(out, only=(), az=0.):
    out.mkdir(parents=True, exist_ok=True); P = make(); N, ps, _ = all_parts(P); N['rotor'].loc = N['rotor'].loc*Location((0, 0, 0), (az, 0, 0)); cuts, drops = dict(CUT), dict(DROP); S = world_loc(N, 'nacelle_shaft'); Na = world_loc(N, 'nacelle'); f = out/'parts.json'
    old = {r['name']: r for r in json.loads(f.read_text())} if only and f.exists() else {}; res = []; tri = 0
    ang = lambda l: math.degrees(math.atan2(*(lambda q: (q.Y, q.Z))((S.inverse()*l*Location((0, 0, 1000))).position)))      # where a blade axis points, from up towards +y
    up = min((1, 2, 3), key=lambda b: abs(ang(world_loc(N, f'blade_axis_{b}'))-(37 if az else 0)))
    if az:
        cuts.update(stator_frame=(0., 75.), spinner=TURN, hub_casting='aft', pitch_ring_fixed='ring'); cuts.pop('pitch_web_plate'); drops.update({n: (0., 75.) for n, a in DROP.items() if a is STAT})
    for p in ps:
        if p.name.startswith(HIDDEN): continue
        fr = frames(p)
        if only and p.name not in only: res += [old[k] for k in (p.name, p.name+'_open') if k in old]; continue
        t0 = time.time(); how = cuts.get(p.name); s = p.full(); W = [(k, world_loc(N, k)*l) for k, _ in fr for l in p.at]; jobs = [(p.name, W, None)]
        if how: i = [k for k, _ in W].index(f'blade_axis_{up}') if len(W) > 1 else 0; jobs = [(p.name+'_open', W[i:i+1], how)]+([(p.name, W[:i]+W[i+1:], None)] if len(W) > 1 else [])          # of the three pitch rings only the upper one is opened
        for nm, W_, h in jobs:
            q, pl = s, []
            if h:
                if h == 'cover': (c, pl), at = box(-9000, 9000, 0, 9000, P.floor_z+150 if hasattr(P, 'floor_z') else 1480, 14000), Na
                elif h == 'tank': (c, pl), at = box(*TANK), W_[0][1]
                elif h == 'aft': (c, pl), at = wedge(*TURN, 2990.*P.k), S; pl = pl+[((2990.*P.k, 0, 0), (1, 0, 0))]
                elif h == 'ring': (c, pl), at = box(0, 9000, -9000, 9000, -9000, 9000), W_[0][1]
                else: (c, pl), at = wedge(*h), S
                L = W_[0][1].inverse()*at; A = M(L); q = s-c.moved(L); pl = [(A[:3, :3]@np.array(o)+A[:3, 3], A[:3, :3]@np.array(m)) for o, m in pl]
                if not hasattr(q, 'wrapped'): q = Compound(list(q))
            V, F, c = mesh(q, pl); d = drops.get(p.name); n = len(W_)
            if az and p.name == 'pitch_hub_bolt': A = world_loc(N, f'blade_axis_{up}').inverse(); W_ = [(k, l) for k, l in W_ if k != f'blade_axis_{up}' or (A*l).position.X < 40]
            elif d and h is None: W_ = [(k, l) for k, l in W_ if not inside(V@M(S.inverse()*l)[:3, :3].T+M(S.inverse()*l)[:3, 3], *d)]
            np.savez_compressed(out/f'{nm}.npz', V=(V/1000).astype(np.float32), F=F.astype(np.int32), cut=c); mm = [M(l) for _, l in W_]
            for m in mm: m[:3, 3] /= 1000
            res.append(dict(name=nm, part=p.name, material=p.material, frame=[k for k, _ in W_], matrices=[m.round(9).tolist() for m in mm])); tri += len(F)
            print(f'{nm:26s} {len(F):8d} triangles, {int(c.sum()):6d} on the cut, {len(W_)} of {n} copies, {time.time()-t0:.0f} s', flush=True)
        f.write_text(json.dumps(res+[r for k, r in old.items() if k not in {x['name'] for x in res}] if only else res))
    print(f'{len(res)} meshes, {tri/1e6:.2f} million triangles')
TANK = (-9000, 9000, 0, 9000, 250, 9000)                          # in the tank's own frame, mm
if __name__ == '__main__':
    a = sys.argv[1:]; az = 0.
    if '--azimuth' in a: i = a.index('--azimuth'); az = float(a[i+1]); del a[i:i+2]
    main(pathlib.Path(a[0] if a else 'cut'), a[1:], az)
