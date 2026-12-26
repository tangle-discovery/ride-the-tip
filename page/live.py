#!/usr/bin/env python
"""How the page behaves left alone: seconds until something real moves, frames a second, longest hold of the main thread; with a graphics card also each view: frames a second and what one frame costs. python page/live.py [phone]
CHROME and CHROME_GL name another browser and its graphics switches."""
import json, os, pathlib, shutil, sys, time
from playwright.sync_api import sync_playwright
ph = 'phone' in sys.argv; page = pathlib.Path(os.environ.get('PAGE') or pathlib.Path(__file__).resolve().parent / 'index.html')
with sync_playwright() as pw:
    b = pw.chromium.launch(executable_path=os.environ.get('CHROME') or shutil.which('chromium') or '/nix/profile/bin/chromium', args=['--no-sandbox', *(os.environ.get('CHROME_GL') or '--use-gl=angle --use-angle=swiftshader --enable-unsafe-swiftshader').split()])
    c = b.new_context(viewport={'width': 390, 'height': 844} if ph else {'width': 1440, 'height': 900}, has_touch=ph, is_mobile=ph, offline=True); t = c.new_page(); t.on('pageerror', lambda e: print('ERROR', e))
    t.add_init_script("""window.__m = { long: 0, n: 0, first: 0 }; new PerformanceObserver(l => { for (const e of l.getEntries()) __m.long = Math.max(__m.long, e.duration) }).observe({ type: 'longtask', buffered: true });
      const w = setInterval(() => { if (document.body && document.body.classList.contains('moving')) { __m.first = performance.now(); clearInterval(w); const f = __app.frame; __app.frame = d => { __m.n++; f(d) }; __m.t = performance.now(); __m.s = __app.sim.state.time } }, 10)""")
    t.goto(page.as_uri()); t.wait_for_timeout(12000)
    r = t.evaluate("() => ({ moving_after_s: __m.first / 1000, frames_per_s: __m.n / (performance.now() - __m.t) * 1000, sim_s_per_s: (__app.sim.state.time - __m.s) / (performance.now() - __m.t) * 1000, longest_task_ms: __m.long, gpu_test_ms: __app.gpu, full_scene: !!(__app.full && __app.full.shown), canvas: __app.liteDpr })")
    print(json.dumps({k: round(v, 2) if isinstance(v, float) else v for k, v in r.items()}), 'load', os.getloadavg()[0]); print('graphics:', t.evaluate("() => { const g = __app.renderer.getContext(), e = g.getExtension('WEBGL_debug_renderer_info'); return e ? g.getParameter(e.UNMASKED_RENDERER_WEBGL) : '?' }"))
    if r['full_scene']:
        for name, go in (('whole machine', ''), ('cut open', "document.querySelector('[data-v=cut]').click()"), ('taken apart, on the way', "document.querySelector('[data-v=apart]').click(); __app.look.f.play = 0; __app.look.f.gy = __app.look.film ? __app.look.film.n * .45 : 0"), ('moving through the steps', "__app.look.f.gy = __app.look.film.n; const T = setInterval(() => { __app.look.f.gy = Math.max(0, __app.look.f.gy - .05) }, 30); setTimeout(() => clearInterval(T), 7000)"), ('the machine house in pieces', "__app.look.openUp('nac'); setTimeout(() => { __app.look.f.gy = __app.look.film.n }, 1500)"), ('running', "document.querySelector('[data-v=run]').click()"), ('its beat', "const b = document.querySelector('[data-v=beat]'); if (!b.hidden) b.click()")):
            t.evaluate('() => { ' + go + ' }'); t.wait_for_timeout(3500)
            q = t.evaluate("""async () => { const n = __m.n, s = performance.now(); let worst = 0, l = s; await new Promise(d => { const f = () => { const q = performance.now(); worst = Math.max(worst, q - l); l = q; q - s > 3000 ? d() : requestAnimationFrame(f) }; f() }); const fps = (__m.n - n) / (performance.now() - s) * 1000, g = __app.renderer.getContext(), p = new Uint8Array(4); let ms = 0; for (let i = 0; i < 20; i++) { const a = performance.now(); __app.full.frame(.001, 0); g.readPixels(0, 0, 1, 1, g.RGBA, g.UNSIGNED_BYTE, p); ms += (performance.now() - a) / 20 }
              return [fps.toFixed(1), worst.toFixed(0), ms.toFixed(1), __app.crew.tris, __app.renderer.info.render.calls, __app.renderer.domElement.width + 'x' + __app.renderer.domElement.height] }""")
            print(f"{name:26} {q[0]} frames a second, longest gap {q[1]} ms, one frame {q[2]} ms, {q[3]:,} triangles, {q[4]} calls, {q[5]}")
    b.close()
