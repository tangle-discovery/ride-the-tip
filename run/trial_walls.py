#!/usr/bin/env python3
"""A trial machine before the solids are drawn: other walls of tower and pile and another weight of the head put into the weighed one by calculation.
  python run/trial_walls.py WEIGHED.json WALLS.json HEAD_T OUT_FOLDER [DAMPER_KG]     WALLS.json: {walls: [{z, top, mm}, ...]} as analysis/strength/results_studs_list.json; or - to leave them; HEAD_T: rotor and nacelle together, t
Writes OUT_FOLDER/run/machine_drawn.json; afterwards there:  python analysis/strength/tower_walls.py limits, then `limits` here corrects it for the head:  python run/trial_walls.py limits OUT_FOLDER
Walls grow inwards. The weight goes into the nacelle at its centre, its inertias grow in proportion. A damper of DAMPER_KG in the top can (from 132 m) is taken off."""
import sys, json, math, pathlib
A = lambda d, t: math.pi*t*(d-t); I = lambda d, t: math.pi/64*(d**4-(d-2*t)**4)
if sys.argv[1] == 'limits':
    D = pathlib.Path(sys.argv[2]); m = json.loads((D/'run/machine_drawn.json').read_text()); f = D/'analysis/strength/ring_limits.json'; d = json.loads(f.read_text())
    if d.get('head_added_t') is not None: sys.exit('already corrected')
    add = m['trial']['head_added_t']
    for r in d['rings']: r['weight_above_t'] = round(r['weight_above_t']+add, 1); r['carries_MNm'] = round(r['carries_MNm']-add*9810/r['A_m2']*r['W_m3']/1e6, 2)
    d['head_added_t'] = add; f.write_text(json.dumps(d, indent=1)); sys.exit()
src, walls, ton, out = sys.argv[1:5]; damper = float(sys.argv[5]) if len(sys.argv) > 5 else 0.; m = json.loads(pathlib.Path(src).read_text()); W = None if walls == '-' else json.loads(pathlib.Path(walls).read_text())['walls']; R = m['support']['rows']; steel = 0.
for a, b in zip(R[::2], R[1::2]) if W else ():
    z0, z1 = a[0], b[0]; e = [z0]+[w['z'] for w in W if z0+.01 < w['z'] < z1-.01]+[z1]; t0 = a[2]/1e3; kg = flex = 0.; ts = []
    for p, q in zip(e, e[1:]):
        w = next(w for w in W if w['z']-.01 <= p < w['top']-.01); t = w['mm']/1e3; d = a[1]+(b[1]-a[1])*((p+q)/2-z0)/(z1-z0); s = (q-p)/(z1-z0); kg += s*7850*(A(d, t)-A(d, t0)); flex += s/(a[4]*I(d, t)/I(d, t0)); ts.append(w['mm'])
    steel += kg*(z1-z0)
    for r in (a, b): r[2] = min(ts); r[3] += kg-(damper/(z1-z0) if z0 > 131.9 else 0); r[4] = 1/flex
g = m['geom']; rna = m['groups']['rotor and nacelle together']['kg']
add = float(ton)*1e3-rna; k = 1+add/g['nacMass']; g['topInertia'] += (k-1)*g['yawPitchIner']+add*g['nacCM'][2]**2; g['nacMass'] += add; g['nacYIner'] *= k; g['yawPitchIner'] *= k
m['trial'] = dict(what='trial by calculation, not drawn, not weighed', head_t=float(ton), head_added_t=round(add/1e3, 1), steel_added_t=round(steel/1e3)); pathlib.Path(out, 'run/machine_drawn.json').write_text(json.dumps(m)); print(m['trial'])
