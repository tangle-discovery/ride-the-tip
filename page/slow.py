#!/usr/bin/env python
"""What a phone sees first on a slow line: the page comes over a local line held to MBIT (default 1.6) megabits a second, the processor slowed SLOW times (default 4). python page/slow.py OUT [seconds ...]
Prints when words and picture stood on the screen and when the live machine took over (UNTIL seconds at most, default 60); pictures at the seconds named. Not a real phone: its graphics are those of the computer it runs on."""
import functools, http.server, os, pathlib, shutil, sys, threading, time
from playwright.sync_api import sync_playwright
out = pathlib.Path(sys.argv[1]); out.mkdir(parents=True, exist_ok=True); at = [float(a) for a in sys.argv[2:]] or [1, 3, 8, 20]; page = pathlib.Path(os.environ.get('PAGE') or pathlib.Path(__file__).resolve().parent/'index.html').resolve(); mbit = float(os.environ.get('MBIT', 1.6)); UNTIL = float(os.environ.get('UNTIL', 60))
class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(s, *a): pass
srv = http.server.ThreadingHTTPServer(('127.0.0.1', 0), functools.partial(Quiet, directory=str(page.parent))); threading.Thread(target=srv.serve_forever, daemon=True).start()
with sync_playwright() as pw:
    b = pw.chromium.launch(executable_path=os.environ.get('CHROME') or shutil.which('chromium'), args=['--no-sandbox', *(os.environ.get('CHROME_GL') or '--use-gl=angle --use-angle=swiftshader --enable-unsafe-swiftshader').split()])
    c = b.new_context(viewport={'width': 390, 'height': 844}, has_touch=True, is_mobile=True, device_scale_factor=2); t = c.new_page(); t.set_default_timeout(300000); t.on('pageerror', lambda e: print('ERROR', e)); d = c.new_cdp_session(t)
    d.send('Network.enable'); d.send('Network.emulateNetworkConditions', dict(offline=False, latency=150, downloadThroughput=mbit*1e6/8, uploadThroughput=5e5)); d.send('Emulation.setCPUThrottlingRate', dict(rate=float(os.environ.get('SLOW', 4))))
    t.add_init_script("""window.__p = {}; new PerformanceObserver(l => { for (const e of l.getEntries()) __p[e.name] = e.startTime }).observe({ type: 'paint', buffered: true }); new PerformanceObserver(l => { for (const e of l.getEntries()) __p['largest ' + (e.url ? 'picture' : 'words')] ??= e.startTime }).observe({ type: 'largest-contentful-paint', buffered: true })
      const w = setInterval(() => { const b = document.body; if (!b) return; const u = getComputedStyle(document.getElementById('poster') || b).backgroundImage; if (u.startsWith('url') && !__p.still) __p.still = performance.now(); if (!b.classList.contains('boot') && document.getElementById('foot') && !__p.buttons) __p.buttons = performance.now(); if (b.classList.contains('full') && !__p.live) { __p.live = performance.now(); clearInterval(w) } }, 50)""")
    t0 = time.time(); t.goto(f'http://127.0.0.1:{srv.server_port}/{page.name}', wait_until='commit')
    for s in at:
        t.wait_for_timeout(max(0, 1000*(s-(time.time()-t0)))); t.screenshot(path=out/f'at-{s:g}s.png'); print(f'{s:g} s:', t.evaluate("(document.getElementById('come') || {}).innerText || ''").replace('\n', ' '), flush=True)
    while time.time()-t0 < UNTIL and not t.evaluate('!!__p.live'): t.wait_for_timeout(500)
    print(f'{mbit:g} Mbit/s, processor {os.environ.get("SLOW", 4)} times slower:', ', '.join(f'{k} {v/1000:.1f} s' for k, v in sorted(t.evaluate('__p').items(), key=lambda q: q[1]))); t.screenshot(path=out/'last.png'); b.close()
