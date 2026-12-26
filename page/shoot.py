#!/usr/bin/env python
"""Photograph chosen moments. python page/shoot.py OUT name=js ... ; the page is stepped by hand so every frame is complete.
Options by environment: W,H,PHONE=1,DPR,QUERY=&more=1 for the address,PRE=seconds of physics before the first picture."""
import os, sys, shutil, time, pathlib
from playwright.sync_api import sync_playwright
out = pathlib.Path(sys.argv[1]); out.mkdir(parents=True, exist_ok=True)
ph = os.environ.get('PHONE') == '1'; W = int(os.environ.get('W', 390 if ph else 1280)); H = int(os.environ.get('H', 844 if ph else 800)); dpr = os.environ.get('DPR', '1')
page = pathlib.Path(os.environ.get('PAGE') or pathlib.Path(__file__).resolve().parent / 'index.html')
with sync_playwright() as pw:
    b = pw.chromium.launch(executable_path=os.environ.get('CHROME') or shutil.which('chromium') or '/nix/profile/bin/chromium', args=['--no-sandbox', *(os.environ.get('CHROME_GL') or '--use-gl=angle --use-angle=swiftshader --enable-unsafe-swiftshader').split(), '--allow-file-access-from-files'])
    c = b.new_context(viewport={'width': W, 'height': H}, has_touch=ph, is_mobile=ph, device_scale_factor=float(dpr), offline=True); t = c.new_page(); t.set_default_timeout(900000)
    t.on('pageerror', lambda e: print('ERROR', e)); t.on('console', lambda m: m.type in ('error', 'warning') and 'GPU stall' not in m.text and print('CONSOLE', m.text[:1500]))
    t0 = time.time(); t.goto(page.as_uri() + f'?halt=1&dpr={dpr}'+os.environ.get('QUERY', '')); t.wait_for_function('window.__app && __app.sim.state.time >= 0 && __app.sim.geo'); print('ready', round(time.time() - t0, 1), 's')
    t.evaluate("""() => { const a = __app; window.bare = () => { document.head.insertAdjacentHTML('beforeend', '<style>#say,#line,#ways,#note,#plate,#ov,#wait{display:none!important}</style>') }; window.go = (s, sec) => { a.goal = a.s = s; return sec ? adv(sec) : 0 }; window.adv = async sec => { for (let x = 0; x < sec; x += .1) { a.hand.story(.1); await a.sim.step(.1) } }; window.gl = async () => { if (!a.full) await a.build(); a.full.shown = true; a.fast = true }; window.shot = async () => { a.live(); const R = a.renderer, r = R && R.render; if (R) R.render = (s, c) => s === a.scene && c === a.cam ? 0 : r.call(R, s, c); const I = a.inside, f = I && I.frame; for (let i = 0; i < 12; i++) { if (f) I.frame = i < 9 && a.s > 1.4 && a.s < 2.6 ? () => true : f; a.frame(.1) } if (f) I.frame = f; if (R) R.render = r; if (a.full && a.full.shown) { for (let i = 0; i < 2; i++) a.frame(.016); const g = a.renderer.getContext(); g.readPixels(0, 0, 1, 1, g.RGBA, g.UNSIGNED_BYTE, new Uint8Array(4)) } } }""")
    if os.environ.get('GL', '1') == '1': t.evaluate('gl()'); print('scene', round(time.time() - t0, 1), flush=True)
    if os.environ.get('PRE'): t.evaluate(f"adv({os.environ['PRE']})")
    import base64
    for a in sys.argv[2:]:
        n, js = a.split('=', 1)
        if n.startswith('pano'): open(out / f'{n}.png', 'wb').write(base64.b64decode(t.evaluate(f'async () => {{ {js} }}').split(',')[1])); print(n, round(time.time() - t0, 1), flush=True); continue
        t.evaluate(f'async () => {{ await (async () => {{ {js} }})(); await shot() }}'); t.wait_for_timeout(700); t.screenshot(path=out / f'{n}.png'); print(n, round(time.time() - t0, 1), flush=True)
    b.close()
