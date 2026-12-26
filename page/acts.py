#!/usr/bin/env python
"""Do each act a visitor can do and photograph what follows, on the 2D painter where the act can be seen from the tip. python page/acts.py OUT [phone] [name ...]"""
import os, pathlib, shutil, sys
from playwright.sync_api import sync_playwright
out = pathlib.Path(sys.argv[1]); out.mkdir(parents=True, exist_ok=True); ph = 'phone' in sys.argv; only = [a for a in sys.argv[2:] if a != 'phone']
page = pathlib.Path(os.environ.get('PAGE') or pathlib.Path(__file__).resolve().parent / 'index.html')
STORM = "a.hand.round = 5; a.wx.storm = 1; a.sim.fresh({ U: 29, TI: .12, Hs: 6, Tp: 11, azimuth0: 1.6, gust: null });"
RUN = { # name: script that brings the moment about; sec(n) lets n seconds pass
 'steady': "a.hand.round = 0; a.hand.reset(); a.hand.round = 0; await sec(5); for (let i = 0; i < 60 && !a.hud.notes.open; i++) await sec(.5); await sec(1); document.querySelector('#note .sw')?.click(); await sec(9)",
 'overtop': "a.hand.reset(); a.hand.round = 0; a.hud.notes.event('steady', 0); await sec(1); document.querySelector('#note .x').click(); for (let i = 0; i < 90 && !a.hud.notes.open; i++) await sec(.5)",
 'locked': "a.acts.lock(); await nap(80); await sec(8)",
 'yawed': "a.acts.lock(); await nap(80); await sec(8); a.acts.turn(); await sec(20)",
 'strike': STORM + "for (let i = 0; i < 100 && !a.hand.struck; i++) await sec(.3, .3)",
 'struck': STORM + "for (let i = 0; i < 100 && !a.hand.struck; i++) await sec(.3, .3); await sec(5)",
 'gale': "a.acts.lock(); await nap(80); await sec(3); a.acts.storm('edge'); await nap(80); await sec(30)",
 'flat': "a.acts.lock(); await nap(80); await sec(3); a.acts.storm('edge'); await nap(80); await sec(34); a.acts.storm('flat'); await nap(80); await sec(32); document.querySelector('#note .x')?.click(); await sec(1)",
 'drift': "a.acts.lock(); await nap(80); await sec(3); a.acts.storm('edge'); await nap(80); await sec(34); a.acts.storm('drift'); await nap(80); await sec(32); document.querySelector('#note .x')?.click(); await sec(1)",
 'calm': "await sec(3); a.hand.still(); for (let i = 0; i < 200 && a.hand.gustIn() > -2.4; i++) await sec(.1)",
 'met': "await sec(3); a.hand.still(); for (let i = 0; i < 300 && !a.hand.last; i++) await sec(.1); await sec(3)",
 'angles': "for (let i = 0; i < 300 && !(a.hand.gustIn() < 2.6); i++) await sec(.1); a.hand.grab(); a.hand.turn(5); for (let i = 0; i < 100 && a.hand.gustIn() > -2.4; i++) await sec(.1)",
 'trip': "await sec(8, .2); a.hand.grab(); a.hand.turn(-30); for (let i = 0; i < 300 && !a.sim.state.stopped && !a.sim.state.broken; i++) await sec(.1); await sec(4)",
 'broken': "a.sim.fresh({ U: 14, TI: .12, Hs: 3, Tp: 9, azimuth0: 1.6, gust: null }); await sec(15, .25); a.hand.grab(); a.hand.turn(-30); a.sim.tell({ gust: { A: 11, delay: 6 } }); for (let i = 0; i < 300 && !a.sim.state.broken; i++) await sec(.1); await sec(3); await nap(1800)" }
with sync_playwright() as pw:
    b = pw.chromium.launch(executable_path=os.environ.get('CHROME') or shutil.which('chromium') or '/nix/profile/bin/chromium', args=['--no-sandbox', *(os.environ.get('CHROME_GL') or '--use-gl=angle --use-angle=swiftshader --enable-unsafe-swiftshader').split()])
    W, H = (390, 844) if ph else (1280, 800)
    for n, js in RUN.items():
        if only and n not in only: continue
        c = b.new_context(viewport={'width': W, 'height': H}, offline=True); t = c.new_page(); t.set_default_timeout(600000)
        t.on('pageerror', lambda e: print('ERROR', e)); t.on('console', lambda m: m.type == 'error' and print('CONSOLE', m.text[:900]))
        t.goto(page.as_uri() + '?halt=1'); t.wait_for_function('window.__app && __app.sim.geo && __app.lite.ok')
        # frames without the picture until the last one: only the words and the hand need every step
        t.evaluate("() => { const a = window.a = __app; a.live(); window.nap = ms => new Promise(r => setTimeout(r, ms)); const d = a.lite.draw; window.sec = async (n, h = .1) => { a.lite.draw = () => {}; for (let i = 0; i < Math.round(n / h); i++) { a.frame(h); await a.sim.step(h) } a.lite.draw = d; a.frame(.001) } }")
        t.evaluate(f'async () => {{ {js} }}'); t.wait_for_timeout(500); t.screenshot(path=out / f'{n}.png')
        print(n, '|', t.evaluate("() => document.getElementById('live').textContent + ' | NOTE ' + (document.getElementById('note').hidden ? '-' : document.querySelector('#note p').textContent.slice(0, 70)) + ' | bend ' + a.sim.state.tip[0].flap.toFixed(1) + ' stalled ' + a.sim.state.stalled.toFixed(2) + (a.sim.state.broken ? ' BROKEN ' + a.sim.state.broken.why : '') + (a.sim.state.stopped ? ' stopped' : '')"), flush=True); c.close()
    b.close()
