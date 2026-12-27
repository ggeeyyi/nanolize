# Copyright (c) 2026 NVIDIA CORPORATION & AFFILIATES. All rights reserved.
# SPDX-License-Identifier: Apache-2.0

"""tools/launch.sh: `site_chose` and `runs_stamped`, the two questions a verb asks before it does more for a site
that chose a backend or a models mode, or for a run that was made as one.

    python3 tests/more/port_launch_chose.py TREE

The count of processes this test takes needs a PID namespace of the test's own. The tests' sandbox (tests/ck.sh)
is one. Run as above in the PID namespace of a machine, the test says NOT MADE for that count and makes the rest.

The two functions have no caller of their own to be tested through. The test takes them and need_install out of
tools/launch.sh as they are written there, with what stands between them at the top level of the script, and
runs that in a bash of its own that is set up as launch.sh sets itself up (set -eu, POOL, I, need_install
first). The pool is put together by hand: an install that holds the site reader of the tree, the file
need_install asks for, and a site file or none.

What is counted, not assumed:
  - every start of `python3`, the only program the two functions name: the one of the PATH notes each start;
  - every process and thread made while a function runs: the last number of /proc/loadavg is the process number
    given out last in this PID namespace, and the shell reads it before and after by itself (`read`, no process).
    Other programs of the machine can only add to that number, so the smallest of a few tries is taken. Part 0
    shows that the count sees a process when one is made.
The count of processes is taken in a PID namespace made for this test: the processes the test comes from lead to
process 1 of it, and no thread of the kernel is a process of it. The tests' sandbox is one, and a wrong count there
is a failure. In the PID namespace of a machine every other program moves that number all the time. There the
count is not tried: part 0 says NOT MADE and why, every line says what the starts of python3 showed in its place,
and the last line says it again. The starts of python3 are counted everywhere.
What the reader says is asked of the reader of the tree, in this process (siteconf.Site): the test holds the shell
to it and writes no answer of its own.

1. A site file without the keys `backend` and `models.mode`: nothing chosen, no process, no start of python3.
2. The two defaults written out (`backend` "slurm", `models.mode` "both"), with any white space between the
   words: the same. A default written out is the key left out.
3. A chosen key: true, SITE_BACKEND and SITE_MODELS are the reader's, exactly two processes (the shell that
   evaluates the reader's answer and ends, and python3), and a second question in the same shell starts none. One
   default written out beside a chosen key changes nothing.
4. A text that may have chosen and has not (a note that holds the word, a backend the reader refuses): the reader
   is asked once and the answer is no.
5. A pool with no INSTALL/site.json reads the file in force ($C2V_SITE of the shell, with a leading ~ read as the
   reader reads it), and a pool with one reads its own whatever the shell names. With neither: nothing chosen, no
   process.
6. runs_stamped: true exactly when a run that POOL/runs.txt lists has the record stamp.json; a stamp in a folder
   the list does not name is not looked at; a last line without a line end is read; no process.
7. Every line of tools/launch.sh of v0.1.0 is in the file of this tree, in its order: the functions were added,
   nothing was changed or moved. The file of v0.1.0 is tests/data/launch_v0.1.0.sh, held byte for byte to the id git gives it.
   One line is the declared exception: the home line of `check`, whose sentence about 1 GB reads today's words
   (the line of v0.1.0 and the line wanted in its place are both written in this file; neither is read from the
   tree's tools/launch.sh).
8. A \\u escape that spells a letter of the two words the text is searched for, `backend` and `mode` (a b c d e
   k m n o), puts the file to the reader, one question: a key written with one is a key for the reader, and the
   shell then says what the reader says. Each letter of each of the two keys is written so, with the hex digits
   in lower and in upper case. Such an escape in a note costs that one question and chooses nothing. Every other
   escape (the \\u00e9 of a name, a letter that is in neither word) asks nobody: no process.
9. The site file in force where this test runs: site_chose says what the reader says of it, and when its text
   holds no such escape and neither the word backend nor the word "mode", no process is made. Said as NOT MADE
   where no site file is in force.
10. What the caller's environment holds under the names the function keeps (SITE_ASKED, SITE_BACKEND, SITE_MODELS),
   each alone and together, set to a lie: on a pool that chose nothing the answer is the reader's, no, with no
   process; on a pool that chose, the reader's two words with one question.
11. A value of the site never becomes a command, and never an answer. Every text value of a site file that chose a
   mode, one after the other, ends in a line end and a line that would make a file if a shell took it for a
   command, and in a line that would name another mode if a shell took it for the reader's: no file is made, the
   two words are the reader's, and the shell of the script holds nothing of the value.
12. What a child of the script gets. The shell of the script keeps nothing of the reader's answer but the two
   words: after site_chose its names SITE_... are the three the function keeps and the ones the caller's
   environment held. A child of the script gets every name SITE_... of the caller's environment as the caller
   wrote it, and no other: the same as a child of the lines of v0.1.0 (need_install alone) gets, started
   beside it with the same environment, but for the three names the function keeps, which no program of v0.1.0
   has. Held on a pool that chose nothing, on one whose note holds the word (the reader is asked and says no), on
   pools that chose, and on a pool put together by hand whose site file the shell names; with a caller that holds
   no such name, and with one that holds every name the reader prints, the three, and one more, each set to a lie."""
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

tree = Path(sys.argv[1]).resolve()
tmp = tempfile.TemporaryDirectory()
root = Path(tmp.name).resolve()
sys.path.insert(0, str(tree))
import c2vtree  # noqa: E402,F401
sys.path.insert(0, str(tree / 'tests' / 'more'))
import siteconf  # noqa: E402
import _site_made  # noqa: E402

REFERENCE = 'v0.1.0'
launch = (tree / 'tools' / 'launch.sh').read_text()
started = root / 'started'
home = root / 'home'
for d in ('bin', 'home', 'sites'):
    (root / d).mkdir()
# `python3` of the PATH: this interpreter, each start noted. The shell that starts it becomes it (exec): one process.
(root / 'bin' / 'python3').write_text('#!/bin/sh\necho "python3 $*" >> %s\nexec %s "$@"\n' % (started, sys.executable))
(root / 'bin' / 'python3').chmod(0o755)
assert len(Path('/proc/loadavg').read_text().split()) == 5, '/proc/loadavg of this machine has no last process number'


def shared():
    """Why the PID namespace here is not one made for this test, or '' when it is one: no thread of the kernel is
    among the processes /proc shows (they are processes of the machine's own PID namespace only), and the processes
    this test comes from lead to process 1."""
    parent, kernel = {}, 0
    for d in Path('/proc').iterdir():
        if d.name.isdigit():
            try:
                fields = (d / 'stat').read_bytes().rpartition(b')')[2].split()
            except OSError:
                continue                                        # it ended meanwhile
            parent[int(d.name)] = int(fields[1])
            kernel += bool(int(fields[6]) & 0x00200000)         # PF_KTHREAD of the kernel's sched.h
    if kernel:
        return 'threads of the kernel are processes of this PID namespace, so it is the machine\'s own'
    pid, seen = os.getpid(), set()
    while pid != 1 and pid in parent and pid not in seen:
        seen.add(pid)
        pid = parent[pid]
    return '' if pid == 1 and 1 in parent else 'the processes this test comes from do not lead to process 1 of this PID namespace'


SHARED = shared()
COUNTED = not SHARED


def of(processes, python3):
    """A clause of a line: what the count of processes showed, or, where that count is not made, what the starts of
    python3 showed in its place."""
    return processes if COUNTED else python3 + ' (the count of processes: NOT MADE)'


def part():
    """The lines of tools/launch.sh from the first line of need_install to the last of runs_stamped, as they are
    written there: the three functions and what the script does between them at its top level, before any verb."""
    lines = launch.split('\n')
    at = []
    for name in ('need_install', 'site_chose', 'runs_stamped'):
        found = [i for i, line in enumerate(lines) if line == name + '() {']
        assert len(found) == 1, 'tools/launch.sh defines %s %d times' % (name, len(found))
        at.append(found[0])
    end = lines.index('}', at[2])
    assert at == sorted(at) and end < lines.index('case "$CMD" in'), 'the three functions stand in their order, before the verbs of the script'
    return '\n'.join(lines[at[0]:end + 1])


LOOK = 'look() { read -r _ _ _ _ "$1" < /proc/loadavg; }\n'
ASK = (root / 'ask.sh')
PLANT = '$(touch '                                              # how a planted command begins (part 11)
ASK.write_text('set -eu\nPOOL=$1; I=$POOL/install\n' + part() + '\n' + LOOK + '''need_install
look a
if site_chose; then r1=0; else r1=1; fi
look b
if site_chose; then r2=0; else r2=1; fi
look c
if runs_stamped; then r3=0; else r3=1; fi
look d
held=0                                              # the SITE_ names of this shell whose value holds a planted command, as a string
for name in ${!SITE_@}; do case "${!name:-}" in *'$(touch '*) held=$((held + 1)) ;; esac; done      # (a list without an item has no value)
names=${!SITE_@}
echo "$r1 $((b - a)) $r2 $((c - b)) $r3 $((d - c)) [${SITE_BACKEND:-}] [${SITE_MODELS:-}] $held [${names// /,}]"
''')
KEPT = {'SITE_ASKED', 'SITE_BACKEND', 'SITE_MODELS'}              # what the function keeps: this script's own names
ASKED = 2                                                       # the processes of one question: the shell that evaluates the answer and ends, and python3


def bash(script, *args, site=None, lie=None):
    env = dict(PATH='%s:/usr/bin:/bin' % (root / 'bin'), HOME=str(home), LANG='C.UTF-8', PYTHONDONTWRITEBYTECODE='1')
    env.update(lie or {})                                       # what a caller's environment holds under the function's names
    if site is not None:
        env[siteconf.ENV] = str(site)
    started.write_text('')
    p = subprocess.run(['bash', str(script)] + [str(a) for a in args], capture_output=True, text=True, env=env, timeout=120)
    assert p.returncode == 0 and p.stderr == '', '%s %s\nrc %s\n%s\n%s' % (script, args, p.returncode, p.stdout, p.stderr)
    return p.stdout.strip(), [x for x in started.read_text().splitlines() if x]


HELD = [0]                                                      # of the last ask(): the SITE_ names of the shell that held a planted command as a string


def ask(pool, site=None, most=(0, 0, 0), lie=None):
    """What the two functions say for a pool. (site_chose, the processes it made, site_chose asked again, the
    processes of that, runs_stamped, its processes, SITE_BACKEND, SITE_MODELS, the starts of python3.) The counts of
    processes are the smallest of up to twelve tries: another program of the machine can only add to one. Where the
    count is not made (COUNTED) the three are given as `most`, what the caller allows: what it holds of the answers
    and of the starts of python3 is then held as everywhere, and nothing is held of processes."""
    best = None
    for _ in range(12 if COUNTED else 1):
        out, pythons = bash(ASK, pool, site=site, lie=lie)
        r1, n1, r2, n2, r3, n3, backend, models, held, names = out.split(' ')
        HELD[0] = int(held)
        more = set(names[1:-1].split(',')) - KEPT - set(lie or {})
        assert not more, 'after site_chose the shell of the script holds names of the reader\'s answer: %s' % ' '.join(sorted(more))
        got = [int(n1), int(n2), int(n3)]
        best = got if best is None else [min(a, b) for a, b in zip(best, got)]
        if all(b <= m for b, m in zip(best, most)):
            break
    if not COUNTED:
        best = list(most)
    return (r1 == '0', best[0], r2 == '0', best[1], r3 == '0', best[2], backend[1:-1], models[1:-1], pythons)


def reader(f):
    """What the site reader of this tree says file f chose: (backend, models mode), ('', '') for a site that chose
    nothing and for a file it refuses. As siteconf.py sh prints SITE_BACKEND and SITE_MODELS."""
    try:
        s = siteconf.Site(Path(f))
    except siteconf.SiteError:
        return '', ''
    got = (s.backend, s.models_mode)
    return ('', '') if got == (siteconf.BACKENDS[0], siteconf.MODES[0]) else got


def pool_of(name, sitefile=None):
    """A pool put together by hand: POOL/install with the site reader of the tree and the file need_install asks
    for, and a copy of `sitefile` as its site.json or none."""
    pool = root / 'pools' / name
    (pool / 'install' / 'node').mkdir(parents=True)
    (pool / 'install' / 'node' / 'agent.py').write_text('')
    shutil.copy(tree / 'siteconf.py', pool / 'install' / 'siteconf.py')
    if sitefile is not None:
        shutil.copy(sitefile, pool / 'install' / 'site.json')
    return pool


base = _site_made.made(root / 'made', siteconf.KINDS)


def site_of(name, text=None, **choice):
    """A site file: the made-up one plus `choice` (group.key written group__key), or the text given."""
    content = json.loads(json.dumps(base))
    for key, value in choice.items():
        group, _, k = key.partition('__')
        if k:
            content.setdefault(group, {})[k] = value
        else:
            content[group] = value
    f = root / 'sites' / (name + '.json')
    f.write_text(json.dumps(content, indent=1) if text is None else text(json.dumps(content, indent=1)))
    return f


# ---------------------------------------------------------------- 0. the count sees a process when one is made
SEEN = root / 'seen.sh'
SEEN.write_text('set -eu\n' + LOOK + 'look a\nx=${HOME//[[:space:]]/}; [ -f "$0" ] && IFS= read -r -d "" x < "$0" || true\nlook b\n/usr/bin/true\nlook c\n'
                'x="$(exec python3 -B -c pass)"\nlook d\nx=$(eval "$(exec python3 -B -c pass)"; printf a)\nlook e\n'
                'echo "$((b - a)) $((c - b)) $((d - c)) $((e - d))"\n')
best = None
for _ in range(12 if COUNTED else 1):
    out, pythons = bash(SEEN)
    got = [int(x) for x in out.split()]
    best = got if best is None else [min(a, b) for a, b in zip(best, got)]
    if best == [0, 1, 1, ASKED]:
        break
assert len(pythons) == 2, 'one question to python3 is one start of it, noted by the one of the PATH: %r' % (pythons,)
if COUNTED:
    assert best == [0, 1, 1, ASKED], ('the count of processes: what the shell does alone is 0, one program is 1, one `$(exec python3)` is 1, and an answer '
                                      'evaluated in a shell of its own is %d: %s' % (ASKED, best))
    print('0 ok: between two looks at /proc/loadavg the words of the shell make 0 processes, one program 1, one `$(exec python3)` 1, and one question '
          'whose answer is evaluated in a shell of its own %d' % ASKED)
else:
    print('0 NOT MADE: the count cannot be taken here (PIDs shared with the node): %s, and every other program moves the last number of '
          '/proc/loadavg (one try here read %s where 0 1 1 2 is right). The count is taken in a PID namespace made for this test; the tests\' '
          'sandbox is one. The starts of python3 are counted here as everywhere: 1 for one question' % (SHARED, ' '.join(str(x) for x in best)))

# ---------------------------------------------------------------- 1. and 2. nothing chosen: no process
plain = site_of('plain')
written = site_of('written', backend='slurm', models__mode='both')
spread = site_of('spread', backend='slurm', models__mode='both',
                 text=lambda t: t.replace('"backend": "slurm"', '"backend"\t:\n\n      "slurm"').replace('"mode": "both"', '"mode" \n : "both"'))
tight = site_of('tight', backend='slurm', models__mode='both', text=lambda t: json.dumps(json.loads(t), separators=(',', ':')))
assert '"backend"\t:\n\n      "slurm"' in spread.read_text() and '"mode" \n : "both"' in spread.read_text() and '"mode":"both"' in tight.read_text()
assert 'backend' not in plain.read_text() and '"mode"' not in plain.read_text()
for f in (plain, written, spread, tight):
    assert reader(f) == ('', ''), 'the reader: %s chose nothing' % f.name
    got = ask(pool_of(f.stem, f))
    assert got == (False, 0, False, 0, False, 0, '', '', []), '%s: nothing chosen, no process, no start of python3: %r' % (f.name, got)
print('1 ok: a site file without the two keys: site_chose says no and %s' % of('makes no process', 'starts no python3'))
print('2 ok: the two defaults written out, with any white space between the words: the same')

# ---------------------------------------------------------------- 3. a chosen key: the reader's answer, two processes
local = {'backend': 'local'}
for key, (kind, empty) in siteconf.LOCAL.items():              # what the reader of this tree demands of a site of one machine
    if not empty:
        local[key.replace('.', '__')] = {str: str(root / 'made' / 'made-state'), list: [0], dict: {}}[kind]
chosen = [site_of('codex', models__mode='codex'), site_of('claude', models__mode='claude'),
          site_of('codex-slurm', backend='slurm', models__mode='codex'), site_of('local', **local),
          site_of('local-both', models__mode='both', **local), site_of('local-codex', models__mode='codex', **local)]
for f in chosen:
    want = reader(f)
    assert want != ('', '') and want[0] and want[1], 'the reader: %s chose (%r)' % (f.name, want)
    got = ask(pool_of(f.stem, f), most=(ASKED, 0, 0))
    assert got[:8] == (True, ASKED, True, 0, False, 0) + want, '%s: chosen, the reader\'s two words, two processes and none for the second question: %r' % (f.name, got)
    assert len(got[8]) == 1 and got[8][0].endswith('/install/siteconf.py sh'), 'one start of python3, the site reader of the install: %r' % (got[8],)
assert reader(chosen[0]) == ('slurm', 'codex') and reader(chosen[2]) == ('slurm', 'codex') and reader(chosen[3]) == ('local', 'both') == reader(chosen[4])
print('3 ok: %d site files that chose: site_chose says yes, SITE_BACKEND and SITE_MODELS are the reader\'s, %s'
      % (len(chosen), of('two processes (the shell that evaluates the answer, and python3), none when asked again', 'one start of python3 for the two questions')))

# ---------------------------------------------------------------- 4. may have chosen, and has not
maybe = [site_of('note', _note={'mode': 'both, codex or claude', 'backend': 'see docs/SITE.md'}), site_of('refused', backend='made-up-backend'),
         site_of('refused-mode', models__mode='made-up-mode')]
for f in maybe:
    assert reader(f) == ('', ''), f.name
    got = ask(pool_of(f.stem, f), most=(ASKED, 0, 0))
    assert got[:8] == (False, ASKED, False, 0, False, 0, '', '') and len(got[8]) == 1, '%s: the reader is asked once and says no: %r' % (f.name, got)
print('4 ok: a note that holds the words, and a value the reader refuses: the reader is asked once, and nothing is chosen')

# ---------------------------------------------------------------- 5. the file in force
byhand = pool_of('byhand')                                      # no INSTALL/site.json
got = ask(byhand, site=chosen[0], most=(ASKED, 0, 0))
assert got[:8] == (True, ASKED, True, 0, False, 0, 'slurm', 'codex') and len(got[8]) == 1, 'no site.json in the install: the file the shell names is read: %r' % (got,)
got = ask(byhand, site=chosen[3], most=(ASKED, 0, 0))
assert got[:8] == (True, ASKED, True, 0, False, 0, 'local', 'both'), got
for f in (plain, written):
    assert ask(byhand, site=f) == (False, 0, False, 0, False, 0, '', '', []), 'no site.json in the install, the shell names a file that chose nothing'
assert ask(byhand) == (False, 0, False, 0, False, 0, '', '', []), 'no site file at all: nothing chosen, no process (the next program says there is none)'
assert ask(byhand, site=root / 'sites' / 'not-there.json') == (False, 0, False, 0, False, 0, '', '', []), 'a file that is not there'
got = ask(pool_of('own-plain', plain), site=chosen[0])
assert got == (False, 0, False, 0, False, 0, '', '', []), 'a pool with its own site.json reads that one, whatever the shell names: %r' % (got,)
got = ask(pool_of('own-codex', chosen[0]), site=plain, most=(ASKED, 0, 0))
assert got[:8] == (True, ASKED, True, 0, False, 0, 'slurm', 'codex'), got
shutil.copy(chosen[1], home / 'mine.json')                      # a leading ~ is the home, as the reader reads it
got = ask(byhand, site='~/mine.json', most=(ASKED, 0, 0))
assert got[:8] == (True, ASKED, True, 0, False, 0) + reader(home / 'mine.json') and len(got[8]) == 1, '~/FILE: %r' % (got,)
shutil.copy(plain, home / 'mine.json')
assert ask(byhand, site='~/mine.json') == (False, 0, False, 0, False, 0, '', '', []), '~/FILE that chose nothing: no process'
got = ask(byhand, site='~made-up-account-of-this-test/site.json', most=(ASKED, 0, 0))
assert got[:8] == (False, ASKED, False, 0, False, 0, '', '') and len(got[8]) == 1, 'the home of another account: only the reader knows it, so it is asked: %r' % (got,)
print('5 ok: a pool with no site.json in its install reads the file the shell names (also ~/FILE); a pool with one reads its own; '
      'with neither nothing is chosen and %s' % of('no process is made', 'no python3 is started'))

# ---------------------------------------------------------------- 6. runs_stamped
pool = pool_of('runs', plain)
runs = [pool / 'one', pool / 'two', pool / 'three']
for r in runs + [pool / 'unlisted']:
    r.mkdir()


def stamped(text):
    (pool / 'runs.txt').write_text(text)
    got = ask(pool)
    assert got[:4] == (False, 0, False, 0) and got[5] == 0 and got[8] == [], 'no process: %r' % (got,)
    return got[4]


assert not (pool / 'runs.txt').exists() and ask(pool) == (False, 0, False, 0, False, 0, '', '', []), 'a pool without runs.txt'
listed = ''.join('%s\n' % r for r in runs)
assert stamped('') is False and stamped(listed) is False, 'runs without the record'
(pool / 'unlisted' / siteconf.MADE).write_text(json.dumps(dict(backend='local', models='codex')))
assert stamped(listed) is False, 'a stamp in a folder that runs.txt does not list is not looked at'
(pool / 'three' / siteconf.MADE).write_text(json.dumps(dict(backend='slurm', models='codex')))
assert siteconf.made(pool / 'three') and not siteconf.made(pool / 'one')
assert stamped(listed) is True and stamped(listed.rstrip('\n')) is True, 'the last line is read with and without its line end'
assert stamped('\n   \n%s\n\n' % runs[2]) is True and stamped('%s\n%s\n' % (runs[0], runs[1])) is False
print('6 ok: runs_stamped says yes exactly when a run of POOL/runs.txt has %s, and %s' % (siteconf.MADE, of('makes no process', 'starts no python3')))

# ---------------------------------------------------------------- 7. nothing of the reference's launch.sh is changed (one declared exception: the home line of `check`)
# The file of v0.1.0 is data of the tree, held byte for byte to the id git gives it: `git rev-parse <v0.1.0>:tools/launch.sh` says the same in a clone with its history.
REF_FILE, REF_BLOB = tree / 'tests' / 'data' / 'launch_v0.1.0.sh', '81881fe30703894e499486951936930ee306b914'
ref = REF_FILE.read_bytes()                                    # no git is asked: the part is made in a tree with its history and in one without
assert hashlib.sha1(b'blob %d\0' % len(ref) + ref).hexdigest() == REF_BLOB, (
    '%s is not tools/launch.sh of %s byte for byte (the id git gives that file is %s): what part 7 lays beside this tree\'s file was changed'
    % (REF_FILE.relative_to(tree), REFERENCE, REF_BLOB))
was, now, i = ref.decode().split('\n'), launch.split('\n'), 0
# The one declared exception. v0.1.0 printed beside the home's free space that the nodes stop taking sessions under 1 GB, which no node does: a node
# writes an alarm and goes on, and it is `check` that says NOT OK. Both lines are written here; neither is read from this tree's file.
HOME_WAS = "say(st.f_bavail * st.f_frsize / 1e9 >= 1.0, 'home: %.1f GB free (the nodes stop taking sessions under 1 GB)' % (st.f_bavail * st.f_frsize / 1e9))"
HOME_NOW = "say(st.f_bavail * st.f_frsize / 1e9 >= 1.0, 'home: %.1f GB free (under 1 GB this check says NOT OK; a node that runs writes an alarm and goes on)' % (st.f_bavail * st.f_frsize / 1e9))"
assert was.count(HOME_WAS) == 1 and HOME_NOW not in was, ('the home line of %s is not in %s exactly once: the declared exception of part 7 names a line that is not there'
                                                          % (REFERENCE, REF_FILE.relative_to(tree)))
was[was.index(HOME_WAS)] = HOME_NOW
for line in now:
    if i < len(was) and line == was[i]:
        i += 1
assert i == len(was), ('line %d of tools/launch.sh of %s is not in this tree\'s file at its place: a line was changed, moved or taken out\n%s'
                       % (i + 1, REFERENCE, was[i]))
print('7 ok: %d of the %d lines of tools/launch.sh of %s (%s, held to the id git gives it) are in this tree\'s file, in their order, and the one other, '
      'the home line of `check`, stands at its place in today\'s words about 1 GB (the declared exception); %d lines were added'
      % (ref.count(b'\n') - 1, ref.count(b'\n'), REFERENCE, REF_FILE.relative_to(tree), len(now) - len(was)))

# ---------------------------------------------------------------- 8. a \u escape of a letter of the two words puts the file to the reader
ESC = '\\u'                                                    # a backslash and the letter u, as a JSON text holds them
SPELLS = re.compile(r'\\u006[1-5bdefBDEF]')                     # an escape that spells one of a b c d e k m n o


def spelled(word, i, upper):
    """`word` with its letter i written as an escape, the hex digits in lower or in upper case."""
    code = '%04x' % ord(word[i])
    return word[:i] + ESC + (code.upper() if upper else code) + word[i + 1:]


assert sorted(set('backend' + 'mode')) == list('abcdekmno') and all(SPELLS.fullmatch(spelled(c, 0, False)) for c in 'abcdekmno')
escaped = []
for word, choice, want in (('backend', local, ('local', 'both')), ('mode', {'models__mode': 'codex'}, ('slurm', 'codex'))):
    for i in range(len(word)):
        for upper in (False, True):
            key = spelled(word, i, upper)
            if upper and key == spelled(word, i, False):        # no letter among its hex digits: one way to write it
                continue
            f = site_of('esc-%s-%d%s' % (word, i, '-upper' if upper else ''), text=lambda t, key=key, word=word: t.replace('"%s"' % word, '"%s"' % key), **choice)
            text = f.read_text()
            assert '"%s"' % key in text and '"%s"' % word not in text and SPELLS.search(text), 'the text of %s writes the key `%s` as %s' % (f.name, word, key)
            assert reader(f) == want, 'the reader sees the key that %s writes as %s (%r)' % (f.name, key, reader(f))
            got = ask(pool_of(f.stem, f), most=(ASKED, 0, 0))
            assert got[:8] == (True, ASKED, True, 0, False, 0) + want and len(got[8]) == 1, '%s (%s): the shell says what the reader says, one question: %r' % (f.name, key, got)
            escaped.append(key)
assert len(escaped) == 15 and len(set(escaped)) == 15, escaped     # backend: 7 letters, k and n in two cases; mode: 4 letters, m and o in two cases
both = site_of('esc-both', models__mode='claude', text=lambda t: t.replace('"mode"', '"m%s006Fde"' % ESC).replace('"backend"', '"b%s0061ckend"' % ESC), **local)
got = ask(pool_of(both.stem, both), most=(ASKED, 0, 0))
assert reader(both) == ('local', 'claude') and got[:8] == (True, ASKED, True, 0, False, 0, 'local', 'claude') and len(got[8]) == 1, got
asked = [site_of('esc-default', backend='slurm', text=lambda t: t.replace('"backend"', '"b%s0061ckend"' % ESC)),
         site_of('esc-note-letter', _note='LETTER', text=lambda t: t.replace('LETTER', 'a letter of the words: %s006e' % ESC))]
for f in asked:
    assert SPELLS.search(f.read_text()) and reader(f) == ('', ''), f.name
    got = ask(pool_of(f.stem, f), most=(ASKED, 0, 0))
    assert got[:8] == (False, ASKED, False, 0, False, 0, '', '') and len(got[8]) == 1, '%s: one question, and nothing is chosen: %r' % (f.name, got)
others = ''.join('%s%04x' % (ESC, ord(c)) for c in 'fghijlpqABDEKMNO0') + ''.join('%s%04X' % (ESC, n) for n in (0x6A, 0x6C, 0xE9, 0x2713, 0x60, 0x66, 0x70, 0x161, 0x1F600 >> 4))
silent = [site_of('esc-name', _note='caf\u00e9 and \u2713'), site_of('esc-name-written', backend='slurm', models__mode='both', _note='caf\u00e9'),
          site_of('esc-other-letters', _note='OTHERS', text=lambda t: t.replace('OTHERS', others)),
          site_of('esc-in-value', text=lambda t: t.replace('made-account', 'made-acc%s00f6unt-%s0066' % (ESC, ESC)))]
for f in silent:
    text = f.read_text()
    assert ESC in text and not SPELLS.search(text) and reader(f) == ('', ''), '%s holds escapes, none of a letter of the two words, and chose nothing' % f.name
    got = ask(pool_of(f.stem, f))
    assert got == (False, 0, False, 0, False, 0, '', '', []), '%s: an escape that spells no letter of the two words asks nobody: %r' % (f.name, got)
for f in (plain, written, spread, tight):
    assert '\\' not in f.read_text(), 'the files of 1 and 2 hold no backslash: theirs was the rule of the text'
print('8 ok: %d site files whose key is written with a \\u escape, each letter of `backend` and of `mode` in turn and the hex digits in both cases: site_chose says what '
      'the reader says, %s; such an escape in a note or in a default written out: one question, nothing chosen; %d site files that chose nothing and hold other '
      'escapes (the e of a name, a check mark, letters of neither word): %s'
      % (len(escaped) + 1, of('two processes', 'one start of python3'), len(silent), of('no process', 'no start of python3')))

# ---------------------------------------------------------------- 9. the site file in force where this test runs
here = siteconf.path()
if not here.is_file():
    print('9 NOT MADE: no site file is in force where this test runs')
else:
    text, want = here.read_text(), reader(here)
    silent = not SPELLS.search(text) and 'backend' not in text and '"mode"' not in text
    got = ask(byhand, site=here, most=(0 if silent else ASKED, 0, 0))
    assert got[0] == (want != ('', '')) and got[6:8] == want, 'the site file in force: the shell says what the reader says: %r, %r' % (got, want)
    if silent:
        assert want == ('', '') and got == (False, 0, False, 0, False, 0, '', '', []), 'the site file in force chose nothing: no process: %r' % (got,)
    else:
        assert got[1] <= ASKED and len(got[8]) <= 1, got
    print('9 ok: the site file in force here %s; site_chose says %s, as the reader does, and %s for it'
          % ('holds no escape of a letter of the two words, not the word backend and not the word "mode"' if silent else 'holds such an escape or one of the two words',
             'yes (%s, %s)' % want if got[0] else 'no',
             of('makes %d process%s' % (got[1], '' if got[1] == 1 else 'es'), 'starts python3 %d time%s' % (len(got[8]), '' if len(got[8]) == 1 else 's'))))

# ---------------------------------------------------------------- 10. the caller's environment does not answer for the site
NOTHING = (False, 0, False, 0, False, 0, '', '', [])


def lies(asked):
    """What a caller may hold under the three names the function keeps, each alone and together. `asked`: the
    file the function would remember having asked about."""
    said = dict(SITE_ASKED='of %s' % asked, SITE_BACKEND='local', SITE_MODELS='codex')
    out = [{k: said[k] for k in keys} for keys in (('SITE_ASKED',), ('SITE_BACKEND',), ('SITE_MODELS',), ('SITE_ASKED', 'SITE_BACKEND'),
                                                   ('SITE_ASKED', 'SITE_MODELS'), ('SITE_BACKEND', 'SITE_MODELS'), tuple(said))]
    return out + [dict(said, SITE_ASKED='of '), dict(said, SITE_MODELS='claude', SITE_BACKEND='slurm')]


tried = 0
for f in (plain, written):
    own = pool_of('lie-' + f.stem, f)
    for lie in lies(own / 'install' / 'site.json'):
        got = ask(own, lie=lie)
        assert got == NOTHING, '%s, the caller holds %r: nothing is chosen and no process is made: %r' % (f.name, lie, got)
        tried += 1
    for lie in lies(f):                                         # a pool with no site.json in its install: the file the shell names
        got = ask(byhand, site=f, lie=lie)
        assert got == NOTHING, '%s named by the shell, the caller holds %r: %r' % (f.name, lie, got)
        tried += 1
for lie in lies(''):                                            # and no site file at all
    assert ask(byhand, lie=lie) == NOTHING, 'no site file, the caller holds %r' % (lie,)
    tried += 1
own = pool_of('lie-codex', chosen[0])
for lie in lies(own / 'install' / 'site.json'):
    got = ask(own, most=(ASKED, 0, 0), lie=lie)
    assert got[:8] == (True, ASKED, True, 0, False, 0) + reader(chosen[0]) and len(got[8]) == 1, 'a site that chose, the caller holds %r: the reader\'s two words, one question: %r' % (lie, got)
    tried += 1
print('10 ok: %d times the caller held SITE_ASKED, SITE_BACKEND or SITE_MODELS, alone or together, set to a lie: site_chose says what the reader says, and %s'
      % (tried, of('makes no process for a site that chose nothing, two for a site that chose', 'starts no python3 for a site that chose nothing, one for a site that chose')))

# ---------------------------------------------------------------- 11. a value of the site is never a command and never an answer
MARK = root / 'MARK'
planted = '\nSITE_MODELS=%s%s) #\nSITE_MODELS=claude\nSITE_BACKEND=local\n' % (PLANT, MARK)


def places(content, at=()):
    """Where a site file's content holds a text value: the keys that lead to each, a list's item by its number."""
    if isinstance(content, dict):
        return [p for k, v in content.items() for p in places(v, at + (k,))]
    if isinstance(content, list):
        return [p for i, v in enumerate(content) for p in places(v, at + (i,))]
    return [at] if isinstance(content, str) else []


with_mode = json.loads(json.dumps(base))
with_mode['models']['mode'] = 'codex'
with_mode['box']['aliases'] = ['/' + 'home' + '/made-earlier']       # an earlier name of the session's home, as the reader takes one
where = [p for p in places(with_mode) if p != ('models', 'mode')]
assert len(where) >= 16 and ('slurm', 'account') in where and ('home',) in where and ('box', 'hide', 0) in where, where
taken, refused, strings = 0, 0, 0
for n, at in enumerate(where):
    content = json.loads(json.dumps(with_mode))
    inner = content
    for k in at[:-1]:
        inner = inner[k]
    inner[at[-1]] += planted
    f = root / 'sites' / ('plant-%d.json' % n)
    f.write_text(json.dumps(content, indent=1))
    want = reader(f)
    assert want in (('slurm', 'codex'), ('', '')), 'the reader: %s with a planted value chose codex, or is refused: %r' % ('.'.join(str(k) for k in at), want)
    got = ask(pool_of(f.stem, f), most=(ASKED, 0, 0))
    key = '.'.join(str(k) for k in at)
    assert not MARK.exists(), 'the value of `%s` became a command: the shell made %s' % (key, MARK)
    assert got[:8] == (want != ('', ''), ASKED, want != ('', ''), 0, False, 0) + want and len(got[8]) == 1, \
        'the value of `%s` holds lines that look like the reader\'s: the shell says what the reader says (%r), one question: %r' % (key, want, got)
    handed = want != ('', '') and PLANT in siteconf.Site(f).shell()      # the reader hands the value on: the evaluation met it
    assert HELD[0] == 0, 'the value of `%s`: %d names of the shell of the script hold it; that shell keeps the two words and nothing else' % (key, HELD[0])
    taken, refused, strings = taken + (want != ('', '')), refused + (want == ('', '')), strings + handed
assert taken and strings, 'the reader took none of the planted values (%d refused): this part showed nothing' % refused
print('11 ok: %d text values of a site file that chose a mode, each ending in a line that would be a command and in lines that would be another answer: '
      'no file was made and the two words stayed the reader\'s; the reader took %d of the files (its answer held the value in %d: the shell of the script '
      'held it in none) and refused %d' % (len(where), taken, strings, refused))

# ---------------------------------------------------------------- 12. what a child of the script gets
lines = launch.split('\n')
first = lines.index('need_install() {')
alone = '\n'.join(lines[first:lines.index('}', first) + 1])
assert hashlib.sha256(alone.encode()).hexdigest() == 'b1b8ca166a88e1746cbfa0f8e0b116ea36684d37885d53ed27c87e93004a338e' and '\n%s\n' % alone in ref.decode(), \
    'need_install is no longer the five lines of %s: what a child of that script gets is not shown by these lines' % REFERENCE
WAS, NOW = root / 'was.sh', root / 'now.sh'                       # the lines of the reference before a verb, and the ones of this tree with the question
WAS.write_text('set -eu\nPOOL=$1; I=$POOL/install\n' + alone + '\nneed_install\n/usr/bin/env -0 > "$2"\n')
NOW.write_text('set -eu\nPOOL=$1; I=$POOL/install\n' + part() + '''
need_install
if site_chose; then r=0; else r=1; fi
names=${!SITE_@}
/usr/bin/env -0 > "$2"
if site_chose; then r=$r; fi
/usr/bin/env -0 > "$3"
echo "$r [${SITE_BACKEND:-}] [${SITE_MODELS:-}] [${names// /,}]"
''')


def child(f):
    """The names SITE_... and the site file's name in an environment that `env -0` wrote."""
    env = dict(x.split('=', 1) for x in f.read_text().split('\0') if x)
    return {k: v for k, v in env.items() if k.startswith('SITE_') or k == siteconf.ENV}


def children(pool, site=None, lie=None):
    """(what site_chose said, the two words, the names the shell holds, the starts of python3, the child of this
    tree's lines, its child after a second question, the child of the reference's lines): each child's names SITE_..."""
    a, b, c = root / 'child-a', root / 'child-b', root / 'child-c'
    bash(WAS, pool, c, site=site, lie=lie)
    out, pythons = bash(NOW, pool, a, b, site=site, lie=lie)
    r, backend, models, names = out.split(' ')
    return r == '0', (backend[1:-1], models[1:-1]), set(names[1:-1].split(',')), pythons, child(a), child(b), child(c)


every = sorted(set(re.findall(r'^(SITE_\w+)=', siteconf.Site(chosen[5]).shell() + siteconf.Site(chosen[0]).shell(), re.M)))
assert len(every) >= 20 and 'SITE_ACCOUNT' in every and 'SITE_FILE' in every and 'SITE_HIDE' in every and KEPT - {'SITE_ASKED'} <= set(every), every
cases, shown = [('a site that chose nothing', pool_of('child-plain', plain), None, plain, 0),
                ('the two defaults written out', pool_of('child-written', written), None, written, 0),
                ('a note that holds the word', pool_of('child-note', maybe[0]), None, maybe[0], 1),
                ('a site that chose a mode', pool_of('child-codex', chosen[0]), None, chosen[0], 1),
                ('a site of one machine', pool_of('child-local', chosen[5]), None, chosen[5], 1),
                ('a key written with an escape', pool_of('child-esc', both), None, both, 1),
                ('a pool put together by hand, the shell names a site that chose', byhand, chosen[1], chosen[1], 1),
                ('a pool put together by hand, the shell names a site that chose nothing', byhand, plain, plain, 0)], 0
for what, pool, site, f, questions in cases:
    own = pool / 'install' / 'site.json'
    said = dict({k: 'lie-%s' % k.lower() for k in every}, SITE_ASKED='of %s' % (own if site is None else site), SITE_BACKEND='local', SITE_MODELS='claude',
                SITE_OTHER='kept')
    for lie in ({}, said, {k: v for k, v in said.items() if k not in KEPT}):
        chose, words, names, pythons, new, again, was = children(pool, site=site, lie=lie)
        text = '%s, the caller holds %d names SITE_...' % (what, len(lie))
        assert (chose, words) == (reader(f) != ('', ''), reader(f)) and len(pythons) == questions, '%s: the answer is the reader\'s, %d question: %r %r %r' % (
            text, questions, chose, words, pythons)
        assert names == KEPT | set(lie), '%s: the shell of the script holds the three names the function keeps and the caller\'s, no other: %s' % (text, sorted(names))
        want = dict(lie)
        if site is None:
            want[siteconf.ENV] = str(own)                       # need_install names the pool's own copy to every child
        else:
            want[siteconf.ENV] = str(site)
        assert was == want, '%s: a child of the lines of %s gets the caller\'s names as the caller wrote them: %r' % (text, REFERENCE, was)
        for got in (new, again):
            assert got == {k: v for k, v in was.items() if k not in KEPT}, (
                '%s: a child of the script gets other names SITE_... than a child of the lines of %s (but for the three the function keeps):\n%s' % (
                    text, REFERENCE, '\n'.join('%s: here %r, there %r' % (k, got.get(k), was.get(k)) for k in sorted(set(got) | set(was)) if got.get(k) != was.get(k) and k not in KEPT)
                    or 'one of the three names the function keeps is handed on: %s' % sorted(set(got) & KEPT)))
        shown += 1
print('12 ok: %d times a child of the script was laid beside a child of the lines of %s, started with the same environment (%d sites; a caller with no name SITE_..., '
      'with the %d names the reader prints, the three the function keeps and one more, each a lie, and with all but the three): the child gets every name the caller '
      'held, as the caller wrote it, and no other; but for SITE_ASKED, SITE_BACKEND and SITE_MODELS, which the script drops, the two children get the same; the shell of '
      'the script holds nothing of the reader\'s answer but the two words' % (shown, REFERENCE, len(cases), len(every)))
print('port_launch_chose ok' if COUNTED else 'port_launch_chose ok; NOT MADE here: the count of processes (PIDs shared with the node)')
