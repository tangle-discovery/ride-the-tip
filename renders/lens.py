"""What lens, chip and camera make of light:  python renders/lens.py IN.npy OUT.png [ev=0] [wb=1,1,1] [grain=1] [glow=1] [contrast=1.3] [sat=1] [vig=1] [sharp=.35] [soft=0] [crop=x0,y0,x1,y1] [line=1]
The line at the foot of every picture says that it is a rendering of a design never built; only cut-outs (crop=, SOLO strips) go without it.
IN is linear light (h, w, 3), half floats, from renders/common.py render. Light spills round bright spots, corners fall off, each colour goes through the same curve as in a camera, the chip adds noise of its own."""
import sys, pathlib
import numpy as np
from PIL import Image
def blur(a, s):
    """gaussian by three box sums, any width, on half-size copies when wide"""
    if s > 8: h, w = a.shape[:2]; h2, w2 = h//4*4, w//4*4; q = a[:h2, :w2].reshape(h2//4, 4, w2//4, 4, -1).mean((1, 3)); q = blur(q, s/4); im = [np.asarray(Image.fromarray(q[..., i]).resize((w, h), Image.BICUBIC)) for i in range(q.shape[2])]; return np.stack(im, -1)
    k = max(1, int(np.ceil(3*s))); x = np.exp(-.5*(np.arange(-k, k+1)/s)**2); x /= x.sum(); o = a
    for ax in (0, 1):
        p = [(0, 0)]*a.ndim; p[ax] = (k, k); q = np.pad(o, p, 'edge'); o = sum(w*np.take(q, np.arange(i, i+a.shape[ax]), ax) for i, w in enumerate(x))
    return o.astype(np.float32)
def curve(x, c, mid=.18, out=.175, top=9.):
    k = mid**c*(1/out-1); f = lambda v: v**c/(v**c+k); return f(np.maximum(x, 0))/f(top)
def srgb(x): x = np.clip(x, 0, 1); return np.where(x < .0031308, 12.92*x, 1.055*x**(1/2.4)-.055)
def develop(L, ev=0., wb=(1, 1, 1), grain=1., glow=1., contrast=1.3, sat=1., vig=1., seed=1, sharp=.35, soft=0.):
    a = np.nan_to_num(np.asarray(L, np.float32))[..., :3]*np.asarray(wb, np.float32)*2.**ev; h, w = a.shape[:2]; a = np.minimum(a, 60.)
    if glow: hot = a*np.clip((a.max(2, keepdims=True)-.7)/1.5, 0, 1); a = a+glow*(.030*(blur(hot, w/900)-hot)+.012*(blur(hot, w/90)-hot)+.006*blur(hot, w/22)); a = a*(1-.006*glow)+.006*glow*a.mean((0, 1))      # veil of the lens
    if vig: y, x = np.mgrid[0:h, 0:w]; r2 = (((x-w/2)**2+(y-h/2)**2)/((w*w+h*h)/5.8)).astype(np.float32); a = a*(1/(1+.16*vig*r2)**2)[..., None]
    if soft: a = blur(a, soft)      # a real lens spreads a point over a pixel or two
    if sharp: a = np.maximum(a+sharp*(a-blur(a, .8))*np.clip(1.2-a, 0, 1), 0)
    g = np.random.default_rng(seed)
    if grain: s = grain*np.sqrt(np.maximum(a, 0)*.00016+.0000012); n = g.standard_normal(a.shape, np.float32); n = .75*n+.6*blur(n, .7); a = a+n*s
    t = .085; M = np.eye(3)*(1-3*t)+t; b = np.maximum(a, 0)@M.T.astype(np.float32); b = curve(b, contrast); I = np.linalg.inv(np.eye(3)*(1-3*t*.93*sat)+t*.93*sat); return srgb(np.clip(b@I.T.astype(np.float32), 0, 1))
def save(x, f):
    d = np.random.default_rng(3).random(x.shape, np.float32)-.5; Image.fromarray(np.uint8(np.clip(x*255+.5+d*.5, 0, 255))).save(f, **({'optimize': False, 'compress_level': 6} if str(f).endswith('.png') else {'quality': 93, 'subsampling': 0}))
LINE = 'Computer rendering of a design. This machine has never been built.'
def label(x):
    """writes LINE into the lower left corner, large enough to read when the picture is seen whole"""
    from PIL import ImageDraw, ImageFont
    h, w = x.shape[:2]; s = max(10, round(min(w, h)/62)); f = None
    for n in ('DejaVuSans.ttf', '/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf'):
        try: f = ImageFont.truetype(n, s); break
        except OSError: pass
    f = f or ImageFont.load_default(s); m = Image.new('L', (w, h)); e = Image.new('L', (w, h)); at = (s, h-2*s); ImageDraw.Draw(m).text(at, LINE, font=f, fill=255); ImageDraw.Draw(e).text(at, LINE, font=f, fill=255, stroke_width=max(1, s//9), stroke_fill=255); m, e = (np.asarray(q, np.float32)[..., None]/255 for q in (m, e)); x = x*(1-.55*e); return x*(1-.92*m)+.92*m
def dim(x, least=.25):
    """a word against a picture that is black, nearly so, or holds spoiled numbers; None when it will do. Of 81 trials, those that failed for want of light had their brightest tenth begin at .20 or lower, the others above .25"""
    if not np.isfinite(x).all(): return 'holds numbers that are none'
    b = float(np.percentile(x[::4, ::4]@np.array([.3, .59, .11]), 90)); return None if b >= least else f'too dark: nine tenths of it lie below {b:.3f}, at least {least} is asked for'
if __name__ == '__main__':
    o = dict(q.split('=') for q in sys.argv[3:]); crop = [int(v) for v in o.pop('crop').split(',')] if 'crop' in o else None; line = o.pop('line', '1') != '0' and not crop; k = {a: tuple(map(float, b.split(','))) if ',' in b else float(b) for a, b in o.items()}; L = np.load(sys.argv[1]); x = develop(L, **k)
    if crop: x = x[crop[1]:crop[3], crop[0]:crop[2]]
    no = dim(x)
    if no and not crop: q = pathlib.Path(sys.argv[2]); q.unlink(missing_ok=True); save(x, q.with_suffix('.refused.png')); sys.exit(f'REFUSED {q}: {no}')
    save(label(x) if line else x, sys.argv[2]); print(sys.argv[2], x.shape, pathlib.Path(sys.argv[2]).stat().st_size)
