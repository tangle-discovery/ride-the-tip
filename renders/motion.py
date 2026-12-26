"""The computed motion of the machine, read from run/cases (what the simulation gave, nothing drawn by hand). Pure numpy.
at(t): turn of the rotor, pitch, bending of the blades (four shapes each) and of the tower (two each way), and the shift and lean of the tower's top."""
import gzip, json, pathlib
import numpy as np
class Case:
    def __init__(s, name, root=None):
        d = json.load(gzip.open((root or pathlib.Path(__file__).resolve().parent.parent)/'run/cases'/f'{name}.json.gz')); s.d = d; s.dt = d['dt']; s.c = {c['name']: np.cumsum(np.asarray(x, np.int64))*c['scale'] for c, x in zip(d['channels'], d['data'])}; s.end = s.dt*(len(s.c['azimuth'])-1); h = {k: np.asarray(v, float) for k, v in d['shapes'].items()}
        s.r, s.px, s.py, s.z, s.tower = h['r'], h['px'], h['py'], h['z'], h['tower']; s.slope = [np.gradient(q, s.z)[-1] for q in s.tower]
    def get(s, name, t):
        """smooth between the stored steps (Catmull-Rom)"""
        x = s.c[name]; u = np.clip(t/s.dt, 0, len(x)-1.0001); i = int(u); f = u-i; a, b, c, d = (x[min(max(j, 0), len(x)-1)] for j in (i-1, i, i+1, i+2)); return float(b+.5*f*(c-a+f*(2*a-5*b+4*c-d+f*(3*(b-c)+d-a))))
    def at(s, t):
        q = [s.get(f'q{i}', t) for i in range(16)]; T = q[12:]
        return dict(azimuth=s.get('azimuth', t), pitch=np.radians(s.get('pitch', t)), blade=np.array(q[:12]).reshape(3, 4), tower=T, top=(T[0]+T[1], T[2]+T[3]), lean=(T[0]*s.slope[0]+T[1]*s.slope[1], -(T[2]*s.slope[0]+T[3]*s.slope[1])), rpm=s.get('rpm', t), power=s.get('power', t), wind=s.get('wind_hub', t), pitch_deg=s.get('pitch', t), tips=[s.get(f'tip{k}_bend', t) for k in (1, 2, 3)])
if __name__ == '__main__':
    import sys
    for n in sys.argv[1:] or ('run12', 'start', 'gust', 'stop'):
        c = Case(n); print(n, c.d['what'], c.d['events'])
        for t in np.linspace(0, c.end, 13): a = c.at(t); print('%6.1f s  %5.2f rpm  pitch %5.1f  %5.1f MW  wind %4.1f  tips %s  top %.2f' % (t, a['rpm'], a['pitch_deg'], a['power'], a['wind'], ' '.join('%5.1f' % x for x in a['tips']), a['top'][0]))
