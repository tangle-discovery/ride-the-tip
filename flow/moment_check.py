"""Is the measured root bending moment in line with the pressures measured in the same experiment? The experimenters' own sum over five stations (NREL/TP-500-29955, equation 16: each station holds over its panel, arm from the gauge at 0.432 m, about the tip chord),
made once from the measured pressure holes and once from our solution. The stagnation pressures are not in the published figures; ours are used for both, so the thrust of the same sum is laid beside the published one as a test.
  python flow/moment_check.py [level]"""
import json, math, pathlib, sys, numpy as np
HERE = pathlib.Path(__file__).resolve().parent; sys.path.insert(0, str(HERE)); import shapes; from check import holes
X = ('0.30', '0.47', '0.63', '0.80', '0.95'); EDGE = np.array([.25, .385, .55, .715, .875, 1.]); R = 5.029; T = lambda r, i: np.interp(r, shapes.P6[:, 0], shapes.P6[:, i])
def normal(d):
    """normal force coefficient from the holes: straight lines between them, both sides closed at the trailing edge"""
    U, L = (np.array(q) for q in holes(d)); te = U[-1, 1] if U[-1, 0] == 1. else (U[-1, 1]+L[-1, 1])/2; g = np.linspace(0, 1, 2001); f = lambda A: np.interp(g, np.r_[A[:, 0], 1.], np.r_[A[:, 1], te]); return float(np.trapezoid(f(L)-f(U), g))
def total(cn, ct, q):
    thrust = moment = 0
    for j, x in enumerate(X):
        r = float(x)*R; b = math.radians(T(r, 2)); a = math.radians(T(r, 2)+3.); area = T(r, 1)*(EDGE[j+1]-EDGE[j])*R; thrust += 2*(cn[j]*math.cos(a)+ct[j]*math.sin(a))*q[j]*area; moment += (cn[j]*math.cos(b)+ct[j]*math.sin(b))*q[j]*area*(r-.432)
    return thrust, moment
def main(level='fine'):
    M = json.load(open(HERE/'data/phase6_measured.json')); P = json.load(open(HERE/'data/phase6_pressures.json'))['pressures']; out = {}
    for u in (7, 10):
        f = HERE/f'results/phase6_{u}_{level}.json'
        if not f.exists(): continue
        J = json.load(open(f)); S = J['sections']; i = M['torque']['wind'].index(u); q = [S[x]['stagnation_pressure'] for x in X]; hole = [normal(P[str(u)][x]) for x in X]; k = np.mean([M[f'cn_{x}']['value'][i]/hole[X.index(x)] for x in ('0.30', '0.63', '0.95')])
        cn = [M[f'cn_{x}']['value'][i] if f'cn_{x}' in M else k*h for x, h in zip(X, hole)]; ct = [M[f'ct_{x}']['value'][i] if f'ct_{x}' in M else S[x]['ct'] for x in X]      # printed coefficients where there are any; at 0.47 and 0.80 from the holes, scaled by the mean ratio at the other three
        a, b = total(cn, ct, q), total([S[x]['cn'] for x in X], [S[x]['ct'] for x in X], q); out[u] = dict(level=level, scale_of_holes=round(float(k), 3), measured_pressures=dict(cn=[round(c, 3) for c in cn], thrust=round(a[0]), root_moment=round(a[1])), ours=dict(cn=[S[x]['cn'] for x in X], thrust=round(b[0]), root_moment=round(b[1]), full_integral=J['root_flap_moment']), gauge=M['root_flap_moment']['value'][i], published_thrust={7: 1149}.get(u))
        print(u, 'm/s', json.dumps(out[u]))
    lever = 60.2*2.266*(72*math.pi/30)**2*(2.266-.432); print(f'centrifugal share of the gauge for each degree the blade leans out of the plane: {lever*math.sin(math.radians(1)):.0f} N m')
    json.dump(out, open(HERE/'data/moment_check.json', 'w'), indent=1)
if __name__ == '__main__': main(*sys.argv[1:2])
