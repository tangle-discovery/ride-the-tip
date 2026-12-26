// Runs before anything else has arrived: says how much of the page is here, and keeps a touch that comes too early. page/build.mjs puts in how many letters there are to come.
const all = TOTAL, body = document.body, line = document.getElementById('come'); let most = 0
line.hidden = false; window.__early = null
const t = setInterval(() => { let n = 0; for (const id of ['d', 'f', 'x', 'g']) { const e = document.getElementById(id); if (e) for (let c = e.firstChild; c; c = c.nextSibling) n += c.length }
  most = Math.max(most, Math.min(99, Math.round(100 * n / all))); line.firstChild.data = most < 99 ? 'The live machine is on its way: ' : 'It is here, and is being put together: '; line.querySelector('b').textContent = most + ' %'; line.style.setProperty('--p', most + '%'); if (body.classList.contains('full')) clearInterval(t) }, 250)
document.addEventListener('click', e => { if (body.classList.contains('boot') && e.target.closest && e.target.closest('#limits,#wrong')) { window.__early = e.target.closest('#wrong') ? 'wrong' : 'limits'; e.target.textContent = 'The list opens as soon as it is here' } }, true)
