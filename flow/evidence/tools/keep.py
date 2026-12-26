# copies the small evidence of every farm run into the repository: force histories, mesh and case settings, solver stamp, status lines, reduced results, reports of the six-way tests. No solver logs (they name machines), no meshes, no fields
import pathlib, shutil, re, sys
D=pathlib.Path.home()/'lane/farm/done'; O=pathlib.Path.home()/'machine/flow/evidence'; n=0
for j in sorted(D.iterdir()):
    if not re.match(r'(c2|[d-h]\d+p?|diag-[23])(-(phase6|ours)_.*)?$', j.name) or not (j/'exit').exists(): continue
    for f in sorted(j.rglob('*')):
        if not f.is_file(): continue
        r=f.relative_to(j).as_posix(); keep = re.search(r'postProcessing/forces/[^/]+/(force|moment)\.dat$|/(mesh|case|solver)\.json$|\.status\.txt$|/report\.txt$', r) or re.fullmatch(r'fres/[^/]+/[^/]+\.json', r)
        if not keep or f.stat().st_size>3e6: continue
        t=O/j.name/re.sub(r'^(frun|fres)/[^/]+/','',r).replace('postProcessing/forces/',''); t.parent.mkdir(parents=True,exist_ok=True)
        if not t.exists() or (f.suffix!='.txt' and t.stat().st_size!=f.stat().st_size): t.write_text(re.sub(r'/work/[^ ]*/','',f.read_text(errors='replace'))) if f.suffix=='.txt' else shutil.copyfile(f,t); n+=1
print(n,'files copied')
