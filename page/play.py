#!/usr/bin/env python
"""Play one gust with a real mouse or finger, stepping the page by hand, and photograph it. python page/play.py OUT [phone] [pixels] [key]. ROUND=2 plays the third gust; 'first' takes only the opening seconds."""
import os, pathlib, shutil, sys
from playwright.sync_api import sync_playwright
out = pathlib.Path(sys.argv[1]); out.mkdir(parents=True, exist_ok=True); ph = 'phone' in sys.argv; key = 'key' in sys.argv; px = next((int(a) for a in sys.argv[2:] if a.lstrip('-').isdigit()), 45)
page = pathlib.Path(os.environ.get('PAGE') or pathlib.Path(__file__).resolve().parent / 'index.html')
with sync_playwright() as pw:
    b = pw.chromium.launch(executable_path=os.environ.get('CHROME') or shutil.which('chromium') or '/nix/profile/bin/chromium', args=['--no-sandbox', *(os.environ.get('CHROME_GL') or '--use-gl=angle --use-angle=swiftshader --enable-unsafe-swiftshader').split()])
    W, H = (390, 844) if ph else (1280, 800); c = b.new_context(viewport={'width': W, 'height': H}, offline=True); t = c.new_page(); t.set_default_timeout(600000)
    t.on('pageerror', lambda e: print('ERROR', e)); t.on('console', lambda m: m.type == 'error' and print('CONSOLE', m.text[:600]))
    t.goto(page.as_uri() + '?halt=1'); t.wait_for_function('window.__app && __app.sim.geo && __app.lite.ok')
    t.evaluate("() => { const a = __app; if (a.look.on) a.toTip(); a.live(); window.sec = async n => { for (let i = 0; i < n * 10; i++) { a.hand.story(.1); await a.sim.step(.1) } for (let i = 0; i < 8; i++) { a.hand.draw(.1, true); a.hud.update(.1) } a.lite.draw(a.wx.storm) } }")
    say = lambda n: (t.wait_for_timeout(500), t.screenshot(path=out / f'{n}.png'), print(n, '|', t.evaluate("() => document.getElementById('live').textContent + ' | asked ' + __app.hand.cmd.toFixed(1) + ' at ' + (__app.sim.state.pitch[0] * 57.2958).toFixed(1) + ' | bend ' + __app.sim.state.tip[0].flap.toFixed(1) + ' ghost ' + __app.sim.ghost.flap.toFixed(1) + ' | ' + (__app.sim.held ? 'ghost flying' : 'one machine') + (__app.sim.state.broken ? ' BROKEN' : '') + (__app.sim.state.stopped ? ' stopped' : '')"), flush=True))
    if 'first' in sys.argv: # what a visitor sees one, three and six seconds after the page starts
        t.evaluate('sec(1)'); say('at-1s'); t.evaluate('sec(2)'); say('at-3s'); t.evaluate('sec(3)'); say('at-6s'); b.close(); sys.exit()
    none = 'none' in sys.argv; R = int(os.environ.get('ROUND', 0))
    if R: t.evaluate(f"() => {{ __app.hand.round = {R - 1}; __app.hand.last0 = 1 }}")
    t.evaluate('sec(4)'); say('1-coming')
    for i in range(200): # hold it two and a half seconds before it lands
        if t.evaluate('__app.hand.gustIn()') < 2.6: break
        t.evaluate('sec(.3)')
    if none: pass
    elif key: t.keyboard.down('ArrowRight' if px > 0 else 'ArrowLeft'); t.evaluate('sec(.3)')
    else: t.mouse.move(W / 2, H / 2); t.mouse.down(); u = t.evaluate('(() => { const a = __app.hand.tipAt, b = __app.hand.calmAt, l = Math.hypot(b[0]-a[0], b[1]-a[1]); return [(b[0]-a[0])/l, (b[1]-a[1])/l] })()'); t.mouse.move(W / 2 + px / 2 * u[0], H / 2 + px / 2 * u[1]); t.mouse.move(W / 2 + px * u[0], H / 2 + px * u[1])
    t.evaluate('sec(1.4)'); say('2-held'); t.evaluate('sec(3)'); say('3-lull'); t.evaluate('sec(2.6)'); say('4-peak'); t.evaluate('sec(2.6)')
    if none: pass
    elif key: t.keyboard.up('ArrowRight' if px > 0 else 'ArrowLeft')
    else: t.mouse.up()
    for i in range(80): # until the page gives its verdict
        t.evaluate('sec(.5)')
        if t.evaluate('!!__app.hand.last || !!__app.sim.state.broken'): break
    t.evaluate('sec(1)'); say('5-verdict'); b.close()
