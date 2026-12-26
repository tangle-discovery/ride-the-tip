"""Shared pieces: a Part record, simple solids about the shaft (X) or vertical (Z) axis, materials."""
from __future__ import annotations
import math
from dataclasses import dataclass, field
from typing import Any, Callable
from build123d import *
from build123d.topology import Shape
import pathlib
from OCP.BinTools import BinTools
from OCP.TopoDS import TopoDS_Shape
from OCP.TopAbs import TopAbs_ShapeEnum
CACHE = pathlib.Path(__file__).resolve().parent/'.cache'

# the modelling kernel would take every core of the box: hold it to a few threads (CAD_THREADS=n to change)
import os
os.environ.setdefault('OMP_NUM_THREADS', '2')
from OCP.OSD import OSD_ThreadPool
_n = int(os.environ.get('CAD_THREADS', 2)); os.sched_setaffinity(0, sorted(os.sched_getaffinity(0))[-_n:]) if os.environ.get('CAD_PIN') else None
OSD_ThreadPool.DefaultPool_s(_n)

# name: density kg/m3, base colour (linear-ish sRGB), metallic, roughness
MATERIALS = {
 'gelcoat_white': (1940,(.86,.87,.86),0,.32), 'glass_laminate': (1940,(.62,.68,.52),0,.55), 'carbon': (1220,(.045,.047,.05),.1,.42),
 'foam': (130,(.80,.72,.45),0,.9), 'web_sandwich': (1940,(.70,.72,.60),0,.6), 'adhesive': (1100,(.45,.55,.42),0,.6),
 'cast_iron': (7200,(.36,.37,.38),.85,.62), 'cast_iron_painted': (7200,(.70,.72,.72),.1,.5), 'steel_ground': (7850,(.74,.75,.76),1,.18), 'steel_machined': (7850,(.60,.61,.62),1,.34),
 'steel_bolt': (7850,(.42,.42,.41),1,.45), 'steel_painted': (7850,(.82,.83,.82),.05,.45), 'steel_yellow': (7850,(.90,.62,.06),.05,.5), 'steel_bare': (7850,(.34,.27,.23),.7,.75),
 'bearing_steel': (7850,(.80,.80,.80),1,.12), 'brass': (8400,(.72,.55,.26),1,.35), 'magnet': (7450,(.55,.56,.58),1,.28), 'lamination': (7700,(.30,.31,.34),.9,.5),
 'copper_insulated': (8900,(.42,.10,.04),.2,.45), 'copper': (8900,(.78,.42,.26),1,.3), 'grp_cover': (1700,(.88,.89,.88),0,.4), 'rubber': (1200,(.04,.04,.04),0,.8),
 'aluminium': (2700,(.78,.79,.80),1,.35), 'cabinet': (7850,(.62,.66,.67),.1,.5), 'winding_epoxy': (2300,(.45,.12,.09),0,.4), 'grating': (7850,(.45,.46,.46),.9,.6),
}

@dataclass
class Part:
    name: str
    material: str
    node: str                       # frame it is drawn in
    shape: Any = None               # build123d Shape, or a function returning one, millimetres in the node's frame
    at: list = field(default_factory=lambda: [Location()])
    holes: list = field(default_factory=list)   # [(cutter solid, [Location,...])]: cut for STEP and mass, left out of the light page mesh
    mesh: Callable | None = None    # optional light mesh for the page: () -> (V, F, N, UV) in mm
    step: bool = True
    tol: float = 8.                 # page tessellation tolerance, mm
    fill: float = 1.                # solid fraction (honeycomb, coil copper factor, ribs drawn as a slab)
    each_node: bool = False         # every instance becomes its own named node (moving parts)
    what: str = ''; process: str = ''; located_by: str = ''; held_by: str = ''; access: str = ''; kind: str = 'assumed'
    group: str = ''; ref_mass: str = ''
    print3d: bool = False
    _solid: Any = None; _full: Any = None
    key: str = ''                   # set by the assembler; solids are kept in cad/.cache until the source or a parameter changes
    def _get(self, tag, make):
        f = CACHE/f'{self.name}.{tag}.{self.key}.bin' if self.key else None
        if f and f.exists():
            s = TopoDS_Shape(); BinTools.Read_s(s, str(f)); return Compound(s) if s.ShapeType() == TopAbs_ShapeEnum.TopAbs_COMPOUND else Solid(s)
        s = make()
        if isinstance(s, (list, tuple)): s = Compound(children=list(s))
        if len(s.solids()) == 1: s = s.solids()[0]
        if f:
            CACHE.mkdir(exist_ok=True); [q.unlink(missing_ok=True) for q in CACHE.glob(f'{self.name}.{tag}.*')] if self.key.startswith('base') else None
            BinTools.Write_s(s.wrapped, str(f)+f'.{os.getpid()}'); os.replace(str(f)+f'.{os.getpid()}', f)
        return s
    def solid(self):
        if self._solid is None: self._solid = self._get('plain', lambda: self.shape() if callable(self.shape) and not isinstance(self.shape, Shape) else self.shape)
        return self._solid
    def full(self):
        """the part with its bolt holes"""
        if self._full is None:
            def cut():
                s = self.solid()
                for cutter, locs in self.holes: s = s - [cutter.moved(l) for l in locs]
                return s
            self._full = self._get('full', cut) if self.holes else self.solid()
        return self._full
    @property
    def qty(self): return len(self.at)
    def mass(self): return self.full().volume*1e-9*MATERIALS[self.material][0]*self.fill

@dataclass
class Node:
    name: str; parent: str | None; loc: Location; what: str = ''

def rev(pts, axis='X', angle=360):
    """revolve a closed (axial, radius) polygon"""
    if axis == 'X': f = make_face(Polyline(*[(a, r, 0) for a, r in pts], close=True)); return revolve(f, Axis.X, angle)
    f = make_face(Polyline(*[(r, 0, a) for a, r in pts], close=True)); return revolve(f, Axis.Z, angle)
def tube(a0, a1, ri, ro, axis='X'): return rev([(a0, ri), (a1, ri), (a1, ro), (a0, ro)], axis)
def cyl(a0, a1, r, axis='X'):
    c = Cylinder(r, a1-a0, align=(Align.CENTER, Align.CENTER, Align.MIN))
    return c.moved(Location((a0, 0, 0), (0, 90, 0))) if axis == 'X' else c.moved(Location((0, 0, a0)))
def box(x0, x1, y0, y1, z0, z1): return Pos((x0+x1)/2, (y0+y1)/2, (z0+z1)/2)*Box(x1-x0, y1-y0, z1-z0)
def around(n, r, axis='X', s=0, phase=0., tangential=False):
    """n locations on a circle: local Z (or X) stays along the axis, local radial direction is +Y for X-axis circles and +X for Z-axis ones"""
    out = []
    for i in range(n):
        a = phase+360*i/n
        out.append(Location((s, 0, 0), (a, 0, 0))*Location((0, r, 0)) if axis == 'X' else Location((0, 0, s), (0, 0, a))*Location((r, 0, 0)))
    return out
def bolt(d, l0, l1, head=0., nut0=False, nut1=False, axis='X'):
    """stud from l0 to l1 with hexagons (0.8 d high) outside the grip when asked; plain shank, threads are not modelled"""
    e0, e1 = l0-(d*1.1 if nut0 else 0), l1+(d*1.1 if nut1 else 0)
    s = Cylinder(d/2, e1-e0, align=(Align.CENTER, Align.CENTER, Align.MIN)).moved(Location((0, 0, e0)))
    hexa = lambda z: extrude(RegularPolygon(d*.92, 6), d*.8).moved(Location((0, 0, z)))
    if nut0: s = s + hexa(l0-d*.8)
    if nut1: s = s + hexa(l1)
    return s.moved(Location((0, 0, 0), (0, 90, 0))) if axis == 'X' else s
def drill(d, l0, l1, axis='X'): return cyl(l0, l1, d/2, axis)
