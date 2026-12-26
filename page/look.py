"""One browser, many pictures: crew/slot python page/look.py OUT W H PHONE. Within four minutes it takes orders from OUT/*.do, one after the other: each holds the body of a javascript function (a = the app, L = the view); "reload" loads the page anew; a first line "//size W H" gives the window that size.
OUT/NAME.png is the picture after it, OUT/log.txt what it said."""
import sys, os, time, pathlib, shutil, base64
from playwright.sync_api import sync_playwright
out = pathlib.Path(sys.argv[1]); out.mkdir(parents=True, exist_ok=True); W, H, ph = int(sys.argv[2]), int(sys.argv[3]), sys.argv[4] == '1'; T = float(sys.argv[5]) if len(sys.argv) > 5 else 215
page = pathlib.Path(os.environ.get('PAGE') or pathlib.Path(__file__).resolve().parent/'index.html'); t0 = time.time(); log = open(out/'log.txt', 'w')
def say(*a): print(round(time.time()-t0, 1), *a, file=log, flush=True)
BEGIN = """async () => { const a = __app; window.shot = async (n = 1) => { for (let i = 0; i < n; i++) { await a.sim.step(.05); a.full.frame(.05, .05); a.hud.update(.2, .05) } a.renderer.getContext().finish(); document.body.classList.add('moving', 'full') }
  const f = await a.build(); if (!f) return 'no scene'; const T = [performance.now()], tick = () => { a.renderer.getContext().finish(); const p = new Uint8Array(4), g = a.renderer.getContext(); g.readPixels(0, 0, 1, 1, g.RGBA, g.UNSIGNED_BYTE, p); T.push(performance.now()) }; await a.crew.start(); T.push(performance.now()); a.show()
  const m = a.crew.mesh; f.frame(0, 0); tick(); await shot(1); tick(); return JSON.stringify({ load_first_second: T.slice(1).map((x, i) => Math.round(x - T[i])), tris: a.crew.tris, drawn: a.crew.drawn, calls: a.renderer.info.render.calls, min: a.crew.min }) }"""
with sync_playwright() as pw:
    b = pw.chromium.launch(executable_path=os.environ.get('CHROME') or shutil.which('chromium') or '/nix/profile/bin/chromium', args=['--no-sandbox', '--allow-file-access-from-files', *(os.environ.get('CHROME_GL') or '--use-gl=angle --use-angle=swiftshader --enable-unsafe-swiftshader').split()])
    c = b.new_context(viewport={'width': W, 'height': H}, has_touch=ph, is_mobile=ph, device_scale_factor=1, offline=True); t = c.new_page(); t.set_default_timeout(210000)
    t.on('pageerror', lambda e: say('ERROR', str(e)[:1500])); t.on('console', lambda m: m.type in ('error', 'warning') and 'GPU stall' not in m.text and say('CONSOLE', m.text[:2500]))
    def begin():
        t.goto(page.as_uri()+'?halt=1&dpr=1&'+(sys.argv[6] if len(sys.argv) > 6 else 'tris=90000&px=70&flat=1&noaa=1')); t.wait_for_function('window.__app && __app.sim.state.time >= 0 && __app.sim.geo'); say('ready')
        try: say('open', t.evaluate(BEGIN)); t.screenshot(path=out/'open.png')
        except Exception as e: say('open FAILED', str(e)[:900])
    begin(); done = set()
    while time.time()-t0 < T:
        q = [f for f in sorted(out.glob('*.do')) if f.name not in done]
        if not q: time.sleep(.3); continue
        f = q[0]; js = f.read_text(); done.add(f.name); n = f.stem
        if js.strip() == 'quit': break
        if js.strip() == 'reload': say('--- reload'); begin(); continue
        if js.startswith('//size '): w, h = map(int, js.split('\n')[0].split()[1:3]); t.set_viewport_size({'width': w, 'height': h}); t.wait_for_timeout(300)
        try: r = t.evaluate(f"async () => {{ const a = __app, L = a.look, c = a.crew; const t0 = performance.now(); const r = await (async () => {{ {js} }})(); await shot(1); return JSON.stringify([r, c.tris, c.drawn, +c.min.toFixed(2), Math.round(performance.now() - t0)]) }}"); t.wait_for_timeout(150)
        except Exception as e: say(n, 'FAILED', str(e)[:900]); continue
        say(n, 'did', (r or '')[:2500])
        if '"data:image/webp;base64,' in (r or ''): (out/f'{n}.webp').write_bytes(base64.b64decode(r.split('base64,')[1].split('"')[0])); r = 'saved'
        try: t.screenshot(path=out/f'{n}.png', timeout=90000); say(n, 'picture')
        except Exception as e: say(n, 'FAILED', str(e)[:900])
    b.close(); say('end')
