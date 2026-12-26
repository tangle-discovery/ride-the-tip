#!/usr/bin/env python3
"""Our stator has open slots closed by magnetic wedges; the published one has tooth tips with a 20 mm mouth, too narrow for our coils. Does the machine
stay the same? Field, torque, power factor and torque ripple at the same current, for wedges of different iron content."""
from magnetics import *; from power_factor import dq, pf
def look(wedge, ni, sg, h=1.):
    m = Machine(h=h, wedge=wedge); m.solve(); B1 = m.harmonic()[0]; d, lam = m.dqangle(); m.solve(ni, d + sg * np.pi / 2); T = abs(m.torque()); L = dq(m.linkage(), d); out = dict(B1=B1, linkage=lam, torque=T, pf=pf(L, 1j * sg))
    return dict(out, ne=m.mesh.ne)
def cogging(wedge, h=1.5):
    """peak to peak torque without current over one of its 1200 periods a turn, coarse mesh"""
    t = []
    for r in np.linspace(0, TAU / 6, 5)[:-1]: q = Machine(rot=r, h=h, wedge=wedge, order=2); q.solve(); t.append(q.torque())
    return float(np.ptp(t))
if __name__ == '__main__':                                                 # 'claims' as argument: write the claims again from the stored fields
    R_ = Results('generator', 'wedges.py'); f_ = AN / 'generator/results_wedges.json'
    if 'claims' in sys.argv[1:]: d = json.loads(f_.read_text())['data']; out, cog = d['out'], d['cogging']
    else:
        d0 = json.loads((AN / 'generator/results_magnetics.json').read_text())['data']; ni, sg = d0['NI'], d0['sign']; out = {}
        for nm, w in dict(published=None, plain=1., mu3=3., mu6=6.).items(): out[nm] = look(w, ni, sg); print(nm, {k: round(v / (1e6 if v > 1e5 else 1), 3) for k, v in out[nm].items()}, flush=True)
        cog = {nm: cogging(w) for nm, w in dict(published=None, plain=1., mu3=3.).items()}
    p, w = out['published'], out['mu3']; pc = lambda k, q=w: 100 * (q[k] / p[k] - 1); more = p['torque'] / w['torque'] - 1
    R_.computed('wedge_field', 'Air-gap field with our open slots and magnetic wedges, fundamental', w['B1'], 'T', f"{pc('B1'):.1f} % against the published tooth tips; {pc('B1', out['plain']):.1f} % with plain glass wedges. Wedge permeability 3 assumed; a maker's sheet would settle it")
    R_.computed('wedge_torque', 'Torque at the same current with these wedges', w['torque'], 'N m', f"{pc('torque'):.1f} % against the published tooth tips; {pc('torque', out['mu6']):.1f} % at permeability 6, {pc('torque', out['plain']):.1f} % with plain glass wedges. By proportion: {100*more:.0f} % more current and {100*((1+more)**2-1):.0f} % more copper heat for the same torque. One code")
    R_.computed('wedge_cogging', 'Cogging torque with these wedges, peak to peak', cog['mu3'], 'N m', f"{cog['published']/1e6:.2f} MN m with the published tooth tips, {cog['plain']/1e6:.2f} with plain glass wedges. Coarse mesh, four rotor positions in one period: good for the order, not for the digits")
    R_.data.update(out=out, cogging=cog); R_.save()
