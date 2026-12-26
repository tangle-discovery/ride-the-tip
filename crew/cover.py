"""Nacelle cover: sandwich panels with bolted inward flanges, ribs, insulation, mounts; roof with walkways, hatches, masts, lights; hoist deck behind the coolers; belly and rear wall. Frame nacelle, millimetres.
Everything on the skin is placed with (x, w, d): x along the machine at the height of the joint, w once round (0 port joint, .5 crown, 1 starboard joint, 1.5 belly, 2 port joint), d depth inwards from the outer surface.
The outer surface is P.cover_half of cad/nacelle.py, made smooth between its sections. Sizes of panels, ribs, bolts and fittings: assumed. The hoist deck is our own design and is not in the load calculation.
Opened machine: everything above z 1480 and to port of y = -4200 goes. Names beginning with 'lift_' are gone, 'ustar_' is the starboard upper wall that stays as a cut shell (leave these out and the whole upper cover is off)."""
import ast, re, math, functools, os, sys, faulthandler, time, pickle, hashlib, inspect, shutil, pathlib
import numpy as np
from scipy.interpolate import PchipInterpolator
from layout import P, S, FLOOR, MEZZ
from build123d import *
from lib import Part
import kit
from letters import lettering, NUMBER                                                  # the same outlines on nacelle, tower and transition piece
from kit import _face, _poly, _so, _all, _one, _rr
from OCP.BRepOffsetAPI import BRepOffsetAPI_ThruSections
from OCP.BRepBuilderAPI import BRepBuilderAPI_MakeWire, BRepBuilderAPI_MakeEdge, BRepBuilderAPI_MakeSolid, BRepBuilderAPI_Sewing
from OCP.BRepFill import BRepFill
from OCP.gp import gp_Pnt, gp_Trsf
from OCP.BinTools import BinTools
from OCP.TopoDS import TopoDS_Shape
from OCP.TopLoc import TopLoc_Location
from OCP.TopAbs import TopAbs_ShapeEnum
REPLACES = ['nacelle_cover_upper', 'nacelle_cover_lower', 'met_mast', 'wind_sensor', 'aviation_light']
OPEN = {}; COAT = {}; FINE = {a+f'panel_{b}'+c: t for a in ('', 'lift_', 'ustar_') for c in ('', '_cut') for b, t in (('outer_skin', 2.), ('core', 2.), ('inner_skin', 2.))}|{a+b+c: 2. for a in ('', 'lift_', 'ustar_') for c in ('', '_cut') for b in ('insulation_mat', 'rib_top_hat', 'stringer', 'joint_flange')}|{a+b: .4 for a in ('', 'lift_', 'ustar_') for b in ('identification', 'identification_roof')}      # paint must not sink under the facets of the skin
YC, ZC = -4200., 1480.; CUTBOX = ('box', -9000, 9000, YC, 9000, ZC, 14000)
RINGS = [-5110, -3450, -1250, 700, 2600, 4060, 5700, 7000]                             # panel joints across, nominal x
WUP = [0, .11, .215, .30, .42, .58, .70, .785, .89, 1.]; WALL = WUP+[1+w for w in WUP[1:]]   # panel joints along
G = 12.5                                                                               # half a joint
RT = P.tower_od[-1]/2; RHOLE = RT+900
SH = Location((-P.overhang, 0, P.tt_hub), (0, P.tilt, 0))                              # shaft frame seen from the nacelle
T = lambda x, y, z: Location((x, y, z)); Rx = lambda a: Location((0, 0, 0), (a, 0, 0)); Ry = lambda a: Location((0, 0, 0), (0, a, 0)); Rz = lambda a: Location((0, 0, 0), (0, 0, a)); UP = Location()
def ext(f, v): s = kit._ext(f, v); return s if s.volume > 0 else Solid(_so(s.wrapped.Reversed()))
def poly3(pts, v): return ext(_face(_poly(pts)), v)
def closed(l): return [t if t.volume > 0 else Solid(_so(t.wrapped.Reversed())) for t in l if abs(t.volume) > 1e4]      # crumbs of a cut away, the others with their skin outwards
def frame_(a, b, c, d, r1, r2, z0, h): return ext(_face(_poly([(*p, z0) for p in _rr(a, b, r1)]), _poly([(*p, z0) for p in _rr(c, d, r2)])), (0, 0, h))
rng = lambda a, b=None, c=1: [float(x) for x in (np.arange(a) if b is None else np.arange(a, b, c))]
mv = lambda s, l: [q.moved(l) for q in s.solids()]
def beam(p, q, a, b, t, up=(0, 0, 1)):
    """hollow section, a wide, b high, from p to q"""
    p, q = Vector(*p), Vector(*q); d = q-p; y = Vector(*up).cross(d.normalized()); return kit.box(round(d.length, 2), a, b, t).moved(Plane(origin=p, x_dir=d, z_dir=d.cross(y)).location)
# ------------------------------------------------------------------ the surface
class Skin:
    def __init__(s, nx=481):
        g = [P.cover_half(t, 0, 513) for t in (True, False)]; ring = np.concatenate([g[0], g[1][:, ::-1][:, 1:]], 1); s.xc = ring[:, 0, 0]
        s.x = np.linspace(s.xc[0], s.xc[-1], nx); s.nw = ring.shape[1]; q = PchipInterpolator(s.xc, ring, axis=0)(s.x)
        k = 6; pad = np.concatenate([q[:, -1-k:-1], q, q[:, 1:1+k]], 1); dw = pad[:, 2*k:]-pad[:, :-2*k]; dx = np.gradient(q, axis=0); n = np.cross(dw, dx); n /= np.linalg.norm(n, axis=2, keepdims=True)
        n *= np.sign((n*(q-np.array([0, 0, 4600.])))[nx//2, 100].sum()); s.q, s.n = q, n
    def _i(s, A, x, w):
        x, w = np.broadcast_arrays(np.asarray(x, float), np.asarray(w, float)); u = np.clip((x-s.x[0])/(s.x[-1]-s.x[0]), 0, 1)*(len(s.x)-1); v = np.where(w == 2, 2., w % 2)/2*(s.nw-1)
        i = np.minimum(u.astype(int), len(s.x)-2); j = np.minimum(v.astype(int), s.nw-2); a, b = (u-i)[..., None], (v-j)[..., None]
        return (A[i, j]*(1-b)+A[i, j+1]*b)*(1-a)+(A[i+1, j]*(1-b)+A[i+1, j+1]*b)*a
    def n_(s, x, w): n = s._i(s.n, x, w); return n/np.linalg.norm(n, axis=-1, keepdims=True)
    def p(s, x, w, d=0.): return s._i(s.q, x, w)-np.asarray(d, float)[..., None]*s.n_(x, w)
    def arc(s, x, w): return np.linalg.norm(s.p(x, np.asarray(w)+.004)-s.p(x, np.asarray(w)-.004), axis=-1)/.008       # mm per unit of w
    def lng(s, x, w): x = np.clip(x, s.x[0]+10, s.x[-1]-10); return np.linalg.norm(s.p(x+10, w)-s.p(x-10, w), axis=-1)/20      # mm per mm of nominal x
if not hasattr(P, 'cover_half'): from assembly import all_parts; all_parts(P)
K = Skin()
def M_(l): t = l.wrapped.Transformation(); return np.array([[t.Value(r, c) for c in range(1, 5)] for r in range(1, 4)])
def skin_z(l, x, y, d, u, w):
    """height of the surface at depth d over the point x, y of the frame l; u, w: a place near by"""
    M = M_(l); g = lambda u, w: (K.p(u, w, d)-M[:, 3])@M[:, :3]
    for _ in range(14):
        q = g(u, w); e = q[:2]-[x, y]
        if abs(e).max() < 1e-3: break
        h = -2 if u > K.x[-1]-3 else 2; a, b = (g(u+h, w)-q)[:2]/h, (g(u, w+1e-4)-q)[:2]/1e-4; v = np.linalg.solve(np.array([a, b]).T, -e); u = float(np.clip(u+v[0], K.x[0], K.x[-1])); w += float(v[1])
    return float(q[2])
def solve(f, a, b):
    fa = f(a) > 0
    for _ in range(36):
        m = (a+b)/2
        if (f(m) > 0) == fa: a = m
        else: b = m
    return (a+b)/2
def _find(x, k, v, a, b):
    W = np.linspace(a, b, 129); q = K.p(np.full(129, min(max(x, K.x[0]), K.x[-1])), W)[:, k]-v; i = np.flatnonzero(q[:-1]*q[1:] <= 0); u = x; w = float(W[i[0]]-q[i[0]]*(W[i[0]+1]-W[i[0]])/(q[i[0]+1]-q[i[0]])) if len(i) else float(W[np.argmin(abs(q))])
    for _ in range(12):
        u = float(np.clip(u, K.x[0], K.x[-1])); p = K.p(u, w); e = p[[0, k]]-[x, v]
        if abs(e).max() < 1e-6: break
        h = -2 if u > K.x[-1]-3 else 2; A = np.array([(K.p(u+h, w)-p)[[0, k]]/h, (K.p(u, w+1e-4)-p)[[0, k]]/1e-4]).T; s = np.linalg.solve(A, -e); u += float(s[0]); w = float(np.clip(w+s[1], a, b))
    return float(np.clip(u, K.x[0], K.x[-1])), w
@functools.lru_cache(None)
def roof(x, y): return _find(x, 1, y, .02, .98)                                        # (nominal x, w) of the roof over x, y
@functools.lru_cache(None)
def belly(x, y): return _find(x, 1, y, 1.02, 1.98)
@functools.lru_cache(None)
def side(x, z, port=True):
    up = z > K.p(x, 0.)[2]; return _find(x, 2, z, *(((0, .4) if up else (1.6, 2-1e-9)) if port else ((.6, 1) if up else (1, 1.4))))
def zroof(x, y, d=0.): return float(K.p(*roof(x, y), d)[2])
def zbelly(x, y, d=0.): return float(K.p(*belly(x, y), d)[2])
def at(x, w, d=0., rot=0.):
    """place on the skin: z outwards, x along the machine"""
    n = K.n_(x, w); t = K.p(min(x+5, K.x[-1]), w)-K.p(max(x-5, K.x[0]), w); t = t-n*(t@n); return Plane(origin=Vector(*K.p(x, w, d)), x_dir=Vector(*t), z_dir=Vector(*n)).location*Rz(rot)
def at_in(x, w, d=45., rot=0.): return at(x, w, d, rot)*Rx(180)                        # stands on the inside, z inwards
def sag(l, a, b, d, u, w): return max(skin_z(l, i*a/2, j*b/2, d, u, w) for i in (-1, 0, 1) for j in (-1, 0, 1))
def seat(u, w, a, b, rot=0.): l = at(u, w, 0, rot); return l*T(0, 0, max(0., sag(l, a, b, 0., u, w))+.05)        # a flat plate a x b that just touches the outside
def seat_in(u, w, a, b, d=45.05, rot=0.): l = at_in(u, w, d, rot); return l*T(0, 0, max(0., sag(l, a, b, d, u, w))+.05)
def pad(l, a, b, top, d, u, w, n=5):
    """packing between a flat face (height top in the frame l) and the curved skin at depth d"""
    X, Y = np.linspace(-a/2, a/2, n), np.linspace(-b/2, b/2, n); Z = [[skin_z(l, x, y, d, u, w) for y in Y] for x in X]; B = [[(X[i], Y[j], Z[i][j]) for j in range(n)] for i in range(n)]; U = [[(X[i], Y[j], top) for j in (0, -1)] for i in (0, -1)]; k = range(n-1)
    F = [_poly(t) for i in k for j in k for t in ((B[i][j], B[i+1][j], B[i+1][j+1]), (B[i][j], B[i+1][j+1], B[i][j+1]))]+[_poly([U[0][0], U[1][0], U[1][1], U[0][1]]), _poly([*B[0], U[0][1], U[0][0]]), _poly([*B[-1], U[1][1], U[1][0]]), _poly([*[r[0] for r in B], U[1][0], U[0][0]]), _poly([*[r[-1] for r in B], U[1][1], U[0][1]])]
    sew = BRepBuilderAPI_Sewing(1e-3); [sew.Add(_face(t).wrapped if hasattr(_face(t), 'wrapped') else _face(t)) for t in F]; sew.Perform(); s = Solid(BRepBuilderAPI_MakeSolid(Compound(sew.SewedShape()).shells()[0].wrapped).Solid()); return (s if s.volume > 0 else Solid(_so(s.wrapped.Reversed()))).moved(l)
XG = np.array([*np.arange(-5000., -4600, 200), -4640, -4560, -4460, -4340, -4180, -4020, -3930, -3860, -3760, *np.arange(-3600., -2700, 180), -2640, -2560, -2440, *np.arange(-2200., -700, 300), -640, *np.arange(-340., 5700, 300), 5850, 6000, 6150, 6300, 6420, 6530, 6620, 6690, 6750, 6790, 6825, 6860, 6895, 6930, 6965])        # everything on the shell is drawn through the same sections, closer where it turns: behind the nose and towards the rear
def gx(a, b, n):
    v = XG[(XG > a+45) & (XG < b-45)] if b < 6850 else XG[(XG > a+20) & (XG < b-20)]; return np.array([a, *v, b]) if len(v) else np.linspace(a, b, 3)
# ------------------------------------------------------------------ solids on the surface
def _solid(t): t.CheckCompatibility(False); t.Build(); s = Solid(_so(t.Shape())); return s if s.volume > 0 else Solid(_so(s.wrapped.Reversed()))
def net(P, xs, ws):
    """smooth face through a net of points, in the parameters of the shell itself: neighbours with other sections lie on the same surface to a fraction of a millimetre"""
    from scipy.interpolate import make_interp_spline; from OCP.Geom import Geom_BSplineSurface; from OCP.collections import Array2_gp_Pnt, Array1_double, Array1_int; from OCP.BRepBuilderAPI import BRepBuilderAPI_MakeFace
    def kn(t):
        u, m = np.unique(t, return_counts=True); a = Array1_double(1, len(u)); b = Array1_int(1, len(u)); [(a.SetValue(i+1, float(u[i])), b.SetValue(i+1, int(m[i]))) for i in range(len(u))]; return a, b
    kx, kw = min(3, len(xs)-1), min(3, len(ws)-1); v = np.asarray(ws, float)*21700; A = make_interp_spline(xs, P, kx, axis=0); B = make_interp_spline(v, A.c, kw, axis=1); c = B.c if B.c.shape[0] == len(xs) else np.moveaxis(B.c, 0, 1)
    g = Array2_gp_Pnt(1, len(xs), 1, len(ws)); [g.SetValue(i+1, j+1, gp_Pnt(*map(float, c[i, j]))) for i in range(len(xs)) for j in range(len(ws))]
    (a, m), (b, n) = kn(A.t), kn(B.t); return BRepBuilderAPI_MakeFace(Geom_BSplineSurface(g, a, b, m, n, kx, kw), 1e-6).Face()
def loft(O, I, xs, ws):
    from OCP.BRepTools import BRepTools; from OCP.BRep import BRep_Tool; from OCP.BRepAdaptor import BRepAdaptor_Surface
    sew = BRepBuilderAPI_Sewing(.05); E = []
    for P in (O, I):
        f = net(P, xs, ws); sew.Add(f); S = BRep_Tool.Surface_s(f); u0, u1, v0, v1 = BRepAdaptor_Surface(f).FirstUParameter(), BRepAdaptor_Surface(f).LastUParameter(), BRepAdaptor_Surface(f).FirstVParameter(), BRepAdaptor_Surface(f).LastVParameter(); E.append([BRepBuilderAPI_MakeEdge(c).Edge() for c in (S.UIso(u0), S.UIso(u1), S.VIso(v0), S.VIso(v1))])
    [sew.Add(BRepFill.Face_s(a, b)) for a, b in zip(*E)]; sew.Perform()
    s = Solid(BRepBuilderAPI_MakeSolid(Compound(sew.SewedShape()).shells()[0].wrapped).Solid()); return s if s.volume > 0 else Solid(_so(s.wrapped.Reversed()))
def patch(x0, x1, w0, w1, d0, d1, e=0., nx=0, nw=0):
    """piece of shell between the depths d0 and d1; e: every edge set back by e mm"""
    wm = (w0+w1)/2; xm = (x0+x1)/2; L = K.lng(xm, wm)*(x1-x0); W = K.arc(xm, wm)*(w1-w0); nx = nx or max(3, int(L/300)+1); nw = nw or int(np.clip(W/170, 4, 18))
    a, b = x0+e/K.lng(x0+20, wm), x1-e/K.lng(x1-20, wm); O, I = [], []
    xs = gx(a, b, nx); ws = np.linspace(w0, w1, nw)
    for x in xs:                                                                           # the edges run square to the shell: w slides with x, the parameter of the net does not
        f = e/K.arc(x, wm); w = np.linspace(w0+f, w1-f, nw); O.append(K.p(x, w, np.full(nw, d0))); I.append(K.p(x, w, np.full(nw, d1)))
    return loft(np.array(O), np.array(I), xs, ws)
def path(xs, ws):
    x, w = np.broadcast_arrays(np.asarray(xs, float), np.asarray(ws, float)); q = K.p(x, w); n = K.n_(x, w); gx_, gw = np.gradient(x), np.gradient(w); h = 2/np.maximum(np.hypot(gx_, gw*21700), 1e-9); t = K.p(np.clip(x+gx_*h, K.x[0], K.x[-1]), w+gw*h)-K.p(np.clip(x-gx_*h, K.x[0], K.x[-1]), w-gw*h); t /= np.linalg.norm(t, axis=1, keepdims=True); s = np.cross(n, t); s /= np.linalg.norm(s, axis=1, keepdims=True); return q, n, s, t
def strip(xs, ws, prof, straight=False, feet=-1e9):
    """profile [(a across, d inwards), ...] drawn along a line on the skin; straight: flat from section to section, which the kernel bores many times faster; feet: points of the profile down to this depth follow the skin sideways, for a rib across the cover"""
    q, n, s, _ = path(xs, ws)
    if len(q) > 2 and not straight:
        l = np.r_[0, np.cumsum(np.linalg.norm(np.diff(q, axis=0), axis=1))]; Q = [q-n*d+s*a if d > feet else K.p(np.asarray(xs)+a*np.sign(s[:, 0])/K.lng(np.asarray(xs), np.asarray(ws)), ws, np.full(len(q), d)) for a, d in prof]; sew = BRepBuilderAPI_Sewing(1e-2); [sew.Add(net(np.stack([a, b], 1), l, [0, 1])) for a, b in zip(Q, Q[1:]+Q[:1])]
        if feet > 0:                                                                        # the end of a bent hat is not flat: five strips from the lower line to the upper one
            ed = lambda a, b: BRepBuilderAPI_MakeEdge(gp_Pnt(*map(float, a)), gp_Pnt(*map(float, b))).Edge(); m = len(Q); [sew.Add(BRepFill.Face_s(ed(Q[j][i], Q[j+1][i]), ed(Q[m-1-j][i], Q[m-2-j][i]))) for i in (0, -1) for j in range(m//2-1)]
        for i in () if feet > 0 else (0, -1): c = _face(_poly([p[i] for p in Q])); sew.Add(c.wrapped if hasattr(c, 'wrapped') else c)
        sew.Perform(); t = Solid(BRepBuilderAPI_MakeSolid(Compound(sew.SewedShape()).shells()[0].wrapped).Solid()); return t if t.volume > 0 else Solid(_so(t.wrapped.Reversed()))
    t = BRepOffsetAPI_ThruSections(True, True, 1e-2); [t.AddWire(_poly([q[i]-n[i]*d+s[i]*a for a, d in prof])) for i in range(len(q))]; return _solid(t)
rect = lambda a0, a1, d0, d1: [(a0, d0), (a1, d0), (a1, d1), (a0, d1)]
def wline(x, w0, w1, step=260.): n = max(3, int(K.arc(x, (w0+w1)/2)*abs(w1-w0)/step)+1); return np.full(n, x), np.linspace(w0, w1, n)
def xline(x0, x1, w, step=300.): x = gx(x0, x1, max(3, int(abs(x1-x0)/step)+1)); return x, np.full(len(x), w)
def along(xs, ws, pitch, end=100.):
    """points every pitch mm on the line: (x, w)"""
    u = np.linspace(0, 1, 200); x = np.interp(u, np.linspace(0, 1, len(xs)), xs); w = np.interp(u, np.linspace(0, 1, len(ws)), ws); l = np.r_[0, np.cumsum(np.linalg.norm(np.diff(K.p(x, w), axis=0), axis=1))]
    if l[-1] < 2*end+20: return []
    n = max(2, int(round((l[-1]-2*end)/pitch))+1); return [(float(np.interp(a, l, x)), float(np.interp(a, l, w))) for a in np.linspace(end, l[-1]-end, n)]
def lat(X, W, x, w):
    """origin on the skin, outward normal and sideways direction at a point of a line"""
    i = 1e-3; q, n, s, t = path([x-i*(X[-1]-X[0]), x, x+i*(X[-1]-X[0])], [w-i*(W[-1]-W[0]), w, w+i*(W[-1]-W[0])]); return q[1], n[1], s[1], t[1]
# ------------------------------------------------------------------ what is in the way of ribs, stringers and mats
HATCH_R = [(1930, 3400), (1930, -3400)]; BH = (4200, 5600, -900, 900); TR = (5870, 6730, -430, 430)      # roof hatches, belly hatch, trunk to the hoist deck
JOINT = 75.                                                                            # ribs, stringers and mats end this far from the middle of a joint: room for the flange, its bolts and a spanner
FRONT = 140.                                                                           # length of the front ring on the shell
INT = [(2780, 3990, 5600, 6960, 1), (2750, 3900, 5400, 6850, 0), (-1080, 780, 5400, 6850, 0), (-1080, 780, 2380, 3900, 0), (2750, 3900, 2380, 3600, 0), (4240, 5540, 2380, 3350, 1), (4240, 5540, 5400, 6600, 0)]      # openings in the walls: x0, x1, z0, z1, port
POST = [(5300, y) for y in (-6000, -3000, 0, 3000, 6000)]; PIPE_Y = (4600, 4960, -4600, -4960); CX, CY, CW = P.hoist_column; TP = [(5300, CY), (5300, -CY), (CX, CY), (CX, -CY)]      # cooler posts, coolant pipes, posts of the hoist deck
OUTR = (-3000., -2600., -1000., 1000., 3065., 4345., 5900.); TOPM = (-1000., 1000., 5900.)       # outriggers of the main frame (crew/yaw.py), those with a rubber foot on top as well
BLOCK = [(x-165, x+165, *y, *z) for xs, z in ((OUTR, (600, 1115)), (TOPM, (1310, 1560))) for x in xs for y in ((5000, 7000), (-7000, -5000))]+[(-9000, 9000, -9000, 9000, FLOOR-90, FLOOR+45)]+[(x-680, x+680, y-580, y+580, 8000, 11000) for x, y in HATCH_R]+[(BH[0]-140, BH[1]+140, BH[2]-140, BH[3]+140, -1000, 400)]+[(a-60, b+60, *((5000, 7000) if p else (-7000, -5000)), c-60, d+60) for a, b, c, d, p in INT]+[(x-r, x+r, y-r+10, y+r-10, 7000, 10500) for x, y in POST+TP for r in (160 if x > 6000 else 130,)]+[(TR[0]-90, TR[1]+90, TR[2]-90, TR[3]+90, 8000, 11000)]
RIBBLOCK = [(-9000, 9000, -9000, 9000, FLOOR-275, FLOOR-89)]+[(x-235, x+235, *y, z-205, z+205) for x, z in ((-2950, 3950), (3700, 3990)) for y in ((5000, 7000), (-7000, -5000))]+[(4330, 4850, *sorted((s*4420, s*5140)), 8900, 10200) for s in (1, -1)]      # ribs and stringers also keep clear of the edge beam of the floor (crew/yaw.py) and of the coolant pipes and of the lifting points in the walls
RIBBLOCK += [(x-235, x+330, y-235, y+235, 8000, 11000) for x, y in ((-2750, 2350), (-2750, -2350), (3400, 2650))]      # and of the ducts of the ventilators
CAPBLOCK = [(a-100, b+100, *((5000, 7000) if p else (-7000, -5000)), d+50, d+200) for a, b, c, d, p in INT]      # gutters over the intakes
def blocked(q, more=()):
    m = (np.hypot(q[..., 0], q[..., 1]) < RHOLE+40) & (q[..., 2] < 400)
    for b in [*BLOCK, *more]: m |= (q[..., 0] > b[0]) & (q[..., 0] < b[1]) & (q[..., 1] > b[2]) & (q[..., 1] < b[3]) & (q[..., 2] > b[4]) & (q[..., 2] < b[5])
    return m
def free(xs, ws, wide=0., least=200., more=()):
    """the stretches of a line on the skin that nothing blocks: list of (xs, ws)"""
    n = 400; u = np.linspace(0, 1, n); x = np.interp(u, np.linspace(0, 1, len(xs)), xs); w = np.interp(u, np.linspace(0, 1, len(ws)), ws); q, _, s, _ = path(x, w); m = blocked(q, more)
    if wide: m |= blocked(q+s*wide, more) | blocked(q-s*wide, more)
    out = []; i = 0
    while i < n:
        if m[i]: i += 1; continue
        j = i
        while j+1 < n and not m[j+1]: j += 1
        L = np.linalg.norm(np.diff(q[i:j+1], axis=0), axis=1).sum()
        if L > least: k = max(3, int(L/260)+1); v = np.linspace(u[i], u[j], k) if x[j]-x[i] < 1 else np.interp(gx(x[i], x[j], k), x, u); out.append((np.interp(v, u, x), np.interp(v, u, w)))
        i = j+1
    return out
def off_joints(x, w):
    """distance of a point of the skin from the nearest joint; the raised ones count from the edge of their cap"""
    return min([abs(x-r)*float(K.lng(r, w))-(50 if r in (RINGS[3], RINGS[6]) else 0) for r in RINGS]+[abs((w-j+1) % 2-1)*float(K.arc(x, w)) for j in WALL])
def nudge(x, y, dx, dy, half, room=32.):
    """shift a foot on the roof along (dx, dy) until its bolts at +-half miss the joints"""
    for k in range(0, 260, 10):
        for g in (1, -1):
            p = x+g*k*dx, y+g*k*dy
            if all(off_joints(*roof(p[0]+a, p[1]+b)) > room for a in (-half, 0, half) for b in (-half, 0, half)): return p
    return x, y
def stringers():
    """lines of the stringers along the cover: (xs, ws), in stretches between joints, ribs and openings"""
    out = []; e = sorted(RINGS+RX)
    for a, b in zip(WALL[:-1], WALL[1:]):
        for w in ((a+(b-a)/3, a+2*(b-a)/3) if b-a > .1 else ((a+b)/2,)):
            for x0, x1 in zip(e[:-1], e[1:]):
                l = lambda x: (112 if x in RX else FRONT if x == RINGS[0] else JOINT)/min(1., K.lng(x+20, w), K.lng(x-20, w) if x > RINGS[0] else 1.)
                if x1-x0 >= 350 and x1 <= 6900: out += free(*xline(x0+l(x0), x1-l(x1), w), 60, 250, RIBBLOCK)
    return out
stringers = functools.lru_cache(None)(stringers)
VENTS = ((-2750, 2350), (-2750, -2350), (3400, 2650))                                    # ventilators on the roof
vent_at = lambda: [seat(*roof(x, y), 560, 560) for x, y in VENTS]
RELIEF = ((-2064, 7220), (-988, 7220), (-10, 7220))                                       # burst ducts of the switchgear through the starboard wall (crew/cooling.py brings them to y -6240)
LIFT = [(x, s*4550, None) for x in (-1465, -200, 2880) for s in (1, -1)]+[(x, z, s) for x, z in ((-2950, 3950), (3700, 3990)) for s in (True, False)]      # lifting points: x, y on the roof or x, z on a side
lift_uw = lambda: [roof(a, b) if p is None else side(a, b, p) for a, b, p in LIFT]
# ------------------------------------------------------------------ the list
class List:
    def __init__(s): s.out, s.names = [], {}; OPEN.clear(); COAT.clear()
    def reg(s, lo, hi):
        """what the opened machine does with something between lo and hi"""
        up = (lo[2]+hi[2])/2 > 4700
        if hi[2] <= ZC or hi[1] <= YC: return 'ustar_' if up else ''
        if lo[2] >= ZC and lo[1] >= YC: return 'lift_'
        return ('ustar_' if up else '')+'cut_'
    def put(s, name, mat, sol, what, held='bolts', **q):
        """solids in the frame nacelle, sorted by what the opened machine keeps. Three or more copies of the same solid are drawn once and placed"""
        g = {}
        def walk(z):
            if isinstance(z, (list, tuple)): [walk(t) for t in z]
            else:
                for t in z.solids(): b = t.bounding_box(optimal=False); g.setdefault(s.reg(tuple(b.min), tuple(b.max)), []).append(t)
        walk(sol)
        for r, l in g.items():
            same, k = {}, 0
            for t in l: same.setdefault(hash(t.wrapped.Located(TopLoc_Location())) if 'cut_' not in r else 0, []).append(t)
            rest = [t for c in same.values() if len(c) < 3 or 'cut_' in r for t in c]
            for c in same.values():
                if len(c) > 2 and 'cut_' not in r: k += 1; s._add(r, f'{name}_{k}', mat, Solid(c[0].wrapped.Located(TopLoc_Location())), [Location(t.wrapped.Location()) for t in c], what, held, **q)
            if rest: s._add(r, name, mat, rest, None, what, held, **q)
        s.names = {n: 1 for n in s.names if not (n.startswith(name+'_') and n[len(name)+1:].isdigit())}; s.names[name] = 1
    def pla(s, name, mat, solid, locs, what, held='bolts', **q):
        """one solid at many places"""
        g = {}
        for l in locs: o = l.position; r = 'lift_' if o.Y > YC and o.Z > ZC else 'ustar_' if o.Z > 4700 else ''; g.setdefault(r, []).append(l)
        for r, l in g.items(): s._add(r, name, mat, solid, l, what, held, **q)
    def _add(s, r, name, mat, sol, locs, what, held, coat=None, **q):
        n = r.replace('cut_', '')+name+('_cut' if 'cut_' in r else ''); s.names[name] = 1
        sh = sol if locs else (Compound(children=list(sol)) if len(sol) > 1 else sol[0]); s.out.append(Part(n, mat, 'nacelle', sh, group='cover', what=what, held_by=held, kind='assumed', **({'at': locs} if locs else {}), **q))
        if 'cut_' in r: OPEN[n] = CUTBOX
        elif r == 'lift_': OPEN[n] = 'drop'
        if coat: COAT[n] = coat
STOREDIR = pathlib.Path(os.environ.get('CREW_DIR', os.path.expanduser('~/scratch/crew')))/'cache/cover_sections'
def load_bin(f): s = TopoDS_Shape(); BinTools.Read_s(s, f); return Compound(s) if s.ShapeType() == TopAbs_ShapeEnum.TopAbs_COMPOUND else Solid(s)
def lazy(f): return lambda: load_bin(f)
def section(f, key):
    """the parts of one chapter, from the store when neither it nor the tools above have changed"""
    d = STOREDIR/f'{f.__name__}.{key}'
    if not (d/'list.pkl').exists():
        A = List(); f(A, np.random.default_rng(sum(f.__name__.encode()))); flush(A); d.mkdir(parents=True, exist_ok=True); rec = []
        for q in A.out: s = q.solid(); BinTools.Write_s(s.wrapped, str(d/(q.name+'.bin'))); rec.append((q.name, q.material, [np.array([[l.wrapped.Transformation().Value(r, c) for c in range(1, 5)] for r in range(1, 4)]) for l in q.at], q.what, q.held_by, len(s.solids()), q.fill))
        (d/'list.pkl').write_bytes(pickle.dumps((rec, dict(OPEN), dict(COAT), sorted(A.names)))); [shutil.rmtree(o, ignore_errors=True) for o in STOREDIR.glob(f.__name__+'.*') if o != d]
    return d, pickle.loads((d/'list.pkl').read_bytes())
def loc_of(m): t = gp_Trsf(); t.SetValues(*map(float, m.ravel())); return Location(t)
def tools(text):
    """the source of those tools of kit.py that this text uses, straight or through others: the rest of kit.py may change without a new build"""
    k = (pathlib.Path(__file__).resolve().parent/'kit.py').read_text(); d = {}
    for t in ast.parse(k).body:
        for n in [t.name] if hasattr(t, 'name') else [q.id for g in getattr(t, 'targets', ()) for q in ast.walk(g) if isinstance(q, ast.Name)]: d[n] = ast.get_source_segment(k, t)
    seen, todo = set(), {n for n in d if re.search(rf'\b{n}\b', text)}
    while todo: n = todo.pop(); seen.add(n); todo |= {q for q in d if q not in seen and re.search(rf'\b{q}\b', d[n])}
    return ''.join(d[n] for n in sorted(seen))
def parts(P, N):
    fs = (panels, shell, ribs, lining, roof_stuff, hoist, masts, rear, below, walls, extras, fine); src = pathlib.Path(__file__).read_text(); code = {f: inspect.getsource(f) for f in fs}; rest = functools.reduce(lambda a, c: a.replace(c, ''), [*code.values(), inspect.getsource(parts), inspect.getsource(tools), src[src.index('# ---------- holes'):src.index('\nRX = ')]], src); H = pathlib.Path(__file__).resolve().parent
    rest += ''.join((H/q).read_text() for q in ('../cad/nacelle.py', '../cad/params.py', 'letters.py'))+repr(sorted(P.overrides.items())); only = os.environ.get('COVER_ONLY', '').split(','); out, op, co, names, n = [], {}, {}, set(), 0; all_ = []
    for f in fs:
        if only != [''] and f.__name__ not in only: continue
        t = time.time()
        try:
            key = hashlib.sha1((rest+tools(rest+code[f])+code[f]).encode()).hexdigest()[:16]
            if not (STOREDIR/f'{f.__name__}.{key}'/'list.pkl').exists():      # in a child of its own: if the geometry kernel crashes, the other chapters go on
                kid = os.fork()
                if kid == 0:
                    try: faulthandler.enable(); section(f, key); os._exit(0)
                    except BaseException: import traceback; traceback.print_exc(); sys.stderr.flush(); os._exit(1)
                if (st := os.waitpid(kid, 0)[1]): raise RuntimeError(f'chapter ended with status {st}')
            d, (rec, o, c, nm) = section(f, key)
        except Exception as e: import traceback; traceback.print_exc(); print('cover: FAILED', f.__name__, repr(e)[:200], flush=True); STORE.clear(); continue
        op.update(o); co.update(c); names |= set(nm); m = 0
        for name, mat, at_, what, held, ns, fill in rec: all_.append((name, mat, at_, what, held, fill, d/(name+'.bin'))); m += ns*len(at_)
        n += m; print(f'cover: {f.__name__} {len(nm)} kinds {m} pieces {time.time()-t:.0f} s', flush=True)
    files = drill(all_)
    for name, mat, at_, what, held, fill, f in all_: out.append(Part(name, mat, 'nacelle', lazy(str(files[name])), group='cover', what=what, held_by=held, kind='assumed', fill=fill, at=[loc_of(q) for q in at_]))
    OPEN.clear(); OPEN.update(op); COAT.clear(); COAT.update(co); print('cover: kinds', len(names), 'pieces', n, flush=True); return out
# ---------- holes: every screw gets its bore in what it goes through
SKINS = 'panel_outer_skin panel_core panel_inner_skin'
# fastener: radius, from and to along its own axis, the kinds it goes through
BORES = {'anchor_bolt': (6, -55, 11, SKINS+' anchor_plate'), 'anchor_ring': (10, -23, 11, SKINS+' anchor_plate'), 'roof_rail_foot_bolt': (5, -54, 1, SKINS+' roof_rail_foot'), 'rope_point_bolt': (5, -41, 1, SKINS+' rope_point_plate'), 'rope_point_eye': (8, -19, 9, SKINS+' rope_point_plate'),
 'lifting_bolt': (10, -110, 1, SKINS+' insulation_mat lifting_plate lifting_doubler lifting_packing lifting_backing'), 'mast_foot_bolt': (8, -59, 1, SKINS+' mast_foot'), 'radome_bolt': (6, -41, 1, SKINS+' radome_post'), 'lightning_mast_bolt': (6, -41, 1, SKINS+' lightning_mast'), 'roof_vent_screw': (4, -31, 1, SKINS+' roof_vent_base'),
 'roof_hatch_screw': (4, -31, 1, SKINS+' roof_hatch_rim'), 'post_collar_screw': (4, -31, 1, SKINS+' post_collar_flange'), 'joint_cap_screw': (6, -31, 1, SKINS+' joint_cap'), 'rain_gutter_screw': (3, -21, 1, SKINS+' rain_gutter'),
 'intake_screw': (4, None, 1, SKINS+' intake_frame intake_packing'), 'exhaust_screw': (4, -41, 1, 'rear_outer_skin rear_core rear_inner_skin exhaust_frame'), 'exhaust_damper_screw': (4, -21, 1, 'exhaust_frame exhaust_damper_frame'), 'rear_rim_screw': (5, -27, 1, 'rear_outer_skin rear_core rear_rim'), 'front_lip_bolt': (6, -81, 1, SKINS+' front_lip front_ring'), 'front_ring_bolt': (6, -41, 1, 'front_ring'),
 'mount_bolt': (8, -100, 1, SKINS+' mount_pad mount_bracket_plate mount_outer_plate'), 'mount_fork_bolt': (10, -66, 1, 'mount_fork'), 'mount_foot_bolt': (6, -9, 1, 'mount_foot_plate'), 'mount_foot_stud': (8, -36, 1, 'mount_bracket mount_foot_plate'), 'belly_hatch_screw': (5, None, 1, SKINS+' belly_hatch_frame belly_hatch_packing'), 'rear_frame_bolt': (6, -41, 1, SKINS+' rear_frame_foot'),
 'wall_cable_post': (6, -57, 1, 'insulation_mat'), 'rib_end_bolt': (5, -26, 1, 'rib_top_hat rib_end_plate'), 'hoist_gusset_bolt': (10, -131, 1, 'hoist_gusset hoist_truss_web hoist_column hoist_column_foot rear_outer_skin rear_core rear_inner_skin'), 'hoist_rail_bolt': (6, -36, 1, 'hoist_edge hoist_beam_cross hoist_rail_foot'), 'hoist_skirt_screw': (5, -51, 1, 'hoist_skirt hoist_edge hoist_skirt_joint'),
 'panel_bolt': (6, -60, 1, 'joint_flange'), 'main_joint_bolt': (8, -70, 1, 'joint_flange'), 'rear_bolt': (6, -46, 1, 'rear_flange'), 'tower_collar_bolt': (6, -41, 1, 'tower_collar_plate tower_opening_rim tower_collar_brush_holder')}
def boots():
    """screws in the feet of the rubber boots of the coolant pipes, as crew/cooling.py (risers) places them"""
    o = []
    for s in (1, -1):
        for Y, xr, sx, sy in ((4600, 4585, .078, .148), (4960, 4490, .074, .226)):
            n = Vector(sx, s*sy, 1).normalized(); u = Vector(.8496, 0, .5274); F = Plane(origin=Vector(xr, s*Y, 9000+(xr-3700)*.6207), x_dir=u-n*u.dot(n), z_dir=n).location; o += [M_(F*T(228*math.cos(a), 143*math.sin(a), 16)) for a in [math.radians(22.5+45*i) for i in range(8)]]
    return o
def base_name(n): return re.sub(r'(_\d+)?$', '', re.sub(r'_cut$', '', re.sub('^(lift_|ustar_)', '', n)))
def pierce(s, H):
    """clean through holes without the boolean, which needs a second and a half for each of them in a curved skin: the eight edges of the bore are laid as lines in the two faces it passes, eight walls between them, all sewn. Gives the solid and the holes that are not of this simple kind."""
    from OCP.IntCurvesFace import IntCurvesFace_ShapeIntersector; from OCP.gp import gp_Lin, gp_Pnt, gp_Dir, gp_Pnt2d, gp_Dir2d; from OCP.Geom2d import Geom2d_Line, Geom2d_TrimmedCurve; from OCP.BRepBuilderAPI import BRepBuilderAPI_MakeEdge, BRepBuilderAPI_MakeWire, BRepBuilderAPI_MakeFace
    from OCP.BRepLib import BRepLib; from OCP.BRep import BRep_Tool; from OCP.TopAbs import TopAbs_Orientation as TO; from OCP.TopoDS import TopoDS
    X = IntCurvesFace_ShapeIntersector(); X.Load(s.wrapped, 1e-6); fs = [f.wrapped for f in s.faces()]; ident = lambda f: next(i for i, g in enumerate(fs) if g.IsSame(f)); left = []; done = []; add = {}; walls = []; want = 0.
    line = lambda a, b: Geom2d_TrimmedCurve(Geom2d_Line(gp_Pnt2d(*a), gp_Dir2d(b[0]-a[0], b[1]-a[1])), 0, math.hypot(b[0]-a[0], b[1]-a[1]))
    for p, z, r, h in H:
        z = np.asarray(z, float); z = z/np.linalg.norm(z); u = np.cross(z, [1, 0, 0] if abs(z[0]) < .6 else [0, 1, 0]); u /= np.linalg.norm(u); v = np.cross(z, u); R_ = (r+.25)/math.cos(math.pi/8); P = [np.asarray(p, float)+R_*(math.cos((i+.5)*math.pi/4)*u+math.sin((i+.5)*math.pi/4)*v) for i in range(8)]; Q = []
        for a in P:
            X.Perform(gp_Lin(gp_Pnt(*map(float, a)), gp_Dir(*map(float, z))), 0, float(h)); hit = sorted((X.WParameter(i), ident(X.Face(i)), X.UParameter(i), X.VParameter(i)) for i in range(1, X.NbPnt()+1)); Q.append(hit)
        side_ = [tuple(x[1] for x in q) for q in Q]; near = any(np.linalg.norm(np.cross(np.asarray(p)-p2, z)) < R_+r2+.6 for p2, r2 in done)
        if not any(side_): 
            X.Perform(gp_Lin(gp_Pnt(*map(float, p)), gp_Dir(*map(float, z))), 0, float(h))
            if X.NbPnt() == 0 and not s.is_inside(Vector(*(np.asarray(p, float)+z*h/2))): continue                       # beside this solid
        if near or len(side_[0]) != 2 or side_[0][0] == side_[0][1] or any(q != side_[0] for q in side_) or min(q[0][0] for q in Q) < .02 or max(q[1][0] for q in Q) > h-.02: left.append((p, z, r, h)); continue
        E = []
        for k in (0, 1):
            f = side_[0][k]; S = BRep_Tool.Surface_s(fs[f]); uv = [q[k][2:4] for q in Q]; e = []
            for i in range(8): m = BRepBuilderAPI_MakeEdge(line(uv[i], uv[(i+1) % 8]), S); t = m.Edge(); BRepLib.BuildCurves3d_s(t); e.append(t)
            ar = sum(uv[i][0]*uv[(i+1) % 8][1]-uv[(i+1) % 8][0]*uv[i][1] for i in range(8)); w = BRepBuilderAPI_MakeWire(); [w.Add(t) for t in e]; w = w.Wire(); add.setdefault(f, []).append(TopoDS.Wire(w.Reversed()) if ar > 0 else w); E.append(e)
        walls += [BRepFill.Face_s(a, b) for a, b in zip(*E)]; done.append((np.asarray(p, float), R_)); want += 8*(r+.25)**2*math.tan(math.pi/8)*float(np.mean([q[1][0]-q[0][0] for q in Q]))
    if not add: return s, left
    sew = BRepBuilderAPI_Sewing(5e-3)
    for i, f in enumerate(fs):
        if i in add: m = BRepBuilderAPI_MakeFace(TopoDS.Face(f.Oriented(TO.TopAbs_FORWARD))); [m.Add(w) for w in add[i]]; f = m.Face()
        sew.Add(f)
    [sew.Add(w) for w in walls]; sew.Perform(); sh = Compound(sew.SewedShape()).shells()
    if len(sh) != 1: return s, H
    q = Solid(BRepBuilderAPI_MakeSolid(sh[0].wrapped).Solid()); q = q if q.volume > 0 else Solid(_so(q.wrapped.Reversed()))
    return (q, left) if q.is_valid and abs(s.volume-q.volume-want) < .02*want+1+.02*s.volume else (s, H)
def bore(s, H):
    """cut the holes H = [(point, direction, radius, length)] out of a solid: eight-sided, a quarter of a millimetre wider than the screw"""
    from OCP.BRepAlgoAPI import BRepAlgoAPI_Cut; from build123d.topology.shape_core import List_TopoDS_Shape as TopTools_ListOfShape
    def cutters(Q):
        l = TopTools_ListOfShape()
        for p, z, r, h in Q:
            R_ = (r+.25)/math.cos(math.pi/8); l.Append(kit.prism([(R_*math.cos(math.pi/8+i*math.pi/4), R_*math.sin(math.pi/8+i*math.pi/4)) for i in range(8)], h).moved(Plane(origin=Vector(*p), z_dir=Vector(*z)).location).wrapped)
        return l
    def go(t, Q):
        a = TopTools_ListOfShape(); a.Append(t.wrapped); k = BRepAlgoAPI_Cut(); k.SetArguments(a); k.SetTools(cutters(Q)); k.SetRunParallel(False); k.Build(); q = [x for x in Compound(k.Shape()).solids() if abs(x.volume) > 50]
        q = [x if x.volume > 0 else Solid(_so(x.wrapped.Reversed())) for x in q]; v = sum(x.volume for x in q); most = sum(3.6*r*r*h for _, _, r, h in Q); return q if q and t.volume*.98-most*1.2-1 < v < t.volume*1.02+1 and all(x.is_valid for x in q) else None
    try: s, H = pierce(s, H)
    except Exception as e: print('cover: pierce', type(e).__name__, str(e)[:80], flush=True)
    if not H: return [s]
    try: q = go(s, H)
    except Exception: q = None
    if q: return q
    l = [s]
    for h in H:      # the kernel lost its way: one after the other; volumes of thin bent faces are only right to a hundredth
        o = []
        for t in l:
            try: q = go(t, [h])
            except Exception: q = None
            if q is None: print('cover: hole not cut at', np.round(h[0]), flush=True)
            o += q or [t]
        l = o
    return l
def drill(all_):
    B = {}; files = {}; J = []; (STOREDIR/'objs').mkdir(parents=True, exist_ok=True); src = inspect.getsource(pierce)+inspect.getsource(bore)
    for name, _, at_, *_ in all_:
        k = base_name(name)
        if k not in BORES: continue
        r, a, b, hosts, *xy = BORES[k]
        if a is None: a = -1-int(re.search(r'_(\d+)(_cut)?$', name)[1])          # the length stands in the name
        for M in at_:
            for x, y in (xy[0] if xy else ((0, 0),)):
                p = M[:, :3]@[x, y, a]+M[:, 3]; h = (p, M[:, 2], float(r), float(b-a)); [B.setdefault(q, []).append(h) for q in hosts.split()]
    if any(base_name(q[0]) == 'panel_outer_skin' for q in all_): [B.setdefault(q, []).append((M[:, :3]@[0, 0, -41]+M[:, 3], M[:, 2], 5., 42.)) for M in boots() for q in SKINS.split()]
    for name, _, at_, _, _, _, f in all_:
        t = time.time(); raw = f.read_bytes(); H = B.get(base_name(name), []); sha = hashlib.sha1(raw).hexdigest(); todo = []
        if H:
            P0 = np.array([h[0] for h in H]); Z = np.array([h[1] for h in H]); L_ = np.array([h[3] for h in H]); s = load_bin(str(f)); S1 = s.solids(); bx = [np.array([tuple(b.min), tuple(b.max)]) for b in (q.bounding_box(optimal=False) for q in S1)]; seen = set()
            for M in at_ or [np.eye(4)[:3]]:
                p = (P0-M[:, 3])@M[:, :3]; z = Z@M[:, :3]; e = p+z*L_[:, None]; lo, hi = np.minimum(p, e), np.maximum(p, e); rr_ = np.array([h[2] for h in H])[:, None]*np.sqrt(np.clip(1-z*z, 0, 1))
                for i, (l, u) in enumerate(bx):
                    for j in np.flatnonzero(((lo-rr_ < u) & (hi+rr_ > l)).all(1)):
                        c = (i, *np.round(p[j], 0).astype(int), *np.round(z[j], 2))
                        if c not in seen: seen.add(c); todo.append((i, tuple(np.round(p[j], 3)), tuple(np.round(z[j], 6)), H[j][2], H[j][3]))
        key = hashlib.sha1((sha+(src+repr(todo) if todo else '')).encode()).hexdigest()[:20]; g = STOREDIR/'objs'/f'{name}.{key}.bin'; files[name] = g
        if g.exists(): continue
        if not todo: tmp = g.with_suffix(f'.{os.getpid()}'); tmp.write_bytes(raw); os.replace(tmp, g); continue
        d = {}; [d.setdefault(i, []).append(h) for i, *h in todo]; J.append((name, g, S1, d))
    # every solid is a job of its own and is kept, so that a change in one panel costs one panel
    P1 = STOREDIR/'bored'; P1.mkdir(exist_ok=True); W = []
    for _, _, S1, d in J:
        for i, h in d.items():
            t = P1/f'x{os.getpid()}'; BinTools.Write_s(S1[i].wrapped, str(t)); k = P1/(hashlib.sha1(t.read_bytes()+(src+repr(sorted(h))).encode()).hexdigest()[:24]+'.bin'); t.unlink(); d[i] = k
            if not k.exists(): W.append((S1[i], h, k))
    if W:
        t = time.time(); W.sort(key=lambda q: -len(q[1])); n = max(2, int(os.environ.get('FARM_CPUS', 2))); sys.stdout.flush(); kids = []; (P1/'turn').mkdir(exist_ok=True); run_ = f'{os.getpid()}.{t:.0f}'
        for c in range(n):
            if (kid := os.fork()) == 0:
                try:
                    for j, (s1, h, k) in enumerate(W):
                        try: os.close(os.open(P1/'turn'/f'{run_}.{j}', os.O_CREAT | os.O_EXCL))          # whoever makes the mark does the job
                        except FileExistsError: continue
                        o = bore(s1, h); x = k.with_suffix(f'.{os.getpid()}'); BinTools.Write_s((Compound(children=o) if len(o) > 1 else o[0]).wrapped, str(x)); os.replace(x, k)
                    sys.stdout.flush(); os._exit(0)
                except BaseException: import traceback; traceback.print_exc(); sys.stderr.flush(); os._exit(1)
            kids.append(kid)
        bad = [k for k in kids if os.waitpid(k, 0)[1]]; [q.unlink() for q in (P1/'turn').glob(run_+'.*')]; print(f'cover: {sum(len(q[1]) for q in W)} holes in {len(W)} solids {time.time()-t:.0f} s{", a helper failed" if bad else ""}', flush=True)
    for name, g, S1, d in J:
        o = []
        for i, q in enumerate(S1): o += load_bin(str(d[i])).solids() if i in d else [q]
        tmp = g.with_suffix(f'.{os.getpid()}'); BinTools.Write_s((Compound(children=o) if len(o) > 1 else o[0]).wrapped, str(tmp)); os.replace(tmp, g)
    [q.unlink(missing_ok=True) for f_ in (STOREDIR/'objs', P1) for q in f_.glob('*.bin') if time.time()-q.stat().st_atime > 86400 and time.time()-q.stat().st_mtime > 86400]
    return files
RX = [-4300, -3290, -2290, -1760, -520, 220, 1775, 3330, 4640, 5330, 6300]                      # ribs across
@functools.lru_cache(None)
def drains():
    """drains in the belly, moved clear of joints, ribs and stringers"""
    def ok(u, w): return off_joints(u, w) > 74 and min(abs(u-r)*K.lng(u, w) for r in RX) > 162 and all(not (X[0]-60 < u < X[-1]+60) or abs(W[0]-w)*21700 > 135 for X, W in stringers())
    o = []
    for x, y in drain_at():
        c = [(x+i*20, y+j*20) for i in range(-16, 17) for j in range(-16, 17)]; c.sort(key=lambda p: math.dist(p, (x, y))); o.append(next((belly(*p) for p in c if ok(*belly(*p))), None) or belly(x, y))
    return o
def drain_at(): return [(x, y) for x in (-3900, 4900, 6500) for y in ((-3300, 3300) if x < 0 else (-4000, -2600, 2600, 4000))]+[(x, s*4700) for x in (-2700, 0, 2300) for s in (1, -1)]
def panels(A, R):
    """the three layers of the sandwich, with every opening cut out"""
    cut = []; cb = lambda x0, x1, y0, y1, z0, z1: kit.cube(x0, x1, y0, y1, z0, z1)
    def hole(s): b = s.bounding_box(optimal=False); cut.append((s, np.array(tuple(b.min)), np.array(tuple(b.max))))
    hole(Solid.make_cylinder(RHOLE, 3000, Plane(origin=(0, 0, -2800)))); hole(cb(*BH, -1000, 300)); hole(cb(*TR, 8300, 10400))
    for x, y in HATCH_R: hole(cb(-536, 536, -456, 456, -300, 300).moved(at(*roof(x, y))))
    for x, y in POST: hole(cb(x-114.8, x+114.8, y-84.8, y+84.8, 7600, 10600))
    for x, y in TP: h_ = 102.8 if x < 6000 else CW/2+15.8; hole(cb(x-h_, x+h_, y-h_, y+h_, 8000, 10600))
    for y in PIPE_Y: hole(Solid.make_cylinder(88, 1700, Plane(origin=(3700, y, 9000), z_dir=(1, 0, .6207))))
    for a, b, c, d, p in INT: hole(cb(a, b, *((5600, 7200) if p else (-7200, -5600)), c, d))
    for l in vent_at(): hole(kit.cyl(166.2, 400, -300).moved(l))
    for x, z in RELIEF: hole(kit.plate(206.6, 206.6, 1600, 23.3).moved(T(x, -5600, z)*Rx(90)))
    for u, w in drains(): hole(kit.cyl(24.2, 160, -80).moved(at(u, w)))
    def bored(s):
        l = [s]
        for c, lo, hi in cut:
            o = []
            for t in l:
                b = t.bounding_box(optimal=False)
                if (lo < np.array(tuple(b.max))).all() and (hi > np.array(tuple(b.min))).all(): r = t-c; o += [] if r is None else r.solids() if hasattr(r, 'solids') else [q for k in r for q in k.solids()]
                else: o.append(t)
            l = o
        return closed(l)
    skin, core, inner = [], [], []
    for x0, x1 in zip(RINGS[:-1], RINGS[1:]):
        for w0, w1 in zip(WALL[:-1], WALL[1:]):
            q = K.p(*np.meshgrid(np.linspace(x0, x1, 9), np.linspace(w0, w1, 9)))
            if ((np.hypot(q[..., 0], q[..., 1]) < RHOLE) & (q[..., 2] < 200)).all(): continue
            skin += bored(patch(x0, x1, w0, w1, 0, 7, G)); core += bored(patch(x0, x1, w0, w1, 7.05, 37.95, G+10)); inner += bored(patch(x0, x1, w0, w1, 38, 45, G+10))
    A.put('panel_outer_skin', 'grp_cover', skin, 'outer skin of the cover panels: glass fibre 7 mm with gelcoat', 'glued to the core, bolted flanges')
    A.put('panel_core', 'foam', core, 'foam core 31 mm: makes the panel stiff', 'between the skins'); A.put('panel_inner_skin', 'glass_laminate', inner, 'inner skin 7 mm', 'glued to the core', coat=(.66, .68, .62))
def shell(A, R):
    """joints with flanges, seals and bolts"""
    fl, bead, J, M, cap, cs = [], [], [], [], [], []
    def joint(xs, ws, big=False, raised=False, first=False):
        deep = 135 if big else 112; f0 = xs[0]+FRONT/K.lng(xs[0]+FRONT/2, ws[0]) if first else None
        for X, W in free(xs, ws, 25, 120):
            bead.append(strip(X, W, [(-G+.1, 2.5), (0, 5), (G-.1, 2.5), (G-.1, 41), (0, 45), (-G+.1, 41)]))
            if first and X[0] < f0: X = gx(f0, X[-1], len(X)); W = np.full(len(X), W[0])      # the front ring lies on the shell here
            for a in (G, -G-10): fl.append(strip(X, W, rect(a, a+10, 7.05, deep)))
            (M if big else J).append((X, W))
        if raised:
            for X, W in free(xs, ws, 62, 120, CAPBLOCK):
                cap.append(strip(X, W, [(-62, -.1), (-52, -16), (52, -16), (62, -.1)]))
                for x, w in along(X, W, 400, 60): o, n, s, t = lat(X, W, x, w); cs.extend(Plane(origin=Vector(*(o+n*16+s*a)), x_dir=Vector(*t), z_dir=Vector(*n)).location for a in (40, -40))
    for x in RINGS[1:-1]:
        for w0, w1 in zip(WALL[:-1], WALL[1:]): f = (G+16)/K.arc(x, (w0+w1)/2); joint(*wline(x, w0+f, w1-f), raised=x in (RINGS[3], RINGS[6]))
    for w in WALL[:-1]:
        for x0, x1 in zip(RINGS[:-1], RINGS[1:]): joint(*xline(x0+(G+11)/K.lng(x0+20, w), x1-((G+11)/K.lng(x1-20, w) if x1 < 7000 else 4), w), big=w in (0, 1), first=x0 == RINGS[0])
    A.put('joint_flange', 'glass_laminate', fl, 'inward flanges of the panels, solid laminate 10 mm', 'laminated on'); A.put('joint_sealant', 'silicone', bead, 'sealing bead in the 25 mm joint between two panels, as deep as the panels are thick', 'glued', coat=(.05, .052, .055))
    A.put('joint_cap', 'grp_cover', cap, 'raised caps over the joints across: keep the water off the seal', 'screws every 400 mm'); A.pla('joint_cap_screw', 'stainless', kit.bolt(12, 30), cs, 'screws of the caps')
    def bolts(lines, m, d, tag, pitch=300):
        B, W, Nu, Sp = [], [], [], []; h = G+10.05+.17*m
        for X, Wd in lines:
            for x, w in along(X, Wd, pitch, 70):
                q, n, s, t = lat(X, Wd, x, w); o = q-n*d; f = 1 if R.random() < .9 else -1
                a, b = (Plane(origin=Vector(*(o+g*s*h)), x_dir=Vector(*n), z_dir=Vector(*(g*s))).location*Rz(float(R.random()*60)) for g in (f, -f)); B.append(a); Nu.append(b); W += [a*T(0, 0, -.17*m), b*T(0, 0, -.17*m)]; Sp.append(Plane(origin=Vector(*(o-s*(G-.1))), x_dir=Vector(*n), z_dir=Vector(*s)).location)
        A.pla(tag+'_bolt', 'zinc_flake', kit.bolt(m, 2*h+.8*m+6), B, f'M{m} bolts through the panel flanges, every {pitch} mm: head and nut are both reached from inside'); A.pla(tag+'_nut', 'zinc_flake', kit.nut(m), Nu, 'nuts on them'); A.pla(tag+'_washer', 'stainless', kit.tube(1.4*m, .54*m, .17*m), W, 'large washers, spread the load on the laminate')
        A.pla(tag+'_spacer', 'plastic_black', kit.tube(1.15*m, .54*m, 2*G-.2), Sp, 'sleeves between the two flanges: keep the joint 25 mm wide when the bolt is tightened', 'on the bolt')
    bolts(J, 12, 82, 'panel'); bolts(M, 16, 105, 'main_joint')
def ribs(A, R):
    """ribs and stringers, each on its own panel; plates over the joints tie the ribs of two panels together"""
    BED = 2.6                                                                             # glue under the feet
    def tophat(X, W, b, h, t=5, feet=-1e9): return strip(X, W, [(-b/2-45, 45+BED), (-b/2+t+4, 45+BED), (-b/2+t+1, 45+h-t), (b/2-t-1, 45+h-t), (b/2-t-4, 45+BED), (b/2+45, 45+BED), (b/2+45, 45+BED+t), (b/2+3, 45+BED+t), (b/2, 45+h), (-b/2, 45+h), (-b/2-3, 45+BED+t), (-b/2-45, 45+BED+t)], feet=feet)
    ribs, plate, pb = [], [], []; top = [side(5330, 8300, p)[1] for p in (True, False)]      # the rib beside the cooler portal ends below its beam
    for x in RX:
        ends = []
        for w0, w1 in zip(WALL[:-1], WALL[1:]):
            for X, W in free(*wline(x, w0+JOINT/K.arc(x, w0), w1-JOINT/K.arc(x, w1)), 95, 200, RIBBLOCK):
                if x == 5330 and W[0] < top[0] < W[-1]: W = np.linspace(W[0], top[0], len(W))
                if x == 5330 and W[0] < top[1] < W[-1]: W = np.linspace(top[1], W[-1], len(W))
                if x == 5330 and top[0]-1e-6 <= W[0] and W[-1] <= top[1]+1e-6: continue
                if (W[-1]-W[0])*K.arc(x, W[0]) > 150: ribs.append(tophat(X, W, 110, 130, feet=51+BED)); ends.append((W[0], W[-1]))
        for j in WALL:
            c = K.arc(x, j); near = lambda v: abs((v-j+1) % 2-1)*c < JOINT+3
            if j < 2 and any(near(b) for _, b in ends) and any(near(a) for a, _ in ends):
                plate.append(strip(*wline(x, j-150/c, j+150/c, 60), rect(-50, 50, 175.05, 183))); pb += [at_in(x, j+q*112/c, 183.1)*T(a, 0, 0) for q in (1, -1) for a in (-32, 32)]
    strg = [tophat(X, W, 60, 55, 4) for X, W in stringers()]
    A.put('rib_top_hat', 'glass_laminate', ribs, 'ribs across the cover, hollow top hats 110 x 130, one length on each panel', 'laminated to the inner skin', coat=(.72, .73, .68)); A.put('stringer', 'glass_laminate', strg, 'stringers along the cover between the ribs, 60 x 55', 'laminated to the inner skin', coat=(.70, .72, .66))
    A.put('rib_end_plate', 'galvanised', plate, 'plates over the ends of two ribs: tie them together across the joint of the panels', 'four M10'); A.pla('rib_end_bolt', 'zinc_flake', kit.bolt(10, 25), pb, 'M10 of the plates, in threaded inserts in the rib')
def lining(A, R):
    mats, pins = [], []; e = sorted(RINGS+RX)
    for a, b in zip(WALL[:-1], WALL[1:]):
        k = 3 if b-a > .1 else 2
        for i in range(k):
            w0, w1 = a+(b-a)*i/k, a+(b-a)*(i+1)/k
            for x0, x1 in zip(e[:-1], e[1:]):
                if x1 > 6900 or x1-x0 < 350: continue
                xa, xb = x0+(115 if x0 in RX else FRONT+6 if x0 == RINGS[0] else 52), x1-(115 if x1 in RX else 52); xa, xb = x0+(xa-x0)/min(1., K.lng(x0+20, w0), K.lng(x0+20, w1)), x1-(x1-xb)/min(1., K.lng(x1-20, w0), K.lng(x1-20, w1)); c = K.arc((x0+x1)/2, (w0+w1)/2); wa, wb = w0+(90 if i else 52)/c, w1-(90 if i < k-1 else 52)/c; q = K.p(*np.meshgrid(np.linspace(xa, xb, 7), np.linspace(wa, wb, 7)))
                if q[..., 2].min() < FLOOR+60 or blocked(q).any(): continue
                m_ = patch(xa, xb, wa, wb, 46.7, 78, 0); x_, y_ = q[..., 0], np.abs(q[..., 1])
                for y in PIPE_Y:
                    if x_.min() < 4600 and x_.max() > 4200 and y_.min() < abs(y)+100 and y_.max() > abs(y)-100 and y*q[3, 3, 1] > 0 and q[3, 3, 2] > 7000: m_ = m_-Solid.make_cylinder(96, 1700, Plane(origin=(3700, y, 9000), z_dir=(1, 0, .6207)))
                for u, w in lift_uw():                                                   # room for the plates behind the lifting points
                    if xa-150 < u < xb+150 and wa-190/c < w < wb+190/c: m_ = m_-kit.cube(-178, 178, -148, 148, -30, 80).moved(at_in(u, w, 45., 90))
                for (vx, vy), l in zip(VENTS, vent_at()):
                    if x_.min()-400 < vx < x_.max()+400 and q[..., 1].min()-400 < vy < q[..., 1].max()+400 and q[3, 3, 2] > 7000: m_ = m_-kit.cube(-190, 320, -190, 190, -160, -30).moved(l)
                for x, z in RELIEF:
                    if xa-150 < x < xb+150 and q[..., 1].max() < -5000 and q[..., 2].min()-150 < z < q[..., 2].max()+150: m_ = m_-kit.cube(x-108, x+108, -7200, -5600, z-108, z+108)
                def bare(u, w):                                                          # a pin in the hole of a pipe or a plate holds nothing
                    p = K.p(u, w, 78.); a = np.array([.8496, 0, .5274]); q_ = K.p(u, w)
                    if q_[1] < -5000 and any(abs(q_[0]-x) < 130 and abs(q_[2]-z) < 130 for x, z in RELIEF): return True
                    return any(np.linalg.norm(np.cross(p-[3700, y, 9000], a)) < 125 for y in PIPE_Y) or any(np.linalg.norm(p-K.p(u_, w_, 78.)) < 250 for u_, w_ in lift_uw())
                mats += closed(m_.solids()); nx = max(2, round((xb-xa)/420)); pins += [at_in(u, w, 78.) for u, w in [next(((u, w) for v in (0, .0045, -.0045, .009, -.009, .0135, -.0135) for k in range(0, 9) for g in (1, -1) for u, w in ((xa+(xb-xa)*(m+.5)/nx+g*k*40, wa+(wb-wa)*(j+.5)/2+v),) if xa+40 < u < xb-40 and wa+.002 < w < wb-.002 and not bare(u, w)), (xa-1, 0)) for m in range(nx) for j in range(2)] if u > xa]
    A.put('insulation_mat', 'insulation', mats, 'sound insulation, foam 33 mm with a silver face', 'glued, weld pins'); A.pla('insulation_pin', 'zinc_flake', _all(kit.rev([(0, 0), (19, 0), (17, 2.2), (6, 3), (0, 3)]), kit.cyl(1.5, 12, 3)), pins, 'pins with a disc that hold the mats', 'glued to the skin')
# ------------------------------------------------------------------ roof
ANCHOR = [(x, y) for x in (-3000, -1700, -200, 480, 2850, 3600, 5000) for y in (-1300, 1300)]+[(x, s*3000) for x in (-3000, -700) for s in (1, -1)]+[(6480, s*2300) for s in (1, -1)]
def tubular(p, q, r, t): p, q = Vector(*p), Vector(*q); return kit.tube(r, r-t, (q-p).length).moved(Plane(origin=p, z_dir=q-p).location)
@functools.lru_cache(None)
def hinge(L):
    """kit.hinge with the holes of its leaves sunk for the heads of the screws"""
    q = kit.hinge(L).solids(); k = [i for i, t in enumerate(q) if t.volume > .1*max(x.volume for x in q) and t.bounding_box().size.Y > .9*L]; heads = [t for t in q if t.bounding_box().size.Y < .15*L]; return _all(*[_one(t-heads) if i in k else t for i, t in enumerate(q)])
RED = dict(coat=(.50, .035, .02))
def roof_stuff(A, R):
    H = {k: [] for k in ('curb', 'lid', 'seal', 'hinge', 'handle', 'rim', 'screw', 'spring', 'rod', 'lock')}
    for x, y in HATCH_R:
        L = at(*roof(x, y)); f = lambda k, *s: [H[k].extend(mv(t, L)) for t in s]
        f('curb', frame_(1070, 910, 980, 820, 60, 40, -60, 180), *[kit.cube(a-75, a+75, -495, -455.1, 6.2, 66) for a in (-330, 330)], *[kit.cube(a-28, a+28, *sorted((s*372, s*409.9)), 104, 118) for a in (-150, 150) for s in (1, -1)]); f('rim', frame_(1230, 1070, 1072, 912, 110, 60, -2, 8)); f('screw', *[kit.bolt(8, 30, 'button').moved(T(*p, 6)) for p in [(a, 495) for a in np.linspace(-520, 520, 8)]+[(a, -495) for a in (-520, -432, -225, -75, 75, 225, 432, 520)]+[(s*575, a) for a in np.linspace(-360, 360, 6) for s in (1, -1)]])
        f('seal', frame_(1062, 902, 1000, 840, 56, 40, 120.5, 14)); f('lid', _one(kit.plate(1150, 990, 32, 90).moved(T(0, 0, 135))+kit.plate(860, 700, 14, 60).moved(T(0, 0, 166))+frame_(1150, 990, 1138, 978, 90, 84, 70, 70)-[kit.cyl(10.3, 200, 50, a, s*340) for a in (-150, 150) for s in (1, -1)]))
        f('hinge', *[hinge(150).moved(T(a, -495.2, 71)*Rx(90)*Rz(90)) for a in (-330, 330)]); f('handle', *[kit.handle(220).moved(T(a, 300, 180.1)) for a in (-350, 350)]); f('lock', *[t for a in (-150, 150) for s in (1, -1) for t in (_one(kit.cyl(10, 105, 80, a, s*340)+kit.cyl(30, 4, 180.1, a, s*340)+kit.cube(a-70, a+70, s*340-12, s*340+12, 184, 208)), kit.cube(a-12, a+12, *sorted((s*322, s*402)), 79.5, 103.5)-kit.cyl(10.1, 60, 60, a, s*340))])
        for s in (1, -1): f('spring', kit.rod((s*430, -330, 20), (s*430, 40, 90), 14)); f('rod', kit.rod((s*430, 40, 90), (s*430, 260, 131), 7))
    for k, m, wh in (('curb', 'aluminium', 'raised frame of the roof hatch, keeps water out'), ('rim', 'aluminium', 'flange of the hatch frame on the skin'), ('screw', 'stainless', 'screws of the frame'), ('seal', 'rubber', 'seal under the lid'), ('lid', 'grp_cover', 'lid with a raised non-slip field'), ('hinge', 'stainless', 'hinges'), ('handle', 'steel_yellow', 'handles'), ('lock', 'stainless', 'four turning locks a lid, work from both sides: a bar 24 x 24 turns under a ledge of the frame'), ('spring', 'plastic_black', 'gas springs'), ('rod', 'stainless', 'their piston rods')): A.put('roof_hatch_'+k, m, H[k], wh)
    tile, rp, rr = [], [], []
    def lane(x0, x1, y0, y1, n, m):
        for i in range(n):
            for j in range(m): a, b = x0+(x1-x0)*i/n, x0+(x1-x0)*(i+1)/n; c, d = y0+(y1-y0)*j/m, y0+(y1-y0)*(j+1)/m; ua, wa = roof((a+b)/2, c+20); ub, wb = roof((a+b)/2, d-20); tile.append(patch(a+15+ua-(a+b)/2, b-15+ua-(a+b)/2, wb, wa, -3.5, -.05, 0))
    lane(-4000, 610, -420, 420, 7, 1); lane(790, 2500, -420, 420, 2, 1); lane(2700, 4850, -420, 420, 3, 1); lane(1230, 2370, 560, 2800, 1, 3); lane(1230, 2370, -2800, -560, 1, 3); lane(4215, 4880, 640, 4250, 1, 4); lane(4215, 4880, -4250, -640, 1, 4)
    A.put('walkway_strip', 'adhesive', tile, 'non-slip strips on the roof, sanded resin', 'glued', coat=(.10, .105, .11))
    F_ = kit.plate(130, 130, 10, 12)
    def rail(pts, posts=1100):
        q = [Vector(*p, 0) for p in pts]; P_ = []
        for a, b in zip(q[:-1], q[1:]):
            n = max(1, round((b-a).length/posts)); d = (b-a).normalized()
            for i in range(n+1):
                p = a+(b-a)*(i/n); p = (p.X, p.Y) if i in (0, n) else nudge(p.X, p.Y, d.X, d.Y, 45); P_ += [p] if not P_ or math.dist(P_[-1], p) > 5 else []
        rp.extend(P_); rr.append(kit.pipe([(x, y, zroof(x, y)+1050) for x, y in P_], 42.4, 45, 3.2))
        for (a, b), (c, d) in zip(P_[:-1], P_[1:]): p, q = Vector(a, b, zroof(a, b)+560), Vector(c, d, zroof(c, d)+560); u = (q-p).normalized(); rr.append(tubular(p+u*21.1, q-u*21.1, 13.45, 2.6))      # the knee rail goes from post to post
    for s in (1, -1): rail([(-4000, s*560), (1130, s*560), (1130, s*2820)]); rail([(2690, s*2820), (2690, s*560), (4140, s*560), (4140, s*4180)]); rail([(1200, s*4100), (2700, s*4100)])
    rp = [(round(a, 1), round(b, 1)) for a, b in rp]; pl = [seat(*roof(x, y), 130, 130) for x, y in rp]
    A.put('roof_rail_post', 'steel_yellow', [_one(kit.tube(21, 17.8, 1048.8, -20).moved(T(x, y, zroof(x, y)))-kit.cube(-200, 200, -200, 200, -200, 10).moved(l)) for (x, y), l in zip(rp, pl)], 'posts of the roof rails, tube 42 x 3.2', 'foot plates'); A.pla('roof_rail_foot', 'steel_yellow', F_, pl, 'foot plates with sealing washers'); A.pla('roof_rail_foot_bolt', 'stainless', kit.bolt(10, 53), [l*k*T(0, 0, 10) for l in pl for k in kit.grid(2, 2, 90, 90)], 'bolts of the foot plates'); A.put('roof_rail', 'steel_yellow', rr, 'hand and knee rails along the walkway, tubes', 'welded')
    an = [seat(*roof(x, y), 160, 160) for x, y in ANCHOR]
    A.pla('anchor_plate', 'steel_yellow', _all(kit.plate(160, 160, 10, 16), kit.tube(40, 26, 7, 10)), an, 'anchor points for the harness'); A.pla('anchor_ring', 'stainless', kit.eyebolt(20).moved(T(0, 0, 10)), an, 'ring of the anchor point', 'M20 through the skin'); A.pla('anchor_bolt', 'stainless', kit.bolt(12, 54), [l*k*T(0, 0, 10) for l in an for k in kit.grid(2, 2, 115, 115)], 'bolts of the anchor plates')
    uw = lift_uw(); l0 = [at(u, w, 0, 90) for u, w in uw]; top = [sag(l, 440, 380, 0., u, w)+5 for l, (u, w) in zip(l0, uw)]; lf = [l*T(0, 0, h+.05) for l, h in zip(l0, top)]; li = [at_in(u, w, 45.05, 90) for u, w in uw]; ti = [max(3., sag(l, 340, 280, 45.05, u, w)+2) for l, (u, w) in zip(li, uw)]
    A.put('lifting_doubler', 'grp_cover', [pad(l, 440, 380, h, -.1, u, w) for l, h, (u, w) in zip(l0, top, uw)], 'thicker laminate round the lifting points, flat on top', 'laminated on')
    A.pla('lifting_plate', 'galvanised', kit.plate(320, 260, 20, 24), lf, 'plates of the lifting points: the cover halves are lifted here', 'eight M20 to a backing plate inside'); A.pla('lifting_lug', 'steel_yellow', kit.lifting_lug(150).moved(T(0, 0, 20.05)), lf, 'lugs, 5 t each, assumed', 'welded')
    tu = [l*T(0, 0, 104.7)*Rz(90)*Rx(float(R.uniform(60, 95))) for l in lf]; A.pla('lifting_shackle', 'galvanised', shackle(28), tu, 'shackles left on the lugs', 'pin with split pin'); A.pla('lifting_shackle_pin', 'galvanised', _one(kit.rod((-46, 0, 0), (39.5, 0, 0), 13.9)+kit._hexc(42, 16).moved(T(39.4, 0, 0)*Ry(90))), tu, 'pins of the shackles, through the eye of the lug', 'split pin')
    g = {}; [g.setdefault(5*math.ceil((20+top[i]+45+ti[i]+12)/5), []).extend(l*k*T(0, 0, 20) for k in kit.grid(2, 4, 265, 66)) for i, l in enumerate(lf)]
    for L_, l in g.items(): A.pla(f'lifting_bolt_{L_}', 'zinc_flake', kit.bolt(20, L_), l, 'bolts of the lifting plates, in tapped holes of the backing plate')
    A.put('lifting_packing', 'glass_laminate', [pad(l, 336, 276, h, 45.1, u, w) for l, h, (u, w) in zip(li, ti, uw)], 'packing between the inner skin and the flat backing plate', 'laminated on'); A.pla('lifting_backing', 'steel_painted', kit.plate(340, 280, 12, 20), [l*T(0, 0, h+.05) for l, h in zip(li, ti)], 'backing plates inside', 'the same bolts')
    c, b, e, scr = [], [], [], []
    BOOT = {6000: 9170, 3000: 9700, 0: 9720}                                           # tops of the rubber boots on the cooler posts (crew/cooling.py)
    for x, y in POST+TP:
        z = zroof(x, y); w, d = (214, 154) if (x, y) in POST else (190, 190) if x < 6000 else (216, 216); top = BOOT[abs(y)]-108 if (x, y) in POST else z+70; ho = 202 if (x, y) in TP and x > 6000 else 142; low = min(zroof(x+dx, y+dy) for dx in (-w/2-7, w/2+7) for dy in (-d/2-7, d/2+7))-(12 if abs(y) > 5900 else 60)
        c.append(frame_(w+14, d+14, w, d, 14, 8, low, top-low).moved(T(x, y, 0))); e.append(frame_(w-.4, d-.4, (207.5 if (x, y) in POST else ho-1), (147.5 if (x, y) in POST else ho-1), 8, 6, top-30, 24).moved(T(x, y, 0)))
        if (x, y) in TP: b.append(frame_(w+30, d+30, ho, ho, 20, 6, top+.5, 20).moved(T(x, y, 0)))
        if abs(y) < 5900:
            l = seat(*roof(x, y), w+130, d+130); b.append(_one(kit.plate(w+130, d+130, 5, 14).moved(l)-kit.cube(x-w/2-7.6, x+w/2+7.6, y-d/2-7.6, y+d/2+7.6, 7000, 12000))); scr += [next((q for k in range(0, 23, 2) for q in (l*T(i*(w/2+44-(0 if j else k)), j*(d/2+44-(k if j else 0)), 5),) if off_joints(*roof(q.position.X, q.position.Y)) > 30), l*T(i*(w/2+44), j*(d/2+44), 5)) for i in (-1, 0, 1) for j in (-1, 0, 1) if (i, j) != (0, 0)]
    A.put('post_collar', 'aluminium', c, 'curbs where the posts of coolers and hoist deck pass the roof', 'welded to a flange on the skin'); A.put('post_collar_flange', 'rubber', b, 'flashing round the curbs, and lips on the posts of the hoist deck', 'screws, clamp strip'); A.put('post_collar_seal', 'silicone', e, 'sealing ring between curb and post: the roof may move, the posts do not', 'pressed in', coat=(.07, .07, .075)); A.pla('post_collar_screw', 'stainless', kit.bolt(8, 30), scr, 'screws of the flashing')
@functools.lru_cache(None)
def shackle(d): return _one(kit.pipe([(-.95*d, 0, 0), (-.95*d, 0, 3.0*d), (.95*d, 0, 3.0*d), (.95*d, 0, 0)], d*.9, .93*d)+kit.rod((-1.4*d, 0, 0), (-.5*d, 0, 0), .95*d)+kit.rod((.5*d, 0, 0), (1.4*d, 0, 0), .95*d)-kit.rod((-3*d, 0, 0), (3*d, 0, 0), .5*d))
@functools.lru_cache(None)
def mesh_plate(w, h, p=70, d=5, t=4):
    nx, ny = max(1, int(w/p)), max(1, int(h/p)); m = kit.BRepBuilderAPI_MakeFace(_poly([(-w/2, -h/2, 0), (w/2, -h/2, 0), (w/2, h/2, 0), (-w/2, h/2, 0)]), True); a, b = (w-d)/nx, (h-d)/ny
    for i in range(nx):
        for j in range(ny): x, y = -w/2+d+i*a, -h/2+d+j*b; m.Add(_poly([(x, y, 0), (x, y+b-d, 0), (x+a-d, y+b-d, 0), (x+a-d, y, 0)]))
    return ext(m.Face(), (0, 0, t))
# ------------------------------------------------------------------ hoist deck behind the coolers
HX0, HX1, HY, ZD = 5750, 11750, 4000, 10500
OWN = '; our own design, not in the load calculation'
def hoist(A, R):
    zt = ZD-34-200-70; zb0, zb1 = 9720, 9900; X = [5830, CX, 7250, 8350, 9450, 10550, 11660]; zb = lambda x: zb0+(zb1-zb0)*max(0, (x-7250)/(11660-7250)); ch, web, gus, gb, col, foot = [], [], [], [], [], []
    def full(p, q, a, b): p, q = Vector(*p), Vector(*q); d = q-p; up = Vector(1, 0, 0) if abs(d.X)+abs(d.Y) < 1e-6 else Vector(0, 0, 1); return kit.cube(0, d.length, -a/2, a/2, -b/2, b/2).moved(Plane(origin=p, x_dir=d, z_dir=d.cross(up.cross(d))).location)
    def trim(t, *tools):                                                                   # what is left of a bar when the pieces it ends on are taken off
        for k in tools: r = t-k; t = max(r.solids() if hasattr(r, 'solids') else [z for x in r for z in x.solids()], key=lambda z: z.volume)
        return t
    for s in (1, -1):
        y = s*CY; line = [((5755, y, zt), (11745, y, zt)), ((5370.1, y, zb0), (7250, y, zb0)), ((7250, y, zb0), (11740, y, zb1))]; ch += [beam(p, q, 140, 140, 8) for p, q in line]; chord = [full(p, q, 140, 140) for p, q in line]
        for i, x in enumerate(X):
            post = (x, y, zb(x)+60), (x, y, zt-60); web.append(trim(beam(*post, 90, 90, 5, (1, 0, 0)), *chord)); B = [(x, zb(x)+125), (x, zt-125)]
            if i+1 < len(X):
                a, b = (X[i], X[i+1]) if i % 2 else (X[i+1], X[i]); g = 1 if b > a else -1; p, q = (a+g*75, y, zb(a)+95), (b-g*75, y, zt-95); d = (Vector(*q)-Vector(*p)).normalized()
                web.append(trim(beam(p, q, 80, 80, 5), *chord, *[full((x_, y, zb(x_)), (x_, y, zt), 90.2, 90.2) for x_ in (a, b)]))
            for j in (i-1, i):                                                             # the diagonals that end at this post
                if 0 <= j < len(X)-1:
                    a, b = (X[j], X[j+1]) if j % 2 else (X[j+1], X[j]); g = 1 if b > a else -1; p, q = (a+g*75, zb(a)+95), (b-g*75, zt-95); d = np.array([q[0]-p[0], q[1]-p[1]], float); d /= np.linalg.norm(d); B += [tuple(np.array(p if a == x else q)+(1 if a == x else -1)*d*k) for k in (35, 88)]
            x0, x1 = max(x-190, 5758), min(x+190, 11738); gus += [poly3([(x0, y+sd, zb(x0)+70.2), (x1, y+sd, zb(x1)+70.2), (x1, y+sd, zt-70.1), (x0, y+sd, zt-70.1)], (0, 10, 0)) for sd in (47, -57)]
            gb += [T(x_, y+57, z_)*Rx(-90) for x_, z_ in B if x0+22 < x_ < x1-22]
        col += [beam((5300, y, 8602), (5300, y, zb0+70), 140, 140, 8, (1, 0, 0)), beam((CX, y, 1290), (CX, y, zb0-97), CW, CW, 12.5, (1, 0, 0))]; foot += [kit.cube(6201, 6392, y-160, y+160, 1270.1, 1290), kit.plate(260, 220, 25, 12).moved(T(CX, y, zb0-96)), kit.cube(6200.2, 6220, y-180, y+180, 640, 1250), kit.cube(6200.2, 6395, y-160, y+160, 1250.1, 1270)]+[poly3([(6220.1, y+q, 1250), (6370, y+q, 1250), (6370, y+q, 1210), (6250, y+q, 700), (6220.1, y+q, 700)], (0, 12, 0)) for q in (-90, 78)]
        gb += [T(x_, y+q, 1290) for x_ in (6240, 6358) for q in (-130, 130)]
        zw = 7560; q0, q1 = (7112, y, zw), (8330, y, zb(8350)-20); web += [trim(beam(q0, q1, 120, 120, 6), *chord, kit.cube(6900, 7112.1, y-200, y+200, zw-300, zw+300))]; gus += [kit.plate(420, 360, 20, 20).moved(T(7046, y, zw)*Ry(90)), kit.cube(7066, 7112, y-60, y+60, zw-70, zw+80)]; gb += [T(7066, y, zw)*Ry(90)*l for l in kit.grid(2, 3, 330, 130)]; col.append(beam((6390.2, y, zw), (6999.9, y, zw), 120, 120, 6))
    A.put('hoist_truss_chord', 'galvanised', ch, 'chords of the two trusses that carry the hoist deck'+OWN, 'bolted to the cooler portal and the posts'); A.put('hoist_truss_web', 'galvanised', web, 'posts, diagonals and the strut to the rear wall'+OWN, 'gusset plates'); A.put('hoist_gusset', 'galvanised', gus, 'gusset plates of the trusses'+OWN, 'welded to the chords'); A.pla('hoist_gusset_bolt', 'zinc_flake', kit.bolt(20, 130), gb, 'M20 bolts of the trusses')
    A.put('hoist_column', 'steel_painted', col, 'columns through the roof, down to the cooler portal and the rear frame'+OWN, 'foot plates'); A.put('hoist_column_foot', 'steel_painted', foot, 'consoles on the ends of the frame girders, foot and head plates of the columns', 'consoles welded to the girders, feet with M20')
    # the deck: beams at the joints of the grating, edge channels with their backs outwards, a flat box section along the front edge
    HG = HX0+78; dx, dy = (HX1-HG)/6, 2*HY/8; xs = [HX0+57, *[HG+dx*i for i in range(1, 6)], HX1-46]; z = ZD-34-100; A.put('hoist_beam_cross', 'galvanised', [kit.ibeam(2*HY+1.6, 200, 90, 6, 9.2).moved(T(x, -HY-.8, z)*Rz(90)) for x in xs], 'cross beams under the grating, I 200, 180 cm3'+OWN, 'bolted to the trusses')
    bay = [(i, y) for i in range(6) for y in (-2000, 0, 2000) if not (i == 0 and y == 0)]
    A.put('hoist_beam_long', 'galvanised', [kit.channel(xs[i+1]-xs[i]-98, 100, 50, 6).moved(T(xs[i]+49, y, z+46)) for i, y in bay], 'short beams between them', 'bolted cleats'); A.pla('hoist_beam_cleat', 'galvanised', kit.cube(0, 112, -8.1, -.1, 8, 86), [T(xs[i]+3.1, y, z) for i, y in bay]+[T(xs[i+1]-115.1, y, z) for i, y in bay], 'cleats at both ends of the short beams', 'welded to the cross beam')
    A.put('hoist_edge', 'galvanised', [kit.channel(HX1+1-HX0, 180, 76, 8).moved(T(HX0, s*(HY+77), ZD-94)*(Rx(180) if s > 0 else UP)) for s in (1, -1)]+[kit.channel(2*HY+2, 180, 76, 8).moved(T(HX1+77, -HY-1, ZD-94)*Rz(90)), kit.box(2*HY, 76, 29.8, 5).moved(T(HX0+39, -HY, ZD-19)*Rz(90))], 'edge channels of the deck, and the flat box along its front edge', 'bolted')
    gl = [T(HG+dx*(i+.5), -HY+dy*(j+.5), ZD-32) for i in range(6) for j in range(8) if not (i == 0 and j in (3, 4))]; A.pla('hoist_grating', 'galvanised', kit.grating(dx-8, dy-8, 50), gl, 'grating of the hoist deck, 6 x 8 m: snow and down-wash go through'+OWN, 'clips')
    marks = [(HX0+1300+(HX1-300-HX0-1300)*i/9, s*(HY-190), 0) for s in (1, -1) for i in range(10)]+[(HX1-190, HY-560-(2*HY-1120)*i/11, 90) for i in range(12)]
    under = lambda x, y: any(abs(x-a) < (240 if r == 0 else 75)+36 and abs(y-b) < (75 if r == 0 else 240)+18 for a, b, r in marks) or 1300 < math.hypot(x-9100, y) < 1550 or math.hypot(x-9100, y) < 310 or (abs(x-6310) < 490 and abs(y-3650) < 240)
    clips = [next((c for k in range(0, 40) for g in (1, -1) if abs(b*(dy/2-120)+g*k*20) < dy/2-40 for c in (l*T(a*(dx/2-70), b*(dy/2-120)+g*k*20, 29),) if b*(b*(dy/2-120)+g*k*20) > 30 and not under(c.position.X, c.position.Y)), l*T(a*(dx/2-70), b*(dy/2-120), 29)) for l in gl for a in (1, -1) for b in (1, -1)]
    A.pla('grating_clip', 'stainless', _one(kit.cube(-32, 32, -14, 14, 1, 4)+kit.bolt(8, 40).moved(T(0, 0, 4))), clips, 'clips that hold the grating on the beams')
    # skirt round the deck, screwed to the backs of the edge channels; joint plates below them
    sk, sj, ss = [], [], []; zs0, zs1 = ZD-520, ZD+14; e0, e1 = 77.1, 113.1; w = (HX1-150-HX0-20)/4; v = (2*HY-300)/3; rows = lambda f, us, zz: [f(u, z_) for u in us for z_ in zz]
    for s in (1, -1):
        F = lambda x, z_, s=s: T(x, s*(HY+e1), z_)*Rx(-90*s)
        for i in range(4): a = HX0+20+w*i; b = a+w; sk.append(kit.cube(a+(0 if i == 0 else 9), b-9, *sorted((s*(HY+e0), s*(HY+e1))), zs0, zs1)); sj.append(kit.cube(b-60, b+60, *sorted((s*(HY+73), s*(HY+77))), zs0+20, ZD-190)); ss += rows(F, np.linspace(a+90, b-90, 4), (ZD-40, ZD-140))+rows(F, (b-38, b+38), (zs0+60, zs0+220))
        c = (HX1+3.1, HY+3.1); arc = lambda r: [(c[0]+r*math.sin(t), s*(c[1]+r*math.cos(t))) for t in np.linspace(0, math.pi/2, 7)]; q = [(HX1-141, s*(HY+e1)), *arc(110), (HX1+e1, s*(HY-141)), (HX1+e0, s*(HY-141)), *arc(74)[::-1], (HX1-141, s*(HY+e0))]; sk.append(poly3([(x, y, zs0) for x, y in q], (0, 0, zs1-zs0))); ss += rows(F, (HX1-75,), (ZD-40, ZD-140))
    G_ = lambda y, z_: T(HX1+e1, y, z_)*Ry(90)
    for i in range(3): a = -HY+150+v*i; b = a+v; sk.append(kit.cube(HX1+e0, HX1+e1, a+9, b-9, zs0, zs1)); ss += rows(G_, np.linspace(a+90, b-90, 5), (ZD-40, ZD-140))
    for i in range(4): b = -HY+150+v*i; sj.append(kit.cube(HX1+73, HX1+77, b-60, b+60, zs0+20, ZD-190)); ss += rows(G_, (b-38, b+38), (zs0+60, zs0+220))
    ss += rows(G_, (HY-75, -HY+75), (ZD-40, ZD-140))
    A.put('hoist_skirt', 'grp_cover', sk, 'skirt round the hoist deck, panels 530 high with round rear corners'+OWN, 'screws in the edge channels'); A.put('hoist_skirt_joint', 'aluminium', sj, 'joint plates behind the skirt', 'screws'); A.pla('hoist_skirt_screw', 'stainless', kit.bolt(10, 50, 'button'), ss, 'screws of the skirt')
    # rail 1.5 m with mesh. It stands on the edge members; at the corners the rails are bent and the posts stand 170 mm to both sides
    gate = (-3000, -2050); XF, XR, YR, Z0 = HX0+39, HX1+40, HY+40, ZD-4; P_ = [(XF, gate[0]), (XF, -YR), (XR, -YR), (XR, YR), (XF, YR), (XF, gate[1])]; po, fb, tr, rl, ms, kick, legs = [], [], [], {}, {}, [], []; CI = 170
    for k, ((a, b), (c, d)) in enumerate(zip(P_[:-1], P_[1:])):
        L = math.hypot(c-a, d-b); D = np.array([c-a, d-b])/L; F = T(a, b, Z0)*Rz(math.degrees(math.atan2(D[1], D[0]))); u0, u1 = 30 if k == 0 else CI, L-(30 if k == 4 else CI); us = np.linspace(u0, u1, max(1, round((u1-u0)/1000))+1); legs.append((F, us)); po += [F*T(u, 0, 0) for u in us]; fb += [F*T(u, 0, 12)*l for u in us for l in kit.grid(2, 2, 100, 40)]
        tr.append(tubular((F*T(u0, 0, 1500)).position, (F*T(u1, 0, 1500)).position, 24, 3)); kick.append(kit.cube(0 if k == 0 else 36.1, L-(0 if k == 4 else 30), 30, 36, 22, 126).moved(F))
        for u, v_ in zip(us[:-1], us[1:]):
            w = round(v_-u, 1); rl.setdefault(w, []).extend(F*T(u+30, 0, z_)*Ry(90) for z_ in (760, 150)); ms.setdefault(round(w-74, 1), []).append(F*T((u+v_)/2, -17, 805)*Rx(90))
        ms.setdefault(112., []).extend(F*T(u, -17, 805)*Rx(90) for u in ([] if k == 0 else [CI-88])+([] if k == 4 else [L-CI+88]))
        if k < 4:
            n = np.array([P_[k+2][0]-c, P_[k+2][1]-d]); n = n/np.linalg.norm(n)
            for z_, r, t in ((1500, 24, 3), (760, 16.8, 3), (150, 16.8, 3)): q = CI if z_ > 1000 else CI-30; tr.append(kit.pipe([(c-D[0]*q, d-D[1]*q, Z0+z_), (c, d, Z0+z_), (c+n[0]*q, d+n[1]*q, Z0+z_)], 2*r, 60, t))
    for i, (w, l) in enumerate(ms.items()): A.pla(f'hoist_rail_mesh{"" if i == 0 else i+1}', 'paint_red', mesh_plate(w, 1290, 75, 5), l, 'mesh in the rail: nothing of the hoist rope or the load bag can catch or fall', 'welded to the lower rails', **RED)
    A.pla('hoist_rail_post', 'paint_red', kit.box(1463.9, 60, 60, 4).moved(T(0, 0, 12)*Ry(-90)), po, 'posts of the rail, 1.5 m high'+OWN, 'welded to foot plates', **RED); A.pla('hoist_rail_foot', 'paint_red', _one(kit.plate(130, 74, 12, 10)-[kit.cyl(7, 40, -9, x, y) for x in (50, -50) for y in (20, -20)]), po, 'foot plates of the rail', **RED); A.pla('hoist_rail_bolt', 'stainless', kit.bolt(12, 35), fb, 'M12 bolts of the rail, through the edge members')
    A.put('hoist_rail', 'paint_red', tr, 'top rail, tube 48 x 3, and the bent corners', 'welded', **RED); [A.pla(f'hoist_rail_bar{"" if i == 0 else i+1}', 'paint_red', kit.tube(16.8, 13.8, w-60.2, .1), l, 'middle and bottom rails from post to post, tube 34 x 3', 'welded', **RED) for i, (w, l) in enumerate(rl.items())]; A.put('hoist_kick_plate', 'paint_red', kick, 'kick plates, 104 mm', 'welded', **RED)
    def half(g):                                                                           # half a clamp round the rail: it goes on from the side
        lo, hi = (25., 29.9) if g < 0 else (30.1, 35.); s = (kit.tube(30, 23, 30, -15).moved(Ry(90)).moved(T(0, 100, 30)) & kit.cube(-20, 20, 60, 140, *((-10, 29.9) if g < 0 else (30.1, 70))))
        s = _one(s+[kit.cube(-15, 15, *sorted((100+b*27, 100+b*48)), lo, hi) for b in (-1, 1)]+([kit.cube(-15, 15, -45, 90, .1, 5.9)] if g < 0 else [])); return _one(s-[kit.cyl(24.1, 60, -30).moved(Ry(90)).moved(T(0, 100, 30)), *[kit.cyl(3.2, 20, 20, 0, 100+b*39) for b in (-1, 1)]])
    mid = lambda k, i: (legs[k][1][i]+legs[k][1][i+1])/2; lb = [legs[k][0]*T(mid(k, i), 100, 1470) for k in (1, 3) for i in (1, 3, 5)]+[legs[2][0]*T(mid(2, i), 100, 1470) for i in (1, 4, 6)]; A.pla('hoist_rail_lamp', 'aluminium', kit.lamp(620), [l*Rz(180) for l in lb], 'white lamps under the top rail', 'clamps', coat=(.75, .76, .75)); A.pla('hoist_rail_lamp_lens', 'led', kit.lamp_lens(620), [l*Rz(180) for l in lb], 'lenses of the rail lamps', 'clips'); A.pla('hoist_rail_lamp_clamp', 'stainless', half(-1), (lc := [l*Rz(180)*T(a, 0, 0) for l in lb for a in (-200, 200)]), 'clamps of the lamps on the rail, lower half with the arm to the lamp', 'two screws'); A.pla('hoist_rail_lamp_cap', 'stainless', half(1), lc, 'upper halves of the clamps of the lamps', 'two screws'); A.pla('hoist_rail_lamp_screw', 'stainless', kit.bolt(6, 16), [l*T(0, 100+b*39, 35.1) for l in lc for b in (-1, 1)], 'screws of the lamp clamps'); A.pla('hoist_rail_lamp_nut', 'stainless', kit.nut(6), [l*T(0, 100+b*39, 24.9)*Rx(180) for l in lc for b in (-1, 1)], 'nuts on them')
    gm = (gate[0]+gate[1])/2; gw = gate[1]-gate[0]-30; GL = T(XF, gm, Z0)*Rz(90); m_ = gw/2-20
    A.put('hoist_gate', 'steel_yellow', mv(_all(kit.pipe([(-m_, 0, 170), (-m_, 0, 1440), (m_, 0, 1440), (m_, 0, 170)], 38, 70, 3), tubular((-m_+19.1, 0, 189), (m_-19.1, 0, 189), 15, 2.6), tubular((-m_+19.1, 0, 800), (m_-19.1, 0, 800), 13, 2.6), mesh_plate(gw-88, 1180, 75, 5).moved(T(0, -15.1, 790)*Rx(90)), *[kit.cube(-m_-15, -m_+15, -30, -12, h-50, h+50)-kit.rod((-m_, 0, 0), (-m_, 0, 1400), 19.05) for h in (330, 1250)]), GL), 'gate towards the coolers, opens inwards and falls shut', 'two hinges'); A.put('hoist_gate_hinge', 'stainless', [q for h in (330, 1250) for q in mv(hinge(100), GL*T(-gw/2-8, -30.1, h)*Rx(90))], 'hinges of the gate'); A.put('hoist_gate_latch', 'stainless', mv(kit.latch(), GL*T(m_, -19.1, 900)*Rx(90)), 'latch of the gate')
    # marking
    A.put('hoist_ring', 'label_yellow', closed([kit.tube(1500, 1350, 4, ZD-1.9).moved(T(9100, 0, 0))-[kit.cube(c.position.X-36, c.position.X+36, c.position.Y-18, c.position.Y+18, ZD-10, ZD+10) for c in clips if 1290 < math.hypot(c.position.X-9100, c.position.Y) < 1560]]), 'yellow ring: here the load comes down', 'clamped to the grating'); A.put('hoist_disc', 'label_yellow', kit.cyl(260, 4, ZD-1.9, 9100, 0), 'middle of the ring', 'clamped'); mk = kit.cube(-240, 240, -75, 75, 0, 4); st = [T(x, y, ZD-1.8)*Rz(r) for x, y, r in marks]
    A.pla('hoist_marking_white', 'label', mk, st[1::2], 'white marking plates along the edge', 'clamped to the grating'); A.pla('hoist_marking_red', 'plastic_red', mk, st[::2], 'red marking plates along the edge', 'clamped to the grating')
    on = lambda k, i: legs[k][0]*T(float(legs[k][1][i]), 0, 1524); li = [on(1, 0), on(1, 3), on(1, -1), on(3, 0), on(3, 3), on(3, -1), on(2, 4)]
    A.pla('hoist_light_body', 'aluminium', _all(_one(kit.rev([(0, 0), (40, 0), (40, 10), (28, 16), (28, 60), (0, 60)])-[kit.cyl(2.6, 9, 10, 34*math.cos(a), 34*math.sin(a)) for a in rng(0, 6.2, math.pi/3)]), *[kit.rod((34*math.cos(a), 34*math.sin(a), 13.5), (34*math.cos(a), 34*math.sin(a), 149.9), 2.5) for a in rng(0, 6.2, math.pi/3)], kit.tube(37, 31, 5, 150)), li, 'bodies and guards of the deck lights', 'clamped to the top rail'); A.pla('hoist_light_lens', 'led_green', kit.rev([(0, 60), (26, 60), (26, 110), (18, 135), (0, 142)]), li, 'green light: deck clear, rotor stopped', 'screwed in')
    fl_ = [legs[k][0]*T(float(legs[k][1][i]), 127, ZD+420-Z0)*Rx(-35) for k in (1, 3) for i in (2, 4)]; A.pla('hoist_floodlight', 'paint_dark', _one(kit.cube(-150, 150, -45, 0, -90, 90)+[*[kit.cube(-150, 150, -75, -44, z_, z_+6) for z_ in range(-80, 81, 20)], kit.cube(-20, 20, -110, -44, -11, 11)]), fl_, 'floodlights of the deck', 'bracket on the posts'); A.pla('hoist_floodlight_lens', 'led', kit.cube(-135, 135, .1, 6, -76, 76), fl_, 'lens of the floodlight', 'frame')
    # trunk and hatch down to the roof, ladder inside
    zr = min(zroof(a, b) for a in TR[:2] for b in TR[2:])-70; a, b = TR[1]-TR[0], TR[3]-TR[2]; xm = (TR[0]+TR[1])/2; dk = kit.cube(HG+2, HG+dx-4, -dy+4, dy-4, ZD-8, ZD-2)-kit.cube(TR[0]-2, TR[1]+2, TR[2]-2, TR[3]+2, 0, 99999)
    A.put('deck_hatch_plate', 'galvanised', [dk]+[kit.angle(920, 60, 6).moved(T(5851, y, ZD-70)) for y in (445, -505)], 'chequered plate round the deck hatch', 'bolted'); A.put('trunk_wall', 'aluminium', frame_(a, b, a-12, b-12, 40, 34, zr, ZD+60-zr).moved(T(xm, 0, 0)), 'trunk from the roof opening to the hoist deck: the way out stays dry', 'flange on the roof'); A.put('trunk_flange', 'aluminium', [kit.cube(TR[0]-40, TR[1]+40, s*(b/2+2)-(40 if s < 0 else 0), s*(b/2+2)+(40 if s > 0 else 0), ZD-300, ZD-290) for s in (1, -1)], 'stiffeners round the trunk', 'welded')
    A.put('deck_hatch_lid', 'steel_yellow', _one(kit.plate(a+70, b+70, 8, 50).moved(T(xm, 0, ZD+60.1))+frame_(a+70, b+70, a+58, b+58, 50, 44, ZD+30, 36).moved(T(xm, 0, 0))), 'lid of the deck hatch', 'hinges'); A.put('deck_hatch_hardware', 'stainless', [q for y in (-250, 250) for q in mv(hinge(140), T(2*xm, 0, 0)*Rz(180)*T(TR[0]-36, y, ZD+45)*Ry(-90))]+[q for y in (-220, 220) for q in mv(kit.handle(200), T(TR[0]+90, y, ZD+68.2)*Rz(90))], 'hinges and handles of the lid', 'bolts')
    A.put('trunk_ladder', 'aluminium', [kit.box(ZD-20-7900, 60, 25, 2.5).moved(T(TR[1]-110, y, 7900)*Ry(-90)) for y in (-200, 200)]+[kit.rod((TR[1]-110, -198, z_), (TR[1]-110, 198, z_), 14) for z_ in rng(8040, ZD-100, 280)]+[kit.cube(TR[1]-97.4, TR[1]-6.1, y-4, y+4, z_-40, z_+40) for y in (-200, 200) for z_ in (9560, 10250)], 'ladder through the trunk, on four lugs', 'lugs welded to the trunk'); A.put('stowage_box', 'paint_red', [q.moved(T(6310, 3650, ZD-1.9)) for q in (_one(kit.plate(900, 420, 480, 20)-kit.plate(894, 414, 480, 17).moved(T(0, 0, 3))), _one(kit.plate(930, 450, 40, 20)-kit.plate(924, 444, 37, 17)).moved(T(0, 0, 443.2)))], 'box with stretcher, fire blanket and hoist gloves', 'four bolts', coat=(.75, .22, .02)); A.put('stowage_box_fitting', 'stainless', [q for x in (-250, 250) for q in mv(kit.latch(), T(6310+x, 3439.9, ZD+374)*Rx(90))]+mv(kit.handle(200), T(6310, 3439.9, ZD+200)*Rx(90)), 'latches and handle of the box')
MAST = [(3500, 5050), (3500, -5050)]
def masts(A, R):
    B = {k: [] for k in ('tube', 'foot', 'bolt', 'arm', 'rod', 'stay', 'cup', 'vane', 'sonic', 'light', 'lens', 'cage', 'cable', 'clip', 'spike', 'cam', 'ice', 'aerial', 'box')}; H = 3600; c0 = H+15; pol = lambda r, a, z: (r*math.cos(a), r*math.sin(a), z); big = lambda q: max(q.solids(), key=lambda z: z.volume)
    for x, y in MAST:
        s0 = 1 if y > 0 else -1; L = T(x, y, zroof(x, y)); f = lambda k, *s: [B[k].extend(mv(t, L)) for t in s]; F = L.inverse()*seat(*roof(x, y), 340, 340); below = kit.cube(-400, 400, -400, 400, -300, 15.05).moved(F); axis = kit.cyl(57.1, 900, -300)
        f('tube', big(kit.tube(57, 52, H+75, -60)-below), kit.cyl(72, 14, H+15)); f('foot', kit.plate(340, 340, 15, 20).moved(F), *[big(ext(_face(_poly([(30, -4, 15.1), (150, -4, 15.1), (150, -4, 40), (70, -4, 200), (30, -4, 200)])), (0, 8, 0)).moved(F*Rz(a))-axis) for a in range(0, 360, 90)]); f('bolt', *[kit.bolt(16, 58).moved(F*l*T(0, 0, 15)) for l in kit.grid(2, 2, 270, 270)])
        for a in (180, 300, 60):                                                          # stay: lug on the mast, rod, block on a foot plate
            u, v = 900*math.cos(math.radians(a)), 900*math.sin(math.radians(a))
            if abs(y+v) < 5600:
                g = L.inverse()*seat(*roof(x+u, y+v), 120, 100); lug = kit.cube(50, 92, -7, 7, 2070, 2130).moved(Rz(a))-kit.cyl(57.1, 200, 2000); blk = kit.cube(-20, 20, -20, 20, 10.05, 46).moved(g); e = (g*T(0, 0, 40)).position; f('stay', lug, kit.plate(120, 100, 10, 10).moved(g), blk, big(kit.rod((u*.09, v*.09, 2100), tuple(e), 15)-lug-blk))
        f('arm', kit.box(1640, 50, 50, 4).moved(T(0, -820, H+54)*Rz(90)), kit.box(900, 40, 40, 3).moved(T(60+17.1, -450, H-500)*Rz(90)), *[big(kit.rod((60, s*420, H-478), (0, s*560, H+34), 9)-kit.cube(20, 120, -900, 900, H-520, H-479.9)-kit.cube(-25, 25, -900, 900, H+29, H+80)) for s in (1, -1)]); f('rod', kit.rev([(0, H+79.1), (14, H+79.1), (14, H+140), (8, H+150), (8, H+1180), (1, H+1220), (0, H+1220)]))
        base = kit.rev([(0, 0), (30, 0), (30, 30), (22, 36), (22, 150), (28, 156), (28, 175), (0, 175)]); hub = kit.rev([(0, 175.1), (17, 175.1), (17, 215), (8, 225), (0, 225)]); cups = []
        for a in (90, 210, 330): q = Rz(a); cups += [kit.rod((10, 0, 200), (126, 0, 200), 4).moved(q), _one(Solid.make_sphere(42, Plane.XY, 0, 90, 360)-Solid.make_sphere(39.5, Plane.XY, 0, 90, 360)).moved(q*T(165, 0, 200)*Rx(90))]
        for q in cups: hub = hub+q
        z = H+79.1; f('cup', *[q.moved(T(0, -770*s0, z)) for q in (base, _one(hub))]); f('vane', *[q.moved(T(0, 770*s0, z)) for q in (base, _one(kit.rev([(0, 175.1), (20, 175.1), (20, 220), (0, 226)])+kit.rod((-230, 0, 200), (260, 0, 200), 7)+kit.rev([(0, 0), (16, 0), (16, 50), (4, 80), (0, 80)]).moved(T(-225, 0, 200)*Ry(-90))+ext(_face(_poly([(180, -2, 206), (420, -2, 206), (460, -2, 380), (300, -2, 380), (240, -2, 200)])), (0, 4, 0))))])
        so = kit.rev([(0, 0), (55, 0), (55, 90), (40, 110), (16, 110), (16, 250), (60, 250), (60, 264), (0, 264)])
        for a in (0, math.pi/2, math.pi, 1.5*math.pi): so = so+kit.pipe([pol(30, a, 100), pol(105, a, 130), pol(105, a, 200)], 11, 20)
        f('sonic', *[q.moved(T(77, 320, H-479.9)) for q in _one(so).solids()])
        yl = 360*s0; f('light', kit.rev([(0, 0), (120, 0), (120, 25), (85, 37), (85, 80), (0, 80)]).moved(T(0, yl, z)), kit.rev([(0, 300), (88, 300), (74, 318), (0, 330)]).moved(T(0, yl, z))); f('lens', kit.rev([(0, 80), (80, 80), (92, 105), (80, 130), (92, 155), (80, 180), (92, 205), (80, 230), (92, 260), (80, 300), (0, 300)]).moved(T(0, yl, z)))
        f('cage', *[kit.pipe([pol(112, a, 30.5), pol(122, a, 330), pol(31, a, 380)], 7, 50).moved(T(0, yl, z)) for a in rng(0, 6.2, math.pi/4)], *[Solid.make_torus(r_, 3.5, Plane(origin=(0, yl, z+h_))) for h_, r_ in ((130, 122.2), (250, 126.1))], kit.cyl(30, 9, z+374, 0, yl))
        ca = [2*math.pi/3, 4*math.pi/3]; f('cable', *[kit.cable([pol(71.1, a, 75), pol(71.1, a, H-60), pol(100, a, H+6), (-45, q*120, H+12), (-45, q*e, H+12)], 15) for a, q, e in zip(ca, (1, -1), (700, 760))])
        f('clip', *[t.moved(Plane(origin=(71.1*math.cos(a), 71.1*math.sin(a), h), x_dir=(0, 0, 1), z_dir=(math.cos(a), math.sin(a), 0)).location) for a in ca for h in range(300, H-200, 420) for t in kit.p_clip(16).solids()])
        if s0 > 0: f('cam', kit.cube(-60, 60, -40, 40, 0, 80).moved(T(140, -400, H-455)), kit.cyl(30, 40).moved(T(200, -400, H-410)*Ry(90)), kit.cube(-20, 20, -10, 10, -24.9, 0).moved(T(100, -400, H-455)), kit.plate(170, 100, 3, 8).moved(T(160, -400, H-375)))
        else: f('ice', kit.rev([(0, 4), (30, 4), (30, 60), (12, 70), (12, 190), (6, 195), (6, 250), (0, 250)]).moved(T(77, -250, H-479.9)), kit.cube(42, 112, -285, -215, H-479.9, H-476)); f('box', *mv(kit.junction_box(260, 200, 110), T(-57.1, 0, 1300)*Ry(-90)))
        f('aerial', kit.rev([(0, 0), (18, 0), (18, 60), (12, 66), (12, 700), (0, 712)]).moved(T(77, 60 if s0 > 0 else 180, H-479.9))); f('spike', *[kit.rod((s*8, q, H+79.1), (s*50, q+R_, H+190), 1.3) for q in rng(-690, 740, 50) for s, R_ in ((1, 6), (-1, -6), (0, 0)) if not 230 < q*s0 < 490 and abs(q) > 30])
    for k, n, m, wh in (('tube', 'mast_tube', 'galvanised', 'tubes of the two sensor masts, higher than the coolers'), ('foot', 'mast_foot', 'galvanised', 'feet with stiffeners'), ('bolt', 'mast_foot_bolt', 'zinc_flake', 'M16 through roof and backing plate'), ('stay', 'mast_stay', 'galvanised', 'stays of the masts'), ('arm', 'mast_arm', 'galvanised', 'arms for the sensors'), ('rod', 'lightning_rod', 'aluminium', 'lightning rods over the sensors'), ('cup', 'cup_sensor', 'aluminium', 'wind speed by cups'), ('vane', 'wind_vane', 'aluminium', 'wind direction'), ('sonic', 'ultrasonic_sensor', 'plastic_grey', 'wind speed and direction by sound, heated'), ('light', 'aviation_light_body', 'aluminium', 'aviation lights'), ('lens', 'aviation_light_lens', 'led_red', 'red lens'), ('cage', 'aviation_light_cage', 'stainless', 'cage: a lightning strike hits it, not the lamp'), ('cable', 'mast_cable', 'cable_black', 'cables of sensors and lamps'), ('clip', 'mast_cable_clip', 'stainless', 'cable bands'), ('spike', 'bird_spike', 'stainless', 'bird spikes on the arms'), ('cam', 'camera', 'plastic_grey', 'camera on coolers and hoist deck'), ('ice', 'ice_detector', 'stainless', 'ice detector: its rod rings lower with ice on it'), ('box', 'mast_junction_box', 'plastic_grey', 'junction box'), ('aerial', 'radio_aerial', 'plastic_black', 'radio aerials')): A.put(n, m, B[k], wh)
# ------------------------------------------------------------------ rear wall, x 7000..7045
def rear(A, R):
    U = P.cover_half(True, 0, 65)[-1][:, 1:]; O = np.concatenate([U, P.cover_half(False, 0, 65)[-1][:, 1:][::-1][1:-1]]); c = np.array([0., U[0, 1]]); half = U[:33]
    hz = lambda y: float(np.interp(abs(y), half[::-1, 0], half[::-1, 1])); hzl = lambda y: 2*c[1]-hz(y); hy = lambda z: float(np.interp(abs(z-c[1]), half[:, 1]-c[1], half[:, 0]))
    def clip(poly, a, b, k):
        o = []
        for p, q in zip(poly, np.roll(poly, -1, 0)):
            fp, fq = a*p[0]+b*p[1]-k, a*q[0]+b*q[1]-k
            if fp <= 0: o.append(p)
            if fp*fq < 0: o.append(p+(q-p)*fp/(fp-fq))
        return np.array(o)
    def pane(y0, y1, z0, z1, e, s=0.):
        q = c+(O-c)*(1-s/4000.)
        for a, b, k in ((1, 0, y1-e), (-1, 0, -y0-e), (0, 1, z1-e), (0, -1, -z0-e)):
            if len(q): q = clip(q, a, b, k)
        if len(q) < 3: return None
        k = [q[0]]
        for p in q[1:]:
            if np.linalg.norm(p-k[-1]) > 3: k.append(p)
        return k if np.linalg.norm(k[0]-k[-1]) > 3 else k[:-1]
    ys = [-5700, -3650, -1850, 0, 1850, 3650, 5700]; zs = [300, 1290, 3520, 5640, 7210, 8700]; DOOR = (400, 1450, 1360, 3420); GR = [(y, 6425) for y in (-2750, -925, 925, 2750)]; ho = [kit.cube(6900, 7200, *DOOR)]+[kit.cube(6900, 7200, y-600, y+600, z-450, z+450) for y, z in GR]; L = [], [], []
    for y0, y1 in zip(ys[:-1], ys[1:]):
        for z0, z1 in zip(zs[:-1], zs[1:]):
            for i, (e, x0, x1) in enumerate(((G, 7038, 7045), (G+10, 7007.05, 7037.95), (G+10, 7000, 7007))):
                q = pane(y0, y1, z0, z1, e, 14 if i else 0)
                if q is None or len(q) < 3: continue
                s = poly3([(x0, y, z) for y, z in q], (x1-x0, 0, 0))
                for h in ho: s = s-h
                L[i].extend(t for t in s.solids() if t.volume > 1e5)
    A.put('rear_outer_skin', 'grp_cover', L[0], 'outer skin of the rear wall panels', 'glued to the core'); A.put('rear_core', 'foam', L[1], 'foam core of the rear wall', 'between the skins'); A.put('rear_inner_skin', 'glass_laminate', L[2], 'inner skin of the rear wall', 'glued to the core', coat=(.66, .68, .62))
    fl, bo, bead = [], [], []
    for y in ys[1:-1]:                                                                     # every panel has its own flanges: they end where the joint across begins
        z0, z1 = hzl(y)+150, hz(y)-150; Zs = [z0]+[z for z in zs[1:-1] if z0+100 < z < z1-100]+[z1]; bead.append(kit.cube(7000, 7041, y-G+.1, y+G-.1, z0-90, z1+90))
        for a, b in zip(Zs[:-1], Zs[1:]): a_, b_ = a+(G if a > z0 else 0), b-(G if b < z1 else 0); fl += [kit.cube(6930, 6999.9, y+q, y+q+10, a_, b_) for q in (G, -G-10)]; bo += [T(6960, y+G+10, z)*Rx(-90) for z in np.linspace(a_+70, b_-70, max(2, round((b_-a_-140)/250)+1))]
    for z in zs[1:-1]:
        h = hy(z)-150; Y = [-h]+[y for y in ys[1:-1] if abs(y) < h]+[h]
        for a, b in zip(Y[:-1], Y[1:]): fl += [kit.cube(6930, 6999.9, a+(G+11 if a > -h else 0), b-(G+11 if b < h else 0), z+q, z+q+10) for q in (G, -G-10)]; bead.append(kit.cube(7000, 7040.5, a+(G if a > -h else -85), b-(G if b < h else -85), z-G+.1, z+G-.1)); bo += [T(6960, y, z+G+10) for y in np.linspace(a+110, b-110, max(2, round((b-a-220)/250)+1))]
    A.put('rear_flange', 'glass_laminate', fl, 'flanges of the rear wall panels', 'laminated on'); A.put('rear_sealant', 'silicone', bead, 'sealing beads of the rear wall', 'glued', coat=(.05, .052, .055)); A.pla('rear_bolt', 'zinc_flake', kit.bolt(12, 57), bo, 'bolts through the flanges'); A.pla('rear_nut', 'zinc_flake', kit.nut(12), [l*T(0, 0, -45)*Rx(180) for l in bo], 'nuts on them'); A.pla('rear_spacer', 'plastic_black', kit.tube(13.8, 6.5, 2*G-.2), [l*T(0, 0, -10-2*G+.1) for l in bo], 'sleeves between the two flanges', 'on the bolt')
    rim, sc = [], []; ww = np.linspace(0, 2, 97)
    for a, b in zip(ww[:-1:6], ww[6::6]):
        q = BRepOffsetAPI_ThruSections(True, False, 1e-2)
        for t in np.linspace(a+.0012, b-.0012, 7):
            r = K.n_(6990., t)*[0, 1, 1]; r /= np.linalg.norm(r); o = K.p(7000., t); q.AddWire(_poly([o+r*6+[-3, 0, 0], o+r*6+[52, 0, 0], o-r*80+[52, 0, 0], o-r*80+[45.3, 0, 0], o+r*.5+[45.3, 0, 0], o+r*.5+[-3, 0, 0]]))
        rim.append(_solid(q))
    for t in [a+(b-a)*(j+.5)/11 for a, b in zip(ww[:-1:6], ww[6::6]) for j in range(11)]: r = K.n_(6990., t)*[0, 1, 1]; r /= np.linalg.norm(r); sc.append(T(*(K.p(7000., t)-r*45+[52, 0, 0]))*Ry(90))
    A.put('rear_rim', 'grp_cover', rim, 'corner strips between rear wall and shell', 'screws and sealant'); A.pla('rear_rim_screw', 'stainless', kit.bolt(10, 26), sc, 'screws of the corner strips')
    y0, y1, z0, z1 = DOOR; W, H = y1-y0, z1-z0; X = T(7045, (y0+y1)/2, (z0+z1)/2)*Ry(90)*Rz(90)
    A.put('service_door_frame', 'aluminium', [frame_(W-4, H-4, W-70, H-70, 60, 40, -60, 60).moved(X), frame_(W+150, H+150, W-70, H-70, 90, 40, .5, 16).moved(X)], 'frame of the service door in the rear wall', 'screws'); A.put('service_door', 'grp_cover', [kit.plate(W-30, H-30, 34, 70).moved(X*T(0, 0, 24)), kit.plate(W-240, 700, 8, 50).moved(X*T(0, -480, 58)), kit.plate(W-240, 420, 8, 50).moved(X*T(0, 700, 58))], 'door to the outside: for the evacuation device and big parts', 'three hinges'); A.put('service_door_seal', 'rubber', frame_(W-34, H-34, W-66, H-66, 66, 60, 16.6, 7.3).moved(X), 'door seal')
    A.put('service_door_hinge', 'stainless', [q for h in (-800, 0, 800) for q in mv(hinge(180), X*T(-W/2+4, h, 58))], 'hinges'); A.put('service_door_latch', 'stainless', mv(kit.latch(), X*T(W/2-90, -60, 58))+[q for h in (-300, 300) for q in mv(kit.handle(260), X*T(W/2-60, h, 58)*Rz(90))], 'latch and handles'); A.put('service_door_window', 'glass', kit.plate(380, 300, 10, 40).moved(X*T(0, 250, 58)), 'window', 'rubber profile', coat=(.05, .07, .08))
    A.put('service_door_hood', 'grp_cover', poly3([(7045.2, y0-120, z1+130), (7045.2, y0-120, z1+210), (7230, y0-120, z1+140), (7230, y0-120, z1+110)], (0, W+240, 0)), 'rain hood over the door', 'screws'); A.put('service_door_step', 'galvanised', [kit.grating(260, W, 40).moved(T(7185, (y0+y1)/2, z0-125))]+[poly3([(7045.2, y, z0-90), (7310, y, z0-90), (7045.2, y, z0-305)], (0, 8, 0)) for y in (y0-8, y1)], 'step under the door', 'bolted'); A.put('service_door_grab', 'steel_yellow', [q for s in (1, -1) for q in mv(kit.handle(620), X*T(s*(W/2+140), 0, 0)*Rz(90))], 'grab rails beside the door')
    for y, z in GR: grille(A, T(7045, y, z)*Ry(90)*Rz(90), 1200, 900, False)
    PY = (-3400, -1700, 200, 1650, 3400); A.put('rear_frame_post', 'steel_painted', [kit.cube(6729.9, 6929.9, y-50, y+50, hzl(y)+210, hz(y)-210)-kit.cube(6735.9, 6923.9, y-44, y+44, hzl(y)+200, hz(y)-200) for y in PY], 'posts behind the rear wall, 200 x 100 x 6 on edge', 'feet on the shell, clipped to the panel flanges'); A.put('rear_frame_girt', 'steel_painted', [kit.box(2*hy(z)-420, 60, 60, 4).moved(T(6699.8, -hy(z)+210, z)*Rz(90)) for z in (3700, 5450, 7340)], 'girts across them', 'bolted cleats')
    near = [strip(*xline(6600, 6996, w), rect(-45, 45, 5, 125)) for w in (.3, .7, 1.3, 1.7)]; e = [(seat_in(*roof(6890., y), 130, 150), y, hz(y)-210) for y in PY]+[(seat_in(*belly(6890., y), 130, 150), y, hzl(y)+210) for y in PY]; cheek = []
    for l, y, za in e:
        o = l.position; g = 1 if o.Z > za else -1; under = kit.cube(-400, 400, -400, 400, -500, 10.05).moved(l); cheek += [t for q, th_ in (((-58.1, 8), (50.1, 8)) if abs(y) < 3000 else ((-66.1 if y > 0 else 50.1, 16),)) for t in (max((kit.cube(6862, 6918, y+q, y+q+th_, *sorted((za-60*g, o.Z+150*g)))-under).solids(), key=lambda t: t.volume)-near).solids() if t.volume > 2e4]
    A.put('rear_frame_foot', 'steel_painted', cheek+[q for l, *_ in e for q in mv(kit.plate(130, 150, 10, 12), l)], 'feet that tie the posts to the shell', 'welded, four M12'); A.pla('rear_frame_bolt', 'zinc_flake', kit.bolt(12, 40), [l*T(a, b, 10) for l, *_ in e for a in (-48, 48) for b in (-60, 60)], 'M12 of the post feet')
    A.pla('rear_frame_cleat', 'steel_painted', _all(kit.angle(60, 50, 6)), [T(6729.7, y+50.1, z+30.2)*Rz(180) for y in PY for z in (3700, 5450, 7340) if abs(y) < hy(z)-300], 'cleats between posts and girts', 'M12')
GN = [0]
def relief(A):
    """where the burst ducts of the switchgear pass the starboard wall: collar, flap outside; corners of 20 mm, so that the skin does not tear there"""
    co, ru, fl, rd, ms, ri, rv = [], [], [], [], [], [], []
    for x, z in RELIEF:
        q = [K.p(*side(x+a*130, z+b*130, False)) for a in (-1, 0, 1) for b in (-1, 0, 1)]; ye = float(min(v[1] for v in q))-22; o = lambda s: s.moved(T(x, 0, z))
        box_ = lambda r, y0, y1: kit.plate(2*r, 2*r, y1-y0, r-80 if r < 110 else 6).moved(T(0, y1, 0)*Rx(90)); us = sorted((side(x-128, z, False)[0], side(x+128, z, False)[0])); ws = sorted(side(x, z+b*128, False)[1] for b in (-1, 1))
        lug = [kit.cube(a-3, a+3, ye-14, ye+40, 102, 128)+kit.cube(a-3, a+3, ye, ye+40, 94, 103)-kit.rod((-200, ye-6, 118), (200, ye-6, 118), 4.2) for a in (-88, 88)]
        rl = [T(0, -6274, 0)*Ry(q)*T(e, 0, 106.4) for q in (0, 90, 180, 270) for e in (-50, 50)]; pin = [kit.cyl(2.5, 40, -20).moved(l) for l in rl]
        co.append(o(_one((box_(103, ye, -6252.1)+lug)-[box_(100, -8000, -5000), *pin]))); ri.append(o(_one((box_(106.4, -6290, -6252.1)+box_(120, -6256, -6252.1))-[box_(103.15, -8000, -5000), *pin]))); rv += [T(x, 0, z)*l for l in rl]
        co += closed((patch(*us, *ws, -4.2, -.15)-o(box_(103.05, -8000, -5000))).solids())
        ru.append(o(box_(120, -6252, -6240.1)-box_(100, -8000, -5000))); rd.append(o(kit.rod((-100, ye-6, 118), (100, ye-6, 118), 4)))
        fl.append(o(_one(kit.cube(-108, 108, ye-2.2, ye-.2, -108, 101.5)+(kit.cube(-80, 80, ye-9.5, ye-.4, 100, 126)-kit.rod((-200, ye-6, 118), (200, ye-6, 118), 4.1))))) 
        ms += [o(_one(kit.cube(-100, 100, ye+20, ye+22, -81, -79)+[kit.cube(-100, 100, ye+20, ye+22, v-1, v+1) for v in range(-60, 81, 20)]+[kit.cube(v-1, v+1, ye+21, ye+23, -100, 100) for v in range(-80, 81, 20)]))]
    A.put('relief_collar', 'aluminium', co, 'collars through the wall for the burst ducts of the switchgear', 'flange glued to the skin, sealed'); A.put('relief_ring', 'aluminium', ri, 'flanges of the collars inside: put over the collar once it stands in the wall', 'eight rivets'); A.pla('relief_rivet', 'aluminium', _one(kit.cyl(5, 1.6, .05)+kit.cyl(2.4, 8, -7.4)), rv, 'rivets of the flanges', 'set'); A.put('relief_rubber', 'rubber', ru, 'soft frames between burst duct and wall: the skin moves, the duct does not', 'clamped'); A.put('relief_flap', 'aluminium', fl, 'flaps over the burst ducts: the gas of an arc pushes them open, a spring shuts them', 'on a rod'); A.put('relief_flap_rod', 'stainless', rd, 'rods the flaps swing on', 'in two lugs of the collar'); A.put('relief_mesh', 'stainless', ms, 'wire mesh against birds behind the flap', 'spot-welded')
def cock(d):
    """a ball valve with its lever across the pipe: shut"""
    q = list(kit.valve(d).solids()); return _all(*q[:-2], *[v.moved(Rz(90)) for v in q[-2:]])
def damper(S_, f, X, w, h, intake):
    """fire dampers on the inner end of a louvre frame, one cassette for every filter box; drawn open"""
    m = max(1, round(w/600)); fw = (w-40)/m; H2 = h/2-39; n = int(2*H2/106); p = (2*H2-14)/n
    for j in range(m):
        l = T(-w/2+20+fw*(j+.5), 0, -140); W = fw-1; tall = h-41 if intake else h-12; r = kit.rod((W/2-4, 0, -62), (W/2+4, 0, -62), 4.2)
        ring = frame_(W, tall, W-4, 2*H2-3, 4, 3, -3.3, 3.1); body = frame_(W, 2*H2, W-3, 2*H2-3, 4, 3, -122, 121.7); ear = kit.cube(W/2-90, W/2-1, -80, 90, -122, -120)
        S_['dframe'] += f(_one(ring+[body, ear, kit.cube(-W/2+1, W/2-1, -H2+1, -H2+13, -66, -63.3), kit.cube(-W/2+1, W/2-1, H2-13, H2-1, -60.7, -58)]), l); a = math.radians(75); c = (p-1)/2; e = (c*math.cos(a), -62-c*math.sin(a))      # blades one millimetre shorter than their distance: they swing past each other and close edge to edge
        for i in range(n): S_['dblade'] += f(_one(kit.cube(-W/2+16, W/2-16, -c, c, -.75, .75)+kit.rod((-W/2+1.6, 0, 0), (-W/2+55, 0, 0), 4)+kit.rod((-W/2+85, 0, 0), (W/2-1.6, 0, 0), 4)), l*T(0, -H2+7+p*(i+.5), -62)*Rx(-75))
        ys = [-H2+7+p*(i+.5) for i in range(n)]; S_['dlink'] += f(kit.cube(-W/2+60, -W/2+80, ys[0]+e[0]-3, ys[-1]+e[0]+3, e[1]-3.8, e[1]-.85), l)
        S_['dmotor'].append(X*l*T(W/2-46, 25, -122.1)*Rx(180)); S_['dswitch'].append(X*l*T(W/2-46, -58, -122.1)*Rx(180))
        if not intake: S_['dscrew'] += [X*l*T(q, b*(h/2-11.5), -3.3)*Rx(180) for q in (-fw/2+80, fw/2-80) for b in (-1, 1)]
def grille(A, X, w, h, intake):
    """louvred opening w x h, X: outer face, z outwards, y up"""
    k = 'intake' if intake else 'exhaust'; GN[0] += 1; i = GN[0]; n = int(h/100); f = lambda q, l=UP: [t.moved(X*l) for t in q.solids()]; S_ = STORE.setdefault(k, {q: [] for q in ('frame', 'blade', 'mesh', 'screw', 'gutter', 'filter', 'fbox', 'clip', 'dframe', 'dblade', 'dlink', 'dmotor', 'dswitch', 'dscrew', 'pack', 'screws')})
    S_['frame'] += f(_one(frame_(w-6, h-6, w-40, h-40, 14, 6, -140, 150)+(frame_(w-20, h-20, w-84, h-84, 8, 4, -60, 7.9) if intake else frame_(w-20, h-20, w-60, h-60, 8, 4, -60, 7.9))))+f(frame_(w+110, h+110, w-40, h-40, 30, 6, 10.1, 12)); S_['blade'] += [q for j in range(n) for q in f(poly3([(-w/2+22, -52, -30), (-w/2+22, -50, -33), (-w/2+22, 12, 8), (-w/2+22, 48, 12), (-w/2+22, 48, 15), (-w/2+22, 11, 11)], (w-44, 0, 0)), T(0, -h/2+80+(h-130)*j/(n-1), 0))]; S_['mesh'] += f(mesh_plate(w-46, h-46), T(0, 0, -52))
    nold = len(S_['screw'])
    if intake:
        o = X.position; p_ = o.Y > 0; uw = np.array([side(o.X+a*(w/2+75), o.Z+b*(h/2+75), p_) for a in (-1, 0, 1) for b in (-1, 0, 1)])
        S_['pack'] += closed((patch(uw[:, 0].min(), uw[:, 0].max(), uw[:, 1].min(), uw[:, 1].max(), -95, -.2) & frame_(w+90, h+90, w+.6, h+.6, 24, 6, -95, 104.9).moved(X)).solids())
        gap = lambda l: (lambda v: max(0., abs(v.Y)-12-abs(float(K.p(*side(v.X, v.Z, p_))[1]))))(l.position)
    S_['screw'] += [X*T(a, s*(h/2+28), 22) for a in np.linspace(-w/2, w/2, max(4, round(w/200)+1)) for s in (1, -1)]+[X*T(s*(w/2+28), a, 22) for a in np.linspace(-h/2+120, h/2-120, max(2, round(h/200)-1)) for s in (1, -1)]
    if intake:
        new = S_['screw'][nold:]; S_['screw'] = S_['screw'][:nold]
        for l in new: S_['screws'].append((5*math.ceil((40+gap(l))/5), l))
    damper(S_, f, X, w, h, intake)
    if intake:
        xs = (o := X.position).X-w/2-90, o.X+w/2+90; p_ = o.Y > 0; u, wg = side(o.X, o.Z+h/2+100, p_); k_ = 1 if K.p(u, wg+.001)[2] > K.p(u, wg)[2] else -1; us = side(xs[0], o.Z+h/2+100, p_)[0], side(xs[1], o.Z+h/2+100, p_)[0]
        Xg = np.linspace(*us, 9); Wg = np.array([side(float(K.p(q, wg)[0]), o.Z+h/2+100, p_)[1] for q in Xg]); q_, n_, s_, _ = path(Xg, Wg); k_ = 1 if s_[4][2] > 0 else -1; S_['gutter'].append(strip(Xg, Wg, [(-3*k_, -.1), (3*k_, -.1), (3*k_, -84), (28*k_, -84), (28*k_, -90), (-3*k_, -90)]))
        m = max(1, round(w/600)); fw = (w-40)/m
        for j in range(m):
            l = T(-w/2+20+fw*(j+.5), 0, -140); S_['fbox'] += f(frame_(fw-1, h-41, fw-41, h-81, 8, 4, 0, 79.9), l); S_['filter'] += [q for a in np.linspace(-h/2+75, h/2-75, 2*int(h/90)) for q in f(kit.cube(-fw/2+21, fw/2-21, a-17, a+17, 6, 70), l)]
            S_['clip'] += [X*l*T(a, b*(h/2-20.5), -3.35)*Rx(180)*Rz(0 if b < 0 else 180) for a in (-fw/2+70, fw/2-70) for b in (-1, 1)]
STORE = {}
def flush(A):
    for k, S_ in STORE.items():
        wh = {'intake': 'air intakes in the walls', 'exhaust': 'exhaust openings in the rear wall'}[k]
        A.put(k+'_frame', 'aluminium', S_['frame'], 'frames of the '+wh, 'screws'); A.put(k+'_blade', 'aluminium', S_['blade'], 'blades: let air through, throw rain out', 'riveted in the frame'); A.put(k+'_mesh', 'stainless', S_['mesh'], 'mesh against birds', 'clamped behind the blades'); A.pla(k+'_screw', 'stainless', kit.bolt(8, 40), S_['screw'], 'screws of the frames') if S_['screw'] else None
        for L_ in sorted({q for q, _ in S_['screws']}): A.pla(f'{k}_screw_{L_}', 'stainless', kit.bolt(8, L_), [l for q, l in S_['screws'] if q == L_], f'screws of the frames, M8 x {L_}: as long as the packing at their place asks')
        if S_['pack']: A.put(k+'_packing', 'glass_laminate', S_['pack'], 'packing between the flat frames and the bent wall', 'laminated on, sealed')
        # the pleats are folded paper: mostly air, therefore fill
        A.put(k+'_damper_frame', 'galvanised', S_['dframe'], 'frames of the fire dampers behind the '+wh, 'clips on the frame' if k == 'intake' else 'four M8 each'); A.put(k+'_damper_blade', 'galvanised', S_['dblade'], 'blades of the fire dampers: open while the coolers need air, shut by a spring when fire is found or the power fails', 'shafts in the frame'); A.put(k+'_damper_link', 'galvanised', S_['dlink'], 'bars that turn all blades of a damper together', 'a rivet at each blade')
        A.pla(k+'_damper_motor', 'plastic_grey', _all(kit.cube(-38, 38, -48, 48, 0, 58), kit.gland(16).moved(T(0, -48.1, 30)*Rx(90))), S_['dmotor'], 'motors with a spring: hold the damper open against it', 'two screws', fill=.45); A.pla(k+'_damper_switch', 'plastic_black', kit.cube(-16, 16, -12, 12, 0, 26), S_['dswitch'], 'position switches: tell that the damper is shut before the gas is let out', 'two screws', fill=.5)
        if S_['dscrew']: A.pla(k+'_damper_screw', 'stainless', kit.bolt(8, 20), S_['dscrew'], 'screws of the fire dampers')
        if k == 'intake': A.put('intake_gutter', 'aluminium', S_['gutter'], 'gutters over the intakes', 'screws and sealant'); A.put('salt_filter_box', 'aluminium', S_['fbox'], 'boxes of the salt filters', 'four clips'); A.put('salt_filter_mat', 'plastic_grey', S_['filter'], 'pleats of the salt filters', 'in the box', coat=(.70, .70, .66), fill=.12); A.pla('salt_filter_clip', 'steel_yellow', _one(kit.plate(24, 32, 3, 4)+kit.cyl(9, 8, 3)+kit.cube(-12, 12, 1.5, 15, -3.2, .5)), S_['clip'], 'quarter-turn clips: hold fire damper and filter box in the frame')
    STORE.clear()
# ------------------------------------------------------------------ front ring, belly, tower collar, mounts
def below(A, R):
    s0 = S['nflange1']+80; ring = lambda rz, a0, a1: Solid(_so(kit.BRepPrimAPI_MakeRevol(_face(_poly([(s, 0, r) for r, s in rz])), kit.gp_Ax1(gp_Pnt(0, 0, 0), kit.gp_Dir(1, 0, 0)), math.radians(a1-a0)).Shape())).moved(SH*Rx(a0)); fix = lambda s: s if s.volume > 0 else Solid(_so(s.wrapped.Reversed()))
    seg = lambda rz, n, gap=.05: [fix(ring(rz, 360*i/n+gap, 360*(i+1)/n-gap)) for i in range(n)]; rb = lambda n, s, r: [SH*Rx(360*(i+.5)/n)*T(s, 0, r) for i in range(n)]
    # the stator's seal carrier ends at r 5550, s 6965 (crew/stator.py), the drum's flange at r 5570, s 6830; the shell begins at s 6960, r 5555..5600
    # ring and lip follow the shell, which widens behind its front edge: sections through the shaft, drawn along it
    SI = np.linalg.inv(np.vstack([M_(SH), [0, 0, 0, 1]])); loc = lambda p: SI[:3, :3]@p+SI[:3, 3]; xx = np.linspace(K.x[0], K.x[0]+420, 40)
    def round_(prof, n, gap=.05):                                                          # prof(r): list of (radius, s); r(s, depth): radius of the shell there
        o = []
        for i in range(n):
            t = BRepOffsetAPI_ThruSections(True, True, 1e-2)
            for w in np.linspace(2*(i+gap/360)/n, 2*(i+1-gap/360)/n, 17):
                e = loc(K.p(K.x[0], w))*[0, 1, 1]; e /= np.linalg.norm(e); tb = {d: np.array([loc(p) for p in K.p(xx, np.full(40, w), np.full(40, d))]) for d in (-.15, 45.15)}; r = lambda q, d: float(np.interp(q, tb[d][:, 0], tb[d]@e)); t.AddWire(_poly([M_(SH)[:, :3]@(e*r_+[q, 0, 0])+M_(SH)[:, 3] for r_, q in prof(r)]))
            o.append(_solid(t))
        return o
    A.put('front_ring', 'aluminium', round_(lambda r: [(5480, s0+14), (r(s0+14, 45.15), s0+14), (r(s0+62, 45.15), s0+62), (r(s0+110, 45.15), s0+110), (r(s0+110, 45.15)-8, s0+110), (r(s0+62, 45.15)-8, s0+62), (r(s0+26, 45.15)-8, s0+26), (5480, s0+26)], 16), 'front ring behind the generator seal: stiffens the free edge of the shell', 'bolted to the shell'); A.put('front_seal', 'rubber', seg([(5551, s0-38), (5558, s0-44), (5599, s0-44), (5599, s0-1), (5551, s0-1)], 24), 'rubber seal between the shell and the carrier of the generator seal', 'squeezed by the lip')
    A.put('front_lip', 'aluminium', round_(lambda r: [(5558, s0-80), (5612, s0-80), (5612.2, s0+2), (r(s0+31, -.15)+12, s0+31), (r(s0+60, -.15)+12, s0+60), (r(s0+60, -.15), s0+60), (r(s0+31, -.15), s0+31), (5600.2, s0+2), (5600.2, s0-68), (5558, s0-68)], 16), 'lip over the gap to the turning generator', 'bolts'); A.put('front_brush', 'plastic_black', seg([(5556.5, s0-127), (5568, s0-127), (5568, s0-80.1), (5556.5, s0-80.1)], 72, .1), 'brush strips on the back of the turning drum: keep spray and birds out', 'pushed into the lip')
    A.pla('front_lip_bolt', 'stainless', kit.bolt(12, 80), [at(K.x[0]+44, 2*(i+.5)/96, -12.3) for i in range(96) if min(abs((2*(i+.5)/96-j+1) % 2-1) for j in WALL)*21800 > 40], 'bolts through lip, shell and front ring, in tapped holes of the ring')
    # tower collar
    n = 16; zc = -560; w0 = RHOLE; seg2 = lambda ri, ro, z0, z1, n, g: [q for i in range(n) for q in [ext(_face(_poly([(r*math.cos(a), r*math.sin(a), z0) for r, a in [(ri, t) for t in np.linspace(2*math.pi*(i+g)/n, 2*math.pi*(i+1-g)/n, 9)]+[(ro, t) for t in np.linspace(2*math.pi*(i+1-g)/n, 2*math.pi*(i+g)/n, 9)]])), (0, 0, z1-z0))]]
    A.put('tower_opening_rim', 'aluminium', [_one(p+q) for p, q in zip(seg2(RHOLE-14, RHOLE-2, -775, zc-.05, 8, .002), seg2(RHOLE-14, RHOLE+30, zc-12, zc-.05, 8, .002))], 'rim of the opening for the tower', 'bolts to the belly panels'); A.put('tower_collar_plate', 'grp_cover', seg2(RT+170, RHOLE+30, zc, zc+14, n, .003), 'collar plates that close the belly round the tower', 'bolts on the rim'); A.put('tower_collar_brush_holder', 'aluminium', [_one(q-kit.tube(RT+151.5, RT+100, 14.6, zc-22.3)) for q in seg2(RT+120, RT+190, zc-30, zc-.1, n, .003)], 'holder of the brush, with a groove', 'screws'); A.put('tower_collar_brush', 'plastic_black', seg2(RT+8, RT+150, zc-22, zc-8, 48, .01), 'brush that runs on the tower as the nacelle turns', 'in its holder')
    A.pla('tower_collar_bolt', 'zinc_flake', kit.bolt(12, 40), [T((RHOLE+8)*math.cos(a), (RHOLE+8)*math.sin(a), zc+14) for a in np.linspace(0, 2*math.pi, 97)[:-1]+math.pi/96]+[T((RT+176)*math.cos(a), (RT+176)*math.sin(a), zc+14) for a in np.linspace(0, 2*math.pi, 97)[:-1]+math.pi/96], 'bolts of the collar'); A.pla('tower_collar_rib', 'grp_cover', kit.cube(RT+200, RHOLE-20, -20, 20, zc+14.1, zc+70), [Rz(360*(i+.5)/n/2) for i in range(2*n)], 'ribs on the collar plates', 'laminated on')
    # belly hatch: z inwards from the outer surface
    x0, x1, y0, y1 = BH; C = at_in(*belly((x0+x1)/2, 0), 0); a, b = x1-x0-28, y1-y0-8
    A.put('belly_hatch_frame', 'aluminium', [frame_(a, b, a-116, b-116, 20, 10, -14, 160).moved(C), _one(frame_(a+190, b+170, a+.5, b+.5, 50, 20, -14, 13.9).moved(C)-kit.cyl(RHOLE+3, 2000, -1500))], 'frame of the hatch under the crane', 'bolts'); A.put('belly_hatch_leaf', 'grp_cover', [q.moved(C*T(0, s*(b/4-29), 0)) for s in (1, -1) for q in (kit.plate(a-126, b/2-70, 46, 12).moved(T(0, 0, 100)), *[kit.cube(x-25, x+25, -b/4+90, b/4-90, 146.1, 185) for x in (-420, -140, 140, 420)])], 'two leaves of the hatch with ribs, open inwards', 'hinges'); A.put('belly_hatch_seal', 'rubber', kit.cube(-a/2+66, a/2-66, -5.8, 5.8, 100, 146).moved(C), 'seal between the leaves', 'clamped')
    A.put('belly_hatch_hinge', 'stainless', [q for s in (1, -1) for x in (-560, 0, 560) for q in mv(hinge(160), C*T(x, s*(b/2-60.5), 146.1)*Rz(90))], 'hinges of the leaves'); A.put('belly_hatch_bolt', 'stainless', [q for s in (1, -1) for x in (-280, 280) for q in mv(kit.latch(), C*T(x, s*85, 146.1)*Rz(90))]+[q for s in (1, -1) for q in mv(kit.handle(200), C*T(0, s*150, 146.1))], 'bolts and handles of the leaves'); bs = [(5*math.ceil((24+zbelly(l.position.X, l.position.Y)-l.position.Z+4)/5), l) for l in [l for l in [C*T(x, s*(b/2+50), -14)*Rx(180) for x in np.linspace(-a/2, a/2, 9) for s in (1, -1)]+[C*T(s*(a/2+50), y, -14)*Rx(180) for y in np.linspace(-b/2+90, b/2-90, 9) for s in (1, -1)] if math.hypot(l.position.X, l.position.Y) > RHOLE+15]]
    for L_ in sorted({q for q, _ in bs}): A.pla(f'belly_hatch_screw_{L_}', 'stainless', kit.bolt(10, L_), [l for q, l in bs if q == L_], f'screws of the frame, M10 x {L_}: as long as the packing at their place asks')
    uw = np.array([belly(x, y) for x in (x0-120, (x0+x1)/2, x1+120) for y in (y0-120, 0, y1+120)]); A.put('belly_hatch_packing', 'glass_laminate', closed(((patch(uw[:, 0].min(), uw[:, 0].max(), uw[:, 1].min(), uw[:, 1].max(), -70, -.2) & frame_(a+190, b+170, a+4, b+4, 50, 4, 0, 90).moved(C))-kit.cyl(RHOLE+3, 2000, -1500)-kit.cube(x0-.3, x1+.3, y0-.3, y1+.3, -1500, 500)).solids()), 'packing between the flat frame of the hatch and the bent belly', 'laminated on, sealed')
    # drains
    dr = drains(); A.pla('drain_spout', 'stainless', _all(kit.tube(24, 21, 175, -110), kit.tube(52, 24.1, 5, -5.2)), [at_in(u, w, -sag(at(u, w), 104, 104, 0., u, w)) for u, w in dr], 'drains with a spout: water drips clear of the belly', 'screwed flange'); A.pla('drain_grate', 'stainless', kit.tube(50, 24.2, 6, 45.1), [seat_in(u, w, 100, 100)*T(0, 0, -45.1) for u, w in dr], 'flanges of the drains inside', 'nut')
    # oil trays under the floor behind the tower, each with a hose to a drain
    tr, tf, th, tp, tc, tl = [], [], [], [], [], []
    for s_ in (1, -1):
        uw = belly(4950, s_*1850); L = at_in(*uw, 132)
        tray = lambda o: mv(_all(_one(frame_(1240, 1080, 1234, 1074, 30, 27, 3, 85)-o), kit.plate(1240, 1080, 3, 30), *[kit.cube(x-20, x+20, -470, 470, 3, 9) for x in (-400, 0, 400)]), L)
        Q = L.inverse(); u, w = min(dr, key=lambda t: np.linalg.norm(K.p(*t)-K.p(4900, belly(4900, s_*2600)[1]))); e = (Q*seat_in(u, w, 100, 100)*T(0, 0, 8)).position; up_ = ((Q*seat_in(u, w, 100, 100)*T(0, 0, 60)).position)
        for x in (-508, 535):
            for y in (-440, 440): o = (L*T(x, y, 0)).position; f_ = belly(o.X, o.Y); tf.append(pad(L*T(x, y, 0), 50, 50, -.1, 45.1, *f_, n=3))
        g = 1 if e.Y > 0 else -1; tr += tray(kit.rod((e.X, g*500, 25), (e.X, g*580, 25), 8.8)); tc += mv(cock(25), L*T(e.X, g*(540.1+kit.valve_length(25)/2), 25)*Rz(90)); tl.append(L*T(e.X+130, g*540.05, 45)*Rx(-90*g)); th += mv(kit.hose([(e.X, g*(540.3+kit.valve_length(25)), 25), (e.X, g*690, 25), tuple(up_), tuple(e)], 25), L); tp += mv(kit.junction_box(120, 90, 60), L*T(520, -g*300, 3.1))
    A.put('oil_tray_cock', 'brass', tc, 'cocks between tray and hose, drawn shut: oil is let into a can, not into the sea', 'screwed into the tray'); A.pla('oil_tray_label', 'label_yellow', _one(kit.label(90, 50)), tl, 'labels at the cocks: keep shut, drain only clean water, oil into a can', 'glued')
    A.put('oil_tray', 'aluminium', tr, 'oil-tight trays under the floor: nothing drips into the sea', 'feet on the inner skin'); A.put('oil_tray_foot', 'galvanised', tf, 'feet of the trays', 'glued pads'); A.put('oil_tray_hose', 'hose_black', th, 'hose from the cock to the drain: its end is lifted out of the drain and held into a can when there is oil in the tray', 'hose fittings'); A.put('oil_tray_switch', 'plastic_grey', tp, 'level switch: calls when oil stands in the tray', 'two screws')
    # mounts between the skin and the ends of the outriggers of the main frame (crew/yaw.py): 95 mm of room
    OFF = 9.; m0 = [side(x, z, p) for x in OUTR for z in (990, 740) for p in (True, False)]; ml = [at_in(*q, 45.05)*T(0, 0, OFF) for q in m0]; mp = [pad(at_in(*q, 45.05), 250, 210, OFF-.05, 45.1, *q) for q in m0]; c_ = P.cover_half(False, 120); nh = len(c_[0])//2
    def end(x, z, X=[], Y=[]):      # half width at which the outriggers end, as crew/yaw.py reckons it
        X, Y = [], []
        for c in c_[:-1]: o = np.argsort(c[:nh, 2]); X.append(np.interp(z, c[o, 2], c[o, 0])); Y.append(np.interp(z, c[o, 2], c[o, 1]))
        return float(np.interp(x, X, Y))
    fk, fb, tb, tr_, ts, tg, tn = [], [], [], [], [], [], []
    for x in OUTR:
        w0, w1 = end(x, 1270), end(x, 620); ye = lambda z: float(np.interp(z, [600, 1150], [w1, w0-20]))
        for z in (990, 740):
            for p in (True, False):
                g = 1 if p else -1; u, w = side(x, z, p); n = -K.n_(u, w); o = K.p(u, w, 45.05); yo = lambda x_, z_: g*(o[1]+(93.6-n[0]*(x_-o[0])-n[2]*(z_-o[2]))/n[1])
                for h in (1, -1):
                    x0 = x+(7.2 if h > 0 else -19.2); Y_ = lambda z_: min(yo(x0, z_), yo(x0+12, z_)); fk.append(poly3([(x0, g*y, z_) for y, z_ in ((ye(z-70)-130, z-70), (Y_(z-70), z-70), (Y_(z+70), z+70), (ye(z+70)-130, z+70))], (12, 0, 0))); fb += [T(x+22.65, g*(ye(z+q)-d), z+q)*Ry(90) for q in (-38, 38) for d in (32, 96) if h > 0]
        if x not in TOPM: continue
        for p in (True, False):
            g = 1 if p else -1; yc = w0-105; Yd = lambda x_, z_: abs(float(K.p(*side(x_, z_, p), 59.+OFF)[1])); tb.append(T(x, g*yc, 1270.1)); q = side(x, 1432, p); ts.append(at_in(*q, 45.05)*T(0, 0, OFF)); mp.append(pad(at_in(*q, 45.05), 250, 210, OFF-.05, 45.1, *q))
            tr_.append(poly3([(x-90, g*(yc-85), 1330.4), (x+90, g*(yc-85), 1330.4), (x+90, g*Yd(x+90, 1330), 1330.4), (x-90, g*Yd(x-90, 1330), 1330.4)], (0, 0, 12)))
            for q in (-70, 60): Y_ = lambda z_: min(Yd(x+q, z_), Yd(x+q+10, z_)); tr_.append(poly3([(x+q, g*(yc-60), 1342.5), (x+q, g*Y_(1342.5), 1342.5), (x+q, g*Y_(1515), 1515), (x+q, g*(Y_(1515)-25), 1515)], (10, 0, 0)))
    A.put('mount_fork', 'steel_painted', fk, 'fork plates from the outriggers of the main frame to the rubber mounts', 'M20 through the outrigger, welded to the head plate'); A.pla('mount_fork_bolt', 'zinc_flake', kit.bolt(20, 65), fb, 'M20 right through both fork plates and the outrigger between them'); A.pla('mount_fork_washer', 'zinc_flake', kit.washer(20), [l*q for l in fb for q in (T(0, 0, -3.42), T(0, 0, -41.88-3.42))], 'washers of the fork bolts'); A.pla('mount_fork_nut', 'zinc_flake', kit.nut(20), [l*T(0, 0, -45.35)*Rx(180) for l in fb], 'nuts of the fork bolts')
    A.pla('mount_foot', 'rubber', kit.rev([(0, 8.1), (66, 8.1), (58, 30), (66, 52), (14.2, 52), (14.2, 39.8), (0, 39.8)]), tb, 'rubber feet on the outriggers: carry the weight of the cover', 'vulcanised'); A.pla('mount_foot_plate', 'galvanised', _all(kit.plate(210, 160, 8, 10), _one(kit.plate(140, 140, 8, 10).moved(T(0, 0, 52.1))+kit.cyl(14, 14, 40.1))), tb, 'steel plates of the rubber feet, the upper one with a threaded boss', 'four M12 and one M16'); A.pla('mount_foot_bolt', 'zinc_flake', kit.bolt(12, 45), (ft := [l*T(a, b, 8) for l in tb for a in (-85, 85) for b in (-55, 55)]), 'M12 of the feet, through the upper flange of the outrigger'); A.pla('mount_foot_washer', 'zinc_flake', kit.washer(12), [l*T(0, 0, -28.15-2.04) for l in ft], 'washers of the feet'); A.pla('mount_foot_nut', 'zinc_flake', kit.nut(12), [l*T(0, 0, -30.24)*Rx(180) for l in ft], 'nuts under the flange'); A.pla('mount_foot_stud', 'zinc_flake', kit.bolt(16, 35), [l*T(0, 0, 75.15) for l in tb], 'M16 through the bracket into the threaded boss of the foot'); A.pla('mount_foot_lock_washer', 'zinc_flake', kit.washer(16), [l*T(0, 0, 72.36) for l in tb], 'pairs of wedge washers under the M16, drawn as one: the screw cannot shake loose')
    A.put('mount_bracket', 'galvanised', tr_, 'brackets that stand on the rubber feet, with two gussets', 'welded'); A.pla('mount_bracket_plate', 'galvanised', kit.plate(250, 210, 12, 16), ts, 'back plates of the brackets on the inner skin', 'four M16 through the skin')
    A.put('mount_pad', 'glass_laminate', mp, 'packing between the curved inner skin and the flat plates of the mounts', 'laminated on')
    A.pla('mount_plate', 'galvanised', _one(kit.plate(250, 210, 12, 16)-[kit.cyl(9, 40, -9, x, y) for x in (-100, 100) for y in (-80, 80)]), ml, 'plates of the rubber mounts on the inner skin', 'four bolts through the skin'); A.pla('mount_rubber', 'rubber', _all(kit.plate(170, 170, 17, 20).moved(T(0, 0, 12.1)), kit.plate(158, 158, 15, 18).moved(T(0, 0, 33.2)), kit.plate(170, 170, 17, 20).moved(T(0, 0, 52.3))), ml, 'rubber blocks in shear: carry the cover and keep the noise of the generator off it', 'vulcanised to their plates')
    A.pla('mount_interleaf', 'steel_machined', kit.plate(184, 184, 4, 22), [l*T(0, 0, z) for l in ml for z in (29.15, 48.25)], 'steel sheets in the rubber', 'vulcanised'); A.pla('mount_head', 'steel_painted', kit.plate(210, 190, 15, 14), [l*T(0, 0, 69.4) for l in ml], 'head plates, welded to the outriggers of the frame', 'weld')
    A.pla('mount_bolt', 'zinc_flake', kit.bolt(16, 86), [l*T(x, y, 12.1) for l in ml+ts for x in (-100, 100) for y in (-80, 80)], 'M16 through the skin'); A.pla('mount_outer_plate', 'stainless', kit.plate(260, 220, 5, 20), [l*T(0, 0, -45.15-OFF)*Rx(180) for l in ml+ts], 'counter plates outside'); A.pla('mount_outer_nut', 'stainless', kit.dome_nut(16), [l*T(x, y, -50.2-OFF)*Rx(180) for l in ml+ts for x in (-100, 100) for y in (-80, 80)], 'cap nuts outside')
# ------------------------------------------------------------------ intakes, copper bands, cables, letters
def painted(rings, to3, v, near):
    """a letter as a thin sheet on the cover: the piece of shell under it, cut along its outline as seen straight from outside. to3: point of the drawing in space, v: way of looking, near: (nominal x, w) of a point"""
    r = rings[0]; uw = np.array([near(a, b) for a in np.linspace(r[:, 0].min()-15, r[:, 0].max()+15, 4) for b in np.linspace(r[:, 1].min()-15, r[:, 1].max()+15, 4)]); sheet = patch(uw[:, 0].min(), uw[:, 0].max(), uw[:, 1].min(), uw[:, 1].max(), -1.6, -.05)
    ink = poly3([to3(*q) for q in r], v)
    for o in rings[1:]: ink = ink-poly3([to3(*q) for q in o], v)
    return closed((sheet & ink).solids())
def walls(A, R):
    for a, b, c, d, p in INT: x, z = (a+b)/2, (c+d)/2; u, w = side(x, z, bool(p)); n = K.n_(u, w); ax = Vector(1, 0, 0) if not p else Vector(-1, 0, 0); X = Plane(origin=Vector(*K.p(u, w, -6.)), x_dir=ax, z_dir=Vector(0, 1 if p else -1, 0)).location; grille(A, X, b-a, d-c, True)
    # copper bands of the lightning protection
    band, cl = [], []
    def run(X, W):
        for x in (RINGS[3], RINGS[6]):                                                      # over a raised cap the band goes on as a bridge that lies on both ends
            if X[0]+200 < x < X[-1]-200:
                u = x+np.array([-125, -88, -66, -50, 50, 66, 88, 125.]); q, n, s, _ = path(u, np.full(8, W[0])); d = [-7.6, -7.6, -16.2, -16.2, -16.2, -16.2, -7.6, -7.6]; t = BRepOffsetAPI_ThruSections(True, True, 1e-2); [t.AddWire(_poly([q[i]-n[i]*(d[i]+e)+s[i]*a for a, e in ((-20, -4), (20, -4), (20, 0), (-20, 0))])) for i in range(8)]; band.append(_solid(t))
        for X_, W_ in free(X, W, 0, 200, [(x-80, x+80, -9000, 9000, -9000, 99999) for x in (RINGS[3], RINGS[6])] if abs(W[-1]-W[0]) < 1e-3 else ()):
            band.append(strip(X_, W_, rect(-20, 20, -7.5, -3.5))); cl.extend(at(x+(75 if abs(W[-1]-W[0]) < 1e-3 and any(abs(x-v) < 50 for v in (-4650, -3560, 540, 3992)) else 0), w, 0, 90 if abs(W[-1]-W[0]) > 1e-3 else 0) for x, w in along(X_, W_, 500, 140))
    for w in (.345, .655): run(*xline(-4900, 1200, w))
    for w in (.252, .748): run(*xline(-4900, 6700, w, 300))
    for x in (-4650, -3560, 540, 3992):                                                     # the bands down the walls begin at the lower edge of the band along the roof edge
        d = 20.2/K.arc(x, .252); run(*wline(x, .252-d, .02)); run(*wline(x, .748+d, .98)); run(*wline(x, 1.02, 1.2)); run(*wline(x, 1.98, 1.8))
    A.put('lightning_band', 'copper', band, 'copper bands 40 x 4 of the lightning protection, from the rods round the cover to the frame', 'clamps every 500 mm', coat=(.42, .22, .12)); A.pla('lightning_clamp', 'stainless', _one(kit.cube(-14, 14, -42, 42, .1, 12)-kit.cube(-20, 20, -23, 23, -1, 8.6)), cl, 'clamps of the copper bands', 'glued: no hole in the skin')
    # cables on the ribs inside, with clips; lamp brackets
    ca, cp = [], []; clip = _all(_one(kit.cube(-7, 7, -14, 29, 0, 12)-kit.cyl(3.05, 40, -5, 0, 11.05+1.6+8.4)), kit.p_clip(22).moved(T(0, 0, 29)))
    for x in (-4150, -1930, 380, 3480, 6050):
        for X, W in free(*wline(x, .03, .97), 30, 700): ca.append(strip(X, W, oct_(129, 11))); cp += [at_in(x, float(Y[0]), 100.05, 90) for V, Y in stringers() if V[0]+20 < x < V[-1]-20 and W[0]+.002 < Y[0] < W[-1]-.002]
    post = []                                                                              # between the stringers the cable has posts on the skin, at most 700 mm from hold to hold
    for x in (-4150, -1930, 380, 3480, 6050):
        for X, W in free(*wline(x, .03, .97), 30, 700):
            on = sorted(float(Y[0]) for V, Y in stringers() if V[0]+20 < x < V[-1]-20 and W[0]+.002 < Y[0] < W[-1]-.002); e_ = [W[0], *on, W[-1]]
            for a, b in zip(e_[:-1], e_[1:]):
                n = math.ceil((b-a)*K.arc(x, (a+b)/2)/700)
                for j in range(1, n): c_ = K.arc(x, (a+b)/2); w = a+(b-a)*j/n; w = next((v for k in range(0, 200, 10) for g in (1, -1) for v in (w+g*k/c_,) if off_joints(x, v) > 60 and all(abs(v-s_)*c_ > 110 for s_ in on)), w); post.append(at_in(x, w, 100.05, 90))
    A.pla('wall_cable_post', 'galvanised', _all(_one(kit.cube(-7, 7, -14, 29, 0, 12)-kit.cyl(3.05, 40, -5, 0, 11.05+1.6+8.4)+kit.cyl(6, 56, -54.9)), kit.p_clip(22).moved(T(0, 0, 29))), post, 'posts through the insulation that hold the cable between the stringers', 'foot glued to the inner skin')
    A.put('wall_cable', 'cable_black', ca, 'cables in ribbed conduit along the cover: lamps, heaters, sensors', 'clips'); A.pla('wall_cable_clip', 'galvanised', clip, cp, 'cable clips on a block on every stringer')
    relief(A)
    ID = NUMBER; out, top = [], []; xm = -2335; zm = 5850
    for p in (True, False):
        g = -1 if p else 1; y_ = 5000 if p else -7400
        for r in lettering(ID, 2090, 1000): out += painted(r, lambda a, b: (xm+g*a, y_, zm+b), (0, 2400, 0), lambda a, b: side(xm+g*a, zm+b, p))
    for r in lettering(ID, 2926, 1400): top += painted(r, lambda a, b: (-860+a, 2180+b, 8300), (0, 0, 2400), lambda a, b: roof(-860+a, 2180+b))      # the same number for a pilot above: beside the walkway, in front of the raised joint
    A.put('identification_roof', 'adhesive', top, 'number of the turbine on the roof, letters 1.4 m high, readable from a helicopter, invented', 'painted', coat=(.03, .05, .09))
    A.put('identification', 'grp_cover', out, 'number of the turbine on both sides, letters 1 m high, invented', 'painted', coat=(.03, .05, .09))

def hang(p, q, drop, n=6): p, q = Vector(*p), Vector(*q); return [tuple(p+(q-p)*(i/n)-Vector(0, 0, drop*4*(i/n)*(1-i/n))) for i in range(n+1)]
oct_ = lambda d, r: [(r*math.cos(i*math.pi/4), d+r*math.sin(i*math.pi/4)) for i in range(8)]      # round enough for a cable, drawn with strip(): long pipes along splines crash the kernel
def spl(pts, d): return kit.pipe(pts, d, 40*d)
def extras(A, R):
    """safety wire, conduits on the roof, signs, smoke detectors, grab rails, sea lights"""
    wi, en = [], []
    for s in (1, -1):
        P_ = [(x, s*1300) for x in (-3000, -1700, -200, 480)], [(2850, s*1300), (3600, s*1300), (5000, s*1300)]
        for l in P_:
            for (x, y), (u, v) in zip(l[:-1], l[1:]):
                p, q = [tuple((seat(*roof(*o), 160, 160)*T(0, 0, 43)).position) for o in ((x, y), (u, v))]; d = (Vector(*q)-Vector(*p)).normalized(); wi.append(spl(hang(tuple(Vector(*p)+d*76), tuple(Vector(*q)-d*76), 22), 8)); en += [Plane(origin=Vector(*o), x_dir=(0, 1, 0), z_dir=g).location for o, g in ((p, d), (q, d*-1))]
    A.put('safety_wire', 'stainless', wi, 'steel wire between the anchor points to clip on to', 'swaged ends'); A.pla('safety_wire_end', 'stainless', _all(_one(kit.cyl(10, 44, 32)+kit.cube(7.4, 11, -9, 9, 2, 40)+kit.cube(-11, -7.4, -9, 9, 2, 40)-kit.rod((-20, 0, 9), (20, 0, 9), 5.1)), kit.rod((-15, 0, 9), (15, 0, 9), 5)), en, 'fork ends of the safety wire with their pins, the wire is swaged in', 'pin through the ring')
    big = lambda q: max(q.solids(), key=lambda z: z.volume); th = (3800, 1950); F = seat(*roof(*th), 200, 200); C_ = T(*th, zroof(*th)); below = kit.cube(-400, 400, -400, 400, -300, 12.05).moved(F); axis = kit.cyl(24.1, 900, -300).moved(C_)
    A.put('lightning_mast', 'aluminium', [big(kit.tube(24, 19, 3472, -60).moved(C_)-below), kit.rev([(0, 3412.1), (22, 3412.1), (22, 3440), (8, 3452), (8, 4500), (0, 4520)]).moved(C_), kit.plate(200, 200, 12, 14).moved(F), *[big(ext(_face(_poly([(12, -3, 12.1), (90, -3, 12.1), (32, -3, 130), (12, -3, 130)])), (0, 6, 0)).moved(F*Rz(a))-axis) for a in range(0, 360, 90)]], 'third mast: lightning rod for the hoist deck', 'four M12'); A.pla('lightning_mast_bolt', 'stainless', kit.bolt(12, 40), [F*T(0, 0, 12)*l for l in kit.grid(2, 2, 150, 150)], 'bolts of the third mast')
    # conduits from the masts to a gland box
    co, cl, gb = [], [], []
    for x, y in MAST:
        s = 1 if y > 0 else -1; co.append(spl([(x, s*q, zroof(x, s*q)+16) for q in (4865, 4700, 4400, 4100, 3750, 3392)], 26)); cl += [at(*roof(x, s*q), 0, 90) for q in (3560, 3850, 4150, 4450, 4750)]; l = at(*roof(x, s*3230)); gb += [q.moved(l) for q in _all(kit.junction_box(300, 260, 140).moved(T(0, 0, 6.05)), kit.plate(380, 340, 6, 20), gland3(s))]
    A.put('roof_conduit', 'stainless', co, 'conduit from the mast to the entry box', 'clips'); A.pla('roof_conduit_clip', 'stainless', _one(kit.cube(-12, 12, -34, 34, .1, 3)+kit.tube(16, 13.1, 24, -12).moved(Ry(90)).moved(T(0, 0, 16))), cl, 'clips of the conduit', 'two screws'); A.put('roof_cable_box', 'plastic_grey', gb, 'entry box: here the cables pass the roof', 'four screws')
    # signs outside and inside
    sg = [(T(7045.1, 1765, 2700)*Ry(90)*Rz(90), 190, 270), (T(7045.1, 100, 2700)*Ry(90)*Rz(90), 170, 230)]+[(at(*roof(x, s*2600)), 300, 180) for x in (900,) for s in (1, -1)]
    A.put('sign_plate', 'label_yellow', [kit.plate(w, h, 2, 14).moved(l) for l, w, h in sg], 'warning signs at door and hatches', 'four rivets'); A.put('sign_print', 'plastic_black', [q.moved(l*T(0, h*.14, 2)) for l, w, h in sg for q in (kit._one(kit.prism([(-.3*h*.9, -.2*h), (.3*h*.9, -.2*h), (0, .3*h)], .5)-kit.prism([(-.2*h*.9, -.145*h), (.2*h*.9, -.145*h), (0, .19*h)], 3, -1)), kit.cube(-.02*h, .02*h, -.06*h, .1*h, 0, .5), kit.cube(-.02*h, .02*h, -.12*h, -.085*h, 0, .5), kit.cube(-.36*w, .36*w, -.34*h, -.31*h, 0, .5), kit.cube(-.36*w, .2*w, -.4*h, -.37*h, 0, .5))], 'print on the signs', 'ink')
    A.put('type_plate', 'stainless', [q for q in mv(kit.data_plate(200, 140), T(7045.1, 1760, 2300)*Ry(90)*Rz(90))], 'type plate beside the service door', 'rivets')
    # smoke detection: red pipes under the crown with small caps, grab rails on the ribs, first-aid sign
    sp, cp, caps = [], [], []
    for w in (.36, .5, .64, .828, .172):
        for X, W in free(*xline(-4900, 6500, w, 700), 40, 800):
            sp.append(strip(X, W, oct_(198, 12.5))); cp += [at_in(x, float(np.interp(x, X, W)), 175., 0) for x in RX if X[0]+60 < x < X[-1]-60]; caps += [at_in(x if (d := min(RX, key=lambda r: abs(r-x))-x)**2 > 625 else x+d-40, w_, 198.) for x, w_ in along(X, W, 1400, 500)]
    A.put('smoke_pipe', 'plastic_red', sp, 'pipes of the smoke detection: draw air from the whole roof', 'clips on the ribs'); A.pla('smoke_pipe_clip', 'galvanised', _all(kit.tube(15.5, 12.6, 20, -10).moved(Ry(90)).moved(T(0, 0, 23)), kit.cube(-10, 10, -30, 30, 0, 8)), cp, 'clips of the smoke pipes'); A.pla('smoke_pipe_cap', 'plastic_black', kit.rev([(12.55, -9), (15, -9), (15, 9), (12.55, 9)]).moved(Ry(90)), caps, 'suction points of the smoke pipe', 'pushed on')
    gr = [seat_in(x, side(x, z, p)[1], 400, 40, 175., 90) for x in (-1760, 220, 3330) for z in (2700, 6420) for p in (True, False) if not blocked(K.p(x, side(x, z, p)[1]))]; A.pla('grab_handle', 'steel_yellow', kit.handle(400), gr, 'grab handles on the ribs')
    # cable tails and lamp brackets on the starboard wall, tags
    tg = [at_in(x, side(x, z, False)[1], 175., float(R.uniform(-4, 4))+90) for x in (-1760, -520, 220, 3330) for z in (5700, 4300) if not blocked(K.p(x, side(x, z, False)[1]))]; A.pla('tag', 'label', kit.label(90, 40), tg, 'tags of the cables', 'glued')
def gland3(s): return _all(*[kit.gland(20).moved(T(-60+60*i, s*130, 70)*Rx(-90*s)) for i in range(3)])
# the rain gutters are open where bands of the lightning protection and a raised joint pass
def fine(A, R):
    """ventilators, radome, rope points, doublers, gutters, insulation of the rear wall, small lamps"""
    V = vent_at(); dome = [(262*math.cos(t), 180+88*math.sin(t)) for t in (0, .3, .6, .9, 1.2, 1.45)]
    A.pla('roof_vent_base', 'aluminium', _all(_one(kit.plate(560, 560, 6, 30)-kit.cyl(166, 99, -9)), kit.tube(171, 166, 170, 6), *[kit.cube(171, 249, -3, 3, 100, 186).moved(Rz(a)) for a in range(0, 360, 60)]), V, 'necks of the roof ventilators', 'eight screws'); A.pla('roof_vent_cap', 'grp_cover', kit.rev([(0, 262)]+[(r-6, z-6) for r, z in dome[::-1]]+[(256, 166), (262, 166)]+dome+[(0, 268)]), V, 'caps: air out, rain not in', 'on six struts'); A.pla('roof_vent_mesh', 'stainless', _all(*[Solid.make_torus(205, 2, Plane(origin=(0, 0, z))) for z in range(112, 176, 12)]), V, 'wires against birds', 'spot-welded'); A.pla('roof_vent_screw', 'stainless', kit.bolt(8, 30), [l*T(a*250, b*250, 6) for l in V for a in (-1, 0, 1) for b in (-1, 0, 1) if (a, b) != (0, 0)], 'screws of the ventilators')
    A.pla('roof_vent_duct', 'aluminium', _one(kit.tube(165.9, 162.9, 265, -170)-kit.rod((-200, 0, -92), (200, 0, -92), 7.2)+(kit.cube(166, 172, -45, 45, -140, -56)-kit.rod((100, 0, -92), (200, 0, -92), 7.2))+kit.cube(163.5, 167, -45, 45, -140, -56)-kit.rod((100, 0, -92), (200, 0, -92), 7.2)-kit.cyl(162.9, 400, -200)), V, 'ducts of the ventilators through the shell', 'welded into the neck')
    A.pla('roof_vent_flap', 'galvanised', _one((kit.cyl(161.5, 3, -1.5)+kit.rod((-165, 0, 0), (200, 0, 0), 7)).moved(T(0, 0, -92)*Rx(78))), V, 'fire flap in each ventilator: open while the fans run, shut by a spring when fire is found or the power fails', 'shaft in the duct')
    A.pla('roof_vent_motor', 'plastic_grey', _all(_one(kit.cube(172.1, 262, -38, 38, -132, -58)-kit.rod((100, 0, -92), (200.2, 0, -92), 7.1)), kit.cube(262.1, 280, -14, 14, -108, -80)), V, 'motor with spring and position switch of the fire flap', 'two screws on the duct', fill=.45)
    r = at(*roof(3400, -2250)); A.put('radome', 'gfk_radome', mv(kit.rev([(0, 417.1), (190, 417.1), (240, 457), (250, 520)]+[(250*math.cos(t), 700+250*math.sin(t)) for t in (0, .25, .5, .75, 1, 1.25, 1.45)]+[(0, 950), (0, 945)]+[(245*math.cos(t), 700+245*math.sin(t)) for t in (1.45, 1.25, 1, .75, .5, .25, 0)]+[(245, 521), (235.5, 460), (188, 422), (0, 422)]), r), 'radome of the satellite link', 'four bolts'); A.put('radome_post', 'galvanised', mv(_all(kit.plate(260, 260, 12, 16), kit.tube(57, 52, 390, 12), kit.cyl(150, 14, 403), *[poly3([(57, -3, 12), (120, -3, 12), (57, -3, 160)], (0, 6, 0)).moved(Rz(a)) for a in range(0, 360, 90)]), r), 'post of the radome', 'four M12'); A.pla('radome_bolt', 'stainless', kit.bolt(12, 40), [r*T(0, 0, 12)*l for l in kit.grid(2, 2, 205, 205)], 'bolts of the post')
    rp = [at(*side(x, z+(110 if (x, z, p) == (-150, 7350, False) else 0), p)) for x in (-2350, -150, 1750, 3330) for z in (7350, 4950, 1900) for p in (True, False) if not blocked(K.p(*side(x, z, p)))]; A.pla('rope_point_plate', 'stainless', kit.plate(130, 130, 8, 14), rp, 'rope access points on the sides', 'backing plate inside'); A.pla('rope_point_eye', 'stainless', kit.eyebolt(16).moved(T(0, 0, 8)), rp, 'ring for rope access', 'M16 through the skin'); A.pla('rope_point_bolt', 'stainless', kit.bolt(10, 40), [l*T(0, 0, 8)*k for l in rp for k in kit.grid(2, 2, 96, 96)], 'bolts of the rope points')
    lf = [at(u, w, 0, 90)*T(0, 0, sag(at(u, w, 0, 90), 440, 380, 0., u, w)+5) for u, w in lift_uw()]; A.pla('lifting_sign', 'label_yellow', kit.label(200, 50), [l*T(0, -161, .05) for l in lf], 'load plates of the lifting points', 'glued'); A.pla('lifting_sign_print', 'plastic_black', _all(*[kit.cube(-80, x, y, y+8, .61, .9) for x, y in ((70, 8), (40, -5), (75, -18))]), [l*T(0, -161, .05) for l in lf], 'print on them', 'ink')
    gt, gs = [], []
    for w, k in ((.238, 1), (.762, -1)):
        for X, W in [v for a, b in ((-4850, -4700), (-4600, -3610), (-3510, 490), (790, 3550), (3650, 5590)) for v in free(*xline(a, b, w), 60, 100)]: prof = [(-28*k, -.1), (-28*k, -5), (22*k, -5), (22*k, -52), (28*k, -52), (28*k, -.1)]; gt.append(strip(X, W, prof)); gs += [at(x, w_, -5) for x, w_ in along(X, W, 400, 80)]
    A.put('rain_gutter', 'aluminium', gt, 'gutters along the roof edge: keep streaks off the walls', 'screws and sealant', coat=(.74, .75, .74)); A.pla('rain_gutter_screw', 'stainless', kit.bolt(6, 20, 'button'), gs, 'screws of the gutters')
    U = P.cover_half(True, 0, 65)[-1][:33, 1:]; lim = lambda y, z: abs(y) < float(np.interp(abs(z-U[0, 1]), U[:, 1]-U[0, 1], U[:, 0]))-60; ys, zs = [-5700, -3650, -1850, 0, 1850, 3650, 5700], [300, 1290, 3520, 5640, 7210, 8700]; mt, pn = [], []
    for y0, y1 in zip(ys[:-1], ys[1:]):
        for z0, z1, n in ((1420, 2360, 1), (2440, 3420, 1), (3620, 4540, 1), (4620, 5540, 1), (7310, 7900, 1), (380, 1190, 1)):
            a, b = max(y0, -5250)+45, min(y1, 5250)-45
            if not all(lim(y, z) for y in (a, b) for z in (z0, z1)) or (y0 == 0 and 1290 < z0 < 3500): continue
            mt.append(_one(kit.cube(6967, 6999.9, a, b, z0, z1)-[kit.cube(6900, 7100, q-65, q+65, 7495, 7625) for q in (3950, -3950)])); pn += [T(6967, y_, z_)*Ry(-90) for y_, z_ in [(a+(b-a)*(i+.5)/4, z0+(z1-z0)*(j+.5)/2) for i in range(4) for j in range(2)] if abs(abs(y_)-3950) > 90 or abs(z_-7560) > 90]
    A.put('rear_insulation_mat', 'insulation', mt, 'sound insulation on the rear wall', 'glued, weld pins'); A.pla('rear_insulation_pin', 'zinc_flake', _all(kit.rev([(0, 0), (19, 0), (17, 2.2), (6, 3), (0, 3)]), kit.cyl(1.5, 12, 3)), pn, 'pins that hold the mats of the rear wall', 'glued')
    bl = [at(*roof(x, s*3100)) for x in (1200, 2700) for s in (1, -1)]; A.pla('hatch_lamp', 'aluminium', _all(kit.plate(150, 100, 45, 20), *[kit.pipe([(x, -52, 30), (x, -52, 112), (x, 52, 112), (x, 52, 30)], 6, 30) for x in (-35, 35)]), bl, 'lamps at the roof hatches', 'two screws'); A.pla('hatch_lamp_lens', 'led', kit.rev([(0, 45.1), (42, 45.1), (42, 80), (30, 98), (0, 104)]), bl, 'lenses of the hatch lamps', 'screwed')
