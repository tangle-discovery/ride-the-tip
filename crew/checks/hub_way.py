"""Way of people into the hub while a blade is fitted or taken out: writes crew/checks/hub_way.json for crew/order.py. crew/slot python crew/checks/hub_way.py (about ten minutes)
passage.py is run with the rotor in the lock hole nearest to "this blade level", to either side, the arm of the hub star nearest the way swung aside by 46 degrees and the turning tool in place, forward to s 2100.
The worse side counts. Blades 2 and 3 stop 3 degrees off level, as the holes stand every 9 degrees. Ends with 1 if a way is blocked."""
import json, pathlib, subprocess, sys, tempfile
H = pathlib.Path(__file__).parent; TURNS = {1: (90, 270), 2: (153, 333), 3: (27, 207)}; TO = 2100; R = {}
with tempfile.TemporaryDirectory() as T:
    for t in sorted(t for q in TURNS.values() for t in q):
        o = pathlib.Path(T)/f'{t}.json'; a = f'turn={t} swing=46 to={TO}'; p = subprocess.run([sys.executable, str(H/'passage.py'), *a.split(), f'json={o}'], capture_output=True, text=True); print('==', a, 'exit', p.returncode); print(p.stdout+p.stderr[-800:], flush=True); R[t] = json.loads(o.read_text()); R[t]['command'] = 'python crew/checks/passage.py '+a
        if p.returncode: R[t]['also_strikes'] = [l for l in p.stdout.splitlines() if 'STRIKES' in l]
worst = lambda ts: min((R[t] for t in ts), key=lambda r: r['gap_mm']); S = {f'sea-{13+i}': worst(TURNS[1+i//2]) for i in range(6)}; S.update({f'out-{i}': worst(R) for i in range(1, 6)})
(H/'hub_way.json').write_text(json.dumps({'steps': S}, indent=1)+'\n'); print({k: (v['gap_mm'], v['verdict']) for k, v in S.items()}); sys.exit(any(v['verdict'] != 'free' for v in S.values()))
