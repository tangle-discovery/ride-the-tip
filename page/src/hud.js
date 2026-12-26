// The words, numbers and controls. Every number carries its kind in its underline and in words when opened.
import { S } from './stations.js'
import { makeLine } from './line.js'
import { coastSheet, curvesSheet, misses } from './sheets.js'
import { makeNotes } from './notes.js'
import { makeRemake } from './remake.js'
import { wh } from './year.js'
import { makeActs } from './acts.js'
const $ = id => document.getElementById(id)
import { esc, plain, turn } from './text.js'
import { makeMark } from './mark.js'
const web = s => esc(s).replace(/https?:\/\/[^\s,;)]+/g, u => `<a href="${u}" target="_blank" rel="noopener">${u}</a>`) // with the names of our files: that is what is asked for here
const link = s => esc(plain(s)).replace(/https?:\/\/[^\s,;)]+/g, u => `<a href="${u}" target="_blank" rel="noopener">${u}</a>`)
const D = 180 / Math.PI, RPM = 30 / Math.PI
const LIVE = 'Worked out in this page as you watch'

// live values: how to read them, and where they come from
const V = {
  power: { label: 'Electrical power', unit: 'MW', get: s => (s.power / 1e6).toFixed(1), src: LIVE + ': ' },
  wind: { label: 'Wind at the hub', unit: 'm/s', get: s => s.windHub.toFixed(1), src: LIVE + ': Mann turbulence box carried by the mean wind (sim/wind.js)' },
  speed: { label: 'Tip speed', unit: 'km/h', get: (s, a) => (Math.abs(s.tip[0].speed) * (a.wreck.active ? 0 : 1) * 3.6).toFixed(0), src: LIVE + ': rotor speed × radius (121 m at full size) × cos 4° cone' },
  height: { label: 'Height over the ground or sea', unit: 'm', get: (s, a) => a.sim.world(0, 49, 2).toFixed(0), src: LIVE + ': deflected position of the tip of blade 1' },
  bend: { label: 'Tip bent by', unit: 'm', get: s => s.tip[0].flap.toFixed(1), src: LIVE + ': four bending modes per blade, from the published stiffness and mass, with the twist the load puts into the blade' },
  rootM: { label: 'Bending at the root', unit: 'MNm', get: s => (Math.hypot(s.rootFlap[0], s.rootEdge[0]) / 1e6).toFixed(0), src: LIVE + ': sum of air, weight and inertia forces along blade 1 about its root' },
  strain: { label: 'Worst strain in the carbon', unit: '%', get: s => (s.strain * 100).toFixed(2), src: LIVE + ': bending moment × half thickness ÷ flapwise stiffness; the published failure strain of the carbon in compression is 0.91 %' },
  strainAt: { label: 'and it is this far out', unit: 'm', get: s => (s.strainAt || 0).toFixed(0), src: LIVE + ': station with the greatest spar-cap strain' },
  pitch: { label: 'Blade pitch', unit: '°', get: s => (s.pitch[0] * D).toFixed(1), src: LIVE + ': the pitch actuator, following the published controller gains' },
  pitchRate: { label: 'Turning at', unit: '°/s', get: s => (s.pitchRate * D).toFixed(2), src: LIVE + ': pitch actuator rate; the published limit is 2 °/s' },
  thrust: { label: 'Thrust', unit: 'MN', get: s => (s.thrust / 1e6).toFixed(2), src: LIVE + ': blade element momentum with a dynamic wake' },
  torque: { label: 'Torque across the gap', unit: 'MNm', get: s => (s.torque / 1e6).toFixed(1), src: LIVE + ': published torque control' },
  rpm: { label: 'Rotor speed', unit: 'rpm', get: s => (s.omega * RPM).toFixed(2), src: LIVE },
  freq: { label: 'Current alternates at', unit: 'Hz', get: s => (Math.abs(s.omega) / 6.28318 * 100).toFixed(1), src: LIVE + ': rotor speed × 100 pole pairs (200 poles, published generator)' },
  towerM: { label: 'Bending at the tower base', unit: 'MNm', get: s => (s.towerBaseM / 1e6).toFixed(0), src: LIVE + ': tower and pile bending modes with thrust, weight, wind and waves' },
  mudM: { label: 'Bending at the sea bed', unit: 'MNm', get: s => (s.mudM / 1e6).toFixed(0), src: LIVE + ': same model, at 30 m below the sea. The pile is held rigidly there, as in the published OpenFAST deck; real soil gives.' },
  sway: { label: 'Tower top moves', unit: 'm', get: s => Math.hypot(s.towerTop[0], s.towerTop[1]).toFixed(2), src: LIVE },
  wave: { label: 'Sea level at the pile', unit: 'm', get: (s, a) => a.sim.elevation(0).toFixed(1), src: LIVE + ': 36 wave components from a JONSWAP spectrum with random phases' },
  clear: { label: 'Smallest gap at the last pass', unit: 'm', get: s => s.minClearance > 90 ? '–' : s.minClearance.toFixed(1), src: LIVE + ': smallest gap between the tower wall and any part of the outer half of the blade, at the last pass' }
}
V.year = { label: 'Energy in a year, ready to run 95 % of the time (assumed)', unit: '', get: (s, a) => a.year ? wh(a.year).join(' ') : '(adding up)', src: 'sim/turbine.js and yearEnergy() in sim/remix.js: this machine run in twelve steady winds and added up over a Weibull year, ready to run 95 % of the time (our assumption). The wind starts as at the site that comes with the reference turbine, {{site.mean}} m/s on average, and you can change it. Losses in cables and behind other turbines are left out.' }
V.twist = { label: 'The load turns the tip by', unit: '°', get: s => Math.abs((s.twist || 0) * D).toFixed(1), src: LIVE + ': the twisting moment of air and weight about the pitch axis, divided by the published torsion stiffness and added up from the root to the tip of blade 1' }
V.stW = { label: 'Worst bending at a blade root so far', unit: 'MNm', get: (s, a) => (a.acts.worst() / 1e6).toFixed(0), src: LIVE + ': the largest of all blades since the sixth second of this storm, which rises from 30 to 50 m/s: 11 % turbulence. Much of a blade standing flat is stalled, where our air forces are rough. Two minutes in three winds: frontier/craft_storm.json' }
V.stF = { label: 'The same, blades edge on and rotor locked, after the same time', unit: 'MNm', get: (s, a) => (a.acts.worst('edge') / 1e6).toFixed(0), src: LIVE + ': kept from when the blades stood edge on and locked; the wind is the same, second by second. One wind only: over three winds of two minutes, locked and drifting came out even for the blade (frontier/craft_storm.json)' }
V.stL = { label: 'Most the lock has had to hold', unit: 'MNm', get: (s, a) => (a.acts.held() / 1e6).toFixed(0), src: LIVE + ': largest torque of the wind on the locked rotor, blades edge on, after the same time' }
V.eM = { label: 'Bending at the tower base at that moment', unit: 'MNm', get: (s, a) => a.hand.eased ? (a.hand.eased.M / 1e6).toFixed(0) : '', src: LIVE + ': the largest since the last gust had passed' }
V.eU = { label: 'Wind over the whole rotor at that moment', unit: 'm/s', get: (s, a) => a.hand.eased ? a.hand.eased.u.toFixed(1) : '', src: LIVE + ': mean of sixteen places on the disc. In 30 worst moments at 14 m/s, the wind over the rotor was below its mean in 93 % (validation/worst_wind.json)' }
V.eS = { label: 'Watched for', unit: 'seconds', get: (s, a) => a.hand.eased ? a.hand.eased.s.toFixed(0) : '', src: LIVE + ': since the last gust had passed' }
V.tA = { label: 'Most bending at the tower base, calm filled in', unit: 'MNm', get: (s, a) => (a.sim.tYou / 1e6).toFixed(a.sim.scale < .5 ? 1 : 0), src: LIVE + ': the same gust with the drop at its front replaced by no change' }
V.tB = { label: 'Most bending at the tower base, with the calm', unit: 'MNm', get: (s, a) => (a.sim.tGhost / 1e6).toFixed(a.sim.scale < .5 ? 1 : 0), src: LIVE + ': a second machine beside it, in the gust as IEC 61400-1 writes it, which begins with a drop' }
V.tP = { label: 'Share that came from the calm before the gust', unit: '%', get: (s, a) => (100 * (1 - a.sim.tYou / Math.max(1, a.sim.tGhost))).toFixed(0), src: LIVE + ': one minus the first number over the second. The measured average of large gusts has no such drop: frontier/lull-prior.md' }
V.turn = { label: 'One turn takes', unit: '', get: s => turn(s.omega), src: LIVE + ': 2π ÷ rotor speed' }
V.soon = { label: 'Until it runs at full power', unit: 's', get: (s, a) => Math.max(1, Math.ceil((a.D.soon - s.time) / 4)).toString(), src: 'Our simulation of the machine: from standstill, in this wind, it reaches full power after about {{start.s}} seconds; the page shows them four times faster.' }
V.mean = { label: 'Average wind', unit: 'm/s', get: (s, a) => a.sim.options.U.toFixed(0), src: 'You set it. The wind at the hub goes up and down round this average.' }
V.peak = { label: 'Most a blade tip was bent back in this gust', unit: 'm', get: (s, a) => (a.look.run.peak || 0).toFixed(1), src: LIVE + ': the largest of all blades since the gust set off' }
V.std = { label: 'The gust in the design standard', unit: 'm/s', get: (s, a) => a.hand.standard().toFixed(1), src: 'sim/turbine.js, designGust(): the extreme operating gust formula of IEC 61400-1 for this rotor, class IB, at this wind speed. The formula is quoted from the standard; the standard itself is not free to read.' }
V.gust = { label: 'Gust on its way', unit: 'm/s', get: (s, a) => a.sim.gust.A.toFixed(1), src: LIVE + ': extreme operating gust shape of IEC 61400-1, 10.5 s long, carried by the mean wind; the blades and the streaks both feel it' }
V.left = { label: 'Time until it lands', unit: 's', get: (s, a) => Math.max(0, Math.ceil(a.hand.gustIn())).toString(), src: LIVE }
V.est = { label: 'The wind the controller believes in', unit: 'm/s', get: (s, a) => (a.sim.held ? a.sim.ghost.windEst : s.windEst).toFixed(1), src: 'sim/rosco.js: the wind estimator of the published controller, ROSCO. It is told rotor speed, torque and pitch, never the wind, and works the wind out from them. So it learns of a gust only after the rotor has.' }
V.mine = { label: 'Your greatest bend', unit: 'm', get: (s, a) => a.hand.last ? a.hand.last.mine.toFixed(1) : '', src: LIVE + ': largest deflection of any blade tip from the moment you took hold until the gust had passed' }
V.theirs = { label: 'The controller’s greatest bend', unit: 'm', get: (s, a) => a.hand.last ? a.hand.last.ghost.toFixed(1) : '', src: 'sim/turbine.js, a second machine copied from yours at the moment you took hold and left to the published controller (sim/rosco.js), in the same wind; the worst of its blades' }
V.dE = { label: 'Difference in energy', unit: 'kWh', get: (s, a) => a.hand.last ? Math.abs(a.hand.last.e).toFixed(0) : '', src: 'sim/turbine.js: electrical power of both machines added up since you took hold' }
const AT = { wind: ['power', 'wind', 'clear'], tip: ['speed', 'height', 'bend'], spar: ['strain', 'bend'], studs: ['rootM', 'pitch'], pitch: ['pitch', 'pitchRate', 'rootM'], hub: ['thrust', 'rpm', 'rootM'], main: ['thrust', 'torque', 'rpm'], gen: ['torque', 'power', 'freq'], yaw: ['thrust', 'sway'], tower: ['towerM', 'sway'], water: ['wave', 'towerM'], bed: ['mudM', 'wave'] }

export function makeHud(app) {
  V.year.src += app.D.ref.loss ? ' Counted at the terminals of our own generator, whose losses are a sum by hand and whose cooling is not proven.' : ' The efficiency of the generator in it is that of the published machine; ours will give a little less.'
  V.power.src = LIVE + (app.D.ref.loss ? ': generator torque × rotor speed, less the losses of our own generator (a sum by hand, its cooling not proven), at its terminals: pumps, converter and transformer are not taken off' : `: generator torque × rotor speed × ${app.D.ref.controller.genEff.toFixed(4)}, the generator efficiency in the published controller file. This is the figure of the published machine; ours will give a little less.`)
  const kw = () => app.sim.scale < .3; Object.defineProperty(V.power, 'unit', { get: () => kw() ? 'kW' : 'MW' }); V.power.get = s => kw() ? (s.power / 1e3).toFixed(0) : (s.power / 1e6).toFixed(1); for (const [k, u, d] of [['thrust', 'MN', 1e6], ['torque', 'MNm', 1e6], ['rootM', 'MNm', 1e6], ['towerM', 'MNm', 1e6]]) { const g = V[k].get; Object.defineProperty(V[k], 'unit', { get: () => kw() ? u.replace('M', 'k') : u }); V[k].get = (s, a) => kw() ? (g({ ...s, thrust: s.thrust * 1e3, torque: s.torque * 1e3, towerBaseM: s.towerBaseM * 1e3, rootFlap: [s.rootFlap[0] * 1e3], rootEdge: [s.rootEdge[0] * 1e3] }, a)) : g(s, a) }
  const h = {}, st = () => app.sim.state, sheet = $('sheet'), num = (k, unit = true) => `<button class="n" data-k="computed" data-v="${k}"><span></span>${unit && V[k].unit ? (/^[°%]/.test(V[k].unit) ? '' : ' ') + `<small>${V[k].unit}</small>` : ''}</button>`
  h.claim = id => app.D.claims.find(c => c.id === id)
  h.cnum = (id, txt) => { const c = h.claim(id); return c ? `<button class="n" data-k="${c.kind}" data-c="${esc(id)}">${esc(txt ?? c.value)}${txt || !c.unit ? '' : ' ' + esc(c.unit)}</button>` : esc(txt ?? '') }
  const words = { published: 'Published', measured: 'Measured', computed: 'Calculated', assumed: 'Assumed' }, mean = { published: 'taken from a document you can open', measured: 'read from a photo, scan or data set, with its error', computed: 'worked out by one of our programs or by hand', assumed: 'our choice, with the reason' }
  h.open = (raw, o = {}) => { const html = o.nomark ? raw : raw.split(/( data-s="[^"]*")/).map((q, i) => i % 2 ? q : plain(q)).join(''), back = o.nomark && sheet.open ? [...sheet.childNodes] : null, at = sheet.scrollTop; if (back) sheet.replaceChildren(); sheet.innerHTML = `${back ? '<button class="btn goback">Back to where you were</button>' : ''}<button class="home">${app.look.on ? 'Close' : 'Back to the tip'}</button><div class="in"${o.nomark ? ' data-nomark' : ''}${o.w ? ` data-w="${o.w}" data-s="${esc(o.s)}"` : ''}>${html}</div>`; if (back) sheet.querySelector('.goback').onclick = () => { sheet.replaceChildren(...back); sheet.scrollTop = at }; if (!sheet.open) sheet.showModal(); sheet.scrollTop = 0; const c = sheet.querySelector('.close'); c && c.focus() }; app.setSlow = v => slow(v)
  h.head = t => `<header><h2>${t}</h2><button class="btn close">Close</button></header>`
  sheet.addEventListener('click', e => { if (e.target.closest('.towrong')) h.wrong(); else if (e.target.closest('.home')) h.home(); else if (e.target === sheet || e.target.closest('.close')) sheet.close() })
  h.home = () => { if (app.look.on && sheet.open) return sheet.close(); if (app.look.on) app.look.leave(); if (sheet.open) sheet.close(); if (app.wreck.active || st().broken) h.rebuild(); else if (app.expose) expose(false); else if (place === 2 && app.camFrom === 'whole') app.toWhole(); else h.go(1); $('ov').focus({ preventScroll: true }) }
  const source = (label, val, unit, kind, src, note, line) => h.open(`${h.head(esc(label))}<div class="val">${esc(val)} ${esc(unit || '')}</div><p><span class="kind">${words[kind]}</span>: ${mean[kind]}.</p>${line ? `<blockquote>${esc(line)}</blockquote><p>${web(src)}</p>` : `<p>${link(src)}</p>`}${note ? `<p>${link(note)}</p>` : ''}<h3>How to read the underlines</h3><p><span class="n" data-k="published">Solid</span> is published, <span class="n" data-k="measured">double</span> is measured, <span class="n" data-k="computed">dashed</span> is calculated, <span class="n" data-k="assumed">dotted</span> is assumed.</p>`, { nomark: true })
  setTimeout(() => { h.marks = makeMark(app, h) })
  h.source = source; document.addEventListener('click', e => { const n = e.target.closest('button.n'); if (!n) return; if (n.dataset.v) { const v = V[n.dataset.v]; source(v.label, v.get(st(), app), v.unit, 'computed', v.src) } else if (n.dataset.c) { const c = h.claim(n.dataset.c); source(c.label, c.value, c.unit, c.kind, c.source, c.note) } })

  // what all of it stands on: said once, with the counts of crew/facts
  const ground = () => { const n = app.D.kinds, f = v => (v || 0).toLocaleString('en'); return `<div data-w="computed" data-s="Counted by crew/facts.py over every kind of part in the drawing."><p><b>Nothing here has been built.</b> No engineer has signed any of it.</p><h3>Calculated</h3><p>Every weight, load and life is a sum on a drawing, and so is the running machine you see. ${n ? `Of the ${f(n['load computed'] + n['load by eye'])} kinds of parts that carry load, ${f(n['load computed'])} have a sum of their own. The other ${f(n['load by eye'])} are sized by eye, and say so when you ask how big they are.` : ''}</p><h3>Assumed</h3><p>${n ? `Of ${f(n.all)} kinds of parts, ${f(n.published)} take their main size from the published turbine or from a standard, and ${f(n.computed)} from a sum of ours. We chose the size of the other ${f(n.assumed)}.` : 'Most sizes are our own choice.'}${n && n.measured ? '' : ' We never measured a real part.'}</p>${n && n.why ? `<h3>Reasons</h3><p>We show a reason only where a test, a sum or a source that we opened stands beside it. Most parts have none, and then we say nothing.</p>` : ''}<h3>From memory</h3><p>Some of the steel curves and safety factors were written down from memory, without the book open.</p></div>` }
  h.limits = () => h.open(`${h.head('What we know is not right')}${ground()}<p><button class="btn towrong">What we got wrong</button></p><h3 class="big">The faults</h3><p>They are ours, and we know them. Each one is also written at the part it belongs to. The next version is being worked on, with a new head, a wider air gap and thicker walls.</p>${(app.D.limits_ || []).map(l => `<h3>${esc(l.title)}</h3><p>${esc(l.text)}</p>`).join('')}${misses(app)}${app.D.misses ? '' : `<h3 class="big">Heavier than published</h3><p>We took the size from a published turbine and drew the parts ourselves. These weigh more or less than its authors say.</p>${(app.D.beside || []).map(l => `<p>${esc(l.text)}</p>`).join('')}`}`); $('limits').onclick = h.limits
  // what we said and took back, the ones that teach something
  h.wrong = () => { const W = app.D.wrong || []
    h.open(`${h.head('What we got wrong')}<p>We said these things and had to take them back. The newest come first.</p>${W.map(w => `<h3 data-w="computed" data-s="${esc(`Taken back. What stands today is kept in ${w.source}.`)}">${esc(w.title)}</h3><div data-w="computed" data-s="${esc(`What stands today is kept in ${w.source}. A figure that we took back is no longer kept as a result.`)}"><p><b>We said:</b> ${esc(w.said)}</p><p><b>What was wrong:</b> ${esc(w.wrong)}</p><p><b>Now:</b> ${esc(w.now)}</p></div>`).join('')}`) }; $('wrong').onclick = h.wrong
  // the sentence at the top is the instrument panel
  const forms = {
    hi0: () => `You are on the tip of a <span data-w="published" data-s="The published reference turbine: IEA-15-240-RWT, https://github.com/IEAWindSystems/IEA-15-240-RWT">${(117 * app.sim.scale).toFixed(0)} metre</span> blade.`,
    hi: `This tip is doing ${num('speed')}, ${num('height')} up.`,
    gust1: `A gust is coming, and it will bend this blade. <b>Pull the tip back.</b> That turns the blade out of the wind, so the gust bends it less.`,
    gustK: `A gust is coming, and it will bend this blade. <b>Hold the right arrow key.</b> That turns the blade out of the wind, so the gust bends it less.`,
    got: `Pull it back towards the dotted line.`,
    less: `It bends less. The blade turns to follow your hand.`,
    more: `That way it bends more.`,
    rise: `The wind is rising: ${num('wind')}.`,
    gust: `A bigger one: ${num('gust')}, here in ${num('left')}. The design standard asks for ${num('std')}.`,
    now: `<b>Pull now.</b> The wind drops in ${num('left')}, and then it comes. This turbine cannot look ahead. You can.`,
    again: `The same gust again: ${num('gust')}, here in ${num('left')}. Left alone, the controller lost its machine to it.`,
    gustS: `The next: ${num('gust')}, here in ${num('left')}.`,
    hold: `You hold the blade at ${num('pitch')}. The gust lands in ${num('left')}.`,
    lull: `First it drops. Then it comes.`,
    push: `That was the hardest the tower has been pushed in ${num('eS')}: ${num('eM')}. And the wind had just eased, to ${num('eU')}. In more wind than 11 m/s the controller spills, so less wind can push harder.`,
    ease: `Feel it ease off. The controller lays the blades flat to keep the power up, and the tower leans into the wind. Now the gust.`,
    still: `The same ${num('gust')} gust, but without the calm at its front. The blue machine still gets the calm. Watch the tower lean.`,
    calm: `In its calm the blue one lays its blades flat and leans into the wind.`,
    met: () => app.sim.tYou < .95 * app.sim.tGhost ? `The tower’s foot had to carry ${num('tA')} instead of ${num('tB')}. The calm before the gust did that.` : `The tower’s foot carried ${num('tA')}, and with the calm ${num('tB')}. On this machine the calm hardly matters.`,
    here: `Here it comes.`,
    land: `It is here: ${num('wind')}. The controller still believes in ${num('est')}.`,
    after: `The gust has gone by.`,
    twist: `The load has turned this tip ${num('twist')}, nose into the wind, so it catches less. No motor did that.`,
    win: `You held the worst bend to ${num('mine')}. The controller let it reach ${num('theirs')}: it cannot see a gust coming.`,
    winE: `You held the worst bend to ${num('mine')}, the controller ${num('theirs')}. And you made ${num('dE')} more.`,
    much: `You held the worst bend to ${num('mine')}, the controller ${num('theirs')}. But you turned so far that it made ${num('dE')} more. A little, early, is enough.`,
    lost: `Your worst bend was ${num('mine')}. The controller, in the same wind, held it to ${num('theirs')}.`,
    idle: `The worst bend was ${num('mine')}. You saw that gust coming. The controller cannot. <b>Take the next one yourself.</b>`,
    trip: `The rotor ran too fast, so the machine turned its blades edge on and stopped itself. Flutter is the danger here, and our model cannot show it.`,
    doubt: () => ({ sound: `The tip is past 45 % of the speed of sound. Our air forces are not made for that, so do not trust these numbers.`, bend: `The blade is bent past a fifth of its length. Our model is not made for that, so do not trust these numbers.` })[st().invalid] || `The air has let go of the blade. From here on, do not trust these numbers.`,
    kept: () => `<b>Your machine still stands.</b> Its worst bend was ${num('mine')}. The controller’s, in the same wind, does not: ${(app.sim.ghost.lost || (app.hand.last && app.hand.last.lost)) ? h.plainly(app.sim.ghost.lost || app.hand.last.lost) : ''}${app.hand.round === 2 && mk.plain() ? ` ${began()}In our own tries a hand saved the tower ${h.cnum('page.tries')}.` : ''}`,
    stop: `The wind is ${num('wind')} and the controller has given up on power. The blades stand at ${num('pitch')}, edge on, and the rotor drifts.`,
    storm: `The storm blows ${num('wind')} just now, ${num('mean')} on average. The blades stand edge on and the rotor only drifts: one turn takes ${num('turn')}.`,
    comes: `A gust is on its way: ${num('gust')} on top of the wind, here in ${num('left')}. The pale lines are the blades with no wind on them.`,
    dips: `Just before the gust the wind drops, to ${num('wind')}. Then it comes.`,
    hits: `The gust is here: ${num('wind')}. See the blades leave their pale lines.`,
    went: `The gust has gone by. It bent the blades back by ${num('peak')} at most.`,
    whole: `Making ${num('power')} from a ${num('wind')} wind, one turn in ${num('turn')}. Touch any part.`,
    begin: `Starting. The blades turn slowly into the wind and the rotor gathers speed: one turn takes ${num('turn')}. No power yet. Full power in about ${num('soon')}: time runs four times faster here.`,
    takes: `The rotor is quick enough. Now the generator takes hold: ${num('power')}, one turn in ${num('turn')}. Full power in about ${num('soon')}.`,
    stopping: `Emergency stop. The generator let go and the blades turn out of the wind: ${num('pitch')} now. One turn still takes ${num('turn')}.`,
    slowing: `The blades stand edge on and the rotor runs down: one turn takes ${num('turn')}. The wind blows on.`,
    drifts: `The rotor only drifts: one turn takes ${num('turn')}. The blades stand edge on, and the wind blows on.`,
    run: `Making ${num('power')} from a ${num('wind')} wind, blades pitched ${num('pitch')}. The last blade passed ${num('clear')} ahead of the tower wall.`,
    locked: `The rotor stands still, locked with this blade pointing up. The wind is ${num('wind')} and the tip sways ${num('bend')}.`,
    yawed: `Still locked, now 28° out of a ${num('wind')} wind.`,
    edge: `The storm blows ${num('wind')}. The rotor is locked, its blades edge on. Worst bending at a blade root so far: ${num('stW')}.`,
    flat: `Now the blades stand flat to it, still locked: ${num('stW')} at worst. Edge on, the same ${num('wind')} wind had made it ${num('stF')} by now. The air has let go of the whole blade here, and there our model is rough.`,
    drift: () => `The rotor drifts. Worst at a blade root so far: ${num('stW')}` + (acts.known('edge') ? `, locked it was ${num('stF')} by now. And nothing has to hold the ${num('stL')} that the lock held.` : '.'),
    quiet: `Slower and quieter: ${num('rpm')}, making ${num('power')}.`,
    broke: `The machine is broken. The physics stopped there; the fall you see is only drawn.`
  }
  let az0 = 0, was = -1, form = '', held = 0, cells = [], place = -1, tick = 0, moved = false
  const bind = (root, list) => root.querySelectorAll('[data-v]').forEach(b => list.push([b.firstElementChild, V[b.dataset.v], '']))
  let sayCells = [], numCells = []
  const line = makeLine(app, h)
  h.placeId = () => place < 0 ? '' : S[place].id; h.floor = () => innerWidth >= 720 || document.body.classList.contains('ride') ? innerHeight - 10 : $('plate').getBoundingClientRect().top; h.replace = () => { const p = place; if (p >= 0) setPlace(p) }
  const mk = makeRemake(app, h); h.mk = mk
  h.placeIndex = () => place; const acts = makeActs(app, h); app.acts = acts
  const notes = makeNotes(app, h); h.notes = notes
  h.go = i => { if (app.can && !app.expose && !app.wreck.active && !st().broken && Math.abs(i - 1) > .01 && i !== 2) return app.toWhole(); app.goal = Math.max(0, Math.min(app.sim.land ? 9 : S.length - 1, i)); app.ride.yaw = app.ride.tilt = 0; app.ride.zoom = 1; const to = Math.round(app.goal); if (to !== 1) app.hand.free(); if (to !== 1 && (to !== 2 || app.inside.none) && !app.byHand) app.need() }

  const setPlace = i => { place = i; const s = S[i]; document.body.classList.toggle('ride', s.id === 'tip'); $('place').textContent = s.name; $('home').textContent = i === 2 && app.can ? 'Out of the blade' : 'Back to the tip'; const last = i === (app.sim.land ? 9 : S.length - 1); $('next').innerHTML = !last ? `Follow the force:<br><b>${s.next}</b>` : `The force ends here:<br><b>back to the wind</b>`; const made = s.id === 'wind' && !acts.text(s.id) && mk.say(num); if (made) $('text').innerHTML = made; else $('text').textContent = acts.text(s.id) || (s.id === 'hub' && app.sim.B !== 3 ? 'The inside of the hub is drawn for three blades only, so a plain one stands here. What the blades do not cancel among themselves goes down the shaft.' : s.text)
    $('nums').innerHTML = AT[s.id].map(k => `<div><dt>${V[k].label}</dt><dd>${num(k)}</dd></div>`).join(''); numCells = []; bind($('nums'), numCells); bind($('text'), numCells); deeds(); line.place(i); if (i !== was) { if (s.id === 'hub' && acts.loose && notes.event('creak', 4)) ; else if (s.id !== 'tip') { if (!(acts.locked && notes.event('still ' + s.id)) && !notes.event(s.id)) notes.clear() } else if (!acts.locked) notes.clear() } was = i; tick = 1; h.layout() }
  const deeds = () => { const id = S[place].id, L = app.expose ? [['Back to daylight', () => expose(false)]] : [...(id === 'wind' ? [['What it makes in a year', () => coastSheet(app, h)], ['Same gust, without its calm', () => app.hand.still()]] : id === 'gen' ? [['How close are we?', () => curvesSheet(app, h)]] : []), ...acts.at(id), ...(id === 'wind' && !app.sim.land ? [['Write the ride in the air', () => expose(true)]] : [])]
    $('deeds').replaceChildren(...L.slice(0, 3).map(([t, f], k) => { const b = document.createElement('button'); b.textContent = t; b.onclick = f; if (k) b.className = 'two'; return b })) }
  h.layout = () => { document.documentElement.style.setProperty('--plate', (document.body.classList.contains('ride') ? (innerWidth < 720 ? 74 : 48) : innerWidth >= 720 ? innerHeight - $('plate').getBoundingClientRect().top - 26 : $('plate').offsetHeight) + 'px'); line.size() }
  h.free = () => { if ($('plate').offsetHeight === 0) return [0, 0]; if (innerWidth >= 720) return [innerWidth > 1100 ? 116 : 180, 0]; return [-29, -(($('plate').offsetHeight - 90) / 2)] }
  h.held = on => { document.body.classList.toggle('held', on); tick = 1 }
  $('home').onclick = () => h.home()
  $('next').onclick = () => h.go(place === (app.sim.land ? 9 : S.length - 1) ? 0 : Math.round(app.goal) + 1); $('in').onclick = () => h.go(2); $('out').onclick = () => app.toWhole()
  const expose = on => { app.expose = on ? 1 : 0; app.wx.dusk = on ? 1 : .12; app.wx.target = on ? 0 : null; h.go(on ? 0 : 1); if (on) { app.ride.saved = { ...app.ride.orbit }; Object.assign(app.ride.orbit, { a: .62, e: .02, d: 350 }) } else if (app.ride.saved) Object.assign(app.ride.orbit, app.ride.saved); deeds() }
  app.toWhole = () => { app.look.enter(); app.look.whole(); if (!(app.full && app.full.shown)) app.need() }; app.toInside = () => { app.camFrom = app.look.on ? 'whole' : ''; app.look.leave(); app.s = app.goal = 1; h.go(2) }; app.toTip = () => { app.camFrom = ''; app.look.leave(); h.go(1) }
  $('sound').onclick = () => { const on = app.sound.toggle(); $('sound').textContent = on ? 'Turn sound off' : 'Turn sound on'; $('sound').setAttribute('aria-pressed', on); if (on && S[place].id === 'tip' && !notes.open) notes.event('listen', 6); if (acts.loose) h.replace() }
  const slow = v => { app.slow = v > 0 ? v : app.slow === 1 ? .2 : 1; $('slow').textContent = app.slow === 1 ? 'Slow time' : 'Normal time'; $('slow').setAttribute('aria-pressed', app.slow !== 1) }
  $('slow').onclick = slow; if (app.reduced) slow()

  // looking and travelling: drag to look, scroll or arrow keys to follow the force
  const gl = $('ov'), P = new Map(), tip = () => Math.abs(app.goal - 1) < .02 && Math.abs(app.s - 1) < .3 && !app.wreck.active && !acts.locked; let pinch = 0, wheel = 0
  addEventListener('pointerdown', () => { app.keys = false }, true)
  gl.addEventListener('pointerdown', e => { if (app.look.on) return; P.set(e.pointerId, [e.clientX, e.clientY]); gl.setPointerCapture(e.pointerId); if (P.size === 1 && tip()) app.hand.grab(); if (P.size === 2) { const [a, b] = [...P.values()]; pinch = Math.hypot(a[0] - b[0], a[1] - b[1]) } })
  gl.addEventListener('pointermove', e => { const q = P.get(e.pointerId); if (!q) return; const dx = e.clientX - q[0], dy = e.clientY - q[1]; q[0] = e.clientX; q[1] = e.clientY; const r = app.ride
    if (app.hand.held) { app.hand.pull(dx, dy); return }
    if (P.size === 2) { const [a, b] = [...P.values()], d = Math.hypot(a[0] - b[0], a[1] - b[1]); r.zoom = Math.max(.35, Math.min(1.25, r.zoom * pinch / d)); pinch = d; return }
    const k = 60 / innerHeight * Math.PI / 180; if (app.goal < .5) { r.orbit.a -= dx * .005; r.orbit.e = Math.max(-.14, Math.min(1.2, r.orbit.e + dy * .004)) } else { r.yaw += dx * k * 1.4; r.tilt = Math.max(-1.3, Math.min(1.3, r.tilt + dy * k * 1.4)) } })
  const up = e => { P.delete(e.pointerId); if (!P.size) app.hand.free() }; gl.addEventListener('pointerup', up); gl.addEventListener('pointercancel', up)
  gl.addEventListener('wheel', e => { if (app.look.on) return; e.preventDefault(); if (e.ctrlKey) { app.ride.zoom = Math.max(.35, Math.min(1.25, app.ride.zoom * Math.exp(e.deltaY * .01))); return } wheel += e.deltaY; if (Math.abs(wheel) > 70 && Math.abs(app.goal - app.s) < .4) { h.go(Math.round(app.goal) + Math.sign(wheel)); wheel = 0 } }, { passive: false })
  addEventListener('keydown', e => { if (sheet.open || e.altKey || e.ctrlKey || e.metaKey) return; const inp = e.target.matches('input,select,textarea'); if (inp) return; const k = e.key, on = e.target.matches('button,a'); app.keys = true; if (app.look.on && k !== 'm' && k !== 't') { if (app.look.key(k)) e.preventDefault(); return }
    if (k === 'ArrowDown' || k === 'PageDown') { h.go(Math.round(app.goal) + 1); e.preventDefault() } else if (k === 'ArrowUp' || k === 'PageUp') { h.go(Math.round(app.goal) - 1); e.preventDefault() } else if ((k === 'ArrowLeft' || k === 'ArrowRight') && tip()) { app.hand.key(k === 'ArrowRight' ? 1 : -1, true); e.preventDefault() } else if (k === 'ArrowLeft') app.goal < .5 ? app.ride.orbit.a += .08 : app.ride.yaw += .08; else if (k === 'ArrowRight') app.goal < .5 ? app.ride.orbit.a -= .08 : app.ride.yaw -= .08
    else if (!on && k === 'm') $('sound').click(); else if (!on && k === 't') slow() })

  addEventListener('keyup', e => { if (e.key === 'ArrowLeft' || e.key === 'ArrowRight') app.hand.key(0, false) }); addEventListener('blur', () => app.hand.free())

  // failure, said plainly
  const M = v => (v / 1e6).toFixed(0), tower = b => /^tower/.test(b.part)
  const told = b => b.part === 'blade on tower' ? `Blade ${(/Blade (\d)/.exec(b.why) || [])[1] || ''} hit the tower.` : b.part === 'blade spar' ? `The blade broke ${(/(\d+) m/.exec(b.why) || [])[1] || ''} metres from its root.` : tower(b) ? (/(\d+) m/.test(b.why) ? `The tower wall buckled ${/(\d+) m/.exec(b.why)[1]} metres up.` : 'The tower folded at its base.') : b.why + '.'
  h.plainly = b => b.part === 'blade on tower' ? 'a blade hit the tower.' : b.part === 'blade spar' ? 'a blade broke.' : tower(b) ? (/(\d+) m/.test(b.why) ? `its tower wall buckled ${/(\d+) m/.exec(b.why)[1]} metres up.` : 'its tower folded at the base.') : 'it broke.'
  const detail = b => { const w = app.hand.used ? `The blades stood at ${(b.pitch * D).toFixed(1)}°, ${(b.time - app.hand.at).toFixed(0)} seconds after you took hold. ` : `The blades stood at ${(b.pitch * D).toFixed(1)}°. `, at = `The wind at the hub was ${b.wind.toFixed(1)} m/s. ${b.omega > 1.03 * 7.56 / app.sim.scale / RPM ? `The rotor turned too fast: one turn in ${turn(b.omega)}, and at full power it is meant to take ${turn(7.56 / app.sim.scale / RPM)}` : `One turn of the rotor took ${turn(b.omega)}`}. `
    if (b.part === 'blade on tower') return w + at + 'The blade bent until nothing was left between it and the tower wall.'
    if (b.part === 'blade spar') return w + at + `The carbon spar cap was squeezed by ${(b.value * 100).toFixed(2)} %. It crushes at ${(b.limit * 100).toFixed(2)} %.`
    if (tower(b)) return w + at + (/(\d+) m/.test(b.why) ? `The wall there buckles when it is bent with ${M(b.limit)} MNm, and that was reached.` : `The tower carried ${M(b.value)} MNm of bending at its base. It gives way at ${M(b.limit)}.`)
    return w + at + `${b.why}: ${b.value} against a limit of ${b.limit}.` }
  // when the hand began, counted from the first drop of the wind, beside what we tried ourselves (validation/lull_warning.json)
  const began = () => { const x = app.hand.late, W = app.D.warning; if (x == null || !app.hand.used || !W || !mk.plain() || app.hand.round !== 2 || x < -20 || x > 9) return ''; const s = Math.abs(x).toFixed(1); return `You began ${s} seconds ${x < 0 ? 'before' : 'after'} the wind first dropped. ` }
  const tried = () => { const W = app.D.warning; return `In our own tries a pull begun one second after the drop saved the tower ${W['1']} times, two seconds after ${W['2']}, three seconds after ${W['3']}.` }
  // the emergency stop is hard on this machine, and the ten winds of run/cases.mjs say how hard
  const stopped = b => { const q = app.D.stop; 
    if (!app.look.run.stopped || app.sim.options.U > 24) return ''; return 'You pressed the emergency stop, and it broke the machine. This is a fault that we found in this design as drawn, and we are curing it: a real turbine must survive that button.</p><details><summary>What happened, and how often</summary><p>The blades turn out of the wind, the push on the rotor turns round within seconds, and the tower springs back.' + (q ? ` What you saw is one wind. We also ran the same stop on its own, ${q.drawn[1]} times: at ${q.U} m/s with the grid lost and the blades turning out at ${q.rate}, the tower wall buckled in ${q.drawn[0]} of those ${q.drawn[1]} winds. The machine as first published, lighter on top, ${q.paper[0] ? `buckled in ${q.paper[0]} of ${q.paper[1]}` : `stood in all ${q.paper[1]}`}. These are sums on a drawing whose weights and walls still change.` : '') + '</p></details><p hidden>' }
  const failed = () => { const b = st().broken, el = $('broke'); app.hand.fell = app.hand.used ? -1 : app.hand.round; app.hand.free(); if (app.full && app.wreck.start) { app.wreck.start(b); if (app.s > .3 && app.fast) setTimeout(() => app.wreck.active && h.go(0), 900) } else { app.wreck.active = true; if (!app.byHand) app.need().then(() => { if (!st().broken || !app.wreck.start || app.wreck.fallen) return; app.wreck.start(b); h.go(0) }) } $('plate').hidden = true; document.body.classList.add('down'); notes.clear()
    el.innerHTML = `<h2>${esc(told(b))}</h2><p>${esc(detail(b))}</p>${st().modelValid && !app.hand.rough ? '' : `<p>${esc({ sound: 'The tip was past 45 % of the speed of sound, where our air forces stop being trustworthy.', stall: 'The air had let go of much of the blade, where our model is known to fail.', bend: 'The blade was bent past a fifth of its length, further than our model is made for.' }[st().invalid] || 'On the way the machine went past what our model is made for.')} Read these figures as rough.</p>`}<p>${app.sim.ghost.lost ? 'The controller’s machine broke too: ' + esc(h.plainly(app.sim.ghost.lost)) : app.look.on ? stopped(b) : app.hand.used ? 'In the same wind, the controller’s machine is still turning.' : 'Nobody had touched it: this was the controller’s own machine.'}${app.hand.round > 1 && app.sim.gust.A && !acts.locked ? ` The gust was ${app.sim.gust.A.toFixed(0)} m/s on top of the wind. The design standard asks for ${app.hand.standard().toFixed(1)}.` : ''}</p>${began() ? `<p>${esc(began() + tried())}</p>` : ''}<p>Worked out by our simulation of the machine. Blade flutter is not in the model; a real blade might have gone sooner.</p><button class="btn" id="again">Build it again</button>`; setTimeout(() => { if (app.wreck.active) { el.hidden = false; $('again').onclick = () => { if (app.look.on) app.look.act('start0'); else h.rebuild() }; $('again').focus(); notes.event('broken ' + b.part) } }, app.reduced ? 0 : 1500) }
  h.rebuild = to => { acts.reset(); if (app.wreck.clear) app.wreck.clear(); app.wreck.active = false; $('broke').hidden = true; $('plate').hidden = false; document.body.classList.remove('down'); app.wx.U = 11; if (app.hand.round > 2) app.hand.round = -1; app.sim.fresh({ U: app.wx.U, TI: .10, Hs: app.sim.land ? 0 : 2.2, Tp: 8, azimuth0: 1.6, gust: null, settled: true, ...acts.RUN }); app.hand.reset(); app.trail && app.trail.clear(); if (typeof to !== 'number') h.go(1) }

  // beside the two ways off the tip: whatever else can be done from here
  let wk = null; const ways = still => { const k = still + acts.gale + acts.locked + acts.yawed; if (k === wk) return; wk = k; for (const b of [...$('ways').querySelectorAll('.do')]) b.remove(); for (const [t, f] of still ? [['Same gust, without its calm', () => app.hand.still()]] : acts.at('tip')) { const b = document.createElement('button'); b.className = 'do'; b.textContent = t; b.onclick = f; $('ways').append(b) } document.body.classList.toggle('acting', acts.locked); h.foot = $('ways').offsetHeight }
  h.again = () => { const b = document.body; b.classList.add('blink'); setTimeout(() => { h.rebuild(); setTimeout(() => b.classList.remove('blink'), 250) }, app.byHand ? 0 : 500) }

  h.update = (dtReal) => { const s = st(), i = Math.round(app.s); line.update(dtReal); acts.watch(); mk.update(); notes.update(dtReal); if (i !== place) setPlace(i); if (s.broken && !app.wreck.active) failed()
    if (acts.loose && place > 2 && place < 6 && s.azimuth < az0 - 3) app.sound.creak(); az0 = s.azimuth
    tick += dtReal; if (tick < .16) return; tick = 0; let f; const H = app.hand, gi = H.gustIn(), l = H.last; f = app.look.on && !s.broken ? (app.look.run.act === 'start' ? (app.look.run.took ? 'takes' : 'begin') : app.look.run.act === 'storm' ? 'storm' : app.look.run.act === 'gust' && gi < 9 ? (gi > 0 ? 'comes' : gi > -3.6 ? 'dips' : gi > -6.8 ? 'hits' : 'went') : s.stopped ? (app.look.run.stopped ? app.look.phase() : app.sim.options.U > 24 ? 'stop' : 'trip') : 'whole') : s.broken ? 'broke' : acts.gale ? acts.gale : acts.locked ? (acts.yawed ? 'yawed' : 'locked') : acts.quiet && place !== 1 ? 'quiet' : !s.modelValid && !l ? 'doubt' : s.stopped ? (app.sim.options.U > 24 ? 'stop' : 'trip') : place !== 1 ? 'run' : H.eased && !H.held && gi > 2 ? 'push' : H.lull ? (l ? 'met' : gi < 0 && gi > -4 ? 'calm' : form === 'calm' ? 'calm' : 'still') : l ? (!l.used ? 'idle' : l.lost ? 'kept' : l.mine < l.ghost - .2 ? (l.e < -6 ? 'much' : l.e > .5 ? 'winE' : 'win') : 'lost') : gi < -.4 && gi > (form === 'ease' ? -4.2 : -3.2) ? (form === 'ease' || (H.round === 1 && !h.eased && app.sim.scale > .8) ? (h.eased = 'ease') : 'lull') : gi <= -3.2 && gi > -7.2 ? (s.windHub - (app.sim.held ? app.sim.ghost.windEst : s.windEst) > 1 || form === 'land' ? 'land' : 'here') : gi <= -7.2 && gi > -13 ? (Math.abs(s.twist) > .035 ? 'twist' : 'after') : gi > -.4 && gi < 60 ? (H.held ? (H.round > 0 ? 'hold' : H.asked > .4 ? 'less' : H.asked < -.4 ? 'more' : 'got') : H.round === 2 && gi < 5 ? 'now' : gi > 16 ? 'rise' : H.round < 1 ? (app.keys ? 'gustK' : 'gust1') : H.fell === H.round ? 'again' : app.sim.gust.A > H.standard() + .3 ? 'gust' : 'gustS') : H.round < 0 ? 'hi0' : 'hi'
    if (f === 'doubt') held = 2.5; else if (form === 'doubt' && !l && !s.broken && (held -= .16) > 0) f = 'doubt'
    ways(!(H.round >= 0 && H.log0) || H.lull || H.held || s.broken || s.stopped || acts.locked || acts.quiet ? '' : 'still')
    if (l && !l.lull) H.log0 = true
    { const Q = (app.D.limits_ || []).find(l => l.above), on = !!Q && Math.max(app.sim.options.U, app.look.on ? app.wx.U : 0) > Q.above && Math.abs(st().omega) > .3, e = $('high'); if (e.hidden === on) { e.textContent = on ? Q.short : ''; e.hidden = !on } }
    if (f !== form) { if (f === 'trip' && app.hand.used && notes.event('overspeed', 1)) ; else if (f === 'stop' || f === 'trip') notes.event('feather'); form = f; $('live').innerHTML = (typeof forms[f] === 'function' ? forms[f]() : forms[f]).replace(/(<button class="n"(?:(?!<\/button>).)*<\/button>)([,.:;)]+)/g, '<span class="nb">$1$2</span>') + (l && H.rough ? ' On the way it went past what our model is made for, so these numbers are rough.' : ''); sayCells = []; bind($('live'), sayCells); h.top = $('say').getBoundingClientRect().bottom }
    for (const L of [sayCells, numCells]) for (const c of L) { const t = c[1].get(s, app); if (t !== c[2]) { c[0].textContent = t; c[2] = t } }
    }
  return h
}
