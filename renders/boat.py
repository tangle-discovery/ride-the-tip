"""Service vessel: aluminium catamaran for crew transfer, 27 m x 9 m, built from separate named closed pieces.
Modelled in code, no outside assets.

    import boat
    root, wake = boat.boat(collection, wake=True)     # wake is None when wake=False
    root.location = (x, y, 0); root.rotation_euler.z = heading
    boat.lay_on_sea(root, wake, at)                   # optional: float it on waves, at(x, y) -> (dx, dy, dz), world
    boat.count()                                      # number of pieces;  boat.names() -> how many of each name
    boat.unclosed()                                   # pieces that are not closed solids (should be empty)

Metres. Bow towards +x, port +y, waterline z=0, origin amidships on the waterline.
Its dimensions are assumed, typical of the class; it is no particular vessel.
Options: hull='red'|'blue'|'white', joined=True for one object per material instead of one per piece,
drops=True for spray standing on the bow, knots=4 for the wake (4: froth from the jets and a smooth pale trail;
20: white water), only=('deck', 'rails') to build some parts alone, state='running' or 'landing' (bow fender squeezed on two tubes 2 m apart, jets pushing).
boat.berth(root, (x, y), heading) puts the bow against the front of the two tubes; (x, y) is midway between them.
boat.wake_waves(x, y, knots) is the height of the boat's own waves in boat coordinates; lay_on_sea takes knots too.
"""
import bpy, bmesh, math, random
from collections import Counter
from mathutils import Vector, Matrix

PI = math.pi
X, Y, Z = Vector((1, 0, 0)), Vector((0, 1, 0)), Vector((0, 0, 1))


# ---------------------------------------------------------------- mesh kit
def frame(p, z=(0, 0, 1), x=None):
    """matrix with its z axis along z and its origin at p"""
    z = Vector(z).normalized()
    x = Vector(x) if x is not None else (X if abs(z.x) < .9 else Y)
    x = (x - z * x.dot(z)).normalized()
    M = Matrix((x, z.cross(x), z)).transposed().to_4x4()
    M.translation = Vector(p)
    return M


def turn(deg, axis='Z'):
    return Matrix.Rotation(math.radians(deg), 4, axis)


def move(x, y, z):
    return Matrix.Translation((x, y, z))


class Kit:
    """Every call adds one closed solid. The tag is 'material:name of the piece'."""

    def __init__(self):
        self.P = []                                                      # (name, material, verts, faces, matrix)
        self.units = {}
        self.stack = [Matrix()]
        self.wet = []                                                    # (path, radius) of rails that catch spray

    def add(self, tag, verts, faces):
        mat, name = tag.split(':')
        self.P.append((name, mat, [Vector(v) for v in verts], [tuple(f) for f in faces], self.stack[-1]))

    def at(self, M):
        kit = self

        class Ctx:
            def __enter__(s):
                kit.stack.append(kit.stack[-1] @ M)

            def __exit__(s, *a):
                kit.stack.pop()
        return Ctx()

    def put(self, key, make, M):
        """a repeated part: built once, its mesh shared by all copies"""
        if key not in self.units:
            k = Kit()
            make(k)
            self.units[key] = k.P
        T = self.stack[-1] @ M
        self.P.extend((n, m, v, f, T @ m0) for n, m, v, f, m0 in self.units[key])

    def join(self, tag, make):
        """one part whose shape needs several bodies"""
        k = Kit()
        make(k)
        V, F = [], []
        for _, _, v, f, M in k.P:
            n = len(V)
            V += [M @ p for p in v]
            F += [tuple(i + n for i in q) for q in f]
        self.add(tag, V, F)

    # -- solids
    def box(self, tag, c, s, r=.01, rot=None):
        hx, hy, hz = (x / 2 for x in s)
        r = min(r, hx * .45, hy * .45, hz * .45)
        V, idx = [], {}
        S = (-1, 1)
        for sx in S:
            for sy in S:
                for sz in S:
                    for a in range(3):
                        p = [sx * hx, sy * hy, sz * hz]
                        for b in range(3):
                            if b != a:
                                p[b] -= (sx, sy, sz)[b] * r
                        idx[(sx, sy, sz, a)] = len(V)
                        V.append(Vector(p))
        F = []
        for a in range(3):
            b, c2 = [i for i in range(3) if i != a]
            for s1 in S:
                q = []
                for sb, sc in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
                    k = [0, 0, 0]
                    k[a], k[b], k[c2] = s1, sb, sc
                    q.append(idx[(*k, a)])
                F.append(q)
            for sb in S:
                for sc in S:
                    q = []
                    for sa, ax in ((-1, b), (1, b), (1, c2), (-1, c2)):
                        k = [0, 0, 0]
                        k[a], k[b], k[c2] = sa, sb, sc
                        q.append(idx[(*k, ax)])
                    F.append(q)
        F += [[idx[(sx, sy, sz, a)] for a in range(3)] for sx in S for sy in S for sz in S]
        M = Matrix.Translation(Vector(c))
        if rot is not None:
            M = M @ rot.to_4x4()
        self.add(tag, [M @ v for v in V], F)

    def beam(self, tag, a, b, w, h, r=.008, up=(0, 0, 1)):
        """straight bar w wide, h high, from a to b"""
        a, b = Vector(a), Vector(b)
        d = (b - a).normalized()
        u = Vector(up)
        if abs(d.dot(u)) > .98:
            u = X
        s = u.cross(d).normalized()
        R = Matrix((d, s, d.cross(s))).transposed()
        self.box(tag, (a + b) / 2, ((b - a).length, w, h), r, R)

    def lathe(self, tag, p0, axis, prof, n=20):
        """turned solid; prof: [(distance along axis, radius)]"""
        M = frame(p0, axis)
        V = [M @ Vector((r * math.cos(2 * PI * k / n), r * math.sin(2 * PI * k / n), s)) for s, r in prof for k in range(n)]
        F = [(i * n + k, i * n + (k + 1) % n, (i + 1) * n + (k + 1) % n, (i + 1) * n + k) for i in range(len(prof) - 1) for k in range(n)]
        self.add(tag, V, F + [tuple(range(n - 1, -1, -1)), tuple((len(prof) - 1) * n + k for k in range(n))])

    def cyl(self, tag, a, b, r, n=14, ch=None):
        a, b = Vector(a), Vector(b)
        L = (b - a).length
        c = min(r * .25, L * .2) if ch is None else ch
        self.lathe(tag, a, b - a, [(0, r - c), (c, r), (L - c, r), (L, r - c)] if c > 0 else [(0, r), (L, r)], n)

    def ring(self, tag, c, axis, prof, n=24):
        """turned ring; prof is a closed outline [(distance along axis, radius)]"""
        M = frame(c, axis)
        m = len(prof)
        V = [M @ Vector((r * math.cos(2 * PI * k / n), r * math.sin(2 * PI * k / n), s)) for k in range(n) for s, r in prof]
        self.add(tag, V, [(k * m + i, k * m + (i + 1) % m, (k + 1) % n * m + (i + 1) % m, (k + 1) % n * m + i) for k in range(n) for i in range(m)])

    def torus(self, tag, c, axis, R, r, n=28, k=10):
        self.ring(tag, c, axis, [(r * math.sin(2 * PI * j / k), R + r * math.cos(2 * PI * j / k)) for j in range(k)], n)

    def flange(self, tag, c, axis, r0, r1, t, n=28):
        """flat ring, centred on c"""
        b = min(.004, t * .2)
        self.ring(tag, c, axis, [(-t / 2, r0), (-t / 2, r1 - b), (-t / 2 + b, r1), (t / 2 - b, r1), (t / 2, r1 - b), (t / 2, r0)], n)

    def tube(self, tag, pts, r, n=8, closed=False, tw=0.0, rz=None):
        """bar bent along pts; tw twists it per metre (for wire and rope), rz gives an oval second radius"""
        pts = [Vector(p) for p in pts]
        m = len(pts)
        VV, u, s = [], None, 0
        for i, p in enumerate(pts):
            t = (pts[(i + 1) % m] - pts[i - 1]) if closed else pts[min(i + 1, m - 1)] - pts[max(i - 1, 0)]
            t.normalize()
            u = t.orthogonal().normalized() if u is None else (u - t * u.dot(t)).normalized()
            w = t.cross(u)
            VV += [p + (u * math.cos(2 * PI * k / n) * r + w * math.sin(2 * PI * k / n) * (rz or r)) for k in range(n)]
        F = [(i * n + k, i * n + (k + 1) % n, (i + 1) % m * n + (k + 1) % n, (i + 1) % m * n + k) for i in range(m if closed else m - 1) for k in range(n)]
        if not closed:
            F += [tuple(range(n - 1, -1, -1)), tuple((m - 1) * n + k for k in range(n))]
        self.add(tag, VV, F)

    def skin(self, tag, A, B):
        """solid between two surfaces given as grids of points"""
        m, n = len(A), len(A[0])
        V = [p for r in A for p in r] + [p for r in B for p in r]
        o = m * n
        F = []
        for i in range(m - 1):
            for j in range(n - 1):
                q = (i * n + j, i * n + j + 1, (i + 1) * n + j + 1, (i + 1) * n + j)
                F += [q, tuple(k + o for k in reversed(q))]
        rim = [j for j in range(n)] + [i * n + n - 1 for i in range(1, m)] + [(m - 1) * n + j for j in range(n - 2, -1, -1)] + [i * n for i in range(m - 2, 0, -1)]
        F += [(rim[k - 1], rim[k], rim[k] + o, rim[k - 1] + o) for k in range(len(rim))]
        self.add(tag, V, F)

    def slab(self, tag, fn, us, vs, th, holes=()):
        """plate with openings; fn(u, v, depth) gives the point, holes are (u0, u1, v0, v1)"""
        eps = 1e-6
        us = sorted(set([round(u, 5) for u in us] + [round(h[i], 5) for h in holes for i in (0, 1)]))
        vs = sorted(set([round(v, 5) for v in vs] + [round(h[i], 5) for h in holes for i in (2, 3)]))
        nu, nv = len(us), len(vs)

        def full(i, j):
            if not (0 <= i < nu - 1 and 0 <= j < nv - 1):
                return False
            u, v = (us[i] + us[i + 1]) / 2, (vs[j] + vs[j + 1]) / 2
            return not any(a - eps < u < b + eps and c - eps < v < d + eps for a, b, c, d in holes)
        ids, V, F = {}, [], []

        def vid(i, j, k):
            if (i, j, k) not in ids:
                ids[(i, j, k)] = len(V)
                V.append(fn(us[i], vs[j], th * k))
            return ids[(i, j, k)]
        for i in range(nu - 1):
            for j in range(nv - 1):
                if not full(i, j):
                    continue
                q = [(i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1)]
                F.append([vid(*c, 0) for c in q])
                F.append([vid(*c, 1) for c in reversed(q)])
                for a, b, (di, dj) in ((0, 1, (0, -1)), (1, 2, (1, 0)), (2, 3, (0, 1)), (3, 0, (-1, 0))):
                    if not full(i + di, j + dj):
                        F.append([vid(*q[b], 0), vid(*q[a], 0), vid(*q[a], 1), vid(*q[b], 1)])
        self.add(tag, V, F)

    def cells(self, tag, xs, ys, zs, empty):
        """block made of grid cells with some left out"""
        n = (len(xs) - 1, len(ys) - 1, len(zs) - 1)
        ok = lambda c: all(0 <= c[a] < n[a] for a in range(3)) and not empty(*c)
        ids, V, F = {}, [], []

        def vid(c):
            if c not in ids:
                ids[c] = len(V)
                V.append(Vector((xs[c[0]], ys[c[1]], zs[c[2]])))
            return ids[c]
        for i in range(n[0]):
            for j in range(n[1]):
                for k in range(n[2]):
                    if not ok((i, j, k)):
                        continue
                    for a in range(3):
                        for s in (0, 1):
                            c = [i, j, k]
                            c[a] += 1 if s else -1
                            if ok(tuple(c)):
                                continue
                            b, d = (a + 1) % 3, (a + 2) % 3
                            q = []
                            for db, dd in ((0, 0), (1, 0), (1, 1), (0, 1)):
                                p = [i, j, k]
                                p[a] += s
                                p[b] += db
                                p[d] += dd
                                q.append(vid(tuple(p)))
                            F.append(q if s else q[::-1])
        self.add(tag, V, F)

    def extrude(self, tag, pts, vec):
        n = len(pts)
        pts = [Vector(p) for p in pts]
        vec = Vector(vec)
        self.add(tag, pts + [p + vec for p in pts],
                 [(k, (k + 1) % n, n + (k + 1) % n, n + k) for k in range(n)] + [tuple(range(n - 1, -1, -1)), tuple(range(n, 2 * n))])

    def annulus(self, tag, outer, inner, vec):
        n = len(outer)
        vec = Vector(vec)
        o, i = [Vector(p) for p in outer], [Vector(p) for p in inner]
        V = o + i + [p + vec for p in o] + [p + vec for p in i]
        F = []
        for k in range(n):
            j = (k + 1) % n
            F += [(k, j, n + j, n + k), (2 * n + j, 2 * n + k, 3 * n + k, 3 * n + j), (j, k, 2 * n + k, 2 * n + j), (n + k, n + j, 3 * n + j, 3 * n + k)]
        self.add(tag, V, F)

    def prism(self, tag, lo, hi, z0, z1, ch=0.04):
        n = len(lo)

        def inset(o, d):
            cx, cy = sum(p[0] for p in o) / n, sum(p[1] for p in o) / n
            ex, ey = max(abs(p[0] - cx) for p in o), max(abs(p[1] - cy) for p in o)
            return [(cx + (p[0] - cx) * (1 - d / ex), cy + (p[1] - cy) * (1 - d / ey)) for p in o]
        t = 1 - ch / (z1 - z0)
        mid = [(a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t) for a, b in zip(lo, hi)]
        V = [(*p, z0) for p in lo] + [(*p, z1 - ch) for p in mid] + [(*p, z1) for p in inset(hi, ch)]
        F = [(i * n + k, i * n + (k + 1) % n, (i + 1) * n + (k + 1) % n, (i + 1) * n + k) for i in range(2) for k in range(n)]
        self.add(tag, V, F + [tuple(range(n - 1, -1, -1)), tuple(2 * n + k for k in range(n))])

    # -- small hardware, each built once
    def bolt(self, p, axis=(0, 0, 1), d=.016, name='bolt', mat='steel'):
        """hexagon head on a washer, shank going into the part"""
        def make(k):
            prof = [(-1.4, .5, 0), (0, .5, 0), (0, 1.05, 0), (.13, 1.05, 0), (.14, .87, 1), (.70, .87, 1), (.78, .74, 0)]
            n = 12
            V = []
            for s, r, hexa in prof:
                for i in range(n):
                    a = 2 * PI * i / n
                    q = r / math.cos((a + PI / 6) % (PI / 3) - PI / 6) if hexa else r
                    V.append((q * math.cos(a), q * math.sin(a), s))
            F = [(i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j) for i in range(len(prof) - 1) for j in range(n)]
            k.add(f'{mat}:{name}', V, F + [tuple(range(n - 1, -1, -1)), tuple((len(prof) - 1) * n + j for j in range(n))])
        self.put(('bolt', name, mat), make, frame(p, axis) @ Matrix.Diagonal((d, d, d, 1)))

    def chain(self, pts, d=.013, name='chain link', mat='steel'):
        """links along a line, every second one turned"""
        def make(k):
            L, w = 1.05, .68
            path = [(w * math.cos(a), (L if math.sin(a) >= 0 else -L) + w * math.sin(a), 0) for a in [PI * 2 * (i + .5) / 10 for i in range(10)]]
            k.tube(f'{mat}:{name}', path, .5, 5, True)
        pts = [Vector(p) for p in pts]
        step, left, i = 2.4 * d, 0.0, 0
        for a, b in zip(pts, pts[1:]):
            t, L = (b - a).normalized(), (b - a).length
            s = left
            while s < L:
                side = t.cross(Z if abs(t.z) < .9 else X).normalized()
                zax = side if i % 2 else side.cross(t).normalized()
                xax = t.cross(zax).normalized()
                R = Matrix((xax, t, xax.cross(t))).transposed().to_4x4()
                R.translation = a + t * s
                self.put(('link', name, mat), make, R @ Matrix.Diagonal((d, d, d, 1)))
                s += step
                i += 1
            left = s - L

    def rope(self, pts, r=.014, name='mooring rope', mat='rope'):
        """three strands laid round each other"""
        pts = [Vector(p) for p in pts]
        ds, pitch = r * 1.6, r * 9
        line, carry = [], 0.0
        for a, b in zip(pts, pts[1:]):
            L = (b - a).length
            s = carry
            while s < L:
                line.append(a.lerp(b, s / L))
                s += ds
            carry = s - L
        if len(line) < 3:
            return
        fr, u = [], None
        for i, p in enumerate(line):
            t = (line[min(i + 1, len(line) - 1)] - line[max(i - 1, 0)]).normalized()
            u = t.orthogonal().normalized() if u is None else (u - t * u.dot(t)).normalized()
            fr.append((p, u, t.cross(u)))
        for q in range(3):
            path = [p + (u * math.cos(2 * PI * (i * ds / pitch + q / 3)) + w * math.sin(2 * PI * (i * ds / pitch + q / 3))) * r * .5 for i, (p, u, w) in enumerate(fr)]
            self.tube(f'{mat}:{name} strand', path, r * .54, 5)

    def hose(self, tag, pts, r=.012, n=8, ends=True):
        """bent hose with crimped ends"""
        P = spline(pts, 8)
        self.tube(tag, P, r, n)
        if ends:
            for a, b in ((P[0], P[1]), (P[-1], P[-2])):
                self.lathe('steel:hose end fitting', a, b - a, [(-r * .6, r * .7), (0, r * 1.5), (r * 2.2, r * 1.5), (r * 2.4, r * 1.25), (r * 4, r * 1.2)], 8)

    def clamp(self, p, along, r, base, name='pipe clamp'):
        """saddle round a pipe at p, foot towards base"""
        self.flange(f'alu:{name}', p, along, r * .98, r * 1.35 + .004, max(.02, r * .8), 14)
        p, base = Vector(p), Vector(base)
        d = base - p
        if d.length > r * 1.2:
            self.cyl(f'alu:{name} foot', p + d.normalized() * r * 1.1, base, max(.008, r * .4), 8)

    def plate(self, p, axis, w=.12, h=.07, up=(0, 0, 1), name='data plate'):
        """engraved plate without a name, four rivets"""
        def make(k):
            k.box(f'brass:{name}', (0, 0, .001), (1, .6, .012), .004)
            for i in range(4):
                k.box('dark:data plate line', (-.05, .16 - i * .1, .008), (.7 - .12 * (i % 3), .03, .004), .001)
            for sx in (-1, 1):
                for sy in (-1, 1):
                    k.lathe('steel:data plate rivet', (sx * .44, sy * .24, .004), Z, [(0, .03), (.008, .026), (.012, .012)], 8)
        z = Vector(axis).normalized()
        u = Vector(up)
        x = u.cross(z)
        self.put(('plate', name), make, frame(p, z, x) @ Matrix.Diagonal((w, w * (h / w) / .6, w * .35, 1)))

    def objects(self, coll, mats, root, prefix, joined=False, angle=32):
        meshes, out, used = {}, [], Counter()
        lim = math.radians(angle)

        def build(name, mat, v, f):
            me = bpy.data.meshes.new(name)
            me.from_pydata([tuple(p) for p in v], [], f)
            bm = bmesh.new()
            bm.from_mesh(me)
            bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
            for fa in bm.faces:
                fa.smooth = True
            for e in bm.edges:
                e.smooth = len(e.link_faces) == 2 and e.calc_face_angle(0) < lim
            bm.to_mesh(me)
            bm.free()
            me.materials.append(mats[mat])
            return me
        if joined:
            d = {}
            for name, mat, v, f, M in self.P:
                V, F = d.setdefault(mat, ([], []))
                n = len(V)
                V.extend(M @ p for p in v)
                F.extend(tuple(i + n for i in q) for q in f)
            items = [(m, build(f'{prefix} {m}', m, v, f), Matrix()) for m, (v, f) in d.items()]
        else:
            items = []
            for name, mat, v, f, M in self.P:
                if id(v) not in meshes:
                    meshes[id(v)] = build(f'{prefix} {name}', mat, v, f)
                items.append((name, meshes[id(v)], M))
        for name, me, M in items:
            used[name] += 1
            ob = bpy.data.objects.new(f'{prefix} {name} {used[name]}', me)
            ob.parent = root
            ob.matrix_local = M
            coll.objects.link(ob)
            out.append(ob)
        return out


def rrect(x0, x1, y0, y1, r, n=5):
    o = []
    for cx, cy, a0 in ((x1 - r, y1 - r, 0), (x0 + r, y1 - r, 90), (x0 + r, y0 + r, 180), (x1 - r, y0 + r, 270)):
        for k in range(n + 1):
            a = math.radians(a0 + 90 * k / n)
            o.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    return o


def spline(pts, n=8):
    pts = [Vector(p) for p in pts]
    q = [2 * pts[0] - pts[1]] + pts + [2 * pts[-1] - pts[-2]]
    out = []
    for i in range(1, len(q) - 2):
        a, b, c, d = q[i - 1:i + 3]
        for k in range(n):
            t = k / n
            out.append(.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3))
    return out + [pts[-1]]


class Nodes:
    def __init__(self, name):
        m = bpy.data.materials.new(name)
        m.use_nodes = True
        self.m, self.t = m, m.node_tree
        self.t.nodes.clear()
        self.out = self.n('ShaderNodeOutputMaterial')
        self.p = self.n('ShaderNodeBsdfPrincipled')
        self.t.links.new(self.p.outputs[0], self.out.inputs[0])
        self.co = self.n('ShaderNodeTexCoord').outputs['Object']

    def n(self, typ, **kw):
        nd = self.t.nodes.new(typ)
        for k, v in kw.items():
            setattr(nd, k, v)
        return nd

    def link(self, a, b):
        if isinstance(a, bpy.types.NodeSocket):
            self.t.links.new(a, b)
        else:
            b.default_value = a

    def math(self, op, a, b=0.0, c=None, clamp=False):
        nd = self.n('ShaderNodeMath', operation=op, use_clamp=clamp)
        self.link(a, nd.inputs[0])
        self.link(b, nd.inputs[1])
        if c is not None:
            self.link(c, nd.inputs[2])
        return nd.outputs[0]

    def scale(self, s, src=None):
        nd = self.n('ShaderNodeMapping')
        nd.inputs['Scale'].default_value = s
        self.t.links.new(src or self.co, nd.inputs[0])
        return nd.outputs[0]

    def noise(self, scale, detail=4, rough=.55, vec=None, dist=0.0):
        nd = self.n('ShaderNodeTexNoise')
        self.t.links.new(vec or self.co, nd.inputs['Vector'])
        nd.inputs['Scale'].default_value = scale
        nd.inputs['Detail'].default_value = detail
        nd.inputs['Roughness'].default_value = rough
        nd.inputs['Distortion'].default_value = dist
        return nd.outputs[0]

    def ramp(self, x, a, b, y0=0.0, y1=1.0):
        nd = self.n('ShaderNodeMapRange', interpolation_type='SMOOTHSTEP')
        for i, v in enumerate((x, a, b, y0, y1)):
            self.link(v, nd.inputs[i])
        return nd.outputs[0]

    def mix(self, f, a, b):
        nd = self.n('ShaderNodeMix', data_type='RGBA')
        self.link(f, nd.inputs[0])
        self.link(a, nd.inputs[6])
        self.link(b, nd.inputs[7])
        return nd.outputs[2]

    def xyz(self):
        nd = self.n('ShaderNodeSeparateXYZ')
        self.t.links.new(self.co, nd.inputs[0])
        return nd.outputs

    def set(self, **kw):
        names = dict(col='Base Color', rough='Roughness', metal='Metallic', coat='Coat Weight', spec='Specular IOR Level',
                     alpha='Alpha', emit='Emission Color', power='Emission Strength', sheen='Sheen Weight')
        for k, v in kw.items():
            self.link(v, self.p.inputs[names[k]])

    def surface(self, bevel=0.012, bump=None, strength=.3, dist=.01):
        """rounded edges, then bump"""
        nm = None
        if bevel:
            b = self.n('ShaderNodeBevel', samples=4)
            b.inputs[0].default_value = bevel
            nm = b.outputs[0]
        if bump is not None:
            u = self.n('ShaderNodeBump')
            u.inputs['Strength'].default_value = strength
            u.inputs['Distance'].default_value = dist
            self.t.links.new(bump, u.inputs['Height'])
            if nm:
                self.t.links.new(nm, u.inputs['Normal'])
            nm = u.outputs[0]
        self.t.links.new(nm, self.p.inputs['Normal'])


HULLS = {'red': (.235, .0105, .0045, 1), 'blue': (.012, .055, .16, 1), 'white': (.72, .73, .72, 1)}


def materials(hull):
    M = {}
    dim = lambda c, f: tuple(v * f for v in c[:3]) + (1,)
    # hull: paint, wet and streaked low down, scum and scratches at the waterline, salt above it, rust runs from fittings
    k = Nodes('ctv_hull')
    x, y, z = k.xyz()
    streak = k.noise(1.0, 5, .6, k.scale((1.6, 1.6, .22)))
    fine, big = k.noise(9.0, 5, .65), k.noise(.7, 3)
    zz = k.math('ADD', z, k.math('MULTIPLY', k.math('SUBTRACT', big, .5), .25))
    wet = k.ramp(k.math('ADD', zz, k.math('MULTIPLY', k.math('SUBTRACT', streak, .5), 2.6)), 1.5, .7)
    # faded and chalky under the deck edge, dark and wet towards the water
    H = HULLS[hull]
    chalk = k.math('MULTIPLY', k.ramp(k.math('ADD', z, k.math('MULTIPLY', k.math('SUBTRACT', streak, .5), 1.4)), 1.1, 2.3), .55)
    paint = k.mix(chalk, H, tuple(v * .92 + .055 for v in H[:3]) + (1,))
    paint = k.mix(k.ramp(k.math('ADD', zz, k.math('MULTIPLY', k.math('SUBTRACT', streak, .5), 1.6)), 1.25, .45, 0, .68), paint, dim(H, .30))
    paint = k.mix(k.ramp(streak, .5, .78, 0, .45), paint, dim(H, .40))
    paint = k.mix(k.math('MULTIPLY', k.ramp(fine, .56, .72, 0, .8), k.ramp(zz, 1.1, .3)), paint, (.30, .30, .27, 1))
    paint = k.mix(k.ramp(k.noise(1.0, 6, .7, k.scale((.5, .5, 5))), .64, .70, 0, .65), paint, (.36, .36, .35, 1))
    lick = k.math('ADD', z, k.math('ADD', k.math('MULTIPLY', k.math('SUBTRACT', k.noise(.8, 4, .6), .5), 1.1), k.math('MULTIPLY', k.math('SUBTRACT', streak, .5), .5)))      # how high the last waves have wetted it
    paint = k.mix(k.ramp(lick, 1.02, .92, 0, .72), paint, dim(H, .13))
    runs = k.math('MULTIPLY', k.ramp(k.noise(1.0, 4, .6, k.scale((5, 5, .16))), .62, .74), k.ramp(k.noise(1.3, 3), .45, .65))
    paint = k.mix(k.math('MULTIPLY', runs, .6), paint, (.16, .055, .018, 1))
    salt = k.math('MULTIPLY', k.ramp(k.noise(4, 9, .75), .52, .75), k.math('MULTIPLY', k.ramp(zz, .5, 1.1), k.ramp(zz, 2.3, 1.4)))
    paint = k.mix(k.math('MULTIPLY', salt, .13), paint, (.55, .55, .53, 1))
    # scraped by landings and quays: bow and the bulge of the sides
    scr = k.ramp(k.noise(1.0, 9, .8, k.scale((2.2, 2.2, 26))), .56, .70)
    where = k.math('MAXIMUM', k.math('MULTIPLY', k.ramp(x, 11.4, 12.9), .75), k.math('MULTIPLY', k.ramp(k.noise(.9, 4, .6), .54, .70), .30))
    paint = k.mix(k.math('MULTIPLY', scr, k.math('MULTIPLY', where, k.ramp(z, .5, .9))), paint, (.33, .30, .28, 1))
    line = k.math('ADD', z, k.math('MULTIPLY', k.math('SUBTRACT', big, .5), .05))
    boot = k.mix(k.ramp(fine, .4, .7), (.018, .019, .02, 1), (.05, .055, .035, 1))
    boot = k.mix(k.math('MULTIPLY', k.ramp(k.noise(3.5, 6, .7), .52, .66, 0, .75), k.ramp(z, .15, .45)), boot, (.34, .34, .32, 1))
    k.set(col=k.mix(k.ramp(line, .475, .465), paint, boot), rough=k.mix(wet, (.38, .38, .38, 1), (.09, .09, .09, 1)), coat=.25)
    # plates pulled in a little between the frames behind them
    fr = k.math('POWER', k.math('ABSOLUTE', k.math('SINE', k.math('MULTIPLY', x, PI / .8))), .5)
    k.surface(.02, k.math('ADD', big, k.math('MULTIPLY', fr, .22)), .30, .05)
    M['hull'] = k.m

    def rnd(k):                                                          # every piece a little different
        return k.n('ShaderNodeObjectInfo').outputs['Random']

    def metal(name, col, rough, bev=.004, grain=(1, 1, .15), stain=None):
        k = Nodes('ctv_' + name)
        a, b = k.noise(2.2, 4), k.noise(30, 3, .6, k.scale(grain))
        c = k.mix(k.ramp(a, .35, .7), col, dim(col, .72))
        c = k.mix(k.math('MULTIPLY', rnd(k), .30), c, dim(col, .60))
        if stain:
            c = k.mix(k.ramp(k.noise(7, 6, .7), .55, .68, 0, .8), c, stain)
        r = k.math('ADD', rough, k.math('MULTIPLY', k.math('SUBTRACT', b, .5), .3))
        k.set(col=c, metal=1.0 if not stain else k.ramp(k.noise(7, 6, .7), .55, .68, 1, .1), rough=r)
        k.surface(bev, a, .1)
        M[name] = k.m
    metal('alu', (.56, .57, .58, 1), .38)
    metal('rail', (.62, .63, .64, 1), .33, 0)
    metal('weld', (.50, .51, .52, 1), .5, 0, (1, 1, 1))
    metal('steel', (.38, .38, .37, 1), .42, 0, stain=(.20, .075, .025, 1))
    metal('chrome', (.72, .72, .73, 1), .10, 0)
    metal('brass', (.62, .56, .40, 1), .35, .002)
    metal('zinc', (.42, .43, .44, 1), .7, .01, stain=(.55, .55, .52, 1))

    # painted superstructure: rain streaks, salt, slightly wavy plate
    k = Nodes('ctv_white')
    st, gr = k.noise(1.0, 5, .6, k.scale((3, 3, .3))), k.noise(1.4, 4)
    x, y, z = k.xyz()
    fr = k.math('POWER', k.math('ABSOLUTE', k.math('SINE', k.math('MULTIPLY', k.math('ADD', x, y), PI / .8))), .5)
    wave = k.math('ADD', k.noise(1.1, 1, .5, k.scale((1, 1, .8))), k.math('MULTIPLY', fr, .2))
    c = k.mix(k.ramp(st, .52, .8, 0, .55), (.70, .71, .70, 1), (.44, .42, .37, 1))
    c = k.mix(k.math('MULTIPLY', k.ramp(k.noise(1.0, 4, .6, k.scale((9, 9, .4))), .66, .78), .45), c, (.30, .15, .06, 1))
    k.set(col=c, rough=k.ramp(gr, .3, .7, .24, .5), coat=.15)
    k.surface(.015, wave, .25, .03)
    M['white'] = k.m

    def paint_(name, col, rough=.42, bev=.008, wear=.5, under=(.23, .22, .21, 1)):
        k = Nodes('ctv_' + name)
        a, b = k.noise(2.5, 5), k.noise(12, 5, .7)
        c = k.mix(k.ramp(a, .4, .75, 0, .5), col, dim(col, .55))
        c = k.mix(k.math('MULTIPLY', rnd(k), .25), c, dim(col, .5))
        chip = k.math('MULTIPLY', k.ramp(k.noise(38, 6, .75), .62, .66), k.ramp(k.noise(3.3, 4, .6), .48, .62))
        grime = k.math('MULTIPLY', k.ramp(k.noise(1.0, 6, .7, k.scale((14, 14, 2.5))), .50, .78), .5)
        c = k.mix(k.math('MULTIPLY', grime, min(1, wear * 1.6)), c, dim(col, .22))
        c = k.mix(k.math('MULTIPLY', k.math('MAXIMUM', k.ramp(b, .63, .69), chip), wear), c, under)
        r = k.math('ADD', k.ramp(a, .3, .7, rough - .1, rough + .15), k.math('MULTIPLY', k.math('SUBTRACT', k.noise(90, 3, .6), .5), .25))
        k.set(col=c, rough=r)
        k.surface(bev, k.math('SUBTRACT', b, k.math('MULTIPLY', chip, .6)), .14, .004)
        M[name] = k.m
    paint_('yellow', (.72, .36, .015, 1))
    paint_('orange', (.62, .10, .010, 1), .5)
    paint_('box', (.035, .11, .20, 1), .5, wear=.8, under=(.20, .09, .04, 1))
    paint_('grey', (.20, .215, .22, 1), .5)
    paint_('dark', (.022, .024, .026, 1), .45, wear=.15)
    paint_('red', (.38, .02, .012, 1), .4, wear=.2)
    paint_('green', (.02, .10, .05, 1), .4, wear=.3)
    paint_('raft', (.78, .78, .75, 1), .3, wear=.1)
    paint_('primer', (.42, .43, .40, 1), .6, wear=.2)
    paint_('lag', (.50, .50, .47, 1), .75, 0, .3)
    paint_('seat', (.030, .040, .060, 1), .6, .01, .05)
    paint_('floor', (.07, .08, .10, 1), .9, 0, .1)
    paint_('retro', (.62, .63, .63, 1), .35, 0, .1)
    paint_('wood', (.30, .19, .10, 1), .8, .004, .3, (.16, .13, .10, 1))
    paint_('mark', (.75, .75, .73, 1), .5, 0, .35, (.30, .05, .03, 1))

    # non-slip deck: grit, worn walkways, puddles, painted lanes
    k = Nodes('ctv_deck')
    x, y, z = k.xyz()
    grit, wear = k.noise(140, 2, .7), k.noise(.9, 6, .65, dist=.6)
    pud = k.ramp(k.noise(.55, 4, .5, dist=.4), .53, .60)
    c = k.mix(k.ramp(wear, .40, .68), (.105, .125, .125, 1), (.19, .195, .185, 1))
    c = k.mix(k.math('MULTIPLY', rnd(k), .22), c, (.07, .08, .08, 1))
    c = k.mix(k.ramp(k.noise(3.5, 6, .75), .62, .70, 0, .7), c, (.33, .33, .32, 1))
    c = k.mix(k.math('MULTIPLY', k.ramp(k.noise(2.1, 5, .7), .60, .72), .5), c, (.17, .085, .04, 1))
    lane = k.math('MULTIPLY', k.math('LESS_THAN', k.math('ABSOLUTE', k.math('SUBTRACT', k.math('ABSOLUTE', y), 1.05)), .05), k.math('GREATER_THAN', x, 4.4))
    c = k.mix(k.math('MULTIPLY', lane, k.ramp(wear, .66, .5)), c, (.62, .40, .03, 1))
    c = k.mix(k.math('MULTIPLY', pud, .55), c, (.035, .042, .045, 1))
    # walked through to the metal on the way to the bow
    path = k.math('MULTIPLY', k.ramp(k.math('ABSOLUTE', y), 1.5, .3), k.ramp(x, 8.5, 11))
    spots = k.ramp(k.math('ADD', k.noise(22, 9, .78), k.math('MULTIPLY', k.noise(2.2, 4, .6), .35)), .735, .80)
    drag = k.ramp(k.math('ADD', k.noise(1.0, 8, .75, k.scale((3, 55, 1))), k.math('MULTIPLY', k.noise(1.7, 3), .25)), .72, .80)
    bare = k.math('MULTIPLY', k.math('MAXIMUM', spots, k.math('MULTIPLY', drag, .7)), k.math('ADD', k.math('MULTIPLY', path, .75), k.math('MULTIPLY', k.ramp(x, 5, 9), .22)))
    bare = k.math('MULTIPLY', bare, k.math('SUBTRACT', 1, pud))
    c = k.mix(bare, c, (.40, .40, .39, 1))
    k.set(col=c, metal=k.math('MULTIPLY', bare, .85), rough=k.mix(bare, k.mix(pud, (.78, .78, .78, 1), (.10, .10, .10, 1)), (.38, .38, .38, 1)))
    k.surface(0, k.math('MULTIPLY', grit, k.math('SUBTRACT', 1, pud)), .35, .004)
    M['deck'] = k.m

    for name, lo, hi, amt in (('rubber', (.012, .012, .013, 1), (.085, .083, .078, 1), .7), ('worn', (.020, .020, .020, 1), (.19, .185, .175, 1), .9)):
        k = Nodes('ctv_' + name)                                         # worn: scuffed grey where the landings rub
        a, b = k.noise(3, 6, .7), k.noise(40, 3)
        x, y, z = k.xyz()
        c = k.mix(k.ramp(a, .45, .72, 0, amt), lo, hi)
        c = k.mix(k.math('MULTIPLY', rnd(k), .4), c, (.03, .03, .029, 1))
        rub = k.ramp(k.noise(1.0, 7, .72, k.scale((18, 22, 1.8))), .52, .66)
        if name == 'worn':
            c = k.mix(k.math('MULTIPLY', rub, k.ramp(x, .20, .28, 0, .7)), c, (.26, .25, .23, 1))
        cut = k.ramp(k.math('ABSOLUTE', k.math('SUBTRACT', k.noise(6, 4, .6, k.scale((1, .35, 1))), .5)), .010, 0)
        k.set(col=c, rough=k.ramp(a, .3, .7, .45, .8))
        k.surface(.012, k.math('SUBTRACT', b, k.math('MULTIPLY', cut, .8)), .35, .004)
        M[name] = k.m

    # glass that lets the light in: clear with a tint, mirror by angle on the outer face, a film of dried salt
    k = Nodes('ctv_glass')
    tr = k.n('ShaderNodeBsdfTransparent')
    tr.inputs[0].default_value = (.62, .70, .69, 1)
    gl = k.n('ShaderNodeBsdfGlossy')
    gl.inputs['Color'].default_value = (.95, .97, 1, 1)
    gl.inputs['Roughness'].default_value = .02
    k.t.links.new(k.ramp(k.noise(3, 5, .7), .45, .8, .015, .12), gl.inputs['Roughness'])
    fr = k.n('ShaderNodeFresnel')
    fr.inputs[0].default_value = 1.55
    geo = k.n('ShaderNodeNewGeometry').outputs['Backfacing']
    f = k.math('MULTIPLY', k.math('MULTIPLY', fr.outputs[0], 1.6), k.math('SUBTRACT', 1, geo), clamp=True)
    mx = k.n('ShaderNodeMixShader')
    for a, b in ((f, mx.inputs[0]), (tr.outputs[0], mx.inputs[1]), (gl.outputs[0], mx.inputs[2])):
        k.t.links.new(a, b)
    df = k.n('ShaderNodeBsdfDiffuse')
    df.inputs[0].default_value = (.6, .6, .58, 1)
    m2 = k.n('ShaderNodeMixShader')
    k.t.links.new(k.ramp(k.noise(2.4, 8, .75), .50, .85, .0, .16), m2.inputs[0])
    k.t.links.new(mx.outputs[0], m2.inputs[1])
    k.t.links.new(df.outputs[0], m2.inputs[2])
    k.t.links.new(m2.outputs[0], k.out.inputs[0])
    M['glass'] = k.m

    for name, col, pw in (('lamp', (1, .86, .66, 1), 5), ('port', (1, .03, .02, 1), 8), ('stbd', (.02, 1, .25, 1), 8), ('screen', (.05, .22, .32, 1), 1.2), ('lens', (.6, .62, .62, 1), 0)):
        k = Nodes('ctv_' + name)
        k.set(col=col, emit=col, power=pw, rough=.12)
        M[name] = k.m
    for name, c1, c2 in (('rope', (.09, .15, .19, 1), (.34, .33, .27, 1)), ('cord', (.45, .10, .02, 1), (.30, .20, .10, 1))):
        k = Nodes('ctv_' + name)
        a = k.noise(60, 2)
        k.set(col=k.mix(a, c1, c2), rough=.9, sheen=.3)
        k.surface(0, a, .6, .004)
        M[name] = k.m
    return M


def foam_material():
    """Foam on water: solid where the water is churned, torn into threads as it ages, with paler water full of air
    under it. Vertex attribute 'foam' is the amount."""
    k = Nodes('ctv_foam')
    at = k.n('ShaderNodeAttribute', attribute_name='foam').outputs['Fac']

    def warp(src, scale, amp):
        w = k.n('ShaderNodeTexNoise')
        w.inputs['Scale'].default_value = scale
        w.inputs['Detail'].default_value = 5
        k.t.links.new(src, w.inputs['Vector'])
        c = k.n('ShaderNodeVectorMath', operation='SUBTRACT')
        k.t.links.new(w.outputs[1], c.inputs[0])
        c.inputs[1].default_value = (.5, .5, .5)
        a = k.n('ShaderNodeVectorMath', operation='MULTIPLY_ADD')
        k.t.links.new(c.outputs[0], a.inputs[0])
        a.inputs[1].default_value = (amp, amp, 0)
        k.t.links.new(src, a.inputs[2])
        return a.outputs[0]
    v = warp(warp(k.scale((.62, 1.0, 1.0)), .22, 5.0), 1.3, 1.1)
    n1, n2 = k.noise(.38, 10, .60, v), k.noise(2.6, 8, .68, v)

    def thread(scale, w):                                                # thin winding lines: where noise passes its middle
        n = k.noise(scale, 5, .58, v)
        return k.ramp(k.math('ABSOLUTE', k.math('SUBTRACT', n, .5)), w, 0)
    th = k.math('MAXIMUM', thread(.75, .035), k.math('MULTIPLY', thread(1.9, .045), .75))
    f = k.math('ADD', k.math('MULTIPLY', k.ramp(n1, .28, .72), .62), k.math('MULTIPLY', k.ramp(n2, .25, .75), .40))
    f = k.math('SUBTRACT', f, k.math('MULTIPLY', th, .22))
    d = k.math('SUBTRACT', at, f)
    white = k.math('MULTIPLY', k.ramp(d, -.05, .22), k.ramp(at, .02, .12))
    air = k.math('MULTIPLY', k.ramp(k.math('ADD', at, k.math('MULTIPLY', k.math('SUBTRACT', n1, .5), .5)), .05, .75), .55)
    k.set(col=k.mix(white, (.045, .15, .165, 1), k.mix(n2, (.62, .67, .69, 1), (.86, .88, .88, 1))),
          rough=k.mix(white, (.12, .12, .12, 1), (.7, .7, .7, 1)),
          alpha=k.math('MAXIMUM', k.math('MULTIPLY', white, .96), air), spec=.4)
    k.surface(0, k.math('ADD', k.math('MULTIPLY', n2, white), k.math('MULTIPLY', n1, .6)), .9, .12)
    return k.m


# ---------------------------------------------------------------- lines of the hull
def half_deck(x):
    return 4.42 if x < 4 else 4.42 - 1.42 * ((x - 4) / 9.3) ** 2.3


def sheer(x):
    return 2.35 if x < 2 else 2.35 + .42 * ((x - 2) / 11.3) ** 2


def hull_ring(x):
    """section, port sheer down the outside, round the demihull, along the tunnel roof, mirrored (27 points)"""
    f = 1.0 if x < 2 else max(0.0, 1 - ((x - 2) / 11.3) ** 2.2) ** .75
    yd, zs = half_deck(x), sheer(x)
    yc = 3.02 - .55 * max(0, (x - 6) / 7.3) ** 2
    zk = -1.5 + (.5 * ((-8 - x) / 5.5) ** 1.5 if x < -8 else 0) + (.5 * ((x - 8) / 5.3) ** 2 if x > 8 else 0)
    zc = -.15 + 1.35 * max(0, (x + 2) / 15.3) ** 2.2
    b = 1.28 * f + .03
    tun = 1.05 + .75 * max(0, (x - 7) / 6.3) ** 2
    out = yc + b
    kn = zs - .62
    pts = [(yd, zs - .012), (yd - .03, zs - .28), (max(out, yd - .16 - .55 * (1 - f)), kn), ((max(out, yd - .3) + out) / 2 - .15 * (1 - f), (kn + zc) / 2),
           (out, zc), (yc + b * .82, zc - .16), (yc + b * .3, (zk + zc) / 2 - .35), (yc, zk),
           (yc - b * .3, (zk + zc) / 2 - .35), (yc - b * .82, min(zc - .16, tun - .4)), (yc - b, min(zc, tun - .3)), (yc - b - .12, tun - .12), (yc - b - .45, tun), (0, tun)]
    g = max(0, (x - 7.5) / 5.8) ** 1.5
    ring = [Vector((x + (z - zs) * .42 * g, y, z)) for y, z in pts]
    return ring + [Vector((p.x, -p.y, p.z)) for p in reversed(ring[:-1])]


def side(x, z):
    """half breadth of the outer hull side at height z"""
    r = hull_ring(x)[:8]
    for a, b in zip(r, r[1:]):
        if b.z <= z <= a.z:
            return b.y + (a.y - b.y) * (z - b.z) / (a.z - b.z)
    return r[0].y if z > r[0].z else r[-1].y


def inward(ring, d):
    """the open section moved inwards by d"""
    out = []
    for i, p in enumerate(ring):
        a, b = ring[max(i - 1, 0)], ring[min(i + 1, len(ring) - 1)]
        t = (b - a)
        n = Vector((0, t.z, -t.y)).normalized()                            # port sheer to keel to starboard: inside is on this side
        out.append(p + n * d)
    return out


XS = [-13.3, -12, -10, -8, -6, -4, -2, 0, 2, 3.5, 5, 6.5, 8, 9, 10, 10.8, 11.5, 12.1, 12.6, 13, 13.3]
HATCHES = [(-12.35, 2.75, 0), (-12.35, -2.75, 0), (-8.6, 2.75, 0), (-8.6, -2.75, 1), (4.25, -2.2, 0), (4.25, 1.5, 0), (11.05, 2.0, 1), (11.05, -2.0, 0)]
HH = .36                                                                 # half the opening


def hull(K):
    rings = [hull_ring(x) for x in XS]
    thin = lambda x: .03 if x < 9 else .012
    ins = [inward(r, thin(x)) for r, x in zip(rings, XS)]
    for name, a, b in (('port hull shell', 0, 13), ('tunnel roof plating', 12, 15), ('starboard hull shell', 14, 27)):
        K.skin(f'hull:{name}', [r[a:b] for r in rings], [r[a:b] for r in ins])
    for i, x, nm, dx in ((0, -13.3, 'transom', -.02), (len(XS) - 1, 13.3, 'bow plate', .02)):
        r = rings[i]
        top = r[0].z
        for a, b, s in ((0, 13, 'port'), (14, 27, 'starboard')):
            q = r[a:b]
            e = q[-1] if a == 0 else q[0]
            c = Vector((r[0].x, e.y, top))
            K.extrude(f'hull:{s} {nm}', (q + [c]) if a == 0 else ([c] + q), (dx, 0, 0))
        a, b = r[12], r[14]
        K.extrude(f'hull:middle {nm}', [a, b, Vector((r[0].x, b.y, top)), Vector((r[0].x, a.y, top))], (dx, 0, 0))
    # weld seams: round the hull and along the knuckle and chine
    for x in (-12, -10, -8, -6, -4, -2, 0, 2, 4, 6, 8):
        r = hull_ring(x)
        for s, q in (('port', r[1:13]), ('starboard', r[14:26])):
            K.tube('weld:hull butt weld', [p - (inward(q, .004)[i] - p) * 0 for i, p in enumerate(q)], .005, 6)
    for j in (2, 4):
        for s in (1, -1):
            K.tube('weld:hull seam weld', [Vector((r[j].x, s * r[j].y, r[j].z)) for r in rings[:-2]], .007, 6)
    # inside: web frames, bulkheads, longitudinals, deck beams
    x = -12.9
    n = 0
    while x < 11.2:
        r = hull_ring(x)
        top = Vector((x, 0, sheer(x) - .06))
        for s in (1, -1):
            q = inward(r, .035)[0:13]
            q = q + [Vector((q[-1].x, q[-1].y, top.z)), Vector((q[0].x, q[0].y, top.z))][:1]
            q[0] = Vector((q[0].x, q[0].y, top.z))
            c = Vector((x, sum(p.y for p in q) / len(q), sum(p.z for p in q) / len(q)))
            inner = [p + (c - p).normalized() * min(.15, (c - p).length * .4) for p in q]
            m = lambda L: [Vector((p.x, s * p.y, p.z)) for p in L]
            if n % 8 == 4:
                K.extrude('primer:watertight bulkhead', m(q), (.010, 0, 0))
            else:
                K.annulus('primer:web frame', m(q), m(inner), (.012, 0, 0))
        w = half_deck(x) - .10
        K.box('primer:deck beam', (x + .006, 0, sheer(x) - .10), (.012, 2 * w, .15), .002)
        K.box('primer:deck beam flange', (x + .006, 0, sheer(x) - .18), (.09, 2 * w - .1, .010), .002)
        x += .8
        n += 1
    for y in [s * (.3 + .5 * i) for i in range(9) for s in (1, -1)]:
        for a, b in ((-13.2, -6.5), (-6.5, .5), (.5, 4.0)):
            if any(abs(abs(y) - abs(hy)) < HH + .02 and a < hx < b for hx, hy, _ in HATCHES):
                continue
            K.box('primer:deck stringer', ((a + b) / 2, y, 2.35 - .045), (b - a - .03, .010, .060), .002)
    for s in (1, -1):
        for j, zt in ((5, 0), (6, 0), (8, 0)):
            K.tube('primer:bottom longitudinal', [Vector((p.x, s * p.y, p.z + .06)) for p in [inward(r, .05)[j] for r in rings[:12]]], .022, 6)


def anodes_and_marks(K):
    for s in (1, -1):
        for x in (-12.2, -9.5, -6.5, -3.5, -.5, 2.5, 5.5):
            for z in (-.42,):
                y = side(x, z) + .03
                K.box('zinc:hull anode', (x, s * y, z), (.36, .045, .085), .018)
                for d in (-.21, .21):
                    K.box('steel:anode strap', (x + d, s * (y - .012), z), (.09, .012, .035), .003)
                    K.bolt((x + d, s * (y - .006), z), (0, s, 0), .010, 'anode bolt')
    segs = {'0': 'abcdef', '1': 'bc', '2': 'abged', '4': 'fgbc', '6': 'afgedc', '8': 'abcdefg'}
    pos = dict(a=(0, .10, 1), g=(0, .05, 1), d=(0, 0, 1), f=(-.025, .075, 0), b=(.025, .075, 0), e=(-.025, .025, 0), c=(.025, .025, 0))
    for s in (1, -1):
        for x in (-12.6, -1.8, 7.0):
            for txt, z in (('6', .56), ('8', .76), ('10', .96), ('12', 1.16)):
                for n, ch in enumerate(txt):
                    for g in segs[ch]:
                        u, v, flat = pos[g]
                        px = x - s * (n * .085 + u)
                        a = Vector((0, side(px, z + v + .05) - side(px, z + v - .05), .1)).normalized()
                        R = Matrix((X, Vector((0, a.z, -a.y)), Vector((0, a.y, a.z)))).transposed()
                        if s < 0:
                            R = Matrix.Scale(-1, 3, Y) @ R
                        K.box('mark:draught mark stroke', (px, s * (side(px, z + v) + .002), z + v), (.058 if flat else .013, .006, .013 if flat else .058), .001, R)


# ---------------------------------------------------------------- deck
def deck(K):
    xs = [-13.3, -12.9, -11.8, -10.4, -9.1, -8.1, -7.05, -5.5, -4, -2.5, -1, .5, 2, 3.5, 5.0, 6.4, 7.8, 9.2, 10.4, 11.7, 12.6, 13.28]
    ys = [-1.0, -.62, -.36, -.12, .12, .36, .62, 1.0]
    for i, (a, b) in enumerate(zip(xs, xs[1:])):
        for j, (p, q) in enumerate(zip(ys, ys[1:])):
            y = lambda x, t: (p + (q - p) * t) * half_deck(x)
            g = .003

            def fn(u, v, d):
                x = a + g + (b - a - 2 * g) * u
                yy = y(x, v)
                yy += g if v == 0 else (-g if v == 1 else 0)
                return Vector((x, yy, sheer(x) - d))
            holes = []
            mx = (a + b) / 2
            for hx, hy, _ in HATCHES:
                if a < hx < b and p < hy / half_deck(hx) < q:
                    w = lambda yy: (yy / half_deck(hx) - p) / (q - p)
                    holes.append(((hx - HH - a) / (b - a), (hx + HH - a) / (b - a), w(hy - HH), w(hy + HH)))
            K.slab('deck:deck plate', fn, [0, .25, .5, .75, 1], [0, .5, 1], .010, holes)
        w = half_deck(b)
        if i < len(xs) - 2:
            K.tube('deck:deck butt weld', [(b, w * t, sheer(b) + .001) for t in (-.985, -.5, 0, .5, .985)], .005, 5)
    for t in ys[1:-1]:
        K.tube('deck:deck seam weld', [(x, t * half_deck(x), sheer(x) + .001) for x in xs], .005, 5)
    for hx, hy, op in HATCHES:
        hatch(K, hx, hy, op)
    # lashing pots let into the cargo deck, with their cross bars
    for x in (5.2, 6.6, 8.0, 9.4, 10.6):
        for y in (-2.7, -1.35, 0, 1.35, 2.7):
            if any(abs(x - hx) < .6 and abs(y - hy) < .6 for hx, hy, _ in HATCHES):
                continue
            z = sheer(x)
            with K.at(move(x, y, z)):
                K.put('pot', lashing_pot, Matrix())
    # lashing rings along the edge
    for s in (1, -1):
        for x in (4.6, 6.1, 7.6, 9.1, 10.6):
            K.put('dring', lashing_ring, frame((x, s * (half_deck(x) - .55), sheer(x) + .001)) @ turn(90 * s))
        for x in (-11.5, -9.6, -7.6):
            K.put('dring', lashing_ring, frame((x, s * 3.75, 2.351)) @ turn(90 * s))
    # drains at the deck edge with their gratings, and pipes over the side
    for s in (1, -1):
        for x in (-12.7, -10.2, -7.9, -5.2, -2.4, .4, 3.2, 5.6, 8.3, 10.2):
            y, z = half_deck(x) - .27, sheer(x)
            K.flange('alu:deck drain rim', (x, s * y, z + .003), Z, .052, .078, .008, 18)
            for d in (-.03, -.01, .01, .03):
                K.box('alu:deck drain bar', (x + d, s * y, z + .001), (.007, 2 * math.sqrt(.053 ** 2 - d * d), .007), .001)
            K.cyl('dark:deck drain pipe', (x, s * y, z - .30), (x, s * y, z - .012), .050, 12)
            K.cyl('alu:drain outlet', (x, s * (side(x, z - .42) - .05), z - .42), (x, s * (side(x, z - .42) + .035), z - .44), .036, 12)
    # mooring: bollards, cleats, fairleads
    for s in (1, -1):
        for x in (-12.2, 3.9, 11.1):
            K.put('bollard', bollard, move(x, s * (half_deck(x) - .40), sheer(x)))
        for x in (-10.6, -4.0, 1.0, 7.4):
            K.put('cleat', cleat, move(x, s * (half_deck(x) - .33), sheer(x)))
        for x in (-12.9, -.8, 9.6):
            M = move(x, s * (half_deck(x) - .10), sheer(x))
            K.put('fairlead', fairlead, M)
    # hazard edges
    for i in range(16):
        K.box('yellow:hazard strip' if i % 2 else 'dark:hazard strip', (-13.12, (i - 7.5) * .22, 2.353), (.12, .218, .006), .001)
    # coils of rope, laid in three strands
    rnd = random.Random(4)
    for x, y, R, turns, r in ((-10.0, 3.62, .30, 5, .020), (-10.0, -3.62, .30, 4, .020), (10.0, 2.95, .25, 4, .018), (9.9, -3.1, .25, 5, .018)):
        pts = []
        for i in range(turns * 20):
            a = 2 * PI * i / 20
            lay = int(i / 20)
            rr = R - .018 * (lay % 2) + .035 * math.sin(3 * a + lay) * rnd.random()     # thrown down, not wound
            pts.append((x + rr * math.cos(a) * 1.15 + .035 * math.sin(lay * 2.4), y + rr * math.sin(a) + .03 * math.cos(lay * 1.7), sheer(x) + r * 1.1 + r * 1.6 * i / 20))
        pts += [(x + R + .25, y - .1, sheer(x) + r * 2), (x + R + .65, y - .30, sheer(x) + r * 1.2), (x + R + .95, y - .15, sheer(x) + r * 1.2)]
        K.rope(pts, r)
        K.tube('rope:rope whipping', [Vector(pts[-1]) - Vector((.06, -.03, 0)), Vector(pts[-1])], r * 1.15, 8)
    # line made fast to the bollards
    for s in (1, -1):
        x, y, z = -12.2, s * 4.02, 2.35
        pts = []
        for i in range(33):
            a = 2 * PI * i / 16
            cx = .18 * math.cos(a)
            pts.append((x + (.18 + .085) * math.cos(a) * 1.02, y + .085 * math.sin(a) * (1 if math.cos(a) > 0 else -1) * 1.1, z + .09 + .05 * i / 16))
        K.rope(pts, .017)


def lashing_pot(K):
    K.ring('alu:lashing pot', (0, 0, 0), Z, [(.004, .072), (.004, .098), (-.03, .098), (-.06, .06), (-.075, 0.012), (-.068, .006), (-.054, .05), (-.028, .072)], 18)
    K.cyl('steel:lashing pot cross bar', (-.08, 0, -.008), (.08, 0, -.008), .010, 8)
    K.cyl('steel:lashing pot cross bar', (0, -.08, -.012), (0, .08, -.012), .010, 8)


def lashing_ring(K):
    K.box('alu:lashing ring pad', (0, 0, .006), (.15, .11, .012), .003)
    K.box('alu:lashing ring saddle', (0, 0, .024), (.09, .034, .030), .008)
    K.tube('steel:lashing ring', [(.045 * math.cos(a), .028 + .055 * math.sin(a) + .02, .022 + .006 * math.sin(a)) for a in [2 * PI * i / 16 for i in range(16)]], .0075, 7, True)
    for sx in (-1, 1):
        K.bolt((sx * .06, -.035, .012), Z, .010, 'lashing ring bolt')
        K.bolt((sx * .06, .035, .012), Z, .010, 'lashing ring bolt')


def bollard(K):
    K.box('alu:bollard base plate', (0, 0, .010), (.66, .26, .020), .004)
    for d in (-.18, .18):
        K.lathe('alu:bollard post', (d, 0, .020), Z, [(0, .066), (.30, .062), (.305, .082), (.325, .086), (.340, .078), (.345, .05)], 20)
        K.cyl('alu:bollard horn', (d - .13, 0, .24), (d + .13, 0, .24), .013, 10)
        K.torus('weld:bollard weld', (d, 0, .022), Z, .068, .007, 18, 6)
    for sx in (-1, 0, 1):
        for sy in (-1, 1):
            K.bolt((sx * .29, sy * .10, .020), Z, .016, 'bollard bolt')


def cleat(K):
    K.box('alu:cleat base', (0, 0, .007), (.20, .075, .014), .003)
    for d in (-.05, .05):
        K.lathe('alu:cleat leg', (d, 0, .012), Z, [(0, .020), (.03, .014), (.06, .016)], 10)
    K.tube('alu:cleat horn', [(-.165, 0, .088), (-.12, 0, .082), (-.05, 0, .076), (.05, 0, .076), (.12, 0, .082), (.165, 0, .088)], .015, 10)
    for sx in (-1, 1):
        for sy in (-1, 1):
            K.bolt((sx * .085, sy * .024, .014), Z, .009, 'cleat bolt')


def fairlead(K):
    K.box('alu:fairlead base', (0, 0, .007), (.34, .10, .014), .003)
    for s in (-1, 1):
        K.lathe('steel:fairlead roller', (s * .075, 0, .016), Z, [(0, .036), (.02, .028), (.07, .028), (.09, .036)], 14)
        K.cyl('steel:fairlead roller pin', (s * .075, 0, .01), (s * .075, 0, .125), .009, 8)
        K.box('alu:fairlead cheek', (s * .145, 0, .06), (.02, .08, .10), .004)
        K.bolt((s * .125, 0, .014), Z, .010, 'fairlead bolt')


def hatch(K, x, y, open_):
    """flush deck hatch: coaming, seal, lid on two hinges, four dogs"""
    z = sheer(x)
    o = lambda h, zz, r=.05: [Vector((px, py, zz)) for px, py in rrect(-h, h, -h, h, r, 3)]
    with K.at(move(x, y, z)):
        K.annulus('alu:hatch coaming', o(HH + .015, -.09), o(HH - .004, -.09, .04), (0, 0, .15))
        K.annulus('alu:hatch coaming flange', o(HH + .075, .001), o(HH + .013, .001), (0, 0, .010))
        K.annulus('rubber:hatch seal', o(HH + .012, .060), o(HH - .001, .060, .04), (0, 0, .012))
        for i in range(3):
            for s in (-1, 1):
                K.bolt((s * (HH + .045), -.24 + .24 * i, .011), Z, .009, 'hatch coaming bolt')
        hy = HH + .055                                                    # hinge line on the outboard side
        L = move(0, hy, .085) @ (turn(-104, 'X') if open_ else Matrix()) @ move(0, -hy, 0)
        with K.at(L):
            K.box('alu:hatch lid', (0, 0, .0), (2 * HH + .10, 2 * HH + .10, .012), .004)
            for d in (-.22, 0, .22):
                K.box('alu:hatch lid stiffener', (d, 0, -.022), (.010, 2 * HH - .08, .032), .002)
            K.tube('steel:hatch lifting handle', [(-.07, -.22, .006), (-.07, -.22, .045), (.07, -.22, .045), (.07, -.22, .006)], .007, 8)
            K.plate((.16, .05, .0065), Z, .12, .07, X, 'hatch plate')
            for sx in (-1, 1):
                for sy in (-1, 1):
                    K.put('dog', dog, move(sx * (HH - .06), sy * (HH - .12), .006) @ turn(90 if sx > 0 else -90))
        for sx in (-.22, .22):
            K.cyl('steel:hatch hinge pin', (sx - .06, hy, .085), (sx + .06, hy, .085), .008, 8)
            K.cyl('alu:hatch hinge knuckle', (sx - .045, hy, .085), (sx + .045, hy, .085), .016, 10)
            K.box('alu:hatch hinge leaf', (sx, hy + .012, .045), (.08, .012, .07), .003)
        if open_:
            K.cyl('steel:hatch stay', (HH - .02, -.05, .05), (HH - .02, hy + .10, .50), .008, 8)
            for i in range(7):
                K.cyl('alu:hatch ladder rung', (-.20, -HH + .09, -.25 - .28 * i), (.20, -HH + .09, -.25 - .28 * i), .013, 8)
            for s in (-1, 1):
                K.box('alu:hatch ladder stile', (s * .21, -HH + .09, -1.05), (.014, .05, 2.0), .003)


def dog(K):
    K.lathe('steel:hatch dog spindle', (0, 0, -.05), Z, [(0, .011), (.05, .011), (.051, .024), (.062, .024), (.063, .012), (.085, .012)], 12)
    K.beam('steel:hatch dog lever', (0, 0, .024), (.14, 0, .030), .020, .010, .003)
    K.lathe('rubber:hatch dog grip', (.09, 0, .028), (1, 0, .04), [(0, .010), (.01, .014), (.055, .014), (.065, .009)], 10)
    K.box('steel:hatch dog wedge', (.03, 0, -.045), (.07, .022, .012), .003)


# ---------------------------------------------------------------- rails
def stanchion(K, h=1.1, rows=(.38, .74)):
    K.cyl('rail:stanchion', (0, 0, .010), (0, 0, h - .02), .021, 16, 0)
    K.box('alu:stanchion foot', (0, 0, .006), (.12, .09, .012), .003)
    K.torus('weld:stanchion weld', (0, 0, .013), Z, .022, .005, 12, 5)
    for sx in (-1, 1):
        for sy in (-1, 1):
            K.bolt((sx * .044, sy * .030, .012), Z, .009, 'stanchion bolt')
    K.torus('weld:top rail weld', (0, 0, h - .024), Z, .0205, .0045, 10, 5)
    for r in rows:
        K.lathe('alu:rail boss', (0, 0, r - .022), Z, [(0, .024), (.004, .028), (.040, .028), (.044, .024)], 10)


def rail(K, path, h=1.1, step=1.35, rows=(.38, .74), toe=True):
    pts = [Vector(p) for p in path]
    up = Vector((0, 0, 1))
    K.tube('rail:top rail', [p + up * h for p in pts], .024, 14)
    if pts[-1].x > 9:
        K.wet.append(([p + up * h for p in pts], .024))
        K.wet += [([p + up * r for p in pts], .015) for r in rows]
    for r in rows:
        K.tube('rail:middle rail', [p + up * r for p in pts], .015, 12)
    for i in range(2, len(pts) - 1, 4):                                  # sleeves where two lengths meet
        t = (pts[i + 1] - pts[i - 1]).normalized()
        K.ring('alu:rail sleeve', pts[i] + up * h, t, [(-.06, .0238), (-.06, .0275), (-.055, .0285), (.055, .0285), (.06, .0275), (.06, .0238)], 16)
        for d in (-.035, .035):
            K.bolt(pts[i] + up * (h + .027) + t * d, Z, .005, 'rail sleeve screw')
    if toe:
        for a, b in zip(pts, pts[1:]):
            K.beam('alu:toe board', a + up * .075, b + up * .075, .006, .11, .002)
    L = [0]
    for a, b in zip(pts, pts[1:]):
        L.append(L[-1] + (b - a).length)
    n = max(1, round(L[-1] / step))
    for i in range(n + 1):
        s = L[-1] * i / n
        j = max(k for k in range(len(L) - 1) if L[k] <= s + 1e-6)
        t = pts[j + 1] - pts[j]
        p = pts[j] + t * ((s - L[j]) / t.length)
        K.put(('post', h, rows), lambda k: stanchion(k, h, rows), frame(p, Z, (t.x, t.y, 0)))


def rails(K):
    ed = lambda x, s: (x, s * (half_deck(x) - .10), sheer(x))
    for s in (1, -1):
        rail(K, [ed(-13.10 + i * 1.0, s) for i in range(12)])
        rail(K, [ed(-1.0 + i * 1.0, s) for i in range(6)])
        rail(K, [ed(5.1 + i * 1.0, s) for i in range(5)] + [ed(9.9, s), ed(10.6, s)])
        rail(K, [ed(11.7, s), ed(12.3, s), ed(12.85, s), (12.98, s * 1.9, sheer(12.98)), (12.98, s * 1.05, sheer(12.98))], 1.0, .7, (.34, .66), False)
        rail(K, [(-13.12, s * 4.28, 2.35), (-13.12, s * 3.5, 2.35)], step=.75)
        for a, b in ((-2.1, -1.0), (4.0, 5.1), (10.6, 11.7)):              # gates closed with chains
            p, q = Vector(ed(a, s)), Vector(ed(b, s))
            for h in (1.02, .60):
                sag = lambda t: Vector((0, 0, h - .16 * 4 * t * (1 - t) - .0))
                K.chain([p.lerp(q, t / 10) + sag(t / 10) for t in range(11)], .009, 'gate chain link')
                for e in (p, q):
                    K.torus('steel:gate chain hook', e + Vector((0, 0, h)), Y, .018, .005, 12, 6)
    rail(K, [(-13.12, 1.85, 2.35), (-13.12, -1.85, 2.35)], step=.95)


# ---------------------------------------------------------------- fenders
BOW_FACE = 13.84                                                         # front of the middle row of the bow fender


def fenders(K):
    for s in (1, -1):
        L = [-13.25 + 26.2 * i / 88 for i in range(89)]
        P = [Vector((x, s * (half_deck(x) + .02), sheer(x) - .16)) for x in L]
        for i in range(0, 88, 4):                                        # D profile in lengths, held by flat bars and bolts
            q = [p.copy() for p in P[i:i + 5]]
            q[0] = q[0].lerp(q[1], .03)
            q[-1] = q[-1].lerp(q[-2], .03)
            K.tube('rubber:side fender length', q, .135, 12, rz=.145)
            for h in (.158, -.158):
                K.tube('alu:fender keeper bar', [p + Vector((0, s * .012, h)) for p in q], .016, 6, rz=.010)
        for p in P[1::2]:
            for h in (.150, -.150):
                K.bolt(p + Vector((0, s * .045, h)), (0, s, 0), .013, 'fender bolt')
        K.tube('alu:gunwale bar', [Vector((x, s * (half_deck(x) - .02), sheer(x) + .015)) for x in L[::2]], .030, 8)
        for i in range(0, 60, 6):
            K.tube('rubber:lower rubbing strip', [Vector((x, s * (side(x, sheer(x) - .66) + .02), sheer(x) - .66)) for x in L[i:i + 7]], .06, 8)
        for x in (-11.2, -8.4, -5.6, -.2, 2.8):                          # tyres on chains
            y = half_deck(x) + .22
            K.put('tyre', tyre, frame((x, s * y, 1.22), (0, s, .04)))
            for d in (-.17, .17):
                top = Vector((x + d * 1.3, s * (half_deck(x) - .015), 2.40))
                a, b = Vector((x + d, s * y, 1.52)), Vector((x + d * 1.2, s * (half_deck(x) + .19), 2.14))
                K.chain([a, b, top + Vector((0, s * .10, .02)), top], .011, 'tyre chain link')
                K.box('alu:tyre chain lug', top + Vector((0, -s * .03, 0)), (.03, .07, .07), .006)
                K.tube('steel:tyre shackle', [a + Vector((.02 * math.cos(t), 0, .035 * math.sin(t))) for t in [2 * PI * i / 10 for i in range(10)]], .007, 6, True)
    # bow: beam, back plates, three rows of rubber blocks, each with two straps bolted to the beam
    K.box('dark:bow fender beam', (13.40, 0, 2.2), (.12, 5.9, 1.15), .02)
    for y in [(i - 4.5) * .655 for i in range(10)]:
        K.box('steel:bow fender web', (13.49, y, 2.25), (.16, .014, 1.05), .003)
    for z in (1.70, 2.07, 2.47, 2.80):
        K.box('steel:bow fender shelf', (13.48, 0, z), (.12, 5.9, .012), .003)
    for row, z in enumerate((1.88, 2.27, 2.645)):
        r = .188 if row < 2 else .165
        for i in range(9):
            y = (i - 4) * .655
            m = 'worn' if abs(i - 4) < 3 else 'rubber'
            K.put(('block', row, m), lambda k: bow_block(k, r, m), move(BOW_FACE - .29 - (0 if row == 1 else .035), y, z))


def bow_block(K, r, m='rubber'):
    """rubber block with a round nose, bolted through two deep holes to a steel back plate"""
    D, w = .29, .632
    P = []

    def fn(u, v, d):
        a = PI * (v - .5)
        e = 2 / 2.7
        c, s = abs(math.cos(a)) ** e, math.copysign(abs(math.sin(a)) ** e, math.sin(a))
        b = min(u, w - u)
        k = .022 * (1 - min(b / .030, 1)) ** 2 + d                       # rounded ends
        x = (D - k) * c
        z = (r - k) * s
        return Vector((max(x, .0), u - w / 2, z))
    hole = lambda u: (u - .034, u + .034, .5 - .070, .5 + .070)
    us = [0, .004, .012, .030, .10, .20, w / 2 - .05, w / 2, w / 2 + .05, w - .20, w - .10, w - .030, w - .012, w - .004, w]
    K.slab(f'{m}:bow fender block', fn, us, [i / 28 for i in range(29)], .10, [hole(.16), hole(w - .16)])
    K.box('steel:bow fender back plate', (-.006, 0, 0), (.012, w - .02, 2 * r - .02), .003)
    for y in (.16 - w / 2, w / 2 - .16):
        K.ring('rubber:bow fender sleeve', (D - .004, y, 0), -X, [(0, .036), (-.003, .042), (-.002, .056), (.012, .062), (.10, .062), (.10, .036)], 22)
        K.flange('steel:bow fender washer', (D - .125, y, 0), X, .010, .034, .006, 20)
        K.bolt((D - .122, y, 0), X, .020, 'bow fender bolt')
        K.cyl('steel:bow fender stud', (-.05, y, 0), (D - .13, y, 0), .010, 10, 0)
        for z in (-r * .62, r * .62):
            K.bolt((-.012, y, z), -X, .012, 'bow fender plate bolt')


def tyre(K):
    p = [(-.10, .23), (-.125, .29), (-.125, .40), (-.115, .455), (-.085, .485), (-.05, .490), (-.048, .478), (-.030, .478), (-.028, .492), (.028, .492), (.030, .478), (.048, .478), (.05, .490), (.085, .485), (.115, .455), (.125, .40), (.125, .29), (.10, .23), (.09, .23), (.10, .30), (.095, .41), (.06, .455), (-.06, .455), (-.095, .41), (-.10, .30), (-.09, .23)]
    K.ring('rubber:tyre', (0, 0, 0), Z, [(s, r * .98) for s, r in p], 36)

    def tread(k):
        for i in range(30):
            for h in (-.068, .068):
                with k.at(turn(12 * i + (6 if h > 0 else 0)) @ move(.480, 0, h) @ turn(18 if h > 0 else -18, 'X')):
                    k.box('rubber:block', (0, 0, 0), (.022, .060, .040), .004)
    K.join('rubber:tyre tread', tread)
    K.ring('steel:tyre bead wire', (0, 0, -.105), Z, [(-.006, .225), (.006, .225), (.006, .232), (-.006, .232)], 30)


# ---------------------------------------------------------------- walls with real openings
class Wall:
    """flat plate between four corners p00 p10 p11 p01, u along, v up, in metres; depth goes into the house"""

    def __init__(self, p00, p10, p11, p01, out):
        self.p = [Vector(q) for q in (p00, p10, p11, p01)]
        a, b, c, d = self.p
        self.W, self.H = (b - a).length, ((d + c) / 2 - (a + b) / 2).length
        self.U = ((b - a) + (c - d)).normalized()
        w = (d - a) + (c - b)
        self.V = (w - self.U * w.dot(self.U)).normalized()
        n = self.U.cross(self.V)
        self.N = n if n.dot(Vector(out)) > 0 else -n

    def pt(self, u, v, d=0.0):
        a, b = u / self.W, v / self.H
        p = self.p
        return p[0].lerp(p[1], a).lerp(p[3].lerp(p[2], a), b) - self.N * d

    def ring(self, u0, u1, v0, v1, r, d):
        return [self.pt(u, v, d) for u, v in rrect(u0, u1, v0, v1, r, 4)]

    def M(self, u, v, d=0.0):
        """local frame: x along, y up, z outwards"""
        U = self.U if self.U.cross(self.V).dot(self.N) > 0 else -self.U
        R = Matrix((U, self.V, self.N)).transposed().to_4x4()
        R.translation = self.pt(u, v, d)
        return R


def window(K, w, u0, u1, v0, v1, th=.05, bolts=True, name='window'):
    K.annulus(f'alu:{name} frame', w.ring(u0 - .045, u1 + .045, v0 - .045, v1 + .045, .11, -.014), w.ring(u0 + .012, u1 - .012, v0 + .012, v1 - .012, .075, -.014), w.N * -.020)
    K.annulus(f'rubber:{name} gasket', w.ring(u0 + .014, u1 - .014, v0 + .014, v1 - .014, .075, -.010), w.ring(u0 + .030, u1 - .030, v0 + .030, v1 - .030, .06, -.010), w.N * -.045)
    K.extrude(f'glass:{name} pane', w.ring(u0 + .022, u1 - .022, v0 + .022, v1 - .022, .066, .006), w.N * -.010)
    K.annulus(f'grey:{name} inner trim', w.ring(u0 - .03, u1 + .03, v0 - .03, v1 + .03, .10, th), w.ring(u0 + .02, u1 - .02, v0 + .02, v1 - .02, .07, th), w.N * -.010)
    if bolts:
        L, H = u1 - u0, v1 - v0
        n, m = max(2, round(L / .28)), max(2, round(H / .28))
        for i in range(n):
            for v in (v0 - .017, v1 + .017):
                K.bolt(w.pt(u0 + L * (i + .5) / n, v, -.014), w.N, .008, f'{name} frame bolt')
        for i in range(m):
            for u in (u0 - .017, u1 + .017):
                K.bolt(w.pt(u, v0 + H * (i + .5) / m, -.014), w.N, .008, f'{name} frame bolt')


def door(K, w, u0, u1, v0, v1, hinge=0):
    """weathertight door: frame, seal, leaf with a window, three hinges, lever and four dogs"""
    K.annulus('alu:door frame', w.ring(u0 - .05, u1 + .05, v0 - .05, v1 + .05, .09, -.022), w.ring(u0 + .01, u1 - .01, v0 + .01, v1 - .01, .05, -.022), w.N * -.07)
    K.annulus('rubber:door seal', w.ring(u0 + .002, u1 - .002, v0 + .002, v1 - .002, .05, -.026), w.ring(u0 + .03, u1 - .03, v0 + .03, v1 - .03, .04, -.026), w.N * -.012)
    a, b = u0 - .015, u1 + .015
    wu0, wu1, wv0, wv1 = (u0 + u1) / 2 - .17, (u0 + u1) / 2 + .17, v0 + (v1 - v0) * .60, v0 + (v1 - v0) * .84
    K.slab('white:door leaf', lambda u, v, d: w.pt(u, v, d - .066), [a, b], [v0 - .015, v1 + .015], .038, [(wu0, wu1, wv0, wv1)])
    K.annulus('alu:door window frame', w.ring(wu0 - .03, wu1 + .03, wv0 - .03, wv1 + .03, .06, -.074), w.ring(wu0 + .01, wu1 - .01, wv0 + .01, wv1 - .01, .04, -.074), w.N * -.012)
    K.extrude('glass:door window pane', w.ring(wu0 + .004, wu1 - .004, wv0 + .004, wv1 - .004, .04, -.055), w.N * -.008)
    h, o = (u0 - .03, u1 - .07) if hinge == 0 else (u1 + .03, u0 + .07)
    sg = 1 if hinge == 0 else -1
    for v in (v0 + .22, (v0 + v1) / 2, v1 - .22):
        K.cyl('steel:door hinge pin', w.pt(h, v - .07, -.078), w.pt(h, v + .07, -.078), .008, 8)
        K.cyl('alu:door hinge knuckle', w.pt(h, v - .055, -.078), w.pt(h, v + .055, -.078), .017, 10)
        with K.at(w.M(h + sg * .055, v, -.070)):
            K.box('alu:door hinge leaf', (0, 0, 0), (.09, .09, .008), .002)
        for dv in (-.028, .028):
            K.bolt(w.pt(h + sg * .075, v + dv, -.074), w.N, .008, 'door hinge bolt')
    with K.at(w.M(o, (v0 + v1) / 2 - .05, -.066)):
        K.box('alu:door lock plate', (0, 0, .004), (.055, .20, .008), .003)
        K.lathe('steel:door lever boss', (0, .02, .006), Z, [(0, .018), (.03, .016), (.045, .013)], 12)
        s = -1 if (w.M(o, 1).col[0].to_3d().dot(w.U) > 0) == (hinge == 0) else 1
        K.tube('steel:door lever', [(0, .02, .045), (s * .03, .02, .050), (s * .13, .012, .050)], .009, 8)
        K.cyl('brass:door lock barrel', (0, -.055, .004), (0, -.055, .014), .011, 10)
    for v in (v0 + .12, v0 + .62, v1 - .62, v1 - .12):
        K.put('dog', dog, w.M(o + sg * .045, v, -.066) @ turn(0 if w.M(o, 1).col[0].to_3d().dot(w.U) * sg < 0 else 180))
    with K.at(w.M((u0 + u1) / 2, v0 + .10, -.068)):
        K.box('steel:door kick plate', (0, 0, 0), (u1 - u0 - .10, .16, .003), .001)
    with K.at(w.M((u0 + u1) / 2, v0 - .07, -.10)):
        K.box('alu:door step', (0, 0, 0), (u1 - u0 + .06, .03, .20), .004)
    K.plate(w.pt((u0 + u1) / 2, wv0 - .12, -.068), w.N, .16, .08, w.V, 'door plate')
    grab(K, w.pt(o + sg * .20, v0 + .75), w.pt(o + sg * .20, v0 + 1.45), w.N)


def grab(K, a, b, n, d=.075, name='grab rail'):
    a, b, n = Vector(a), Vector(b), Vector(n)
    t = (b - a).normalized()
    K.tube(f'rail:{name}', [a, a + n * d * .7, a + n * d + t * d * .4, b + n * d - t * d * .4, b + n * d * .7, b], .014, 8)
    for p in (a, b):
        K.lathe(f'alu:{name} foot', p, n, [(0, .034), (.006, .034), (.008, .022), (.014, .018)], 12)


def louvre(K, w, u, v, W, H, n):
    with K.at(w.M(u, v, 0)):
        o = [(x, y, .0) for x, y in rrect(-W / 2, W / 2, -H / 2, H / 2, .03, 2)]
        i = [(x, y, .0) for x, y in rrect(-W / 2 + .05, W / 2 - .05, -H / 2 + .05, H / 2 - .05, .01, 2)]
        K.annulus('alu:vent frame', o, i, (0, 0, .035))
        K.box('dark:vent mesh', (0, 0, -.02), (W - .09, H - .09, .006), .001)
        for k in range(n):
            K.box('alu:vent slat', (0, -H / 2 + .07 + (H - .14) * k / (n - 1), .016), (W - .09, .055, .004), .001, Matrix.Rotation(-.75, 3, 'X'))
        for sx in (-1, 1):
            for m in range(4):
                K.bolt((sx * (W / 2 - .022), -H / 2 + .06 + (H - .12) * m / 3, .035), Z, .009, 'vent bolt')


# ---------------------------------------------------------------- cabin and wheelhouse
C0, C1 = 2.35, 4.78
CB = [(-7.0, 3.05), (3.5, 3.05)]                                          # outline at deck and at the roof
CT = [(-6.88, 2.94), (2.95, 2.94)]
W0, W1, W2, W3 = 4.86, 5.60, 6.78, 6.98


def box_walls(b, t, z0, z1):
    """four walls of a house from (aft, half breadth), (fore, half breadth) below and above: port, starboard, front, aft"""
    (xa, ya), (xf, _) = b
    (ta, tya), (tf, _) = t
    q = lambda s: Wall((xa, s * ya, z0), (xf, s * ya, z0), (tf, s * tya, z1), (ta, s * tya, z1), (0, s, 0))
    return q(1), q(-1), Wall((xf, -ya, z0), (xf, ya, z0), (tf, tya, z1), (tf, -tya, z1), X), Wall((xa, -ya, z0), (xa, ya, z0), (ta, tya, z1), (ta, -tya, z1), -X)


def cabin(K):
    P, S, F, A = box_walls(CB, CT, C0, C1)
    for w, nm in ((P, 'port'), (S, 'starboard')):
        wins = [(1.60 + 1.34 * i, 2.66 + 1.34 * i, 1.20, 1.93) for i in range(6)]
        d = (.47, 1.21, .22, 2.08)
        K.slab(f'white:cabin {nm} wall', w.pt, [0, w.W], [0, w.H], .05, wins + [d])
        for h in wins:
            window(K, w, *h)
        door(K, w, *d, hinge=0)
        K.extrude('hull:cabin stripe', w.ring(1.45, 9.55, .60, .76, .02, 0), w.N * .003)
        a, b = w.pt(1.6, 1.08), w.pt(9.4, 1.08)
        K.tube('rail:cabin hand rail', [a + w.N * .075, b + w.N * .075], .017, 8)
        for i in range(8):
            p = a.lerp(b, i / 7)
            K.lathe('alu:hand rail bracket', p, w.N, [(0, .032), (.006, .032), (.008, .010), (.066, .010), (.075, .014)], 10)
        for i in range(3):
            louvre(K, w, 3.1 + 3.0 * i, .34, .55, .30, 5)
        K.plate(w.pt(1.35, 1.9, -.001), w.N, .18, .10, name='notice plate')
        for i in range(7):                                               # wall ribs seen as weld lines
            K.tube('weld:cabin wall weld', [w.pt(1.52 + 1.34 * i, .85, 0), w.pt(1.52 + 1.34 * i, 2.40, 0)], .003, 5)
    wins = [(F.W / 2 + c - .44, F.W / 2 + c + .44, 1.14, 1.90) for c in (-2.10, -1.05, 1.05, 2.10)]
    d = (F.W / 2 - .37, F.W / 2 + .37, .22, 2.08)
    K.slab('white:cabin front wall', F.pt, [0, F.W], [0, F.H], .05, wins + [d])
    for h in wins:
        window(K, F, *h)
    door(K, F, *d)
    d, wn = (3.60, 4.34, .22, 2.08), (4.75, 5.55, 1.20, 1.90)
    K.slab('white:cabin aft wall', A.pt, [0, A.W], [0, A.H], .05, [d, wn])
    door(K, A, *d)
    window(K, A, *wn)
    louvre(K, A, 1.75, 1.25, 1.75, 1.25, 14)
    for (x, y), (tx, ty) in zip(((CB[0][0], 3.05), (CB[1][0], 3.05)), ((CT[0][0], 2.94), (CT[1][0], 2.94))):
        for s in (1, -1):
            K.tube('white:cabin corner post', [(x, s * (y - .02), C0), (tx, s * (ty - .02), C1)], .055, 14)
    # base bar with resilient mounts, roof plate, gutter
    for s in (1, -1):
        K.beam('alu:cabin base bar', (-7.0, s * 3.06, C0 + .05), (3.5, s * 3.06, C0 + .05), .05, .09, .006)
        for i in range(9):
            x = -6.6 + 1.2 * i
            K.box('rubber:cabin mount', (x, s * 3.12, C0 + .035), (.16, .08, .05), .012)
            K.box('steel:cabin mount bracket', (x, s * 3.12, C0 + .066), (.18, .10, .010), .002)
            for d in (-.06, .06):
                K.bolt((x + d, s * 3.12, C0 + .071), Z, .012, 'cabin mount bolt')
    for x, nm in ((-7.03, 'aft'), (3.53, 'front')):
        K.box('alu:cabin base bar', (x, 0, C0 + .05), (.05, 6.1, .09), .006)
    K.prism('white:cabin roof', rrect(-7.10, 3.12, -3.10, 3.10, .18), rrect(-7.10, 3.12, -3.10, 3.10, .18), C1 - .01, C1 + .085, .03)
    K.prism('grey:roof deck covering', rrect(-6.95, 2.95, -2.95, 2.95, .12), rrect(-6.95, 2.95, -2.95, 2.95, .12), C1 + .083, C1 + .092, .003)
    K.tube('alu:roof gutter', [(x, y, C1 + .10) for x, y in rrect(-7.05, 3.07, -3.05, 3.05, .16, 4)], .018, 6, True)
    for s in (1, -1):
        for x in (-6.9, 2.8):
            K.tube('alu:rain pipe', [(x, s * 3.10, C1 + .05), (x, s * 3.13, C1 - .10), (x, s * 3.16, C0 + .8), (x, s * 3.20, C0 + .15)], .022, 8)
    # inside: floor, seats, lamps, table
    K.box('floor:cabin floor', (-1.8, 0, C0 + .09), (10.3, 5.9, .04), .004)
    for i in range(6):
        for y in (-2.45, -1.85, -1.05, 1.05, 1.85, 2.45):
            if i == 5 and abs(y) < 1.5:
                continue
            K.put('seat', seat, move(-5.2 + 1.25 * i, y, C0 + .11))
    for i in range(6):
        for y in (-1.6, 1.6):
            K.box('alu:cabin lamp body', (-5.6 + 1.5 * i, y, C1 - .035), (.62, .16, .04), .008)
            K.box('lamp:cabin lamp diffuser', (-5.6 + 1.5 * i, y, C1 - .060), (.56, .11, .012), .004)


def seat(K):
    K.box('steel:seat rail', (0, -.16, .02), (.50, .04, .03), .004)
    K.box('steel:seat rail', (0, .16, .02), (.50, .04, .03), .004)
    K.lathe('steel:seat post', (0, 0, .03), Z, [(0, .11), (.02, .11), (.03, .05), (.33, .05), (.34, .12), (.36, .12)], 14)
    K.box('seat:seat cushion', (.02, 0, .45), (.50, .48, .12), .05)
    K.box('seat:seat back', (-.27, 0, .80), (.11, .47, .66), .05, Matrix.Rotation(-.18, 3, 'Y'))
    K.box('seat:seat head rest', (-.35, 0, 1.22), (.09, .28, .19), .04, Matrix.Rotation(-.18, 3, 'Y'))
    for s in (-1, 1):
        K.cyl('chrome:seat head rest post', (-.33, s * .07, 1.05), (-.35, s * .07, 1.18), .008, 8)
        K.box('seat:seat arm rest', (-.06, s * .27, .66), (.34, .05, .045), .018)
        K.tube('steel:seat arm bracket', [(-.22, s * .26, .50), (-.20, s * .27, .62), (-.02, s * .27, .635)], .011, 6)
    K.tube('orange:seat belt', [(-.18, -.22, .515), (0, -.05, .525), (.02, .10, .522), (-.18, .22, .515)], .004, 6, rz=.022)
    K.box('chrome:seat belt buckle', (.01, .02, .530), (.05, .07, .02), .005)


def wheelhouse(K):
    b, m, t = [(-3.70, 2.33), (2.33, 2.33)], [(-3.70, 2.30), (2.25, 2.30)], [(-3.46, 2.08), (1.32, 2.08)]
    lo, up = box_walls(b, m, W0, W1), box_walls(m, t, W1, W2)
    for i, nm in enumerate(('port', 'starboard', 'front', 'aft')):
        w = lo[i]
        if nm != 'aft':
            K.slab(f'white:wheelhouse {nm} wall', w.pt, [0, w.W], [0, w.H], .05)
    n = lambda w, k, gap, e: [(e + (w.W - 2 * e + gap) / k * i, e + (w.W - 2 * e + gap) / k * (i + 1) - gap, .07, w.H - .09) for i in range(k)]
    for w, nm, k in ((up[0], 'port', 5), (up[1], 'starboard', 5), (up[2], 'front', 5)):
        hs = n(w, k, .13, .16)
        K.slab(f'white:wheelhouse {nm} window wall', w.pt, [0, w.W], [0, w.H], .05, hs)
        for h in hs:
            window(K, w, *h, name='wheelhouse window')
    aft = Wall((-3.70, -2.33, W0), (-3.70, 2.33, W0), (-3.46, 2.08, W2), (-3.46, -2.08, W2), -X)
    hs, d = [(.35, 1.35, .82, 1.76), (3.35, 4.30, .82, 1.76)], (1.98, 2.68, .12, 1.80)
    K.slab('white:wheelhouse aft wall', aft.pt, [0, aft.W], [0, aft.H], .05, hs + [d])
    for h in hs:
        window(K, aft, *h, name='wheelhouse window')
    door(K, aft, *d)
    for i in range(2):
        for s in (1, -1):
            K.tube('white:wheelhouse corner post', [(b[i][0], s * 2.31, W0), (m[i][0], s * 2.28, W1), (t[i][0], s * 2.06, W2)], .055, 14)
    K.tube('alu:window sill rail', [(2.31, y, W1 - .01) for y in (-2.25, 0, 2.25)], .018, 8)
    fr = up[2]
    for i, h in enumerate(n(fr, 5, .13, .16)):                          # wiper: motor, two arms, blade; and a washer jet
        u, v = (h[0] + h[1]) / 2, h[2]
        with K.at(fr.M(u, v - .10, 0)):
            K.box('dark:wiper motor cover', (0, 0, .035), (.13, .09, .07), .015)
            for dx in (-.03, .03):
                K.lathe('steel:wiper spindle', (dx, 0, .06), Z, [(0, .014), (.03, .012), (.034, .008)], 10)
                K.beam('dark:wiper arm', (dx, 0, .085), (dx - .24, .62, .050), .014, .008, .002, (0, 0, 1))
            K.beam('dark:wiper blade carrier', (-.40, .52, .046), (-.08, .74, .046), .018, .012, .002)
            K.beam('rubber:wiper blade', (-.41, .513, .034), (-.07, .747, .034), .006, .016, .001)
            K.lathe('alu:washer jet', (.16, .02, 0), Z, [(0, .014), (.02, .012), (.03, .006)], 8)
    grey = rrect(-3.80, 1.78, -2.34, 2.34, .32)
    K.prism('white:wheelhouse roof', grey, grey, W2, W3, .05)
    ri = rrect(-3.55, 1.52, -2.10, 2.10, .22)
    K.prism('grey:wheelhouse roof covering', ri, ri, W3 - .01, W3 + .012, .004)
    ro = rrect(-3.66, 1.64, -2.22, 2.22, .28, 4)
    K.tube('rail:roof rail', [(x, y, W3 + .15) for x, y in ro], .016, 8, True)
    for x, y in ro[::2]:
        K.cyl('rail:roof rail post', (x, y, W3 - .005), (x, y, W3 + .15), .011, 8, 0)
        K.lathe('alu:roof rail foot', (x, y, W3 - .002), Z, [(0, .030), (.006, .030), (.010, .016)], 10)
    bridge(K)


def bridge(K):
    """what is seen through the windows"""
    z = W0 + .02
    K.box('floor:wheelhouse floor', (-.7, 0, z), (5.8, 4.5, .04), .004)
    for s, y, w in ((0, 0, 1.3), (1, 1.32, 1.1), (-1, -1.32, 1.1)):
        R = turn(-14 * s) if s else Matrix()
        with K.at(move(1.55, y, z) @ R):
            K.box('grey:console cabinet', (.12, 0, .38), (.62, w, .74), .02)
            K.box('dark:console desk', (-.06, 0, .80), (.62, w + .04, .06), .015, Matrix.Rotation(.10, 3, 'Y'))
            K.box('dark:console screen housing', (.22, 0, .96), (.16, w, .34), .02, Matrix.Rotation(-.30, 3, 'Y'))
            for i in range(2):
                y1 = (i - .5) * w * .48
                K.box('dark:screen bezel', (.115, y1, .955), (.03, w * .42, .29), .008, Matrix.Rotation(-.30, 3, 'Y'))
                K.box('screen:screen', (.098, y1, .952), (.008, w * .37, .24), .002, Matrix.Rotation(-.30, 3, 'Y'))
            for i in range(10):
                K.lathe('alu:console switch', (-.26 + .06 * (i % 2), -w * .40 + w * .085 * i, .845), Z, [(0, .010), (.012, .010), (.014, .006), (.024, .005)], 8)
            for i in range(2):
                K.box('white:cabinet door', (-.195, (i - .5) * w * .48, .38), (.012, w * .45, .62), .004)
                K.box('steel:cabinet door catch', (-.206, (i - .5) * w * .10, .60), (.014, .02, .08), .004)
    for y in (-.62, .10, .82):
        with K.at(move(.55, y, z + .02)):
            K.lathe('steel:helm seat pedestal', (0, 0, 0), Z, [(0, .19), (.02, .19), (.04, .09), (.28, .085), (.29, .06), (.42, .06), (.44, .15), (.46, .15)], 18)
            K.ring('rubber:helm seat bellows', (0, 0, .29), Z, [(0, .062), (0, .10), (.03, .12), (.05, .09), (.08, .12), (.10, .09), (.125, .11), (.125, .062)], 18)
            K.box('seat:helm seat cushion', (.03, 0, .55), (.54, .54, .16), .06)
            K.box('seat:helm seat back', (-.27, 0, .98), (.14, .52, .80), .06, Matrix.Rotation(-.15, 3, 'Y'))
            K.box('seat:helm seat head rest', (-.36, 0, 1.44), (.11, .30, .20), .045, Matrix.Rotation(-.15, 3, 'Y'))
            for s in (-1, 1):
                K.box('seat:helm seat arm', (.08, s * .33, .78), (.44, .10, .06), .02)
                K.box('dark:helm seat arm control', (.22, s * .33, .82), (.18, .09, .03), .006)
                K.lathe('dark:joystick', (.24, s * .33, .835), Z, [(0, .022), (.012, .012), (.07, .008), (.075, .016), (.12, .014), (.13, .006)], 10)
                K.beam('steel:helm seat arm bracket', (-.18, s * .31, .60), (-.10, s * .33, .75), .03, .012, .003)
            K.tube('steel:helm seat foot rest', [(.10, -.14, .16), (.44, -.16, .14), (.44, .16, .14), (.10, .14, .16)], .013, 8)
    for i in range(4):                                                   # levers and wheel
        K.beam('steel:thrust lever', (1.32, .30 + .08 * i, z + .84), (1.27, .30 + .08 * i, z + 1.0), .014, .010, .003)
        K.lathe('dark:thrust lever knob', (1.27, .30 + .08 * i, z + .985), Z, [(0, .010), (.012, .020), (.035, .020), (.045, .010)], 12)
    K.torus('dark:steering wheel rim', (1.18, -.32, z + .92), (-1, 0, .7), .17, .014, 26, 8)
    for a in range(3):
        q = frame((1.18, -.32, z + .92), (-1, 0, .7)) @ Vector((.165 * math.cos(a * 2.1), .165 * math.sin(a * 2.1), 0))
        K.beam('steel:steering wheel spoke', (1.18, -.32, z + .92), q, .022, .008, .002)
    K.lathe('white:compass', (1.72, 0, z + 1.16), Z, [(0, .07), (.03, .09), (.07, .09), (.12, .06), (.14, .02)], 18)
    K.box('dark:overhead panel', (1.05, 0, W2 - .10), (.34, 2.6, .16), .03, Matrix.Rotation(.35, 3, 'Y'))
    for i in range(6):
        K.box('screen:overhead gauge', (.905, -1.05 + .42 * i, W2 - .10), (.010, .16, .09), .003, Matrix.Rotation(.35, 3, 'Y'))
    K.box('grey:chart table', (-2.2, -1.55, z + .45), (1.6, .75, .88), .02)
    K.box('wood:chart table top', (-2.2, -1.55, z + .91), (1.66, .80, .03), .006)
    K.box('grey:electronics rack', (-2.9, 1.45, z + .80), (.70, 1.0, 1.55), .02)
    for i in range(7):
        K.box('dark:electronics unit', (-2.545, 1.45, z + .18 + .2 * i), (.02, .86, .17), .004)
    for i in range(5):
        K.box('alu:wheelhouse lamp body', (-2.9 + .95 * i, 0, W2 - .02), (.35, .20, .035), .006)
        K.box('lamp:wheelhouse lamp diffuser', (-2.9 + .95 * i, 0, W2 - .042), (.30, .15, .010), .003)


# ---------------------------------------------------------------- lamps
def flood(K):
    """flood lamp facing +x, its foot at the origin"""
    K.lathe('steel:flood lamp foot', (0, 0, 0), Z, [(0, .040), (.008, .040), (.012, .016), (.06, .014)], 12)
    K.tube('steel:flood lamp yoke', [(0, -.185, .19), (0, -.185, .10), (0, -.12, .06), (0, .12, .06), (0, .185, .10), (0, .185, .19)], .012, 6)
    R = Matrix.Rotation(.45, 3, 'Y')
    c = Vector((0, 0, .19))
    K.box('dark:flood lamp body', c, (.07, .32, .20), .015, R)
    for i in range(9):
        K.box('dark:flood lamp cooling fin', c + R @ Vector((-.052, -.14 + .035 * i, 0)), (.045, .005, .17), .001, R)
    F = Matrix.Translation(c) @ R.to_4x4() @ Matrix(((0, 0, 1, .035), (1, 0, 0, 0), (0, 1, 0, 0), (0, 0, 0, 1)))
    with K.at(F):
        K.annulus('alu:flood lamp bezel', [(x, y, 0) for x, y in rrect(-.165, .165, -.105, .105, .02, 2)], [(x, y, 0) for x, y in rrect(-.14, .14, -.08, .08, .012, 2)], (0, 0, .014))
        K.box('lamp:flood lamp lens', (0, 0, .004), (.282, .162, .008), .002)
        for i in range(5):
            K.tube('steel:flood lamp guard wire', [(-.12 + .06 * i, -.092, .012), (-.12 + .06 * i, -.07, .040), (-.12 + .06 * i, .07, .040), (-.12 + .06 * i, .092, .012)], .0028, 5)
        K.tube('steel:flood lamp guard wire', [(-.15, 0, .012), (-.13, 0, .042), (.13, 0, .042), (.15, 0, .012)], .0028, 5)
    for s in (-1, 1):
        K.lathe('steel:flood lamp clamp knob', c + Vector((0, s * .160, 0)), (0, s, 0), [(0, .010), (.03, .010), (.031, .022), (.045, .022), (.048, .016)], 10)


def nav(K, colour, name):
    K.lathe('dark:navigation lamp base', (0, 0, 0), Z, [(0, .062), (.03, .062), (.034, .052)], 16)
    K.lathe(f'{colour}:{name} lens', (0, 0, .034), Z, [(0, .046), (.02, .050), (.05, .050), (.07, .046)], 16)
    K.lathe('dark:navigation lamp cap', (0, 0, .104), Z, [(0, .055), (.012, .058), (.022, .040), (.030, .012)], 16)
    for i in range(4):
        a = PI / 4 + PI / 2 * i
        K.cyl('steel:navigation lamp guard', (.062 * math.cos(a), .062 * math.sin(a), .02), (.062 * math.cos(a), .062 * math.sin(a), .112), .003, 6, 0)


# ---------------------------------------------------------------- roofs, mast, life saving
def roof_gear(K):
    z = W3 + .010
    for x, y, a in ((-3.55, 1.75, 180), (-3.55, -1.75, 180), (1.35, 1.35, 0), (1.35, -1.35, 0), (-1.0, 2.05, 90), (-1.0, -2.05, -90)):
        K.put('flood', flood, move(x, y, z) @ turn(a))
    for x, y, a in ((2.75, 2.2, 0), (2.75, -2.2, 0), (-6.75, 2.3, 180), (-6.75, -2.3, 180)):
        K.put('flood', flood, move(x, y, C1 + .09) @ turn(a))
    for s, c, nm in ((1, 'port', 'port lamp'), (-1, 'stbd', 'starboard lamp')):
        K.box('dark:side lamp screen', (.10, s * 2.24, W3 + .10), (.55, .012, .24), .003)
        K.box('dark:side lamp screen', (-.17, s * 2.31, W3 + .10), (.012, .14, .24), .003)
        K.box('alu:side lamp shelf', (.10, s * 2.31, W3 - .01), (.55, .15, .012), .003)
        K.put(nm, lambda k: nav(k, c, nm), move(.12, s * 2.31, W3))
    for y in (-.95, .95):                                                # searchlights
        with K.at(move(1.1, y, z)):
            K.lathe('white:searchlight pedestal', (0, 0, 0), Z, [(0, .10), (.015, .10), (.02, .05), (.16, .045), (.17, .07), (.22, .07)], 16)
            K.tube('steel:searchlight yoke', [(0, -.20, .42), (0, -.19, .27), (0, 0, .23), (0, .19, .27), (0, .20, .42)], .014, 6, rz=.022)
            K.lathe('white:searchlight body', (-.17, 0, .43), (1, 0, -.08), [(0, .05), (.03, .12), (.10, .16), (.34, .18), (.36, .185), (.38, .18)], 22)
            K.lathe('glass:searchlight glass', (.212, 0, .40), (1, 0, -.08), [(0, .165), (.006, .165)], 22)
            K.lathe('chrome:searchlight mirror', (.03, 0, .415), (1, 0, -.08), [(0, .04), (.05, .10), (.16, .155), (.162, .15), (.06, .09), (.02, .03)], 22)
            for i in range(4):
                K.bolt((.075 * math.cos(i * PI / 2), .075 * math.sin(i * PI / 2), .015), Z, .009, 'searchlight bolt')
            K.hose('dark:searchlight cable', [(-.12, 0, .36), (-.18, .02, .20), (-.12, .05, .03), (-.30, .10, .012)], .009, 6, False)
    # air conditioning, hatch, dome, horns
    with K.at(move(-.35, 1.05, z)):
        for sx in (-.42, .42):
            K.box('steel:cooling unit foot', (sx, 0, .02), (.06, .66, .04), .005)
        K.box('white:cooling unit case', (0, 0, .21), (1.05, .70, .34), .03)
        K.ring('dark:cooling unit fan shroud', (0, 0, .38), Z, [(0, .24), (0, .275), (.035, .275), (.035, .25)], 28)
        for i in range(5):
            with K.at(move(0, 0, .390) @ turn(72 * i)):
                K.box('dark:cooling unit fan blade', (.13, 0, 0), (.20, .09, .005), .002, Matrix.Rotation(.45, 3, 'X'))
        K.cyl('dark:cooling unit fan hub', (0, 0, .37), (0, 0, .41), .045, 14)
        for r in (.07, .12, .17, .22):
            K.torus('steel:fan guard ring', (0, 0, .418), Z, r, .0022, 26, 5)
        for i in range(4):
            K.beam('steel:fan guard bar', (.26 * math.cos(i * PI / 4), .26 * math.sin(i * PI / 4), .421), (-.26 * math.cos(i * PI / 4), -.26 * math.sin(i * PI / 4), .421), .006, .003, .001)
        for i in range(8):
            K.box('dark:cooling unit louvre', (.527, 0, .10 + .03 * i), (.006, .56, .014), .002)
        K.hose('lag:cooling pipe with lagging', [(-.52, .1, .15), (-.70, .12, .10), (-.78, .10, .03), (-.80, .0, -.02)], .022, 8, False)
        K.plate((.2, -.351, .24), -Y, .12, .07)
    with K.at(move(-.55, -1.15, z)):
        K.annulus('alu:roof hatch coaming', [(a, b, 0) for a, b in rrect(-.33, .33, -.33, .33, .05, 3)], [(a, b, 0) for a, b in rrect(-.29, .29, -.29, .29, .04, 3)], (0, 0, .10))
        K.box('white:roof hatch lid', (0, 0, .12), (.70, .70, .05), .02)
        for s in (-.2, .2):
            K.cyl('steel:roof hatch hinge', (-.36, s - .05, .11), (-.36, s + .05, .11), .012, 8)
            K.beam('steel:roof hatch clip', (.34, s, .06), (.36, s, .15), .03, .008, .002, X)
        K.tube('steel:roof hatch handle', [(.18, -.08, .145), (.18, -.08, .18), (.18, .08, .18), (.18, .08, .145)], .007, 6)
    K.lathe('white:satellite dome', (.35, 0, z), Z, [(0, .15), (.10, .15), (.12, .26), (.30, .29), (.46, .245), (.57, .13), (.60, .02)], 26)
    K.flange('steel:satellite dome foot', (.35, 0, z + .006), Z, .10, .21, .012, 20)
    for i in range(6):
        K.bolt((.35 + .185 * math.cos(i * PI / 3), .185 * math.sin(i * PI / 3), z + .012), Z, .010, 'satellite dome bolt')
    for i, L in enumerate((.42, .34)):                                   # horns
        y = -.10 + .20 * i
        K.lathe('chrome:horn trumpet', (1.02, y - .0, z + .13), (1, 0, 0), [(0, .035), (.05, .035), (.06, .014), (L * .6, .022), (L * .9, .050), (L, .075), (L - .01, .070)], 18)
        K.box('steel:horn bracket', (1.10, y, z + .05), (.03, .05, .11), .004)
    # upper mushroom vents and exhausts on the cabin roof
    zr = C1 + .092
    for x, y in ((-4.3, .75), (-4.3, -.75), (2.65, 0)):
        K.lathe('white:mushroom vent stem', (x, y, zr), Z, [(0, .13), (.012, .13), (.016, .085), (.22, .085)], 18)
        K.lathe('white:mushroom vent cap', (x, y, zr + .20), Z, [(0, .15), (.02, .175), (.06, .165), (.10, .11), (.115, .02)], 22)
        K.flange('dark:mushroom vent gauze', (x, y, zr + .20), Z, .086, .145, .008, 20)
        K.tube('steel:mushroom vent wheel', [(x + .05 * math.cos(a), y + .05 * math.sin(a), zr + .335) for a in [PI * i / 6 for i in range(12)]], .006, 6, True)
        for i in range(6):
            K.bolt((x + .11 * math.cos(i * PI / 3), y + .11 * math.sin(i * PI / 3), zr + .012), Z, .008, 'vent foot bolt')
    for s in (1, -1):                                                    # exhausts
        x, y = -6.35, s * 1.10
        K.flange('steel:exhaust deck flange', (x, y, zr + .008), Z, .15, .25, .016, 24)
        K.ring('dark:exhaust casing', (x, y, zr), Z, [(.016, .20), (.016, .222), (.85, .205), (.85, .185)], 26)
        for i in range(8):
            a = 2 * PI * i / 8
            K.bolt((x + .234 * math.cos(a), y + .234 * math.sin(a), zr + .016), Z, .012, 'exhaust flange bolt')
            K.box('dark:exhaust casing louvre', (x + .217 * math.cos(a), y + .217 * math.sin(a), zr + .22), (.012, .10, .16), .004, Matrix.Rotation(a, 3, 'Z'))
        for n, (dx, dy) in enumerate(((-.075, 0), (.085, 0))):
            pts = spline([(x + dx, y, zr + .2), (x + dx, y, zr + .82), (x + dx - .03, y, zr + 1.02), (x + dx - .16, y + s * .02, zr + 1.16)], 6)
            K.tube('steel:exhaust pipe', pts, .058, 16)
            K.tube('lag:exhaust lagging', pts[2:9], .078, 16)
            for t in (3, 5, 7):
                K.torus('steel:lagging band', pts[t], pts[t + 1] - pts[t], .079, .004, 20, 5)
            K.torus('steel:exhaust pipe lip', pts[-1], pts[-1] - pts[-2], .058, .006, 18, 6)
    # rails round the cabin roof
    for s in (1, -1):
        rail(K, [(x, s * 2.93, zr) for x in (-6.90, -5.9, -4.9, -3.95)], 1.0, 1.0, (.35, .68))
    rail(K, [(-6.90, y, zr) for y in (2.93, 1.5, 0, -1.5, -2.93)], 1.0, 1.0, (.35, .68))
    # ladder from cabin roof to wheelhouse roof
    for s in (-1, 1):
        K.tube('rail:roof ladder stile', [(-3.93, -1.55 + s * .20, zr), (-3.80, -1.55 + s * .20, W3), (-3.76, -1.55 + s * .20, W3 + .60), (-3.60, -1.55 + s * .20, W3 + .78), (-3.35, -1.55 + s * .20, W3 + .60), (-3.35, -1.55 + s * .20, W3)], .017, 8)
    for i in range(8):
        x = -3.92 + .015 * i
        K.cyl('rail:roof ladder rung', (x, -1.75, zr + .22 + .26 * i), (x, -1.35, zr + .22 + .26 * i), .012, 8)
    for s in (1, -1):                                                    # life rafts
        for x in (-6.0, -4.55):
            K.put('raft', raft, move(x, s * 2.35, zr) @ (Matrix.Scale(-1, 4, Y) if s < 0 else Matrix()))
    for s in (1, -1):                                                    # lifebuoys on the cabin side
        for x in (-7.4, 3.9):
            K.put('buoy', lifebuoy, frame((x, s * (half_deck(x) - .15), 3.02), (0, -s, 0), (1, 0, 0)))
    for s in (1, -1):
        K.put('hose box', fire_box, frame((2.35, s * 3.045, 2.78), (0, s, .03), (s, 0, 0)))
    for x, y in ((-7.10, 2.72), (-7.10, -1.05)):
        K.lathe('red:fire extinguisher', (x - .10, y, 2.45), Z, [(0, .06), (.02, .075), (.42, .075), (.47, .05), (.49, .022), (.52, .022)], 16)
        K.box('dark:extinguisher valve', (x - .10, y, 2.995), (.03, .04, .05), .006)
        K.hose('dark:extinguisher hose', [(x - .12, y, 2.98), (x - .20, y + .03, 2.90), (x - .19, y + .04, 2.70), (x - .185, y + .03, 2.60)], .008, 6, False)
        for z1 in (2.56, 2.80):
            K.torus('steel:extinguisher strap', (x - .10, y, z1), Z, .077, .003, 20, 4)
        K.box('steel:extinguisher bracket', (x - .012, y, 2.68), (.012, .08, .40), .002)


def raft(K):
    """canister in two halves, cradle, straps, release that lets go under water, painter"""
    r, c = .30, .42
    arc = lambda a, b, n: [math.radians(a + (b - a) * i / n) for i in range(n + 1)]
    prof = [(-.60, .10), (-.585, .20), (-.52, .285), (-.46, .30), (-.30, .30), (-.29, .312), (-.24, .312), (-.23, .30), (.23, .30), (.24, .312), (.29, .312), (.30, .30), (.46, .30), (.52, .285), (.585, .20), (.60, .10)]
    for nm, a0, a1 in (('upper', 0, 180), ('lower', 180, 360)):
        A = [[Vector((x, q * math.cos(a), c + q * math.sin(a) + (.004 if nm == 'upper' else -.004))) for a in arc(a0, a1, 14)] for x, q in prof]
        B = [[Vector((x * .97, q * .93 * math.cos(a), c + q * .93 * math.sin(a) + (.004 if nm == 'upper' else -.004))) for a in arc(a0, a1, 14)] for x, q in prof]
        K.skin(f'raft:life raft canister {nm} half', A, B)
    K.annulus('rubber:life raft seal', [(x, y, c - .004) for x, y in rrect(-.602, .602, -.308, .308, .10, 4)], [(x, y, c - .004) for x, y in rrect(-.57, .57, -.27, .27, .08, 4)], (0, 0, .008))
    for x in (-.36, .36):
        K.ring('dark:life raft strap', (x, 0, c), X, [(-.02, .302), (-.02, .307), (.02, .307), (.02, .302)], 28)
        K.box('steel:life raft strap buckle', (x, .215, c + .222), (.055, .05, .018), .005, Matrix.Rotation(-.78, 3, 'X'))
        A = [Vector((x - .025, .325 * math.sin(a), c - .325 * math.cos(a))) for a in arc(-62, 62, 12)]
        B = [Vector((x - .025, .313 * math.sin(a), c - .313 * math.cos(a))) for a in arc(-62, 62, 12)]
        K.skin('alu:life raft cradle saddle', [A, [p + Vector((.05, 0, 0)) for p in A]], [B, [p + Vector((.05, 0, 0)) for p in B]])
        for s in (-1, 1):
            K.beam('alu:life raft cradle leg', (x, s * .30, .012), (x, s * .24, c - .235), .045, .010, .002, X)
            K.box('alu:life raft cradle foot', (x, s * .30, .006), (.10, .08, .012), .003)
            K.bolt((x - .03, s * .315, .012), Z, .010, 'life raft cradle bolt')
            K.bolt((x + .03, s * .315, .012), Z, .010, 'life raft cradle bolt')
        K.beam('alu:life raft cradle cross bar', (x, -.27, .10), (x, .27, .10), .04, .010, .002)
    K.beam('alu:life raft cradle rail', (-.40, .27, .10), (.40, .27, .10), .03, .03, .004)
    K.lathe('grey:hydrostatic release', (.10, .335, .16), Y, [(0, .042), (.03, .042), (.034, .034), (.045, .030)], 16)
    K.tube('steel:hydrostatic release shackle', [(.10 + .018 * math.cos(a), .35, .215 + .022 * math.sin(a)) for a in [PI * i / 5 for i in range(10)]], .005, 6, True)
    K.rope([(.10, .355, .235), (.13, .36, .30), (.22, .33, .40), (.36, .312, .43)], .006, 'life raft lashing', 'cord')
    K.rope([(.58, .06, .42), (.66, .08, .34), (.64, .20, .20), (.40, .30, .13), (.12, .345, .12)], .006, 'life raft painter', 'cord')
    K.plate((-.02, .218, c + .218), (0, 1, 1), .22, .12, X, 'life raft plate')
    K.lathe('dark:life raft drain plug', (0, 0, c - .306), -Z, [(0, .02), (.012, .02), (.016, .012)], 10)


def lifebuoy(K):
    K.torus('orange:lifebuoy', (0, 0, .07), Z, .30, .058, 36, 12)
    for i in range(4):
        a0 = PI / 4 + PI / 2 * i
        A = [Vector(((.30 + .060 * math.cos(b)) * math.cos(a), (.30 + .060 * math.cos(b)) * math.sin(a), .07 + .060 * math.sin(b))) for a in (a0 - .10, a0 + .10) for b in [2 * PI * j / 12 for j in range(12)]]
        n = 12
        B = [Vector((p.x, p.y, p.z)) for p in A]
        B = [Vector(((.30 + .0565 * math.cos(b)) * math.cos(a), (.30 + .0565 * math.cos(b)) * math.sin(a), .07 + .0565 * math.sin(b))) for a in (a0 - .10, a0 + .10) for b in [2 * PI * j / 12 for j in range(12)]]
        F = [(j, (j + 1) % n, n + (j + 1) % n, n + j) for j in range(n)] + [(2 * n + n + j, 2 * n + n + (j + 1) % n, 2 * n + (j + 1) % n, 2 * n + j) for j in range(n)]
        F += [((j + 1) % n, j, 2 * n + j, 2 * n + (j + 1) % n) for j in range(n)] + [(n + j, n + (j + 1) % n, 3 * n + (j + 1) % n, 3 * n + j) for j in range(n)]
        K.add('retro:lifebuoy reflective band', A + B, F)
    g = []
    for i in range(48):
        a = 2 * PI * i / 48
        g.append((( .365 + .03 * abs(math.sin(2 * (a - PI / 4)))) * math.cos(a), (.365 + .03 * abs(math.sin(2 * (a - PI / 4)))) * math.sin(a), .07))
    K.tube('cord:lifebuoy grab line', g, .006, 6, True)
    for x, y in ((-.20, -.30), (.20, -.30), (0, .36)):
        K.tube('steel:lifebuoy hook', [(x, y, 0), (x, y * 1.02, .012), (x, y * 1.02, .11), (x, y * .86, .14)], .007, 6)
    K.lathe('orange:lifebuoy light', (.46, -.12, .06), Y, [(0, .025), (.03, .035), (.16, .035), (.17, .028)], 12)
    K.lathe('lens:lifebuoy light lens', (.46, .05, .06), Y, [(0, .028), (.03, .026), (.045, .012)], 12)
    K.box('alu:lifebuoy board', (0, 0, .003), (.62, .10, .006), .001)


def fire_box(K):
    """hose box: x along the wall, y up, z outwards"""
    K.cells('red:fire hose box', [-.32, -.30, .30, .32], [0, .02, .68, .70], [0, .02, .20], lambda i, j, k: i == 1 and j == 1 and k == 1)
    K.slab('red:fire hose box door', lambda u, v, d: Vector((u, v, .222 - d)), [-.32, .32], [0, .70], .018, [(-.18, .18, .18, .54)])
    K.box('glass:fire hose box window', (0, .36, .214), (.39, .39, .006), .002)
    K.annulus('dark:fire hose box window seal', [(x, y, .222) for x, y in rrect(-.20, .20, .16, .56, .03, 2)], [(x, y, .222) for x, y in rrect(-.175, .175, .185, .535, .02, 2)], (0, 0, .005))
    for y in (.12, .58):
        K.cyl('steel:fire hose box hinge', (-.325, y - .04, .215), (-.325, y + .04, .215), .010, 8)
    K.box('steel:fire hose box latch', (.28, .35, .230), (.03, .10, .014), .004)
    for i in range(5):
        K.torus('rope:fire hose turn', (0, .36, .06 + .022 * i), Z, .175 - .006 * (i % 2), .012, 26, 7)
    K.lathe('brass:fire hose nozzle', (.08, .09, .10), (-1, 0, 0), [(0, .024), (.04, .024), (.05, .016), (.16, .011), (.18, .014)], 12)
    K.lathe('brass:hydrant valve', (-.40, .06, .06), Z, [(0, .03), (.02, .03), (.03, .022), (.09, .022), (.10, .034), (.13, .034)], 12)
    K.torus('red:hydrant wheel', (-.40, .06, .235), Z, .05, .008, 18, 6)
    K.cyl('steel:hydrant spindle', (-.40, .06, .12), (-.40, .06, .24), .007, 8)
    K.tube('red:hydrant pipe', [(-.40, .06, .06), (-.40, -.10, .06), (-.40, -.42, .06)], .025, 10)


def mast(K):
    b = W3 + .010
    legs = []
    for s in (1, -1):
        a, m, t = Vector((-3.25, s * .75, b)), Vector((-3.05, s * .42, 8.75)), Vector((-3.0, s * .38, 9.20))
        K.tube('white:mast leg', [a, m, t], .062, 16)
        p, q = Vector((-1.95, s * .55, b)), Vector((-2.75, s * .40, 8.70))
        K.tube('white:mast stay', [p, q], .045, 14)
        legs.append((a, m, p, q))
        for f, r in ((a, .13), (p, .10)):
            K.flange('white:mast foot flange', f + Vector((0, 0, .008)), Z, .02, r, .016, 24)
            for i in range(8):
                K.bolt(f + Vector((r * .78 * math.cos(i * PI / 4), r * .78 * math.sin(i * PI / 4), .016)), Z, .011, 'mast bolt')
            for i in range(4):
                with K.at(Matrix.Translation(f) @ turn(45 + 90 * i)):
                    K.extrude('white:mast foot gusset', [(.05, -.004, .016), (r * .72, -.004, .016), (.055, -.004, .12)], (0, .008, 0))
    for z in (7.45, 7.85, 8.25, 8.60):
        t = (z - b) / (8.75 - b)
        l, r = legs[0][0].lerp(legs[0][1], t), legs[1][0].lerp(legs[1][1], t)
        K.cyl('white:mast rung', l, r, .022, 10)
    for i in range(3):
        for s, (a, m, p, q) in enumerate(legs):
            u, v = a.lerp(m, .2 + .28 * i), p.lerp(q, .32 + .28 * i)
            K.cyl('white:mast brace', u, v, .020, 10)
    K.box('white:mast platform', (-2.78, 0, 8.78), (1.05, 1.06, .030), .006)
    K.annulus('white:mast platform edge', [(x - 2.78, y, 8.765) for x, y in rrect(-.54, .54, -.545, .545, .05, 3)], [(x - 2.78, y, 8.765) for x, y in rrect(-.525, .525, -.53, .53, .04, 3)], (0, 0, .07))
    # radar on the platform, second one below
    with K.at(move(-2.62, 0, 8.795)):
        K.flange('steel:radar foot', (0, 0, .006), Z, .05, .20, .012, 24)
        for i in range(6):
            K.bolt((.175 * math.cos(i * PI / 3), .175 * math.sin(i * PI / 3), .012), Z, .010, 'radar bolt')
        K.lathe('white:radar gearbox', (0, 0, .012), Z, [(0, .15), (.03, .175), (.22, .175), (.28, .13), (.31, .08), (.34, .08)], 24)
        K.lathe('white:radar motor', (-.16, 0, .10), (-1, 0, 0), [(0, .07), (.10, .07), (.12, .05)], 14)
        for i in range(5):
            K.flange('white:radar cooling rib', (0, 0, .07 + .03 * i), Z, .17, .188, .006, 24)
        with K.at(move(0, 0, .40) @ turn(35)):
            K.box('white:radar scanner', (0, 0, .02), (.12, 1.90, .14), .04)
            K.box('dark:radar scanner window', (.062, 0, .02), (.008, 1.80, .09), .003)
            for s in (-1, 1):
                K.box('grey:radar scanner end cap', (0, s * .965, .02), (.13, .045, .15), .03)
            K.box('steel:radar scanner saddle', (0, 0, -.058), (.10, .22, .03), .006)
            for s in (-1, 1):
                K.bolt((0, s * .08, -.043), Z, .010, 'radar scanner bolt')
    with K.at(move(-1.55, 0, b)):
        K.lathe('white:small radar post', (0, 0, 0), Z, [(0, .10), (.012, .10), (.016, .045), (.62, .04)], 16)
        K.flange('white:small radar bracket', (0, 0, .63), Z, .02, .16, .014, 20)
        K.lathe('white:small radar dome', (0, 0, .64), Z, [(0, .24), (.03, .30), (.16, .30), (.22, .25), (.24, .10)], 28)
        K.torus('dark:small radar seam', (0, 0, .705), Z, .299, .005, 28, 5)
    # yard with aerials
    K.box('white:mast yard', (-3.0, 0, 9.22), (.10, 2.95, .07), .015)
    K.box('white:mast head plate', (-3.0, 0, 9.265), (.34, .95, .014), .004)
    for y, h, r in ((-1.40, 2.6, .012), (1.40, 2.9, .012), (-.98, 1.1, .010), (.98, 1.6, .010)):
        K.lathe('steel:aerial base', (-3.0, y, 9.255), Z, [(0, .040), (.012, .040), (.016, .022), (.09, .022), (.10, .028), (.14, .028)], 14)
        K.lathe('white:whip aerial', (-3.0, y, 9.39), Z, [(0, r), (.35, r), (.36, r * .7), (h, r * .3)], 8)
    for y in (-2.05, 2.05):
        K.lathe('steel:aerial base', (-3.35, y, b), Z, [(0, .040), (.012, .040), (.016, .022), (.09, .022), (.10, .028), (.14, .028)], 14)
        K.lathe('white:whip aerial', (-3.35, y, b + .13), Z, [(0, .013), (.5, .013), (.51, .009), (3.3, .003)], 8)
    for y in (-.62, .62):
        K.lathe('white:satellite receiver', (-3.0, y, 9.255), Z, [(0, .02), (.06, .02), (.065, .075), (.10, .088), (.15, .070), (.18, .02)], 18)
    K.cyl('white:lamp post', (-2.96, 0, 9.27), (-2.96, 0, 10.35), .032, 14)
    for i, c in enumerate(('lens', 'lamp', 'lens', 'lens')):
        K.box('white:lamp bracket', (-2.88, 0, 9.42 + .23 * i), (.16, .05, .008), .002)
        nm = 'mast head lamp'
        K.put((nm, c), lambda k: nav(k, c, nm), move(-2.80, 0, 9.424 + .23 * i))
    K.lathe('steel:wind vane post', (-3.0, 0, 10.35), Z, [(0, .012), (.30, .010)], 8)
    K.beam('dark:wind vane', (-3.18, 0, 10.62), (-2.90, 0, 10.62), .006, .012, .002)
    K.box('dark:wind vane tail', (-3.16, 0, 10.64), (.09, .004, .07), .001)
    for i in range(3):
        a = 2.1 * i
        K.beam('dark:wind cup arm', (-3.0, 0, 10.66), (-3.0 + .07 * math.cos(a), .07 * math.sin(a), 10.66), .005, .005, .001)
        K.lathe('dark:wind cup', (-3.0 + .075 * math.cos(a), .075 * math.sin(a), 10.66), (-math.sin(a), math.cos(a), 0), [(-.012, .018), (0, .020), (.018, .010)], 10)
    # cables down the port leg
    a, m = legs[0][0], legs[0][1]
    for i in range(4):
        o = Vector((-.075, -.03 + .02 * i, 0))
        K.tube('dark:mast cable', spline([m + o + Vector((.1, -.1, .35)), m + o, a + o + Vector((0, 0, .12)), a + o + Vector((-.10, 0, .012)), a + o + Vector((-.15, .5, .012))], 6), .0075, 6)
    for t in (.12, .30, .48, .66, .84):
        p = a.lerp(m, t)
        K.torus('steel:mast cable band', p + Vector((-.02, 0, 0)), m - a, .078, .004, 18, 5)


# ---------------------------------------------------------------- cargo
def container(K, L=2.991, W=2.438, H=2.591, mat='box'):
    """ten foot container, doors at +x"""
    c = (.178, .162, .118)
    for sx in (-1, 1):
        for sy in (-1, 1):
            for z in (0, H - c[2]):
                M = Matrix.Diagonal((sx, sy, 1, 1))
                with K.at(move(sx * L / 2, sy * W / 2, z) @ M @ move(-c[0], -c[1], 0)):
                    K.put('casting', lambda k: k.cells('steel:corner casting', [0, .045, .133, .178], [0, .045, .117, .162], [0, .032, .086, .118], lambda i, j, l: (i == 1) + (j == 1) + (l == 1) >= 2), Matrix())
            K.box(f'{mat}:corner post', (sx * (L / 2 - .05), sy * (W / 2 - .05), H / 2), (.10, .10, H - 2 * c[2]), .008)
    for z, h in ((.075, .15), (H - .05, .06)):
        for sy in (-1, 1):
            K.box(f'{mat}:side rail', (0, sy * (W / 2 - .03), z), (L - 2 * c[0], .05, h), .006)
        for sx in (-1, 1):
            K.box(f'{mat}:end rail', (sx * (L / 2 - .03), 0, z), (.05, W - 2 * c[1], h), .006)
    for i in range(7):
        K.box('steel:floor bearer', (-L / 2 + .3 + i * (L - .6) / 6, 0, .075), (.05, W - .12, .11), .003)
    K.box('wood:container floor', (0, 0, .148), (L - .12, W - .12, .028), .002)

    def sheet(name, f, n, z0, z1):                                       # corrugated: outer and inner face
        t = [0]
        p = [0, .072, .14, .208, .272]
        prof = []
        i = 0
        while p[1] and i * .278 < n - .28:
            for u, d in ((0, 0), (.072, 0), (.140, .036), (.212, .036)):
                prof.append((i * .278 + u, d))
            i += 1
        prof.append((i * .278, 0))
        s = n / prof[-1][0]
        prof = [(u * s, d) for u, d in prof]
        K.skin(name, [[f(u, d, z) for u, d in prof] for z in (z0, z1)], [[f(u, d + .004, z) for u, d in prof] for z in (z0, z1)])
    for sy in (-1, 1):
        sheet(f'{mat}:corrugated side', lambda u, d, z: Vector((-L / 2 + .10 + u, sy * (W / 2 - .008 - d), z)), L - .20, .14, H - .07)
    sheet(f'{mat}:corrugated end', lambda u, d, z: Vector((-L / 2 + .008 + d, -W / 2 + .10 + u, z)), W - .20, .14, H - .07)
    A = [[Vector((-L / 2 + .06 + (L - .12) * i / 24, y, H - .030 + (.012 if i % 4 in (1, 2) else 0) * (0 if j in (0, 2) else 1))) for j, y in enumerate((-W / 2 + .05, 0, W / 2 - .05))] for i in range(25)]
    A = [[Vector((-L / 2 + .06 + (L - .12) * i / 24, y, H - .034 + (.016 if i % 4 in (1, 2) and 0 < j < 3 else 0))) for j, y in enumerate((-W / 2 + .05, -W / 2 + .16, W / 2 - .16, W / 2 - .05))] for i in range(25)]
    K.skin(f'{mat}:corrugated roof', A, [[p - Vector((0, 0, .004)) for p in r] for r in A])
    x = L / 2 - .028
    for s in (-1, 1):
        y0, y1 = s * .012, s * (W / 2 - .115)
        yc, w = (y0 + y1) / 2, abs(y1 - y0)
        K.box(f'{mat}:container door', (x - .01, yc, H / 2 + .02), (.028, w, H - .30), .004)
        for i in range(4):
            K.box(f'{mat}:container door rib', (x + .008, yc, .42 + i * (H - .84) / 3), (.018, w - .10, .22), .006)
        K.annulus('rubber:container door seal', [(x + .005, yc + a, H / 2 + .02 + b) for a, b in rrect(-w / 2 - .006, w / 2 + .006, -(H - .29) / 2, (H - .29) / 2, .02, 2)],
                  [(x + .005, yc + a, H / 2 + .02 + b) for a, b in rrect(-w / 2 + .012, w / 2 - .012, -(H - .33) / 2, (H - .33) / 2, .02, 2)], (.010, 0, 0))
        for z in (.36, .97, 1.62, 2.23):
            K.box(f'{mat}:container door hinge blade', (x + .012, s * (W / 2 - .15), z), (.014, .13, .06), .003)
            K.cyl('steel:container door hinge pin', (x + .022, s * (W / 2 - .085), z - .05), (x + .022, s * (W / 2 - .085), z + .05), .012, 8)
        for t in (.27, .73):
            y = y0 + (y1 - y0) * t
            K.cyl('steel:lock bar', (x + .045, y, .09), (x + .045, y, H - .05), .016, 10)
            for z in (.10, H - .06):
                K.box('steel:lock bar cam', (x + .045, y, z), (.045, .055, .030), .006)
                K.box('steel:lock bar keeper', (x + .040, y, z + (.032 if z < 1 else -.032)), (.05, .10, .018), .004)
            for z in (.40, 1.02, 1.65, 2.20):
                K.box('steel:lock bar guide', (x + .030, y, z), (.05, .075, .035), .006)
                for d in (-.028, .028):
                    K.bolt((x + .055, y + d, z), X, .007, 'lock bar guide bolt')
            K.beam('steel:lock bar handle', (x + .065, y, 1.18), (x + .062, y - s * .30, 1.18), .012, .030, .003, X)
            K.box('steel:lock bar handle catch', (x + .040, y - s * .28, 1.18), (.045, .035, .07), .005)
    K.plate((x + .006, .62, 1.52), X, .20, .12, name='container plate')
    for sy in (-1, 1):
        for sx in (-.9, .9):
            K.box('dark:container vent', (sx, sy * (W / 2 + .004), H - .28), (.16, .02, .10), .005)


def basket(K, L=1.9, W=1.25, H=1.05):
    """open cargo basket with slings and what is in it"""
    for sx in (-1, 1):
        for sy in (-1, 1):
            K.box('orange:basket post', (sx * L / 2, sy * W / 2, H / 2), (.08, .08, H), .008)
            K.box('steel:basket lifting eye', (sx * L / 2, sy * W / 2, H + .05), (.09, .022, .12), .008)
            K.tube('steel:basket shackle', [(sx * L / 2 + .035 * math.cos(a), sy * W / 2, H + .085 + .045 * math.sin(a)) for a in [PI * i / 6 for i in range(12)]], .010, 6, True)
            K.box('steel:basket foot plate', (sx * L / 2, sy * W / 2, -.006), (.16, .16, .012), .003)
    for z in (.10, H / 2, H - .03):
        for sy in (-1, 1):
            K.box('orange:basket rail', (0, sy * W / 2, z), (L - .08, .05, .05), .005)
        for sx in (-1, 1):
            K.box('orange:basket rail', (sx * L / 2, 0, z), (.05, W - .08, .05), .005)
    hole = lambda n, m, w, h: [(w * (i + .14) / n, w * (i + .86) / n, h * (j + .14) / m, h * (j + .86) / m) for i in range(n) for j in range(m)]
    for sy in (-1, 1):
        K.slab('orange:basket side mesh', lambda u, v, d: Vector((u - L / 2 + .04, sy * (W / 2 - .01) - sy * d, .12 + v)), [0, L - .08], [0, H - .17], .004, hole(20, 9, L - .08, H - .17))
    for sx in (-1, 1):
        K.slab('orange:basket end mesh', lambda u, v, d: Vector((sx * (L / 2 - .01) - sx * d, u - W / 2 + .04, .12 + v)), [0, W - .08], [0, H - .17], .004, hole(13, 9, W - .08, H - .17))
    K.box('orange:basket floor', (0, 0, .07), (L - .06, W - .06, .010), .002)
    for sy in (-.3, .3):
        for d in (-.11, .11):
            K.box('orange:fork pocket wall', (0, sy + d, .035), (L - .1, .010, .06), .002)
    for sx in (-1, 1):                                                   # slings laid over the load to a master link
        for sy in (-1, 1):
            K.rope([(sx * L / 2, sy * W / 2, H + .12), (sx * L * .36, sy * W * .30, H + .10), (sx * .20, sy * .12, H - .12), (.05 * sx, .03 * sy, H - .13)], .010, 'lifting sling', 'steel')
    K.tube('steel:master link', [(.10 * math.cos(a), .055 * math.sin(a), H - .11) for a in [2 * PI * i / 16 for i in range(16)]], .012, 8, True)
    # load: a gear motor on its pallet and two tool cases
    for i in range(6):
        K.box('wood:pallet board', (-.42, -.42 + .165 * i, .20), (.95, .10, .022), .003)
    for x in (-.85, -.42, .02):
        K.box('wood:pallet bearer', (x, 0, .135), (.10, 1.02, .095), .004)
    K.lathe('grey:gear motor housing', (-.85, 0, .47), X, [(0, .10), (.02, .19), (.05, .20), (.40, .20), (.42, .23), (.45, .23), (.46, .16), (.70, .15), (.72, .08), (.80, .045), (.88, .045)], 28)
    for i in range(18):
        with K.at(move(-.62, 0, .47) @ turn(20 * i, 'X')):
            K.box('grey:gear motor cooling fin', (0, 0, .212), (.30, .008, .030), .002)
    K.box('grey:gear motor terminal box', (-.62, .20, .60), (.16, .10, .13), .012, Matrix.Rotation(-.9, 3, 'X'))
    for i in range(8):
        K.bolt((-.40, .205 * math.cos(i * PI / 4), .47 + .205 * math.sin(i * PI / 4)), X, .014, 'gear motor bolt')
    for y in (-.16, .16):
        K.box('grey:gear motor foot', (-.60, y, .235), (.36, .10, .05), .006)
    for i, (y, m) in enumerate(((-.28, 'dark'), (.28, 'yellow'))):
        K.box(f'{m}:tool case', (.55, y, .24), (.62, .44, .30), .03)
        K.box(f'{m}:tool case lid', (.55, y, .43), (.63, .45, .07), .025)
        for d in (-.18, .18):
            K.box('steel:tool case latch', (.55 + d, y - .232, .39), (.05, .012, .08), .003)
        K.tube('steel:tool case handle', [(.47, y, .465), (.47, y, .495), (.63, y, .495), (.63, y, .465)], .008, 6)


def drum(K):
    p = [(0, .27), (.015, .285), (.03, .285), (.04, .278), (.28, .278), (.29, .288), (.31, .288), (.32, .278), (.57, .278), (.58, .288), (.60, .288), (.61, .278), (.84, .278), (.85, .285), (.87, .285), (.872, .272), (.855, .268), (.854, .01)]
    K.lathe('green:oil drum', (0, 0, 0), Z, p, 30)
    K.lathe('steel:oil drum bung', (.19, 0, .85), Z, [(0, .032), (.014, .032), (.016, .022)], 12)
    K.lathe('steel:oil drum bung', (-.20, .02, .85), Z, [(0, .020), (.012, .020), (.014, .014)], 12)


def cargo(K):
    z = lambda x: sheer(x) + .002
    for sx in (-1, 1):
        for sy in (-1, 1):
            K.box('steel:container deck lock', (6.75 + sx * 1.40, 1.75 + sy * 1.13, z(6.75) + .02), (.20, .18, .05), .008)
    with K.at(move(6.75, 1.75, z(6.75) + .045)):
        container(K)
    with K.at(move(9.05, -2.05, z(9.05) + .03) @ turn(-3)):
        basket(K)
    with K.at(move(9.45, 1.75, z(9.5) + .005) @ turn(4)):                # drums on a pallet
        for i in range(7):
            K.box('wood:pallet board', (0, -.54 + .18 * i, .135), (1.2, .12, .022), .003)
        for x in (-.54, 0, .54):
            for y in (-.50, 0, .50):
                K.box('wood:pallet block', (x, y, .062), (.12, .12, .10), .004)
            K.box('wood:pallet stringer', (x, 0, .118), (.12, 1.2, .018), .003)
        for x in (-.295, .295):
            for y in (-.295, .295):
                K.put('drum', drum, move(x, y, .147) @ turn(90 * (x > 0) + 40 * (y > 0)))
        o = [(x, y) for x, y in rrect(-.585, .585, -.585, .585, .28, 6)]
        for h in (.42, .78):
            K.tube('orange:drum strap', [(x, y, .147 + h) for x, y in o], .003, 6, True, rz=.022)
            K.box('steel:strap ratchet', (.592, .02, .147 + h), (.03, .12, .06), .006)
    # chest with drawers and lid by the starboard rail
    with K.at(move(6.55, -2.85, z(6.55)) @ turn(3)):
        for sx in (-.5, .5):
            K.box('steel:tool chest skid', (sx, 0, .035), (.08, .80, .07), .006)
        K.box('grey:tool chest', (0, 0, .44), (1.35, .82, .74), .02)
        K.box('grey:tool chest lid', (0, 0, .835), (1.39, .86, .05), .015)
        for sx in (-.45, .45):
            K.cyl('steel:tool chest hinge', (sx - .08, -.43, .81), (sx + .08, -.43, .81), .012, 8)
            K.box('steel:tool chest latch', (sx, .435, .78), (.06, .02, .13), .004)
            K.lathe('brass:tool chest padlock', (sx, .455, .66), Z, [(0, .022), (.045, .022), (.05, .016)], 10)
        for sx in (-1, 1):
            K.tube('steel:tool chest carrying handle', [(sx * .68, -.10, .55), (sx * .73, -.10, .52), (sx * .73, .10, .52), (sx * .68, .10, .55)], .010, 6)
        K.plate((0, .411, .5), Y, .20, .12)
    # chain lashings with tensioners from the container castings and the basket to the deck rings
    def lash(a, b):
        a, b = Vector(a), Vector(b)
        d = (b - a).normalized()
        m, n = a.lerp(b, .34), a.lerp(b, .58)
        K.chain([a, m], .010, 'lashing chain link')
        K.chain([n, b], .010, 'lashing chain link')
        K.cyl('steel:lashing screw', m, m.lerp(n, .32), .010, 10, 0)
        K.cyl('steel:lashing screw', m.lerp(n, .68), n, .010, 10, 0)
        K.lathe('yellow:lashing tensioner', m.lerp(n, .2), d, [(0, .014), (.02, .022), ((n - m).length * .6 - .02, .022), ((n - m).length * .6, .014)], 12)
        K.beam('yellow:lashing tensioner lever', m.lerp(n, .45), m.lerp(n, .45) + Vector((.05, .03, .16)), .020, .008, .002, X)
        K.torus('steel:lashing hook', a, d.orthogonal(), .026, .008, 14, 6)
        K.torus('steel:lashing hook', b, d.orthogonal(), .026, .008, 14, 6)
    for sx in (-1, 1):
        lash((6.75 + sx * 1.40, .53, 3.75), (6.75 + sx * .55, .02, z(6.75) + .04))
        lash((6.75 + sx * 1.40, 2.98, 3.75), (6.75 + sx * .55, 3.62, z(6.75) + .04))
        for sy in (-1, 1):
            lash((9.05 + sx * .95, -2.05 + sy * .65, z(9) + .92), (9.05 + sx * 1.45, -2.05 + sy * .95, z(9) + .04))


# ---------------------------------------------------------------- crane
def crane(K):
    b = Vector((4.35, 3.35, sheer(4.35)))
    K.flange('yellow:crane base flange', b + Vector((0, 0, .015)), Z, .10, .36, .030, 32)
    for i in range(12):
        a = 2 * PI * i / 12
        K.bolt(b + Vector((.31 * math.cos(a), .31 * math.sin(a), .030)), Z, .024, 'crane base bolt')
    for i in range(8):
        with K.at(Matrix.Translation(b) @ turn(22.5 + 45 * i)):
            K.extrude('yellow:crane base gusset', [(.18, -.007, .03), (.33, -.007, .03), (.185, -.007, .28)], (0, .014, 0))
    K.lathe('yellow:crane pedestal', b + Vector((0, 0, .03)), Z, [(0, .195), (.95, .195), (.97, .25), (1.01, .25)], 28)
    K.flange('steel:crane slewing ring', b + Vector((0, 0, 1.075)), Z, .15, .245, .065, 36)
    for i in range(16):
        a = 2 * PI * i / 16
        K.bolt(b + Vector((.222 * math.cos(a), .222 * math.sin(a), 1.02)), -Z, .014, 'slewing ring bolt')
    K.lathe('yellow:crane turntable', b + Vector((0, 0, 1.11)), Z, [(0, .25), (.03, .25), (.05, .20), (.12, .19)], 28)
    K.lathe('dark:slewing motor', b + Vector((-.17, -.17, 1.23)), Z, [(-.10, .05), (0, .06), (.02, .075), (.05, .075), (.06, .055), (.22, .055), (.24, .04)], 16)
    with K.at(Matrix.Translation(b)):                                    # boom folded forward, along +x
        for s in (-1, 1):
            K.extrude('yellow:king post cheek', [(-.17, s * .125, 1.21), (.17, s * .125, 1.21), (.15, s * .125, 1.75), (.10, s * .125, 2.35), (-.06, s * .125, 2.40), (-.15, s * .125, 2.25)], (0, s * .022, 0))
            K.lathe('steel:boom foot pin washer', (.02, s * .147, 2.27), (0, s, 0), [(0, .058), (.010, .058), (.012, .05)], 16)
            K.lathe('steel:ram foot pin washer', (.10, s * .147, 1.42), (0, s, 0), [(0, .046), (.010, .046), (.012, .04)], 16)
        K.box('yellow:king post back plate', (-.155, 0, 1.75), (.016, .25, .98), .004, Matrix.Rotation(.02, 3, 'Y'))
        K.cyl('steel:boom foot pin', (.02, -.165, 2.27), (.02, .165, 2.27), .035, 16)
        K.cyl('steel:ram foot pin', (.10, -.165, 1.42), (.10, .165, 1.42), .027, 14)
        a, e = Vector((.02, 0, 2.27)), Vector((3.05, 0, 2.86))
        d = (e - a).normalized()
        n = d.cross(-Y).normalized()
        n = n if n.z > 0 else -n
        w = [(0, .13), (.7, .17), (1.6, .15), ((e - a).length, .10)]
        up = [a + d * t + n * h for t, h in w]
        dn = [a + d * t - n * h for t, h in w]
        for s in (-1, 1):
            K.extrude('yellow:main boom side plate', [p + Vector((0, s * .080, 0)) for p in up] + [p + Vector((0, s * .080, 0)) for p in reversed(dn)], (0, s * .012, 0))
        for nm, L in (('top', up), ('bottom', dn)):
            sg = 1 if nm == 'top' else -1
            K.skin(f'yellow:main boom {nm} plate', [[p + Vector((0, y, 0)) for y in (-.098, .098)] for p in L], [[p + n * sg * .012 + Vector((0, y, 0)) for y in (-.098, .098)] for p in L])

        def ram(p, q, r, stroke, nm):
            p, q = Vector(p), Vector(q)
            t = (q - p).normalized()
            L = (q - p).length
            K.lathe(f'yellow:{nm} cylinder', p, t, [(0, r * .7), (.03, r), (L * stroke, r), (L * stroke + .004, r * 1.15), (L * stroke + .05, r * 1.15), (L * stroke + .055, r * .8)], 20)
            K.cyl(f'chrome:{nm} rod', p + t * (L * stroke - .05), q - t * .03, r * .55, 16, 0)
            for o in (p, q):
                K.ring(f'steel:{nm} eye', o, Y, [(-.05, .028), (-.05, .055), (.05, .055), (.05, .028)], 18)
            for k in (.12, .88):
                c = p + t * (L * stroke * k)
                K.lathe(f'steel:{nm} port', c + n * r * .9, n, [(0, .018), (.03, .018), (.032, .013), (.05, .013)], 8)
            return p + t * (L * stroke * .12) + n * r, p + t * (L * stroke * .88) + n * r
        p1, p2 = ram((.10, 0, 1.42), a + d * 1.12 - n * .20, .062, .62, 'boom ram')
        for s in (-1, 1):
            c = a + d * 1.12
            K.extrude('yellow:boom ram lug', [c - d * .10 - n * .16 + Vector((0, s * .055, 0)), c + d * .10 - n * .16 + Vector((0, s * .055, 0)), c + d * .05 - n * .25 + Vector((0, s * .055, 0)), c - d * .05 - n * .25 + Vector((0, s * .055, 0))], (0, s * .014, 0))
        # knuckle: folded back under the main boom, in three telescoping lengths
        k0 = e + Vector((.02, 0, -.05))
        kd = Vector((-1, 0, -.14)).normalized()
        kn = Vector((-.14, 0, 1)).normalized() if False else kd.cross(Y).normalized()
        kn = kn if kn.z > 0 else -kn
        o = k0 - kn * .26
        R = Matrix((kd, Y, kd.cross(Y))).transposed()
        for s in (-1, 1):
            K.extrude('yellow:knuckle cheek', [k0 + Vector((-.11, s * .100, .09)), k0 + Vector((.09, s * .100, .09)), k0 + Vector((.12, s * .100, -.36)), k0 + Vector((-.20, s * .100, -.36))], (0, s * .014, 0))
        K.cyl('steel:knuckle pin', k0 + Vector((0, -.135, 0)), k0 + Vector((0, .135, 0)), .032, 16)
        for i, (l0, l1, w1, h1) in enumerate(((.0, 1.35, .17, .20), (.9, 1.75, .135, .16), (1.4, 2.10, .100, .12))):
            K.box('yellow:telescope section', o + kd * (l0 + l1) / 2, (l1 - l0, w1, h1), .012, R)
            K.box('steel:telescope collar', o + kd * (l1 - .03), (.05, w1 + .03, h1 + .03), .008, R)
        tip = o + kd * 2.14
        K.box('steel:boom tip fork', tip, (.12, .07, .14), .012, R)
        p3, p4 = ram(a + d * 1.75 - n * .19, k0 + Vector((-.12, 0, -.30)), .05, .55, 'knuckle ram')
        K.cyl('dark:extension ram', o + kd * .10 + Vector((0, .13, 0)), o + kd * 1.25 + Vector((0, .13, 0)), .032, 14)
        K.cyl('chrome:extension ram rod', o + kd * 1.22 + Vector((0, .13, 0)), o + kd * 1.72 + Vector((0, .13, 0)), .016, 12)
        # hook with its block
        h = tip + Vector((-.02, 0, -.10))
        K.torus('steel:hook shackle', h, Y, .035, .010, 16, 7)
        K.lathe('yellow:hook swivel', h + Vector((0, 0, -.12)), Z, [(0, .03), (.02, .045), (.06, .045), (.08, .02)], 14)
        K.tube('steel:crane hook', [h + Vector(q) for q in ((0, 0, -.11), (0, 0, -.17), (.035, 0, -.21), (.05, 0, -.26), (.02, 0, -.31), (-.035, 0, -.305), (-.06, 0, -.26), (-.055, 0, -.235))], .017, 9)
        K.beam('steel:hook latch', h + Vector((.012, 0, -.18)), h + Vector((-.052, 0, -.24)), .020, .005, .001, Y)
        # valve block with levers, tank, hoses
        K.box('dark:crane valve block', (-.24, 0, 1.52), (.14, .40, .14), .008)
        for i in range(6):
            y = -.15 + .06 * i
            K.beam('steel:crane lever', (-.27, y, 1.58), (-.33, y, 1.76), .010, .006, .002, X)
            K.lathe('dark:crane lever knob', (-.326, y, 1.75), (-.3, 0, 1), [(0, .006), (.01, .014), (.03, .014), (.04, .006)], 10)
        K.box('yellow:crane oil tank', (-.27, 0, 1.92), (.20, .34, .36), .025)
        K.lathe('steel:crane oil filler', (-.27, .08, 2.10), Z, [(0, .03), (.02, .03), (.022, .036), (.04, .036), (.045, .028)], 12)
        K.plate((-.371, 0, 1.95), -X, .14, .08)
        for i in range(6):
            y = -.075 + .03 * i
            tgt = (p1, p2, p3, p4)[i % 4]
            if i < 2:
                K.hose('dark:crane hose', [(-.17, y, 1.55), (-.05, y * .8, 1.66), (.06, y * .7, 1.60), tgt + Vector((0, y * .3, .05)), tgt], .010, 7)
            else:
                m1 = a + d * .2 + n * .22 + Vector((0, y, 0))
                m2 = a + d * 1.6 + n * .20 + Vector((0, y, 0))
                m3 = e + n * .16 + Vector((-.12, y, 0))
                end = tgt + Vector((0, y * .3, .02)) if i < 4 else o + kd * .15 + Vector((0, .13, .05))
                K.hose('dark:crane hose', [(-.17, y, 1.56), (-.21, y, 1.80), (-.20, y, 2.35), m1, m2, m3, e + Vector((.24, y * .8, .02)), e + Vector((.16, y * .8, -.22)), end], .010, 7)
        for t in (.45, 1.0, 1.55, 2.1, 2.6):
            c = a + d * t + n * (.185 if t < 2 else .145)
            K.box('steel:crane hose clamp', c + n * .012, (.035, .20, .012), .002, Matrix((d, Y, d.cross(Y))).transposed())
            for s in (-1, 1):
                K.bolt(c + n * .018 + Vector((0, s * .088, 0)), n, .008, 'hose clamp bolt')


def winch(K):
    """mooring winch on the after deck: frame, drum with wire, gearbox, motor, brake"""
    with K.at(move(-11.35, 0, 2.352)):
        for sy in (-.52, .52):
            K.box('grey:winch frame foot', (0, sy, .012), (.70, .16, .024), .004)
            K.extrude('grey:winch side frame', [(-.28, sy - .012, .024), (.28, sy - .012, .024), (.12, sy - .012, .50), (-.12, sy - .012, .50)], (0, .024, 0))
            for sx in (-.27, .27):
                for d in (-.05, .05):
                    K.bolt((sx, sy + d, .024), Z, .016, 'winch frame bolt')
            K.ring('steel:winch bearing housing', (0, sy, .36), Y, [(-.045, .045), (-.045, .09), (.045, .09), (.045, .045)], 20)
        K.cyl('steel:winch shaft', (0, -.70, .36), (0, .64, .36), .045, 18)
        K.lathe('grey:winch drum', (0, -.40, .36), Y, [(0, .11), (.80, .11)], 26)
        for y in (-.41, .41):
            K.flange('grey:winch drum flange', (0, y, .36), Y, .05, .27, .018, 32)
        for lay, r in enumerate((.121, .139, .157, .175)):
            n = 40 - lay
            pts = [(r * math.cos(2 * PI * i / 14), -.385 + .77 * i / (14 * n) if lay % 2 == 0 else .385 - .77 * i / (14 * n), .36 + r * math.sin(2 * PI * i / 14)) for i in range(14 * n + 1)]
            K.tube('steel:winch wire layer', pts, .0092, 6)
        K.rope([(-.175, .1, .36), (-.30, .1, .20), (-.75, .05, .05), (-1.45, .0, .06)], .009, 'winch wire end', 'steel')
        K.lathe('grey:winch gearbox', (0, .56, .36), Y, [(0, .10), (.02, .17), (.20, .17), (.22, .13), (.30, .12), (.31, .08)], 24)
        for i in range(8):
            K.bolt((.150 * math.cos(i * PI / 4), .78, .36 + .150 * math.sin(i * PI / 4)), Y, .012, 'winch gearbox bolt')
        K.lathe('dark:winch motor', (0, .87, .36), Y, [(0, .10), (.03, .105), (.22, .105), (.25, .06)], 20)
        K.lathe('steel:warping head', (0, -.60, .36), -Y, [(0, .13), (.03, .10), (.17, .09), (.24, .13), (.27, .13), (.28, .10)], 24)
        K.ring('steel:winch brake band', (0, -.452, .36), Y, [(-.025, .275), (-.025, .287), (.025, .287), (.025, .275)], 32)
        K.cyl('steel:winch brake screw', (.20, -.452, .52), (.20, -.452, .82), .012, 10)
        K.torus('steel:winch brake wheel', (.20, -.452, .82), Z, .09, .010, 22, 7)
        for i in range(3):
            K.beam('steel:winch brake wheel spoke', (.20, -.452, .82), (.20 + .088 * math.cos(2.1 * i), -.452 + .088 * math.sin(2.1 * i), .82), .012, .008, .002)
        for i in range(2):
            K.hose('dark:winch hose', [(.04 + .08 * i - .08, 1.06, .46), (.05 + .1 * i, 1.22, .42), (.15 + .1 * i, 1.25, .12), (.55, 1.10 + .06 * i, .03), (1.0, 1.0 + .05 * i, .02)], .014, 7)
        K.plate((0, .66, .531), Z, .12, .07, X)


# ---------------------------------------------------------------- bow platform, stern platforms, water jets, engine
def grating(K, x0, x1, y0, y1, z, name):
    n = max(2, round((y1 - y0) / .040))
    for i in range(n + 1):
        K.box(f'alu:{name} bearing bar', ((x0 + x1) / 2, y0 + (y1 - y0) * i / n, z - .015), (x1 - x0, .005, .030), .001)
    m = max(2, round((x1 - x0) / .10))
    for i in range(m + 1):
        K.box(f'alu:{name} cross rod', (x0 + (x1 - x0) * i / m, (y0 + y1) / 2, z - .004), (.007, y1 - y0, .007), .001)


def bow_platform(K):
    z = 3.02
    x0, x1, h = 12.02, 13.62, .88
    grating(K, x0 + .03, x1 - .16, -h + .03, h - .03, z, 'bow step')
    for s in (1, -1):
        K.box('alu:bow step side beam', ((x0 + x1) / 2, s * h, z - .05), (x1 - x0, .035, .12), .005)
        for x in (x0 + .10, x0 + .75, 13.12):
            K.box('alu:bow step leg', (x, s * h, (sheer(x) + z - .11) / 2), (.07, .035, z - .11 - sheer(x)), .005)
            K.box('alu:bow step leg foot', (x, s * h, sheer(x) + .006), (.14, .11, .012), .003)
            for d in (-.05, .05):
                K.bolt((x + d, s * (h + .035), sheer(x) + .012), Z, .010, 'bow step bolt')
        path = spline([(13.42, s * .90, z + .01), (13.42, s * .90, z + .85), (13.32, s * .90, z + 1.10), (12.9, s * .90, z + 1.13), (12.2, s * .90, z + 1.05), (11.82, s * .90, z + .92), (11.74, s * .90, z + .5), (11.74, s * .90, sheer(11.74) + .01)], 5)
        K.tube('yellow:bow hand rail', path, .028, 18)
        K.wet.append((path, .028))
        for q in (path[8:14], path[24:30]):                              # grip tape
            K.tube('dark:bow rail grip tape', q, .0292, 18)
        K.tube('yellow:bow middle rail', [(13.42, s * .90, z + .52), (12.1, s * .90, z + .52), (11.74, s * .90, z + .42)], .019, 14)
        for x in (12.35, 12.95):
            top = min((p for p in path if p.z > z + .7), key=lambda p: abs(p.x - x)).z
            K.cyl('yellow:bow rail post', (x, s * .90, z), (x, s * .90, top - .02), .021, 16, 0)
        for p in ((13.42, s * .90, z), (11.74, s * .90, sheer(11.74)), (12.35, s * .90, z), (12.95, s * .90, z)):
            K.lathe('yellow:bow rail foot', p, Z, [(0, .055), (.010, .055), (.014, .034), (.03, .030)], 14)
            for i in range(3):
                K.bolt((p[0] + .042 * math.cos(2.1 * i), p[1] + .042 * math.sin(2.1 * i), p[2] + .010), Z, .008, 'bow rail bolt')
    for i in range(16):
        K.box('yellow:step nosing' if i % 2 else 'dark:step nosing', (x1 - .075, (i - 7.5) * .108, z), (.14, .107, .010), .002)
    for i, (x, zz) in enumerate(((11.62, 2.74), (11.86, 2.88))):
        K.box('alu:bow step tread', (x, 0, zz), (.24, 1.62, .030), .005)
        for s in (-1, 1):
            K.box('alu:bow step tread bracket', (x, s * .80, (zz + sheer(x)) / 2), (.20, .012, zz - sheer(x) - .02), .002)


def jet(K):
    """water jet behind the transom, looking aft along -x, origin on the shaft line at the transom"""
    A = -X
    K.flange('steel:jet mounting flange', (-.035, 0, 0), A, .27, .43, .030, 36)
    for i in range(16):
        a = 2 * PI * i / 16
        K.bolt((-.050, .395 * math.cos(a), .395 * math.sin(a)), A, .018, 'jet mounting bolt')
    K.ring('steel:jet pump housing', (-.05, 0, 0), A, [(0, .275), (0, .33), (.26, .315), (.27, .345), (.30, .345), (.30, .26)], 32)
    for i in range(6):
        with K.at(move(-.20, 0, 0) @ turn(60 * i, 'X')):
            K.box('steel:jet housing rib', (0, 0, .335), (.24, .012, .05), .003)
    for i in range(12):
        a = 2 * PI * i / 12
        K.bolt((-.35, .328 * math.cos(a), .328 * math.sin(a)), A, .012, 'jet nozzle bolt')
    K.ring('steel:jet nozzle', (-.36, 0, 0), A, [(0, .255), (0, .325), (.03, .31), (.30, .22), (.33, .22), (.33, .185)], 30)
    K.lathe('steel:jet hub cone', (-.10, 0, 0), A, [(0, .10), (.20, .10), (.40, .05), (.46, .01)], 20)
    for i in range(7):
        with K.at(move(-.30, 0, 0) @ turn(360 / 7 * i, 'X')):
            K.box('steel:jet stator blade', (0, 0, .175), (.20, .010, .17), .003, Matrix.Rotation(.25, 3, 'Z'))
    K.ring('steel:jet steering nozzle', (-.66, 0, 0), A, [(0, .235), (0, .265), (.30, .235), (.42, .225), (.42, .20), (.28, .21)], 30)
    for s in (-1, 1):
        K.cyl('steel:jet steering pin', (-.74, 0, s * .22), (-.74, 0, s * .34), .028, 14)
        K.box('steel:jet steering lug', (-.60, 0, s * .305), (.34, .10, .020), .005)
        K.beam('steel:reversing bucket arm', (-.86, s * .275, .02), (-1.24, s * .29, .24), .018, .085, .006, Y)
        K.cyl('steel:reversing bucket pin', (-.86, s * .235, .02), (-.86, s * .32, .02), .026, 14)
    arc = [math.radians(-10 + 13 * i) for i in range(9)]
    P = [[Vector((-1.02 - .26 * math.cos(a), y, .22 + .26 * math.sin(a))) for a in arc] for y in (-.28, .28)]
    Q = [[Vector((-1.02 - .245 * math.cos(a), y, .22 + .245 * math.sin(a))) for a in arc] for y in (-.28, .28)]
    K.skin('steel:reversing bucket', P, Q)

    def ram(p, q, nm):
        p, q = Vector(p), Vector(q)
        t = (q - p).normalized()
        L = (q - p).length
        K.lathe(f'grey:{nm} cylinder', p, t, [(0, .025), (.02, .038), (L * .6, .038), (L * .6 + .005, .044), (L * .6 + .04, .044), (L * .6 + .045, .03)], 16)
        K.cyl(f'chrome:{nm} rod', p + t * L * .58, q, .018, 12, 0)
        K.torus(f'steel:{nm} clevis', q, Y, .026, .010, 14, 7)
        return p + t * .06 + Vector((0, 0, .035)), p + t * (L * .55) + Vector((0, 0, .035))
    a, b = ram((-.04, .12, .52), (-1.10, .12, .50), 'bucket ram')
    c, d = ram((-.04, .36, .10), (-.62, .285, .06), 'steering ram')
    for i, p in enumerate((a, b, c, d)):
        K.hose('dark:jet hose', [p, p + Vector((-.02, .02, .10)), Vector((-.06, .16 + .05 * i, .60)), Vector((.0, .16 + .05 * i, .62))], .010, 7)
    for i in range(4):
        K.lathe('steel:jet hose bulkhead union', (.0, .16 + .05 * i, .62), A, [(0, .024), (.02, .024), (.022, .016), (.05, .016)], 6)
    K.ring('zinc:jet anode ring', (-.345, 0, 0), A, [(0, .345), (0, .365), (.022, .365), (.022, .345)], 28)
    K.lathe('steel:jet oil filler', (-.18, .06, .335), Z, [(0, .022), (.05, .022), (.052, .03), (.07, .03)], 6)


def stern(K):
    for s in (1, -1):
        M = Matrix.Scale(-1, 4, Y) if s < 0 else Matrix()
        K.put('jet', jet, M @ move(-13.32, 2.95, .12))
        # platform over the jet
        z, x0, x1, y0, y1 = 1.02, -14.95, -13.36, 1.80, 4.22
        grating(K, x0 + .04, x1, min(s * y0, s * y1), max(s * y0, s * y1), z, 'jet guard')
        o = [(x0, s * y0), (x0, s * y1), (x1, s * y1)]
        K.tube('alu:jet guard frame', spline([(x1, s * y0, z - .03), (x0 + .15, s * y0, z - .03), (x0, s * (y0 + .15), z - .03), (x0, s * (y1 - .25), z - .03), (x0 + .22, s * y1, z - .03), (x1, s * y1, z - .03)], 5), .042, 12)
        K.tube('rubber:jet guard fender', spline([(x0 - .03, s * (y0 + .15), z - .04), (x0 - .05, s * 3, z - .04), (x0 - .03, s * (y1 - .25), z - .04), (x0 + .22, s * (y1 + .05), z - .04), (x1 + .05, s * (y1 + .05), z - .04)], 5), .055, 10)
        for y in (y0 + .02, 2.95 - .55, 2.95 + .55, y1 - .02):
            K.cyl('alu:jet guard strut', (x1, s * y, .42), (x0 + .55, s * y, z - .06), .028, 10)
            K.flange('alu:jet guard strut flange', (-13.325, s * y, .42), X, .01, .06, .012, 16)
            for i in range(4):
                K.bolt((-13.331, s * y + .043 * math.cos(i * PI / 2 + .8), .42 + .043 * math.sin(i * PI / 2 + .8)), -X, .009, 'jet guard bolt')
        for i in range(4):                                               # ladder to the deck
            K.cyl('alu:stern ladder rung', (-13.44, s * 2.90, 1.26 + .29 * i), (-13.44, s * 3.32, 1.26 + .29 * i), .015, 10)
        for y in (2.90, 3.32):
            K.tube('rail:stern ladder stile', spline([(-13.44, s * y, 1.03), (-13.44, s * y, 2.30), (-13.40, s * y, 3.25), (-13.28, s * y, 3.44), (-13.14, s * y, 3.30), (-13.12, s * y, 2.36)], 4), .019, 10)
        for i in range(5):                                               # folded ladder into the water
            K.cyl('alu:boarding ladder rung', (-15.03, s * 3.6, 1.00 - .27 * i), (-15.03, s * 4.0, 1.00 - .27 * i), .014, 8)
        for y in (3.6, 4.0):
            K.cyl('alu:boarding ladder stile', (-15.03, s * y, 1.10), (-15.03, s * y, -.20), .017, 10)
        K.put('nav stern', lambda k: nav(k, 'lens', 'stern lamp'), move(-13.10, s * 1.2, 3.46) if s > 0 else move(-13.10, -1.2, 3.46))
        for z1 in (.95, 1.55):
            K.box('zinc:transom anode', (-13.34, s * 1.0, z1), (.045, .30, .08), .015)
    # store on the after deck
    with K.at(move(-9.55, 0, 2.352)):
        for sx in (-.6, .6):
            K.box('alu:deck store skid', (sx, 0, .03), (.10, 2.1, .06), .006)
        K.box('white:deck store body', (0, 0, .49), (1.45, 2.2, .86), .03)
        for s in (-1, 1):
            K.box('white:deck store lid', (0, s * .56, .945), (1.50, 1.10, .055), .018)
            K.tube('rail:deck store lid handle', [(.50, s * .56 - .10, .97), (.50, s * .56 - .10, 1.01), (.50, s * .56 + .10, 1.01), (.50, s * .56 + .10, .97)], .008, 6)
            for d in (-.35, .35):
                K.cyl('steel:deck store hinge', (-.755, s * .56 + d - .06, .93), (-.755, s * .56 + d + .06, .93), .012, 8)
                K.box('steel:deck store clip', (.745, s * .56 + d, .86), (.018, .05, .12), .004)
            K.cyl('steel:deck store gas strut', (.1, s * 1.11, .55), (.45, s * 1.11, .90), .011, 8)
        K.plate((.727, 0, .6), X, .24, .14, name='notice plate')
        for i in range(8):
            K.box('dark:deck store vent slat', (.73, -.75, .30 + .035 * i), (.012, .40, .014), .003, Matrix.Rotation(.5, 3, 'Y'))
    # hose reel by the cabin
    with K.at(move(-7.55, -2.1, 2.352)):
        for s in (-1, 1):
            K.extrude('grey:hose reel stand', [(-.22, s * .36, 0), (.22, s * .36, 0), (.05, s * .36, .56), (-.05, s * .36, .56)], (0, s * .012, 0))
            K.flange('red:hose reel flange', (0, s * .29, .50), Y, .06, .36, .010, 32)
            K.lathe('steel:hose reel bearing', (0, s * .372, .50), (0, s, 0), [(0, .05), (.03, .05), (.035, .03)], 14)
        K.cyl('red:hose reel drum', (0, -.285, .50), (0, .285, .50), .13, 22, 0)
        for lay, r in enumerate((.155, .20, .245, .285)):
            n = 11
            K.tube('dark:hose reel hose', [(r * math.cos(2 * PI * i / 18), (-.255 + .51 * i / (18 * n)) * (1 if lay % 2 == 0 else -1), .50 + r * math.sin(2 * PI * i / 18)) for i in range(18 * n + 1)], .0225, 8)
        K.beam('steel:hose reel crank', (0, .41, .50), (.15, .41, .62), .02, .012, .003, Y)
        K.cyl('dark:hose reel crank grip', (.15, .41, .62), (.15, .52, .62), .014, 10)


def engine(K):
    """twelve cylinder diesel under the after deck, output aft (-x); origin on the crankshaft at the middle"""
    K.box('green:engine crankcase', (0, 0, .02), (1.75, .62, .52), .03)
    K.box('green:engine oil pan', (0, 0, -.30), (1.60, .46, .18), .04)
    for s in (1, -1):
        R = Matrix.Rotation(-s * .72, 3, 'X')
        at = lambda x, y, z: Vector((x, 0, .10)) + R @ Vector((0, y, z))
        K.box('green:engine cylinder bank', at(0, 0, .30), (1.65, .32, .36), .015, R)
        for i in range(6):
            x = -.675 + .27 * i
            K.box('green:engine cylinder head', at(x, 0, .52), (.255, .33, .09), .008, R)
            K.box('alu:engine rocker cover', at(x, 0, .60), (.225, .24, .08), .025, R)
            for dx in (-.09, .09):
                for dy in (-.10, .10):
                    K.bolt(at(x + dx, dy, .635), R @ Z, .010, 'rocker cover bolt')
            K.tube('steel:engine fuel pipe', spline([at(x, -s * .02, .64), at(x + .03, -s * .10, .68), at(x + .02, -s * .20, .58), at(x, -s * .24, .42)], 4), .006, 6)
            K.tube('lag:engine exhaust branch', spline([at(x, s * .165, .52), at(x, s * .24, .53), at(x - .06, s * .28, .50)], 4), .042, 10)
        K.tube('lag:engine exhaust manifold', [at(-.95, s * .29, .49), at(.75, s * .29, .49)], .070, 14)
        for i in range(6):
            K.torus('steel:lagging band', at(-.80 + .29 * i, s * .29, .49), X, .072, .004, 20, 5)
        t = at(-1.02, s * .20, .62)
        K.lathe('steel:turbocharger turbine', t, X, [(-.12, .07), (-.10, .12), (0, .14), (.06, .12), (.07, .06)], 22)
        K.lathe('alu:turbocharger compressor', t + Vector((-.13, 0, 0)), -X, [(0, .06), (.02, .12), (.09, .13), (.13, .08), (.20, .07)], 22)
        K.lathe('white:engine air filter', t + Vector((-.33, 0, 0)), -X, [(0, .075), (.02, .13), (.28, .13), (.30, .11)], 24)
    K.box('alu:engine inlet manifold', (0, 0, .53), (1.55, .20, .17), .04)
    K.box('grey:engine charge cooler', (.62, 0, .74), (.50, .36, .26), .03)
    K.box('grey:engine control box', (-.2, 0, .70), (.40, .26, .14), .012)
    for i in range(6):
        K.hose('dark:engine cable', [(-.2 + .05 * i, .12, .72), (-.25 + .06 * i, .22, .70), (-.5 + .2 * i, .30, .62)], .007, 5, False)
    K.lathe('steel:engine flywheel', (-.90, 0, 0), -X, [(0, .30), (.09, .30), (.10, .20)], 32)
    K.lathe('steel:engine front pulley', (.90, 0, 0), X, [(0, .16), (.03, .16), (.04, .13), (.06, .13), (.07, .16), (.10, .16)], 26)
    K.box('grey:gearbox', (-1.28, 0, -.05), (.55, .60, .62), .05)
    for i in range(3):
        K.box('grey:gearbox rib', (-1.45 + .17 * i, 0, -.05), (.018, .64, .66), .004)
    K.lathe('steel:jet shaft coupling', (-1.56, 0, -.12), -X, [(0, .13), (.03, .13), (.035, .08), (.10, .08), (.105, .13), (.135, .13)], 24)
    K.cyl('steel:jet shaft', (-1.68, 0, -.12), (-3.6, 0, -.12), .055, 18)
    for sx in (-.65, .65):
        for s in (-1, 1):
            K.box('green:engine foot', (sx, s * .40, -.10), (.20, .22, .05), .008)
            K.lathe('rubber:engine mount', (sx, s * .44, -.20), Z, [(0, .07), (.02, .08), (.06, .06), (.075, .06)], 16)
            K.bolt((sx, s * .44, -.075), Z, .022, 'engine mount bolt')


def engines(K):
    for s in (1, -1):
        with K.at(move(-8.55, s * 2.95, .10)):
            for d in (-.44, .44):
                K.box('primer:engine bed', (-.2, d, -.32), (3.0, .10, .22), .006)
            K.put('engine', engine, Matrix())
        K.tube('red:fire main', [(-12.9, s * 1.95, 2.02), (10.5, s * 1.95, 2.02)], .030, 8)
        K.tube('grey:bilge main', [(-12.9, s * 2.12, 1.98), (6.5, s * 2.12, 1.98)], .024, 8)


# ---------------------------------------------------------------- what lies about on the foredeck
def bow_kit(K):
    dz = sheer

    # ribbed rubber mats on top of the bow fender, screwed down
    def mat(k):
        k.box('rubber:bow mat', (0, 0, 0), (.50, .635, .022), .006)
        k.join('rubber:bow mat ribs', lambda q: [q.box('rubber:rib', (-.215 + .0331 * j, 0, .014), (.014, .60, .010), .003) for j in range(14)])
        for sx in (-.20, .20):
            for sy in (-.27, .27):
                k.lathe('steel:bow mat screw', (sx, sy, .008), Z, [(0, .013), (.010, .013), (.012, .009), (.009, .004)], 10)
    for i in range(9):
        K.put('mat', mat, move(13.57, (i - 4) * .655, 2.832))
    # fall arrest posts either side of the step, line paid out from a drum
    for s in (1, -1):
        x, y = 11.45, s * 1.32
        z = dz(x)
        K.flange('yellow:lifeline post foot', (x, y, z + .008), Z, .03, .16, .016, 28)
        for i in range(8):
            K.bolt((x + .128 * math.cos(i * PI / 4), y + .128 * math.sin(i * PI / 4), z + .016), Z, .014, 'lifeline post bolt')
            if i % 2:
                with K.at(move(x, y, z) @ turn(45 * i)):
                    K.extrude('yellow:lifeline post gusset', [(.045, -.004, .016), (.140, -.004, .016), (.048, -.004, .17)], (0, .008, 0))
        top = spline([(x, y, z + .01), (x, y, z + 1.6), (x + .05, y - s * .02, z + 2.0), (x + .28, y - s * .12, z + 2.22), (x + .62, y - s * .28, z + 2.27)], 7)
        K.tube('yellow:lifeline post', top, .048, 18)
        for zz in (z + .55, z + 1.25):
            K.ring('retro:lifeline post reflective tape', (x, y, zz), Z, [(-.03, .0478), (-.03, .0488), (.03, .0488), (.03, .0478)], 22)
        e = Vector(top[-1])
        K.lathe('dark:lifeline post cap', e - Vector((.012, -s * .005, 0)), top[-1] - top[-2], [(0, .050), (.02, .050), (.026, .038)], 18)
        K.box('steel:lifeline eye', e + Vector((-.06, s * .028, -.065)), (.05, .012, .06), .008)
        K.tube('steel:lifeline shackle', [e + Vector((-.06 + .020 * math.cos(a), s * .028, -.105 + .028 * math.sin(a))) for a in [PI * i / 7 for i in range(14)]], .006, 7, True)
        c = e + Vector((-.06, s * .028, -.24))
        K.lathe('orange:lifeline drum housing', c - Vector((0, .055, 0)), Y, [(0, .06), (.006, .092), (.018, .102), (.050, .102), (.052, .098), (.058, .098), (.060, .102), (.092, .102), (.104, .092), (.110, .06)], 32)
        for i in range(6):
            a = PI * i / 3
            K.bolt(c + Vector((.082 * math.cos(a), .053, .082 * math.sin(a))), Y, .007, 'lifeline drum screw')
        K.tube('orange:lifeline drum handle', [c + Vector(q) for q in ((-.05, 0, .095), (-.045, 0, .13), (.045, 0, .13), (.05, 0, .095))], .010, 8)
        K.plate(c + Vector((0, -s * .0561, 0)), (0, -s, 0), .10, .06, name='notice plate')
        K.lathe('dark:lifeline guide', c + Vector((0, 0, -.095)), -Z, [(0, .024), (.012, .022), (.03, .012)], 12)
        q = Vector((x + .02, y - s * .055, z + 1.18))
        K.tube('steel:lifeline cable', spline([c + Vector((0, 0, -.12)), c.lerp(q, .5) + Vector((.05, 0, -.10)), q + Vector((0, 0, .11))], 6), .0028, 6)
        K.tube('steel:lifeline hook', [q + Vector(p) for p in ((0, 0, .10), (0, 0, .085), (.026, 0, .065), (.030, 0, .02), (.012, 0, -.015), (-.016, 0, -.005), (-.022, 0, .025))], .0065, 8)
        K.beam('steel:lifeline hook gate', q + Vector((-.022, 0, .025)), q + Vector((-.004, 0, .085)), .010, .006, .002, Y)
        K.torus('steel:lifeline parking ring', (x + .055, y - s * .055, z + 1.165), Y, .016, .004, 14, 6)
    # small lamps along the step, conduit along the deck edge
    for s in (1, -1):
        for x in (12.25, 12.75, 13.25):
            with K.at(frame((x, s * .855, 2.955), (0, -s, 0), (1, 0, 0))):
                K.box('dark:step lamp body', (0, 0, .008), (.13, .046, .016), .004)
                K.box('lamp:step lamp lens', (0, 0, .017), (.10, .024, .006), .002)
                for dx in (-.057, .057):
                    K.bolt((dx, 0, .016), Z, .005, 'step lamp screw')
        p = [(x, s * (half_deck(x) - .20), dz(x) + .022) for x in (4.2, 5.4, 6.6, 7.8, 9.0, 10.2, 11.2, 12.0)] + [(12.4, s * 1.4, dz(12.4) + .022), (12.5, s * .95, dz(12.4) + .022)]
        K.tube('alu:deck cable conduit', spline(p, 5), .013, 9)
        for a, b in zip(p[:-1], p[1:]):
            for t in (.25, .75):
                m = Vector(a).lerp(Vector(b), t)
                K.box('alu:conduit clip', m, (.022, .062, .030), .008)
                K.bolt((m.x, m.y - .024, m.z - .010), Z, .005, 'conduit clip screw')
    # anti-slip strips on the way to the step
    for i in range(6):
        x = 10.55 + .16 * i
        K.box('dark:anti-slip strip', (x, 0, dz(x) + .004), (.050, 1.5, .005), .001)
        for y in (-.70, 0, .70):
            K.lathe('steel:anti-slip strip screw', (x, y, dz(x) + .004), Z, [(0, .008), (.0045, .008), (.0055, .005)], 8)
    # boat hook in clips, lifebuoy, wash-down hydrant with its hose
    a, b = Vector((11.8, 2.62, 3.15)), Vector((9.7, 3.42, 3.15))
    d = (b - a).normalized()
    K.cyl('wood:boat hook pole', a, b, .019, 14, .003)
    K.lathe('alu:boat hook ferrule', a - d * .10, d, [(0, .012), (.02, .021), (.14, .021), (.15, .017)], 14)
    K.tube('alu:boat hook', [a - d * .08, a - d * .20, a - d * .235 + Vector((0, 0, -.02)), a - d * .22 + Vector((0, 0, -.055)), a - d * .16 + Vector((0, 0, -.065))], .009, 8)
    K.lathe('rubber:boat hook grip', b - d * .32, d, [(0, .020), (.01, .025), (.30, .025), (.325, .018)], 14)
    for t in (.22, .78):
        p = a.lerp(b, t)
        K.torus('dark:boat hook clip', p, d, .024, .006, 16, 6)
        K.beam('dark:boat hook clip bracket', p + Vector((0, .02, 0)), p + Vector((.06, .16, 0)), .02, .008, .002)
    K.put('buoy', lifebuoy, frame((12.30, -2.36, 3.16), (-.55, .83, 0), (.83, .55, 0)))
    x, y = 10.75, -3.12
    z = dz(x)
    K.flange('red:hydrant foot', (x, y, z + .008), Z, .02, .085, .016, 20)
    for i in range(4):
        K.bolt((x + .065 * math.cos(i * PI / 2 + .8), y + .065 * math.sin(i * PI / 2 + .8), z + .016), Z, .011, 'hydrant bolt')
    K.lathe('red:hydrant stand pipe', (x, y, z + .012), Z, [(0, .034), (.34, .034), (.35, .046), (.42, .046), (.43, .03), (.46, .03)], 18)
    K.lathe('brass:hydrant coupling', (x + .03, y, z + .40), X, [(0, .026), (.05, .026), (.052, .038), (.085, .038), (.09, .030), (.12, .030)], 16)
    K.torus('red:hydrant wheel', (x, y, z + .53), Z, .065, .009, 24, 8)
    K.cyl('steel:hydrant spindle', (x, y, z + .44), (x, y, z + .545), .008, 10)
    for i in range(3):
        K.beam('red:hydrant wheel spoke', (x, y, z + .53), (x + .062 * math.cos(2.1 * i), y + .062 * math.sin(2.1 * i), z + .53), .010, .007, .002)
    pts = [(x + .15, y, z + .40), (x + .27, y + .03, z + .30), (x + .32, y + .12, z + .06), (x + .22, y + .35, z + .026)]
    for i in range(1, 60):
        a = 2 * PI * i / 16 + .6
        r = .27 - .022 * (i / 16)
        pts.append((x - .05 + r * math.cos(a), y + .42 + r * math.sin(a), z + .026 + .010 * (i % 16 < 2)))
    K.tube('rope:wash hose', spline(pts, 2), .0185, 10)
    K.lathe('brass:wash hose nozzle', pts[-1], (Vector(pts[-1]) - Vector(pts[-2])), [(0, .022), (.05, .022), (.06, .030), (.09, .030), (.10, .016), (.19, .011), (.20, .015)], 14)
    # line on the bow bollards, out through the fairlead, its end thrown on deck
    for s in (1, -1):
        rnd = random.Random(8 + s)
        x, y = 11.1, s * (half_deck(11.1) - .40)
        z = dz(11.1)
        pts = [(9.62, s * (half_deck(9.6) + .02), dz(9.6) + .06), (9.75, s * (half_deck(9.6) - .20), dz(9.6) + .065), (10.5, y + s * .06, z + .10)]
        for i in range(50):
            a = 2 * PI * i / 20                                          # figure of eight round both posts
            pts.append((x + .275 * math.sin(a + PI), y + s * .105 * math.sin(2 * a), z + .085 + .034 * i / 20 + .012 * math.sin(a)))
        pts += [(x + .1, y - s * .22, z + .09), (x + .02, y - s * .45, z + .022)]
        pts += [(x + .45, y - s * .52, z + .03)]
        cx, cy = 11.98, s * 2.42
        z = dz(11.98)
        for i in range(26):
            a = 2.2 * i / 3 * s
            r = .10 + .19 * rnd.random()
            pts.append((cx + r * 1.3 * math.cos(a), cy + r * math.sin(a), z + .020 + .030 * (i % 4 > 1) * rnd.random() + .0012 * i))
        K.rope(spline(pts, 4), .0165)
    # jack staff and bow lamps
    x, y = 12.98, 2.55
    z = dz(x)
    K.lathe('rail:jack staff socket', (x - .25, y - .05, z), Z, [(0, .045), (.010, .045), (.014, .024), (.20, .024)], 16)
    K.lathe('white:jack staff', (x - .25, y - .05, z + .02), Z, [(0, .017), (1.9, .011), (1.91, .022), (1.93, .024), (1.95, .010)], 12)
    K.put('nav bow', lambda k: nav(k, 'lens', 'bow lamp'), move(12.98, -1.05, z + 1.03))
    for bx, by, a, m in ((10.42, 1.02, 25, 'dark'), (10.22, -.92, -18, 'orange')):
        with K.at(move(bx, by, dz(bx) + .012) @ turn(a)):
            kit_bag(K, m)


def kit_bag(K, m):
    """round-bottomed rope access bag lying on its side: soft body, webbing, buckles"""
    rows, n = 17, 28
    V = []
    for i in range(rows):
        t = i / (rows - 1)
        x = -.33 + .66 * t
        r = .155 * min(1, max(0, min(t, 1 - t)) * 9 + .25) ** .35
        for j in range(n):
            a = 2 * PI * j / n
            q = r * (1 + .035 * math.sin(3 * a + 7 * t) + .025 * math.sin(11 * t + 2 * a) + .02 * math.sin(23 * t - a))
            y, z = q * 1.12 * math.cos(a), q * math.sin(a)
            V.append(Vector((x, y, max(z, -.118 + .004 * math.sin(9 * t + a)) + .125)))      # lies flat on the deck
    F = [(i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j) for i in range(rows - 1) for j in range(n)]
    K.add(f'{m}:kit bag', V, F + [tuple(range(n - 1, -1, -1)), tuple((rows - 1) * n + j for j in range(n))])
    for t in (4, 11):
        ring = [V[t * n + j] for j in range(n)]
        c = sum(ring, Vector()) / n
        K.tube('seat:kit bag webbing', [c + (p - c) * 1.02 for p in ring], .0025, 6, True, rz=.019)
        K.box('steel:kit bag buckle', c + Vector((0, -.10, .115)), (.050, .040, .010), .003, Matrix.Rotation(.6, 3, 'X'))
    a, b = V[4 * n + 6], V[11 * n + 6]
    K.tube('seat:kit bag handle', spline([a, a + Vector((.03, 0, .045)), b + Vector((-.03, .01, .05)), b], 6), .004, 6, rz=.016)
    K.torus('dark:kit bag collar', (.325, 0, .125), X, .098, .012, 26, 7)


def rescue_zones(K):
    """where a person is taken out of the water: striped plates and rungs down to the waterline; slanting rubbers beside it"""
    def on(x, z, s, d=0.0):
        return Vector((x, s * (side(x, z) + d), z))
    for s in (1, -1):
        for i in range(8):
            x0 = -3.95 + .125 * i
            q = [on(x0 + dx, z, s, .004) for dx, z in ((0, .62), (.125, .62), (.125, 1.60), (0, 1.60))]
            K.extrude('yellow:rescue zone stripe' if i % 2 else 'dark:rescue zone stripe', q, (0, s * .004, 0))
        for i in range(6):
            z = .18 + .30 * i
            K.tube('rail:rescue ladder rung', [on(-3.66, z, s), on(-3.66, z, s, .10), on(-3.62, z, s, .13), on(-3.28, z, s, .13), on(-3.24, z, s, .10), on(-3.24, z, s)], .015, 9)
            for x in (-3.66, -3.24):
                K.lathe('alu:rescue ladder rung foot', on(x, z, s), (0, s, 0), [(0, .034), (.008, .034), (.010, .020)], 12)
        for x in (-10.3, -7.3, -1.7, 1.0, 4.4, 5.6, 6.8):
            P = [on(x + .55 * t, 1.62 - 1.05 * t, s, .012) for t in (0, .25, .5, .75, 1)]
            K.tube('rubber:slanting hull rubber', P, .055, 10)
            for t in (0, 4):
                K.lathe('alu:slanting rubber end', P[t] - Vector((0, s * .03, 0)), (0, s, 0), [(0, .075), (.012, .075), (.014, .060)], 14)


def press_on(K, tubes=1.0, r=.225, depth=.045):
    """the bow fender squeezed by the two tubes of a boat landing at y = +-tubes"""
    xc = BOW_FACE - depth + r
    out = []
    for name, mat, v, f, M in K.P:
        if name.startswith('bow fender block') or name.startswith('bow fender sleeve'):
            W = [M @ p for p in v]
            hit = False
            for p in W:
                for y in (-tubes, tubes):
                    dy = abs(p.y - y)
                    if dy < r + .10:
                        face = xc - math.sqrt(max(r * r - dy * dy, 0)) - .0015 if dy < r else xc - .0015 + 0 * dy
                        soft = face + max(0, dy - r * .55) ** 2 * 6            # the rubber leaves the tube in a curve
                        if p.x > min(soft, face if dy < r else 9e9):
                            p.x = min(soft, face) if dy < r else min(p.x, soft)
                            hit = True
            if hit:
                v, M = W, Matrix()
        out.append((name, mat, v, f, M))
    K.P = out


def spray_drops(coll, root, K, n=3000, seed=2):
    """water standing on the rails, mats and deck of the bow: one mesh, not counted among the pieces"""
    import numpy as np
    rng = np.random.default_rng(seed)
    unit = [Vector((0, 0, 1))] + [Vector((math.sin(b) * math.cos(a), math.sin(b) * math.sin(a), math.cos(b))) for b in (.62, 1.25) for a in [2 * PI * i / 8 for i in range(8)]] + [Vector((0, 0, -.35))]
    uf = [(0, 1 + i, 1 + (i + 1) % 8) for i in range(8)] + [(1 + i, 9 + i, 9 + (i + 1) % 8, 1 + (i + 1) % 8) for i in range(8)] + [(9 + i, 17, 9 + (i + 1) % 8) for i in range(8)]
    P, F = [], []
    L = [sum((b - a).length for a, b in zip(p, p[1:])) for p, _ in K.wet]
    pick = np.array(L) / max(sum(L), 1e-6)

    def drop(p, nrm, r, flat, along=None, stretch=1.0):
        M = frame(p, nrm, along)
        o = len(P)
        P.extend(M @ Vector((u.x * r * stretch, u.y * r, u.z * r * flat)) for u in unit)
        F.extend(tuple(i + o for i in f) for f in uf)
    for i in range(n if K.wet else 0):
        path, R = K.wet[rng.choice(len(L), p=pick)]
        s = rng.random() * sum((b - a).length for a, b in zip(path, path[1:]))
        for a, b in zip(path, path[1:]):
            d = (b - a).length
            if s <= d:
                break
            s -= d
        t = (b - a).normalized()
        c = a.lerp(b, min(s / max(d, 1e-6), 1))
        w = t.cross(Z)
        w = X if w.length < .2 else w.normalized()
        up = w.cross(t).normalized()
        low = rng.random() > .62
        ang = PI + rng.normal(0, .28) if low else rng.normal(0, .75)
        nn = up * math.cos(ang) + w * math.sin(ang)
        r = (.0010 + .0030 * rng.random() ** 2.4) * (1.25 if low else 1)
        drop(c + nn * R, nn, r, 1.0 if low else .62, t, 1 + .5 * rng.random())
    for i in range(n // 2):                                              # mats and deck
        if i % 3:
            p = Vector((13.33 + .47 * rng.random(), -2.9 + 5.8 * rng.random(), 2.846))
        else:
            x = 10.4 + 2.5 * rng.random()
            p = Vector((x, -2.6 + 5.2 * rng.random(), sheer(x)))
        drop(p, Z, .0012 + .0042 * rng.random() ** 2, .38)
    me = bpy.data.meshes.new('spray drops')
    me.from_pydata([tuple(p) for p in P], [], F)
    me.polygons.foreach_set('use_smooth', [True] * len(me.polygons))
    m = bpy.data.materials.new('ctv_water_drop')
    m.use_nodes = True
    b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (.95, .98, 1, 1)
    b.inputs['Roughness'].default_value = 0
    b.inputs['IOR'].default_value = 1.33
    b.inputs['Transmission Weight'].default_value = 1
    me.materials.append(m)
    ob = bpy.data.objects.new('spray drops', me)
    coll.objects.link(ob)
    ob.parent = root
    ob.visible_shadow = False
    return ob


def gate(K):
    """sprung gate across the bow step, two halves; swung open while people cross"""
    z = 3.02
    for s in (1, -1):
        a = -100 if K.state == 'landing' else 0
        for h in (.42, .90):
            K.ring('yellow:gate hinge sleeve', (13.42, s * .90, z + h), Z, [(-.04, .0288), (-.04, .040), (.04, .040), (.04, .0288)], 18)
            K.ring('chrome:gate spring', (13.42, s * .90, z + h + .075), Z, [(-.030, .030), (-.030, .038), (.030, .038), (.030, .030)], 18)
        with K.at(move(13.42, s * .90, z) @ turn(a * s)):
            path = spline([(0, -s * .035, .42), (0, -s * .70, .42), (0, -s * .82, .50), (0, -s * .82, .82), (0, -s * .70, .90), (0, -s * .035, .90)], 5)
            K.tube('yellow:gate leaf frame', path, .017, 12)
            K.cyl('yellow:gate leaf bar', (0, -s * .035, .66), (0, -s * .815, .66), .012, 10, 0)
            K.box('steel:gate latch', (0, -s * .845, .70), (.030, .045, .07), .006)
            K.box('white:gate sign', (.019, -s * .42, .78), (.003, .34, .16), .001)
            K.box('mark:gate sign line', (.0215, -s * .42, .80), (.002, .26, .022), .0005)
            K.box('mark:gate sign line', (.0215, -s * .42, .755), (.002, .20, .016), .0005)
            for y in (.28, .56):
                K.box('dark:gate sign tie', (.0, -s * y, .845), (.042, .006, .12), .002)


def signs(K):
    """prohibition signs, a ring and a bar, no words"""
    def sign(k):
        k.box('white:sign plate', (0, 0, .002), (.26, .26, .004), .001)
        k.flange('red:sign ring', (0, 0, .005), Z, .088, .112, .002, 32)
        k.box('red:sign bar', (0, 0, .005), (.18, .024, .002), .0005, Matrix.Rotation(-.785, 3, 'Z'))
        k.box('dark:sign figure', (0, -.02, .0045), (.034, .085, .001), .0003)
        k.lathe('dark:sign figure', (0, .045, .004), Z, [(0, .017), (.001, .017)], 14)
        for x in (-.115, .115):
            for y in (-.115, .115):
                k.lathe('steel:sign screw', (x, y, .004), Z, [(0, .006), (.002, .005)], 8)
    for y in (-.62, .62):
        K.put('sign', sign, frame((3.36, y, 3.62), (1, 0, .24), (0, 1, 0)))
    for s in (1, -1):
        K.put('sign', sign, frame((-5.55 + .9, s * 3.052, 4.42), (0, s, .04), (-s, 0, 0)))
        x = 12.0
        y = s * (half_deck(x) - .10)
        K.put('sign', sign, frame((x, y - s * .027, sheer(x) + .53), (-.25, -s, 0), (-s, .25, 0)))


def anchor(K):
    """folding anchor lying in its chocks by the starboard rail, chain dropped in a heap beside it"""
    x0, y0 = 5.05, -3.78
    z = sheer(5) + .002
    K.beam('zinc:anchor shank', (x0 - .55, y0, z + .13), (x0 + .55, y0, z + .15), .035, .075, .010)
    K.cyl('zinc:anchor stock', (x0 + .50, y0 - .34, z + .11), (x0 + .50, y0 + .34, z + .11), .022, 12)
    for s in (-1, 1):
        K.lathe('zinc:anchor stock end', (x0 + .50, y0 + s * .33, z + .11), (0, s, 0), [(0, .024), (.01, .034), (.04, .034), (.05, .02)], 12)
        K.extrude('zinc:anchor fluke', [(x0 + .47, y0 + s * .05, z + .080), (x0 + .47, y0 + s * .27, z + .080), (x0 + .30, y0 + s * .25, z + .070), (x0 - .20, y0 + s * .07, z + .045)], (0, 0, .018))
        K.beam('zinc:anchor fluke rib', (x0 + .46, y0 + s * .12, z + .105), (x0 - .10, y0 + s * .085, z + .075), .012, .03, .003)
    K.box('zinc:anchor crown', (x0 + .50, y0, z + .13), (.10, .13, .09), .015)
    K.tube('steel:anchor shackle', [(x0 - .56 - .045 * math.sin(a), y0 + .036 * math.cos(a), z + .13) for a in [2 * PI * i / 12 for i in range(12)]], .011, 7, True)
    for x in (x0 - .32, x0 + .18):
        K.box('rubber:anchor chock', (x, y0, z + .035), (.07, .30, .07), .012)
        K.tube('orange:anchor strap', [(x, y0 - .15, z + .03), (x, y0 - .10, z + .15), (x, y0 - .03, z + .19), (x, y0 + .03, z + .19), (x, y0 + .10, z + .15), (x, y0 + .15, z + .03)], .003, 6, rz=.020)
    rnd = random.Random(11)
    pts = [(x0 - .60, y0, z + .12), (x0 - .72, y0 + .02, z + .05)]
    for i in range(44):
        a = i * .9
        r = .05 + .17 * rnd.random()
        pts.append((x0 - 1.02 + r * 1.2 * math.cos(a), y0 + .06 + r * math.sin(a), z + .014 + .0022 * i + .02 * rnd.random()))
    K.chain(pts, .011, 'anchor chain link', 'zinc')


def wake_waves(x, y, knots=4, height=.05):
    """the boat's own waves (Kelvin pattern) in boat coordinates, metres: about 5 cm at 4 knots, crests 2.7 m apart astern"""
    import numpy as np
    x, y = np.asarray(x, float), np.asarray(y, float)
    v = knots * .5144
    k0 = 9.81 / v ** 2
    out = np.zeros(x.shape)
    th = np.linspace(-1.12, 1.12, 160)
    amp = np.cos(th) ** 1.2 * np.exp(-(k0 / np.cos(th) ** 2) * .16)      # short waves are smoothed away by the breadth of the bows
    amp /= amp.sum()
    for xs, ys, a in ((12.6, 2.5, 1), (12.6, -2.5, 1), (-12.8, 3.0, -.8), (-12.8, -3.0, -.8)):
        d = xs - x                                                       # distance behind that source
        on = (d > 0) & (d < 120) & (np.abs(y - ys) < d * .42 + 1.2)
        if not on.any():
            continue
        dd, yy = d[on], y[on] - ys
        e = np.zeros(dd.shape)
        for t, q in zip(th, amp):
            e += q * np.sin(k0 / math.cos(t) ** 2 * (dd * math.cos(t) + yy * math.sin(t)))
        fade = np.clip(dd / 1.5, 0, 1) * np.clip((120 - dd) / 40, 0, 1) * np.clip((dd * .42 + 1.2 - np.abs(yy)) / 1.2, 0, 1)
        out[on] += a * e * fade
    return out * height * 4.5


def foam(coll, root, knots=4, state='running', length=60.0, lift=.05):
    """Flat strip: churned water from both jets behind the stern, water pushed up along the sides."""
    import numpy as np
    fast = min(max((knots - 4) / 14, 0), 1) if state == 'running' else 0
    x = np.concatenate([np.arange(15.5, -14, -.40), np.arange(-14, -13.3 - length - .1, -.55)])
    v = np.linspace(-1, 1, 81)
    X = np.repeat(x[:, None], len(v), 1)
    w = np.where(x > -13.3, 7.0, 7.0 + (-13.3 - x) * (.05 + .11 * fast))[:, None]
    Y = v[None, :] * w
    s = np.clip(-13.3 - X, 0, None)                                      # distance behind the stern
    dem = np.where(X > 2, 1 - np.clip((X - 2) / 11.6, 0, 1) ** 2.2, 1.0)
    outer = np.where(X > 13.4, 0, 3.02 + 1.28 * dem)                       # hull side at the waterline
    gap = np.clip(np.abs(Y) - outer, 0, None)
    side_ = np.exp(-(gap / np.where(X > 6, .35 + (13.6 - np.clip(X, 6, 13.6)) * .10, 1.1)) ** 1.3)
    side_ *= np.where(np.abs(Y) < 1.7, .55 + .25 * np.clip((X + 13) / -20, -1, 1), 1)     # less between the hulls
    along = np.clip((13.4 - X) / 1.5, 0, 1) * ((X < 13.3) & (X > -13.5))
    A = side_ * (.80 - .24 * np.clip((13 - X) / 26, 0, 1)) * along
    age = np.exp(-s / 34)
    core = np.exp(-((np.abs(Y) - 3.0 * np.exp(-s / 45)) / (1.55 + s * .055)) ** 2)
    mid = np.exp(-(Y / (3.2 + s * .06)) ** 4) * np.clip(s / 14, 0, 1) * .75
    B = np.where(X <= -13.3, np.clip(np.maximum(core, mid), 0, 1) * (.30 + .72 * age), 0)
    edge = np.exp(-((np.abs(Y) - (5.0 + s * .13)) / (.55 + s * .012)) ** 2) * .42 * np.exp(-s / 45)
    B = np.maximum(B, np.where(X <= -13.3, edge, 0))
    # slow: a line of bubbles at the hull, two short boils behind the jets, then a trail of water with air in it
    A0 = np.exp(-(gap / .22) ** 1.4) * (.36 + .10 * np.sin(X * 2.1) * np.sin(X * .7 + 1)) * along
    push = state == 'landing'                                            # held on by the jets: longer, stronger boils
    boil = np.exp(-((np.abs(Y) - 2.95) / (.62 + s * (.075 if not push else .10))) ** 2) * np.exp(-s / (7.5 if not push else 15)) * (.92 if not push else 1.05)
    trail = np.exp(-(Y / (4.0 + s * .02)) ** 6) * np.clip(s / 5, 0, 1) * (.30 * np.exp(-s / 26) + .06)
    B0 = np.where(X <= -13.3, np.maximum(boil, trail), 0)
    a = np.maximum(A, B) * fast + np.maximum(A0 * (.7 if push else 1), B0) * (1 - fast)
    a *= np.clip((13.3 + length + X) / 14, 0, 1) ** .6 * np.clip((1 - np.abs(v)[None, :]) / .1, 0, 1)
    Z = np.full_like(X, lift)
    m, n = X.shape
    me = bpy.data.meshes.new('ctv_wake')
    F = [(i * n + j, (i + 1) * n + j, (i + 1) * n + j + 1, i * n + j + 1) for i in range(m - 1) for j in range(n - 1)]
    me.from_pydata(np.stack([X, Y, Z], -1).reshape(-1, 3).tolist(), [], F)
    at = me.attributes.new('foam', 'FLOAT', 'POINT')
    at.data.foreach_set('value', a.astype('f').ravel())
    me.polygons.foreach_set('use_smooth', [True] * len(me.polygons))
    me.materials.append(foam_material())
    ob = bpy.data.objects.new('ctv_wake', me)
    coll.objects.link(ob)
    ob.parent = root
    ob.visible_shadow = False
    return ob


def lay_on_sea(root, wake, at, lift=.10, follow=.8, knots=0):
    """After root has its place and heading: float the boat on the waves and lay the foam on them.
    at(x, y) takes world coordinates (arrays) and gives the wave's displacement there: (dx, dy, dz) arrays. Give knots when the sea mesh carries
    wake_waves() too, so that the foam rides on them."""
    import numpy as np
    bpy.context.view_layer.update()
    M = np.array(root.matrix_world)
    X, Y = np.meshgrid(np.linspace(-13, 12, 14), np.linspace(-4, 4, 7), indexing='ij')
    x, y = X.ravel(), Y.ravel()
    z = np.asarray(at(M[0, 0] * x + M[0, 1] * y + M[0, 3], M[1, 0] * x + M[1, 1] * y + M[1, 3])[2], float).ravel()
    (a, b, c), *_ = np.linalg.lstsq(np.stack([x, y, np.ones_like(x)], 1), z, rcond=None)
    root.location.z = c * follow
    root.rotation_euler = (math.atan(b * follow), -math.atan(a * follow), root.rotation_euler.z)
    bpy.context.view_layer.update()
    if wake is None:
        return
    me = wake.data
    v = np.empty(len(me.vertices) * 3, 'f')
    me.vertices.foreach_get('co', v)
    v = v.reshape(-1, 3).astype(float)
    wx, wy = M[0, 0] * v[:, 0] + M[0, 1] * v[:, 1] + M[0, 3], M[1, 0] * v[:, 0] + M[1, 1] * v[:, 1] + M[1, 3]
    dx, dy, dz = (np.asarray(k, float).ravel() for k in at(wx, wy))
    if knots:
        dz = dz + wake_waves(v[:, 0], v[:, 1], knots)
    W = np.stack([wx + dx, wy + dy, dz + lift, np.ones(len(v))], 1)
    inv = np.array(root.matrix_world.inverted())
    me.vertices.foreach_set('co', (W @ inv.T)[:, :3].astype('f').ravel())
    me.update()


def build(K, state='running', only=None):
    K.state = state
    for part in (hull, anodes_and_marks, deck, rails, fenders, cabin, wheelhouse, roof_gear, mast, cargo, crane, winch, bow_platform, bow_kit, gate, signs, anchor, rescue_zones, stern, engines):
        if not only or part.__name__ in only:
            part(K)
    if state == 'landing':
        press_on(K)
    return K


def pieces():
    """[(name, material, vertices, faces, matrix)] of every piece"""
    return build(Kit()).P


def count():
    return len(pieces())


def names():
    return Counter(p[0] for p in pieces())


def unclosed():
    """names of pieces with an edge that does not have exactly two faces"""
    bad, seen = Counter(), {}
    for name, _, v, f, _ in pieces():
        if id(v) not in seen:
            e = Counter(frozenset((q[i - 1], q[i])) for q in f for i in range(len(q)))
            seen[id(v)] = any(c != 2 for c in e.values()) or any(not math.isfinite(c) for p in v for c in p)
        if seen[id(v)]:
            bad[name] += 1
    return bad


def berth(root, xy, heading):
    """bow against the two tubes of a landing; xy: midway between the tubes on the plane that touches their fronts,
    heading: the way the bow points, radians. Use with state='landing', which lets the tubes 45 mm into the rubber."""
    d = BOW_FACE - .045
    root.location = (xy[0] - d * math.cos(heading), xy[1] - d * math.sin(heading), root.location.z)
    root.rotation_euler = (0, 0, heading)


def boat(collection, wake=True, hull='red', joined=False, knots=4, drops=True, state='running', only=None):
    root = bpy.data.objects.new('service vessel', None)
    collection.objects.link(root)
    K = build(Kit(), state, only)
    K.objects(collection, materials(hull), root, 'vessel', joined)
    root['pieces'] = len(K.P)
    if drops:
        spray_drops(collection, root, K)
    return root, (foam(collection, root, knots, state) if wake else None)
