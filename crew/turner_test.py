"""Draws the turning tool (crew/turner.py) and tests it against the machine. It is a tool, so it never enters mod/ of the machine, its weight or its pages: its own folder is CREW_DIR/tools/mod/turner.
python crew/turner_test.py            only draws, here
crew/turner_farm.sh                   draws and tests on the farm, at both ends of the stroke, and brings home the log. The test needs 1.1 GB for its store, so it does not run on this computer.
The eight arms stator.seal_arm_mount are left out: they go on when the tool has left."""
import json, os, pathlib, shutil, subprocess, sys
W = pathlib.Path(os.environ.get('CREW_DIR', os.path.expanduser('~/scratch/crew'))); T = pathlib.Path(os.environ.get('TURNER_OUT', W/'tools')); H = pathlib.Path(__file__).resolve().parent; L = {'seal_arm_mount', 'seal_arm_mount_bolt'}
T.mkdir(parents=True, exist_ok=True); subprocess.run([sys.executable, H/'build.py', 'turner', 'closed'], env={**os.environ, 'CREW_DIR': str(T)}, check=True)
if 'FARM_CPUS' not in os.environ: print('drawn; the test runs on the farm: crew/turner_farm.sh'); sys.exit(0)
F = T/'fit'; shutil.rmtree(F, ignore_errors=True); (F/'mod').mkdir(parents=True)
for d in [*(W/'mod').iterdir(), T/'mod/turner']:
    out = {'stator': L}.get(d.name)
    if not (d/'closed/parts.json').exists(): continue
    if not out: (F/'mod'/d.name).symlink_to(d.resolve()); continue
    c = F/'mod'/d.name/'closed'; c.mkdir(parents=True); s = (d/'closed').resolve()
    for q in s.iterdir():
        if q.name != 'parts.json': (c/q.name).symlink_to(q)
    (c/'parts.json').write_text(json.dumps([r for r in json.loads((s/'parts.json').read_text()) if r['name'] not in out]))
RUN = 'import sys, runpy; sys.path.insert(0, sys.argv[1]); import clash; clash.BUILDERS += ("turner",); sys.argv = sys.argv[2:]; runpy.run_path(sys.argv[0], run_name="__main__")'      # fit.py must know the tool only here
sys.exit(subprocess.run([sys.executable, '-c', RUN, str(H), str(H/'fit.py'), 'about=turner', *sys.argv[1:]], env={**os.environ, 'CREW_DIR': str(F)}).returncode)
