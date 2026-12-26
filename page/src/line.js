// The load path itself is the way to move: a line as thick as the bending moment it is carrying at this instant.
import { S } from './stations.js'
export function makeLine(app, h) {
  const nav = document.getElementById('line'), c = document.getElementById('lc'), x = c.getContext('2d'), bead = document.getElementById('bead'), names = document.getElementById('names'); let W = 0, H = 0, R = 1, drag = false, y0 = 0, y1 = 0, acc = 0
  names.innerHTML = S.map(s => `<li>${s.name}</li>`).join(''); const li = [...names.children]
  const Y = s => y0 + (y1 - y0) * s / (S.length - 1), M = new Float32Array(S.length)
  const at = e => { const r = nav.getBoundingClientRect(); return Math.max(0, Math.min(S.length - 1, (e.clientY - r.top - y0) / (y1 - y0) * (S.length - 1))) }
  nav.addEventListener('pointerdown', e => { drag = true; nav.setPointerCapture(e.pointerId); nav.classList.add('drag'); h.go(at(e)); e.preventDefault(); bead.focus({ preventScroll: true }) })
  nav.addEventListener('pointermove', e => { if (drag) h.go(at(e)) })
  const end = () => { if (!drag) return; drag = false; nav.classList.remove('drag'); h.go(Math.round(app.goal)) }; nav.addEventListener('pointerup', end); nav.addEventListener('pointercancel', end)
  bead.addEventListener('keydown', e => { if (e.key === 'Home') h.go(0); else if (e.key === 'End') h.go(S.length - 1) })
  return {
    place(i) { li.forEach((l, k) => { l.classList.toggle('on', k === i); l.classList.toggle('near', Math.abs(k - i) === 1) }); bead.setAttribute('aria-valuenow', i); bead.setAttribute('aria-valuetext', S[i].name) },
    size() { R = Math.min(2, devicePixelRatio || 1); const r = nav.getBoundingClientRect(); W = r.width; H = r.height; c.width = W * R; c.height = H * R; y0 = innerWidth < 720 ? 74 : 46; y1 = H - (innerWidth < 720 ? 26 : 46); li.forEach((l, i) => { l.style.top = Y(i) + 'px' }); acc = 1 },
    update(dt) { acc += dt; if (acc < .05 || !W) return; acc = 0; const s = app.sim.state, r = Math.hypot(s.rootFlap[0], s.rootEdge[0]) / 1e6
      const v = [0, 0, r * .22, r, r, r * .8, Math.hypot(s.thrust / 1e6 * 9, s.torque / 1e6), s.torque / 1e6, s.thrust / 1e6 * 14, s.towerBaseM / 1e6, s.towerBaseM / 1e6 + s.thrust / 1e6 * 15, s.mudM / 1e6]; for (let i = 0; i < v.length; i++) M[i] += (v[i] - M[i]) * .35
      x.setTransform(R, 0, 0, R, 0, 0); x.clearRect(0, 0, W, H); const cx = W - (innerWidth < 720 ? 24 : 34), wd = i => .8 + 1.05 * Math.sqrt(Math.max(0, M[i])) * .5, bend = i => { const k = Math.max(0, 1 - i / 3); return -(s.tip[0].flap - 4) * .55 * k * k }
      x.beginPath(); const n = 66; for (let q = 0; q <= n; q++) { const f = q / n * (S.length - 1), i = Math.min(S.length - 2, f | 0), u = f - i, k = u * u * (3 - 2 * u); x.lineTo(cx + bend(f) - (wd(i) * (1 - k) + wd(i + 1) * k), Y(f)) } for (let q = n; q >= 0; q--) { const f = q / n * (S.length - 1), i = Math.min(S.length - 2, f | 0), u = f - i, k = u * u * (3 - 2 * u); x.lineTo(cx + bend(f) + (wd(i) * (1 - k) + wd(i + 1) * k), Y(f)) }
      x.fillStyle = 'rgba(236,238,233,.94)'; x.fill()
      x.fillStyle = 'rgba(12,26,32,.85)'; for (let i = 0; i < S.length; i++) { x.beginPath(); x.arc(cx + bend(i), Y(i), i ? 1.7 : 1.2, 0, 7); x.fill() }
      const y = Y(app.s), bx = cx + bend(app.s); x.beginPath(); x.arc(bx, y, 11, 0, 7); x.fillStyle = '#f6bd0a'; x.fill(); x.lineWidth = 3; x.strokeStyle = '#14181a'; x.stroke(); bead.style.top = y + 'px' }
  }
}
