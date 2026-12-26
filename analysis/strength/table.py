"""Writes the table into analysis/README.md, between the two marks."""
from pathlib import Path
from pathlib import Path as _P; import json as _j; OPEN = _j.loads((_P(__file__).resolve().parent / 'open_joints.json').read_text())      # rows whose sum leaves out bolts: never a bare 'holds'
F = Path(__file__).resolve().parents[1] / 'README.md'; A, B = '<!-- table by analysis/strength/run_all.py -->', '<!-- end of table -->'
def write(R, c, n, idle, left):
    q = sorted((k for k in R if k['verdict'] in ('fails', 'holds')), key=lambda k: -k['utilisation']); L = [A, '', f'{c["fails"]} kinds fail, {c["holds"]} hold, {c["by eye"]} are sized by eye, {c["not computed"]} wait for their calculation. {n} part names: {idle} carry nothing but themselves, {len(left)} nobody has looked at yet.', '', '| kind | parts | utilisation | verdict | what limits it | calculation |', '|---|---|---|---|---|---|']
    for k in q: L.append(f'| {k["title"]} | `{k["parts"][0]}`{" ..." if len(k["parts"]) > 1 else ""} | {k["utilisation"]:.2f} | {"**fails**" if k["verdict"] == "fails" else OPEN[k["id"]]["verdict"] if k["id"] in OPEN else "holds"} | {OPEN[k["id"]]["why"] if k["id"] in OPEN else ""}{k["limit"]}: {k["result"]} | `{k["calculation"].split(", ")[0].replace("analysis/", "")}` |')
    for k in R:
        if k['verdict'] == 'not computed': L.append(f'| {k["title"]} | `{k["parts"][0]}` | | not computed yet | {k["result"][:120]} | |')
    L += ['', '### Sized by eye', '', '| kind | parts | why there is no sum |', '|---|---|---|'] + [f'| {k["title"]} | `{k["parts"][0]}`{" ..." if len(k["parts"]) > 1 else ""} | {k["reason"]} |' for k in R if k['verdict'] == 'by eye'] + ['', B]
    t = F.read_text() if F.exists() else f'{A}\n{B}\n'; F.write_text(t[:t.index(A)] + '\n'.join(L) + t[t.index(B) + len(B):])
def changes(R):
    """analysis/CHANGES.md: every failing kind with the change it needs, worst first; what is written by hand above the mark stays"""
    import fixes; F = Path(__file__).resolve().parents[1] / 'CHANGES.md'; M = '<!-- table by analysis/strength/run_all.py: edit fixes.py, not here -->'
    q = sorted((k for k in R if k['verdict'] == 'fails'), key=lambda k: -k['utilisation']); L = [M, '', '| utilisation | part | file | from | to | reason |', '|---|---|---|---|---|---|']
    for k in q: p, f, a, b, why = fixes.FIX.get(k['id'], ('`' + k['parts'][0] + '`', '', '', 'not worked out yet', k['result'])); L.append(f'| {k["utilisation"]:.2f} | {p} | {f} | {a} | {b} | {why}. {k["limit"]}: {k["result"]} |')
    t = F.read_text() if F.exists() else '# Changes the strength sums ask for\n\n'; F.write_text((t[:t.index(M)] if M in t else t) + '\n'.join(L) + '\n')
def claims(R):
    import json; H = Path(__file__).resolve().parent; json.dump(dict(claims=[dict(id=f'analysis.strength.{k["id"]}', label=f'{k["title"]}: share of what it may bear', value=k['utilisation'], unit='1', kind='computed', source=k['calculation'].split(', ')[0], note=f'{k["verdict"]}; {k["limit"]}: {k["result"]}' + (f'; {k["simplified"]}' if k.get('simplified') else '')) for k in R if k.get('utilisation') is not None]), open(H / 'results_load_path.json', 'w'), indent=1)
