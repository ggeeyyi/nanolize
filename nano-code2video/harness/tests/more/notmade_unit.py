# Copyright (c) 2026 NVIDIA CORPORATION & AFFILIATES. All rights reserved.
# SPDX-License-Identifier: Apache-2.0

"""A check that was asked for and was not made is a record that stands (checks/notmade.py, config `checks_record`).

The record and its fields; the one line for a check's caller, on tasks that went through the node's own claim and
publication; what a triage seat is asked and what it can settle; the row of the delivery record; a record that
arrives after the scene's end; and the kit's
device setup in a real Blender that was started to save and to render nothing (config `compose_save_no_device`),
with the call in the base and with the call in a package. No session, no GPU."""
import os
import subprocess
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(sys.argv[1]).resolve() / 'tests/core'))
from fixture import *
from _failed_lock import agent
import closure
import deliver
import evidence
import notmade

s = module()
ON = dict(checks_record=True)
ledger = lambda: {x['id']: x for x in closure.load(run)['items']} if (run / 'findings.json').is_file() else {}
TRACE = 'Traceback (most recent call last):\n  File "base.py", line 94, in build_base\nRuntimeError: no CUDA device found\n'
OWN_ROAD = notmade._intake() is None                    # this tree has no ledger's intake: notmade writes the item and the closing itself
words_of = lambda c: c['rule_words'] if 'rule_words' in c else c.get('rule')      # the rule's own name in a closing that names a task (the intake's field: `rule`)


def task(name, rc, log=TRACE):
    """One command task without a GPU that ends with rc, through the node's own claim and publication (as _failed_lock.finish, for any rc)."""
    d = s.code_task(name, [], 'true', ngpu=0, minutes=1)
    t = lib.read_json(run / 'tasks' / (name + '.json'))
    claim = 'c_%s.json@test' % name
    (run / 'q/todo' / ('c_%s.json' % name)).rename(run / 'q/run' / claim)
    (d / 'log').mkdir(exist_ok=True)
    work = agent['fresh_work'](d)
    (work / 'out').mkdir(exist_ok=True)
    if rc and log:
        (work / 'out/build.log').write_text(log)
    now = time.time()
    agent['finish']((str(run), name), dict(task=t, run=run, file=claim, work=work, first=now, start=now, gpus=[], tries=0), rc, {})
    return d, lib.read_json(run / 'q/done' / (name + '.json'))


# ---------------------------------------------------------------- the words of a task that left no result
d, done = task('save_a', 1)
assert evidence.admit(d) is None and evidence.REJECTED['save_a'] == 'task exit'
words, because, files = notmade.task_words('save_a')
assert words.startswith('the task save_a') and 'exit 1' in words and 'RuntimeError: no CUDA device found' in words, words
assert ('(no GPU)' in words) == bool(done.get('node')), (words, done.get('node'))
assert because == 'program' and files[0] == 'q/done/save_a.json' and files[1].endswith('out/build.log'), (because, files)
record(run / 's/clock_a', rc=124)
assert notmade.task_words('clock_a')[1] == 'time'
record(run / 's/lost_a', rc=-9, lost=True)
assert notmade.task_words('lost_a')[1] == 'environment' and 'no node ran it in time' in notmade.task_words('lost_a')[0]
assert notmade.task_words('never_a')[1] == 'time' and 'had not ended' in notmade.task_words('never_a')[0]
print('The words of a lost check name the task, how it ended, what it said last and whether it had a GPU.')

# ---------------------------------------------------------------- without the key: nothing
assert notmade.task(run, {}, 'set', None, 'previews of save_a', 'save_a') is None
assert notmade.task(run, dict(checks_record=False), 'set', None, 'previews of save_a', 'save_a') is None
assert notmade.told(run, {}) == [] and not ledger() and not (run / 'film/delivery.json').exists()
for wrong in ('yes', 1, None):
    try:
        notmade.validate(dict(checks_record=wrong))
        raise AssertionError(wrong)
    except ValueError:
        pass
notmade.validate({})
notmade.validate(ON)
print('Without checks_record nothing is written; a value that is not true or false stops the scene at its start.')

# ---------------------------------------------------------------- the one line for a check's caller
it = notmade.task(run, ON, 'set', None, 'build and previews of save_a', 'save_a', scope='candidate')
fid = 'set:-:not_made_build_and_previews_of_save_a'
assert it['id'] == fid and it['state'] == 'left' and it['kind'] == 'not checked' and it['question'] == 'build and previews of save_a', it
assert it['open_reason']['class'] == 'unverified' and it['by'] in ('notmade', 'intake') and it['task'] == 'save_a' and it['because'] == 'program', it
assert 'no CUDA device found' in it['text'] and 'no CUDA device found' in it['why'] and 'Needed: the task save_a to end well.' in it['why'], it
assert it['evidence'][0] == 'q/done/save_a.json' and it['cause'] == 'task:save_a' and it['scope'] == 'candidate' and 'history' not in it, it
assert notmade.task(run, ON, 'set', None, 'build and previews of save_a', 'save_a', scope='candidate') is None      # said once in this process
notmade._SAID.clear()
again = notmade.task(run, ON, 'set', None, 'build and previews of save_a', 'save_a', scope='candidate')            # and once in the ledger after a restart
assert again['id'] == fid and len(ledger()) == 1 and 'history' not in ledger()[fid], ledger()
good, _ = task('save_b', 0)
assert evidence.admit(good) and notmade.task(run, ON, 'set', None, 'previews of save_b', 'save_b') is None and len(ledger()) == 1
assert notmade.task(run, ON, 'set', None, 'previews of never_b', 'never_b') is None and len(ledger()) == 1          # not handed out: nothing to say
s.code_task('wait_b', [], 'true', ngpu=0, minutes=1)
assert notmade.task(run, ON, 'motion', None, 'measure by wait_b', 'wait_b') is None                              # still running: the caller says when it waits no longer
late = notmade.task(run, ON, 'motion', None, 'measure by wait_b', 'wait_b', pending=True)
assert late['because'] == 'time' and 'had not ended' in late['why'], late
odd = notmade.task(run, ON, 'review', 'S1', 'critic of S1', 'save_b', unusable='it left no answer in the form asked for')
assert odd['state'] == 'left' and 'ended well, and it left no answer in the form asked for' in odd['why'] and odd['shot'] == 'S1', odd
assert notmade.task(run, ON, 'x:y', None, 'a check', 'save_a') is None and len(ledger()) == 3                      # a call that cannot be recorded stops nothing
print('One line records a task that was lost, ended badly or was refused, and nothing for a task that ended well.')

# ---------------------------------------------------------------- the record itself, and its taking back
it = notmade.state(run, 'compose', 'S1', 'composition of integration', 'the task save_c: exit 1 after 13 s: no CUDA device found',
                   ['the task save_c to end well'], task='save_c', because='program', covers=['frames 1-9'], version='integration', owner='compose')
cid = 'compose:S1:not_made_composition_of_integration'
assert it['id'] == cid and it['state'] == 'left' and it['version'] == 'integration' and it['covers'] == ['frames 1-9'] and it['covers_count'] == 1, it
assert it['needs'] == ['the task save_c to end well'] and it['rank'] == 0 and it['raised_by'] == ['save_c'], it
assert notmade.state(run, 'compose', 'S1', 'composition of integration', 'other words', [], version='integration')['why'] == it['why']
try:
    notmade.state(run, 'compose', 'S1', 'composition of look', 'x', [], because='weather')
    raise AssertionError('an unknown reason was taken')
except ValueError:
    pass
assert [x['id'] for x in notmade.standing(run)] == sorted(ledger()) and len(ledger()) == 4

# ---------------------------------------------------------------- no seat that looks at pictures is asked about it, and none can settle it
closure.add(run, 'kit', 'S1', 'lock_S1a:black:1', 'lock_S1a (AA, black) A box is black.', version='lock_S1a', owner='AA', kind='black')
st = closure.triage_begin(run, dict(ON, closure='act'), 'S1', 'pre', 'S1a', run / 's/lock_S1a/work/out', ask=lambda *a, **k: None)
assert list(st['ids'].values()) == ['kit:S1:lock_S1a:black:1'], st                      # only what is open goes to the seat
for fid_ in (cid, 'review:S1:not_made_critic_of_S1'):
    was = ledger()[fid_]
    assert closure._settle(run, fid_, 'dismissed', 'triage_S1', 'It names nothing a viewer would see.', dict(versions={fid_: was.get('version')})) is None
    assert ledger()[fid_] == was, (ledger()[fid_], was)
out = closure._close(run, dict(ON, closure='act'), lambda it: 'no seat settled it before the scene ended')
now = ledger()
assert all(now[k]['state'] == 'left' and now[k]['by'] in ('notmade', 'intake') and now[k]['open_reason']['class'] == 'unverified'
           for k in now if now[k].get('kind') == 'not checked'), now
print('A triage seat is asked only what is open; its verdict on a check that was not made is refused; the end of the scene leaves it as it is.')

# ---------------------------------------------------------------- the row of the delivery record
left = notmade.told(run, ON, keep=lambda it: it.get('source') != 'compose' or it.get('version') in ('integration',))
row = deliver.read()['lacks']['checks']
assert [x['id'] for x in left] == sorted(k for k in now if now[k].get('kind') == 'not checked' and now[k].get('scope') != 'candidate'), left
assert row['what'] == '3 checks that the scene was asked to make were not made' and row['others'] == 1 and cid in row['ids'], row
assert 'composition of integration (S1): the task save_c' in row['why'] and '1 more of candidates and versions that are not in the film' in row['why'], row
left = notmade.told(run, ON, keep=lambda it: it.get('source') == 'compose' and it.get('version') == 'lock_S1a')
row = deliver.read()['lacks']['checks']
assert left == [] and row['what'] == '4 checks of candidates and versions that are not in the film were not made' and 'ids' not in row, row
said = []
assert deliver.last(0, lambda *a: said.append(' '.join(map(str, a)))) == 0 and 'were not made' in said[-1], said
assert notmade.made(run, 'compose', 'S1', 'composition of integration', 'integration', pin='0f' * 32) is None   # not without what says so
cured = notmade.made(run, 'compose', 'S1', 'composition of integration', 'integration', ['compose/sets/integration/S1.json'])
assert cured['state'] == 'note' and cured['after'] == 'cured' and cured['history'][-1]['state'] == 'left', cured
assert cured['closing']['answer'] == 'cured' and cured['closing']['by'] == 'rule:notmade' and cured['closing']['evidence'] == ['compose/sets/integration/S1.json'], cured
assert cured['closing']['asked_of'] == dict(version='integration', proof=None), cured                           # the caller named no file: no pin is made up
assert 'rule_words' not in cured['closing'] and 'rule' not in cured['closing'], cured                           # nor a task: the rule's word alone, and no name is made up
assert cured['by'] in ('notmade', 'intake') and (not OWN_ROAD or (cured['by'] == 'notmade' and cured['left_by'] == 'notmade')), cured
assert notmade.made(run, 'compose', 'S1', 'composition of integration', 'integration', ['x.json']) is None      # nothing stands any more
assert notmade.made(run, 'compose', 'S2', 'composition of integration', 'integration', ['x.json']) is None      # nothing ever stood
for fid_ in list(ledger()):
    if ledger()[fid_].get('kind') == 'not checked' and ledger()[fid_]['state'] == 'left':
        closure.settle(run, fid_, 'note', 'rule', 'made by hand in this test', after='cured')
assert notmade.told(run, ON) == [] and 'checks' not in deliver.read()['lacks']
print('The delivery record names the checks of the film that were not made, counts those of what is not in the film, and takes the row back.')

# ---------------------------------------------------------------- a check that is found not made after the scene has ended
# The ledger above has ended (closure._close, as the scene's last step and `python3 checks/pilots.py RUN` do it). What arrives
# from now on the ledger leaves at once, under its own name and with its own words (closure.add).
# BEFORE this module settled such a record itself, that was how one stood. It is shown here on a twin that goes through the
# ledger's door alone: it has no reason that says it was never verified, and the ledger takes a seat's verdict on it.
twin = closure.add(run, 'compose', 'S6', 'not_made_twin_of_late', 'The check "twin of late" was not made: made up by this test', level='report',
                   version='late', kind='not checked', question='twin of late')
assert twin['state'] == 'left' and twin['by'] == 'closure' and twin['why'] == closure.AFTER_END and 'open_reason' not in twin, twin
assert twin['id'] in [x['id'] for x in notmade.standing(run)]
took = closure._settle(run, twin['id'], 'dismissed', 'triage_S6', 'It names nothing a viewer would see.', dict(versions={twin['id']: 'late'}))
assert took and took['state'] == 'dismissed' and took['by'] == 'triage_S6' and twin['id'] not in [x['id'] for x in notmade.standing(run)], took
# NOW: the same record through state(). It stands under this module's name, as unverified, with the cause and what is needed;
# the ledger's word that it arrived after the end is the first line of its history; the same seat's verdict is refused; it is
# stated once; and the delivery record counts it.
LATE = dict(task='compose_late_S6_1', because='program', version='late', owner='compose')
late_ = notmade.state(run, 'compose', 'S6', 'composition of late', 'the task compose_late_S6_1: exit 1 after 13 s: no CUDA device found',
                      ['the task compose_late_S6_1 to end well'], **LATE)
lid = 'compose:S6:not_made_composition_of_late'
assert late_['id'] == lid and late_['state'] == 'left' and late_['kind'] == 'not checked' and late_ == ledger()[lid], late_
if OWN_ROAD:
    assert late_['by'] == 'notmade', late_                                                    # under this module's name, not the ledger's
    assert late_['open_reason'] == {'class': 'unverified', 'detail': late_['why']}, late_      # with the reason of a check that was not made
    assert 'no CUDA device found' in late_['why'] and 'Needed: the task compose_late_S6_1 to end well.' in late_['why'], late_
    assert [(h['state'], h['by'], h['why']) for h in late_['history']] == [('left', 'closure', closure.AFTER_END)], late_
    assert closure._settle(run, lid, 'dismissed', 'triage_S6', 'It names nothing a viewer would see.', dict(versions={lid: 'late'})) is None
    assert ledger()[lid] == late_, (ledger()[lid], late_)
    assert notmade.state(run, 'compose', 'S6', 'composition of late', 'other words', [], **LATE) == late_ and ledger()[lid] == late_      # stated once
    assert [x['id'] for x in notmade.told(run, ON)] == [lid] and deliver.read()['lacks']['checks']['ids'] == [lid], deliver.read()['lacks']
    # One that stands as the ledger left it (what an intake's put() lets stand after the end, and what a ledger written by an earlier
    # tree holds) and is taken back here: the note is signed notmade, not with the name the item was left under, and that name is kept.
    stood = closure.add(run, 'compose', 'S6', 'not_made_composition_of_stood', 'The check "composition of stood" was not made: made up by this test',
                        level='report', version='stood', kind='not checked', question='composition of stood')
    assert stood['state'] == 'left' and stood['by'] == 'closure' and 'open_reason' not in stood, stood
    back = notmade.made(run, 'compose', 'S6', 'composition of stood', 'stood', ['named_by_this_test.json'], task='compose_stood_S6_1')
    assert back['state'] == 'note' and back['by'] == 'notmade', back                                # signed by this module
    assert back['left_by'] == 'closure' and back['history'][-1]['by'] == 'closure', back            # and the earlier name is kept
    assert back['closing']['by'] == 'rule:compose_stood_S6_1' and back['closing']['rule_words'] == 'notmade', back
    print('A check found not made after the scene\'s end: through the ledger\'s door alone it is left by `closure` with no reason, and a seat\'s '
          'verdict on it is taken (a twin shows it); through state() it stands by notmade as unverified, the ledger\'s word is in its history, '
          'the same verdict is refused, and the delivery record counts it. One that stands by `closure` and is taken back: the note is by '
          'notmade, left_by says closure.')
else:
    print('A check found not made after the scene\'s end, in a tree with the ledger\'s intake: the item is the intake\'s to settle and is not held '
          'here. As it was left: %s' % json.dumps(dict(by=late_.get('by'), why=late_.get('why'), open_reason=late_.get('open_reason')), sort_keys=True))
closure.settle(run, lid, 'note', 'rule', 'made by hand in this test', after='cured')
assert notmade.told(run, ON) == [] and 'checks' not in deliver.read()['lacks']

# ---------------------------------------------------------------- what a save without a GPU left out of the set it saved
rep = dict(packages=[dict(id='AA', status='loaded'), dict(id='BB', status='error, stand-ins kept', error=TRACE), dict(id='CC', status='missing, stand-ins kept')],
           base=dict(ok=True), look=dict(ok=False, error='Traceback\nValueError: no such node'), finish=dict(ok=True))
write(run / 'tasks/compose_save_x.json', dict(ngpu=0))
write(run / 'tasks/set_x.json', dict(ngpu=1))
scene_ = s.COMPOSE
assert scene_.dropped(rep, 'compose_save_x') == []                                       # without the key
s.CFG.update(ON)
assert scene_.dropped(rep, 'compose_save_x') == [dict(layer='package BB', error='RuntimeError: no CUDA device found'), dict(layer='look', error='ValueError: no such node')]
assert scene_.dropped(rep, 'set_x') == [] and scene_.dropped(None, 'compose_save_x') == [] and scene_.dropped(rep, 'no_such_task') == []
data = {}
scene_.partial(data, scene_.dropped(rep, 'compose_save_x'), 'compose_save_x', 'the set measured as version integration')
assert [r['layer'] for r in data['not_covered']] == ['package BB', 'look'] and data['not_made'][0]['covers'] == ['package BB', 'look'], data
assert 'which has no GPU' in data['not_made'][0]['why'] and 'compose_save_no_device' in data['not_made'][0]['needs'], data
del s.CFG['checks_record']
print('A save without a GPU that left a package on its stand-ins or skipped a layer is named; the same in a task with a GPU is the film as it is.')

# ---------------------------------------------------------------- which assembly a take-back was made on (closing.asked_of.pin)
# The losses are made up (in this tree's flow a lost composition check is not made again in the same run: see
# notmade.made and notmade_scene case G); what is tested is what the record carries when a caller does take one back.
s.CFG.update(ON)
measured = root / 'measured.blend'
measured.write_bytes(b'the assembly that the check read')
SHA = evidence.digest(measured)


def lose(sid, tag):
    """The composition of version `tag` of `sid` was not made, as compose.end() states it. Returns the item's id."""
    scene_.state(dict(shot=sid, version=tag, not_made=[dict(what='the measurement of version %s' % tag, why='made up by this test',
                                                              task='compose_%s_%s_1' % (tag, sid), because='time')]))
    fid_ = 'compose:%s:not_made_composition_of_%s' % (sid, tag)
    assert ledger()[fid_]['state'] == 'left' and ledger()[fid_]['version'] == tag, ledger().get(fid_)
    return fid_


# through the composition check itself, with whatever writes the closing in this tree (the ledger's intake where
# the tree has one, else notmade): the pin is the sha256 that the version's record states of the file it measured
fid_ = lose('S9', 'look')
scene_.state(dict(shot='S9', version='look', sha256=SHA))
c = ledger()[fid_]['closing']
assert ledger()[fid_]['state'] == 'note' and ledger()[fid_]['after'] == 'cured' and c['by'] == 'rule:notmade' and c['answer'] == 'cured', ledger()[fid_]
assert c['asked_of'] == dict(version='look', proof=None, pin=SHA) and c['evidence'] == ['compose/sets/look/S9.json'], c
assert 'pin' not in ledger()[fid_], ledger()[fid_]                                         # in the closing, not beside it on the item
# the ledger above has ended, so it left this item itself when it arrived (by `closure`, closure.add), and state() settled it under this
# module's name (the block above). The note of the take-back is signed by whoever wrote the closing; the name the item was left under is
# kept beside it (`left_by`), and the history has both: the ledger's word first, then this module's.
it = ledger()[fid_]
assert it['by'] in ('notmade', 'intake') and it['history'][-1]['state'] == 'left', it
assert not OWN_ROAD or (it['by'] == 'notmade' and it['left_by'] == 'notmade' and [h['by'] for h in it['history']] == ['closure', 'notmade'] and 'rule_words' not in c), it
# who looked: the first shard that returned, of those the version's record lists (compose.end() fills `shards`); the closing names it
# after "rule:" and keeps the rule's own name beside it. (These names are of no task: what is held here is which name state() passes on.
# That it is a task of a run, handed out and ended, is held on a run: notmade_scene, case K.) A record that lists no shard: no name.
fid_ = lose('S9', 'r3')
scene_.state(dict(shot='S9', version='r3', sha256=SHA, shards=[dict(name='compose_r3_S9_1', first=1, last=6, observed=True, sha256='1' * 64),
                                                                 dict(name='compose_r3_S9_7', first=7, last=12, observed=True, sha256='2' * 64)]))
c = ledger()[fid_]['closing']
assert c['by'] == 'rule:compose_r3_S9_1' and words_of(c) == 'notmade' and c['asked_of'] == dict(version='r3', proof=None, pin=SHA), c
assert c['evidence'] == ['compose/shots/r3/S9.json'] and ledger()[fid_]['by'] in ('notmade', 'intake') and (not OWN_ROAD or 'rule_words' in c), ledger()[fid_]
fid_ = lose('S9', 'r4')
scene_.state(dict(shot='S9', version='r4', sha256=SHA, shards=[dict(name='compose_r4_S9_1', first=1, last=6),
                                                                 dict(name='compose_r4_S9_7', first=7, last=12, observed=True, sha256='2' * 64)]))
assert ledger()[fid_]['closing']['by'] == 'rule:compose_r4_S9_7', ledger()[fid_]              # a shard the record does not say returned is not named
fid_ = lose('S9', 'r5')
scene_.state(dict(shot='S9', version='r5', sha256=SHA, shards=[]))
c = ledger()[fid_]['closing']
assert c['by'] == 'rule:notmade' and 'rule_words' not in c and 'rule' not in c, c
# a version whose record states no file (nothing was measured): the take-back names none, and none is made up
fid_ = lose('S9', 'cams')
scene_.state(dict(shot='S9', version='cams'))
c = ledger()[fid_]['closing']
assert c['asked_of'] == dict(version='cams', proof=None) and c['evidence'] == ['compose/sets/cams/S9.json'], c
# a take-back is of the same version, exactly. A check of another version leaves the record as it is, whatever it
# brings: its own record and hash, this version's record, a hash of the right form, no pin; so does a caller that
# names no version. (The comparison in notmade.made() removed or weakened: one of these takes the record back.)
other = root / 'other.blend'
other.write_bytes(b'the assembly of another version')
fid_ = lose('S9', 'surface')
was = ledger()[fid_]
for version, record_, pin in (('motion', 'compose/shots/motion/S9.json', evidence.digest(other)), ('motion', 'compose/shots/surface/S9.json', SHA),
                              ('motion', 'compose/shots/motion/S9.json', SHA[::-1]), ('motion', 'compose/shots/motion/S9.json', None),
                              ('', 'compose/shots/surface/S9.json', SHA), (None, 'compose/shots/surface/S9.json', SHA)):
    assert notmade.made(run, 'compose', 'S9', 'composition of surface', version, [record_], pin=pin) is None, (version, record_, pin)
    assert ledger()[fid_] == was, (version, record_, pin, ledger()[fid_])
scene_.state(dict(shot='S9', version='motion', sha256=evidence.digest(other)))             # the check of another version, made in full, as compose.end() says it
assert ledger()[fid_] == was, ledger()[fid_]
none_ = notmade.state(run, 'compose', 'S9', 'composition by a caller without versions', 'made up by this test', [], task='compose_x_S9_1', because='time')
assert none_['state'] == 'left' and none_.get('version') is None, none_
assert notmade.made(run, 'compose', 'S9', 'composition by a caller without versions', 'surface', ['x.json'], pin=SHA) is None      # nor the other way round
assert notmade.made(run, 'compose', 'S9', 'composition by a caller without versions', None, ['x.json'])['state'] == 'note'
scene_.state(dict(shot='S9', version='surface', sha256=SHA))                                # the same version: taken back
c = ledger()[fid_]['closing']
assert ledger()[fid_]['state'] == 'note' and c['asked_of'] == dict(version='surface', proof=None, pin=SHA) and c['evidence'] == ['compose/shots/surface/S9.json'], ledger()[fid_]
# the two doors, each by itself. One: an intake whose cure() can carry the pin is handed it, and only when there is one.
ids = [lose('S9', tag) for tag in ('integration', 'round2', 'finish', 'r6', 'r7')]
left_as = {k: ledger()[k]['by'] for k in ids}             # who had left each (they arrived after the scene's end: this module, or the ledger where an intake let that stand)
calls = []


class CarriesPin:
    not_made = staticmethod(lambda *a, **k: None)

    @staticmethod
    def cure(run, it, question, version, by, evidence, proof=None, author=None, pin=None, **more):
        calls.append(dict(id=it['id'], question=question, version=version, by=by, evidence=evidence, proof=proof, pin=pin, more=more))
        return dict(it, handed=True)


class CarriesTask:                                       # an intake whose cure() can carry the task too
    not_made = staticmethod(lambda *a, **k: None)

    @staticmethod
    def cure(run, it, question, version, by, evidence, proof=None, author=None, pin=None, task=None, **more):
        calls.append(dict(id=it['id'], by=by, pin=pin, task=task, more=more))
        return dict(it, handed=True)


class NoPin:                                             # an intake of before: any other keyword of its cure() lands on the item
    not_made = staticmethod(lambda *a, **k: None)

    @staticmethod
    def cure(run, it, question, version, by, evidence, proof=None, author=None, **more):
        calls.append(dict(id=it['id'], more=more))
        return dict(it, handed=True)


real = sys.modules.get('intake')
try:
    sys.modules['intake'] = CarriesPin
    assert notmade.made(run, 'compose', 'S9', 'composition of integration', 'integration', ['a.json'], pin=SHA)['handed']
    assert calls == [dict(id=ids[0], question='composition of integration', version='integration', by='rule:notmade', evidence=['a.json'], proof=None, pin=SHA, more={})], calls
    assert ledger()[ids[0]]['state'] == 'left'                  # (the stand-in wrote nothing)
    assert notmade.made(run, 'compose', 'S9', 'composition of integration', 'integration', ['a.json'])['handed']
    assert calls[-1]['pin'] is None and calls[-1]['more'] == {} and len(calls) == 2, calls      # no pin: the call as it was
    # Two: an intake whose cure() has no such keyword is not handed a pin that it would put elsewhere; the closing is written here
    sys.modules['intake'] = NoPin
    own = notmade.made(run, 'compose', 'S9', 'composition of round2', 'round2', ['b.json'], pin=SHA)
    assert len(calls) == 2 and 'handed' not in own and own['closing']['asked_of'] == dict(version='round2', proof=None, pin=SHA), (calls, own)
    assert own['state'] == 'note' and own['after'] == 'cured' and own['open_reason'] is None and own['closing']['evidence'] == ['b.json'] and 'pin' not in own, own
    assert own['by'] == 'notmade' and own['left_by'] == left_as[ids[1]] and own['history'][-1]['by'] == left_as[ids[1]], (own, left_as)      # signed here, the earlier name kept
    assert not OWN_ROAD or left_as[ids[1]] == 'notmade', left_as
    assert notmade.made(run, 'compose', 'S9', 'composition of finish', 'finish', ['c.json'])['handed'] and calls[-1] == dict(id=ids[2], more={}), calls
    # Three: who looked. An intake whose cure() can carry the task is handed it, beside the rule's own name, and only when there is one;
    # one that cannot is not handed a task that it would put on the item: the closing is written here, with both names
    sys.modules['intake'] = CarriesTask
    assert notmade.made(run, 'compose', 'S9', 'composition of r6', 'r6', ['d.json'], pin=SHA, task='compose_r6_S9_1')['handed']
    assert calls[-1] == dict(id=ids[3], by='rule:notmade', pin=SHA, task='compose_r6_S9_1', more={}), calls
    assert notmade.made(run, 'compose', 'S9', 'composition of r6', 'r6', ['d.json'], pin=SHA)['handed'] and calls[-1] == dict(id=ids[3], by='rule:notmade', pin=SHA, task=None, more={}), calls
    sys.modules['intake'] = CarriesPin
    n = len(calls)
    own = notmade.made(run, 'compose', 'S9', 'composition of r6', 'r6', ['d.json'], pin=SHA, task='compose_r6_S9_1')
    assert len(calls) == n and 'handed' not in own and own['closing']['by'] == 'rule:compose_r6_S9_1' and own['closing']['rule_words'] == 'notmade', (calls, own)
    assert own['by'] == 'notmade' and own['left_by'] == left_as[ids[3]] and own['closing']['asked_of'] == dict(version='r6', proof=None, pin=SHA), own
    assert notmade.made(run, 'compose', 'S9', 'composition of r7', 'r7', ['e.json'], pin=SHA)['handed'] and len(calls) == n + 1, calls      # no task: its door, as before
finally:
    if real is None:
        del sys.modules['intake']
    else:
        sys.modules['intake'] = real
for fid_ in ids:
    if ledger()[fid_]['state'] == 'left':
        closure.settle(run, fid_, 'note', 'rule', 'made by hand in this test', after='cured')
del s.CFG['checks_record']
print('A take-back says which assembly was measured (closing.asked_of.pin: the sha256 of the version\'s record), through the intake\'s cure() where it '
      'can carry one and by this module where it cannot; no pin is made up where the record states no file; a check of another version, or of '
      'none, takes nothing back.')
print('A take-back says who looked (after "rule:", the first shard that the version\'s record says returned; the rule\'s own name beside it), through '
      'the intake\'s cure() where it can carry a task and by this module where it cannot; no name is made up where the record lists no shard. A note '
      'that this module writes is signed with its own name, and keeps the name the item was left under in `left_by`%s.'
      % (' (here its own too: the items arrived after the scene\'s end and state() settled them)' if OWN_ROAD else ''))

# ---------------------------------------------------------------- the kit in a real Blender that renders nothing
shots = scene(s)
k = kit()
shutil.copyfile(tree / 'kit/cuda_setup.py', k / 'cuda_setup.py')         # this tree's own device setup, not the sandbox's CPU adapter
CALL = "    import sys; sys.path.insert(0, %r); import cuda_setup; cuda_setup.enable_cuda(bpy.context.scene)\n" % str(k)


def save(name, where, env=None):
    """The command of a save task (checks/compose.py save) on a copy of the set, with the device call put into `where`."""
    work = root / name
    shutil.copytree(s.SET, work / 'out')
    p = work / 'out' / where
    text = p.read_text()
    head = 'def build_base():\n' if where == 'base.py' else 'def build():\n'
    assert text.count(head) == 1
    p.write_text(text.replace(head, head + CALL))
    cmd = ['blender', '-b', '--factory-startup', '--disable-autoexec', '-t', '2', '--python-exit-code', '1', '-P', 'out/build.py',
           '-P', str(k / 'compose_scan.py'), '--', '--shot', 'S1', '--no-shot']
    env = dict({x: v for x, v in os.environ.items() if x != 'C2V_NO_RENDER'}, CUDA_VISIBLE_DEVICES='-1', PWD=str(work), **(env or {}))      # (Blender reads PWD)
    r = subprocess.run(cmd, cwd=work, env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, timeout=120)
    return r.returncode, r.stdout, work / 'out'


rc, said, out = save('base_before', 'base.py')
assert rc != 0 and 'RuntimeError: no CUDA device found' in said and not (out / 'scene_s1.blend').exists(), said[-1500:]
rc, said, out = save('base_after', 'base.py', dict(C2V_NO_RENDER='1'))
assert rc == 0 and (out / 'scene_s1.blend').stat().st_size > 1000, said[-1500:]
note = lib.read_json(out / 'save_note.json')
assert note['device'] == ['no CUDA device found'] and 'renders nothing' in note['said'] and 'CUDA_SETUP no CUDA device found' in said, (note, said[-800:])
rep = lib.read_json(out / 'preview/build_report.json')
assert rep['base']['ok'] and [r['status'] for r in rep['packages']] == ['loaded'], rep
print('The device call in the base: the save ends at it as before; told that it renders nothing, it saves the set and keeps a note.')

rc, said, out = save('region_before', 'region_box.py')
rep = lib.read_json(out / 'preview/build_report.json')
assert rc == 0 and (out / 'scene_s1.blend').exists() and not (out / 'save_note.json').exists(), said[-1500:]       # it "ends well"
assert rep['packages'][0]['status'] == 'error, stand-ins kept' and 'no CUDA device found' in rep['packages'][0]['error'], rep['packages']
s.CFG.update(ON)
write(run / 'tasks/region_before.json', dict(ngpu=0))
assert scene_.dropped(rep, 'region_before') == [dict(layer='package BOX', error='RuntimeError: no CUDA device found')]
rc, said, out = save('region_after', 'region_box.py', dict(C2V_NO_RENDER='1'))
rep = lib.read_json(out / 'preview/build_report.json')
write(run / 'tasks/region_after.json', dict(ngpu=0))
assert rc == 0 and rep['packages'][0]['status'] == 'loaded' and rep['packages'][0]['objects'] >= 1 and scene_.dropped(rep, 'region_after') == [], rep['packages']
assert lib.read_json(out / 'save_note.json')['device'] == ['no CUDA device found']
print('The device call in a package: the save "ends well" on the stand-ins, which the record names; told that it renders nothing, the package is built.')

# ---------------------------------------------------------------- the callers that say it in one line, each through its own place
# Each block goes through the function of the scheduler (or of the real check) that reads the task, first without the
# key and then with it: the line at that place taken out, and its block fails.
s.CFG.pop('checks_record', None)
notmade._SAID.clear()
(run / 'findings.json').rename(run / 'findings_ended.json')      # the ledger above has ended (closure._close); these are told to one that runs
there = lambda fid_: ledger().get(fid_)


def said(fid_, call, name, *words):
    """`call` records nothing without the key and the item `fid_` with it: it stands, names the task and says `words`."""
    assert there(fid_) is None, there(fid_)
    call()
    assert there(fid_) is None, 'written without checks_record: %r' % (there(fid_),)
    s.CFG.update(ON)
    try:
        call()
    finally:
        del s.CFG['checks_record']
    it = there(fid_)
    assert it and it['state'] == 'left' and it['kind'] == 'not checked' and it['task'] == name, (fid_, it)
    assert it['by'] in ('notmade', 'intake') and it['open_reason']['class'] == 'unverified' and 'history' not in it, (fid_, it)
    for w in words:
        assert w in it['why'], (w, it['why'])
    return it


# a set candidate whose build ended with rc 1: its previews were not made (sched.py set_report)
bad, _ = task('set_k1', 1)
it = said('set:-:not_made_build_and_previews_of_set_k1', lambda: s.set_report(bad), 'set_k1', 'exit 1', 'no CUDA device found')
assert it['scope'] == 'candidate' and it['because'] == 'program' and s.set_report(bad)['rep'] == {}, it
# a build that ended with rc 0 and left no previews: its result is refused, and that is a loss too (notmade.task with evidence.REJECTED)
empty, _ = task('set_k2', 0)
it = said('set:-:not_made_build_and_previews_of_set_k2', lambda: s.set_report(empty), 'set_k2', 'ended well and what it left was not admitted')
assert evidence.REJECTED['set_k2'] and lib.read_json(run / 'q/done/set_k2.json')['rc'] == 0 and it['scope'] == 'candidate', (it, evidence.REJECTED)
refused, _ = task('measure_k2', 0)
assert evidence.admit(refused, lambda out: {}['frames']) is None and evidence.REJECTED['measure_k2'] == "'frames'"
s.CFG.update(ON)
it = notmade.task(run, s.CFG, 'motion', None, 'measure by measure_k2', 'measure_k2')
assert it and it['because'] == 'program' and 'ended well and what it left was not admitted (%s)' % evidence.REJECTED['measure_k2'] in it['why'], it
assert evidence.admit(refused) and notmade.task(run, s.CFG, 'motion', None, 'measure by measure_k2 again', 'measure_k2') is None      # admitted since: no loss
del s.CFG['checks_record']
# a critic that ended and left no answer in the form asked for (sched.py write_notes)
for sid_ in ('S7', 'S8'):
    task('crit_' + sid_, 0)
s.write_notes([dict(id='S7')])                                                          # without the key: the same reading, no record
assert there('review:S7:not_made_critic_of_S7') is None and (s.NOTES / '.done_S7').exists()
s.CFG.update(ON)
s.write_notes([dict(id='S8')])                                                          # (a critic is read once: the second one, with the key)
del s.CFG['checks_record']
it = there('review:S8:not_made_critic_of_S8')
assert it and it['state'] == 'left' and it['kind'] == 'not checked' and it['task'] == 'crit_S8' and it['shot'] == 'S8' and (s.NOTES / '.done_S8').exists(), it
assert it['by'] in ('notmade', 'intake') and it['open_reason']['class'] == 'unverified', it
assert 'ended well, and it left no answer in the form asked for' in it['why'], it
# the film's motion measure that ended badly (sched.py pilots_end)
s.CFG['pilots'] = 'report'
assert s.piloted()
task('pilot_motion', 1, 'Traceback (most recent call last):\nValueError: no frames to measure\n')
it = said('motion:-:not_made_motion_measure_of_the_film', s.pilots_end, 'pilot_motion', 'exit 1', 'ValueError: no frames to measure')
# a measure of the real check that ended badly (checks/realcheck.py _result)
task('zr_k1', 3, 'too few photographs\n')
it = said('real:-:not_made_measure_of_the_real_check_zr_k1', lambda: s.REAL._result('zr_k1', 'measure.json'), 'zr_k1', 'exit 3', 'too few photographs')
assert s.REAL._result('zr_k1', 'measure.json') is None and s.REAL._result('zr_never', 'measure.json') is None and there('real:-:not_made_measure_of_the_real_check_zr_never') is None
# one of them taken back, in this ledger that runs (by a caller that names no task): the note is signed as the item was, and says so
back = notmade.made(run, it['source'], it.get('shot'), it['question'], it.get('version'), ['named_by_this_test.json'])
assert back['id'] == it['id'] and back['state'] == 'note' and back['closing']['by'] == 'rule:notmade' and back['by'] == it['by'], (back, it)
assert not OWN_ROAD or (back['by'] == 'notmade' and back['left_by'] == 'notmade' and back['history'][-1]['by'] == 'notmade'), back
print('Set previews of a failed build, a build whose result was refused, a critic without an answer, the film\'s motion measure and a measure of the '
      'real check: each is recorded by its own caller with the key, and by none without it.')

# ---------------------------------------------------------------- anything that renders still stops without a device
code = ("import sys, types\nsys.path.insert(0, %r)\nimport bpy, cuda_setup\n"
        "try:\n    cuda_setup.enable_cuda(bpy.context.scene)\n    print('ENABLED')\nexcept RuntimeError as e:\n    print('STOPPED', e)\n" % str(k))


def setup(env, code=code):
    env = dict({x: v for x, v in os.environ.items() if x != 'C2V_NO_RENDER'}, CUDA_VISIBLE_DEVICES='-1', **env)
    return subprocess.run(['blender', '-b', '--factory-startup', '--python-expr', code], env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, timeout=90).stdout


for env, want in ((dict(), 'STOPPED no CUDA device found'), (dict(C2V_NO_RENDER='0'), 'STOPPED no CUDA device found'), (dict(C2V_NO_RENDER='1'), 'ENABLED')):
    out = setup(env)
    assert want in out and ('CUDA_SETUP no CUDA device found' in out) == (want == 'ENABLED'), (env.get('C2V_NO_RENDER'), out[-800:])
# Only the missing device is a note. It is told by the library's own list of devices, never by the words of an error:
# a library whose refresh fails ends the task as it always did, also in a task that renders nothing and also when
# its error has the very words of the missing device; and the note is made of the library's empty list alone.
FAKE = ("import sys, types\nsys.path.insert(0, %r)\nimport bpy, cuda_setup\n"
        "class Prefs:\n    compute_device_type = None\n    devices = DEVICES\n    def refresh_devices(self):\n        if SAYS: raise RuntimeError(SAYS)\n"
        "ns = types.SimpleNamespace\nscene = bpy.context.scene\n"
        "cuda_setup.bpy = ns(context=ns(scene=scene, preferences=ns(addons={'cycles': ns(preferences=Prefs())})))\n"
        "try:\n    got = cuda_setup.enable_cuda(scene)\n    print('ENABLED', got, cuda_setup.NOTES, scene.cycles.device)\nexcept RuntimeError as e:\n    print('STOPPED', e, cuda_setup.NOTES)\n" % str(k))
for words in ('the driver did not answer', 'no CUDA device found'):
    for env in (dict(C2V_NO_RENDER='1'), dict()):
        out = setup(env, 'DEVICES, SAYS = [], %r\n' % words + FAKE)
        assert 'STOPPED %s []' % words in out and 'CUDA_SETUP' not in out, (words, env, out[-800:])
out = setup(dict(C2V_NO_RENDER='1'), 'DEVICES, SAYS = [], None\n' + FAKE)
assert "ENABLED [] ['no CUDA device found'] GPU" in out, out[-800:]
out = setup(dict(C2V_NO_RENDER='1'), "import types\nDEVICES, SAYS = [types.SimpleNamespace(type='CUDA', name='card 0', use=False), types.SimpleNamespace(type='OPTIX', name='card 0 rtx', use=True)], None\n" + FAKE)
assert "ENABLED ['card 0'] [] GPU" in out and 'CUDA_SETUP' not in out, out[-800:]             # a device is listed: it is switched on, no note
print('The device setup: a missing device stops whatever renders and is a note in a task that renders nothing; any error of the library stops both.')
text = (tree / 'kit/cuda_setup.py').read_text()
assert text.count('    if not names:\n        raise RuntimeError("no CUDA device found")\n') == 1      # the line the CPU adapters of the tests replace
print('notmade_unit ok')
