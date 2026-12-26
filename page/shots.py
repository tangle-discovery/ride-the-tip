#!/usr/bin/env python
"""Put a new render on the page. 1. Save it as renders/hero.png (upright, for phones) and renders/wide.png. 2. python page/shots.py   3. node page/build.mjs   The page then opens on it.
Without page/src/hero-wide.webp and hero-tall.webp the page opens on the live view. Take the picture off again by deleting those two files and building.

page/src/shots.json says, for a tall and a wide screen: from (the file), box (left, top, width, height as shares of that picture), at (which part stays in sight when the screen has another shape).
While it fades, the picture is laid over the live blade, tip on tip and hub on hub. The two points come from one of these:
  hub and tip, written by hand as shares of the picture ([.36, .48]: 36 % from the left, 48 % from the top), or
  view and blade: calculated from the camera in the lines V = {...} and AZ = of renders/hero.py. blade is 0, 1 or 2.
With neither, the picture only fades. An entry "open" beside "hero", made the same way, stands in while the inside of the machine is being drawn."""
import json, math, pathlib, re, sys
from PIL import Image, ImageDraw, ImageFont
here = pathlib.Path(__file__).resolve().parent; root = pathlib.Path(sys.argv[1]) if len(sys.argv) > 1 else here.parent; f = here/'src/shots.json'; S = json.loads(f.read_text())
def points(view, blade, W, H): # hub and tip as shares of the picture
    src = (here.parent/'renders/hero.py').read_text(); VIEWS = eval(re.search(r"^V = (\{.*\})\[VIEW\]", src, re.M).group(1)); AZ = float(re.search(r"AZ = ([\d.]+)", src).group(1))
    v = VIEWS[view]; sub = lambda a, b: [p-q for p, q in zip(a, b)]; dot = lambda a, b: sum(p*q for p, q in zip(a, b)); cr = lambda a, b: [a[1]*b[2]-a[2]*b[1], a[2]*b[0]-a[0]*b[2], a[0]*b[1]-a[1]*b[0]]; nm = lambda a: [x/math.sqrt(dot(a, a)) for x in a]
    F = nm(sub(v['look'], v['cam'])); R = nm(cr(F, [0, 0, 1])); U = cr(R, F); f = 1/(2*math.tan(math.radians(v['hfov'])/2))
    def on(p): d = sub(p, v['cam']); z = dot(d, F); return [.5+f*dot(d, R)/z, .5-f*dot(d, U)/z*W/H]
    t, c, a = math.radians(6), math.radians(4), math.radians(AZ+120*blade); er = [math.cos(a)*math.sin(t), -math.sin(a), math.cos(a)*math.cos(t)]; n = [math.cos(t), 0, -math.sin(t)]; hub = [-12.1*n[0], 0, 149.386-12.1*n[2]*0]
    return on(hub), on([h+120.97*(math.cos(c)*x-math.sin(c)*y) for h, x, y in zip(hub, er, n)])
for name, L in S.items():
    if name == 'line': continue
    limit = 450_000 if name == 'hero' else 260_000
    for k, wide in (('tall', 1290), ('wide', 2400 if name == 'hero' else 1920)):
        c = L[k]; f_in = root/c['from']
        if not f_in.exists(): print('NOT THERE:', c['from'], '- left out'); continue
        out = here/f'src/{name}-{k}.webp'; im = Image.open(f_in).convert('RGB'); W, H = im.size; x, y, w, h = c['box']; cut = im.crop((round(x*W), round(y*H), round((x+w)*W), round((y+h)*H)))
        if cut.width > wide: cut = cut.resize((wide, round(cut.height*wide/cut.width)), Image.LANCZOS)
        for q in range(92, 40, -4):
            cut.save(out, quality=q, method=6)
            if out.stat().st_size <= limit: break
        c.update(w=cut.width, h=cut.height); print(name, k, cut.size, 'quality', q, out.stat().st_size, 'bytes')
        if 'hub' in c or 'blade' in c: s = lambda p: [round((p[0]-x)/w, 4), round((p[1]-y)/h, 4)]; p, t = (c['hub'], c['tip']) if 'hub' in c else points(c['view'], c['blade'], W, H); c.update(hub_in=s(p), tip_in=s(t)); print('   hub', c['hub_in'], 'tip', c['tip_in'])
# the first picture of a post: 4:5, cut from the upright one; the line at its foot falls outside the cut, so it is written again, large enough for a phone
sys.path.insert(0, str(here.parent/'renders')); import lens
im = Image.open(root/'renders/hero.png').convert('RGB'); W, H = im.size; y = round(H/12); im = im.crop((0, y, W, y+round(W*1.25))).resize((1080, 1350), Image.LANCZOS); font = next((ImageFont.truetype(n, 32) for n in ('DejaVuSans.ttf', '/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf') if pathlib.Path(n).exists()), None) or ImageFont.load_default(32)
ImageDraw.Draw(im).multiline_text((32, 1350-32-76), lens.LINE.replace('. ', '.\n'), font=font, fill=(240, 240, 240), stroke_width=3, stroke_fill=(16, 24, 32), spacing=8); out = here/'post-picture.jpg'
for q in range(95, 50, -3):
    im.save(out, quality=q, optimize=True, subsampling=0)
    if out.stat().st_size <= 850_000: break
print('post-picture', im.size, 'quality', q, out.stat().st_size, 'bytes')
# small copies that README.md shows; each leads to the full picture
for n in ('hero', 'wide', 'cutaway'):
    if (root/f'renders/{n}.png').exists(): im = Image.open(root/f'renders/{n}.png').convert('RGB'); w = 900 if im.height > im.width else 1600; im.resize((w, round(im.height*w/im.width)), Image.LANCZOS).save(root/f'renders/{n}.jpg', quality=88, optimize=True)
f.write_text(json.dumps(S, ensure_ascii=False, indent=1)+'\n')
