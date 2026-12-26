#!/bin/bash
# snap.sh NAME [COMMIT]: NAME.git here = one commit with the files of COMMIT, no history; its message names the real commit
# refuses if a file of that commit has not been searched yet (~/scratch/rebuild/history.jsonl, written by: PROGRESS=that python crew/no_secrets.py history) or if something was found in it
set -e; cd "$(dirname "$0")"; M=$HOME/machine; c=$(git -C $M rev-parse ${2:-HEAD})
git -C $M ls-tree -r $c | python3 -c "
import sys, json, pathlib
D = {}
for l in open(pathlib.Path.home()/'scratch/rebuild/history.jsonl'): q = json.loads(l); D[q['id']] = q
bad = [l for l in sys.stdin if (h := l.split()[2]) not in D or D[h]['found'] or D[h]['not']]
print(''.join(bad[:20]), end=''); sys.exit(f'{len(bad)} files not searched, or with a find: not sent' if bad else 0)"
[ ! -e $1.git ] || { echo "$1.git is there already: take a new name"; exit 1; }; git init -q --bare $1.git; export GIT_AUTHOR_NAME="New History" GIT_AUTHOR_EMAIL=machinist@users.noreply.invalid GIT_COMMITTER_NAME="New History" GIT_COMMITTER_EMAIL=machinist@users.noreply.invalid GIT_ALTERNATE_OBJECT_DIRECTORIES=$M/.git/objects
n=$(git -C $1.git commit-tree $c^{tree} -m "files of $c"); git -C $1.git update-ref refs/heads/main $n; git -C $1.git symbolic-ref HEAD refs/heads/main; git -C $1.git repack -adq
unset GIT_ALTERNATE_OBJECT_DIRECTORIES; git -C $1.git fsck --connectivity-only; git -C $1.git log --format='%h %an %s'; du -sh $1.git
