// The one switch between the two machines the core can run.
//   machine(ref, null)  or  'published'   the published reference machine, untouched: every comparison in validation/ uses this one
//   machine(ref, drawn)                   the machine in the pictures: masses, centres, inertias and bending stiffness taken from its solids
// drawn = the content of run/machine_drawn.json, written by run/mass.py. Shapes, air, twisting stiffness and controller stay published in both:
// the drawn blade has the published outside, and a controller retuned to the heavier rotor would be a third machine.
// Walls of tower and pile come from the solids too, and the core works out from them, ring by ring, what the tower can carry (ringCheck).
// { stiffness: 'published' } keeps the published bending stiffness and takes only the weights from the solids.
export function machine(ref, drawn, { stiffness = 'drawn' } = {}) {
  if (!drawn || drawn === 'published') return ref
  const own = stiffness === 'drawn', E = ref.elastic.rows, S = ref.support.rows, ei = z => { for (let i = 1; i < S.length; i++) if (z <= S[i][0]) { const f = (z - S[i - 1][0]) / (S[i][0] - S[i - 1][0]); return S[i - 1][4] + f * (S[i][4] - S[i - 1][4]) } return S[S.length - 1][4] }
  const published = (i, z) => { const x = i % 2 ? z - 1e-4 : z + 2e-3; for (let k = 1; k < S.length; k++) if (x <= S[k][0]) return S[k][2]; return S[S.length - 1][2] }   // published wall
  return { ...ref, machine: 'drawn', geom: { ...ref.geom, ...drawn.geom, settled: true, ringCheck: true },
    elastic: { ...ref.elastic, rows: drawn.elastic.rows.map((q, i) => own ? q : [q[0], q[1], q[2], q[3], E[i][4], E[i][5]]) },
    support: { ...ref.support, rows: drawn.support.rows.map((q, i, a) => own ? q : [q[0], q[1], published(i, q[0]), q[3], ei(i % 2 ? q[0] - 1e-4 : q[0] + 2e-3)]) } }
}
