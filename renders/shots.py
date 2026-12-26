"""One quick picture on this computer, without the farm; make.sh calls it:  blender -b -P renders/shots.py -- hero OUT.png W H SAMPLES CREW_DIR/now/closed
The shot "evening" of renders/pic.py under a rough sky. The real set is drawn by renders/all.sh."""
import os, pathlib, subprocess, sys
import bpy
H = pathlib.Path(__file__).resolve().parent; _, out, w, h, n, folder = sys.argv[sys.argv.index('--')+1:][:6]; crew = pathlib.Path(folder).resolve().parent.parent; work = crew/'shots'; [d.mkdir(parents=True, exist_ok=True) for d in (work, crew/'sky')]
E = {**os.environ, 'CREW_DIR': str(crew), 'SHOTS_DIR': str(work), 'STEP': '.05'}; p = work/'quick'; pano = crew/'sky/evening.exr'
def run(*a): subprocess.run([bpy.app.binary_path, '-b', '--python-exit-code', '3', '-P', *map(str, a)], check=True, env=E)
if not pano.exists(): run(H/'sky.py', '--', 'pano', 'evening', pano, 1536, 32)
run(H/'pic.py', '--', 'draw', 'evening', p, w, h, n); subprocess.run(['python', str(H/'lens.py'), f'{p}.npy', str(pathlib.Path(out).resolve())], check=True)
