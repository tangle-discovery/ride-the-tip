"""Blade surfaces for the flow meshes. Frame for both rotors: x downwind (axis of rotation), z along blade 1 from the axis, y towards the trailing edge.
The blade moves towards -y, that is, the rotor turns with +omega about x. Lengths in metres.
A surface is P[station, point, 3]: every station is one closed line, from the middle of the trailing edge over the suction side to the leading edge and back over the pressure side."""
import json, math, pathlib, sys, numpy as np
HERE = pathlib.Path(__file__).resolve().parent; ROOT = HERE.parent
NC, NF = 24, 400                                                        # points of half the trailing-edge cap, points of one face

def resample(p, t):
    d = np.r_[0, np.cumsum(np.hypot(*np.diff(p, axis=0).T))]; d /= d[-1]; return np.c_[np.interp(t, d, p[:, 0]), np.interp(t, d, p[:, 1])]
def closed(p):
    """p: open line (suction coordinate, chord coordinate), trailing edge, suction, nose, pressure, trailing edge. The blunt trailing edge gets its corners rounded inside the given shape:
    a half ellipse, as deep as 0.35 of the edge is thick. Returns 2*(NC+NF)+1 points, the nose always at the same index"""
    chord = np.ptp(p[:, 1]); gap = np.linalg.norm(p[0]-p[-1]); n = len(p)
    if gap < 1e-4*chord: gap = 0
    i = int(np.argmin(p[:, 1])); q = np.polyfit(np.arange(i-2, i+3), p[i-2:i+3, 1], 2); f = float(np.clip(-q[1]/2/q[0], i-1, i+1)); nose = np.array([np.interp(f, np.arange(n), p[:, k]) for k in (0, 1)])
    ss = np.r_[p[:int(math.ceil(f-1e-9))], [nose]]; ps = np.r_[[nose], p[int(math.floor(f+1e-9))+1:]]
    t = (1-np.cos(np.linspace(0, np.pi, NF+1)))/2
    if gap == 0:                                                      # round root: the cap is simply the last piece of the circle
        cut = .006*2*np.pi*.5*chord; def_ = lambda q_: np.r_[0, np.cumsum(np.hypot(*np.diff(q_, axis=0).T))]
        ds, dp = def_(ss), def_(ps); A = lambda q_, d, u: np.c_[np.interp(u, d, q_[:, 0]), np.interp(u, d, q_[:, 1])]
        a = A(ss, ds, np.linspace(0, cut, NC+1)); b = A(ss, ds, cut+(ds[-1]-cut)*t); c = A(ps, dp, (dp[-1]-cut)*t); e = A(ps, dp, np.linspace(dp[-1]-cut, dp[-1], NC+1))
    else:
        deep = .35*gap; yt = min(p[0, 1], p[-1, 1])-deep
        def split(q_):                                                # keep what lies ahead of yt; q_ runs from the edge towards the nose
            k = int(np.argmax(q_[:, 1] < yt)); w = (yt-q_[k-1, 1])/(q_[k, 1]-q_[k-1, 1]); return np.r_[[q_[k-1]+w*(q_[k]-q_[k-1])], q_[k:]]
        S, Q = split(ss), split(ps[::-1]); m = (S[0]+Q[0])/2; h = S[0]-m; th = np.linspace(0, np.pi/2, NC+1); y = np.array([0., deep])
        a = m+np.sin(th)[:, None]*h+np.cos(th)[:, None]*y; e = m-np.sin(th[::-1])[:, None]*h+np.cos(th[::-1])[:, None]*y
        b = resample(S, t); c = resample(Q[::-1], t)
    return np.r_[a[:-1], b[:-1], c[:-1], e]

# ------------------------------------------------------------------ NREL/NASA Phase VI, NREL/TP-500-29955, tables A-1 and A-2
P6 = np.array([[.5083, .218, 0, .218, 50], [.6604, .218, 0, .218, 50], [.8835, .183, 0, .183, 50], [1.0085, .349, 6.7, .163, 35.9], [1.0675, .441, 9.9, .154, 33.5], [1.1335, .544, 13.4, .154, 31.9],
  *[[r, c, t, .2095*c, 30] for r, c, t in ((1.2575, .737, 20.040), (1.343, .728, 18.074), (1.510, .711, 14.292), (1.648, .697, 11.909), (1.952, .666, 7.979), (2.257, .636, 5.308), (2.343, .627, 4.715), (2.562, .605, 3.425),
  (2.867, .574, 2.083), (3.172, .543, 1.150), (3.185, .542, 1.115), (3.476, .512, .494), (3.781, .482, -.015), (4.023, .457, -.381), (4.086, .451, -.475), (4.391, .420, -.920), (4.696, .389, -1.352), (4.780, .381, -1.469), (5.000, .358, -1.775), (5.305, .328, -2.191))]])
S809 = """.00037 .00275 .00575 .01166 .01626 .02133 .03158 .03136 .05147 .04143 .07568 .05132 .10390 .06082 .13580 .06972 .17103 .07786 .20920 .08505 .24987 .09113 .29259 .09594 .33689 .09933 .38223 .10109 .42809 .10101 .47384 .09843 .52005 .09237 .56801 .08356 .61747 .07379 .66718 .06403 .71606 .05462 .76314 .04578 .80756 .03761 .84854 .03017 .88537 .02335 .91763 .01694 .94523 .01101 .96799 .00600 .98528 .00245 .99623 .00054 1 0
.00140 -.00498 .00933 -.01272 .02321 -.02162 .04223 -.03144 .06579 -.04199 .09325 -.05301 .12397 -.06408 .15752 -.07467 .19362 -.08447 .23175 -.09326 .27129 -.10060 .31188 -.10589 .35328 -.10866 .39541 -.10842 .43832 -.10484 .48234 -.09756 .52837 -.08697 .57663 -.07442 .62649 -.06112 .67710 -.04792 .72752 -.03558 .77668 -.02466 .82348 -.01559 .86677 -.00859 .90545 -.00370 .93852 -.00075 .96509 .00054 .98446 .00065 .99612 .00024 1 0"""
def s809(n=400):
    """the table splined along its length; the sharp trailing edge is opened to 0.3 % of the chord over the last 40 %, the same rule that cad/blade.py applies to our blade"""
    from scipy.interpolate import CubicSpline
    u, l = (np.array(s.split(), float).reshape(-1, 2) for s in S809.split('\n')); p = np.r_[u[::-1], [[0, 0]], l]; d = np.r_[0, np.cumsum(np.hypot(*np.diff(p, axis=0).T)**.5)]
    q = CubicSpline(d, p)(np.linspace(0, d[-1], 2*n+1)); up = np.arange(2*n+1) < np.argmin(q[:, 0]); q[:, 1] += np.where(up, 1, -1)*.0015*np.clip((q[:, 0]-.6)/.4, 0, 1); return q
def phase6(tip_pitch=3.):
    """table A-1; twist is given relative to 75 % span; pitch is stated at the tip, r = 5.029 m, where the table's twist is about -1.815 degrees"""
    A = s809(); a = A/np.r_[np.ptp(A[:, 0]), 1.]; i0 = int(np.argmin(a[:, 0])); L = [np.r_[0, np.cumsum(np.hypot(*np.diff(q, axis=0).T))] for q in (a[:i0+1], a[i0:])]
    th = np.r_[np.pi*L[0]/L[0][-1], (np.pi+np.pi*L[1]/L[1][-1])[1:]]; circ = np.c_[.5+.5*np.cos(th), .5*np.sin(th)]; T = lambda r, k: np.interp(r, P6[:, 0], P6[:, k])
    pitch = tip_pitch-T(5.029, 2); z = np.unique(np.r_[np.linspace(.42, 5.029, 420), P6[P6[:, 0] < 5.029, 0], np.linspace(5.029, 5.06, 5)]); out = []
    for r in z:
        c, tw, t, ax = (T(r, k) for k in (1, 2, 3, 4)); w = np.clip((t/c-.2095)/(1-.2095), 0, 1); s = a*(1-w)+circ*w
        ys = s[:, 1]*(t/c)/np.ptp(s[:, 1]) if w > 0 else s[:, 1]
        p = closed(np.c_[ys*c, (s[:, 0]-ax/100)*c]); g = -math.radians(tw+pitch); x = p[:, 0]*math.cos(g)-p[:, 1]*math.sin(g); y = p[:, 0]*math.sin(g)+p[:, 1]*math.cos(g); out.append(np.c_[x, y, np.full(len(x), r)])
    return dict(P=np.array(out), z=z, span=z, R=5.029, r_hub=.52, chord=lambda r: T(r, 1), twist=lambda r: T(r, 2)+pitch)

# ------------------------------------------------------------------ our blade: the outer line of cad/blade.py, the same function the solids are lofted through
def ours_sections():
    """asks cad/blade.py for its outer surface, and keeps it in flow/data/our_blade.npz so that the mesh can be made without the CAD library"""
    f = HERE/'data/our_blade.npz'
    try:
        sys.path.insert(0, str(ROOT/'cad')); import blade as B; from params import make
    except ImportError: print('no CAD library: outer surface from', f); return dict(np.load(f))
    b = B.Blade(make()); S = np.unique(np.r_[np.linspace(0, 1, 361), .9985, .9995]); o = []
    for s in S: p = b.loop(float(s))[1]; o.append(p)
    q = dict(s=S, loop=np.array(o, 'f4'), twist=np.array([B._i(B.BS['twist'], s) for s in S]), prebend=np.array([B._i(B.BS['prebend'], s)*b.k for s in S]), chord=np.array([B._i(B.BS['chord'], s)*b.k for s in S]), L=b.L/1000, hub_r=b.P.hub_r/1000, cone=float(b.P.cone))
    np.savez_compressed(f, **q); return q
def ours(pitch=0., cone=None, bent=None):
    """pitch in degrees towards feather, about the pitch axis; bent: rows [span m, added x, added y, turn rad (nose up positive)] from sim/turbine.js (data/bent_10.json); the 0.3 m by which a bent blade reaches less far out is left out"""
    q = ours_sections(); L, hub = float(q['L']), float(q['hub_r']); cone = math.radians(float(q['cone']) if cone is None else cone); out = []
    S = q['s']; ext = [1+1e-3*k for k in (1, 2, 3)]; z = np.r_[S, ext]*L
    for k in range(len(z)):
        j = min(k, len(S)-1); p = closed(q['loop'][j].astype(float)/1000); g = -math.radians(q['twist'][j]); x0, y0, g1 = q['prebend'][j], 0., 0.
        if bent is not None: b = np.asarray(bent); dx, y0, g1 = (np.interp(S[j]*L, b[:, 0], b[:, c]) for c in (1, 2, 3)); x0 = x0+dx
        g = g+g1; x = p[:, 0]*math.cos(g)-p[:, 1]*math.sin(g)+x0; y = p[:, 0]*math.sin(g)+p[:, 1]*math.cos(g)+y0
        a = -math.radians(pitch); x, y = x*math.cos(a)-y*math.sin(a), x*math.sin(a)+y*math.cos(a); zz = hub+z[k]
        out.append(np.c_[x*math.cos(cone)-zz*math.sin(cone), y, zz*math.cos(cone)+x*math.sin(cone)])
    P = np.array(out); tip = P[len(S)-1].mean(0); R = float(np.hypot(tip[1], tip[2]))
    return dict(P=P, z=hub+z, span=z, R=R, r_hub=4.25, chord=lambda r: np.interp(r, np.hypot(P[:, :, 1].mean(1), P[:, :, 2].mean(1)), np.r_[q['chord'], [q['chord'][-1]]*3]), L=L, hub=hub, cone=math.degrees(cone))
def distance_to_solid(folder, stations=60):
    """how far the surface used for the flow lies from the solids in the pictures. The solids of the blade's skin are cut at many stations; from every point of our section there the distance to the nearest cut line is taken, none left out"""
    q = ours_sections(); L = float(q['L']); segs = []; T = []
    for f in sorted(pathlib.Path(folder).glob('*.npz')):
        if f.stem.startswith(('shell_ss', 'shell_ps', 'te_', 'tip_', 'le_')): m = np.load(f); V = m['V'].astype('f8'); V = V if V[:, 2].max() < 1000 else V/1000; T.append(V[m['F']])
    T = np.concatenate(T); zl, zh = T[..., 2].min(1), T[..., 2].max(1); all_ = []; print('station m, middle, 95 %, largest distance mm')
    for z in np.linspace(.01, .995, stations)*L:
        t = T[(zl < z) & (zh > z)]; A, B = [], []
        up = t[..., 2] > z; lone = np.where(up.sum(1) == 1, up.argmax(1), (~up).argmax(1)); r = np.arange(len(t)); p0 = t[r, lone]; ends = []
        for o in (1, 2): p1 = t[r, (lone+o) % 3]; w = (z-p0[:, 2])/(p1[:, 2]-p0[:, 2]); ends.append((p0+(p1-p0)*w[:, None])[:, :2])
        a, e = ends[0], ends[1]-ends[0]; j = np.interp(z/L, q['s'], np.arange(len(q['s']))); i = min(int(j), len(q['s'])-2); w = j-i; p = (q['loop'][i]*(1-w)+q['loop'][i+1]*w)/1000.; g = -math.radians(np.interp(z/L, q['s'], q['twist'])); p = np.c_[p[:, 0]*math.cos(g)-p[:, 1]*math.sin(g)+np.interp(z/L, q['s'], q['prebend']), p[:, 0]*math.sin(g)+p[:, 1]*math.cos(g)]
        u = np.clip(((p[:, None]-a)*e).sum(2)/np.maximum((e*e).sum(1), 1e-12), 0, 1); d = 1000*np.hypot(*np.moveaxis(a+u[..., None]*e-p[:, None], 2, 0)).min(1); all_.append(d)
        if len(all_) % 6 == 1: print(f'{z:7.1f} {np.median(d):7.2f} {np.percentile(d, 95):7.2f} {d.max():7.2f}')
    d = np.concatenate(all_); print(f'all: {len(d)} points, middle {np.median(d):.2f} mm, 95 % {np.percentile(d, 95):.2f}, 99 % {np.percentile(d, 99):.2f}, largest {d.max():.1f}')
if __name__ == '__main__':
    if len(sys.argv) > 1: distance_to_solid(sys.argv[1])
