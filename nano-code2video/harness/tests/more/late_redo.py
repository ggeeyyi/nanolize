# Copyright (c) 2026 NVIDIA CORPORATION & AFFILIATES. All rights reserved.
# SPDX-License-Identifier: Apache-2.0

"""A redo takes the rounds after the farm with it (config late_rounds: RUN/late and the record of stage 6c-late).

The rounds belong to the frames they were made on. A redo from the farm makes the frames again, a redo from a stage
before the farm makes the versions again: either way the folder RUN/late and the stage's record go into the redo's
folder with the farm. Left in the run, the journals would be held against frames they were not made on at the next
start of the scheduler (late.py: recover, guard), and the stage would not be made again on the new frames, because
its record is there (stage 6c-late is one of the farm's stages: runnames.FARM_STAGES).

The run is made up (tests/core/fixture.py: no scheduler, no session): the records of the stages up to the film, a
farm, a film, one closed round, one task from before the farm and one from after it.

  from 4-shots, dry   the list of what would be moved holds the folder `late` and the files of every stage from
                      4-shots on, those of 6c-late among them; nothing is moved
  from 6-farm, dry    the same, and the eight files of the four stages of the farm (6-farm, 6b-qc, 6c-late, 7-film)
  from 6-farm         moved: `late` whole, the records and start stamps of the four stages, the task from after the
                      farm; kept: the stages before the farm and their task

Not run here: a redo from 5-fix (it needs an election; redo_fix.py makes one in a scene without a round; the list
of 5-fix gets the folder by the same line as that of 4-shots) and from 5-revise (a scene that continues a delivered
one).

    python late_redo.py TREE        exit 0 = pass
"""
import contextlib
import io
import re
import sys
from pathlib import Path
sys.path.insert(0, str(Path(sys.argv[1]).resolve() / 'tests/core'))
from fixture import *

redo = module('redo')
STAGES = ('6-farm', '6b-qc', '6c-late', '7-film')
write(run / 'stage/3-look.json', dict(_start=1, _end=2))
write(run / 'stage/4-shots.json', dict(_start=3, _end=4))
write(run / 'stage/5-fix.json', dict(_start=5, _end=6))
for i, name in enumerate(STAGES):
    write(run / 'stage' / (name + '.json'), dict(_start=7 + 2 * i, _end=8 + 2 * i, rounds=[dict(k=1, kind='a', verdict='kept')] if name == '6c-late' else []))
    write(run / 'stage' / ('.%s.start' % name), 7 + 2 * i)
for d in ('farm/out', 'film', 'late/r1/before/out', 'qcact/farm', 'set_r1'):
    (run / d).mkdir(parents=True)
(run / 'farm/out/2006.png').write_text('the frame the round made')
(run / 'late/r1/before/out/2006.png').write_text('the earlier frame')
write(run / 'late/r1/round.json', dict(k=1, kind='a', state='closed', verdict='kept', frames=[2006]))
write(run / 'tasks/lock_S1a.json', dict(born=3.5))              # a task of the shot stage: it stays
write(run / 'tasks/qc_late1.json', dict(born=11.5))             # the check after the round: it goes
(run / 'stop.flag').touch()


def made_again(*args):
    sys.argv = ['redo.py', str(run), *args]
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        redo.main()
    return out.getvalue()


def count(out, what):
    """How many things of that kind the redo lists (its second line: `kind N, kind N`)."""
    m = re.search(r'(?:^|, |\s)%s (\d+)(?:,|$)' % re.escape(what), out.splitlines()[1].strip())
    return int(m.group(1)) if m else 0


for frm, stages in (('4-shots', 1 + 1 + 8), ('6-farm', 8)):      # (4-shots and 5-fix have a record here; the four stages of the farm a record and a start stamp each)
    out = made_again('--from', frm, '--dry')
    assert '(dry run)' in out and count(out, 'late') == 1, (frm, 'the folder of the rounds is among what the redo moves', out)
    assert count(out, 'stage') == stages, (frm, 'the record and the start stamp of every stage from %s on, stage 6c-late among them' % frm, out)
    assert not list(run.glob('redo-*')) and (run / 'late/r1/round.json').exists() and (run / 'stage/6c-late.json').exists() and (run / 'stop.flag').exists(), (frm, 'a dry run moves nothing')
    print('from %s, dry: %s' % (frm, out.splitlines()[1].strip()))

out = made_again('--from', '6-farm')
saved, = run.glob('redo-*')
assert not (run / 'late').exists() and lib.read_json(saved / 'late/r1/round.json')['verdict'] == 'kept' \
    and (saved / 'late/r1/before/out/2006.png').read_text() == 'the earlier frame', ('the rounds go with the frames they were made on', out)
for name in STAGES:
    assert not (run / 'stage' / (name + '.json')).exists() and not (run / 'stage' / ('.%s.start' % name)).exists() \
        and (saved / 'stage' / (name + '.json')).exists() and (saved / 'stage' / ('.%s.start' % name)).exists(), (name, 'the stage is made again: its record and its start stamp are not in the run')
assert lib.read_json(saved / 'stage/6c-late.json')['rounds'] == [dict(k=1, kind='a', verdict='kept')]
assert not (run / 'farm').exists() and (saved / 'farm/out/2006.png').read_text() == 'the frame the round made' and not (run / 'film').exists()
assert all((run / 'stage' / (n + '.json')).exists() for n in ('3-look', '4-shots', '5-fix')) and (run / 'tasks/lock_S1a.json').exists() \
    and not (run / 'tasks/qc_late1.json').exists() and (saved / 'tasks/qc_late1.json').exists() and not (run / 'stop.flag').exists(), 'what was before the farm stays; the run has no end flag'
print('from 6-farm: the rounds (RUN/late) and the records of %s are in %s; the stages before the farm stay' % (', '.join(STAGES), saved.name))
print('PASS')
