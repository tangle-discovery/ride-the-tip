# Archive search, 1920 to 1995: where we looked

Rows are in `archive.jsonl`. Every quotation in it was read in the file named, and matched by script against the extracted text with page breaks kept. Page numbers are the printed ones, with the PDF page in brackets.

## Opened and read (in the parts used)

| source | what it gave |
|---|---|
| Putnam, *Power from the Wind*, 1948 (archive.org, open scan) | chapters I, VI to X and XII: four rows |
| S. Morgan Smith Co., British patent 555247, 1943 (archive.org) | promises gale protection "without shut-downs" by letting the blades cone. Nothing about a rotor locked in the wind, which is what then happened to it |
| Washington workshop, June 1973 (OSTI) | Smith and Wilcox on Smith-Putnam with the printed questions, Hutter, Noel on Nogent-le-Roi, Jacobs, rotor committee: two rows and two supporting quotations |
| MOD-0A at Clayton 1979; MOD-1 at Boone 1982; MOD-2 1983 (OSTI) | creaking root, broken studs, cracked shaft, the validated model that was wrong |
| Connell, PNL 1980 and 1981 (OSTI) | rotational sampling, and the credit to Rosenbrock 1955 |
| Conferences of 1977 (vol. II) and 1979, Monterey workshop 1979 (OSTI) | searched by keyword, not read through |
| Stertz, *Windkraft oder Kleinmotoren?*, 1908; *Eoliennes faciles a construire*, 1968 (archive.org) | searched by keyword in the original; nothing worth a row |
| ETDEWEB catalogue records of Danish and German reports | abstracts only; one row, marked as such |

## Good leads that did not become rows

- **Growian, welded detail.** Kottgen, Olivier and Seeger, *Schadensuntersuchung GROWIAN*, Darmstadt 1990 (ETDEWEB 7179272, 92 pages, German). The abstract says the rotor bearing mounting "was not fatigue resistant" and that Eurocode 3 and DIN 15018 disagreed on long longitudinal stiffeners, with tests siding against Eurocode 3's class. Korber's 1988 abstract (7953970) says hub damage restricted the machine to 500 hours; the operators' final report of the same year (7784326) says the test "fully confirmed the overall function of the plant's concept". Only abstracts read, so no row. TIB Hannover holds it: RO 1533(1990,7).
- **A Danish utility man backs the wrong horse.** Mogens Johansson of DEFU, closing panel of the September 1977 conference, vol. II p. 929 (OSTI 6706321): the community "should look at using their money in larger systems rather than in small systems". We found no opened source good enough to state why the small shops then won, so it stays a lead.
- **No gearbox, 1945.** Putnam p. 205: a direct generator is practical "if the members are sufficiently rigid to retain the air-gap within the proper limits"; p. 108 rejects Honnef's 1933 rim generators for the same reason. True and well known today; useful beside the air-gap tolerance stack.
- **Steel cone tower, 1945.** Putnam p. 178 and 203-204: a quoted conical sheet tower came out level with the lattice tower on cost.
- **Karman vortices on Growian's guy cables**, and trouble oiling a blade bearing: Mitschel 1983 abstract (ETDEWEB 6561994).

## Failed or blocked

- **NTRS PDFs**: the site answers but every download goes to a blocked storage host. Lost for now: MOD-0 tower shadow tests (19780011685), the Danish programme (19800008200), Growian papers (19800008201, 19840020724). archive.org has machine copies; not used, because they are mirrors of blocked files.
- **OSTI items forwarded to a blocked host**: 1981 Cleveland workshop (1567778), Kelley's MOD-1 noise report (5875386).
- **ETDEWEB full texts**: server error for every pre-1995 report tried, among them RISO-M-2250 and RISO-M-2242 (Gedser 1977-79), RISO-M-2207 (repairing Riisager blades), RISO-I-34 (a brake parachute for fixed-pitch mills, Danish), 7784371 (Growian measurements).
- **orbit.dtu.dk** refuses; **Gallica, HathiTrust, UN Digital Library, Google Patents, Espacenet, INIS, TIB, econstor** and the Danish wind history site are blocked or were not reachable.
- **Bundestag papers** on Growian (9/1249, 1982; 10/2801, 1985): three were opened on archive.org before we saw that they are automatic mirrors of a blocked site. They were deleted and nothing here rests on them. Host requested.
- **Not found openable**: Juul's own papers and the 1962 Danish committee report; Hutter's StGW-34 papers; Rosenbrock 1955 itself; anything first-hand on Balaklava, on Tvind's workshop, on WEG LS-1; any Japanese source. archive.org title searches in Russian, Japanese, Danish and German returned nothing on the subject.

So the wish for original-language sources is not met: the quoted rows are all from English texts, though one is by a French engineer and one by Danes.

## What the model said

`archive_model.mjs` puts two rows to the coupled model. It agrees that turbulence, not what repeats each turn, sets the flapwise fatigue. It cannot settle the locked rotor of 1943-45; on this machine, in a head-on wind, standing still looks cheap except in a gale. Flutter it cannot show at all: the blade twists, but its twist has no inertia.

Five more rows were run on the core with the published controller (`sim/turbine.js` and `sim/rosco.js`; its root flap spread reads about 9% high against OpenFAST in the same wind):

* `archive_quiet.mjs`, slowing the rotor. Cannot say; it said "agrees" until 24 December. The tower's note waits at 3.45 rpm, below the published floor of 5.0. Three wind samples do not show the load climbing back when the rotor is slowed to 5.05, and the core has no shaft twist, which is what caught MOD-1.
* `archive_hub.mjs`, main bearing. Cannot say why 1943 cracked. It does say that the fit on our earlier drawing let the outer ring walk; the shaft has been redrawn since.
* `archive_hub.mjs`, root studs. Agrees that a tight joint is silent, and adds that the face starts to slip only after 47% of the preload is gone (39% before the core was corrected).
* `archive_hub.mjs`, a clip hole in the shaft. Agrees: not one hole.
* `archive_sparks.mjs`, sparks through the bearing. Cannot say: the film holds about 21 V and the converter puts 1 to 30 V on it. A hand calculation, with several assumed values.

The rule for bearing fit is derived in the script from thin elastic rings without friction. No handbook formula is used for it. The fatigue classes and the oil-film formula are written from memory and marked so.

The repair that cut the blade and the five per cent after nine years were run later as glued joints: `old-joints.md`. All of these, the two in `archive_model.mjs` as well, were run again on the corrected core with the published controller on 24 December.

## Probably there, once opened

1. Proceedings of the 1961 UN conference in Rome (New Sources of Energy, wind volume): Juul, Hutter, Vadot and the Soviet authors with printed discussion. Best single target.
2. RISO-M-2242 on Gedser: drive-train swing and rotor response on a stall machine.
3. The Darmstadt Growian report, for the weld class argument.
4. *La Houille Blanche* 1957-60 for Vadot on the Neyrpic machines; Delafond on Nogent-le-Roi.
5. ERA report C/T 113 (Rosenbrock 1955).
