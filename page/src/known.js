// What is known, argued over and still open, each hung on the parts it speaks of ("group name"). The first list comes from frontier.jsonl, the second from knowledge/items.json.
const M = `
what-stops-it-growing: blade_shell|cap_plank
the-lull-before-the-gust: tower_shell
right-for-the-wrong-reason: blade_shell
waving-like-a-fishpole: pitch_lock|lock_(pin|housing|cylinder|hose|bushing)|blade_shell
the-repair-that-cut-it: inner_skin|core_board
main-bearing-1943: srb_(inner|outer)|inner_locknut|inner_backing
first-it-creaks: hub_stud|hub_casting
quiet-broke-the-studs: hub_stud|main_shaft
holes-for-a-pipe-clip: main_shaft|front_sleeve
sparks-in-the-bearing: earth_|brush_post
five-per-cent-after-nine-years: root_(insert|sleeve)
the-tunnel-had-said-so: blade_tip|vortex_strip
edge-stopped-rotor: blade_shell|te_uni
edge-main-bearing-paper-life: (srb|carb)_(roller|cage)
edge-damping-guess: blade_shell|web_(foot|glue|end)
edge-wind-aloft: blade_tip|wind_sensor|met_mast
edge-rain-that-rests: blade_tip|edge_shell
edge-pitch-thin-oil: pitch_(ball|ring|grease|lube)
edge-insert-that-passed: root_insert
drum-softer-than-its-magnets: rim_|magnet|drum_rib|genrotor belt_
pull-them-twice: tower_(stud|nut|washer|flange|torque)
free-to-turn-in-a-storm: pitch_(motor|brake|battery|inverter|drive|gear)
turn-it-and-it-sheds: blade_tip|edge_shell
bare-tower-in-a-steady-wind: tower_shell
the-dull-spot: blade_shell|web_glue
dig-teeth-out-of-line: serration
dig-sour-water: pile_can|airtight|inner_anode
dig-tighter-with-every-push: tp_(stud|nut|washer|flange)|pile_flange|guide_pin
dig-pile-runs-away: pile_can
dig-ground-stands-stiffer: pile_can
dig-loops-before-the-blades: tower_(top_flange|tread|floor)|gallery_
purr: (srb|carb)_(roller|inner|outer)
grease-warm: bearing (grease|reservoir|station|follower|pump)
mb-half-life: (srb|carb)_(outer|inner|cage)
pitch-red-dents: pitch_(ball|ring)
pitch-move-it: pitch_(ring|pinion)
pitch-ring-crack: pitch_(ring|hub_bolt|hub_nut)
root-carrots: root_(stud|nut|washer|insert)
te-buckle: te_(uni|glue)|closing_|serration
lee-first-year: blade_tip|edge_shell|le_glue
install-34h: nacelle_cover|cover .*outer_skin|cover_mount
flange-95-79: tower_(stud|nut)
weep-hole: blade_tip|^blade .*(drain|rain_ring)
arc-through-hub: hub .*lightning|receptor|lightning_cable
blade-tap: blade_shell|web_glue
never-flown: blade_shell|data_plate|closing_
wings-ashore: blade_tip|edge_shell
tbolt-square: root_
oil-both-ways: pitch_(battery|axis|field|inverter)
brake-last: caliper_(body|cheek)|brake_(pad|disc|line|joint)
hub-weld: hub_(casting|cast_)
pull-ten: magnet|pole_|keeper_bar|rim_segment
gap-thousandth: stator_(disc|drum|hub|rib)|lam_packet|disc_(plate|ring)
cold-damp: space_heater|coil_|ring_bus|terminal_box
loose-coils: coil_|end_(lashing|spreader|block)|slot_
thrown-down: bedplate
yaw-grit: yaw .*(caliper|brake_disc)
yaw-untwist: cable_loop|cable_guide|loop_|yaw_ring|export_
calm-evening: tower_shell
three-of-eight: tower_shell
sway-five: tower_(tread|floor|top_flange)|gallery_
cotton-ears: tower_(ladder|tread|rest)|lift_
sinking-thousand: transition_can|tp_
pile-breath: pile_can|airtight
clean-hurts: pile_can|girth_weld
robin-rigg: pile_can|scour
scour-tone: pile_can|scour
long-bolts: root_(stud|nut)|pitch_ring
six-hundred-hours: tower_shell|platform_|landing_
off-the-deck: lifting|shackle|davit|trunnion
two-millimetres: tower_flange|(pile|tp)_flange
bolt-minutes: tower_(stud|nut|washer|torque)
usagi-valley: tower_shell|wind_sensor|met_mast`
export const KNOWN = M.trim().split('\n').map(l => { const i = l.indexOf(': '); return [l.slice(0, i), RegExp(l.slice(i + 2))] })
// the two parts of the blade's own skin, which are drawn by the page and not among the crew's pieces
export const SKIN = ['blade blade_tip', 'blade blade_shell']
// what is unknown, said as the question itself where the note's own claim tells mostly what was found; the figures are those of the claim in frontier.jsonl
export const UNKNOWN = {
  'the-lull-before-the-gust': 'How much does the lull before a gust add to the load on a tower? We found no published figure. In our model of the published machine it makes a sixth of the highest load; on the one drawn here, almost none.'
}
