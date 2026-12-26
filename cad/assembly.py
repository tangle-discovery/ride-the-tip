"""Puts the parts on their frames."""
import math, hashlib, pathlib
from build123d import Location
from lib import Node, Part
HERE = pathlib.Path(__file__).resolve().parent
import blade, hub, drivetrain, nacelle, support, fittings

def nodes(P):
    sh = nacelle.shaft_loc(P); N = [Node('world', None, Location(), 'mean sea level on the tower axis; x downwind, z up'),
        Node('tower_top', 'world', Location((0, 0, P.tt_z)), 'top flange of the tower: bend or move the tower here'),
        Node('nacelle', 'tower_top', Location(), 'yaw: rotate about local z'),
        Node('nacelle_shaft', 'nacelle', sh, 'fixed shaft axis, origin at the hub centre, local x downwind along the tilted shaft'),
        Node('stator', 'nacelle_shaft', Location(), 'generator stator, fixed'), Node('rotor', 'nacelle_shaft', Location(), 'everything that spins: rotation.x = +azimuth (clockwise seen from upwind)'),
        Node('cage_1', 'nacelle_shaft', Location(), 'CARB roller set: spins at 0.53 of rotor speed'), Node('cage_2', 'nacelle_shaft', Location(), 'spherical roller set: spins at 0.53 of rotor speed')]
    for i in range(3):
        N += [Node(f'blade_axis_{i+1}', 'rotor', Location((0, 0, 0), (120*i, 0, 0))*Location((0, 0, 0), (0, -P.cone, 0))*Location((0, 0, P.hub_r)), f'blade {i+1} root centre on the hub, z towards the tip'),
              Node(f'pitch_{i+1}', f'blade_axis_{i+1}', Location(), 'pitch: rotation.z = -pitch (positive pitch feathers, leading edge into the wind)'), Node(f'blade_{i+1}', f'pitch_{i+1}', Location(), f'blade {i+1}')]
    return {n.name: n for n in N}

def all_parts(P):
    N = nodes(P); bp, b = blade.parts(P, N); ps = bp
    root = ('stud_', 'sleeve_', 'insert_', 'preload', 'pb_', 'root_', 'hub_wall', 'ring_h')      # these only touch the blade and the hub
    drive = ('shaft_', 'drum_', 'brake_', 'rim_flange', 'rotor_disc', 'stator_disc', 'nose_', 'r_', 'gen_', 'torque')            # and these never touch the blade
    def h(*f):
        far = f[0] in ('drivetrain.py', 'nacelle.py', 'support.py', 'fittings.py')
        v = sorted((k, v) for k, v in vars(P).items() if isinstance(v, (int, float, list)) and k != 'ring_fit' and not k.startswith('lam_') and not (far and k.startswith(root)) and not (f[0] == 'blade.py' and k.startswith(drive)))
        return hashlib.sha1(b''.join((HERE/q).read_bytes() for q in f)+repr(v).encode()+(repr(sorted(drivetrain.stations(P).items())).encode() if f[0] in ('nacelle.py', 'fittings.py') else b'')).hexdigest()[:10]
    tag = 'alt' if P.overrides else 'base'; common = ('lib.py',)
    for p in ps: p.key = tag+h('blade.py', *common)
    for m in (hub, drivetrain, nacelle, support, fittings):
        q = m.parts(P, N); key = tag+h(m.__name__+'.py', *(['blade.py'] if m is nacelle else ['nacelle.py'] if m is fittings else []), *common)
        for p in q: p.key = key
        ps = ps+q
    names = [p.name for p in ps]; assert len(set(names)) == len(names), 'duplicate names'
    return N, ps, b
def frames(p):
    """actual node names a part is placed on, with a name for each copy"""
    return [(f'{p.node}_{i}', f'b{i}_{p.name}') for i in (1, 2, 3)] if p.node in ('blade', 'pitch', 'blade_axis') else [(p.node, p.name)]
def world_loc(N, name):
    l = Location(); n = N[name]
    while n: l = n.loc*l; n = N.get(n.parent)
    return l
