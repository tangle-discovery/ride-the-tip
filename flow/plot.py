"""The comparison with the measurement and with other calculations, from the stored results: python flow/plot.py -> flow/validation.png, flow/section_pressure.png, flow/our_blade.png"""
import csv, json, math, os, sys, pathlib, numpy as np
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
HERE = pathlib.Path(__file__).resolve().parent; RES = pathlib.Path(os.environ.get('FLOW_RESULTS', HERE/'results')); OUT = pathlib.Path(os.environ.get('FLOW_PICTURES', HERE)); LV = ('coarse', 'fine', 'extra'); BLUE = dict(zip(LV, ('#84b9f3', '#338ced', '#0f4a96'))); OURS = dict(quick='#84b9f3', coarse='#338ced', fine='#0f4a96'); INK, INK2, GRID, ORANGE, AQUA = '#191919', '#666666', '#e6e6e6', '#f47230', '#00b894'
plt.rcParams.update({'font.family': 'sans-serif', 'font.size': 9, 'axes.edgecolor': '#bbbbbb', 'axes.labelcolor': INK2, 'xtick.color': INK2, 'ytick.color': INK2, 'axes.spines.top': False, 'axes.spines.right': False, 'axes.grid': True, 'grid.color': GRID, 'grid.linewidth': .7, 'axes.axisbelow': True, 'axes.titlelocation': 'left', 'axes.titlesize': 9.5, 'axes.titlecolor': INK})
R = lambda n: json.load(open(RES/f'{n}.json')) if (RES/f'{n}.json').exists() else None; OLD = lambda n: json.load(open(HERE/f'results/unsettled/{n}.json')) if (HERE/f'results/unsettled/{n}.json').exists() else None      # OLD: stopped before they had settled, drawn hollow or dashed
def cells(p): J = [R(f'{p}_{l}') for l in LV]; return {l: f"{j['cells']/1e6:.1f} million cells" for l, j in zip(LV, J) if j}
def validation():
    M = json.load(open(HERE/'data/phase6_measured.json')); w = M['torque']['wind']; m = slice(0, 4); fig, ax = plt.subplots(2, 4, figsize=(13, 6.2)); U = (7, 10, 15); name = cells('phase6_7')
    T = {float(r['wind_m_s']): float(r['mean']) for r in csv.DictReader(open(HERE.parent/'data/measured/phase6/measured.csv')) if r['quantity'] == 'thrust'}
    P = [('Torque of the rotor, N m', w, M['torque']['value'], lambda j: j['torque']), ('Root bending moment of a blade, N m', w, M['root_flap_moment']['value'], lambda j: j['root_flap_moment'])] if 'root_flap_moment' in M else [('Torque of the rotor, N m', w, M['torque']['value'], lambda j: j['torque'])]
    P += [(f'Normal force coefficient at {float(x):.0%} radius', w, M[f'cn_{x}']['value'], lambda j, x=x: j['sections'][x]['cn']) for x in ('0.30', '0.63', '0.95')]+[(f'Driving force coefficient at {float(x):.0%} radius', w, M[f'ct_{x}']['value'], lambda j, x=x: j['sections'][x]['ct']) for x in ('0.30', '0.63', '0.95')]
    for a, (t, x, y, get) in zip(ax.flat, P):
        x, y = np.array(x, float), np.array(y, float); k = x <= 15; a.plot(x[k], y[k], '-o', color=INK, lw=1.6, ms=6, label='measured in the wind tunnel', zorder=3)
        for l in LV:
            q = [(u, get(j)) for u in U if (j := R(f'phase6_{u}_{l}'))]
            if q: a.plot(*zip(*q), '--s', color=BLUE[l], lw=1.2, ms=5.5, mec='white', mew=.8, label=f'our solver, {name.get(l, l)}', zorder=4)
        q = [(u, get(j)) for u in (10, 15) if (j := OLD(f'phase6_{u}_coarse'))]
        if q: a.plot(*zip(*q), 's', mfc='white', mec=BLUE['coarse'], mew=1.4, ms=5.5, label='0.8 million cells, NOT settled', zorder=4)
        a.set_title(t); a.set_xticks([7, 10, 13, 15]); a.set_ylim(min(0, a.get_ylim()[0]), 1.08*y[k].max() if a.get_ylim()[1] < 1.08*y[k].max() else None); a.set_xlabel('wind, m/s')
    for a in list(ax.flat)[len(P):]: a.axis('off')
    h, l = ax.flat[0].get_legend_handles_labels(); fig.legend(h, l, loc='upper left', ncol=5, frameon=False, bbox_to_anchor=(.03, .945), labelcolor=INK2); fig.suptitle('Published rotor (NREL Phase VI, 10 m, 72 rpm): measured against solved', x=.04, ha='left', color=INK, fontsize=12); fig.tight_layout(rect=(0, 0, 1, .92)); fig.savefig(OUT/'validation.png', dpi=170); plt.close(fig)
def sections():
    """pressure round five sections: circles are the holes of the experiment, lines our meshes, both over the stagnation pressure of the section"""
    sys.path.insert(0, str(HERE)); from check import holes; import matplotlib.ticker as tk
    D = json.load(open(HERE/'data/phase6_pressures.json'))['pressures']; X = ('0.30', '0.47', '0.63', '0.80', '0.95'); name = cells('phase6_7'); fig, ax = plt.subplots(2, 5, figsize=(13, 6.4), sharey='row')
    for i, u in enumerate((7, 10)):
        top = min(min(D[str(u)][x]['cp']) for x in X)*1.12
        for a, x in zip(ax[i], X):
            for l in LV:
                j = R(f'phase6_{u}_{l}')
                if j: g = j['cp'][str(float(x))]; xc = np.array(g['xc']); a.plot(xc/xc.max(), np.array(g['cp'])/max(g['cp']), color=BLUE[l], lw=1.5, label=f'our solver, {name.get(l, l)}')
            j = OLD(f'phase6_{u}_coarse')
            if j: g = j['cp'][str(float(x))]; xc = np.array(g['xc']); a.plot(xc/xc.max(), np.array(g['cp'])/max(g['cp']), '--', color=BLUE['coarse'], lw=1.5, label='0.8 million cells, NOT settled')
            m = np.array(sum(holes(D[str(u)][x]), [])); a.plot(m[:, 0], m[:, 1], 'o', mfc='white', mec=INK, mew=1.2, ms=5, ls='none', label='measured in the wind tunnel', zorder=5); a.set_ylim(1.15, top); a.set_xlim(-.03, 1.03); a.set_title(f'{u} m/s, {float(x):.0%} of the radius'); a.xaxis.set_major_formatter(tk.PercentFormatter(1.))
            if i == 1: a.set_xlabel('place along the chord')
        ax[i, 0].set_ylabel('pressure coefficient (suction up)')
    h, l = [sum(q, []) for q in zip(*(a.get_legend_handles_labels() for a in (ax[0, 1], ax[1, 1])))]; k = [i for i, x in enumerate(l) if x not in l[:i]]; h, l = [h[i] for i in k], [l[i] for i in k]; fig.legend(h, l, loc='upper left', ncol=4, frameon=False, bbox_to_anchor=(.03, .945), labelcolor=INK2); fig.suptitle('Published rotor: pressure round the blade, measured against solved', x=.04, ha='left', color=INK, fontsize=12); fig.tight_layout(rect=(0, 0, 1, .92)); fig.savefig(OUT/'section_pressure.png', dpi=170); plt.close(fig)
def ours():
    C = {c['U']: c for c in json.load(open(HERE/'data/core.json'))['cases']}; U = [u for u in (6, 10, 12) if any(R(f'ours_{u}_{l}') for l in OURS)]
    if not U: return print('no result of our blade yet: no picture of it')
    fig, ax = plt.subplots(2, len(U), figsize=(max(9, 4.3*len(U)), 6.2), squeeze=False); name = {l: f"{j['cells']/1e6:.1f} million cells" for l in OURS if (j := R(f'ours_10_{l}'))}
    for i, u in enumerate(U):
        for row, (k, ck, t) in enumerate((('normal', 'normal', 'Thrust along the blade, kN/m'), ('driving', 'driving', 'Driving force along the blade, kN/m'))):
            a = ax[row, i]; c = C[u]; a.plot(c['r'], np.array(c[ck])/1000, color=ORANGE, lw=2, label='our core (blade elements), rigid')
            for l in OURS:
                j = R(f'ours_{u}_{l}')
                if j: a.plot(j['r'], np.array(j[k])/1000, color=OURS[l], lw=1.6, label=f'3D solver, {name.get(l, l)}')
            a.set_title(f'{t}, wind {u} m/s'); a.set_xlabel('radius, m'); a.set_xlim(0, 122)
    h, l = ax[0, 0].get_legend_handles_labels(); fig.legend(h, l, loc='upper left', ncol=4, frameon=False, bbox_to_anchor=(.03, .945), labelcolor=INK2); fig.suptitle('Our blade, rigid: 3D solver against the core of the simulation', x=.04, ha='left', color=INK, fontsize=12); fig.tight_layout(rect=(0, 0, 1, .92)); fig.savefig(OUT/'our_blade.png', dpi=170); plt.close(fig)
if __name__ == '__main__': validation(); sections(); ours()
