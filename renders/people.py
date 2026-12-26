"""Service technicians for scale, 1.80 m tall. Modelled in code, no outside assets, nobody in particular.

    import people
    root = people.technician(collection, pose='stand', suit='orange')
    root.location = (x, y, z of the floor); root.rotation_euler.z = heading

Metres, z=0 at the soles, facing +x, left hand +y.
Poses: 'stand' (weight on the right leg, left hand on a rail), 'lean' (left hand on a machine), 'crouch' (kneeling, torch
in the right hand), 'look_up'. Suits: 'orange' (reflective bands), 'blue', 'yellow'.
root['hand_l'], root['hand_r']: where the palms are, so that a rail or a machine can be put under them.
The person is not part of the machine: he or she is there for scale only.
"""
import bpy, hashlib, math, os, pickle, tempfile
import numpy as np
import pyopenvdb as vdb
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree

PI = math.pi


def V(*a):
    return np.array(a, float)


def unit(a):
    return a / (np.linalg.norm(a) + 1e-12)


def rot(yaw=0, pitch=0, roll=0):
    """degrees; pitch>0 leans forward (towards +x), roll>0 leans to the right, yaw>0 turns left"""
    y, p, r = (math.radians(v) for v in (yaw, pitch, roll))
    return np.array(Matrix.Rotation(y, 3, 'Z') @ Matrix.Rotation(p, 3, 'Y') @ Matrix.Rotation(r, 3, 'X'))


# ------------------------------------------------------------------ poses
POSES = dict(
    stand=dict(P=V(0, -.045, .942), pelvis=(4, 3, 4), waist=(1, 3, 0), chest=(-4, 5, -4), head=(24, 16, -3),
               ankle=(V(.13, .17, .10), V(-.02, -.10, .10)), foot=((24, 0), (-8, 0)), knee=(V(1, .35, 0), V(1, -.08, 0)),
               wrist=(V(.30, .36, 1.105), V(.04, -.375, .875)), elbow=(V(-.6, .75, -.4), V(-1, -.35, 0)),
               hand=(V(.75, -.1, -.35), V(.12, .10, -1)), palm=(V(0, 0, -1), V(.1, 1, 0)), curl=(1.15, .55), torch=0),
    lean=dict(P=V(-.13, 0, .915), pelvis=(0, 17, 0), waist=(3, 26, 0), chest=(8, 36, 3), head=(10, 38, 0),
              ankle=(V(.17, .12, .10), V(-.30, -.12, .115)), foot=((12, 0), (-14, 10)), knee=(V(1, .12, 0), V(1, -.1, 0)),
              wrist=(V(.60, .24, 1.13), V(.40, -.22, .86)), elbow=(V(-.3, 1, -.5), V(-.5, -1, .1)),
              hand=(V(.9, 0, .35), V(.75, .1, -.6)), palm=(V(.45, 0, -1), V(-.1, 1, 0)), curl=(.25, 1.0), torch=0),
    crouch=dict(P=V(-.09, -.01, .505), pelvis=(0, 10, 0), waist=(-2, 20, 0), chest=(-5, 30, 0), head=(-6, 30, 0),
                ankle=(V(.31, .15, .10), V(-.44, -.14, .115)), foot=((8, 0), (-6, 62)), knee=(V(.8, .25, 1), V(1, -.1, -1)),
                wrist=(V(.47, .17, .60), V(.45, -.17, .74)), elbow=(V(-.5, 1, -.2), V(-.5, -.8, -.7)),
                hand=(V(.7, -.25, -.6), V(.95, .1, .02)), palm=(V(-.5, 0, -1), V(0, 1, .1)), curl=(.5, 1.35), torch=1),
    look_up=dict(P=V(.015, 0, .945), pelvis=(0, -5, 0), waist=(-2, -9, 0), chest=(-6, -13, 0), head=(-8, -42, 0),
                 ankle=(V(.05, .16, .10), V(-.04, -.15, .10)), foot=((16, 0), (-20, 0)), knee=(V(1, .2, 0), V(1, -.25, 0)),
                 wrist=(V(.05, .235, 1.00), V(.16, -.20, 1.60)), elbow=(V(-.55, 1, 0), V(.45, -1, -.3)),
                 hand=(V(.55, -.55, -.5), V(-.1, .55, .75)), palm=(V(-.3, -1, 0), V(-.9, .1, -.2)), curl=(.7, .45), torch=0),
)

UPPER_ARM, FOREARM, THIGH, SHANK = .305, .262, .432, .428


def two_bone(a, b, l1, l2, pole):
    d = b - a
    L = np.linalg.norm(d)
    if L > (l1 + l2) * .998:
        b = a + d / L * (l1 + l2) * .998
        d, L = b - a, (l1 + l2) * .998
    d = d / L
    x = (L * L + l1 * l1 - l2 * l2) / (2 * L)
    h = math.sqrt(max(l1 * l1 - x * x, 0))
    p = unit(pole - d * pole.dot(d))
    return a + d * x + p * h, b


def skeleton(q):
    J = {}
    Rp, Rw, Rc, Rh = rot(*q['pelvis']), rot(*q['waist']), rot(*q['chest']), rot(*q['head'])
    P = q['P']
    J.update(Rp=Rp, Rc=Rc, Rh=Rh, P=P)
    J['crotch'] = P + Rp @ V(0, 0, -.06)
    J['waist'] = P + Rp @ V(0, 0, .14)
    J['chest'] = J['waist'] + Rw @ V(0, 0, .185)
    J['neck'] = J['chest'] + Rc @ V(-.015, 0, .215)
    J['skull'] = J['neck'] + unit(Rc @ V(.12, 0, 1) + Rh @ V(.12, 0, 1)) * .042 + Rh @ V(.026, 0, .092)
    for i, (s, sg) in enumerate((('l', 1), ('r', -1))):
        J['sh' + s] = J['chest'] + Rc @ V(-.012, sg * .180, .168)
        J['hip' + s] = P + Rp @ V(0, sg * .092, -.01)
        J['el' + s], J['wr' + s] = two_bone(J['sh' + s], q['wrist'][i], UPPER_ARM, FOREARM, unit(q['elbow'][i]))
        J['kn' + s], J['an' + s] = two_bone(J['hip' + s], q['ankle'][i], THIGH, SHANK, unit(q['knee'][i]))
    return J


# ------------------------------------------------------------------ body as a distance field of tapered limbs
class Limb:
    """prof rows: (s along the bone 0..1, half size to the front, half size to the side, shift to the front)"""

    def __init__(self, name, a, b, front, prof, cap=.8, k=.03):
        self.name, self.a, self.b, self.k, self.cap = name, a, b, k, cap
        self.L = np.linalg.norm(b - a)
        self.w = unit(b - a)
        self.u = unit(front - self.w * front.dot(self.w))
        self.v = np.cross(self.w, self.u)
        pr = np.array(prof, float)
        s = np.linspace(0, 1, 41)
        self.s = s
        # smooth interpolation: piecewise linear, then blurred
        c = [np.interp(s, pr[:, 0], pr[:, j]) for j in (1, 2, 3)]
        ker = np.array([1, 2, 3, 2, 1]) / 9
        self.c = [np.convolve(np.pad(x, 2, mode='edge'), ker, 'valid') for x in c]
        self.R = max(pr[:, 1].max() + abs(pr[:, 3]).max(), pr[:, 2].max())

    def eval(self, p):
        q = p - self.a
        t = q @ self.w
        s = np.clip(t / self.L, 0, 1)
        ru, rv, ou = (np.interp(s, self.s, c) for c in self.c)
        x, y = q @ self.u - ou, q @ self.v
        e = np.where(t < 0, t, np.where(t > self.L, t - self.L, 0)) / (self.cap * np.minimum(ru, rv))
        rho = np.sqrt((x / ru) ** 2 + (y / rv) ** 2 + e * e) + 1e-6
        r = np.sqrt(x * x + y * y + (e * self.cap * np.minimum(ru, rv)) ** 2)
        d = np.where(rho > .3, r * (1 - 1 / rho), -np.minimum(ru, rv) * .7)
        return d, t, x, y


def smin(a, b, k):
    h = np.clip(.5 + .5 * (b - a) / k, 0, 1)
    return b * (1 - h) + a * h - k * h * (1 - h)


def surface(limbs, h, field=False):
    lo = np.min([np.minimum(l.a, l.b) - l.R - .05 for l in limbs], 0)
    hi = np.max([np.maximum(l.a, l.b) + l.R + .05 for l in limbs], 0)
    n = np.ceil((hi - lo) / h).astype(int) + 1
    F = np.full(n, .5, np.float32)
    for l in limbs:
        m = l.R + .045
        i0 = np.clip(((np.minimum(l.a, l.b) - m - lo) / h).astype(int), 0, n)
        i1 = np.clip(((np.maximum(l.a, l.b) + m - lo) / h).astype(int) + 2, 0, n)
        g = np.stack(np.meshgrid(*[lo[i] + np.arange(i0[i], i1[i]) * h for i in range(3)], indexing='ij'), -1)
        sl = tuple(slice(i0[i], i1[i]) for i in range(3))
        d = l.eval(g.reshape(-1, 3))[0].reshape(g.shape[:3])
        F[sl] = smin(F[sl], d, l.k)
    G = vdb.FloatGrid(.5)
    G.copyFromArray(F)
    pts, quads = G.convertToQuads(isovalue=0.0)
    pts = pts * h + lo
    f = np.asarray(quads, int)
    a, b, c, d = (pts[f[:, i]] for i in range(4))
    if np.einsum('ij,ij->i', np.cross(c - a, d - b), (a + b + c + d) / 4 - pts.mean(0)).sum() < 0:
        f = f[:, ::-1]
    return (pts, f, (F, lo, h)) if field else (pts, f)


def normals(p, f):
    a, b, c, d = (p[f[:, i]] for i in range(4))
    n = np.cross(c - a, d - b)
    N = np.stack([np.bincount(f.ravel(), np.repeat(n[:, i], 4), len(p)) for i in range(3)], -1)
    return N / (np.linalg.norm(N, axis=1, keepdims=True) + 1e-12)


def relax(p, f, n=2, lam=.5):
    e = np.concatenate([f[:, [0, 1]], f[:, [1, 2]], f[:, [2, 3]], f[:, [3, 0]]])
    cnt = np.bincount(e.ravel(), minlength=len(p))[:, None]
    for _ in range(n):
        q = np.stack([np.bincount(e[:, 0], p[e[:, 1], i], len(p)) + np.bincount(e[:, 1], p[e[:, 0], i], len(p)) for i in range(3)], -1)
        p = p + lam * (q / np.maximum(cnt, 1) - p)
    return p


def vnoise(p, seed=0):
    """smooth value noise in -1..1"""
    i = np.floor(p).astype(np.int64)
    f = p - i
    f = f * f * (3 - 2 * f)
    out = 0
    for c in range(8):
        o = np.array([c & 1, c >> 1 & 1, c >> 2 & 1])
        q = i + o
        h = (q[:, 0] * 73856093 ^ q[:, 1] * 19349663 ^ q[:, 2] * 83492791 ^ seed * 2654435761) & 0xffffffff
        h = ((h ^ (h >> 13)) * 1274126177) & 0xffffffff
        h = ((h ^ (h >> 16)) & 0xffff) / 32767.5 - 1
        w = np.prod(np.where(o, f, 1 - f), 1)
        out = out + w * h
    return out


# ------------------------------------------------------------------ parts
def suit_limbs(J):
    fr, fc = J['Rp'] @ V(1, 0, 0), J['Rc'] @ V(1, 0, 0)
    mid = unit(fr + fc)
    L = [
        Limb('pelvis', J['crotch'], J['waist'], fr, [(0, .118, .150, -.012), (.35, .128, .172, -.012), (.7, .118, .165, -.004), (1, .112, .156, .004)], .75, .045),
        Limb('belly', J['waist'], J['chest'], mid, [(0, .112, .156, .004), (.5, .118, .154, .006), (1, .126, .160, .004)], .5, .05),
        Limb('chest', J['chest'], J['neck'], fc, [(0, .126, .160, .004), (.35, .128, .164, .0), (.62, .112, .166, -.008), (.82, .088, .130, -.012), (1, .070, .078, -.006)], .35, .045),
        Limb('collar', J['neck'] - J['Rc'] @ V(0, 0, .03), J['neck'] + J['Rc'] @ V(.012, 0, .038), fc, [(0, .080, .082, 0), (1, .072, .072, 0)], .2, .02),
    ]
    for s, sg in (('l', 1), ('r', -1)):
        sh, el, wr = J['sh' + s], J['el' + s], J['wr' + s]
        bend = unit((sh + wr) / 2 - el + 1e-4 * fc)
        L.append(Limb('yoke' + s, J['chest'] + J['Rc'] @ V(-.012, sg * .06, .168), sh, fc, [(0, .082, .066, 0), (1, .070, .062, 0)], .8, .05))
        L.append(Limb('uarm' + s, sh, el, bend, [(0, .069, .068, 0), (.4, .064, .062, 0), (.8, .058, .056, 0), (1, .056, .055, 0)], .8, .020))
        L.append(Limb('farm' + s, el, wr + unit(el - wr) * .02, bend, [(0, .056, .055, 0), (.3, .057, .054, 0), (.8, .046, .045, 0), (1, .044, .044, 0)], .35, .025))
        hp, kn, an = J['hip' + s], J['kn' + s], J['an' + s]
        kb = unit(kn - (hp + an) / 2 + .03 * fr)
        L.append(Limb('thigh' + s, hp, kn, kb, [(0, .104, .092, -.012), (.3, .100, .092, -.006), (.7, .084, .080, 0), (1, .076, .074, 0)], .8, .04))
        L.append(Limb('shank' + s, kn, an + unit(kn - an) * .015, kb, [(0, .076, .074, 0), (.3, .078, .074, -.014), (.65, .072, .070, -.010), (.92, .074, .072, -.002), (1, .072, .070, 0)], .3, .025))
    return L


def drape(p, f, field, rest, slack, pin, inside, steps=130, grav=1.3e-4):
    """The suit as real cloth: more material than the body needs (slack per edge end, along and round the limb), held at
    straps, belt and cuffs, pulled down by its weight, kept off the body. It buckles into its own folds."""
    F, lo, h = field
    G = np.stack(np.gradient(F, h), -1).astype('f')
    n = len(p)
    p = p.astype('f')

    def sample(A, x):
        q = np.clip((x - lo) / h, 0, np.array(F.shape) - 1.001)
        i = q.astype(int)
        t = q - i
        out = 0
        for c in range(8):
            o = (c & 1, c >> 1 & 1, c >> 2 & 1)
            w = np.prod(np.where(o, t, 1 - t), 1)
            a = A[i[:, 0] + o[0], i[:, 1] + o[1], i[:, 2] + o[2]]
            out = out + (w * a if a.ndim == 1 else w[:, None] * a)
        return out
    he = np.concatenate([f[:, [0, 1, 3, 2]], f[:, [1, 2, 0, 3]], f[:, [2, 3, 1, 0]], f[:, [3, 0, 2, 1]]])   # edge a b, across a b
    key = np.minimum(he[:, 0], he[:, 1]) * n + np.maximum(he[:, 0], he[:, 1])
    o = np.argsort(key, kind='stable')
    k2, h2 = key[o], he[o]
    m = np.nonzero(k2[1:] == k2[:-1])[0]
    u, v = h2[m], h2[m + 1]
    edge = u[:, :2]
    swap = u[:, 0] != v[:, 0]
    bend = np.concatenate([np.stack([u[:, 2], np.where(swap, v[:, 3], v[:, 2])], 1), np.stack([u[:, 3], np.where(swap, v[:, 2], v[:, 3])], 1)])
    diag = np.concatenate([f[:, [0, 2]], f[:, [1, 3]]])
    C = np.concatenate([edge, diag, bend])
    K = np.concatenate([np.full(len(edge), 1.0), np.full(len(diag), .35), np.full(len(bend), .10)])
    d = rest[C[:, 1]] - rest[C[:, 0]]
    L = np.linalg.norm(d, axis=1)
    ax, sl, sr = slack                                                   # limb axis, slack along, slack round, per vertex
    al = ((d / L[:, None]) * (ax[C[:, 0]] + ax[C[:, 1]]) / 2).sum(1) ** 2
    L = L * (1 + al * (sl[C[:, 0]] + sl[C[:, 1]]) / 2 + (1 - al) * (sr[C[:, 0]] + sr[C[:, 1]]) / 2)
    L[len(edge) + len(diag):] *= .985
    L, K = L.astype('f'), K.astype('f')
    cnt = np.bincount(C[:, 0], K, n) + np.bincount(C[:, 1], K, n)
    mob = (1 - pin)[:, None]
    x, old = p.copy(), p.copy()
    mob = mob.astype('f')
    cnt = cnt.astype('f')
    lo = lo.astype('f')
    c0, c1 = C[:, 0].copy(), C[:, 1].copy()
    for it in range(steps):
        vel = (x - old) * .80
        old = x.copy()
        x = x + (vel + V(0, 0, -grav)) * mob
        for _ in range(2):
            d = x[c1] - x[c0]
            q = np.sqrt((d * d).sum(1))
            c = (d * ((q - L) / q * .5 * K)[:, None])
            x = x + np.stack([np.bincount(c0, c[:, i], n) - np.bincount(c1, c[:, i], n) for i in range(3)], -1).astype('f') / cnt[:, None] * 1.6 * mob
        sd = sample(F, x)
        i = np.clip(((x - lo) / h + .5).astype(int), 0, np.array(F.shape) - 1)
        g = G[i[:, 0], i[:, 1], i[:, 2]]
        x = x + g * (np.maximum(-inside - sd, 0) - .25 * np.maximum(sd - .024, 0))[:, None] * mob
    return x


def ridge(ph, sharp=1.6):
    return (.5 + .5 * np.cos(ph)) ** sharp


def cloth(J, limbs, p, n, seed):
    """folds that follow the limbs: bunched inside a bent joint, stacked over boots and cuffs, long pulls elsewhere"""
    ev = {l.name: l.eval(p) for l in limbs}
    names = list(ev)
    D = np.stack([ev[k][0] for k in names], 1)
    W = np.exp(-np.clip(D - D.min(1, keepdims=True), 0, .2) / .016)
    W /= W.sum(1, keepdims=True)
    n1, n2, n3 = vnoise(p * 7, seed), vnoise(p * 13, seed + 1), vnoise(p * 26, seed + 2)
    H = np.zeros(len(p))
    AX, SL, SR, IN = np.zeros((len(p), 3)), np.zeros(len(p)), np.zeros(len(p)), np.zeros(len(p))
    B = np.full(len(p), 1.0)                                             # distance to the nearest reflective band
    own = np.argmax(W, 1)
    for i, l in enumerate(limbs):
        d, t, x, y = ev[l.name]
        th = np.arctan2(y, x)
        nm = l.name
        h = np.zeros(len(p))
        along, around, inside = np.full(len(p), .07), np.full(len(p), .045), .014
        side = nm[-1]
        if nm[:4] in ('uarm', 'farm', 'thig', 'shan'):
            arm = nm[:4] in ('uarm', 'farm')
            a, b, c = ((J['sh' + side], J['el' + side], J['wr' + side]) if arm else (J['hip' + side], J['kn' + side], J['an' + side]))
            ang = math.acos(np.clip(unit(b - a).dot(unit(c - b)), -1, 1))
            up = nm[:4] in ('uarm', 'thig')
            tj = t - l.L if up else t
            inn = .5 + .5 * np.cos(th) if arm else .5 - .5 * np.cos(th)
            lam = .042 if arm else .056
            amp = (.0045 + .012 * min(ang, 1.6)) * (1.0 if arm else 1.25)
            fan = tj * (1 + .9 * (1 - inn))
            along = .055 + .30 * min(ang, 1.5) / 1.5 * inn * np.exp(-(tj / (.065 if arm else .085)) ** 2)
            along = along + (.02 if arm else .045)
            around = np.full(len(p), .06 if arm else .085)
            inside = .012 if arm else .018
            ph = 2 * PI * (fan / lam) + 2.6 * n1 + 1.3 * n2 + 1.1 * np.sin(th)
            h += amp * ridge(ph) * np.exp(-(tj / (.075 if arm else .10)) ** 2) * (.25 + .75 * inn ** 1.2)
            # long diagonal pulls
            tw = 1 if (side == 'l') == up else -1
            ph = 2 * PI * t / (.15 if arm else .20) + tw * 2 * th + 3.2 * n1
            h += (.0050 if arm else .0065) * ridge(ph, 2.2) * (.6 + .6 * n2)
            if not up:                                                   # stacked cloth above the cuff or boot
                e = l.L - t
                along = along + (.10 if arm else .26) * np.exp(-((e - .03) / (.05 if arm else .09)) ** 2)
                ph = 2 * PI * e / (.034 if arm else .047) + 1.5 * np.sin(th + n1 * 2) + 2.2 * n1
                h += (.006 if arm else .013) * ridge(ph) * np.exp(-((e - .02) / (.05 if arm else .085)) ** 2) * (.7 + .5 * n2)
            if nm[:4] == 'thig':                                          # pulls from the crotch
                ph = 2 * PI * (t - .5 * np.abs(x)) / .06 + 2.5 * n1
                h += .008 * ridge(ph) * np.exp(-(t / .12) ** 2)
            for c0 in {'uarm': (.19,), 'farm': (.15,), 'thig': (), 'shan': (.13, .23)}[nm[:4]]:
                B = np.where(own == i, np.minimum(B, np.abs(t - c0) - .026), B)
        else:
            z = (p - J['waist']) @ J['Rc'][:, 2]
            lat = (p - J['waist']) @ J['Rc'][:, 1]
            bk = (p - J['waist']) @ J['Rc'][:, 0]
            back = np.clip(.5 - bk * 6, 0, 1)
            along = .05 + .14 * np.exp(-((z - .05) / .07) ** 2) + .12 * np.exp(-((z + .15) / .07) ** 2)
            # blousing over the belt, diagonals across the back
            ph = 2 * PI * (z + .25 * np.abs(lat)) / .062 + 2.8 * n1 + n2
            h += .011 * ridge(ph) * np.exp(-((z - .035) / .06) ** 2)
            ph = 2 * PI * (z - .75 * np.abs(lat)) / .105 + 2.6 * n1
            h += .007 * ridge(ph, 2) * (.45 + .55 * back) * np.exp(-((z - .20) / .13) ** 2)
            ph = 2 * PI * (z + .9 * np.abs(lat)) / .07 + 2.4 * n1
            h += .008 * ridge(ph) * np.exp(-((z + .17) / .07) ** 2)
            B = np.where(own == i, np.minimum(B, np.abs(z - .175 + .02 * back) - .027), B)
        H += W[:, i] * h
        AX += W[:, i, None] * (l.w if l.w[2] < 0 else -l.w)
        SL += W[:, i] * along
        SR += W[:, i] * around
        IN += W[:, i] * (inside if nm[:4] != 'shan' else np.where(l.L - t < .14, .009, inside))
    H += .0016 * n3 + .003 * n2
    AX /= np.linalg.norm(AX, axis=1, keepdims=True) + 1e-9
    return H, np.minimum(B, .022), (AX, SL, SR), IN


# ------------------------------------------------------------------ meshes
def mesh(coll, root, name, p, f, mats, attrs=None, idx=None, smooth=True):
    me = bpy.data.meshes.new(name)
    me.from_pydata(np.asarray(p).tolist(), [], [tuple(int(i) for i in q) for q in f])
    if smooth:
        me.polygons.foreach_set('use_smooth', [True] * len(me.polygons))
    for k, a in (attrs or {}).items():
        me.attributes.new(k, 'FLOAT', 'POINT').data.foreach_set('value', np.asarray(a, 'f'))
    for m in mats:
        me.materials.append(m)
    if idx is not None:
        me.polygons.foreach_set('material_index', idx)
    ob = bpy.data.objects.new(name, me)
    coll.objects.link(ob)
    ob.parent = root
    return ob


class Parts:
    """hard and strap parts, collected per material"""

    def __init__(self):
        self.d = {}

    def add(self, mat, v, f):
        P, F = self.d.setdefault(mat, ([], []))
        n = len(P)
        P.extend(np.asarray(v, float).tolist())
        F.extend(tuple(int(i) + n for i in q) for q in f)

    def ball(self, mat, c, R, r, e=2.0, nu=20, nv=12, lo=-90, hi=90):
        """(super)ellipsoid; e>2 gets boxier"""
        c, r = np.asarray(c), np.asarray(r)
        pw = lambda x: np.sign(x) * np.abs(x) ** (2 / e)
        P = []
        for j in range(nv + 1):
            b = math.radians(lo + (hi - lo) * j / nv)
            for i in range(nu):
                a = 2 * PI * i / nu
                P.append(c + R @ (r * V(pw(math.cos(b)) * pw(math.cos(a)), pw(math.cos(b)) * pw(math.sin(a)), pw(math.sin(b)))))
        F = [(j * nu + i, j * nu + (i + 1) % nu, (j + 1) * nu + (i + 1) % nu, (j + 1) * nu + i) for j in range(nv) for i in range(nu)]
        self.add(mat, P, F + [tuple(range(nu))[::-1], tuple(nv * nu + i for i in range(nu))])

    def ribbon(self, mat, pts, nrm, w=.044, t=.0035, closed=False):
        """webbing with rounded edges along pts, nrm points away from the body"""
        pts, nrm = np.asarray(pts), np.asarray(nrm)
        m = len(pts)
        cs = [(-.5, 0), (-.5, .6), (-.40, 1), (.40, 1), (.5, .6), (.5, 0)]
        P = []
        for i in range(m):
            tg = unit(pts[(i + 1) % m] - pts[i - 1]) if closed else unit(pts[min(i + 1, m - 1)] - pts[max(i - 1, 0)])
            s = unit(np.cross(nrm[i], tg))
            for a, b in cs:
                P.append(pts[i] + s * a * w + nrm[i] * b * t)
        k = len(cs)
        F = [(i * k + j, i * k + (j + 1) % k, ((i + 1) % m) * k + (j + 1) % k, ((i + 1) % m) * k + j) for i in range(m if closed else m - 1) for j in range(k)]
        self.add(mat, P, F)

    def tube(self, mat, pts, r, n=8):
        pts = [np.asarray(p, float) for p in pts]
        P, u = [], None
        m = len(pts)
        for i in range(m):
            t = unit(pts[min(i + 1, m - 1)] - pts[max(i - 1, 0)])
            u = unit(np.cross(t, V(.31, .47, .83))) if u is None else unit(u - t * u.dot(t))
            w = np.cross(t, u)
            rr = r[i] if hasattr(r, '__len__') else r
            P += [pts[i] + (u * math.cos(2 * PI * k / n) + w * math.sin(2 * PI * k / n)) * rr for k in range(n)]
        F = [(i * n + k, i * n + (k + 1) % n, (i + 1) * n + (k + 1) % n, (i + 1) * n + k) for i in range(m - 1) for k in range(n)]
        self.add(mat, P, F + [tuple(range(n))[::-1], tuple((m - 1) * n + k for k in range(n))])

    def box(self, mat, c, R, s, e=6):
        self.ball(mat, c, R, np.asarray(s) / 2 * 1.02, e, 20, 10)


def spline(pts, n=12):
    pts = [np.asarray(p, float) for p in pts]
    q = [2 * pts[0] - pts[1]] + pts + [2 * pts[-1] - pts[-2]]
    out = []
    for i in range(1, len(q) - 2):
        for k in range(n):
            t = k / n
            a, b, c, d = q[i - 1:i + 3]
            out.append(.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3))
    return out + [pts[-1]]


def materials(suit):
    def new(name):
        m = bpy.data.materials.new('tech_' + name)
        m.use_nodes = True
        t = m.node_tree
        return m, t, t.nodes['Principled BSDF']

    def plain(name, col, rough, metal=0, sheen=0, emit=0, noise=.35, bump=(60, .15, .002)):
        m, t, p = new(name)
        co = t.nodes.new('ShaderNodeTexCoord')
        n = t.nodes.new('ShaderNodeTexNoise')
        n.inputs['Scale'].default_value = 18
        n.inputs['Detail'].default_value = 5
        t.links.new(co.outputs['Object'], n.inputs['Vector'])
        mx = t.nodes.new('ShaderNodeMix')
        mx.data_type = 'RGBA'
        t.links.new(n.outputs[0], mx.inputs[0])
        mx.inputs[6].default_value = (*[c * (1 + noise) for c in col], 1)
        mx.inputs[7].default_value = (*[c * (1 - noise) for c in col], 1)
        t.links.new(mx.outputs[2], p.inputs['Base Color'])
        p.inputs['Roughness'].default_value = rough
        p.inputs['Metallic'].default_value = metal
        p.inputs['Sheen Weight'].default_value = sheen
        if emit:
            p.inputs['Emission Color'].default_value = (1, .93, .80, 1)
            p.inputs['Emission Strength'].default_value = emit
        n2 = t.nodes.new('ShaderNodeTexNoise')
        n2.inputs['Scale'].default_value = bump[0]
        t.links.new(co.outputs['Object'], n2.inputs['Vector'])
        b = t.nodes.new('ShaderNodeBump')
        b.inputs['Strength'].default_value = bump[1]
        b.inputs['Distance'].default_value = bump[2]
        t.links.new(n2.outputs[0], b.inputs['Height'])
        t.links.new(b.outputs[0], p.inputs['Normal'])
        return m

    col = dict(orange=(.60, .080, .006), blue=(.018, .032, .085), yellow=(.60, .36, .025))[suit]
    hel = dict(orange=(.72, .72, .70), blue=(.70, .40, .03), yellow=(.04, .14, .36))[suit]
    # coverall: cotton, darker in the folds, grimy at knees and seat, reflective bands
    m, t, p = new('suit_' + suit)
    N, Lk = t.nodes.new, t.links.new
    co = N('ShaderNodeTexCoord').outputs['Object']

    def noise(s, d=4):
        n = N('ShaderNodeTexNoise')
        n.inputs['Scale'].default_value = s
        n.inputs['Detail'].default_value = d
        Lk(co, n.inputs['Vector'])
        return n.outputs[0]

    def rng(x, a, b, c=0, d=1):
        r = N('ShaderNodeMapRange')
        r.interpolation_type = 'SMOOTHSTEP'
        Lk(x, r.inputs[0])
        for i, v in enumerate((a, b, c, d)):
            r.inputs[i + 1].default_value = v
        return r.outputs[0]

    def mix(f, a, b):
        x = N('ShaderNodeMix')
        x.data_type = 'RGBA'
        Lk(f, x.inputs[0])
        for i, v in ((6, a), (7, b)):
            if isinstance(v, tuple):
                x.inputs[i].default_value = (*v[:3], 1)
            else:
                Lk(v, x.inputs[i])
        return x.outputs[2]

    def attr(n):
        a = N('ShaderNodeAttribute')
        a.attribute_name = n
        return a.outputs['Fac']
    c = mix(rng(attr('fold'), -.004, .012), tuple(v * .62 for v in col), tuple(min(v * 1.12, 1) for v in col))
    c = mix(rng(noise(5, 6), .45, .75, 0, .5), c, tuple(v * .45 + .012 for v in col))
    c = mix(rng(attr('grime'), .2, 1.1, 0, .6), c, (.05, .045, .04))
    band = rng(attr('band'), .0012, -.0012)
    if suit == 'blue':
        band = rng(attr('band'), -.012, -.014)
    dirt = rng(noise(30, 5), .4, .7)
    c = mix(band, c, mix(dirt, (.66, .67, .66), (.40, .40, .38)))
    Lk(c, p.inputs['Base Color'])
    Lk(rng(band, 0, 1, .86, .38), p.inputs['Roughness'])
    p.inputs['Sheen Weight'].default_value = .25
    p.inputs['Sheen Roughness'].default_value = .5
    # small creases and the weave
    mp = N('ShaderNodeMapping')
    mp.inputs['Scale'].default_value = (1, 1, 1.7)
    Lk(co, mp.inputs[0])
    cr = N('ShaderNodeTexNoise')
    for k, v in (('Scale', 15), ('Detail', 3), ('Roughness', .5), ('Distortion', 1.2)):
        cr.inputs[k].default_value = v
    Lk(mp.outputs[0], cr.inputs['Vector'])
    ab = N('ShaderNodeMath')
    ab.operation = 'PINGPONG'
    ab.inputs[1].default_value = .17
    Lk(cr.outputs[0], ab.inputs[0])
    b1 = N('ShaderNodeBump')
    b1.inputs['Strength'].default_value = .30
    b1.inputs['Distance'].default_value = .035
    Lk(ab.outputs[0], b1.inputs['Height'])
    bu = N('ShaderNodeBump')
    bu.inputs['Strength'].default_value = .3
    bu.inputs['Distance'].default_value = .004
    Lk(noise(70, 5), bu.inputs['Height'])
    Lk(b1.outputs[0], bu.inputs['Normal'])
    Lk(bu.outputs[0], p.inputs['Normal'])
    return dict(suit=m, skin=plain('skin', (.36, .19, .125), .5), buff=plain('buff', (.03, .032, .036), .95, sheen=.3),
                glove=plain('glove', (.045, .045, .048) if suit != 'blue' else (.30, .26, .19), .8), boot=plain('boot', (.030, .024, .020), .55),
                sole=plain('sole', (.012, .012, .012), .8), helmet=plain('helmet', hel, .28, noise=.06, bump=(300, .03, .001)),
                strap=plain('strap', (.045, .045, .05) if suit != 'blue' else (.34, .035, .015), .85, bump=(260, .7, .003)),
                pad=plain('pad', (.02, .02, .022), .9), red=plain('red', (.48, .03, .015), .7),
                metal=plain('metal', (.55, .56, .58), .3, 1), black=plain('black', (.015, .015, .016), .4),
                lens=plain('lens', (.012, .014, .018), .08), light=plain('light', (1, .95, .85), .3, emit=25))


# ------------------------------------------------------------------ the person
def technician(collection, pose='stand', suit='orange', seed=1, voxel=.010, lamp=True):
    """Draping the cloth takes a while, so the finished shape is kept in the temporary folder and read back next time."""
    code = open(__file__.replace('.pyc', '.py'), 'rb').read()
    store = os.path.join(tempfile.gettempdir(), 'technician')
    os.makedirs(store, exist_ok=True)
    path = os.path.join(store, '%s_%s.pkl' % (pose, hashlib.sha1(code + repr((pose, seed, voxel)).encode()).hexdigest()[:12]))
    if os.path.exists(path):
        with open(path, 'rb') as fh:
            meshes, props = pickle.load(fh)
    else:
        meshes, props = shape(pose, seed, voxel)
        with open(path + '.%d' % os.getpid(), 'wb') as fh:
            pickle.dump((meshes, props), fh)
        os.replace(path + '.%d' % os.getpid(), path)
    root = bpy.data.objects.new('technician_' + pose, None)
    collection.objects.link(root)
    for k, v in props.items():
        root[k] = v
    M = materials(suit)
    if not lamp:
        M['light'] = M['lens']
    for name, p, f, mat, attrs in meshes:
        ob = mesh(collection, root, 'tech_' + name, p, f, [M[mat]], attrs)
        if name in ('suit', 'sewn'):
            sub = ob.modifiers.new('fine', 'SUBSURF')
            sub.levels = sub.render_levels = 1
    return root


def shape(pose, seed, voxel):
    q = POSES[pose]
    J = skeleton(q)
    meshes, root = [], {}

    def keep(name, p, f, mat, attrs=None):
        meshes.append((name, np.asarray(p, 'f'), [tuple(int(i) for i in x) for x in f], mat, attrs))
    K = Parts()
    limbs = suit_limbs(J)
    base, f, field = surface(limbs, voxel, True)
    base = relax(base, f, 3)
    n0 = normals(base, f)
    H, B, slack, inside = cloth(J, limbs, base, n0, seed)
    # harness: strap lines on the smooth body, the cloth is pulled in under them
    tree = BVHTree.FromPolygons(base.tolist(), [tuple(int(i) for i in x) for x in f])
    straps = []

    def on_body(c, d, far=.21):
        """from a point inside, outwards along d: the skin of the suit"""
        c, d = np.asarray(c, float), unit(np.asarray(d, float))
        h, nn, _, _ = tree.ray_cast(Vector(c + d * far), Vector(-d))
        if h is None:
            h, nn, _, _ = tree.find_nearest(Vector(c + d * .15))
        return np.array(h), np.array(nn)

    def strap(points, w=.040, mat='strap', closed=False, lift=.008, dens=8):
        path = spline(points + ([points[0]] if closed else []), dens)
        if closed:
            path = path[:-1]
        P, Nn = [], []
        for x in path:
            h, nn, _, _ = tree.find_nearest(Vector(x))
            P.append(np.array(h))
            Nn.append(np.array(nn))
        P, Nn = np.array(P), np.array(Nn)
        for _ in range(4):
            if closed:
                Nn = (np.roll(Nn, 1, 0) + Nn * 2 + np.roll(Nn, -1, 0)) / 4
                P = (np.roll(P, 1, 0) + P * 2 + np.roll(P, -1, 0)) / 4
            else:
                Nn[1:-1] = (Nn[:-2] + 2 * Nn[1:-1] + Nn[2:]) / 4
                P[1:-1] = (P[:-2] + 2 * P[1:-1] + P[2:]) / 4
        Nn /= np.linalg.norm(Nn, axis=1, keepdims=True)
        K.ribbon(mat, P + Nn * lift, Nn, w, closed=closed)
        straps.append((P, w))
        return P + Nn * lift, Nn
    Rp, Rc = J['Rp'], J['Rc']
    Wc, Cc = J['waist'], J['chest']
    ring = lambda c, R, z, tilt=0: [on_body(c + R @ V(0, 0, z), R @ V(math.cos(a), math.sin(a), tilt * math.cos(a)))[0] for a in np.linspace(0, 2 * PI, 16, endpoint=False)]
    belt = ring(J['P'], Rp, .115)
    strap(belt, .043, closed=True)
    strap([belt[i] for i in (5, 6, 7, 8, 9, 10, 11)], .10, 'pad', lift=.004)
    strap(belt, .043, closed=True, lift=.012)
    dorsal, dn = on_body(Cc + Rc @ V(0, 0, .10), Rc @ V(-1, 0, 0))
    stern, sn = on_body(Cc + Rc @ V(0, 0, .02), Rc @ V(1, 0, 0))
    for s in (1, -1):
        top, _ = on_body(Cc + Rc @ V(-.02, s * .095, .10), Rc @ V(0, 0, 1))
        bk1, _ = on_body(Cc + Rc @ V(0, s * .085, .155), Rc @ V(-1, 0, .1))
        lowb, _ = on_body(Wc + Rc @ V(0, -s * .10, .04), Rc @ V(-1, 0, 0))
        fr1, _ = on_body(Cc + Rc @ V(0, s * .088, .07), Rc @ V(1, 0, .1))
        fr2, _ = on_body(Wc + Rc @ V(0, s * .085, .05), Rc @ V(1, 0, 0))
        strap([belt[10 if s > 0 else 6], lowb, dorsal, bk1, top, fr1, fr2, belt[1 if s > 0 else 15]])
        side = 'l' if s > 0 else 'r'
        hp, kn = J['hip' + side], J['kn' + side]
        ax = unit(kn - hp)
        out = unit(Rp @ V(0, s, 0) - ax * ax.dot(Rp @ V(0, s, 0)))
        fw = np.cross(ax, out) * (-s)
        fw = fw if fw.dot(Rp @ V(1, 0, 0) - ax * .3) > 0 else -fw
        loop = []
        for a in np.linspace(0, 2 * PI, 14, endpoint=False):
            d = out * math.cos(a) + fw * math.sin(a)
            loop.append(hp + ax * (.125 - .055 * math.cos(a)) + d * .10)
        strap(loop, .044, closed=True)
        strap([belt[11 if s > 0 else 5], on_body(J['P'] + Rp @ V(0, s * .10, -.01), Rp @ V(-1, s * .2, 0))[0], loop[11]], .040)
        # side ring on the belt, with a lanyard on the left
        e, en = on_body(J['P'] + Rp @ V(0, 0, .11), Rp @ V(.15, s, 0))
        K.box('metal', e + en * .018, np.stack([np.cross(en, Rp[:, 2]), en, Rp[:, 2]], 1), (.05, .012, .05), 3)
    strap([stern + Rc @ V(0, y, .02) for y in (.085, .04, 0, -.04, -.085)], .044)
    K.box('metal', stern + sn * .018, Rc, (.012, .06, .05), 4)
    Rd = np.stack([-dn, Rc[:, 1], np.cross(-dn, Rc[:, 1])], 1)
    K.box('pad', dorsal + dn * .012, Rd, (.018, .10, .11), 4)
    K.tube('metal', [dorsal + dn * .022 + Rc @ V(0, .032 * math.sin(a), -.028 + .034 * math.cos(a)) for a in np.linspace(0, 2 * PI, 15)], .0055, 8)
    # shock absorber pack and lanyard from the back ring round to the hip hook
    a = dorsal + dn * .03 + Rc @ V(0, 0, -.06)
    hook, hn = on_body(J['P'] + Rp @ V(0, 0, .10), Rp @ V(-.35, -1, 0))
    dwn = V(0, 0, -1)
    pk = a + dwn * .10 + dn * .012
    K.box('red', pk, np.stack([dn, unit(np.cross(dwn, dn)), dwn], 1), (.035, .05, .15), 5)
    o1, _ = on_body(J['P'] + Rp @ V(0, -.06, .02), Rp @ V(-1, -.2, 0))
    K.tube('red', spline([pk + dwn * .07, o1 + dn * .035 + V(0, .02, .02), o1 + dn * .03 + Rp @ V(0, -.05, -.05), hook + hn * .03 + V(0, 0, -.09), hook + hn * .022], 8), .008, 8)
    K.box('metal', hook + hn * .02, Rp, (.045, .02, .10), 3)
    # tool pouch on the belt
    e, en = on_body(J['P'] + Rp @ V(0, 0, .06), Rp @ V(-.45, 1, 0))
    tp = np.stack([np.cross(Rp[:, 2], en), en, Rp[:, 2]], 1)
    K.box('pad', e + en * .035 + Rp @ V(0, 0, -.03), tp, (.13, .06, .17), 6)
    K.box('strap', e + en * .066 + Rp @ V(0, 0, .02), tp, (.125, .008, .06), 6)
    # cloth pressed by the straps
    near = np.full(len(base), 1.0)
    for P, w in straps:
        for i in range(0, len(P), 2):
            d = np.linalg.norm(base - P[i], axis=1) - w * .5
            near = np.minimum(near, d)
    press = np.clip(near / .035, 0, 1)
    press = press * press * (3 - 2 * press)
    disp = (H * .8 - .003) * press - .005 * (1 - press)
    ends = np.min([np.linalg.norm(base - J[k + s], axis=1) - (.055 if k == 'wr' else .02) for k in ('wr', 'an') for s in 'lr'], 0)
    ends = np.minimum(ends, np.linalg.norm(base - J['neck'], axis=1) - .06)
    pin = np.maximum(1 - press, np.clip(1 - ends / .02, 0, 1))
    p = drape(base + n0 * disp[:, None], f, field, base, slack, pin, inside)
    H = np.clip(((p - base) * n0).sum(1), -.02, .03)
    zk = [np.linalg.norm(base - (J['kn' + s] + unit(J['kn' + s] - (J['hip' + s] + J['an' + s]) / 2) * .05), axis=1) for s in 'lr']
    grime = np.exp(-(np.minimum(*zk) / .13) ** 2) + .8 * np.exp(-(base[:, 2] - base[:, 2].min()) / .12) * (base[:, 2] < .4)
    keep('suit', p, f, 'suit', dict(band=B, fold=H, grime=grime))
    # sewn on: pockets with flaps, the strip over the zip, knee pads; they follow the draped cloth
    worn = BVHTree.FromPolygons(p.tolist(), [tuple(int(i) for i in x) for x in f])
    sewn = ([], [])

    def patch(c, out, up, w, hgt, t=.005, mat=None, bulge=0, nu=11, nv=11):
        out = unit(out)
        up = unit(up - out * up.dot(out))
        sd = np.cross(up, out)
        P, k = [], []
        for j in range(nv):
            for i in range(nu):
                a, b = 2 * i / (nu - 1) - 1, 2 * j / (nv - 1) - 1
                edge = max(abs(a), abs(b))
                rr = 1 - .06 * (abs(a) * abs(b)) ** 3                      # rounded corners
                x = c + sd * a * w / 2 * rr + up * b * hgt / 2 * rr
                hit, nn, _, _ = worn.ray_cast(Vector(x + out * .12), Vector(-out), .24)
                if hit is None:
                    hit, nn, _, _ = worn.find_nearest(Vector(x))
                lift = t * (1 if edge < .97 else -.6) + bulge * (1 - a * a) * (1 - b * b)
                P.append(np.array(hit) + out * lift)
        P = np.array(P).reshape(nv, nu, 3)
        for _ in range(2):                                               # stiffer than the cloth below
            Q = P.copy()
            Q[1:-1, 1:-1] = (P[:-2, 1:-1] + P[2:, 1:-1] + P[1:-1, :-2] + P[1:-1, 2:]) / 4
            P = np.maximum(((Q - P) @ out)[..., None], 0) * out + P
        F = [(j * nu + i, j * nu + i + 1, (j + 1) * nu + i + 1, (j + 1) * nu + i) for j in range(nv - 1) for i in range(nu - 1)]
        if mat:
            K.add(mat, P.reshape(-1, 3), F)
        else:
            o = len(sewn[0])
            sewn[0].extend(P.reshape(-1, 3).tolist())
            sewn[1].extend(tuple(i + o for i in q) for q in F)
    up = Rc[:, 2]
    for s in (1, -1):
        side = 'l' if s > 0 else 'r'
        c = Cc + Rc @ V(.12, s * .085, .125)
        patch(c + up * -.030, Rc @ V(1, s * .12, .1), up, .115, .12, .004)
        patch(c + up * .034, Rc @ V(1, s * .12, .1), up, .122, .045, .009)
        hp, kn, an = J['hip' + side], J['kn' + side], J['an' + side]
        ax = unit(hp - kn)
        lat = unit(Rp @ V(-.12, s, 0) - ax * ax.dot(Rp @ V(-.12, s, 0)))
        c = hp * .42 + kn * .58 + lat * .08
        patch(c - ax * .01, lat, ax, .15, .18, .007, bulge=.010)
        patch(c + ax * .085, lat, ax, .16, .055, .013)
        fwd = unit(kn - (hp + an) / 2 + .02 * (Rp @ V(1, 0, 0)))
        patch(kn - unit(hp - an) * .015 + fwd * .06, fwd, unit(hp - an), .125, .19, .007, 'pad', .007)
    for z0, z1, c0, R in ((.02, .165, Cc, Rc), (.02, .16, Wc, Rc)):
        patch(c0 + R @ V(.12, .004, (z0 + z1) / 2), R @ V(1, 0, 0), R[:, 2], .042, z1 - z0 + .02, .006, nu=7, nv=17)
    keep('sewn', *sewn, 'suit', dict(band=np.full(len(sewn[0]), .022), fold=np.full(len(sewn[0]), .006), grime=np.full(len(sewn[0]), .15)))

    # ---- head: only cheek, nose and ears show between helmet, glasses and neck warmer
    S, Rh = J['skull'], J['Rh']
    hd = lambda x, y, z: S + Rh @ V(x, y, z)
    fh = Rh @ V(1, 0, 0)
    head = [Limb('cranium', hd(-.012, 0, .0), hd(-.012, 0, .035), fh, [(0, .094, .074, 0), (1, .092, .074, 0)], 1.0, .02),
            Limb('face', hd(.02, 0, .01), hd(.034, 0, -.082), fh, [(0, .074, .066, 0), (.6, .058, .056, 0), (1, .038, .040, 0)], .8, .03),
            Limb('nose', hd(.090, 0, .008), hd(.104, 0, -.028), fh, [(0, .010, .010, 0), (1, .014, .015, 0)], .8, .014),
            Limb('neck', J['neck'], hd(-.018, 0, -.05), fh, [(0, .058, .058, 0), (1, .054, .056, 0)], .5, .03)]
    for s in (1, -1):
        head.append(Limb('ear', hd(-.012, s * .076, .012), hd(-.004, s * .076, -.024), fh, [(0, .017, .008, 0), (1, .011, .007, 0)], .8, .008))
    a, b = surface(head, .005)
    keep('head', relax(a, b, 2), b, 'skin')
    buff = [Limb('hood', hd(-.024, 0, -.052), hd(-.026, 0, .03), fh, [(0, .060, .058, 0), (.45, .080, .073, 0), (1, .086, .0785, 0)], .6, .03),
            Limb('n', J['neck'] - Rc @ V(0, 0, .01), hd(-.014, 0, -.055), fh, [(0, .066, .066, 0), (.4, .060, .060, 0), (1, .058, .060, 0)], .3, .02),
            Limb('j', hd(.026, 0, -.045), hd(.036, 0, -.086), fh, [(0, .066, .062, 0), (1, .046, .047, 0)], .7, .03)]
    a, b = surface(buff, .005)
    a = relax(a, b, 2)
    nn = normals(a, b)
    zz = (a - S) @ Rh[:, 2]
    a = a + nn * (.0045 * ridge(2 * PI * zz / .022 + 3 * vnoise(a * 16, 5)))[:, None]
    keep('buff', a, b, 'buff')
    K.ball('lens', hd(.028, 0, .014), Rh, V(.082, .078, .020), 3, 28, 8)
    # helmet: shell with a lip, ribs and vents
    hc = hd(-.006, 0, .028)
    tilt = Rh @ rot(0, -4, 0)
    nu, nv = 48, 14
    P = []
    for shell in (1.0, .955):
        for j in range(nv + 1):
            b = math.radians(-20 + 110 * j / nv)
            for i in range(nu):
                a = 2 * PI * i / nu
                ca, sa = math.cos(a), math.sin(a)
                lip = .016 * max(0, 1 - j / 1.6) * (.35 + 1.6 * max(ca, 0) ** 4)
                rib = .0045 * max(0, math.cos(4 * (a - PI / 4) + PI)) ** 2 * math.sin(math.radians(min(90, max(0, 110 * j / nv)))) ** 2
                rx, ry, rz = .132 + (.006 if ca < 0 else 0), .109, .112
                cb, sb = math.cos(b) ** .9 if b > 0 else 1 + .02 * b, math.sin(b)
                P.append(hc + tilt @ (V((rx + rib) * cb * ca + lip * ca, (ry + rib) * cb * sa + lip * sa, (rz + rib) * sb - .010 * max(ca, 0) ** 2 * max(0, 1 - j / 3)) * shell))
    F = []
    for q0 in (0, 1):
        o = q0 * (nv + 1) * nu
        for j in range(nv):
            for i in range(nu):
                x = (o + j * nu + i, o + j * nu + (i + 1) % nu, o + (j + 1) * nu + (i + 1) % nu, o + (j + 1) * nu + i)
                F.append(x if q0 == 0 else x[::-1])
    o = (nv + 1) * nu
    F += [(i, o + i, o + (i + 1) % nu, (i + 1) % nu) for i in range(nu)]
    K.add('helmet', P, F)
    hs = lambda az, el, k=1.0: hc + tilt @ (V(.134 * math.cos(math.radians(el)) * math.cos(math.radians(az)), .109 * math.cos(math.radians(el)) * math.sin(math.radians(az)), .112 * math.sin(math.radians(el))) * k)
    for az in (62, 90, 118, -62, -90, -118):
        c = hs(az, 42, 1.0)
        nn = unit(c - hc)
        tt = unit(np.cross(Rh[:, 2], nn))
        K.box('black', c, np.stack([tt, nn, np.cross(tt, nn)], 1), (.014, .012, .042), 3)
    # headlamp and its strap, battery behind
    lampband = [hs(a, 16 + 5 * math.cos(math.radians(a)), 1.035) for a in np.linspace(0, 360, 36, endpoint=False)]
    K.ribbon('black', lampband, [unit(x - hc) for x in lampband], .024, .003, closed=True)
    lc = hs(0, 21, 1.09)
    K.box('black', lc, tilt, (.034, .062, .042), 4)
    K.ball('light', lc + tilt @ V(.0155, 0, 0), tilt, V(.004, .020, .015), 2)
    K.box('black', hs(180, 12, 1.09), tilt, (.026, .066, .038), 4)
    for s in (1, -1):                                                    # chin strap: a V at the ear, then under the chin
        ear = hd(.012, s * .079, -.052)
        chin = hd(.050, s * .030, -.128)
        for az in (48, 128):
            q1 = hs(s * az, -10, .97)
            K.tube('black', [q1, (q1 + ear) / 2 + Rh @ V(0, s * .003, 0), ear], .0048, 6)
        K.tube('black', [ear, hd(.038, s * .064, -.095), chin, hd(.052, 0, -.136)], .0052, 6)
        K.ball('black', ear, Rh, V(.011, .006, .011), 3, 10, 6)

    # ---- gloves
    G = []
    for i, (s, sg) in enumerate((('l', 1), ('r', -1))):
        wr = J['wr' + s]
        d = unit(q['hand'][i])
        pn = unit(q['palm'][i] - d * q['palm'][i].dot(d))                # way the palm looks
        ac = np.cross(pn, d) * (1 if i == 0 else -1)                       # towards the thumb
        ac = ac if ac.dot(V(1, 0, 0) if i > 5 else ac) >= 0 else -ac
        cu = q['curl'][i]
        palm_c = wr + d * .055
        root['hand_' + s] = (palm_c + pn * .025).tolist()
        fa = unit(wr - J['el' + s])
        G.append(Limb('cuff', wr - fa * .075, wr + d * .005, pn, [(0, .050, .052, 0), (.6, .043, .044, 0), (1, .033, .038, 0)], .2, .015))
        G.append(Limb('palm', wr + d * .012, wr + d * .082, pn, [(0, .024, .034, 0), (.5, .023, .044, 0), (1, .019, .045, 0)], .6, .018))
        for j, (o, ln) in enumerate(((.034, .92), (.0115, 1.0), (-.0115, .95), (-.033, .78))):
            a = wr + d * .088 + ac * o
            ang = 0
            for sl, r0 in ((.042, .0118), (.030, .0112), (.024, .0100)):
                ang += cu * .8
                dd = d * math.cos(ang) + pn * math.sin(ang)
                b = a + dd * sl * ln
                G.append(Limb('f', a, b, ac, [(0, r0, r0, 0), (1, r0 * .95, r0 * .95, 0)], 1, .006))
                a = b
        a = wr + d * .030 + ac * .034 + pn * .008
        b = a + unit(d * .7 + ac * .55 + pn * .5) * .045
        G.append(Limb('t', a, b, d, [(0, .017, .017, 0), (1, .0135, .0135, 0)], 1, .014))
        G.append(Limb('t', b, b + unit(d * .95 + ac * .02 + pn * (.4 + .3 * cu)) * .036, d, [(0, .0135, .0135, 0), (1, .0115, .0115, 0)], 1, .006))
        if q['torch'] and i == 1:
            c = palm_c + pn * .036 + d * .02
            td = unit(q.get('aim', V(1, .1, -.35)))
            K.tube('black', [c - td * .075, c - td * .07, c + td * .06, c + td * .075, c + td * .11, c + td * .112], [.012, .0165, .0165, .024, .024, .021], 16)
            K.tube('light', [c + td * .110, c + td * .114], .019, 16)
            root['torch'] = (c + td * .115).tolist()
            root['torch_dir'] = td.tolist()
    for i in range(0, len(G), len(G) // 2):
        a, b = surface(G[i:i + len(G) // 2], .0042)
        keep('glove', relax(a, b, 1), b, 'glove')

    # ---- boots
    for i, s in enumerate('lr'):
        an, kn = J['an' + s], J['kn' + s]
        yaw, pit = q['foot'][i]
        R = rot(yaw, pit, 0)
        at = lambda x, y, z: an + R @ V(x, y, z)
        up = R @ V(0, 0, 1)
        up_leg = unit(kn - an)
        toe = 0
        L = [Limb('shaft', an + up_leg * .15, an - up_leg * .005, R @ V(1, 0, 0), [(0, .048, .046, 0), (.5, .048, .044, 0), (1, .050, .042, 0)], .3, .03),
             Limb('heel', at(-.030, 0, .0), at(-.030, 0, -.062), R @ V(1, 0, 0), [(0, .044, .036, 0), (1, .048, .040, 0)], .5, .03),
             Limb('foot', at(.0, 0, -.030), at(.165, 0, -.058), up, [(0, .050, .041, 0), (.45, .044, .046, 0), (.75, .034, .051, 0), (1, .032, .046, 0)], 1.0, .03)]
        a, b = surface(L, .005)
        z = (a - an) @ up
        a = a - np.outer(np.minimum(z + .078, 0), up)                      # flat underside
        keep('boot', relax(a, b, 2), b, 'boot')
        out = []
        for k in range(36):
            t = 2 * PI * k / 36
            x = .068 + .146 * math.copysign(abs(math.cos(t)) ** .9, math.cos(t))
            wd = np.interp(x, [-.08, -.03, .05, .13, .19, .215], [.036, .042, .040, .053, .048, .040])
            out.append((x, wd * math.copysign(abs(math.sin(t)) ** .72, math.sin(t))))
        m = len(out)
        rows = [(.94, -.100), (1, -.095), (1.02, -.082), (.99, -.072)]
        P = [at(.068 + (x - .068) * k, y * k, z) for k, z in rows for x, y in out]
        F = [(r * m + j, r * m + (j + 1) % m, (r + 1) * m + (j + 1) % m, (r + 1) * m + j) for r in range(3) for j in range(m)]
        K.add('sole', P, F + [tuple(range(m))[::-1], tuple(3 * m + j for j in range(m))])
        for k in range(5):                                               # laces
            x = .035 + .017 * k
            K.tube('strap', [at(x, .022, .030 - .013 * k), at(x + .006, 0, .036 - .013 * k), at(x, -.022, .030 - .013 * k)], .0028, 5)
    for name, (P, F) in K.d.items():
        keep(name, P, F, name)
    root['joints'] = {k: v.tolist() for k, v in J.items() if v.ndim == 1}
    return meshes, root
