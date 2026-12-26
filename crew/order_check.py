"""Does the machine go together in the order of crew/order.json, and come apart again? Every piece, on the solids.
  python crew/order_check.py                  THE VERDICT: selftest, great steps, every step, the exchange, the turning rotor; last line PASSED or NOT PASSED with the causes and how many.
                                              Long: hours on many processors (JOBS=n, else as many as memory and processors allow). Written to crew/order_result.json
  python crew/order_check.py about=yaw        the steps in which pieces of one module arrive; also about=yaw,deck
  python crew/order_check.py step=tower-3     one step or several, by the beginning of their name
  python crew/order_check.py selftest         the engine on small made-up assemblies with known answers
  python crew/order_check.py bodies           has every main body a great step, and is there no other? Reads only order.json
  further: show=40 (lines printed for each list), tools=0 (leaves out the room for the tools), turn=0 (leaves out the turning rotor)
The last three look at a part only and give no verdict on the machine. Ends with 0 only for PASSED.
NOT PASSED is said for each of these: a move blocked, free to the room only, or sharing space at rest without a declared fit; a way other than the one written in the order; no room for a tool; a step held for an open question; a step or an exchange not
checked; a piece no step brings, or brought twice, or named and not built; a bench never joined; other pieces standing backwards than forwards; the rotor striking something; a great step not free; solids drawn from another source than the files beside this one; a fault of the engine on its known answers.
What does not stop a pass is only the move that a rigid test cannot judge (soft, poured, painted, grown, wound): these are counted in the last line and named kind by kind, with the reason, before it.

METHOD. A piece that moves along a direction d meets another one if, on some ray along d, material of the other lies ahead of its own. Both are cut by a grid of parallel rays into
lists of (in, out); one look at the lists decides the whole leg, from its start to its end or to the open, with no steps along the way. A turn about an axis is done the same way with
rays that are circles round that axis. What counts is a patch of 3 x 3 neighbouring rays struck deeper than eps; narrower contacts are the facets of round faces, threads and fits.
A piece that arrives is tested against everything that stands in its bench at that moment. The way out is the same line run backwards past the same pieces, so one test decides both;
the check runs the list from the end to the beginning (removal) and then again from the beginning (arrival) and demands that both find the same pieces standing.
A screw that travels in a body and holds it to what stands is asked for the room of its tool where it is tightened, with the whole body in place.
A screw goes in along its axis; its thread may bite as deep as the thread is cut (BITE), a thread is drawn as a plain cylinder.
If two pieces share space already where they stand, the leg is tried again with the shared body cut out of the one or of the other; when nothing is struck then, the move counts as 'blocked only because they already overlap'.
VERDICTS, each piece has one, and only the first counts as finished:
  proven            a free way from its seat to the open; or free to the room AND the room's way out proven, at that step of the order, for a ball at least as large as the piece and as a person needs
  free to the room  the way from its seat to a place with 50 mm of space all round is free, but no way out of that room was found for a person who carries it
  blocked           something stands in its way
  not judged        with the reason: soft, poured, painted, grown, or it shares space with a neighbour already where it stands
THE ROOM. Only what people carry may end its way inside a room: up to 800 x 400 mm and 50 kg (one person up to 25 kg, two up to 50 kg; weight = volume x density as in the parts list). Anything larger or heavier must reach the open.
The way out of the room is searched on the solids that stand when the step is finished, so with more in the way than when the piece is carried. What moves is a ball of 600 mm, or larger if the piece needs it: it holds the piece in any
position, and a person who crawls or climbs. From one place to the next, 50 mm on, the ball is free on the whole line, not only at its ends. The person reaches at most 1 m from this ball to where the piece stands free.
Doors, hatches and gates (list OPENS in order_engine.py) are taken to stand open; result and list name those on the way. NOT tested: how the leaf swings, whether there is a ladder or a floor under the way, and how a person bends his body.
Whoever checks this order from outside may tighten these rules, never loosen them.
Answers are kept in ORDER_DIR (default ~/scratch/order) under the shapes, their position to each other, the direction and the length; the same position is computed once.
"""
from order_engine import *
from order_engine import _mix, _put, _get, _patch
import order_engine as oe

# ======================================================================== the engine on things whose answer is known
def _mesh(m): q = m.to_mesh(); return np.asarray(q.vert_properties, np.float32)[:, :3].copy(), np.asarray(q.tri_verts, np.int32).copy()
def small(parts, bits=16):
    """[(name, manifold)] -> Asm"""
    B = [('t.'+n, 0, *_mesh(m)) for n, m in parts]; A = Asm(B, [(k, np.eye(4), 'world', 0) for k in range(len(B))], bits); A.tag = 'test'; return A
def _tools(parts):
    """the same with the tools beside it, as the check loads them"""
    B = [('t.'+n, 0, *_mesh(m)) for n, m in parts]+tool_bodies(); return Asm(B, [(k, np.eye(4), 'world', 0) for k in range(len(B))], 16)
def selftest():
    import manifold3d as m3
    M = m3.Manifold; box = lambda x, y, z, at=(0, 0, 0): M.cube((x, y, z), True).translate(at); cyl = lambda r, h, z=0., n=48: M.cylinder(h, r, r, n).translate((0, 0, z)); bad = []; UP, DOWN, X = np.array([0, 0, 1.]), np.array([0, 0, -1.]), np.array([1., 0, 0])
    def want(what, got, right): print(f'  {"ok   " if got == right else "WRONG"} {what}: {got}'); bad.append(what) if got != right else None
    def go(A, i, j, d, L=INF, off=(0, 0, 0), rest_ok=1): r, c = A.ask(i, d, L, off, np.array([j]), rest_ok=rest_ok); return int(c.max()) if len(c) else 0
    A = small([('case', box(100, 100, 100)-M.sphere(40, 64)), ('ball', M.sphere(39, 64))]); D = [np.array(v, float)/np.linalg.norm(v) for v in np.ndindex(3, 3, 3) if v != (1, 1, 1) for v in [np.array(v)-1]]
    want('ball in a closed case, 26 directions, none free', [go(A, 1, 0, d) for d in D], [2]*26); want('the same ball may move a little less than its air', go(A, 1, 0, UP, .9), 0); want('and not 10 mm', go(A, 1, 0, UP, 10), 2)
    A = small([('plate', box(100, 100, 20)-cyl(9, 40, -20)), ('bolt', cyl(8, 50, -40)+cyl(12, 10, 10, 6)), ('screw_tight', cyl(8.9+1., 50, -40)+cyl(14, 10, 10, 6))])
    want('bolt in a hole: out by the head', go(A, 1, 0, UP), 0); want('out by the tip', go(A, 1, 0, DOWN), 2); want('sideways', go(A, 1, 0, X), 2); want('screw whose thread bites .9 mm: out along its axis', go(A, 2, 0, UP), 0); want('the same screw the wrong way', go(A, 2, 0, DOWN), 2)
    A = small([('post', cyl(20, 100, 0)+cyl(30, 10, 0)+cyl(30, 10, 90)), ('ring', cyl(40, 20, 40)-cyl(21, 30, 35))]); want('closed ring between two collars', [go(A, 1, 0, d) for d in D], [2]*26)
    A = small([('post', cyl(20, 100, 0)+cyl(30, 10, 0)), ('ring', cyl(40, 20, 40)-cyl(21, 30, 35))]); want('the same with one collar: off by the free end only', [go(A, 1, 0, UP), go(A, 1, 0, DOWN)], [0, 2])
    # a bar longer than the opening of the ring above it: level it cannot leave, tilted by 40 degrees it can, by 5 degrees it cannot; a bar held at one end by a hook cannot be tilted
    ring = cyl(300, 20)-cyl(230, 40, -10); A = small([('bar', box(500, 10, 10, (0, 0, -200))), ('ring', ring), ('hook', box(20, 20, 6, (200, 0, -190)))]); Y = np.array([0, 1., 0])
    want('a bar of 500 under an opening of 460: level, tilted by 5, by 40 degrees', [len(walk(A, 0, w, np.array([1]))[0]) for w in ([(UP, INF)], [(Y, 5., 'turn'), (UP, INF)], [(Y, 40., 'turn'), (UP, INF)])], [1, 1, 0]); want('the same bar under a hook', len(walk(A, 0, [(Y, -40., 'turn'), (UP, INF)], np.array([1, 2]))[0]) > 0, True); want('and back where it was', bool(np.allclose(A.R[0], np.eye(3)) and np.allclose(A.C[0], (0, 0, -200))), True)
    # a way that ends in the room: a nut on a post in a closed hall leaves the post and has free space; the same in a tight box has none; a piece too long for the hands does not count
    hall = lambda w: box(w+40, w+40, w+40, (0, 0, 0))-box(w, w, w, (0, 0, 0)); nut = lambda: cyl(20, 20, 30)-cyl(11, 40, 20)
    A = small([('nut', nut()), ('hall', hall(1000)), ('post', cyl(10, 100, -40))]); Q = np.array([0, 1, 2]); want('nut in a closed hall: to the open, off the post into the room, still on the post', [len(walk(A, 0, [(UP, L)], Q)[0]) > 0 for L in (INF, 200., 20.)], [True, False, True])
    A = small([('nut', nut()), ('box', hall(140)), ('post', cyl(10, 100, -40))]); want('nut in a tight box: no place in it is free enough', [len(walk(A, 0, [(UP, L)], Q)[0]) > 0 for L in (10., 25., 29.)], [True]*3)
    A = small([('bar', box(900, 10, 10, (0, 0, 0))), ('hall', hall(4000))]); want('a bar of 900 in a hall is too long for the hands', len(walk(A, 0, [(UP, 500.)], np.array([0, 1]))[0]) > 0, True)
    A = small([('nut', nut()), ('plate', box(400, 400, 10, (0, 0, -100)))]); c = A.C[0]; g = float(c[2]+95-A.rad[0]); want('free space measured to 1 mm', [in_room(A, 0, np.array([0, 0, 50.-g+x]), Q[:2]) for x in (-1., 1.)], [1, -1])
    # out of the room by hand: a hall with a hole in its wall, the nut free in the middle of it; the hole wide enough for the ball of 600 by the margin of the search or not; a hole that a second wall covers; the hall closed; a bend; a load too heavy or too large
    hole = lambda a: hall(3000)-box(100, a, a, (1510, 0, 0)); th = [('nut', nut())]; far = lambda parts, c=(0, 0, 0): (lambda A: Rooms(A, np.arange(1, A.n), [c]).way(0, np.array(c, float)) is not None)(small(th+parts))
    want('out of a hall of 3 m through a hole of 700, of 580, closed', [far([('hall', hole(700))]), far([('hall', hole(580))]), far([('hall', hall(3000))])], [True, False, False])
    want('through the hole and round a wall 800 behind it, 250 behind it', [far([('hall', hole(700)), ('wall', box(20, 6000, 6000, (1520+x, 0, 0)))]) for x in (800, 250)], [True, False])
    A = small([('nut', nut()), ('hall', hole(700)), ('cap', hall(140))]); Q = Rooms(A, np.array([1, 2]), [(0, 0, 0)]); C0 = A.C[0].copy(); want('nut under a cap: with the cap, before the cap is put on, with a cap that stood there already', [Q.way(0, C0, n) is not None for n in (None, np.array([1]), np.array([1, 2]))], [False, True, False])
    A = small([('nut', nut()), ('hall', hall(3000))]); want('a closed hall stays closed, whatever comes later', Rooms(A, np.array([1]), [(0, 0, 0)]).way(0, A.C[0].copy(), np.array([1])) is None, True)
    want('a thin rod across the hole', far([('hall', hole(700)), ('rod', box(4, 900, 4, (1510, 0, 0)))]), False)
    A = small([('nut', nut()), ('hall', hole(700)), ('mast', box(2000, 2000, 2000, (3000, 3000, 0)))]); Q = Rooms(A, np.array([1, 2]), [(0, 0, 0)]); w = Q.way(0, np.zeros(3)); m = min(float('inf') if ball(a+(b-a)*t, 299., Q.P, -1, A.S) < 0 else 0 for a, b in zip(w[1:], w[2:]) for t in np.linspace(0, 1, 60)); want('every point of the way found, measured again: ball of 598 free', m > 0, True)
    A.kg = np.array([51., 1., 1.]); a = carried(A, 0); A.kg[0] = 49.; want('51 kg, 49 kg by hand', [a, carried(A, 0)], [False, True])
    B = small([('cube', box(100, 100, 100)), ('hall', hall(500))]); weigh(B, {'t.cube': ('steel_bare', 1.)}); want('a cube of 100 mm of steel weighs 7.85 kg', round(float(B.kg[0]), 1) in (7.8, 7.9), True)
    # a ball in a closed race with one filling hole: no straight way out; round the race to the hole and out through it; not by the wrong angle; not past another ball
    race = (cyl(200, 60, -30, 180)-cyl(100, 80, -40, 180))-M.revolve(m3.CrossSection.circle(10.4, 48).translate((150, 0)), 180); race = race-M.cylinder(120, 11, 11, 48, True).rotate((0, 90, 0)).translate((110, 0, 0)); at = lambda g: M.sphere(10, 48).translate((150*math.cos(math.radians(g)), 150*math.sin(math.radians(g)), 0)); A = small([('ball', at(70)), ('ring', race), ('other', at(30))]); L_ = lambda g: [(UP, g, 'round', 0., 0., 0.), (-X, 150.), (UP, INF)]
    want('ball in a race: straight out', min(go(A, 0, 1, d) for d in D), 2); want('round to the hole and out; 60 degrees only; the long way round; with another ball between; the long way past it', [len(walk(A, 0, L_(g), np.array(n))[0]) > 0 for g, n in ((-70, [1]), (-60, [1]), (290, [1]), (-70, [1, 2]), (290, [1, 2]))], [False, True, False, True, False])
    # a slot with a corner: up is roofed, sideways is walled, first sideways 60 and then up is free
    A = small([('case', box(200, 60, 100)-box(160, 80, 60)-box(50, 80, 100, (55, 0, 40))), ('block', box(40, 40, 40, (-40, 0, -5)))]); want('two or three legs: up', go(A, 1, 0, UP), 2); want('sideways and out', go(A, 1, 0, X), 2); want('sideways 95', go(A, 1, 0, X, 95), 0); want('then up', go(A, 1, 0, UP, INF, (95, 0, 0), 0), 0); want('turning up too early', go(A, 1, 0, UP, INF, (60, 0, 0), 0), 2)
    A = small([('a', box(50, 50, 50)), ('b', box(50, 50, 50, (45, 0, 0)))]); want('two blocks 5 mm in each other, apart', go(A, 0, 1, -X), 1); want('and through each other', go(A, 0, 1, X), 2); want('up, along the shared face', go(A, 0, 1, UP), 1)
    A = small([('sheet', box(.4, 300, 60)), ('wall', box(40, 400, 400, (47, 0, 0))), ('skin', box(.4, 400, 400, (-27, 0, 0)))]); want('a sheet of .4 mm, thinner than what is let pass: into a wall 27 mm off, away from it; into a skin as thin, away from it', [go(A, 0, 1, X), go(A, 0, 1, -X), go(A, 0, 2, -X), go(A, 0, 2, X)], [2, 0, 2, 0])
    A = small([('sheet', box(.4, 300, 60)), ('block', box(40, 400, 400, (10, 0, 0)))]); want('a sheet sliding along a wall .6 mm beside it, both senses, and up', [go(small([('sheet', box(.4, 300, 60)), ('wall', box(40, 400, 400, (20.8, 0, 0)))]), 0, 1, d) for d in (np.array([0, 1., 0]), np.array([0, -1., 0]), UP)], [0, 0, 0]); want('a sheet at 2 degrees to a wall, clear of it by .5 mm, along the wall', go(small([('sheet', box(.4, 300, 60).rotate((0, 0, 2)).translate((-6., 0, 0))), ('wall', box(40, 400, 400, (20., 0, 0)))]), 0, 1, UP), 0); A = small([('sheet', box(.4, 300, 60)), ('block', box(40, 400, 400, (10, 0, 0)))]); want('the same sheet drawn inside a block: they share space, both ways', [go(A, 0, 1, X), go(A, 0, 1, -X)], [1, 1])
    A = small([('a', box(50, 50, 50)), ('lip', box(20, 60, 5, (25+10-1., 0, 40))), ('lip3', box(20, 60, 5, (25+10-3., 0, 40)))]); want('a lip of 1 mm over the edge is under the patch', go(A, 0, 1, UP), 0); want('a lip of 3 mm is seen', go(A, 0, 2, UP), 2)
    # room for a tool: a dome nut is turned about its bolt and not about its flats; a U-bolt is held by its nuts, which are asked; what is truly shut in is told
    hexa = lambda af, h, z=0.: M.cylinder(h, af/3**.5, af/3**.5, 6).translate((0, 0, z)); dome = hexa(24, 13)+cyl(11.3, 10, 13)
    def tool(parts, i=0): A = _tools(parts); return Hand(A).room(i, np.array([j for j in range(len(parts)) if j != i]))
    want('dome nut M16 on a plate: free, size', [tool([('dome_nut', dome), ('plate', box(200, 200, 10, (0, 0, -5.1)))]), heads(_tools([('dome_nut', dome)]), 0)[0][0]], [None, 16])
    want('the same with a roof 5 mm above it and walls round it: no room', (lambda q: q and q[0])(tool([('dome_nut', dome), ('box', box(60, 60, 60, (0, 0, 20))-box(34, 34, 28.4, (0, 0, 14.1)))])), 16)
    leg = lambda x: cyl(4, 80, 0, 24).translate((x, 0, 0)); ub = leg(-28)+leg(28)+box(64, 8, 8, (0, 0, 80)); un = (hexa(13, 6.4, 5)-cyl(4.1, 40, -10, 24)).translate((28, 0, 0)); un2 = un.translate((-56, 0, 0))
    want('U-bolt with its nuts; a nut of it in the open; a nut of it shut in; a U-bolt without nuts', [tool([('ubolt', ub), ('ubolt_nut', un), ('ubolt_nut_2', un2)]), tool([('ubolt_nut', un), ('ubolt', ub), ('plate', box(100, 40, 4, (0, 0, 13.6))-cyl(4.5, 40, 0, 24).translate((28, 0, 0))-cyl(4.5, 40, 0, 24).translate((-28, 0, 0)))]), (lambda q: q and q[0])(tool([('ubolt_nut', un), ('ubolt', ub), ('box', box(24, 24, 40, (28, 0, 8))-box(17, 17, 36, (28, 0, 8))-cyl(4.5, 90, 0, 24).translate((28, 0, 0)))])), (lambda q: q and q[1])(tool([('ubolt', ub)]))], [None, None, 8, ['no head a tool could turn, and no nut on it']])
    # bayonet
    lug = lambda r, h, w: box(2*r, w, h); key = cyl(20, 100, -20)+(lug(30, 10, 12)^cyl(30, 10, -5)); lock = cyl(50, 40, -10)-cyl(21, 60, -20)-cyl(32, 13, -6.5)-box(66, 15, 40, (0, 0, 20)).rotate((0, 0, 90)); A = small([('lock', lock), ('key', key)]); info = np.zeros(6)
    want('bayonet: straight out while locked', go(A, 1, 0, UP), 2); s = _mesh(key), _mesh(lock); T = lambda deg: int(turn_pair(s[0][0], s[0][1], s[1][0], s[1][1], math.radians(deg), 1.6, .5, 1, info)); want('bayonet: turned a quarter', T(90), 0); want('right round', T(360), 0)
    A = small([('lock', lock), ('key', key.rotate((0, 0, 90)))]); want('then straight out', go(A, 1, 0, UP), 0); A = small([('lock', lock), ('key', key.rotate((0, 0, 60)))]); want('turned 60 degrees only', go(A, 1, 0, UP), 2)
    stop = lock+(box(9, 9, 13, (0, 25, 0))); s = _mesh(key), _mesh(stop); want('bayonet with a stop: 60 degrees free, 90 and 360 not, 60 backwards free', [T(60), T(90), T(360), T(-60)], [0, 2, 2, 0])
    ring = _mesh(cyl(60, 20)-cyl(40, 30, -5)); full = _mesh(box(10, 10, 8, (50, 0, 10))); s = full, ring; want('a block inside a closed ring turns through its material: they share space already', T(30), 1); s = _mesh(box(10, 10, 8, (50, 0, 40))), ring; want('a block above it turns free', T(360), 0)
    # chance: convex pieces swept exactly (hull of start and end) and cut with a heap of boxes by another kernel
    rng = np.random.default_rng(5); miss = false = n = struck = 0
    for t in range(400):
        a = M.hull_points(rng.uniform(-20, 20, (12, 3))); b = M(); d = rng.normal(size=3); d /= np.linalg.norm(d); L = float(rng.choice([30, 80, 200]))
        for _ in range(4): c = M.cube(rng.uniform(5, 50, 3), True).rotate(rng.uniform(0, 360, 3)).translate(rng.uniform(-90, 90, 3)); b += c
        if (a ^ b).volume() > 0: continue
        pts = np.asarray(a.to_mesh().vert_properties)[:, :3]; x = M.hull_points(np.concatenate([pts, pts+d*L])) ^ b; r = go(small([('a', a), ('b', b)], 8), 0, 1, d, L); n += 1; bb = x.bounding_box() if x.volume() > 0 else None
        # width of what is shared, seen along the way
        if bb is None: false += r > 0
        else:
            e = np.linalg.svd(np.eye(3)-np.outer(d, d))[0][:, :2]; big = any(not m3.CrossSection.hull_points(np.asarray(c.to_mesh().vert_properties)[:, :3]@e).offset(-1.8, m3.JoinType.Round).is_empty() for c in x.decompose()); struck += big; miss += big and r == 0
    want(f'{n} throws of a convex piece at a heap of boxes ({struck} really struck by more than the patch): missed, falsely struck', [int(miss), int(false)], [0, 0]); print('all right' if not bad else f'{len(bad)} WRONG'); return len(bad)
# ======================================================================== room for hand and tool
# metric size, across flats, socket: outside diameter and length with its drive (ratchet or torque head on top), spanner: reach from the axis. mm. After the standard sockets for hand (DIN 3124) and power (DIN 3129) tools
# and common ring spanners (DIN 838), rounded up, from memory: assumed. From M36 on the socket stands for a hydraulic torque head or the bell of a stud tensioner.
TOOLS = [(3, 5.5, 9, 60, 60), (4, 7, 11, 60, 80), (5, 8, 13, 60, 90), (6, 10, 15, 75, 110), (8, 13, 18, 75, 140), (10, 16, 23, 78, 170), (12, 18, 26, 80, 190), (16, 24, 33, 90, 240), (20, 30, 43, 110, 290), (24, 36, 51, 115, 330),
         (27, 41, 58, 120, 370), (30, 46, 64, 130, 410), (36, 55, 78, 170, 330), (42, 65, 92, 190, 380), (48, 75, 105, 205, 420), (56, 85, 120, 225, 470), (64, 95, 135, 245, 520), (72, 105, 150, 265, 560)]
SWING = 60                      # degrees of free sector for a ring spanner of twelve points: 30 for the arm, 30 to turn it
def _prism(P, h):
    """closed prism over a polygon (star-shaped quads given as inner and outer ring): P (n, 2, 2) from inside to outside, open or closed round"""
    n = len(P); closed = np.allclose(P[0], P[-1]); m = n-1; V = []
    for z in (0., h): V += [(*P[k, s], z) for k in range(n) for s in (0, 1)]
    F = []; i = lambda t, k, s: t*2*n+2*k+s
    for k in range(m):
        a, b, c, d = i(0, k, 0), i(0, k, 1), i(0, k+1, 1), i(0, k+1, 0); F += [(a, c, b), (a, d, c)]; e = 2*n; F += [(a+e, b+e, c+e), (a+e, c+e, d+e), (b, c, c+e), (b, c+e, b+e), (d, a, a+e), (d, a+e, d+e)]
    if not closed: F += [(0, 1, 1+2*n), (0, 1+2*n, 2*n)]; q = 2*m; F += [(q+1, q, q+2*n), (q+1, q+2*n, q+1+2*n)]
    return np.array(V, np.float32), np.array(F, np.int32)
def _sector(r0, r1, a0, a1, h, n): t = np.radians(np.linspace(a0, a1, n+1)); c = np.stack([np.cos(t), np.sin(t)], 1); return _prism(np.stack([c*r0, c*r1], 1), h)
def tool_bodies():
    B = []
    for M, af, D, L, reach in TOOLS:
        r = af/3**.5*1.02+.2; q = M/2+.8      # socket and eye reach inwards as far as the screw: over a nut nothing else stands there, and a ring as thin as their real wall (1.6 mm at M8) slips through the patch that counts
        B += [(f'tool.socket_{M}', 0, *_sector(q, D/2+.5, 0, 360, 1., 32)), (f'tool.eye_{M}', 0, *_sector(q, .75*af, 0, 360, .3*af, 32)), (f'tool.arm_{M}', 0, *_sector(r, reach, -SWING/2, SWING/2, .3*af, 6)), (f'tool.key_{M}', 0, *_sector(.05, max(.42*M, 2.5), 0, 360, 1., 16))]
    return B
def turned(A, b):
    """the axis a tool turns this screw or nut about: the first of its own directions round which it is as wide as a hexagon or a circle to all sides (narrowest over widest view .84 and more; hexagon .87). None: a U-bolt or another shape no tool turns"""
    V = A.V[A.vo[b]:A.vo[b+1]].astype(float); t = np.radians(np.arange(0, 180, 5))
    for a in A.own(b):
        a = np.asarray(a, float); e = np.eye(3)[np.argmin(np.abs(a))]; u = np.cross(a, e); u /= np.linalg.norm(u); v = np.cross(a, u); w = np.ptp(np.outer(V@u, np.cos(t))+np.outer(V@v, np.sin(t)), axis=0)
        if w.min() >= .84*w.max(): return a
    return None
def heads(A, b):
    """of a screw or nut: (metric size, hexagon?, axis, points on the axis where the tool sits with the way it comes from, height of the head); None for a stud, which the nut tightens"""
    V = A.V[A.vo[b]:A.vo[b+1]].astype(float); a = turned(A, b)
    if a is None: return 'no head'
    e = np.eye(3)[np.argmin(np.abs(a))]; u = np.cross(a, e); u /= np.linalg.norm(u); v = np.cross(a, u); x, y, h = V@u, V@v, V@a; cx, cy = (x.min()+x.max())/2, (y.min()+y.max())/2; r = np.hypot(x-cx, y-cy); R = r.max(); k = r > .9*R; h0, h1 = h[k].min(), h[k].max(); lo, hi = h.min(), h.max()
    if h1-h0 > .8*(hi-lo) and hi-lo > 2.4*R: return None
    t = np.degrees(np.arctan2(y-cy, x-cx))[r > .985*R] % 60; t = np.abs((t-t[0]+30) % 60-30); hexa = bool(t.max() < 6); size = min(TOOLS, key=lambda q: abs(q[1]-R*3**.5)) if hexa else min(TOOLS, key=lambda q: abs(1.6*q[0]-2*R)); o = u*cx+v*cy; ends = []
    if h1 > hi-.35*R or h1-h0 > .8*(hi-lo): ends.append((a, o+a*h0, o+a*h1))
    if h0 < lo+.35*R or h1-h0 > .8*(hi-lo): ends.append((-a, o+a*h1, o+a*h0))
    if not ends: ends = [(a, o+a*h0, o+a*h1), (-a, o+a*h1, o+a*h0)]
    return size, hexa, ends, h1-h0
LIMITS = 'Carried by hand through the room: tested with a ball of 600 mm (larger if the piece needs it) on everything that stands when the step is finished; only the last metre from the hand to the seat of the piece is tested, if need be, on what stands at the moment it moves. Not tested: whether a ladder or a floor is under the way, how a person bends, and whether the leaves of doors and hatches swing open; they are taken as open.'
VERDICTS = dict(proven='free way from the seat to the open, or to the room and out of it in the hands of a person. '+LIMITS, free_to_the_room='free from the seat into the room, but no way out of the room was found for a person who carries it: not finished', blocked='something stands in its way', not_judged='with the reason named')
def held_(O):
    """the check asks for itself whether people may be in the hub; what order.json says of it does not count"""
    for q in O['steps']+O['exchange']:
        q.pop('open', None); w = hub_held(q['id']) if q['id'] in HUB_STEPS else SETTLE.get(q['id'])
        if w: q['open'] = w
    return O
class Hand:                       # rivets are not turned: no tool is asked for them
    def __init__(s, A): s.A = A; s.h = {}; s.ix = {k.split('.')[1]: int(A.pieces(k)[0]) for k in A.kinds if k.startswith('tool.')}; s.far = np.array([placed(k) is None for k in A.kinds])[A.k]; s.last = {}
    def put(s, t, axis, at, turn, near):
        """sets tool t with its foot at a point, its axis along axis, turned by some degrees; -> index"""
        A = s.A; i = s.ix[t]; e = np.eye(3)[np.argmin(np.abs(axis))]; u = np.cross(axis, e); u /= np.linalg.norm(u); v = np.cross(axis, u); c, q = math.cos(math.radians(turn)), math.sin(math.radians(turn)); A.R[i] = np.stack([u*c+v*q, v*c-u*q, axis], 1); A.T[i] = at; A.C[i] = A.R[i]@A.bc[A.ib[i]]+at; return i
    def room(s, i, near):
        """None if there is room for a tool, else (size, what stands in the way of the socket, of the spanner)"""
        A = s.A; b = A.ib[i]
        if b not in s.h: s.h[b] = heads(A, b)
        if s.h[b] is None: return None
        if s.h[b] == 'no head':      # held by its nuts, and they are asked for themselves. If no nut touches it, nobody has asked: then it is told
            for j in np.flatnonzero((np.maximum(A.lo-A.hi[i], A.lo[i]-A.hi).max(1) < 1.) & A.loose[A.ib]):
                if j == i: continue
                if (c := A.ib[j]) not in s.h: s.h[c] = heads(A, c)
                if isinstance(s.h[c], tuple) and s.h[c][1]: return None
            return 0, ['no head a tool could turn, and no nut on it'], []
        (M, af, D, L, reach), hexa, ends, hh = s.h[b]; bad = [set(), set()]; A.G[i] = 1
        try:
            for a, foot, top in ends:
                a, foot, top = A.R[i]@a, A.R[i]@foot+A.T[i], A.R[i]@top+A.T[i]
                if hexa: t = s.put(f'socket_{M}', a, foot+a*min(2., .3*hh), 0, near); r, c = A.ask(t, a, L+hh, near=near, every=True, rest_ok=0)
                else: t = s.put(f'key_{M}', a, top+a*.6, 0, near); r, c = A.ask(t, a, L, near=near, every=True, rest_ok=0)
                if not len(r): return None
                bad[0].update(A.kinds[A.k[j]] for j in r)
                if not hexa: continue
                f = foot+a*max(hh/2-.15*af, .6); t = s.put(f'eye_{M}', a, f, 0, near); r, c = A.ask(t, a, 1.5, near=near, every=True, rest_ok=0)
                if len(r): bad[1].update(A.kinds[A.k[j]] for j in r); continue
                L_ = [s.last[b]] if b in s.last else []
                for w in L_+list(range(0, 360, 20)):
                    t = s.put(f'arm_{M}', a, f, w, near); r, c = A.ask(t, a, 1.5, near=near, rest_ok=0)
                    if not len(r): s.last[b] = w; return None
                    bad[1].add(A.kinds[A.k[r[0]]])
            return M, sorted(bad[0]), sorted(bad[1])
        finally: A.G[i] = 0

# ======================================================================== the check
def numbers(t):
    out = []
    for q in t.split(','):
        if '-' in q: a, b = map(int, q.split('-')); out += range(a, b+1) if b >= a else range(a, b-1, -1)
        elif q: out.append(int(q))
    return out
WAYS_IN = ('thread', 'press'); OPEN = 'shares space with a neighbour already where it stands, not declared'
def way_of(A, i, way):
    """the way of a piece as it stands in order.json (directions and points in the piece's own frame) -> in the world"""
    out = []
    for w in way:
        d = A.R[i]@np.array(w[:3])/np.linalg.norm(w[:3]); out.append((d, w[3] or INF) if len(w) == 4 else (d, w[3], 'turn') if w[4] == 'turn' else (d, w[3], 'round', *(A.R[i]@np.array(w[5:8], float)+A.T[i])))
    return out
class Check:
    def __init__(s, A, O, tools=True):
        s.A, s.O = A, O; s.steps = O['steps']; s.by = {b: [q for q in s.steps if q['bench'] == b] for b in O['benches']}; s.ix = {}; s.res = []; s.faults = []; s.shared = collections.Counter(); s.soft = collections.defaultdict(collections.Counter); s.notool = {}; s.unknown = []; s.n = collections.Counter(); s.tested = 0; s.fastened = 0; s.ways_out = []; s.inroom = collections.Counter()
        for k in A.kinds: I = A.pieces(k); s.ix[k] = dict(zip(A.num[I].tolist(), I.tolist()))
        s.hand = Hand(A) if tools else None; s.state = np.zeros(A.n, np.uint8); s.fits = [q for f in sorted((HERE/'fits').glob('*.json')) for q in json.loads(f.read_text())]
    def rows(s, step):
        """runs with their pieces"""
        out = []
        for k, t, way, e in step['runs']:
            if k == '@unit': out.append((k, int(t), way, e)); continue
            I = []
            for n in numbers(t):
                i = s.ix.get(k, {}).get(n)
                if i is None: s.unknown.append(f'{k}#{n}')
                else: I.append(i)
            if I: out.append((k, I, way, e))
        return out
    def content(s, b):
        if b not in s.cont: s.cont[b] = np.array(sorted({i for q in s.by[b] for r in s.rows(q) if r[0] != '@unit' for i in r[1]} | {i for q in s.by[b] for j in q['joins'] for i in s.content(j['bench'])}), np.int64)
        return s.cont[b]
    cont = {}
    def once(s, whole):
        """is every piece named exactly once"""
        c = np.zeros(s.A.n, np.int64)
        for q in s.steps:
            for r in s.rows(q):
                if r[0] != '@unit': np.add.at(c, r[1], 1)
        J = collections.Counter(j['bench'] for q in s.steps for j in q['joins']); real = np.array([not k.startswith(('tool.', 'turner.')) for k in s.A.kinds])[s.A.k]; s.missing = np.flatnonzero((c == 0) & real); s.twice = np.flatnonzero(c > 1); s.unjoined = [b for b in s.O['benches'] if b != 'sea' and J[b] != 1]; s.unknown = sorted(set(s.unknown)) if whole else []
    def ways(s, i): return s.A.ways(i, [(0, 0, 1), (0, 0, -1), (0, 1, 0), (0, -1, 0), (1, 0, 0), (-1, 0, 0), *s.shaft])
    def fault(s, step, i, near, given):
        """no way as given: any other straight way? else the nearest one, and what stands in it"""
        A = s.A; best = None
        for d in given+s.ways(i):
            r, c = A.ask(i, d, INF, near=near, every=True); hit = r[c == 2]
            if best is None or len(hit) < len(best[1]): best = (d, hit)
            if not len(hit): s.n['other'] += 1; s.res[-1]['other'] = s.res[-1].get('other', 0)+1; s.share(i, r); return
        s.n['blocked'] += 1; s.faults.append(dict(step=step['id'], piece=A.name(i), way=[round(float(x), 3) for x in best[0]], by=[A.name(j) for j in best[1][:12]], many=int(len(best[1])))); s.verdict[i] = 2
    def share(s, i, r, pairs=None):
        """a move that is free but for space the two share already where they stand. Proven only if every such pair is declared in crew/fits/ as a thread or a press fit: then the way in is that fit"""
        N = s.A.kinds; K = s.A.k; bad = None
        for x, j in (pairs if pairs is not None else [(i, j) for j in r]):
            a, b = N[K[x]], N[K[j]]; k = tuple(sorted((a, b)))
            if k not in s.pairs: s.pairs[k] = next((q['kind'] for q in sorted(s.fits, key=lambda q: q['kind'] not in WAYS_IN) for x_, y_ in ((a, b), (b, a)) if fnmatch.fnmatch(x_, q['a']) and fnmatch.fnmatch(y_, q['b'])), None)
            if s.pairs[k] in WAYS_IN: continue
            s.shared[(*k, s.pairs[k] or '')] += 1
            if s.pairs[k] is None: bad = OPEN
            elif bad is None: bad = f'declared as {s.pairs[k]}: no fit that a piece slides or screws into'
        if bad: s.n['shares'] += 1; s.no(bad)
        else: s.n['clear'] += 1
        if pairs is None: s.verdict[i] = 1 if bad else 0
    def no(s, why): q = s.res[-1].setdefault('why', {}); q[why] = q.get(why, 0)+1
    pairs = {}
    def leave(s, step, rows, act, alive):
        """the pieces of one step leave, last first"""
        A = s.A; units = {}
        def members(n): return np.array([i for r in rows if r[3].get('unit') == n for i in (r[1] if r[0] != '@unit' else members(r[1]))], np.int64)
        def go(rows_, act, alive):
            todo = []; ends = []; full = act[alive[act] > 0]
            for r in reversed(rows_):
                if r[0] == '@unit': todo.append(('@', r, None)); continue
                k, I, way, e = r; w = soft(k) if 'soft' in e else None
                for i in reversed(I): todo.append(('soft', i, w) if w else ('last', i, way) if 'last' in e else ('go', i, way))
            x = 0
            while x < len(todo):
                kind, i, way = todo[x]
                if kind == 'last':
                    near = act[alive[act] > 0]; kind, way = ('soft', ROW) if last_of_row(A, i, way_of(A, i, way), near[near != i]) else ('go', way); todo[x] = (kind, i, way)
                if kind == 'soft': s.n['soft'] += 1; s.no(way); s.soft[way][A.kinds[A.k[i]]] += 1; s.verdict[i] = 3; alive[i] = 0; x += 1; continue
                if kind == '@':
                    M = members(i[1]); alive[M] = 0; near = act[alive[act] > 0]; by = []; sh = []; o = np.zeros(3); s.captive(step, M, near, act, alive)
                    for q, w in enumerate(i[2]): d = np.array(w[:3])/np.linalg.norm(w[:3]); L = w[3] or INF; h, r_ = crowd_(A, M, near, d, L, o, 1, True); by += h if q == 0 else h+r_; sh += r_ if q == 0 else []; o = o+d*(0 if L >= INF else L)
                    s.n['units'] += 1; s.res[-1]['units'] = s.res[-1].get('units', 0)+1
                    if by: s.n['blocked'] += 1; s.faults.append(dict(step=step['id'], piece=f'body of {len(M)} pieces with {A.name(by[0][0])}', way=[round(float(q), 3) for q in d], by=sorted({A.name(b) for _, b in by})[:12], many=len({b for _, b in by})))
                    else: s.share(None, None, sh)
                    al = np.zeros(A.n, np.uint8); al[M] = 1; go([r for r in rows if r[3].get('unit') == i[1]], M[np.argsort(-A.rad[M], kind='stable')], al); x += 1; continue
                near = act[alive[act] > 0]
                if len(way) == 1 and not way[0][3]:       # as many as go in a row along known ways
                    y = x
                    while y < len(todo) and todo[y][0] == 'go' and len(todo[y][2]) == 1 and not todo[y][2][0][3] and y-x < 4000: y += 1
                    I = np.array([t[1] for t in todo[x:y]], np.int64); W = np.array([t[2][0] for t in todo[x:y]], float); D = np.einsum('nij,nj->ni', A.R[I], W[:, :3]); D /= np.linalg.norm(D, axis=1)[:, None]; Ls = np.where(W[:, 3] > 0, W[:, 3], INF); sh = np.zeros(len(I), np.int64); m = run(I, D, Ls, near, alive, A.S, A.G, A.stat, sh); after = alive.copy(); s.tested += m
                    for z in range(m):
                        if sh[z]: near = np.concatenate([act[after[act] > 0], I[z+1:]]); r, c = A.ask(I[z], D[z], Ls[z], near=near, every=True); s.share(I[z], r)
                        else: s.n['clear'] += 1; s.verdict[I[z]] = 0
                    s.tools(step, I[:m], act, after, I); x += m; A.grow()
                    if m < len(I): i = int(I[m]); near = act[alive[act] > 0]; s.fault(step, i, near, [D[m]]); s.tools(step, I[m:m+1], act, alive, I[m:m+1]); alive[i] = 0; x += 1
                    continue
                bad, sh = walk(A, i, way_of(A, i, way), near, True); ok = not bad; s.n['turns'] += any(len(w) > 4 for w in way)
                s.tested += 1
                if ok and way: last = len(way[-1]) == 4 and way[-1][3] > 0 and not any(len(w) > 5 for w in way); s.n['rolled'] += any(len(w) > 5 for w in way); c0 = s.n['clear']; s.share(i, sh); ends += [(i, (c_ := A.C[i]+sum(A.R[i]@np.array(w[:3])/np.linalg.norm(w[:3])*w[3] for w in way if len(w) == 4)), near[(np.abs(A.C[near]-c_) < A.half[near]+ARM+A.rad[i]+200).all(1) & (near != i)].copy())] if last and s.n['clear'] > c0 else []; s.n['legs'] += len(way) > 1; s.res[-1]['legs'] = s.res[-1].get('legs', 0)+(len(way) > 1)
                else: s.fault(step, i, near, [])
                s.tools(step, np.array([i]), act, alive, np.array([i])); alive[i] = 0; x += 1; A.grow()
            if ends: s.carry(step, full, ends)
        go([r for r in rows if 'unit' not in r[3]], act, alive)
    def carry(s, step, stand, ends):
        """pieces that are free in the room: does the room let them out, in the hands of a person?"""
        A = s.A; t = time.time(); Q = Rooms(A, stand, [c for _, c, _ in ends]); good = 0; ways = {}; opens = np.array([OPENS.search(k) is not None for k in A.kinds])[A.k]; hand = 0
        for i, c, near in ends:
            w = Q.way(i, c)
            if w is None: w = Q.way(i, c, near[~opens[near]]); hand += w is not None      # what is put in after this piece does not stand between it and the person
            if w is None: s.n['clear'] -= 1; s.n['toroom'] += 1; s.verdict[i] = 4; s.inroom[step['id'], A.kinds[A.k[i]]] += 1; continue
            good += 1; s.n['room'] += 1; k = tuple(np.round(w[-1]/2000)); ways.setdefault(k, [0, i, w]); ways[k][0] += 1
        for m, i, w in ways.values(): s.ways_out.append(dict(step=step['id'], pieces=m, first=A.name(i), ball=round(2*max(PERSON, float(A.rad[i])+10)), open=Q.through(w), way=np.round(w).astype(int).tolist()))
        say(f'  {step["id"]}: {len(ends)} pieces carried by hand, out of the room {good} ({hand} of them before what is put in later in this step stands round them); {Q.stat[0]} places measured exactly, {time.time()-t:.0f} s')
    def tools(s, step, I, act, after, batch):
        A = s.A
        if s.hand is None: return
        K = [z for z in range(len(I)) if A.loose[A.ib[I[z]]] and 'rivet' not in A.kinds[A.k[I[z]]]]
        if not K: return
        stay = act[(after[act] > 0) & s.hand.far[act]]
        for z in K:
            i = I[z]; b = batch[z+1:]; s.fastened += 1; q = s.hand.room(i, np.concatenate([stay[stay != i], b[s.hand.far[b]]]))
            if q: k = s.notool.setdefault((step['id'], A.kinds[A.k[i]]), dict(size=f'M{q[0]}', pieces=0, first=A.name(i), socket=collections.Counter(), spanner=collections.Counter())); k['pieces'] += 1; k['socket'].update(q[1]); k['spanner'].update(q[2]); s.flag[i] = True
        A.grow()
    def captive(s, step, M, near, act, alive):
        """screws that travel in a body and hold it to what stands (the flange bolts of a yaw drive) are turned when the body is in its place: there, with the whole body round them, the tool must have its room, not on the bench"""
        A = s.A
        if s.hand is None: return
        for i in M:
            if not A.loose[A.ib[i]]: continue
            a = A.R[i]@A.own(A.ib[i])[0]; e = np.eye(3)[np.argmin(np.abs(a))]; u = np.cross(a, e); u /= np.linalg.norm(u); v = np.cross(a, u)
            if any(len(A.ask(i, d, 6., near=near)[0]) for d in (u, v, -u, -v)): al = alive.copy(); al[M] = 1; s.tools(step, np.array([i]), act, al, np.array([i])); s.n['captive'] += 1
    def joined(s, q, act, alive):
        """the benches that arrive whole in this step leave whole"""
        A = s.A
        for j in reversed(q['joins']):
            G = s.content(j['bench']); G = G[alive[G] > 0]
            alive[G] = 0; near = act[alive[act] > 0]; d = np.array(j['way'][0][:3], float); by, sh = crowd_at(A, G, near, d/np.linalg.norm(d), q['id']) if len(near) and len(G) else ([], []); s.n['joins'] += 1
            if by: s.n['blocked'] += 1; K = collections.Counter((A.kinds[A.k[x]], A.kinds[A.k[y]]) for x, y in by); s.faults.append(dict(step=q['id'], piece=f'the whole body {j["bench"]}, {len(G)} pieces', way=j['way'][0][:3], by=[f'{x} against {y} ({n} x)' for (x, y), n in K.most_common(40)], many=len({y for _, y in by})))
            else: s.share(None, None, sh)
    def exchange(s):
        """the blade comes out of the finished machine: its steps stand in the order in which things leave; the way in is the same backwards"""
        A = s.A; s.shaft = s.dirs; group = None; tool = np.flatnonzero(np.array([k.startswith('turner.') for k in A.kinds])[A.k])
        for q in s.O['exchange']:
            g = q['id'].split('-')[0]
            if g != group: group = g; I = s.content('sea'); I = np.concatenate([I, tool]) if g == 'tool' else I; late = [r for z in s.O['steps'][next((i for i, z in enumerate(s.O['steps']) if z['id'] == 'sea-18b'), len(s.O['steps'])):] for r in s.rows(z) if r[0] != '@unit']; I = np.setdiff1d(I, np.concatenate([r[1] for r in late])) if g == 'tool' and late else I; alive = np.zeros(A.n, np.uint8); alive[I] = 1; act = I[np.argsort(-A.rad[I], kind='stable')]
            rows = s.rows({**q, 'runs': q['runs'][::-1]}); s.res.append(dict(step=q['id'], pieces=sum(len(r[1]) for r in rows if r[0] != '@unit'))); n0 = s.n.copy(); s.leave(q, rows, act, alive); s.joined(q, act, alive); s.res[-1].update({k: s.n[k]-n0[k] for k in s.n if s.n[k] != n0[k]}); say(q['id'], s.res[-1]); A.keep()
    def bench(s, b, only=None):
        """from the last step of a bench to its first; every step of it, or only those wanted (the others leave without a test)"""
        A = s.A; I = s.content(b); alive = np.zeros(A.n, np.uint8); alive[I] = 1; act = I[np.argsort(-A.rad[I], kind='stable')]; s.shaft = s.dirs if b not in ('yring', 'pile', 'landing', 'tp', 'tower', 't1', 't2', 't3', 't4') else []
        for q in reversed(s.by[b]):
            rows = s.rows(q); mine = np.array([i for r in rows if r[0] != '@unit' for i in r[1]], np.int64); t = time.time()
            assert (alive[mine] == 1).all(), q['id']
            if only is None or only(q, mine):
                s.res.append(dict(step=q['id'], pieces=len(mine))); n0 = s.n.copy(); s.leave(q, rows, act, alive)
                s.joined(q, act, alive)
                s.res[-1].update({k: s.n[k]-n0[k] for k in s.n if s.n[k] != n0[k]}); say(f'{q["id"]:9s} {len(mine):6d} pieces', ', '.join(f'{WORDS[k]} {v}' for k, v in s.res[-1].items() if k in WORDS), f'({time.time()-t:.0f} s)'); A.keep()
            for r in rows:
                if r[0] != '@unit': alive[r[1]] = 0
            for j in q['joins']: alive[s.content(j['bench'])] = 0
        s.empty = s.empty and not alive.any()
        # and forwards: what stands before each step is what the way out left standing
        here = np.zeros(A.n, bool); n = 0
        for q in s.by[b]:
            for j in q['joins']: G = s.content(j['bench']); s.empty &= not here[G].any(); here[G] = True; n += len(G)
            for r in s.rows(q):
                if r[0] != '@unit': s.empty &= not here[r[1]].any(); here[r[1]] = True; n += len(r[1])
        s.empty &= n == len(I) == int(here.sum())
    empty = True
WORDS = dict(clear='proven', shares='not judged, already overlapping', blocked='blocked', soft='not judged', other='by another way than written', units='small bodies', captive='screws that travel with a body', legs='two or three legs', room='of them carried out of the room by hand', toroom='free to the room only', joins='bodies joined')
def turning(A, C, show):
    """the finished rotor goes right round: everything that turns against everything that stands, in one test for each pair"""
    from order import SHAFT, needs
    ROT = np.isin(A.frame, ['rotor', *(f'{f}_{k}' for f in ('blade', 'blade_axis', 'pitch') for k in (1, 2, 3))]); O_, B = SHAFT; I = np.flatnonzero(ROT); J_ = np.flatnonzero(~ROT & (A.frame != 'tool')); X = np.stack([B[1], B[2], B[0]]); q = (A.C-O_)@X.T; r = np.hypot(q[:, 0], q[:, 1]); R = A.rad; k = q[J_, 2]-R[J_] < (q[I, 2]+R[I]).max(); J_ = J_[k & (r[J_]-R[J_] < (r[I]+R[I]).max()) & (q[J_, 2]+R[J_] > (q[I, 2]-R[I]).min())]; seen = {}; bad = collections.Counter(); n = 0; info = np.zeros(6)
    P = {}
    def prof(i):                                         # box of a piece in (radius, along the axis), from its corners
        V = (A.V[A.vo[A.ib[i]]:A.vo[A.ib[i]+1]].astype(float)@A.R[i].T+A.T[i]-O_)@X.T; F = A.F[A.fo[A.ib[i]]:A.fo[A.ib[i]+1]]; rr = np.hypot(V[:, 0], V[:, 1]); return V, F, rr.max(), V[:, 2].min(), V[:, 2].max()
    ji = J_[np.argsort(q[J_, 2]-R[J_])]; lo = q[ji, 2]-R[ji]; big = R[ji].max()
    for i in I:
        a, b = q[i, 2]-R[i], q[i, 2]+R[i]; c = ji[:np.searchsorted(lo, b)]; c = c[(q[c, 2]+R[c] > a) & (np.abs(r[c]-r[i]) < R[c]+R[i])]
        for j in c:
            key = (A.sha[A.ib[i]], A.sha[A.ib[j]], round(r[i]), round(q[i, 2]), round(r[j]), round(q[j, 2]))
            if key in seen: v = seen[key]
            else:
                if i not in P: P[i] = prof(i)
                if j not in P: P[j] = prof(j)
                if len(P) > 4000: P.clear(); P[i] = prof(i); P[j] = prof(j)
                Vi, Fi, ri, a0, a1 = P[i]; Vj, Fj, rj, b0, b1 = P[j]; t = max(A.tol[A.ib[i]], A.tol[A.ib[j]]); v = 0
                if min(a1, b1)-max(a0, b0) > PATCH[t]: n += 1; v = turn_pair(Vi, Fi, Vj, Fj, 2*math.pi, PATCH[t], EPS[t], 0, info)
                seen[key] = v
            if v: bad[(A.kinds[A.k[i]], A.kinds[A.k[j]])] += 1
    return n, bad
def solids():
    """which shapes were judged: for each module when its solids were drawn, their print, and the print of its source as the drawing wrote it (crew/order_run.sh adds the name of the commit checked out, if its files are the same; no older commit is needed)"""
    out = {}
    for d in sorted(MOD.iterdir()):
        f = d/'closed/parts.json'
        if f.exists(): t = max(q.stat().st_mtime for q in (d/'closed').iterdir()); h = hashlib.md5(f.read_bytes()+b''.join(hashlib.md5(q.read_bytes()).digest() for q in sorted((d/'closed').glob('*.npz')))).hexdigest(); out[d.name] = dict(drawn=time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime(t)), md5=h, **{k: v for k, v in (json.loads((d/'closed/sum.json').read_text()) if (d/'closed/sum.json').exists() else {}).items() if k in ('source', 'common', 'head') and v})
    C = collections.defaultdict(list); [C[q['common']].append(m) for m, q in out.items() if 'common' in q]
    if len(C) > 1: print('remark: drawn with different versions of the shared drawing files (many edits there change no shape):', ' | '.join(' '.join(v) for v in C.values()))
    return out
def head(): return f'tolerances, mm, for pieces up to 300 mm / up to 5 m / larger: narrowest patch that counts {PATCH[0]} / {PATCH[1]} / {PATCH[2]} (rays {PATCH[0]/2} / {PATCH[1]/2} / {PATCH[2]/2} apart, 3 x 3 in a row must strike; always found from {1.5*PATCH[0]:.1f} / {1.5*PATCH[1]:.0f} / {1.5*PATCH[2]:.1f} on),\n  struck deeper than eps {EPS[0]} / {EPS[1]} / {EPS[2]} along the way; at most {RAYS} rays a pair: over 1 m x 1 m the rays stand wider, 10 m x 10 m 20 mm apart (patch 40 to 60 mm); a screw of diameter D may bite {BITE[0]} D + {BITE[1]} sideways'
def wanted(i, pre): return any(i == p[1:] if p[0] == '=' else i.startswith(p) for p in pre)
def not_from_here(stamp):
    """modules whose solids were not drawn from the source that stands beside this file: a proof on them would belong to another machine"""
    import one_machine as om; want = om.here(); bad = []      # the marks as the drawing itself makes them (crew/build.py asks the same function)
    for m, q in stamp.items():
        if m not in want or m != 'base' and q.get('source') != want[m]['source']: bad.append(m)
        elif q.get('common') != want[m]['common']: bad.append(m+' (shared drawing files)')
        elif q.get('head') != want[m].get('head'): bad.append(m+' (drawn with the larger head on trial, or without it beside others with it)')
    try: q = json.loads((oe.TOOLS/'turner/closed/sum.json').read_text())      # the turning tool stands in the exchange: it too must be the one of today
    except Exception: q = {}
    if any(q.get(k) != want.get('turner', {}).get(k) for k in ('source', 'common', 'head')) or not q.get('source'): bad.append('turner (the turning tool)')
    return bad+[m+' (no solids)' for m in ('base', *om.MODULES) if m not in stamp]
def verdict(causes, unjudged):
    """the last line. causes: {what: how many}"""
    causes = {k: int(v) for k, v in causes.items() if v}
    print('PASSED: every move that can be judged is proven, forwards and backwards'+(f'; {unjudged} moves the test cannot judge are named above with the reason' if unjudged else '') if not causes else 'NOT PASSED: '+'; '.join(f'{v} x {k}' for k, v in causes.items())+(f'. Besides, {unjudged} moves cannot be judged by this test, named above with the reason' if unjudged else ''), flush=True)
    return int(bool(causes))
def final(jobs, show):
    """the one command: everything, and one verdict"""
    import subprocess
    causes = collections.Counter(); unjudged = 0; end = False
    try:
        lost = bodies_told(json.loads((HERE/'order.json').read_text())); causes['main bodies without a great step, or great steps of no main body'] += len(lost); [print('GREAT STEPS:', q) for q in lost]
        O = json.loads((HERE/'order.json').read_text()); e = [s['id'] for s in O['steps'] if s.get('engine') != VERSION]; causes['steps whose ways were planned by another engine than the one that checks'] += len(e); causes['order.json is not whole from this engine'] += O.get('engine') != VERSION
        if e: print(f'planned by another engine than {VERSION}:', *e)
        gate(); n = selftest(); causes['wrong answers of the engine on things whose answer is known'] += n
        f = HERE/'order_great.json'; t = time.time(); r = subprocess.run([sys.executable, str(HERE/'order_check.py'), 'great']).returncode; g = json.loads(f.read_text()) if f.exists() and f.stat().st_mtime >= t-1 else None
        if g is None: causes['great steps not checked'] += 1
        else:
            for k, w in (('blocked', 'great steps blocked'), ('shares', 'great steps sharing space at rest'), ('held', 'great steps held for an open question'), ('missing', 'pieces no great step brings'), ('twice', 'pieces brought twice by great steps')): causes[w] += g[k]
            causes['places where the great steps are older than the shapes'] += len(g['stale']); causes['great steps end without the whole machine'] += not g['whole']
            if r and not any(causes.values()): causes['great steps failed'] += 1
        c, unjudged = everything(jobs, show); causes.update(c); end = True
    except SystemExit: pass
    except Exception: import traceback; traceback.print_exc()
    if not end: causes['the check did not come to its end'] += 1
    f = HERE/'order_result.json'
    if end: print(f'TOTAL: {json.loads(f.read_text())["proven"]} moves proven, {unjudged} moves not judged')
    r = verdict(causes, unjudged)
    if end: d = json.loads(f.read_text()); d['verdict'] = dict(passed=not r, causes={k: int(v) for k, v in causes.items() if v}, cannot_be_judged=int(unjudged)); f.write_text(json.dumps(d, separators=(',', ':')))
    elif f.exists(): aside([f])              # no old verdict stays beside a check that broke off
    return r
def everything(jobs, show):
    """every step in a process of its own, the exchange, then once over the whole: is each piece named once, does the rotor go round. -> causes why it is not passed, moves that cannot be judged"""
    O = held_(json.loads((HERE/'order.json').read_text())); size = {s['id']: sum(len(numbers(r[1])) for r in s['runs'] if r[0] != '@unit') for s in O['steps']}; me = str(HERE/'order_check.py')
    key = print_of(HERE/'order.py', HERE/'order_check.py', HERE/'order.json'); kf = CACHE/'check.key'        # a check that was cut off goes on from what it has, if nothing has changed
    if not kf.exists() or kf.read_text() != key: aside(CACHE.glob('result_*.json')); kf.write_text(key)
    have = {f.stem[8:] for f in CACHE.glob('result_=*.json')}; print(f'checked before, kept: {len(have)}', flush=True)
    if 'pile-1' not in have: many({'pile-1': [me, 'step==pile-1']}, 1, 'check')
    many({i: [me, 'step=='+i, 'show=20'] for i in sorted(size, key=lambda i: -size[i]) if i != 'pile-1' and i not in have} | ({'exchange': [me, 'step==exchange', 'show=20']} if O['exchange'] and 'exchange' not in have else {}), jobs, 'check')
    A = load(None, tool_bodies()); A.know('check_whole'); C = Check(A, O, False); C.once(True); T = turning(A, C, show); n = collections.Counter(); steps = {}; shares = collections.Counter(); soft_ = collections.defaultdict(collections.Counter); blocked = []; nt = []; fastened = 0; never = []; reasons = collections.Counter(); empty = True; pieces = {}; outs = []; held = {}
    for s in O['steps']:
        f = CACHE/f'result_={s["id"]}.json'
        if not f.exists(): never.append(s['id']); continue
        r = json.loads(f.read_text()); n.update(r['counts']); blocked += r['blocked']; outs += r.get('ways_out', []); nt += r['no_tool']; fastened += r['fastened']; empty &= r['empty']; c = r['counts']
        for a, b, m, w in r['shares']: shares[a, b, w] += m
        for w, K in r['not_judged'].items(): soft_[w].update(K)
        for k, w in r['pieces'].items():
            for x, l in w.items(): pieces.setdefault(k, {}).setdefault(x, []).extend(l)
        if s.get('open'): n['clear'] -= c.get('clear', 0); n['room'] -= c.get('room', 0); n['soft'] += c.get('clear', 0); held[s['id']] = (c.get('clear', 0), s['open']); r['steps'] = [{**q, 'why': {**q.get('why', {}), **({s['open']: c.get('clear', 0)} if q['step'] == s['id'] and c.get('clear') else {})}} for q in r['steps']]; c = {**c, 'clear': 0, 'room': 0}
        w = next((q.get('why', {}) for q in r['steps'] if q['step'] == s['id']), {}); steps[s['id']] = dict(state='empty' if not size[s['id']] and not s['joins'] else 'blocked' if c.get('blocked') else 'held: open question' if s.get('open') else 'free to the room in part' if c.get('toroom') else 'not judged in part' if w else 'proven', **({'open_question': s['open'], 'ways_free_but_held': held[s['id']][0]} if s.get('open') else {}), proven=c.get('clear', 0), proven_carried_out_of_the_room=c.get('room', 0), free_to_the_room=c.get('toroom', 0), blocked=c.get('blocked', 0), not_judged=w, no_tool=sum(q['pieces'] for q in r['no_tool']), other_way_than_written=c.get('other', 0))
        for k, m in w.items(): reasons[k] += m
    f = CACHE/'result_=exchange.json'; ex = json.loads(f.read_text()) if f.exists() else None; why_ = {q['id']: q['open'] for q in O['exchange'] if q.get('open')}; ex = ex and {q['step']: dict(**({'open_question': why_[q['step']], 'ways_free_but_held': q.get('clear', 0)} if q['step'] in why_ else {}), proven=0 if q['step'] in why_ else q.get('clear', 0), shares=q.get('shares', 0), other_way_than_written=q.get('other', 0), cannot_be_judged=q.get('soft', 0), free_to_the_room=q.get('toroom', 0), blocked=q.get('blocked', 0), not_judged=q.get('why', {})) for q in ex['steps']} | {'blocked': ex['blocked'], 'no_tool': ex['no_tool']}
    miss = sorted({A.kinds[A.k[i]] for i in C.missing}); st = collections.Counter(q['state'] for q in steps.values()); moves = sum(n[k] for k in ('clear', 'toroom', 'shares', 'blocked', 'soft')); K = collections.Counter(); why = {}
    print(head()); stamp = solids(); print(f'solids: {stamp}'); print(f'{A.n-len(tool_bodies())} pieces, {len(O["steps"])} steps: {dict(st)}, not checked {len(never)} {never}')
    print(f'{moves} moves (pieces, small bodies, benches): PROVEN {n["clear"]} (of them {n["room"]} carried out of the room by hand), FREE TO THE ROOM ONLY {n["toroom"]}, BLOCKED {n["blocked"]}, NOT JUDGED {n["shares"]+n["soft"]}: {dict(reasons)}')
    for i, q in steps.items(): print(f'  {i:10s} proven {q["proven"]:6d}  free to the room {q["free_to_the_room"]:5d}  blocked {q["blocked"]:5d}  not judged {sum(q["not_judged"].values()):5d} {q["not_judged"] or ""}')
    for w in sorted(set(q for _, q in held.values()) | set(why_.values())): print('HELD, not called proven though the ways are free:', ' '.join([f'{i} ({m})' for i, (m, q) in held.items() if q == w]+[i for i, q in why_.items() if q == w]), '|', w)
    print('exchange of a blade:', {k: v for k, v in ex.items() if k not in ('blocked', 'no_tool')} if ex else 'not checked', [f'{f["piece"]} by {f["by"][:3]}' for f in (ex or {}).get('blocked', [])][:show])
    print(f'no step brings {len(C.missing)} pieces {miss[:show]}; twice {len(C.twice)}; in the order but not built {len(C.unknown)} {C.unknown[:10]}; benches never joined {C.unjoined}; same pieces standing forwards and backwards: {empty}')
    print(f'the rotor goes right round: struck {sum(T[1].values())} pairs {T[1].most_common(show)}, {T[0]} computed'); print(f'no room for a tool: {sum(q["pieces"] for q in nt)} of {fastened}')
    for q in sorted(nt, key=lambda q: -q['pieces'])[:show]: print(f'  {q["pieces"]:5d} x {q["step"]} | {q["kind"]} {q["size"]} | {", ".join(list(q["socket"])[:3])}')
    for f in blocked: k = (f['step'], f['piece'].split('#')[0]); K[k] += 1; why.setdefault(k, f)
    for k, m in K.most_common(show): print(f'BLOCKED {m:5d} x {k[0]} | {k[1]} | nearest way {why[k]["way"]} | by {", ".join(why[k]["by"][:4])}')
    for (a, b, w), m in shares.most_common(show): print(f'NOT PROVEN, ALREADY OVERLAP {m:5d} x {a} | {b} {w}')
    for w, k in soft_.items(): print(f'NOT JUDGED {sum(k.values())} pieces, {len(k)} kinds: {w}: '+', '.join(f'{a} {b}' for a, b in sorted(k.items())))
    print(LIMITS); (HERE/'order_result.json').write_text(json.dumps(dict(engine=VERSION, verdicts=VERDICTS, limits=LIMITS, solids=stamp, checked=time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()), moves=moves, proven=n['clear'], proven_carried_out_of_the_room=n['room'], free_to_the_room=n['toroom'], ways_out=outs, blocked_moves=n['blocked'], not_judged_moves=dict(reasons), state=st, exchange=ex, steps=steps, not_checked=never, blocked=blocked, shares=[[a, b, m, w] for (a, b, w), m in shares.most_common()], not_judged=soft_, no_tool=nt, fastened=fastened, turn=dict(pairs=T[0], struck=[[a, b, m] for (a, b), m in T[1].most_common()]), missing=miss, twice=len(C.twice), unknown=C.unknown, unjoined=C.unjoined, pieces=pieces), separators=(',', ':')))
    old = not_from_here(stamp); X = [q for k, q in (ex or {}).items() if k not in ('blocked', 'no_tool')]; want = {q['id'] for q in O['exchange']}; lacking = [i for i in ('out-1', 'out-2', 'out-3', 'out-4', 'out-5', 'tool-1', 'tool-2') if i not in want]+[i for i in want if i not in (ex or {})]
    if old: print('SOLIDS NOT DRAWN FROM THE SOURCE BESIDE THIS CHECK:', ', '.join(old))
    if lacking: print('EXCHANGE NOT PLANNED OR NOT CHECKED:', ', '.join(lacking))
    return {'moves blocked': n['blocked'], 'moves free to the room only': n['toroom'], 'moves of pieces that share space at rest, without a fit that slides': n['shares'], 'moves by another way than written': n['other'], 'screws and nuts without room for a tool': sum(q['pieces'] for q in nt), 'steps held for an open question': len(held)+sum(1 for i, q in steps.items() if 'open_question' in q and i not in held),
        'steps not checked': len(never), 'pieces no step brings': len(C.missing), 'pieces brought twice': len(C.twice), 'names in the order that are not built': len(C.unknown), 'benches never joined': len(C.unjoined), 'steps after which other pieces stand backwards than forwards': int(not empty), 'pairs struck when the rotor turns': sum(T[1].values()),
        'steps of the exchange at sea not planned or not checked': len(lacking), 'steps of the exchange held for an open question': len(why_), 'moves of the exchange blocked': len((ex or {}).get('blocked', [])), 'moves of the exchange free to the room only': sum(q['free_to_the_room'] for q in X), 'moves of the exchange sharing space at rest': sum(q['shares'] for q in X), 'moves of the exchange by another way than written': sum(q['other_way_than_written'] for q in X), 'screws of the exchange without room for a tool': sum(q['pieces'] for q in (ex or {}).get('no_tool', [])),
        'modules whose solids are not drawn from the source here': len(old)}, n['soft']+sum(q['cannot_be_judged'] for q in X)
MAIN_BODIES = {**{f'blade{k}': f'sea-{11+2*k}' for k in (1, 2, 3)}, 'nac': 'sea-11', 'tower': 'sea-9', 'landing': 'sea-7b', 'tp': 'sea-6', 'pile': 'sea-1', 't1': 'tower-1', 't2': 'tower-2', 't3': 'tower-4', 't4': 'tower-6', 'hub': 'nac-12', **{f'pb{k}': 'hub-4' for k in (1, 2, 3)}, 'coolers': 'nac-10b',
    'gis': 'nac-7', 'ctrl': 'nac-7', 'air': 'nac-7', **{k: 'nac-6' for k in ('trafo', 'conv', 'skidp', 'skids')}, 'gen': 'nac-2', 'bed': 'nac-1', 'yring': 'bed-2', 'rotor': 'gen-4', 'stator': 'gen-2', 'spinner': 'hub-6', 'upper cover': 'nac-11', 'front side panel': 'nac-11a', 'lower cover': 'nac-3', 'main bearings and rear seal': 'gen-3'}
def bodies_told(O):
    """the main bodies of the machine, typed here by hand on purpose: a list taken out of order.json would lose what order.json loses. Each has one great step, at its place, and there is no other. -> what is wrong"""
    M = collections.Counter((q['body'], q['id']) for q in O.get('great', {}).get('steps', [])); want = set(MAIN_BODIES.items())
    return [f'{b}: no great step in {i}' for b, i in sorted(want-set(M))]+[f'{b}: a great step in {i} that the list of main bodies does not know' for b, i in sorted(set(M)-want)]+[f'{b}: {n} great steps in {i}' for (b, i), n in sorted(M.items()) if n > 1]+[f'{b}: a bench whose body is not in the list of main bodies' for b in O.get('benches', {}) if b != 'sea' and b not in MAIN_BODIES]
def great(O, A):
    """the great steps, put together from nothing: reads only order.json. Every body must be whole when it leaves its bench, every piece must come once, and each body is moved along its written way past all that stands"""
    G = O['great']; K = {k: A.pieces(k) for k in A.kinds}; pc = {}; bad = []; n = collections.Counter(); c = np.zeros(A.n, np.int64); out = []
    for i, q in G['pieces'].items():
        I = [np.empty(0, np.int64)]
        for k, t in q.items():
            J = K.get(k, np.empty(0, np.int64)); W = J if t == '*' else J[np.isin(A.num[J], numbers(t))]
            if not len(W) or (t != '*' and len(W) != len(numbers(t))): bad.append(f'{i}: {k} is not built so any more')
            I.append(W)
        pc[i] = np.concatenate(I); c[pc[i]] += 1
    M = {(q['id'], q['body']): q for q in G['steps']}; stands = {}; where = {}; seen = set()
    def build(b):
        here = np.zeros(A.n, bool)
        for s in [s for s in O['steps'] if s['bench'] == b]:
            own = [q for (i, w), q in M.items() if i == s['id'] and w not in O['benches']]
            for j in G['joins'].get(s['id'], []): B = build(j); go(M.get((s['id'], j)), s['id'], j, B, here); here[B] = True
            I = pc.get(s['id'], np.empty(0, np.int64))
            if own: scr = np.array([k in set(own[0].get('screws', [])) for k in A.kinds])[A.k[I]]; go(own[0], s['id'], own[0]['body'], I[~scr], here)
            here[I] = True
        return np.flatnonzero(here)
    def go(q, i, name, B, here):
        if q is None: bad.append(f'{i}: {name} has no great step'); return
        seen.add((i, name)); P = np.flatnonzero(here)
        if len(B) != q['pieces']: bad.append(f'{i}: {name} has {len(B)} pieces, the planner moved {q["pieces"]}')
        d = np.array(q['way'][0][:3], float); by, sh = crowd_at(A, B, P, d/np.linalg.norm(d), i) if len(P) and len(B) else ([], []); why = next((s.get('open') for s in O['steps'] if s['id'] == i), None); st = 'blocked' if by else 'shares' if sh else 'held' if why else 'proven'; n[st] += 1
        pairs = lambda X: [[a, b, m] for (a, b), m in collections.Counter((A.kinds[A.k[x]], A.kinds[A.k[y]]) for x, y in X).most_common(60)]
        out.append(dict(id=i, body=name, **({'rotor_turned': LOCKED[i]} if i in LOCKED else {}), pieces=int(len(B)), against=int(len(P)), state=st, **({'open_question': why} if why else {}), by=pairs(by), shares=pairs(sh))); say(f'{i:9s} {name:28s} {len(B):6d} pieces past {len(P):6d}: {st}'+('' if st == q['state'].replace('planned', 'proven') else f' (the planner said {q["state"]})'), pairs(by)[:5], '| shares' if sh else '', pairs(sh)[:5] if sh else ''); A.keep()
    all_ = build('sea'); bad += [f'{k}: never comes' for k in M if k not in seen]; real = ~np.array([k.startswith('turner.') for k in A.kinds])[A.k]; miss = int(((c == 0) & real).sum()); twice = int((c > 1).sum()); r = dict(engine=VERSION, checked=time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()), solids=solids(), steps=out, proven=n['proven'], shares=n['shares'], held=n['held'], blocked=n['blocked'], missing=miss, twice=twice, stale=bad, standing=int(len(all_)), whole=bool(len(all_) == real.sum()), pieces=A.n)
    f = HERE/'order_great.json'; f.write_text(json.dumps(r, separators=(',', ':'))); print(f'GREAT STEPS: {len(out)} bodies: proven {n["proven"]}, way free but held for an open question {n["held"]}, sharing space at rest (not proven) {n["shares"]}, blocked {n["blocked"]}; pieces no step brings {miss}, brought twice {twice}, out of date {len(bad)} {bad[:8]}; {len(all_)} of {A.n} pieces stand at the end. Not looked at here: how the pieces of each joint and inside each body move'); return int(bool(bodies_told(O) or n['blocked'] or n['shares'] or n['held'] or miss or twice or bad or len(all_) != real.sum()))
def room_for():
    """how many steps at a time: one processor and about 3 GB each"""
    try: free = next(int(l.split()[1]) for l in open('/proc/meminfo') if l.startswith('MemAvailable'))/1e6
    except Exception: free = 8
    return max(1, min(int(os.environ.get('FARM_CPUS') or os.cpu_count() or 1), int(free/3)))
def main():
    if (odd := [x for x in sys.argv[1:] if '=' not in x and x not in ('selftest', 'great', 'bodies')]): print('unknown word, nothing was checked:', *odd); return 2
    if 'bodies' in sys.argv: L = bodies_told(json.loads((HERE/'order.json').read_text())); print('\n'.join(L) or 'every main body has its great step, and there is no other'); return int(bool(L))      # reads only order.json, a second
    if all(x.startswith(('JOBS=', 'show=')) for x in sys.argv[1:]): o = dict(x.split('=', 1) for x in sys.argv[1:]); return final(int(o.get('JOBS', 0)) or room_for(), int(o.get('show', 40)))
    opt = dict(x.split('=', 1) for x in sys.argv[1:] if '=' in x); O = held_(json.loads((HERE/'order.json').read_text())); about = set(filter(None, opt.get('about', '').split(','))); pre = tuple(filter(None, opt.get('step', '').split(','))); show = int(opt.get('show', 40)); whole = not about and not pre; tag = '_'.join(sorted(about or pre)) or 'all'
    print(head())
    if 'great' in sys.argv: gate(None, list(O['great'].get('count', {}))); A = load(); A.know('great'); return great(O, A)
    names = {b: {r[0].split('.')[0] for q in O['steps'] if q['bench'] == b for r in q['runs'] if r[0] != '@unit'} for b in O['benches']}; sub = lambda b: names[b].union(*[sub(j['bench']) for q in O['steps'] if q['bench'] == b for j in q['joins']])
    ex = pre == ('=exchange',); benches = ['sea'] if ex else [b for b in O['benches'] if whole or any((about and any(r[0].split('.')[0] in about for r in q['runs'])) or (pre and wanted(q['id'], pre)) for q in O['steps'] if q['bench'] == b)]; mods = set().union(*[sub(b) for b in benches]) if benches else set()
    if not benches: print('no such step'); return 2
    A = load(None if whole else mods, tool_bodies()); A.know('check_'+tag); C = Check(A, O, opt.get('tools') != '0'); C.verdict = np.full(A.n, -1, np.int64); C.flag = np.zeros(A.n, bool); C.dirs = [np.array(q, float)*s for q in SHAFT_DIRS() for s in (1, -1)]; C.once(whole); say(f'{A.n-len(C.hand.ix) if C.hand else A.n} pieces on {len(benches)} benches, {A.known} answers known')
    inside = lambda q, mine: whole or bool(pre and wanted(q['id'], pre)) or bool(about and any(A.kinds[k].split('.')[0] in about for k in np.unique(A.k[mine]))) or bool(about and any(j['bench'] in benches or sub(j['bench']) & about for j in q['joins']))
    if ex: C.exchange()
    else: [C.bench(b, inside) for b in benches]
    T = turning(A, C, show) if whole and opt.get('turn') != '0' else None; n = C.n; moves = sum(n[k] for k in ('clear', 'toroom', 'shares', 'blocked', 'soft')); miss = [i for i in C.missing if whole or (about and A.kinds[A.k[i]].split('.')[0] in about)]
    say(f'{moves} moves: PROVEN {n["clear"]} ({n["legs"]} of them on two or more legs, {n["turns"]} tilted on the way, {n["other"]} by another way than written, {n["room"]} into the room and carried out by hand), FREE TO THE ROOM ONLY {n["toroom"]}, blocked {n["blocked"]}, NOT JUDGED {n["shares"]+n["soft"]} ({n["shares"]} of them share space already); {n["units"]} small bodies and {n["joins"]} benches moved as one. {A.stat[2]} positions computed, {A.stat[0]} looked up')
    say(f'forwards and backwards the same pieces stand at every step: {"yes" if C.empty else "NO"}; pieces no step brings: {len(miss)}; brought twice: {len(C.twice)}; names in the order without a piece: {len(C.unknown)}; benches never joined: {C.unjoined if whole else 0 or 0}')
    G = collections.OrderedDict()
    for f in C.faults: k = (f['step'], f['piece'].split('#')[0]); g = G.setdefault(k, [0, f, collections.Counter()]); g[0] += 1; g[2].update(b.split('#')[0] for b in f['by'])
    for (st, k), (c, f, by) in sorted(G.items(), key=lambda q: -q[1][0])[:show]: print(f'BLOCKED {c:5d} x {st} | {k} | nearest way {f["way"]} | in the way: '+', '.join(f'{b} ({m})' for b, m in by.most_common(5)))
    for (st, k), c in C.inroom.most_common(show): print(f'FREE TO THE ROOM ONLY {c:5d} x {st} | {k}')
    for w in C.ways_out[:show]: print(f'way out of the room, {w["step"]}: {w["pieces"]} pieces, first {w["first"]}, ball {w["ball"]} mm, {len(w["way"])} corners, ends at {w["way"][-1]}, open: {" ".join(w["open"]) or "nothing"}')
    for (a, b, w), c in C.shared.most_common(show//2): print(f'NOT PROVEN, ALREADY OVERLAP {c:5d} x {a} | {b} {w}')
    for w, K in C.soft.items(): print(f'NOT JUDGED {sum(K.values()):6d} pieces, {len(K)} kinds: {w}: '+', '.join(k for k, _ in K.most_common(show)))
    N = sorted(C.notool.items(), key=lambda q: -q[1]['pieces']); print(f'NO ROOM FOR A TOOL: {sum(q["pieces"] for _, q in N)} of {C.fastened} screws and nuts, {len(N)} kinds')
    for (st, k), q in N[:show]: print(f'  {q["pieces"]:5d} x {st} | {k} {q["size"]} | socket: {", ".join(x for x, _ in q["socket"].most_common(3))} | spanner: {", ".join(x for x, _ in q["spanner"].most_common(3))}')
    if T: print(f'THE ROTOR GOES RIGHT ROUND: {T[0]} pairs of profiles computed, struck {sum(T[1].values())} pairs of {len(T[1])} kinds'); [print(f'  {c} x {a} | {b}') for (a, b), c in T[1].most_common(show)]
    if miss: print('NO STEP BRINGS', sorted({A.kinds[A.k[i]] for i in miss})[:show])
    if len(C.twice): print('BROUGHT TWICE', sorted({A.name(i) for i in C.twice})[:show])
    if C.unknown: print('IN THE ORDER BUT NOT BUILT', C.unknown[:show])
    V = {}
    for k in A.kinds:
        if not k.startswith('tool.'):
            I = A.pieces(k); v = C.verdict[I]; w = {w: [int(x) for x in A.num[I[m]]] for w, m in (('shares', v == 1), ('blocked', v == 2), ('not_judged', v == 3), ('free_to_the_room', v == 4), ('no_tool', C.flag[I])) if m.any()}
            if w: V[k] = w
    f = CACHE/f'result_{tag}.json'; tmp = CACHE/f'{os.getpid()}.part'; tmp.write_text(json.dumps(dict(solids=solids() if '=' not in tag else None, whole=whole, about=sorted(about), counts={k: int(v) for k, v in n.items()}, moves=moves, ways_out=C.ways_out, free_to_the_room=[[a, b, c] for (a, b), c in C.inroom.most_common()], tolerances=dict(patch=PATCH, eps=EPS, rays=RAYS, bite=BITE), steps=C.res, blocked=C.faults, shares=[[a, b, c, w] for (a, b, w), c in C.shared.most_common()], not_judged={w: dict(K) for w, K in C.soft.items()}, no_tool=[dict(step=st, kind=k, **{**q, 'socket': dict(q['socket']), 'spanner': dict(q['spanner'])}) for (st, k), q in N], fastened=C.fastened, empty=bool(C.empty), turn=None if T is None else dict(pairs=T[0], struck=[[a, b, c] for (a, b), c in T[1].most_common()]), missing=sorted({A.name(i) for i in miss}), twice=[A.name(i) for i in C.twice], unknown=C.unknown, pieces=V), indent=0)); os.replace(tmp, f); say('written', f); print('A PART ONLY, no verdict on the machine: that is given by python crew/order_check.py without further words')
    return int(bool(n['blocked'] or n['toroom'] or n['shares'] or miss or len(C.twice) or C.unknown or not C.empty or (whole and C.unjoined) or (T and T[1])))
def SHAFT_DIRS(): f = OUT/'now/closed/frames.json'; return [np.array(json.loads(f.read_text())['nacelle_shaft'])[:3, 0]] if f.exists() else []
if __name__ == '__main__': sys.exit(bool(selftest()) if sys.argv[1:2] == ['selftest'] else main())
