# Copyright (c) 2026 NVIDIA CORPORATION & AFFILIATES. All rights reserved.
# SPDX-License-Identifier: Apache-2.0

"""siteconf.made(run) keeps its answer: the stamp of a run is asked of the file system once per process and run folder,
and a kept answer that names a backend or a mode is held to the file it was read from.

Every folder here is made up, in a fresh folder. No site file is read, no login, nothing is started but python3
(and strace, where the machine has one that may run).

1. One look, whoever asks. Three callers ask one run folder in one process, each several times and each by another
   name of the folder (a str, a Path, a slash at its end, `/./` and `//` in it). A run without the file: the calls
   to the file system that name stamp.json are 2 in total, not 2 each (exists, is_symlink), and none ever after.
   The same for a file that says `slurm` and `both` (exists, open). A run with a stamp: 2 at the first question
   (exists, open) and exactly one stat at each later one, and the file is not opened again. A process that
   lives on pays nothing more for a run without a stamp: after 1,000 more questions the count is what it was.
   Counted twice: in the process, at pathlib and at the module os as siteconf sees it, and by strace on a whole
   process where strace runs (the last line says which).
2. A stamp that appears after the first question changes nothing: the answer stays {} and nothing is asked.
   fresh=True reads the file again (2 calls) and every caller sees the new answer at its next question, by every
   name. A stamp that is gone is not answered any more.
3. Three run folders in one process do not mix, before and after a fresh read of one of them.
4. An error is not kept: a file that is no stamp is an error at each call and is read again at each call; when the
   file is a stamp again the next plain question says so. A stamp that turns into a file that is no stamp is an
   error too, not the stamp of before. A fresh read that fails leaves nothing kept.
5. What comes back is the caller's own dict: a caller that changes it changes nothing for the next one.
6. Sixteen threads that ask two new folders at the same moment make 2 calls for each folder, and one stat for
   each later question of the one that has a stamp.
7. A relative name is the folder it names now: after a chdir the same word is another folder, and is asked.
   The working directory: a name from the root never asks for it (counted over every question of the rows
   before and after this one); a relative name asks for it once at every question, with or without a stamp.
8. A name used again. A run folder with a stamp that is removed and made again under the same name, without a
   stamp or with another, is answered as it is now. Each part of what a kept answer is held to is seen alone:
   another file with the same time and size, another time, another size. The time counts as the file system
   keeps it. Where a time is STORED to the nanosecond, a stamp written again in place with the same size and a
   time 0.3 s later is seen. The times of this row are set by hand: that part asks how fine a time is stored,
   and it does not meet the clock tick a real writing takes its time from (some milliseconds on a local disk;
   two writings in place inside one tick are not told apart there either). Where a time is kept in whole
   seconds (some shared file systems), two such writings inside one second are not told apart: shown here with
   times cut to whole seconds. A file that is the same in all of them is not read (one stat): that is the limit
   of it, and fresh=True reads.
9. `..` and links. A name with `..` behind a link is answered with what the file system says, not with the stamp
   of the folder its text would name. A link to a run folder is asked by itself, and when the link names another
   run the answer is that run's.
10. `siteconf._made.clear()` is the whole reset: after it nothing is kept, as in a new process.
11. A fork while a thread is inside made(): the child asks other folders and is answered (it does not wait for
    a lock that nobody in it will open).
12. `import siteconf` loads no module from a file that the imports of the reference's siteconf.py do not load. No
    site file is read for any of it.
13. siteconf.there(run): does a name stamp.json stand in the run folder at this moment. Eleven cases, each held
    against made(run, fresh=True): no folder, a folder without the file, a run folder that is a file (False, and
    made() says {}); a file that says the defaults (True, and made() says {}); a stamp, a link to a stamp (True,
    the stamp); a link to a file that says the defaults (True, {}); a file that is no stamp, a folder of that
    name, a link to nothing, a link in a loop (True, and made() raises ValueError). Where there() says False,
    made() never raises and never has a stamp. The calls: one exists, and one is_symlink when the exists finds
    nothing; the file is never opened; nothing is kept (siteconf._made does not grow, and a name that goes or
    comes is answered at once). The two differ by time, shown once: a stamp that appears after made() was asked
    is there, and made() still says {}. Nothing in siteconf.py asks there(): made() and its readers do not."""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import threading
import time
from pathlib import Path

tree = Path(sys.argv[1]).resolve()
sys.path.insert(0, str(tree))
import c2vtree  # noqa: E402,F401
import siteconf  # noqa: E402

tmp = Path(tempfile.mkdtemp(prefix='port_s0_kept-')).resolve()
LOCAL = dict(backend='local', models='codex')
CLAUDE = dict(backend='slurm', models='claude')
SAME = dict(backend='slurm', models='codex')         # written out, it is as long as LOCAL
assert siteconf.MADE == 'stamp.json' and LOCAL['backend'] in siteconf.BACKENDS and CLAUDE['models'] in siteconf.MODES


def text(stamp):
    return json.dumps(stamp, indent=1, sort_keys=True)


assert len(text(SAME)) == len(text(LOCAL)) != len(text(CLAUDE))

# ---- the counter. Every call that asks the file system about a path whose last name is stamp.json: the methods of
# a Path (counted once, at the outermost one), and the functions of os and os.path as siteconf sees them.
calls = []
lock = threading.Lock()
inside = threading.local()


def ours(p):
    try:
        return isinstance(p, (str, os.PathLike)) and str(os.fspath(p)).rsplit('/', 1)[-1] == siteconf.MADE
    except Exception:
        return False


def counted(name):
    real = getattr(Path, name)

    def method(self, *a, **k):
        if getattr(inside, 'path', False) or not ours(self):
            return real(self, *a, **k)
        with lock:
            calls.append(name)
        inside.path = True
        try:
            return real(self, *a, **k)
        finally:
            inside.path = False
    setattr(Path, name, method)


for m in ('exists', 'is_symlink', 'is_file', 'is_dir', 'read_text', 'read_bytes', 'open', 'stat', 'lstat', 'samefile', 'resolve'):
    counted(m)


class Seen:
    """A module as siteconf sees it: the same, but a call of one of `names` about a stamp.json is counted."""

    def __init__(self, real, said, names, more=None):
        self.__dict__.update(_real=real, _said=said, _names=names, _more=more or {})

    def __getattr__(self, name):
        if name in self._more:
            return self._more[name]
        got = getattr(self._real, name)
        if name not in self._names:
            return got

        def call(p, *a, **k):
            if ours(p):
                with lock:
                    calls.append(self._said + name)
            return got(p, *a, **k)
        return call


cwds = []                                            # every question siteconf asks about the working directory


def seen_getcwd():
    with lock:
        cwds.append('os.getcwd')
    return os.getcwd()


siteconf.os = Seen(os, 'os.', ('stat', 'lstat', 'open', 'access', 'readlink'),
                   {'path': Seen(os.path, 'os.path.', ('exists', 'lexists', 'isfile', 'islink', 'isdir', 'getsize', 'getmtime', 'realpath')),
                    'getcwd': seen_getcwd})


def seen_open(p, *a, **k):
    if ours(p):
        with lock:
            calls.append('open()')
    return open(p, *a, **k)


siteconf.open = seen_open                            # (siteconf has no open of its own: one that appears is counted)
READ, NONE, STAT = ['exists', 'open'], ['exists', 'is_symlink'], 'os.stat'


def put(p, said, mode='w'):
    """This test's own writing of a file (not through a Path: it is not one of the calls that are counted)."""
    with open(p, mode) as fh:
        fh.write(said)


def looks():
    """The calls since the last question, in their order."""
    with lock:
        got = list(calls)
        del calls[:]
    return got


def folder(name, stamp=None):
    d = tmp / name
    d.mkdir(parents=True)
    if stamp is not None:
        put(d / siteconf.MADE, stamp if isinstance(stamp, str) else text(stamp))
    looks()
    return d


def names(d):
    """Five names of one folder that are the same by their text."""
    return [str(d), Path(d), str(d) + '/', str(d.parent) + '/./' + d.name, str(d.parent) + '//' + d.name + '/.']


def three(d, want):
    """Three callers, each asking twice by each name: what a scheduler, a rule and a clock do in one process.
    Returns how many questions that were."""
    asked = 0
    for caller in range(3):
        for _ in range(2):
            for n in names(d):
                got = siteconf.made(n)
                asked += 1
                assert got == want, '%r asked as %r: %r, not %r' % (d.name, n, got, want)
    return asked


def refused(d, why, **k):
    try:
        siteconf.made(d, **k)
    except ValueError as exc:
        assert 'is not the stamp of a run' in str(exc) and str(Path(d) / siteconf.MADE) in str(exc), exc
        return
    raise AssertionError(why)


# 1. one look, whoever asks
a = folder('none')
three(a, {})
got = looks()
assert got == NONE, 'a run without a stamp, three callers: the calls at stamp.json are %r, not one exists and one is_symlink' % got
b = folder('local', LOCAL)
n = three(b, LOCAL)
got = looks()
assert got == READ + [STAT] * (n - 1), \
    'a run with a stamp, three callers, %d questions: the calls at stamp.json are %r, not one exists, one open and %d times one stat' % (n, got, n - 1)
c = folder('written-out', dict(backend='slurm', models='both'))
three(c, {})
assert looks() == READ
three(a, {}), three(c, {})
assert looks() == [], 'a run without a stamp, asked again: nothing is asked of the file system'
n = three(b, LOCAL)
assert looks() == [STAT] * n, 'a run with a stamp, asked again: one stat a question and no read'
for _ in range(1000):                                # a process that lives on
    assert siteconf.made(a) == {} and siteconf.made(str(c) + '/') == {}
got = looks()
assert got == [], 'a run without a stamp, 1,000 questions later: %d calls more at stamp.json, not none' % len(got)
for _ in range(1000):
    assert siteconf.made(b) == LOCAL
got = looks()
assert got == [STAT] * 1000, 'a run with a stamp, 1,000 questions later: %d calls at stamp.json (%r ...), not exactly one stat a question' % (len(got), got[:4])
print('1 ok: three callers and five names of one run folder make 2 calls at stamp.json in total without a stamp, and none in 1,000 questions more; '
      'with a stamp 2, and then exactly one stat a question')

# 2. a stamp that appears later; the fresh read; a stamp that is gone
put(a / siteconf.MADE, text(CLAUDE))
three(a, {})
assert looks() == [], 'a stamp that appeared after the first question was looked at'
assert siteconf.made(str(a) + '/', fresh=True) == CLAUDE
assert looks() == READ, 'the fresh read is one look'
n = three(a, CLAUDE)
assert looks() == [STAT] * n, 'after the fresh read every caller has the new answer, by every name, with one stat and no read'
(a / siteconf.MADE).unlink()
three(a, {})
got = looks()
assert got[-2:] == NONE and set(got[:-2]) <= {STAT} and len(got) <= 4, 'a stamp that is gone: looked at once more, then kept as no stamp (%r)' % got
put(a / siteconf.MADE, text(LOCAL))
three(a, {})
assert looks() == [], 'a kept "no stamp" is never asked again'
assert siteconf.made(Path(a), fresh=True) == LOCAL and looks() == READ
(a / siteconf.MADE).unlink()
assert siteconf.made(Path(a), fresh=True) == {} and looks() == NONE
three(a, {})
assert looks() == []
print('2 ok: a stamp that appears later changes nothing; fresh=True reads once and every caller and name has the new answer; a stamp that is gone is not answered')

# 3. three folders do not mix
d1, d2, d3 = folder('one', LOCAL), folder('two'), folder('three', CLAUDE)
n = three(d1, LOCAL), three(d2, {}), three(d3, CLAUDE)
assert looks() == READ + [STAT] * (n[0] - 1) + NONE + READ + [STAT] * (n[2] - 1)
put(d2 / siteconf.MADE, text(LOCAL))
assert siteconf.made(d2, fresh=True) == LOCAL
three(d1, LOCAL), three(d2, LOCAL), three(d3, CLAUDE)
put(d1 / siteconf.MADE, text(CLAUDE))          # (another size: seen whatever the clock says)
three(d1, CLAUDE), three(d2, LOCAL), three(d3, CLAUDE)
sub = folder('one/one')                              # a folder inside a run folder, and a name that only begins like another
assert siteconf.made(sub) == {} and siteconf.made(str(d1) + 'x') == {} and siteconf.made(d1) == CLAUDE
print('3 ok: three run folders in one process keep their own answers, before and after a fresh read of one')

# 4. an error is not an answer
e = folder('bad', '{"backend": "local"}')
for _ in range(3):
    refused(e, 'a file with one field was read as a stamp')
assert looks() == READ * 3, 'a file that is no stamp is read again at each call'
put(e / siteconf.MADE, text(LOCAL))
n = three(e, LOCAL)
assert looks() == READ + [STAT] * (n - 1), 'the file is a stamp again: one look, then kept'
put(e / siteconf.MADE, 'not json')
for _ in range(2):
    refused(e, 'a stamp that became text that is no JSON: the stamp of before was given')
got = [x for x in looks() if x != STAT]
assert got == READ * 2, 'a kept stamp whose file is no stamp now: an error at each call, read at each call (%r)' % got
refused(e, 'a fresh read of text that is no JSON gave an answer', fresh=True)
put(e / siteconf.MADE, text(CLAUDE))
looks()
n = three(e, CLAUDE)
assert looks() == READ + [STAT] * (n - 1), 'a fresh read that failed left the old answer kept'
print('4 ok: an error is read again at each call and never kept; a fresh read that fails leaves nothing kept')

# 5. the caller's own dict
got = siteconf.made(b)
got['models'] = 'both'
got['more'] = 1
del got['backend']
empty = siteconf.made(d3.parent / 'never-there')
empty['backend'] = 'local'
assert siteconf.made(b) == LOCAL and siteconf.made(str(b) + '/') == LOCAL and siteconf.made(d3.parent / 'never-there') == {}
assert siteconf.made(b) is not siteconf.made(b)
print('5 ok: what comes back is the caller\'s own dict')

# 6. threads
f = folder('threads', LOCAL)
g = folder('threads-none')
gate = threading.Barrier(16)
out = []


def ask(i):
    gate.wait()
    for _ in range(50):
        out.append((siteconf.made(names(f)[i % 5]), siteconf.made(names(g)[i % 5])))


ts = [threading.Thread(target=ask, args=(i,)) for i in range(16)]
[t.start() for t in ts]
[t.join() for t in ts]
assert len(out) == 800 and all(o == (LOCAL, {}) for o in out)
got = sorted(looks())
assert got == sorted(READ + NONE + [STAT] * 799), 'sixteen threads, two new folders, 800 questions each: the calls are %r ... (%d)' % (got[:8], len(got))
print('6 ok: sixteen threads that ask two new folders at once make 2 calls for each folder (and one stat for each later question of the one with a stamp)')

# 7. a relative name
h1, h2 = folder('here/run', LOCAL), folder('there/run')
assert cwds == [], 'a name from the root asked for the working directory (%d times in the rows before this one)' % len(cwds)
back = os.getcwd()
try:
    os.chdir(tmp / 'here')
    assert siteconf.made('run') == LOCAL and siteconf.made(Path('run')) == LOCAL and siteconf.made('./run/') == LOCAL
    assert looks() == READ + [STAT] * 2, 'three relative names of one folder: one look'
    assert len(cwds) == 3, 'a relative name asks for the working directory once at each question (a run with a stamp): %d for 3 questions' % len(cwds)
    os.chdir(tmp / 'there')
    assert siteconf.made('run') == {} and siteconf.made(Path('run')) == {}
    assert looks() == NONE, 'the same word after a chdir is another folder: one look of its own'
    assert len(cwds) == 5, 'a relative name asks for the working directory once at each question (a run without a stamp): %d for 5 questions' % len(cwds)
    del cwds[:]
    assert siteconf.made(h1) == LOCAL and siteconf.made(h2) == {} and looks() == [STAT]
    assert siteconf.made(str(h1) + '/') == LOCAL and siteconf.made(tmp / 'there' / '.' / 'run') == {} and looks() == [STAT]
    assert cwds == [], 'a name from the root asked for the working directory'
finally:
    os.chdir(back)
print('7 ok: a relative name is the folder it names now; it asks for the working directory once at every question, a name from the root never')

# 8. a name used again; what a kept answer is held to
r = folder('again', LOCAL)
assert siteconf.made(r) == LOCAL and siteconf.made(r) == LOCAL and looks() == READ + [STAT]
shutil.rmtree(r)
r.mkdir()                                            # the name is used again, by a run of `slurm` and `both`
assert siteconf.made(r) == {}, 'a run folder that was removed and made again without a stamp is answered with the stamp of the run before'
got = looks()
assert got[-2:] == NONE and set(got[:-2]) <= {STAT}, got
assert siteconf.made(r) == {} and looks() == []
r = folder('again2', LOCAL)
assert siteconf.made(r) == LOCAL
shutil.rmtree(r)
folder('again2', CLAUDE)                             # ... by a run with another stamp
assert siteconf.made(r) == CLAUDE, 'a run folder that was removed and made again with another stamp is answered with the stamp of the run before'
r = folder('again3')
assert siteconf.made(r) == {}
shutil.rmtree(r)
folder('again3', LOCAL)                              # (the other way round is not the keeper's: a kept "no stamp" is never asked again)
assert siteconf.made(r) == {} and looks() == [] and siteconf.made(r, fresh=True) == LOCAL


def held(d):
    """(inode, time, size) of the stamp of d."""
    at = os.stat(d / siteconf.MADE)
    return at.st_ino, at.st_mtime_ns, at.st_size


def set_time(p, ns):
    os.utime(p, ns=(ns, ns))


r = folder('parts', LOCAL)
p = r / siteconf.MADE
assert siteconf.made(r) == LOCAL
ino, when, size = held(r)
new = r / 'new'                                      # another file, with the same time and the same size
new.write_text(text(SAME))
set_time(new, when)
os.replace(new, p)
assert held(r)[0] != ino and held(r)[1:] == (when, size), 'this test could not make another file with the same time and size'
assert siteconf.made(r) == SAME, 'a stamp put in place of another by a rename, same time and same size: the stamp of before was given'
ino = held(r)[0]
put(p, text(LOCAL), 'r+')                            # the same file, the same size, another time
set_time(p, when + 10 ** 9)
assert held(r) == (ino, when + 10 ** 9, size), 'this test could not write the file in place'
assert siteconf.made(r) == LOCAL, 'a stamp written again in place, same size and another time: the stamp of before was given'


def twice_in_a_second(keeps):
    """The same file, the same size, written twice in place inside ONE second, the second time 0.3 s after the
    first. keeps(ns): the time the file system keeps for a file written at ns. The answer after the second writing."""
    second = (held(r)[1] // 10 ** 9 + 5) * 10 ** 9
    for said, at in ((SAME, 100), (LOCAL, 400)):
        put(p, text(said), 'r+')
        set_time(p, keeps(second + at * 10 ** 6))
        assert held(r) == (ino, keeps(second + at * 10 ** 6), size), 'this test could not write the file in place with this time'
        if said == SAME:
            assert siteconf.made(r) == SAME
    return siteconf.made(r)


set_time(p, when + 10 ** 9 + 1)
FINE = held(r)[1] == when + 10 ** 9 + 1              # this file system STORES a file's time to the nanosecond (a real writing takes its time from the kernel's clock tick, some milliseconds: the times set by hand here do not meet it)
set_time(p, when + 10 ** 9)
if FINE:
    assert twice_in_a_second(lambda ns: ns) == LOCAL, 'a stamp written again in place, same size and a time less than a second later: the stamp of before was given'
# A file system that keeps WHOLE seconds (some shared file systems do): the two writings have one time, so by
# everything a stat says the file is the one that was read. The first stamp stays the answer; the one that writes
# says fresh=True. A writer that puts a new file in place by a rename (fileio.write_json) does not meet it.
assert twice_in_a_second(lambda ns: ns // 10 ** 9 * 10 ** 9) == SAME, 'two stamps of one length written in place inside one second of a file system that keeps whole seconds: told apart, and by what?'
assert siteconf.made(r, fresh=True) == LOCAL
when = held(r)[1]
put(p, text(CLAUDE))                                 # the same file, the same time, another size
set_time(p, when)
assert held(r)[:2] == (ino, when) and held(r)[2] != size, 'this test could not write the file in place'
assert siteconf.made(r) == CLAUDE, 'a stamp written again in place, same time and another size: the stamp of before was given'
put(p, text(LOCAL))
set_time(p, when)
assert siteconf.made(r, fresh=True) == LOCAL
looks()
put(p, text(SAME), 'r+')                             # the same file, the same size, the same time: nothing a stat can see
set_time(p, when)
assert siteconf.made(r) == LOCAL and looks() == [STAT], 'a file that is the same by inode, time and size was read again'
assert siteconf.made(r, fresh=True) == SAME and siteconf.made(r) == SAME
print('8 ok: a name used again is answered as it is now; another file, another time, another size are each seen alone; the same in all three is '
      'not read. Two writings in place inside one second: %s; with times kept in whole seconds they are not told apart (fresh=True reads)'
      % ('seen, 0.3 s apart by times set by hand (this file system stores nanoseconds; the clock tick a real writing takes its time from is not met here)'
         if FINE else 'NOT TRIED with real times (this file system keeps whole seconds)'))

# 9. `..` and links
pool_run, far_run = folder('pool/run', LOCAL), folder('elsewhere/run', CLAUDE)
folder('elsewhere/deep'), folder('pool/real')
os.symlink(tmp / 'elsewhere' / 'deep', tmp / 'pool' / 'far')       # pool/far/.. is elsewhere, whatever the text says
assert siteconf.made(pool_run) == LOCAL
looks()
dots = str(tmp) + '/pool/far/../run'
assert siteconf.made(dots) == CLAUDE, 'a name with `..` behind a link was answered by its text: with the stamp of another folder'
assert looks() == READ, 'a name with `..` is asked by itself'
assert siteconf.made(str(tmp) + '/pool/real/../run') == LOCAL and looks() == READ
assert siteconf.made(dots) == CLAUDE and siteconf.made(Path(dots)) == CLAUDE and siteconf.made(pool_run) == LOCAL and looks() == [STAT] * 3
alias = tmp / 'alias'
os.symlink(pool_run, alias)
assert siteconf.made(alias) == LOCAL and looks() == READ, 'a link to a run folder is asked by itself'
os.unlink(alias)
os.symlink(far_run, alias)                           # the link names another run now
assert siteconf.made(alias) == CLAUDE, 'a link that names another run now was answered with the stamp of the run it named before'
assert siteconf.made(pool_run) == LOCAL and siteconf.made(far_run) == CLAUDE
print('9 ok: a name with `..` and a name through a link are asked by themselves and answered with what the file system says')

# 10. the whole reset
assert len(siteconf._made) > 20
siteconf._made.clear()
looks()
assert siteconf.made(b) == LOCAL and siteconf.made(g) == {} and looks() == READ + NONE, 'after _made.clear() a folder is asked as in a new process'
assert siteconf.made(b) == LOCAL and siteconf.made(g) == {} and looks() == [STAT]
# made() without its memory, as another part's test asks it (its own look past what is kept): the stamp, as a dict
assert siteconf._made_now(b / siteconf.MADE) == LOCAL and siteconf._made_now(g / siteconf.MADE) == {} and looks() == READ + NONE
assert siteconf.made(b) == LOCAL and siteconf.made(g) == {} and looks() == [STAT], 'a look past the keeper changed what is kept'
print('10 ok: siteconf._made.clear() is the whole reset: after it nothing is kept; siteconf._made_now(file) is the look without the memory')

# 11. a fork while a thread is inside made()
alone = tmp / 'alone'
alone.mkdir()
shutil.copy(tree / 'siteconf.py', alone / 'siteconf.py')
ENV = {k: v for k, v in os.environ.items() if k != siteconf.ENV}
FORK = '''
import errno, json, os, signal, sys, threading, time, warnings
sys.path.insert(0, sys.argv[1])
import siteconf
slow, other, none = sys.argv[2:5]
pipe = slow + '/stamp.json'                          # a stamp that is a pipe: its reader waits inside made() until somebody writes
got = []
t = threading.Thread(target=lambda: got.append(siteconf.made(slow)), daemon=True)
t.start()
end = time.time() + 60
while True:                                          # (the open for writing is refused until the reader is there)
    try:
        w = os.open(pipe, os.O_WRONLY | os.O_NONBLOCK)
        break
    except OSError as exc:
        assert exc.errno == errno.ENXIO and time.time() < end, exc
        time.sleep(0.01)
time.sleep(0.2)
assert t.is_alive() and not got                      # the thread is inside made(), at the read
warnings.simplefilter('ignore')                      # (python warns of a fork with threads: this is the case asked about)
pid = os.fork()
if pid == 0:
    signal.alarm(10)                                 # a child that waits for a lock nobody in it will open ends here, by the signal
    ok = siteconf.made(other) == dict(backend='local', models='codex') and siteconf.made(none) == {}
    os._exit(0 if ok else 3)
status = os.waitpid(pid, 0)[1]
os.write(w, json.dumps(dict(backend='slurm', models='claude')).encode())
os.close(w)
t.join(30)
assert got == [dict(backend='slurm', models='claude')], got
print('forked %d' % status)
'''
fifo = folder('slow')
os.mkfifo(fifo / siteconf.MADE)
p = subprocess.run([sys.executable, '-B', '-c', FORK, str(alone), str(fifo), str(b), str(g)], capture_output=True, text=True, env=ENV, cwd=str(alone), timeout=180)
assert p.returncode == 0 and p.stdout.strip() == 'forked 0' and not p.stderr, \
    'a fork while a thread is inside made(): the child was not answered (it says %r; "forked 14" is a child that waited for the lock until its alarm)' % (p.stdout + p.stderr)[-600:]
assert cwds == [], 'a name from the root asked for the working directory (%d times in rows 8 to 11)' % len(cwds)
print('11 ok: a child forked while a thread is inside made() asks other folders and is answered')

# 12. what the import loads; no site file is read; and the same counts for a whole process, by strace where it runs
assert len(siteconf._site) == 0, 'a site file was read for the stamp of a run'
LOADS = '''
import sys
sys.path.insert(0, sys.argv[1])
if sys.argv[2] == 'reference':
    import hashlib, json, os, shlex, sys          # the imports of siteconf.py at 84f8122
    from pathlib import Path
else:
    import siteconf
print(' '.join(sorted(sys.modules)))
'''
loaded = {}
for which in ('reference', 'tree'):
    p = subprocess.run([sys.executable, '-B', '-c', LOADS, str(alone), which], capture_output=True, text=True, env=ENV, cwd=str(alone), timeout=120)
    assert p.returncode == 0 and not p.stderr, p.stdout + p.stderr
    loaded[which] = set(p.stdout.split())
more = sorted(loaded['tree'] - loaded['reference'] - {'siteconf'} - set(sys.builtin_module_names))
assert 'siteconf' in loaded['tree'] and not more, \
    '`import siteconf` loads modules from files that the imports of the reference\'s siteconf.py do not load: %s' % ' '.join(more)
CODE = '''
import sys
from pathlib import Path
sys.path.insert(0, sys.argv[1])
import siteconf
want = {} if sys.argv[3] == 'none' else dict(backend='local', models='codex')
d = sys.argv[2]
for caller in range(3):
    for name in (d, Path(d), d + '/', str(Path(d).parent) + '/./' + Path(d).name):
        assert siteconf.made(name) == want, name
for _ in range(1000):                                # a process that lives on
    assert siteconf.made(d) == want
assert len(siteconf._site) == 0
print('asked')
'''
QUESTIONS = 12 + 1000
how = 'strace is not on this machine'
strace = shutil.which('strace')
for d, kind in ((a, 'none'), (b, 'local')):
    cmd = [sys.executable, '-B', '-c', CODE, str(alone), str(d), kind]
    p = subprocess.run(cmd, capture_output=True, text=True, env=ENV, cwd=str(alone), timeout=120)
    assert p.returncode == 0 and p.stdout.strip() == 'asked' and not p.stderr, 'made() with no site file anywhere: %s' % (p.stdout + p.stderr)[-600:]
    if strace:
        log = tmp / ('strace-' + kind)
        for cls in ('%file', 'file'):               # (the name of the class of calls that take a file name, new and old)
            p = subprocess.run([strace, '-f', '-o', str(log), '-e', 'trace=' + cls] + cmd, capture_output=True, text=True, env=ENV, cwd=str(alone), timeout=300)
            if p.returncode == 0:
                break
        if p.returncode != 0 or p.stdout.strip() != 'asked' or not log.exists():
            how, strace = 'strace may not run here (%s)' % ((p.stderr.strip().split('\n') or ['?'])[-1][:120]), None
            continue
        lines = [ln for ln in log.read_text(errors='replace').split('\n') if '/' + siteconf.MADE + '"' in ln]
        opens = [ln for ln in lines if 'open' in ln.split('(')[0]]
        want = (2, 0) if kind == 'none' else (2 + QUESTIONS - 1, 1)
        assert (len(lines), len(opens)) == want, \
            'strace, a run %s a stamp, three callers and four names and 1,000 questions more (%d questions): %d calls name stamp.json (%d opens), not %d (%d):\n%s' % (
                'without' if kind == 'none' else 'with', QUESTIONS, len(lines), len(opens), want[0], want[1], '\n'.join(lines[:16]))
        how = ('strace counted the same on a whole process of %d questions: without the file 2 system calls name stamp.json; with a stamp 2 and then '
               'one for each later question (%d, 1 open)' % (QUESTIONS, 2 + QUESTIONS - 1))
t0 = time.perf_counter()
for _ in range(20000):
    siteconf.made(g)
per_none = (time.perf_counter() - t0) / 20000 * 1e6
siteconf.os = os                                     # (the price of a question is taken without this test's counter)
t0 = time.perf_counter()
for _ in range(20000):
    siteconf.made(b)
per = (time.perf_counter() - t0) / 20000 * 1e6
print('12 ok: `import siteconf` loads no module from a file beyond the reference\'s imports; no site file is read. %s. On this machine a kept "no stamp" '
      'takes %.2f microseconds a question and a kept stamp, with its stat, %.2f (not a limit of this test)' % (how, per_none, per))

# ---- 13. there(run): does a name stamp.json stand in the run folder at this moment (for the words of a refusal)
import ast  # noqa: E402

siteconf._made.clear()
base = tmp / 'row13'
base.mkdir()
DEFAULTS = dict(backend=siteconf.BACKENDS[0], models=siteconf.MODES[0])


def folder(name):
    d = base / name
    d.mkdir()
    return d


def asked(d):
    """there(d), and the same by three more names of the folder; the calls about stamp.json of the first question."""
    del calls[:]
    got = siteconf.there(d)
    first = list(calls)
    assert got is True or got is False, 'there() answers True or False: %r' % (got,)
    for other in (str(d), str(d) + '/', Path(str(d).replace('/row13/', '/row13/./'))):
        assert siteconf.there(other) is got, 'another name of the same folder is answered otherwise: %s' % other
    return got, first


cases = {'no folder': (base / 'nofolder', False, {})}
cases['a folder without the file'] = (folder('empty'), False, {})
d = base / 'notdir'
d.write_text('a file where a run folder would be')
cases['a run folder that is a file'] = (d, False, {})
d = folder('defaults')
(d / siteconf.MADE).write_text(text(DEFAULTS))
cases['a file that says the defaults'] = (d, True, {})
d = folder('stamp')
(d / siteconf.MADE).write_text(text(LOCAL))
cases['a stamp'] = (d, True, LOCAL)
d = folder('junk')
(d / siteconf.MADE).write_text('broken')
cases['a file that is no stamp'] = (d, True, ValueError)
d = folder('dir')
(d / siteconf.MADE).mkdir()
cases['a folder of that name'] = (d, True, ValueError)
d = folder('link')
(d / 'elsewhere').write_text(text(LOCAL))
(d / siteconf.MADE).symlink_to(d / 'elsewhere')
cases['a link to a stamp'] = (d, True, LOCAL)
d = folder('linkdef')
(d / 'elsewhere').write_text(text(DEFAULTS))
(d / siteconf.MADE).symlink_to(d / 'elsewhere')
cases['a link to a file that says the defaults'] = (d, True, {})
d = folder('nothing')
(d / siteconf.MADE).symlink_to(d / 'gone')
cases['a link to nothing'] = (d, True, ValueError)
d = folder('loop')
(d / siteconf.MADE).symlink_to(d / siteconf.MADE)
cases['a link in a loop'] = (d, True, ValueError)
assert len(cases) == 11
FOUND = ('a file that says the defaults', 'a stamp', 'a file that is no stamp', 'a folder of that name', 'a link to a stamp', 'a link to a file that says the defaults')
for what, (d, want, says) in cases.items():
    kept = len(siteconf._made)
    got, first = asked(d)
    assert got is want, '%s: there() says %s' % (what, got)
    assert first == (['exists'] if what in FOUND else ['exists', 'is_symlink']), '%s: the calls of there() about stamp.json: %s' % (what, first)
    assert len(siteconf._made) == kept, '%s: there() keeps something' % what
    try:
        answer = siteconf.made(d, fresh=True)
    except ValueError:
        answer = ValueError
    assert answer == says, '%s: made() says %r, not %r' % (what, answer, says)
    assert want or answer == {}, '%s: where there() says False, made() has nothing to read and says {}' % what
d = folder('later')                                  # the two differ by time; and nothing is kept
assert siteconf.made(d) == {} and siteconf.there(d) is False
(d / siteconf.MADE).write_text(text(LOCAL))          # a stamp appears after the first question
assert siteconf.there(d) is True and siteconf.made(d) == {}, 'there() tells the present moment; a kept "no stamp" is never asked again'
assert siteconf.made(d, fresh=True) == LOCAL
(d / siteconf.MADE).unlink()
assert siteconf.there(d) is False, 'a name that is gone is still answered as there: there() keeps an answer'
(d / siteconf.MADE).write_text(text(DEFAULTS))
assert siteconf.there(d) is True and siteconf.made(d, fresh=True) == {}, 'a file that says the defaults: there, and no stamp of a run'
asks = [n.lineno for n in ast.walk(ast.parse((tree / 'siteconf.py').read_text()))
        if (isinstance(n, ast.Name) and n.id == 'there') or (isinstance(n, ast.Attribute) and n.attr == 'there')]
assert asks == [], 'siteconf.py asks there() itself (lines %s): made() and its readers must not' % asks
assert len(siteconf._site) == 0, 'a site file was read for there()'
print('13 ok: there(run) for eleven cases, each held against made(run, fresh=True): False for no folder, a folder without the file and a run folder '
      'that is a file; True for whatever stands under the name (a stamp, the defaults, a file that is no stamp, a folder, a link, a link to nothing, '
      'a link in a loop); one exists, and one is_symlink when that finds nothing; nothing opened, nothing kept; a stamp that appears later is there '
      'while made() still says {}; nothing in siteconf.py asks it')
shutil.rmtree(tmp, ignore_errors=True)
