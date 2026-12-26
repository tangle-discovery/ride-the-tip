"""AN IDEA ONLY, not carried out: decided on 24 December to keep the published slot, 447 deep, and the drawn yoke. Slots of 300 with a yoke of 70 would save about 60 t by these hand sums; field, stiffness of the stator ring, heat with the drawn fans and short circuit were not calculated.
Where the generator can lose mass: stator slot depth and yoke against loss and heat. Hand sums on the numbers of analysis/generator (machine.py, thermal.py, its hand formula); flux density kept as computed for the drawn slot.
Not in it: stiffness of the stator ring against the pull of the magnets, power factor (a shallower slot leaks less). The slot's outer end stays, its bottom and the yoke move out.
python crew/checks/generator_mass.py"""
import json, math, pathlib
A = pathlib.Path(__file__).resolve().parents[2]/'analysis/generator'; pi = math.pi
L = json.loads((A/'results_machine.json').read_text())['data']['losses']; Pcu0, Pfe0 = L['copper'], L['iron']+L['stray']
so, st, LEN, NS, arc = 5.0598, 5.0687, 2.1695, 240, .652/1.5; M = dict(lam=151.8, cu=61.6, ins=8.1)            # t, measured on the drawn solids
def geom(h, y):
    si = so-h; yi = si-y; a = pi*(so**2-si**2); return si, yi, a*arc, a*(1-arc)+pi*(st**2-so**2)*.85, pi*(si**2-yi**2)
g0 = geom(.4466, .0931); fe0 = g0[3]+g0[4]
def heat(h, y, film=50.):
    si, yi, cu, te, yo = geom(h, y); pc = Pcu0*g0[2]/cu; w0 = 1.64**2; by = .87*.0931/y; pf0 = w0*g0[3]+.87**2*g0[4]; pt, py = Pfe0*w0*te/pf0, Pfe0*by**2*yo/pf0; pf = pt+py
    S = 2*pi*(st+yi)*LEN*.93; w = cu/NS/h; tw = te/NS/h; H = so-yi; per = (pc+pf)/NS/LEN/H; T = 40+(pc+pf)/S/film+per*(H/2)**2/2/28/tw+pc/(cu*LEN)*((w/2)**2/2/.8+w/2*2e-3/.2)
    return pc, pf, T, by
print('slot, yoke mm: laminations + copper + insulation t, saved t | copper, iron loss kW | current density | yoke T | hottest copper at 50 and 120 W/m2K')
for h, y in ((.4466, .0931), (.4466, .070), (.4466, .060), (.377, .0931), (.377, .070), (.330, .070), (.300, .070), (.250, .070)):
    si, yi, cu, te, yo = geom(h, y); m = M['lam']*(te+yo)/fe0, M['cu']*cu/g0[2], M['ins']*(.5+.5*h/.4466); pc, pf, T, by = heat(h, y)
    print(f'{h*1e3:.0f}, {y*1e3:.0f}: {m[0]:.0f} + {m[1]:.0f} + {m[2]:.0f}, saved {sum(M.values())-sum(m):.0f} | {pc/1e3:.0f}, {pf/1e3:.0f} | {.866*g0[2]/cu:.2f} | {by:.2f} | {T:.0f}, {heat(h, y, 120.)[2]:.0f} C')
