"""The shared layout: every main dimension, axis, joint face, bolt circle and port between subsystems. Millimetres, degrees.
Read LAYOUT.md for who owns what. Numbers come from cad/params.py (published, computed or assumed there); zones and ports below are our design: assumed."""
import sys, math, pathlib
HERE = pathlib.Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent/'cad'), str(HERE)]      # cad first: its hub.py and blade.py are what `import hub` gives; build.py loads the crew's by path
from params import make
import os
from params import BASE
P = make(**{k: type(BASE[k][0])(float(v)) for k, v in (x.split('=') for x in os.environ.get('MACHINE', '').split())})      # ./make.sh hub_height=130000 sets MACHINE, always with a CREW_DIR of its own
P.hoist_column = (6290, 3950, 200)      # the cover's hoist columns: x, |y|, side of the square tube (assumed). cover.py draws them, deck.py cuts the floor round them
P.station_bolts = [(x, y) for x, ys in ((-4210, (-2854, -2762)), (-3790, (-3893.1, -3801.1, -2854, -2762)), (-4164, (-3106.5, -3847.1))) for y in ys], [(-4256, -3106.5), (-4256, -3847.1)]      # floor bolts of the grease station (bearing.py): through the grating only; through grating, support bar and front beam. deck.py and yaw.py drill for them
# ---- the head, one table for hub.py, bearing.py and (its own table BED) yaw.py. CREW_BED=new switches all three together, always with a CREW_DIR of its own. What analysis/CHANGES.md, table 2, has RELEASED:
# hub studs and dowels, faces of the hub, bore, outside and taper of the shaft, places and rings of the bearings. PROVISIONAL: casting (walls of the hub). OPEN, stand-ins only so that the set can be drawn: flange, disc_studs, jack, disc, cone, studs. So the set is not drawn into the machine until those are settled: the end of the new shaft lies where today's stator disc is. Radii and distances from the hub centre, mm.
# c1, w1, c2, w2: middle and width of the bearings. rollers: diameter, length in front, length at the rear, how many a row, angle. nose: outside, bore, front end. shaft: bore, outside. flange: radius of the hub flange. taper: length and height of the quarter ellipse behind it
# casting: ball outside, hollow and how far forward it is moved, flat inner face in front, opening in the nose, back wall, rounding between ball and boss, ring inside round every blade bore: depth, width. hub_studs: number, thread, circle, depth; dowel, disc_studs: number, circle; the first at 0; disc_dowels: number, thickness, angle of the first, on the same circle (agreed with the owner of the generator, strength not calculated yet); jack: circle of the jacking screws. disc: the stator disc, from, to, its bore, fitted bolts (number, thread, circle). cone: the nose behind the bearings, words of analysis/strength/nose_shape.py cone(). ring: flange of the bedplate there; sleeve: under every nut. studs, stud, stud_in: joint to the bedplate (circle, number, turned by), thread, depth in the nose
HEAD_NEW = dict(c1=4350., w1=720., c2=6220., w2=971., rollers=(260., 600., 300., 29, 10.), nose=(1235., 1000., 3895.), shaft=(1665., 1945.), flange=2500., taper=(1600., 350.), hub_studs=(72, 72, 1780., 160.), dowel=1900., disc_studs=(96, 2400.), disc_stud=56, disc_dowels=(8, 40., 1.875), disc_bore=2310., jack=2400.,
    casting=dict(R=4400., hollow=4280., ecc=20., flat=3900., front=500., back=250., fillet=220., collar=600., cw=300.),
    disc=(7016., 7096., 1500., (72, 56, 1576.)), cone=dict(face=7900., front=((6795., 1235., 619.), (7200., 1351.1, 1158.)), inner=7300., bore=(5450., 5900., 850.), bigi=800., ri=1310., re=1990., no=1900., tn=190., seat=(7096., 7190., 1650., 150., 60.)), ring=220., sleeve=250., studs=((1420., 60, 0.), (1865., 60, 0.)), stud=64, stud_in=110.)
P.head = HEAD_NEW if os.environ.get('CREW_BED') == 'new' else None
from assembly import nodes, world_loc
from drivetrain import stations
import lib
S = stations(P)                 # distances along the shaft from the hub centre, frame rotor / stator / nacelle_shaft
# coats and stuffs the picture-maker knows besides those of cad/lib.py: density, colour, metallic, roughness
lib.MATERIALS.update({
 'coil_tape_mica': (1900, (.42, .10, .04), .2, .45), 'rock': (2650, (.30, .29, .27), 0, .9), 'aluminium_cast': (2700, (.62, .63, .64), .9, .5), 'screen': (2000, (.02, .05, .06), 0, .2), 'gfk_radome': (1700, (.88, .89, .88), 0, .4), 'glycol_filled': (1100, (.05, .22, .12), 0, .4),
 'stainless': (7900, (.70, .70, .69), 1, .25), 'galvanised': (7850, (.52, .54, .55), .9, .5), 'zinc_flake': (7850, (.55, .56, .56), .9, .42), 'bronze': (8800, (.60, .42, .20), 1, .3),
 'paint_red': (7850, (.55, .03, .02), 0, .4), 'paint_blue': (7850, (.03, .12, .32), 0, .4), 'paint_green': (7850, (.05, .22, .12), 0, .4), 'paint_dark': (7850, (.05, .06, .07), 0, .45), 'paint_white': (7850, (.75, .76, .75), 0, .38),
 'cable_black': (1500, (.015, .015, .016), 0, .45), 'cable_grey': (1500, (.25, .26, .27), 0, .5), 'cable_blue': (1500, (.02, .08, .35), 0, .5), 'cable_yellow_green': (1500, (.35, .55, .03), 0, .5), 'cable_yellow': (1500, (.75, .55, .03), 0, .5), 'plastic_white': (1400, (.8, .8, .78), 0, .45), 'primer_grey': (1400, (.42, .43, .42), 0, .7), 'hose_braid': (3000, (.45, .45, .44), .9, .45), 'hose_black': (1300, (.02, .02, .02), 0, .55),
 'plastic_grey': (1200, (.35, .37, .38), 0, .5), 'plastic_black': (1200, (.03, .03, .03), 0, .45), 'plastic_red': (1200, (.6, .03, .02), 0, .4), 'label': (1200, (.85, .85, .82), 0, .5), 'label_yellow': (1200, (.85, .6, .02), 0, .5),
 'glass': (2500, (.8, .85, .85), 0, .03), 'led': (1200, (1, .93, .8), 0, .3), 'led_green': (1200, (.05, 1, .2), 0, .3), 'led_red': (1200, (1, .05, .02), 0, .3), 'porcelain': (2400, (.28, .10, .05), 0, .2), 'silicone': (1200, (.35, .37, .40), 0, .45),
 'rope': (900, (.65, .55, .35), 0, .9), 'webbing': (900, (.75, .3, .02), 0, .9), 'grease': (900, (.45, .28, .06), 0, .25), 'insulation': (200, (.60, .60, .58), .6, .5), 'oak': (700, (.35, .2, .1), 0, .7), 'zinc_anode': (2700, (.5, .5, .48), .6, .7)})
# ---- frames (origin, axes): see cad/assembly.py. world: sea level, tower axis, x downwind, z up. nacelle and tower_top: yaw axis at z = 144386.
#      nacelle_shaft = stator = rotor: hub centre, x downwind along the shaft (tilted 6 deg), y to port seen from behind the rotor looking upwind reversed (same y as nacelle), z up.
#      blade_axis_i / pitch_i / blade_i: blade root centre, z to the tip; z = 0 is the joint face between pitch ring and blade
FLOOR = 1330                    # top of the nacelle's main floor, frame nacelle
MEZZ = 5460                     # top of the upper decks at both sides (new, deck builder); their beams fill 5200..5460
ROOF = 9900                     # lowest the roof ribs may hang near the middle
HATCH = (4200, 5600, -900, 900) # crane hatch in the floor, stays free up to the hook
RAIL_Z = 8520                   # under side of the crane beam, on y = 0, x -3400..5150
# zones: (x0, x1, y0, y1, z0, z1) in frame nacelle. A zone belongs to one builder; walkways stay free
ZONES = {
 'transformer':  ('electrical', (-1450, 2650, -6250, -4050, FLOOR, 5180)),
 'converters':   ('electrical', (-2450, 3000, 4400, 6250, FLOOR, 4300)),
 'switchgear':   ('electrical', (-3200, 3000, -6300, -4150, MEZZ, 8200)),       # 66 kV gas-insulated bays and the auxiliary transformer, starboard upper deck
 'control':      ('electrical', (-3200, 1400, 4150, 6300, MEZZ, 7800)),         # controller, UPS batteries, auxiliary distribution, port upper deck
 'main_trays':   ('electrical', (-4200, 6000, -4450, 4450, 4300, 4750)),        # cable trays under the upper decks: only y -4450..-3950 and 3950..4450, and one bridge across at x 3050..3450
 'pump_skids':   ('cooling', (3000, 4400, 4450, 5650, FLOOR, 4250)),            # and its mirror image at -y
 'pipe_racks':   ('cooling', (-4200, 6000, 5650, 6350, 4350, 5180)),            # and its mirror image at -y
 'air_handling': ('cooling', (1600, 4400, 4150, 6300, MEZZ, 8600)),             # dehumidifier, filters, fans, ducts; port upper deck
 'fire_bottles': ('cooling', (4650, 6050, -5700, -3700, FLOOR, 3600)),
 'coolers':      ('cooling', (4900, 5700, -6100, 6100, 8600, 12700)),
 'hydraulics':   ('yaw', (-4250, -2900, 2650, 3900, FLOOR, 3000)),              # power unit for rotor brake, rotor lock and yaw brakes
 'yaw_lube':     ('yaw', (-4250, -3200, -3900, -2700, FLOOR, 2700)),            # grease pumps for the yaw ring; half of it, x -4250..-3750, is the bearing builder's main bearing grease station
 'workshop':     ('deck', (4650, 6050, 3700, 5700, FLOOR, 3600)),               # tool board, bench, lashed spares, first aid, evacuation kit
 'crane':        ('deck', (-3600, 5300, -900, 900, 6400, 9500)),
 'stairs':       ('deck', (3450, 4150, -4300, 4300, FLOOR, MEZZ)),              # one steep stair each side at |y| 3500..4100 up to the upper decks
 'bedplate_in':  ('yaw', (-3000, 1200, -900, 900, 330, 5200)),                  # inside the bedplate: ladder to the nose, lamps, cable guides
}
# ---- ports: where one builder's part ends and the next one's begins. (frame, point, what, bore or bolts)
PORTS = {
 # generator to converter: three phases times two systems, six cables of 90 mm
 'gen_terminal':     ('nacelle', (-5150, 4100, 4000), 'stator builder ends at the terminal box; electrical starts with glands on its rear face, cables run at y 3977..4400, z 3900..4300', '6 x D90'),
 'lv_bus_to_trafo':  ('nacelle', (3250, 0, 4500), 'electrical: tray bridge across, 3 x 3 cables D70', ''),
 'export_cable':     ('tower_top', (0, 0, -2300), 'electrical hangs three 66 kV cables D110 on r = 250 from the bedplate down to z -2300; the tower builder takes them from there (twist loop), same radius', '3 x D110'),
 'aux_cables':       ('tower_top', (420, 0, -2300), 'electrical: four cables D45 on r = 420 at 0, 20, 40, 60 deg down to z -2300, tower builder goes on', '4 x D45'),
 'hub_slipring':     ('nacelle_shaft', (4070, 0, 0), 'bearing builder: slip ring, front face at s = 4070; hub builder starts with six plugs D60 on r = 420 at s = 4060', '6 x D60'),
 'hub_hydraulic':    None,
 'nose_bore':        ('nacelle_shaft', (6990, 0, 0), 'bearing builder fills r < 935 up to s = 6990 (grease lines, sensor cables, walkway ladder); yaw builder goes on inside the bedplate', ''),
 'grease_main':      ('nacelle_shaft', (6990, -700, -350), '8 tubes D12 side by side, 20 mm apart along y, between the grease station (nacelle -4000, -3300, 2000) and the bearings: bearing builder does all of it, through the starboard bedplate door', '8 x D12'),
 'stator_water_in':  ('stator', (6960, 1900, -3300), 'pipe D114 with flange, stub 150 mm rearwards: stator builder ends in a flange at s = 7110, cooling starts there', 'DN100'),
 'stator_water_out': ('stator', (6960, 1900, 3300), 'the same, warm side', 'DN100'),
 'stator_water_in_s': ('stator', (6960, -1900, -3300), 'mirror at starboard', 'DN100'), 'stator_water_out_s': ('stator', (6960, -1900, 3300), 'mirror', 'DN100'),
 'brake_pressure':   ('stator', (6990, 3600, -3400), 'yaw builder\'s hydraulic unit sends 4 lines D16; stator builder takes them from here to the calipers', '4 x D16'),
 'converter_water':  ('nacelle', (3000, 5200, 4400), 'two pipes D89, 200 mm apart in y (cold at 5100, warm at 5300); electrical has the manifold above the cabinets up to x = 3000, cooling from there', '2 x DN80'),
 'trafo_water':      ('nacelle', (2650, -4400, 2000), 'two pipes D76, z 2000 cold and 2300 warm, flanges on the electrical side at x = 2650', '2 x DN65'),
 'lightning_blade':  ('blade_axis', (0, 2350, 60), 'blade builder ends its lightning cable D22 in a lug here; hub builder goes on with the sliding contact to the hub', 'M16'),
 'lightning_down':   ('nacelle', (0, -3000, 60), 'yaw builder: carbon brushes over the yaw joint; from tower z -60 on the tower builder', ''),
 'cover_mounts':     ('nacelle', None, 'the cover rests on 16 rubber mounts at x -3000, -1000, 1000, 3000 (upper edge of frame z 1270, |y| as cover_half gives) and 4 at x 5900: cover builder', ''),
 'cover_joint':      ('nacelle', None, 'upper and lower cover meet at z about 4500..4950 (see cad/nacelle.py cover); joint flange 90 wide inside, M16 every 200 mm: cover builder', ''),
 'crane_posts':      ('nacelle', None, 'crane beam hangs from two portals at x -2900 and 3300: posts 200 x 200 at y +-3750, from the frame (z 1270) to z 9400: deck builder', ''),
 'tower_foot':       ('world', (0, 0, 15000), 'transition builder ends at z = 15000 (flange face), tower builder starts; 200 M72 on the circle of tower_bolt_0: tower builder', ''),
 'tower_top_flange': ('tower_top', (0, 0, 0), 'yaw builder owns everything from the tower\'s top flange face up, and its 144 M48; tower builder everything below z = 0 (tower_top)', '144 M48'),
 'export_foot':      ('world', (0, 0, 15000), 'the three cables pass the flange plane at r = 1400, at 170, 180, 190 deg: transition builder hangs them on from there', '3 x D110'),
 'berth':            ('world', (6480, 0, 0), 'boat landing: two fender tubes D450 at y +-1000, outer face at x = 6480; the vessel\'s bow fender touches there, vessel pointing to -x', ''),
}
# ---- lettering: one typeface that comes with the repository, so that every computer draws the same letters (DejaVu Sans Bold, licence beside it)
FONT = str(HERE/'font/DejaVuSans-Bold.ttf')
import build123d as _b
if not hasattr(_b.Text, 'plain_init'):
    _b.Text.plain_init = _b.Text.__init__
    def _init(self, *a, **q):
        if len(a) < 4 and not q.get('font_path'): q['font_path'] = FONT          # Text(txt, font_size, font, font_path, ...)
        _b.Text.plain_init(self, *a, **q)
    _b.Text.__init__ = _init
