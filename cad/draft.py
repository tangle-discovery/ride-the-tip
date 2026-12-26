"""A small drafting kit: millimetre sheets in SVG, first-angle style, dimensions that read from the bottom or the right."""
import math, html, subprocess, pathlib
F = 'font-family="Arimo, Liberation Sans, Arial, sans-serif"'
class Sheet:
    def __init__(s, title, no, scale, material, W=594, H=420, notes=(), rough='Ra 6.3', tol='ISO 2768-mK'):
        s.W, s.H, s.o = W, H, []; s.title = title; s.no = no
        s.o.append(f'<rect x="0" y="0" width="{W}" height="{H}" fill="#fff"/><rect x="10" y="10" width="{W-20}" height="{H-20}" fill="none" stroke="#000" stroke-width=".7"/>')
        x, y = W-190, H-62; s.o.append(f'<rect x="{x}" y="{y}" width="180" height="52" fill="#fff" stroke="#000" stroke-width=".7"/>')
        for a in (y+14, y+28, y+40): s.o.append(f'<path d="M{x} {a}H{x+180}" stroke="#000" stroke-width=".35"/>')
        s.o.append(f'<path d="M{x+100} {y+14}V{y+52}" stroke="#000" stroke-width=".35"/>')
        s.text(x+4, y+9.5, title, 5.2, bold=True)
        for (px, py, a, b) in ((4, 18, 'Material', material), (104, 18, 'Scale', scale), (4, 32, 'Untoleranced', tol), (104, 32, 'Surfaces unless marked', rough), (4, 44, 'Machine', 'IEA-15-240-RWT open rebuild'), (104, 44, 'Drawing', no)):
            s.text(x+px, y+py, a, 2.2, fill='#555'); s.text(x+px, y+py+5.2, b, 3.3)
        for i, n in enumerate(notes): s.text(16, H-16-4.9*(len(notes)-1-i), f'{i+1}. {n}', 3.2)
        if notes: s.text(16, H-16-4.9*len(notes)-1, 'Notes', 3.6, bold=True)
    def text(s, x, y, t, size=3.2, anchor='start', rot=0, bold=False, fill='#000', halo=False):
        r = f' transform="rotate({rot} {x:.2f} {y:.2f})"' if rot else ''; h = ' paint-order="stroke" stroke="#fff" stroke-width="1.6"' if halo else ''
        s.o.append(f'<text x="{x:.2f}" y="{y:.2f}" font-size="{size}" text-anchor="{anchor}" {F}{" font-weight=\'700\'" if bold else ""} fill="{fill}"{h}{r}>{html.escape(t)}</text>')
    def path(s, pts, w=.5, close=False, fill='none', dash='', color='#000'):
        d = 'M'+'L'.join(f'{x:.3f} {y:.3f}' for x, y in pts)+('Z' if close else ''); s.o.append(f'<path d="{d}" fill="{fill}" stroke="{color}" stroke-width="{w}" stroke-linejoin="round"{f" stroke-dasharray=\'{dash}\'" if dash else ""}/>')
    def circle(s, x, y, r, w=.5, dash='', fill='none'): s.o.append(f'<circle cx="{x:.3f}" cy="{y:.3f}" r="{r:.3f}" fill="{fill}" stroke="#000" stroke-width="{w}"{f" stroke-dasharray=\'{dash}\'" if dash else ""}/>')
    def hatch(s, pts, angle=45, gap=2.6, holes=()):
        i = f'h{len(s.o)}'; d = ' '.join('M'+'L'.join(f'{x:.3f} {y:.3f}' for x, y in p)+'Z' for p in (pts, *holes))
        s.o.append(f'<defs><pattern id="{i}" width="{gap}" height="{gap}" patternUnits="userSpaceOnUse" patternTransform="rotate({angle})"><path d="M0 0V{gap}" stroke="#000" stroke-width=".3"/></pattern></defs><path d="{d}" fill="url(#{i})" fill-rule="evenodd" stroke="#000" stroke-width=".5"/>')
    def arrow(s, x, y, ang):
        a = math.radians(ang); p = [(x, y)]+[(x-3*math.cos(a+q), y-3*math.sin(a+q)) for q in (.17, -.17)]; s.path(p, .1, True, '#000')
    def dim(s, p, q, off, t, axis='h', ext=1.5, at=None):
        """dimension between two sheet points, line at absolute sheet coordinate `off` (y for 'h', x for 'v'); at moves the text along the line"""
        if axis == 'h':
            a, b = sorted((p, q)); 
            for x, y in (a, b): e = 1 if off > y else -1; s.path([(x, y+e*1), (x, off+e*ext)], .18)
            narrow = b[0]-a[0] < 9; s.path([(a[0]-(6 if narrow else 0), off), (b[0]+(6 if narrow else 0), off)], .18)
            s.arrow(a[0], off, 0 if narrow else 180); s.arrow(b[0], off, 180 if narrow else 0)
            x = at if at is not None else (a[0]+b[0])/2; anc = 'middle'
            if at is not None and not a[0] <= at <= b[0]: s.path([(a[0], off), (at, off)] if at < a[0] else [(b[0], off), (at, off)], .18); anc = 'end' if at < a[0] else 'start'
            s.text(x, off-1.1, t, 3.3, anc, halo=True)
        else:
            a, b = sorted((p, q), key=lambda r: r[1])
            for x, y in (a, b): e = 1 if off > x else -1; s.path([(x+e*1, y), (off+e*ext, y)], .18)
            narrow = b[1]-a[1] < 9; s.path([(off, a[1]-(6 if narrow else 0)), (off, b[1]+(6 if narrow else 0))], .18)
            s.arrow(off, a[1], 90 if narrow else -90); s.arrow(off, b[1], -90 if narrow else 90)
            y = at if at is not None else (a[1]+b[1])/2
            if at is not None and not a[1] <= at <= b[1]: s.path([(off, a[1]), (off, at)] if at < a[1] else [(off, b[1]), (off, at)], .18)
            s.text(off-1.1, y, t, 3.3, 'middle' if at is None or a[1] <= at <= b[1] else ('start' if at < a[1] else 'end'), -90, halo=True)
    def lead(s, p, q, lines, side='r', size=3.2):
        """leader from the part at p to text at q"""
        lines = [lines] if isinstance(lines, str) else lines; w = 5 if side == 'r' else -5
        s.path([p, q, (q[0]+w, q[1])], .18); s.arrow(*p, math.degrees(math.atan2(p[1]-q[1], p[0]-q[0])))
        for i, l in enumerate(lines): s.text(q[0]+w*1.2, q[1]+1.1+i*4.3, l, size, 'start' if side == 'r' else 'end', halo=True)
    def finish(s, x, y, ra, rot=0):
        s.o.append(f'<g transform="translate({x:.2f} {y:.2f}) rotate({rot})"><path d="M-1.8 -3.1L0 0L3.6 -6.2H13M-1.8 -3.1H1.8" fill="none" stroke="#000" stroke-width=".3"/><text x="4" y="-2.6" font-size="2.7" {F}>{ra}</text></g>')
    def frame(s, x, y, cells):
        """feature control frame; symbols: flat, perp, run, trun, cyl, pos, par"""
        sym = dict(flat='M1.5 4.6L2.9 1.6H6.3L4.9 4.6Z', perp='M1.4 4.8H6.2M3.8 4.8V1.2', run='M1.8 5L5.6 1.2M5.6 1.2L4.9 3.1M5.6 1.2L3.7 1.9', trun='M1 5L4 1.4M4 1.4L3.3 3.1M4 1.4L2.3 2.1M3.4 5L6.4 1.4M6.4 1.4L5.7 3.1M6.4 1.4L4.7 2.1M1 5H3.4', pos='M1 3H7M4 .4V5.6M2.2 3a1.8 1.8 0 1 0 3.6 0a1.8 1.8 0 1 0 -3.6 0', cyl='M2 3a1.7 1.7 0 1 0 3.4 0a1.7 1.7 0 1 0 -3.4 0M1 5.2L2.6 1M4.9 5.2L6.5 1', par='M2 5L4 1M4 5L6 1')
        cx = x
        for i, c in enumerate(cells):
            w = 8 if c in sym else 2.6+2.05*len(c); s.o.append(f'<rect x="{cx:.2f}" y="{y:.2f}" width="{w:.2f}" height="6" fill="#fff" stroke="#000" stroke-width=".3"/>')
            if c in sym: s.o.append(f'<path d="{sym[c]}" transform="translate({cx:.2f} {y:.2f})" fill="none" stroke="#000" stroke-width=".35"/>')
            else: s.text(cx+w/2, y+4.2, c, 3.2, 'middle')
            cx += w
        return cx
    def datum(s, x, y, l): s.o.append(f'<rect x="{x-3}" y="{y-3}" width="6" height="6" fill="#fff" stroke="#000" stroke-width=".3"/>'); s.text(x, y+1.2, l, 3.4, 'middle', bold=True)
    def table(s, x, y, rows, widths, size=2.9, h=5):
        for i, r in enumerate(rows):
            cx = x
            for w, c in zip(widths, r): s.o.append(f'<rect x="{cx}" y="{y+i*h}" width="{w}" height="{h}" fill="{"#eee" if i == 0 else "#fff"}" stroke="#000" stroke-width=".25"/>'); s.text(cx+1.3, y+i*h+h*.7, str(c), size, bold=i == 0); cx += w
    def save(s, path):
        path = pathlib.Path(path); path.write_text(f'<svg xmlns="http://www.w3.org/2000/svg" width="{s.W}mm" height="{s.H}mm" viewBox="0 0 {s.W} {s.H}">'+'\n'.join(s.o)+'</svg>\n')
        subprocess.run(['rsvg-convert', '-f', 'pdf', '-o', str(path.with_suffix('.pdf')), str(path)], check=True)
