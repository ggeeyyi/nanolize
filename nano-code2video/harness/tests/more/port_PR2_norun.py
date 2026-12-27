# Copyright (c) 2026 NVIDIA CORPORATION & AFFILIATES. All rights reserved.
# SPDX-License-Identifier: Apache-2.0

"""A process that is bound to no run (lib.C.RUN is None) and the rules of the backend `local`. No GPU, no Blender.

The reference's own test sound_review (test_interrupted_seed) makes a session by lib.new_session in a process that
has only lib.C.S: there is no run. Six places of common/lib.py ask node/hold.py whether the run is local. With no
run each of them must do what the reference does, and node/hold.py must ask nobody: hold.local_run(None) is False.
(The reference says the same of such a process in lanework/simlane.py agents(): no scene, no data.)

This file runs on the reference's tree too, laid over it. There the rows that name what only this part has (A, B4,
B5, C, the counts) are left out by name, and every other row holds word for word: that is "as the reference".

A. hold.local_run(None) is False, as often as it is asked. The keeper (siteconf.made) is not asked and the holder
   (hold.STARTED) holds nothing. The count is checked where a question is certain: at the end a real folder is
   asked once, and the count must move by one.
B. The six places, each reached as a process without a run can reach it. The row first holds that they are six.
   1. lib.new_session (the kit's text): the session is made as sound_review makes it; work/AGENTS.md is the
      kit's AGENTS.md byte for byte; asked a second time it is returned as it is.
   2. lib.submit (the minutes of a code task with a GPU): NOT REACHED without a run, on any tree. The
      reference's own line `j = C.RUN / 'tasks' / ...` stands before it and ends with a TypeError. The row holds
      that this line of lib, and no line of this part, is where it ends.
   3. lib._hard (a task whose clock starts on the node, its claim in Q/run): the `hard` the node wrote.
      Without a claim the reference's own `C.RUN.parent` ends with an AttributeError on every tree: held too.
   4. lib.frame_stretch(): 1.0.                             (this part's function: not on the reference)
   5. lib.stood(n) of a task that was handed out: 0.0.       (this part's function: not on the reference)
   6. lib.wait: a record with rc 1 that carries the receipt `gpu_memory_short` is returned as a failed task, as
      on the reference: no MemoryShort, and the record stays where it was with nothing put aside.
C. The same rows in a process of a site whose backend is `local` (one user's machine that runs such a test): no
   run is no local run there either. Only on a tree that has the backend.
In all of B and C the keeper is asked 0 times and the holder stays empty."""
import json
import os
import subprocess
import sys
import tempfile
import time
import traceback
from pathlib import Path

tree = Path(sys.argv[1]).resolve()
SITE = sys.argv[2] if len(sys.argv) > 2 else 'cluster'
sys.path.insert(0, str(tree))
if SITE == 'local':
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    import _port_PR2 as P  # noqa: E402
    P.local_site(tree, gpus=[0])
import c2vtree  # noqa: E402,F401
import hold  # noqa: E402
import lib  # noqa: E402
import siteconf  # noqa: E402

MINE = hasattr(hold, 'local_run')                   # a tree with this part; else the reference's
tmp = Path(tempfile.mkdtemp(prefix='port_PR2_norun-'))
S, Q = tmp / 's', tmp / 'q'
for d in (S, Q / 'done', Q / 'run', Q / 'todo'):
    d.mkdir(parents=True)
lib.C.RUN, lib.C.S, lib.C.Q = None, S, Q           # a process bound to no run: what sound_review's process has, and a queue to look into
lib.guard = lambda: None                            # (as sound_review: the guard of a run's owner has no run to look at)
if SITE == 'local':
    assert siteconf.site().backend == 'local'

asked = []                                          # every question to the keeper
if MINE:
    real_made = siteconf.made
    siteconf.made = lambda r, fresh=False: (asked.append(str(r)), real_made(r, fresh=fresh))[1]


def untouched(where):
    if MINE:
        assert asked == [] and hold.STARTED == {}, '%s: a process without a run asked the keeper %r, or holds an answer %r' % (where, asked, hold.STARTED)


def ends_at(call, error, words, inside):
    """call() ends with `error`; the line it ends at is in common/lib.py, inside the function `inside`, and holds `words`."""
    try:
        call()
    except error as exc:
        last = traceback.extract_tb(exc.__traceback__)[-1]
        assert Path(last.filename).name == 'lib.py' and last.name == inside and words in (last.line or ''), \
            'it ended at %s:%s in %s (%s), not at the reference\'s own line that holds %r' % (last.filename, last.lineno, last.name, last.line, words)
        return str(exc)
    raise AssertionError('%s did not end with %s' % (inside, error.__name__))


# ---- A. the holder asked about no run
if MINE:
    assert [hold.local_run(None), hold.local_run(None), hold.local_run(None)] == [False, False, False]
    untouched('A')
    print('A%s ok: hold.local_run(None) is False; the keeper is not asked and nothing is held' % ('' if SITE == 'cluster' else ' (local site)'), flush=True)
else:
    print('A is not on this tree: its node/hold.py has no local_run (the reference)', flush=True)

# ---- B. the six places
text = c2vtree.find('lib.py', tree).read_text()
if MINE:
    assert text.count('hold.local_run(C.RUN)') == 6, \
        'common/lib.py asks hold.local_run(C.RUN) at %d places, not 6: a place that is new needs its row here' % text.count('hold.local_run(C.RUN)')
else:
    assert 'local_run' not in text

# 1. new_session
d = lib.new_session('nr_a', 'a prompt', 'author', pool=None, warm=False)
kit_text = (lib.KIT / 'AGENTS.md').read_text()
assert d == S / 'nr_a' and (d / '.made').read_text() and (d / 'PROMPT.md').read_text() == 'a prompt'
assert (d / 'work' / 'AGENTS.md').read_text() == kit_text and (d / 'work' / 'CLAUDE.md').read_text() == kit_text, \
    'a session made without a run does not get the kit\'s AGENTS.md as it stands'
assert lib.new_session('nr_a', 'a prompt', 'author', pool=None, warm=False) == d
untouched('B1')

# 2. submit: the reference's own line ends it before the place
said = ends_at(lambda: lib.submit('nr_t2', d, kind='cmd', ngpu=1, minutes=5.0, cmd='true'), TypeError, "C.RUN / 'tasks'", 'submit')
assert not list((Q / 'todo').iterdir())
untouched('B2')

# 3. _hard
lib.C.SUB['nr_t3'] = dict(name='nr_t3', kind='cmd', clock='start', minutes=5.0, grace=75, hard=100.0, born=50.0, question='q3')
(Q / 'run' / 'g_nr_t3.json@nodeB-202.1').write_text(json.dumps(dict(name='nr_t3', hard=4242.5)))
assert lib._hard('nr_t3') == 4242.5, 'the end of a claimed task without a run is not what the node wrote: %r' % lib._hard('nr_t3')
lib.C.SUB['nr_t3b'] = dict(lib.C.SUB['nr_t3'], name='nr_t3b')
ends_at(lambda: lib._hard('nr_t3b'), AttributeError, 'C.RUN.parent', '_hard')
untouched('B3')

# 4, 5. this part's two functions
if MINE:
    assert lib.frame_stretch() == 1.0 and lib.stood('nr_t3') == 0.0 and lib.stood('never-handed-out') == 0.0
    untouched('B4, B5')

# 6. wait
rec = dict(name='nr_t6', question='q6', rc=1, start=time.time() - 30, end=time.time(),
           failure=dict(step='task', limit='gpu_memory_short', measured=300.0, allowed=24564.0, unit='MiB', said='Error: Out of memory in CUDA queue enqueue'),
           gpu_mem=dict(total_mb=24564, peak_mb=24400, free_mb=300, card='TEST CARD 24GB', alone=True))
if MINE:
    import machine  # noqa: E402
    assert machine.WORD == rec['failure']['limit']
lib.C.SUB['nr_t6'] = dict(name='nr_t6', kind='cmd', question='q6', minutes=5.0, grace=75, hard=time.time() + 600, born=time.time())
lib.write_json(Q / 'done' / 'nr_t6.json', rec)
before = list(lib.C.ENDS)
got = lib.wait(['nr_t6'])
assert got == {'nr_t6': rec}, 'a failed task without a run was not returned as its record: %r' % (got,)
assert lib.C.ENDS == [before[0] + 1, before[1]] and sorted(p.name for p in (Q / 'done').iterdir()) == ['nr_t6.json'] and 'nr_t6' in lib.C.SUB
untouched('B6')
print('B%s ok: new_session, _hard and wait do what the reference does without a run%s; submit ends at the reference\'s own line before the place (%s)'
      % ('' if SITE == 'cluster' else ' (local site)', '; frame_stretch() is 1.0 and stood() 0.0' if MINE else '', said), flush=True)

# ---- the count's own check: one question that is certain moves it by one
if MINE:
    real = tmp / 'run'
    real.mkdir()
    assert hold.local_run(real) is False and asked == [str(real)] and hold.STARTED == {os.path.normpath(str(real)): False}, \
        'the count of questions to the keeper (a hook on siteconf.made) did not move by one when a real folder was asked: %r %r' % (asked, hold.STARTED)
    print('count%s ok: in A and B the keeper was asked 0 times; one question about a real folder moved the count to %d' % ('' if SITE == 'cluster' else ' (local site)', len(asked)),
          flush=True)

# ---- C. the same on a site whose backend is `local`
if SITE == 'cluster':
    if MINE and hasattr(siteconf, 'LOCAL'):
        p = subprocess.run([sys.executable, __file__, str(tree), 'local'], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, timeout=300)
        sys.stdout.write(p.stdout)
        assert p.returncode == 0 and all(('%s (local site) ok' % row) in p.stdout for row in ('A', 'B', 'count')), 'the rows on a local site: rc %d' % p.returncode
        print('C ok: on a site whose backend is `local` a process without a run is answered the same', flush=True)
    else:
        print('C is not on this tree: it has no backend `local` (the reference)', flush=True)
    print('port_PR2_norun ok')
