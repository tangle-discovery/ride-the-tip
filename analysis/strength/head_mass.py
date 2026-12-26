"""Running sum of everything above the yaw bearing: as drawn, beside the reference machine as published, and the shares of the limit
(IEA-15-240-RWT, Documentation/IEA-15-240-RWT_tabular.xlsx, sheet 'Nacelle Mass Properties').     python head_mass.py -> results_head_mass.json"""
import json, pathlib, sys; HERE = pathlib.Path(__file__).resolve().parent; sys.path[:0] = [str(HERE), str(HERE.parent)]; import geo
PUB = dict(blades=203.76, hub=69.01, bearings=48.09 + 13.48 + 15.73, castings=10.88 + 42.27, generator=368.84 + 24.29, yaw=28.19, electrical=30.64 + 11.98, cooling=9.38, floors=48.67, cover=20.56)
SAYS = dict(blades='three blades', hub='hub with pitch drives and pitch bearings', bearings='shaft and main bearings', castings='nose and bedplate', generator='generator with brake', yaw='yaw bearing, drives, brakes', electrical='electrical equipment', cooling='cooling', floors='floors, cranes, ladders', cover='cover')
# limit for the whole head: at 1,551 t the first beat of the tower lies below one turn of the rotor at full speed (tower_beat.py)
LIMIT, AIM = 1250., 1200.
# proposed shares of the limit, t: a target for each owner, no result
SHARE = dict(blades=(210., 'three blades'), hub_rest=(103., 'pitch bearings, drives, web plates, spinner'), bearings=(120., 'shaft and main bearings'), generator=(404., 'generator with brake'), yaw=(55., 'yaw bearing, brakes, drives'), floors=(42., 'main frame, floors, cranes'), electrical=(41., 'electrical equipment'), cooling=(14., 'cooling'), cover=(28., 'cover'))
FRAME = ['yaw.girder*', 'yaw.cross_beam*', 'yaw.outrigger*', 'yaw.frame_br*', 'yaw.floor_*', 'yaw.front_*']      # drawn in the module yaw, belongs beside the floors
def m(*g):
    t = 0.
    for k in g:
        try: t += geo.mass(k)[0] / 1e3
        except LookupError: pass
    return t
def main():
    fr = m(*FRAME); hc, no, be = m('hub.hub_casting'), m('bearing.nose'), m('yaw.bedplate'); d = dict(blades=m('blade.*'), hub_rest=m('hub.*') - hc, bearings=m('bearing.*') - no, generator=m('genrotor.*', 'stator.*'), yaw=m('yaw.*') - be - fr, floors=m('deck.*') + fr, electrical=m('electrical.*'), cooling=m('cooling.*'), cover=m('cover.*')); c = dict(hub_casting=hc, nose_bedplate=no + be)
    P = {**{k: v for k, v in PUB.items() if k not in ('hub', 'castings')}, 'hub_rest': PUB['hub'] - 21.44}; left = lambda x: x - sum(v for v, _ in SHARE.values())
    print(f'{"t":46s}{"published":>10s}{"drawn":>9s}{"target":>9s}{"to lose":>9s}')
    for k, (t, w) in SHARE.items(): print(f'{w:46s}{P[k]:10.0f}{d[k]:9.0f}{t:9.0f}{max(d[k] - t, 0):9.0f}')
    print(f'{"hub casting, nose and bedplate":46s}{21.44 + PUB["castings"]:10.0f}{sum(c.values()):9.0f}{left(LIMIT):9.0f}'); D = sum(d.values()) + sum(c.values()); print(f'{"whole head":46s}{sum(PUB.values()):10.0f}{D:9.0f}{LIMIT:9.0f}'); print(f'left for the castings if nobody loses anything: {LIMIT - sum(d.values()):.0f} t; with all targets met: {left(LIMIT):.0f} t, for the aim of {AIM:.0f}: {left(AIM):.0f} t')
    [print(f"generator {g:.0f} t: {left(LIMIT) + SHARE['generator'][0] - g:.0f} t left for the castings") for g in (495., 435., 404.)]
    (HERE / 'results_head_mass.json').write_text(json.dumps(dict(published=PUB, drawn={**d, **c}, sum=dict(published=sum(PUB.values()), drawn=D), limit=LIMIT, aim=AIM, target={k: v for k, (v, _) in SHARE.items()}, left_for_castings=dict(as_drawn=LIMIT - sum(d.values()), targets_met=left(LIMIT))), indent=1))
if __name__ == '__main__': main()
