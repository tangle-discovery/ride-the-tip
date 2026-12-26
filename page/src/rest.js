// Long work in slices. In a worker nothing waits for it and rest() is nothing; inside the page (DISCO) it gives way to the picture every 7 ms.
let from = 0; const ch = DISCO ? new MessageChannel() : null, wait = []
if (DISCO) ch.port1.onmessage = () => { const f = wait.shift(); from = performance.now(); if (f) f() }
export const rest = () => DISCO && performance.now() - from > 7 ? new Promise(ok => { wait.push(ok); setTimeout(() => ch.port2.postMessage(0), 0) }) : null
export const begin = () => { if (DISCO) from = performance.now() }
// messages one after another, also when one of them takes several slices
export const inTurn = one => { const Q = []; let on = false; return async e => { Q.push(e); if (on) return; on = true; begin(); while (Q.length) { try { await one(Q.shift()) } catch (err) { console.error('in the background', err) } } on = false } }
