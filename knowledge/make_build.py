#!/usr/bin/env python3
"""Writes build.json, the build order from seabed to first power. Run: python3 knowledge/make_build.py"""
import json, os
H = os.path.dirname(os.path.abspath(__file__))
O = "ORBIT, installation model, commit 0e797db"
OU = "https://github.com/NLRWindSystems/ORBIT/blob/main/ORBIT/core/defaults/process_times.yaml"
D = "OSTI 1087778, PDF p. 33-34, Tables 10 and 11"
DU = "https://www.osti.gov/servlets/purl/1087778"
T = "TU Delft report on installation, PDF p. 10"
TU = "https://repository.tudelft.nl/file/File_383c6c93-208f-4956-a498-109c63282512"
W = {"wind_m_s": 8, "wave_hs_m": 2, "says": D, "url": DU, "kind": "published"}
C = {"wind_m_s": 15, "wave_hs_m": 3, "says": "ORBIT example installation vessel (crane wind limit, vessel wave limit)", "url": "https://github.com/NLRWindSystems/ORBIT/blob/main/library/vessels/example_wtiv.yaml", "kind": "assumed", "note": "An example vessel in a model, not a real ship. A real limit comes from the ship, the lift and the forecast."}
def unk(why): return {"wind_m_s": None, "wave_hs_m": None, "says": None, "url": None, "kind": "assumed", "note": why}
def dur(h, parts, kind="published", says=O, url=OU): return {"hours": h, "made_of": parts, "kind": kind, "says": says, "url": url}
def none(why): return {"hours": None, "made_of": why, "kind": "assumed", "says": None, "url": None}
S = []
def step(id, where, does, waits, duration, limit, order_says, order_url, note=""):
    S.append(dict(n=len(S)+1, id=id, where=where, does=does, waits_for=waits, duration=duration, weather_limit=limit, order_says=order_says, order_url=order_url, note=note))
ours = "our reading; no source opened"
step("survey", "soil", "Look at the seabed with a robot before anything touches it.", [], dur(1, "ROV survey 1 h"), C, O, OU, "Boreholes and unexploded ordnance checks come months earlier and are not counted.")
step("rock-filter", "soil", "Lay the first, fine layer of rock where the pile will stand.", ["survey"], dur(14, "load rock 4 h, drop rock 10 h; sailing not included"), unk("No limit found in an opened source."), T, TU, "The report puts scour protection first. The hours are ORBIT's for the whole rock job.")
step("pile-stand", "lift", "Hang the pile from the crane, turn it upright, lower it through the gripper to the seabed.", ["rock-filter"], dur(5, "position ship 2 h, release pile 3 h; the turning and lowering are extra"), C, O, OU, "One thesis computed 34 % workability for turning a pile upright on one particular floating ship (TU Delft, van der Veen, 2019).")
step("pile-drive", "monopile", "Drive the pile 45 m into the seabed.", ["pile-stand"], dur(3.25, "change crane tool 1 h, then 45 m at 20 m/h = 2.25 h", "computed"), C, O, OU, "The rate is ORBIT's default and takes no account of the soil or of pile size. ORBIT also stops driving when whales are near.")
step("rock-armour", "soil", "Lay the heavy rock around the pile.", ["pile-drive"], none("Included in the rock hours above."), unk("No limit found in an opened source."), ours, None, "Splitting the rock into a layer before and a layer after the pile is common trade practice; no opened source says it.")
step("transition", "flange", "Set the transition piece on the pile and bolt it down.", ["pile-drive"], dur(7, "change crane tool 1 h, release 2 h, bolt 4 h; the lift is extra"), C, O, OU, "Bolted, so no grout. A grouted joint would add 2 h pumping and 24 h curing, and must hardly move while it sets: 1 mm is the limit DNV's joint project quotes.")
step("cable", "monopile", "Pull the sea cable up into the foundation, connect and test it.", ["transition"], dur(13, "prepare 1 h, lower 1 h, pull in 5.5 h, connect and test 5.5 h; laying is extra"), {"wind_m_s": 25, "wave_hs_m": 2, "says": "ORBIT example cable ship", "url": "https://github.com/NLRWindSystems/ORBIT/blob/main/library/vessels/example_cable_lay_vessel.yaml", "kind": "assumed", "note": "An example vessel in a model."}, T, TU, "The report puts cables before turbines. It can slip later, but nothing can be commissioned without it.")
step("jack-up", "lift", "The turbine ship arrives, puts its legs down and climbs out of the waves.", ["transition"], dur(3, "position ship 2 h, ready crane 1 h; jacking is extra"), C, O, OU, "From here the crane stands on the seabed. The deck no longer moves under the load.")
step("tower", "tower", "Lift the tower in one piece and bolt it to the foundation.", ["jack-up"], dur(9, "release 3 h, attach 6 h; the lift is extra"), W, D, DU, "Do not leave it bare. Without the nacelle's mass a tower can shake itself in a light steady wind.")
step("nacelle", "bedplate", "Set the nacelle, with generator and hub, on the yaw bearing.", ["tower"], dur(9, "release 3 h, attach 6 h; the lift is extra"), W, D, DU, "The older study lifts nacelle and hub apart. Here they go up as one piece, as ORBIT has it.")
for k, a in ((1, "nacelle"), (2, "blade-1"), (3, "blade-2")):
    step(f"blade-{k}", "root", ["Lift the first blade level, feel its long pins into the hub, tighten the root bolts.", "Turn the hub a third of a turn, lock it, and bring in the second blade.", "Turn, lock, and close the rotor with the third blade."][k-1], [a], dur(4.5, "release 1 h, attach 3.5 h; the lift is extra"), W, D, DU, ["The half-built turbine wanders while they aim. See the item 'lift-orbit'.", "The rotor is now lopsided and wants to turn: the lock matters most here. That is our reasoning.", "Balanced again."][k-1])
step("ship-leaves", "lift", "The ship comes down off its legs and goes to the next one.", ["blade-3"], none("Jacking down depends on the ship; not found for one this size."), C, O, OU, "Ship tracks at 16 campaigns show how the plan meets the sea: half the turbines at Arkona took under 25 h, one position at Hohe See took 588 h (arXiv 1909.11313, p. 7).")
step("bolts", "flange", "A crew goes round every ring of bolts to final tension, and comes back later to check.", ["blade-3"], none("No duration found in an opened source."), {"wind_m_s": 12, "wave_hs_m": 1.5, "says": "work boats in Europe, OSTI 1087778, PDF p. 51", "url": DU, "kind": "published"}, ours, None, "In tests on M48 flange bolts the tension fell from about 95 % of yield to about 79 % as soon as the tool let go.")
step("energise", "generator", "Bring in power from shore. Dry the generator, wake the pitch and yaw drives, charge the backups.", ["cable", "bolts"], none("No duration found in an opened source."), {"wind_m_s": 12, "wave_hs_m": 1.5, "says": "work boats in Europe, OSTI 1087778, PDF p. 51", "url": DU, "kind": "published"}, "ORBIT, array cable method page", "https://nlrwindsystems.github.io/ORBIT/methods/install/ArrayCableInstall.html", "ORBIT states that testing and final commissioning wait for the cable. The list of things to wake is ours.")
step("prove-stop", "pitch", "Prove that it stops, before you let it run. Every blade to feather, with the grid cut.", ["energise"], none("No duration found in an opened source."), unk("Needs some wind but not much; no figure found."), ours, None, "Our order, and the reason is Hornslet: a turbine that cannot stop is lost.")
step("first-power", "generator", "Take off the lock. Let the wind turn it. Close the breaker.", ["prove-stop"], none("No duration found in an opened source."), unk("Needs at least cut-in wind."), ours, None, "")
ids = [s["id"] for s in S]
assert len(set(ids)) == len(ids)
for i, s in enumerate(S):
    assert all(w in ids[:i] for w in s["waits_for"]), s["id"]
top = ["jack-up", "tower", "nacelle", "blade-1", "blade-2", "blade-3"]
h = sum(s["duration"]["hours"] for s in S if s["id"] in top)
out = {"about": "Build order from seabed to first power. Hours are ORBIT's defaults unless marked. They leave out crane travel, jacking, sailing and all waiting for weather. null means no source was found: say 'not known', do not fill it in.",
       "turbine_hours": {"sum_of_steps": h, "steps": top, "kind": "computed", "check": "An older DOE study gives 30 to 39 h, average 34.5, for seven lifts (OSTI 1087778, PDF p. 33). The match in size is a coincidence of scope: ORBIT's sum leaves out the lifts."},
       "order_note": "ORBIT's example crane reaches 100 m. This hub stands at 150 m, so a larger ship is needed than the one the default hours were written for.",
       "steps": S}
json.dump(out, open(os.path.join(H, "..", "build.json"), "w"), indent=1, ensure_ascii=False)
print(len(S), "steps; turbine ship hours", h, "; no duration for", [s["id"] for s in S if s["duration"]["hours"] is None])
