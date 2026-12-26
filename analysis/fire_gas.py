"""How far the gas in the bottle rack goes. python analysis/fire_gas.py
Gas: nitrogen (IG-100). Design concentration assumed 45.2 % by volume: EN 15004 for IG-100, 'higher hazard class A' (surface fires of class A 40.3 %), read in a maker's data sheet as quoted by a search
(fire-protection.com.au, C.2.53.01 IG-100 Agent; NFPA 2001 gives 41.9 %, ISO 14520 41.5 % for the same class). The standard itself was not seen. 95 % of it within 60 s, and 10 min of hold: EN 15004-1 / ISO 14520-1 as quoted by a search, clauses not seen.
Not covered: leakage of the real cabinets and pressure loss in the pipes; both need a test or a maker's program."""
import math
C = .452; N = 11; VB = .080; Z = 1.12                          # bottles; 80 litres; compressibility of nitrogen at 300 bar
gas = VB*300/1.013*293/288/Z; full = math.log(1/(1-C))         # m3 of gas in a bottle at 20 C, 1 bar; m3 of gas a m3 of room, what flows out carries gas along
print(f'a bottle of 80 l at 300 bar holds {gas:.1f} m3; {N} hold {N*gas:.0f} m3. For {100*C:.1f} % one needs {full:.2f} m3 a m3')
gross = 1414.; room = gross*.8                                 # from the drawn cover, sections every 400 mm; a fifth taken off for what stands in it (assumed)
print(f'whole nacelle: about {room:.0f} m3 of air, all flaps shut: {room*full:.0f} m3 or {math.ceil(room*full/gas)} bottles; the {N} would reach {100*(1-math.exp(-N*gas/room)):.0f} % and leave {20.9*math.exp(-N*gas/room):.1f} % oxygen: that puts out no fire')
AREAS = {'converter (port, below)': (6, .856*.944*2.15, 6), 'control cabinets (port, above)': (3, .80*.55*1.95, 5), 'switchgear drives and distribution (starboard, above)': (4, (3*.70*.32*1.25+.70*.30*1.50)/4, 4)}      # closed cabinets, m3 each, nozzles that open together
D = .008; T = 293.; R = 296.8; k = 1.4; cf = math.sqrt(k/R*(2/(k+1))**((k+1)/(k-1)))*.8          # nozzle bore 8 mm as drawn; choked flow, outflow number 0.8
rho = 1.013e5/R/T; q = lambda p: cf*math.pi/4*D*D*p*1e5/math.sqrt(T)/rho                              # m3/s of gas at 1 bar through one nozzle at p bar absolute
for n, (cab, v, noz) in AREAS.items():
    need = v*full; t = need*.95/q(10); p = N*gas/600/noz/q(1); hold = N*gas/600/noz; leak = hold*(1-C)/C
    print(f'{n}: {cab} cabinets of {v:.2f} m3, {need:.2f} m3 of gas each, reached in {t:.0f} s with 10 bar at the nozzles. Bottles opened one after another feed {noz} nozzles for 10 min at {p:.1f} bar with {hold*1000:.0f} l/s each: the concentration holds if no more than {leak*1000:.0f} l/s of air gets into a cabinet')
