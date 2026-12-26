# Fitting: nothing shares space, nothing floats

For whoever owns a module. The test is `crew/fit.py`; its first lines say what it measures. Goal: `faults 0, floating 0` for your modules, against themselves and all neighbours.

    . ~/shop/env.sh
    crew/slot python crew/build.py yaw closed                 # draws again only the parts whose source changed; needed before the test sees a change
    python crew/fit.py about=yaw JOBS=2 show=60               # answers are kept, so a second run measures only what changed. Full list: ~/scratch/crew/fit_yaw.json

**Every `0 faults` of 24 December is by an older, kinder test.** It cut bodies of many triangles in blocks and measured each block by itself, so a thick overlap could slip through as several thin ones; four real ones did. Now the whole shared body is measured (the bar is the same), kept answers of the old way are not used, and `python crew/fit.py selftest`, asked at every start, must find those four. Run your module again.
The bar is still kind in two ways: thickness is 2 V / A, which calls a 3 mm cube 1 mm thick, and on parts over 300 mm it lies at 2 to 3.5 mm. What lies below it is now told at the end (`below`, largest first; all of it under `below_the_bar` in fit.json). Not counted as faults, but read it: `shortest side 50 mm` is no facet error.

1. **Wrong is changed in the shape.** Move it, shorten it, cut the hole, route the pipe round, give it the bracket that holds it, sink the bolt in a real bore. Deepest first. A piece that floats gets what really holds it, or it moves until it touches; never a false peg.
2. **Meant is declared**, in `crew/fits/<module>.json`: `{"a": "yaw.foot_gusset", "b": "yaw.bedplate", "kind": "one casting", "deep": 190, "why": "rib and wall are poured together"}`. Kinds: press, thread, weld, one casting, laminated, glued, moulded in, soft, grown, wound.
   - `thread` only where a thread is: bolt in nut or tapped hole, about the depth of the thread. A bolt that cuts through a plate without a hole is a fault: drill the hole.
   - `weld` up to the penetration of the weld, 5 mm at most. A plate that stands 60 mm deep in another plate is a fault.
   - `one casting` only for pieces that really are poured as one body. Better: join them into one solid when that is cheap.
   - `soft`: rubber, seals, foam, cable jackets under a clamp, with the squeeze they really get.
   - `press`: a few tenths of a millimetre. The facets of round faces give the test up to about 2.5 mm on parts over 5 m; say so when that is all it is.
   - Globs only as wide as the reason holds. An entry that hides a fault is worse than the fault.
3. Drop what cannot be made true. A piece nobody would miss (a second sticker, a stone, a mussel) is cheaper dropped than explained. Do not add parts to raise a count.
   **A fastener, clip, seal or support is never dropped because it collides.** It holds something: move it, or give the other part a hole or a shorter edge. A screw may go only if the joint does not need it, and then the facts of the held part say what holds it instead. No code may leave out pieces where something stands in the way. A repair that lowers the number of pieces of a holding kind says so in the commit, with the number before and after and the reason.
4. Hold the envelope: `crew/LAYOUT.md` rules 4 to 7 and the triangle budget stay. Where your part meets another module's and theirs is wrong, write it into `crew/fits/TO-<module>.md` (part, place, what is wrong, what you propose); read the note addressed to you at the start and before you end. When both could move, the later one in the order of assembly gives way.
5. A changed shape must still go in: think how it gets to its place and how a hand and a spanner reach the bolt. Never close a ring round something that has to pass through it.
6. The `open` picture is built at the end by the lead; keep its rules (`OPEN`) working when you rename a part. A renamed or dropped part also leaves `REPLACES`, `COAT`, `BARE`, `FINE` and the globs in `crew/say_*.jsonl` (tell the lead in your report; do not edit those files).
7. The box gives about two cores to everybody. Build one module at a time and only when several repairs are ready; use `only=name_` for a single part.
8. Commit at least every half hour, only your own files: `git add crew/yaw.py crew/fits/yaw.json && git commit -m "..." -- crew/yaw.py crew/fits/yaw.json`. Never push, stash, reset or `add -A`. No personal names, addresses or accounts anywhere; never print the environment.

## Where it stood at the start (24 Dec, whole machine, 231,925 pieces, 2.6 million pairs of neighbours)
3,970 kinds of overlap thicker than about 1 mm, 9,226 floating pieces, 10 kinds whose mesh is not closed (`bearing.joint_strap blade.te_uni_ps cooling.cooler_fin cover.lift_panel_outer_skin stator.coil_lead_0 tower.gate_mesh tower.lift_door_mesh tower.lift_side_panel transition.deck3_grating_hatch yaw.door_edge_rubber`): these cannot be tested at all, so repair them first. Kinds of overlap inside one module: cover 772, transition 615, yaw 417, cooling 379, blade 355, tower 347, deck 296, electrical 204, hub 200, bearing 145, stator 102, genrotor 33; between two modules: 105 in all.

Look for the one cause behind many rows first: a kit part, a seat, a radius used by fifty clamps. `crew/kit.py` belongs to the lead: a fault there goes into `crew/fits/TO-lead.md`.
