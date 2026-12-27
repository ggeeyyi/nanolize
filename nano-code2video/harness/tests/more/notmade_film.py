# Copyright (c) 2026 NVIDIA CORPORATION & AFFILIATES. All rights reserved.
# SPDX-License-Identifier: Apache-2.0

"""A build that left no file, and which checks that were not made speak of the film (checks/compose.py, config `checks_record`).

What is expected here is what docs/CONFIG.md says of the key:

1. "A composition comparison whose task left no result (it ended badly, was lost, ran out of its time, or the file it
   reads was never made) becomes one item of `RUN/findings.json` of kind `not checked` per shot and version, `left`
   from its first moment with `open_reason.class: unverified`", with "what would be needed". Here the last of the
   four: a build that ended well and left no assembled file, through begin(), where the composition check finds
   that out. docs/INTAKE.md names its reason: "input", a file it reads was not there.
2. "the scene's last step writes the row `checks` of `film/delivery.json` (those of the delivered version's line are
   named, those of candidates are counted)". Here the film's line is what delivery() makes of the delivered
   versions' own records, and the row is what notmade.told() writes when it is handed delivered(): the call of the
   scene's last step.
3. "a set preview, a lock, a critic, the motion measure and a real-check measure whose task failed get the same
   record". Such a record is of no version of the composition: it is named in the row, not counted with candidates.

Not here: that the scene's last step makes that call (it takes a whole scene with a candidate whose comparison was
lost). The measurement is not played either: no shard runs and end() is not called; state() is called as end()
calls it, after begin(). No session, no GPU."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(sys.argv[1]).resolve() / 'tests/core'))
from fixture import *
import closure
import deliver
import notmade

write(run / 'config.json', dict(compose=True, res=[256, 144], frames=9, fable=False, view_s=1))
s = module()
c = s.COMPOSE
ON = dict(checks_record=True)
ledger = lambda: {x['id']: x for x in closure.load(run)['items']} if (run / 'findings.json').is_file() else {}
con = dict(shots=[dict(id='S1', frames=9), dict(id='S2', frames=12)], fps=24, resolution=[256, 144], compose=dict(relations=[], fatal=['unobserved']))
write(s.HAND / 'contracts.json', con)


def build(name, sid, file=False):
    """The out/ of a build task that ended well, with its own copy of the contract, and with or without the assembled file of `sid`."""
    d = s.S / name
    write(d / 'inputs/out/contracts.json', con)
    (d / 'work/out').mkdir(parents=True)
    if file:
        (d / 'work/out' / ('scene_%s.blend' % sid.lower())).write_bytes(b'an assembled set')
    return d / 'work/out'


# ---------------------------------------------------------------- a build that ended well and left no assembled file
assert c.on and 'checks_record' not in s.CFG and not ledger()
path, data, n, block, prior = c.begin('integration', 'integration', 'S1', build('set_r1', 'S1'), members=dict(base='lead'))
c.state(data)                                                                    # as end() does once the version's record is written
assert not data.get('not_made') and data['shards'] == [] and n == 9 and not ledger(), (data, ledger())      # without the key: no shard, and nothing is said
s.CFG.update(ON)
path, data, n, block, prior = c.begin('integration', 'integration', 'S1', build('set_r2', 'S1'), members=dict(base='lead'))
rows = data.get('not_made') or []
assert data['shards'] == [] and len(rows) == 1, data                             # no file to measure, so no shard is handed out: the version's record says why
assert rows[0]['because'] == 'input' and 'set_r2' in rows[0]['why'] and 'scene_s1.blend' in rows[0]['why'], rows
c.state(data)
NOFILE = 'compose:S1:not_made_composition_of_integration'
it = ledger().get(NOFILE)
assert it and len(ledger()) == 1, ledger()
assert it['kind'] == 'not checked' and it['state'] == 'left' and it['open_reason']['class'] == 'unverified' and it['by'] in ('notmade', 'intake'), it
assert it['shot'] == 'S1' and it['version'] == 'integration' and it['because'] == 'input' and it.get('needs'), it
assert it['needs'] == ['the build set_r2 to leave the file scene_s1.blend'] and 'Needed: the build set_r2 to leave the file scene_s1.blend.' in it['why'], it   # the file that was never made, not an earlier assembly
assert 'set_r2' in it['why'] and 'scene_s1.blend' in it['why'], it
c.state(data)                                                                    # stated again: the same record, once
assert ledger() == {NOFILE: it}, ledger()
# a build that left its file: the comparison is handed out, and no record says that it was not made
path, data, n, block, prior = c.begin('integration', 'integration', 'S2', build('set_r3', 'S2', file=True), members=dict(base='lead'))
assert not data.get('not_made') and [(r['name'], r['first'], r['last']) for r in data['shards']] == [('compose_integration_S2_1', 1, 12)], data
assert (run / 'tasks/compose_integration_S2_1.json').is_file() and ledger() == {NOFILE: it}, ledger()
print('A build that ended well and left no assembled file: nothing without checks_record; with it the version\'s record says so and one item stands, '
      'unverified, with the file that was never made and what would be needed. A build that left its file gets its comparison and no such record.')


# ---------------------------------------------------------------- which records speak of the film
def lose(source, sid, check, task, version=None):
    """The check `check` was not made because its task ended badly, as its caller states it. Each has a task of its own. Returns the item's id."""
    x = notmade.state(run, source, sid, check, 'the task %s: exit 1 after 13 s: no CUDA device found' % task, ['the task %s to end well' % task],
                      task=task, because='program', version=version, **(dict(owner='compose') if source == 'compose' else {}))
    assert x['state'] == 'left' and x['kind'] == 'not checked' and x.get('shot') == sid and x.get('version') == version and x['task'] == task, x
    return x['id']


OWN = lose('compose', 'S1', 'composition of lock_S1a', 'compose_lock_S1a_S1_1', 'lock_S1a')         # the version of S1 that is delivered
CAND1 = lose('compose', 'S1', 'composition of lock_S1b', 'compose_lock_S1b_S1_1', 'lock_S1b')       # the candidate of S1 that lost its vote
CAND2 = lose('compose', 'S2', 'composition of lock_S2a', 'compose_lock_S2a_S2_1', 'lock_S2a')       # the candidate of S2 that lost its vote
CRITIC = lose('review', 'S2', 'critic of S2', 'critic_S2')
MOTION = lose('motion', None, 'motion measure of the film', 'pilot_motion')
REAL = lose('real', None, 'measure of the real check (real_m1)', 'real_m1')
EVERY = sorted((NOFILE, OWN, CAND1, CAND2, CRITIC, MOTION, REAL))
assert len(set(EVERY)) == 7 and sorted(ledger()) == EVERY and [x['id'] for x in notmade.standing(run)] == EVERY, sorted(ledger())
# the film: S1 is delivered as lock_S1a, which was built on the integration that was not measured; S2 as lock_S2b, measured in full
write(c.path('lock_S1a', 'S1'), dict(version='lock_S1a', shot='S1', members=['S1a'], missed=['integration', 'lock_S1a']))
write(c.path('lock_S2b', 'S2'), dict(version='lock_S2b', shot='S2', members=['S2b'], missed=[]))
c.delivery(dict(shots=dict(S1=dict(version='S1a'), S2=dict(version='S2b'))))
kept = [x['id'] for x in notmade.told(run, ON, c.delivered)]                     # the call of the scene's last step
row = deliver.read()['lacks']['checks']
# of the composition's own records, those of the delivered version's line are named: the version itself and what it was built on
assert [k for k in kept if k.startswith('compose:')] == sorted((NOFILE, OWN)), kept
# a record of another source (a critic, the motion measure, a real-check measure) is of no version of the composition: it is named
assert all(k in kept for k in (CRITIC, MOTION, REAL)), kept
FILM = sorted((NOFILE, OWN, CRITIC, MOTION, REAL))
assert kept == FILM and row['ids'] == FILM and row['what'].startswith('5 checks '), (kept, row)
# those of candidates are counted, not named; they stand in the ledger all the same
assert row['others'] == 2 and 'lock_S1b' not in row['why'] and 'lock_S2a' not in row['why'], row
assert all(ledger()[k]['state'] == 'left' for k in (CAND1, CAND2)) and [x['id'] for x in notmade.standing(run)] == EVERY, ledger()
print('The row `checks` of the delivery record names the checks of the delivered version\'s line (the version itself, the integration it was built '
      'on) and those of a critic, the motion measure and the real check; the two of candidates that lost their vote are counted, and stand.')
