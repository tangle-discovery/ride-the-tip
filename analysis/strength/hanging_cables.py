"""Own beat of the cables that hang from the nacelle, with and without the light guide ring at 133.5 m. A hanging string, held sideways at its guides; a second on one processor.
Drawn (crew/tower.py): held at 142.2 m and 126.1 m by the two baskets, ring at 133.5 m; the slack loop reaches down to 119.15 m (66 kV) and 117.1 m (thin cables), so the pull at a height is the weight of the cable down to there.
Not in it: bending stiffness of the cables and the play in the guides. Nothing was measured."""
import numpy as np
G = 9.81; TOP, FOOT, RING = 142.2, 126.1, 133.5
def beat(z0, z1, low, n=800):
    h = (z1-z0)/n; T = lambda z: G*(z-low); z = z0+h*np.arange(1, n); K = np.diag((T(z-h/2)+T(z+h/2))/h**2)-np.diag(T(z[:-1]+h/2)/h**2, 1)-np.diag(T(z[:-1]+h/2)/h**2, -1); w, v = np.linalg.eigh(K)
    p = v[:, 0]; return w[0]**.5/2/np.pi, abs(p).max()*abs(p.sum())/(p@p), z[abs(p).argmax()]
if __name__ == '__main__':
    print('three blades pass the tower %.2f to %.2f times a second, at 5 to 7.56 turns a minute' % (3*5/60, 3*7.56/60))
    for nm, low in (('66 kV cables', 119.15), ('thin cables', 117.1), ('as if no loop hung below (too soft)', FOOT)):
        f, g, zm = beat(FOOT, TOP, low); a = min(beat(FOOT, RING, low)[0], beat(RING, TOP, low)[0]); w = 2*np.pi*.15; w0 = 2*np.pi*f
        print(f'{nm}: without the ring {f:.2f} Hz, with it {a:.2f} Hz; swing without it for 0.6 m/s2 at 0.15 Hz (assumed) {.6*g/(w0**2-w**2):.2f} m, widest at {zm:.0f} m')
