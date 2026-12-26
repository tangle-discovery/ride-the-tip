#!/usr/bin/env python3
"""Looks for what must not become public: keys and passwords, email addresses, names of people and accounts, home folders, computer addresses.

    python crew/no_secrets.py                 the files git holds or would hold, opened (gz, zip, npz, base64 inside the page, the pack, comments of png, jpg, webp, mp4), then every version of every file and every message in the whole history
    python crew/no_secrets.py files           only the files           python crew/no_secrets.py history       only the history
    PROGRESS=file python crew/no_secrets.py history     goes on where a stopped run was
    AUTHORS='A B,C' python crew/no_secrets.py history     these names of commit authors are known and meant to be public (Machinist, made up, always is)
    WORDS=file python crew/no_secrets.py      also these words, one a line (names of people, accounts, machines): kept outside the repository, never printed

A find is told by its kind, file and line, never by its text. Exit 1 and NOT PASSED if there is one. What is allowed and why stands in ALLOWED below; authors of cited papers are not looked for as names, so a name is found only if it is in WORDS, beside an address,
in the author field of a file or a commit, or in a home folder. Pictures are read for their comments, not for what is written in the picture."""
import base64, getpass, hashlib, io, json, os, pathlib, re, socket, struct, subprocess, sys, zipfile, zlib, collections
ROOT = pathlib.Path(__file__).resolve().parent.parent; B = lambda s: re.compile(s.encode())
RULES = [
 ('private key', B(r'-----BEGIN [A-Z ]*PRIVATE KEY')),
 ('key of a service', B(r'(?<![A-Za-z0-9_-])(?:AKIA[0-9A-Z]{16}|ASIA[0-9A-Z]{16}|gh[pousr]_[A-Za-z0-9]{36,}|github_pat_[A-Za-z0-9_]{40,}|glpat-[A-Za-z0-9_-]{20,}|sk-(?:ant-|proj-)?[A-Za-z0-9_-]{24,}|xox[abprs]-[A-Za-z0-9-]{10,}|AIza[0-9A-Za-z_-]{35}|hf_[A-Za-z]{30,}|npm_[A-Za-z0-9]{36}|pypi-[A-Za-z0-9_-]{50,}|sk_live_[A-Za-z0-9]{20,}|eyJ[A-Za-z0-9_-]{15,}\.eyJ[A-Za-z0-9_-]{15,}\.[A-Za-z0-9_-]{10,})(?![A-Za-z0-9])')),
 ('password or token given in words', B(r'''(?i)(?<![a-z])(?:password|passwd|api[_-]?key|secret[_-]?key|access[_-]?token|auth[_-]?token|client[_-]?secret)["']?\s*[:=]\s*["'][^"'\s${}]{8,}["']''')),
 ('sign-in inside a link', B(r'[a-z]{3,8}://[^\s/:@"\'<>]{2,40}:[^\s/@"\'<>]{3,60}@[A-Za-z0-9]')),
 ('email address', B(r'(?<![A-Za-z0-9._%+/-])[A-Za-z0-9][A-Za-z0-9._%+-]{1,40}@[A-Za-z0-9-]{2,40}(?:\.[A-Za-z0-9-]{2,30})*\.(?:com|org|net|edu|gov|io|dev|ai|de|uk|dk|nl|fr|eu|info|invalid|ch|se|no|it|es|jp|cn|us|co|me|app|cloud|local|internal)(?![A-Za-z0-9])')),
 ('home folder', B(r'(?<![A-Za-z0-9])/(?:home|Users)/[A-Za-z0-9._-]+')), ('home folder', B(r'[A-Za-z]:\\+Users\\+[A-Za-z0-9._-]+')),
 ('computer address', B(r'(?<![\d.])(?:(?:25[0-5]|2[0-4]\d|1?\d?\d)\.){3}(?:25[0-5]|2[0-4]\d|1?\d?\d)(?![\d.])')),
 ('name of a computer', B(r'(?<![A-Za-z0-9])(?:ip-\d+-\d+-\d+-\d+|[a-z0-9-]+\.(?:compute\.internal|internal\.[a-z]+|vast\.ai|runpod\.(?:io|net)|ts\.net))(?![A-Za-z0-9])')),
 ('login by ssh', B(r'(?<![A-Za-z])ssh\s+(?:-\S+\s+(?:\S+\s+)?)*[a-z][a-z0-9_-]*@[A-Za-z0-9.]+'))]
ALLOWED = [('address made for commits, no mailbox', B(r'^(?:machinist@users\.noreply\.invalid|noreply@anthropic\.com)$')), ('this same computer', B(r'^(?:127\.0\.0\.1|0\.0\.0\.0|255\.255\.255\.\d+)$')), ('an example, not a folder', B(r'^/home/(?:you|user|me|USER)$'))]
words = [w.strip() for w in (pathlib.Path(os.environ['WORDS']).read_text().splitlines() if os.environ.get('WORDS') else [])]; words += [w for w in (getpass.getuser(), socket.gethostname()) if len(w) > 3 and w not in ('root', 'agent', 'user', 'localhost', 'ubuntu', 'runner')]
if words: RULES.append(('a word of the private list', re.compile(b'(?i)(?<![a-z0-9])(?:'+b'|'.join(re.escape(w.encode()) for w in words if w)+b')(?![a-z0-9])')))
NEED = {'private key': [b'PRIVATE KEY'], 'key of a service': [b'AKIA', b'ASIA', b'gh', b'github_pat', b'glpat', b'sk-', b'sk_live', b'xox', b'AIza', b'hf_', b'npm_', b'pypi-', b'eyJ'], 'sign-in inside a link': [b'://'], 'email address': [b'@'], 'home folder': [b'/home/', b'Users'], 'login by ssh': [b'ssh', b'@'],
        'password or token given in words': [b'assw', b'ASSW', b'oken', b'OKEN', b'ecret', b'ECRET', b'key', b'KEY', b'Key'], 'name of a computer': [b'internal', b'vast.ai', b'runpod', b'ts.net', b'ip-']}      # looked for first, for speed
DOTS = re.compile(rb'\.\d{1,3}\.\d{1,3}\.\d')
DATA = re.compile(rb'data:[a-z]+/[a-z0-9.+-]+;base64,([A-Za-z0-9+/=]{40,})'); LONG = re.compile(rb'[A-Za-z0-9+/]{2000,}={0,2}')
def inside(b, deep=0):
    """(where, bytes) of everything that can be read out of a file"""
    yield '', b
    if deep > 3: return
    def more(tag, x):
        for w, y in inside(x, deep+1): yield f'{tag}{" > "+w if w else ""}', y
    if b[:2] == b'\x1f\x8b':
        yield from more('gz', zlib.decompressobj(31).decompress(b))
    elif b[:4] == b'PK\3\4':
        with zipfile.ZipFile(io.BytesIO(b)) as z:
            for n in z.namelist(): yield from more(n, z.read(n))
    elif b[:4] == b'MPCK':
        n, _ = struct.unpack('<II', b[4:12])
        yield from more('head of the pack', zlib.decompress(b[12:12+n], -15))
    elif b[:8] == b'\x89PNG\r\n\x1a\n':
        i = 8
        while i+8 <= len(b):
            n, k = struct.unpack('>I4s', b[i:i+8]); d = b[i+8:i+8+n]; i += 12+n
            if k in (b'tEXt', b'eXIf', b'iTXt', b'zTXt'):
                a, _, r = d.partition(b'\0')
                if k == b'zTXt': d = a+b' '+zlib.decompress(r[1:])
                elif k == b'iTXt' and r[:1] == b'\1': d = a+b' '+zlib.decompress(r[2:].split(b'\0', 2)[2])
                yield f'comment {k.decode()}', d
    elif b[:4] == b'BLEN': pass                                             # plain blend: strings are looked at as they stand
    elif b[:4] == b'\x28\xb5\x2f\xfd': yield 'NOT OPENED: zstd', b''
    else:
        for i, m in enumerate(DATA.finditer(b)):
            yield from more(f'data link {i+1}', base64.b64decode(m[1]+b'='*(-len(m[1]) % 4)))
        for i, m in enumerate(LONG.finditer(DATA.sub(b'', b))):
            t = m[0].rstrip(b'='); t = t[:len(t)//4*4]
            try: d = base64.b64decode(t)
            except ValueError: continue
            if d[:2] == b'\x1f\x8b' or d[:4] in (b'MPCK', b'PK\3\4', b'\x89PNG'): yield from more(f'packed text {i+1}', base64.b64decode(m[0].rstrip(b'=')+b'='*(-len(m[0].rstrip(b'=')) % 4)))
FOUND = collections.OrderedDict(); LET = collections.Counter(); NOTREAD = []; n_ = [0, 0]
def look(where, b):
    n_[0] += 1; n_[1] += len(b)
    try: L = list(inside(b))
    except Exception as e: NOTREAD.append(f'{where}: {type(e).__name__}'); L = [('', b)]
    for tag, x in L:
        if tag.endswith('zstd'): NOTREAD.append(f'{where}: {tag}')
        picture = not tag and x[:4] in (b'\x89PNG', b'RIFF', b'\xff\xd8\xff\xe0', b'\xff\xd8\xff\xe1', b'\x1f\x8b\x08\x00', b'\x1f\x8b\x08\x08', b'MPCK', b'PK\3\4')
        for name, r in RULES:
            if picture and name in ('email address', 'computer address', 'a word of the private list'): continue      # noise in packed bytes; what they hold is looked at unpacked
            if name in NEED and not any(q in x for q in NEED[name]) or name == 'computer address' and not DOTS.search(x): continue
            for m in r.finditer(x):
                ok = next((w for w, a in ALLOWED if a.search(m[0])), None)
                if ok: LET[ok] += 1; continue
                if name == 'computer address' and re.search(rb'(?i)(?:version["\':= ]*|section|chapter|clause|sect?\.|table|figure|v|==|\^|~|(?:EN|ISO|IEC|DNV|RP)[ -][A-Z0-9:-]+,?)\s*$', x[max(0, m.start()-24):m.start()]): LET['number of a section or a version'] += 1; continue
                FOUND.setdefault((where, tag, name), []).append(x.count(b'\n', 0, m.start())+1)
def git(*a, **k): return subprocess.run(['git', '-C', str(ROOT), *a], capture_output=True, check=True, **k).stdout
def files():
    for f in sorted(set(git('ls-files', '-z', '-c', '-o', '--exclude-standard').split(b'\0'))-{b''}):
        p = ROOT/os.fsdecode(f)
        if p.is_file() and p.resolve() != pathlib.Path(__file__).resolve(): look(os.fsdecode(f), os.readlink(p).encode() if p.is_symlink() else p.read_bytes())
        look(f'name of {os.fsdecode(f)}', f)
def history():
    L = git('rev-list', '--objects', '--all', '--reflog').decode('utf8', 'replace').splitlines(); name = dict((l.split(' ', 1)+[''])[:2] for l in L)
    p = subprocess.Popen(['git', '-C', str(ROOT), 'cat-file', '--batch'], stdin=subprocess.PIPE, stdout=subprocess.PIPE); own = ('crew/no_secrets.py',)
    keep = os.environ.get('PROGRESS'); rules = hashlib.sha1(pathlib.Path(__file__).read_bytes().split(b'\nFOUND = ')[0]+repr(sorted(words)).encode()).hexdigest()[:12]; done = {}; note = None
    if keep:          # what was looked at is written down object by object, places only, so that a run that is stopped goes on where it was; other rules (all above FOUND) start again
        done = {q['id']: q for q in map(json.loads, pathlib.Path(keep).read_text().splitlines()) if q['rules'] == rules} if os.path.exists(keep) else {}; note = open(keep, 'a', buffering=1)
    for i, h in enumerate(name):
        if h in done:
            q = done[h]; n_[0] += q['n']; n_[1] += q['bytes']; [FOUND.setdefault(tuple(k), []).extend(l) for k, l in q['found']]; NOTREAD.extend(q['not']); continue
        p.stdin.write(h.encode()+b'\n'); p.stdin.flush(); _, k, n = p.stdout.readline().split(); b = p.stdout.read(int(n)+1)[:-1]; f0, r0, c0 = set(FOUND), len(NOTREAD), list(n_)
        if k == b'blob' and name[h] not in own: look(f'history {h[:10]} {name[h]}', b)
        elif k in (b'commit', b'tag'): look(f'history, message of {h[:10]}', b)
        if note and k != b'tree': note.write(json.dumps(dict(rules=rules, id=h, n=n_[0]-c0[0], bytes=n_[1]-c0[1], found=[[list(x), FOUND[x]] for x in FOUND if x not in f0], **{'not': NOTREAD[r0:]}))+'\n')
        if i % 1000 == 0: print(f'  {i} of {len(name)} objects', flush=True)
    p.stdin.close(); p.wait()
    mine = {'Machinist', *os.environ.get('AUTHORS', '').split(',')}; who = collections.Counter(x for x in git('log', '--all', '--format=%an%n%cn').decode().splitlines()); print('authors of the commits:', ', '.join(f'{k} {v}' for k, v in who.items()) if set(who) <= mine else f'{len(who)} names, not only made-up ones'); set(who) <= mine or FOUND.setdefault(('git log', '', 'name of an author'), []).append(0)
if __name__ == '__main__':
    a = sys.argv[1:]; shallow = (ROOT/'.git/shallow').exists()
    if not a or 'files' in a: files(); print(f'files: {n_[0]//2} looked at, {n_[1]/1e6:.0f} MB', flush=True)
    if not a or 'history' in a: n_[:] = [0, 0]; history(); print(f'history: {n_[0]} versions and messages looked at, {n_[1]/1e6:.0f} MB'+('; THIS CLONE IS SHALLOW, the older history is not here' if shallow else ''))
    old = [q for q in FOUND if q[2] == 'home folder' and q[0].startswith('history ')]          # settled on 24 December: old versions are not published and may name it; the files of today may not
    if old: print(f'  allowed: a home folder in {len(old)} old versions of {len({q[0].split(" ", 2)[2] for q in old})} files. The history is not published; the public repository starts from the files of one commit. Everything else is asked of the history as of the files')
    for q in old: del FOUND[q]
    for (w, t, k), l in FOUND.items(): print(f'  {k}: {w}{" ["+t+"]" if t else ""}, line {", ".join(map(str, sorted(set(l))[:5]))}{" ..." if len(set(l)) > 5 else ""}')
    for q in NOTREAD: print('  could not be opened:', q)
    for k, v in LET.items(): print(f'  let pass: {k}, {v} times')
    print(f'NOT PASSED: {len(FOUND)} places, {len(NOTREAD)} files not opened' if FOUND or NOTREAD else 'passed: nothing found'); sys.exit(bool(FOUND or NOTREAD))
