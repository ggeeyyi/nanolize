# Copyright (c) 2026 NVIDIA CORPORATION & AFFILIATES. All rights reserved.
# SPDX-License-Identifier: Apache-2.0

"""A kept round closes nothing on the answer of its own seats, and a program's report closes a finding only as
the measurement that raised it (lanework/reopen.py: Reopen.settle, Reopen.credit, Reopen.ruled, Reopen.counted).

A round changes locked data, and its own seats decide whether it is kept. Their `cured` keeps the round and closes
nothing: the finding is OPEN by `reopen` with `reopen.credit: pending` and their record under `round_cure`
(stage/5-reopen.json `pending`). It is closed, or left, on an answer about the NEW lock that the round did not
give itself: the answer the item carries from the ledger's other package (`verify`, read by its outcome, its
version and who answered), else the stage's own question to NEW sessions (tasks reopenclose<round>_*), who are
shown the version the finding was found in beside the new lock and are not told that a cure was tried.
`reopen.credit` then says `seats` or `verify`, `none` where no cure was credited, and `rule` for a finding a rule
raised that was closed on that rule made again.

1. In process, without a scene:
   - every branch of the reading of a program's `cured` (ruled): what a credit takes, and each refusal with the
     words that begin with the version the report is of; the two forms a rule-raised finding is known by
   - recheck(): a `cured` that cannot be credited is `unverified` for the round and says `own: cured`
   - settle(): a rule's cure whose lock is another file when the round is settled than the one the program read
     is LEFT, with "shown cured by the program of the round only"; with the same file it is closed (credit rule)
   - counted(): a finding that stays open upstream is counted once: by the ledger's lack where its end names
     it, by the lack `upstream` only where it does not; the rows always stand in the entry beside `lacks`
2. Whole scenes, side by side.
   Seats (the stage's own question):
     seats       the outside seats see it cured: closed on THEIR answer; the round's own answer stands beside it
     waved       the round's seats say cured, the outside seats say STILL THERE: the round stays kept (the data,
                 the locks, the farm), the finding is LEFT with that reason, the delivery record and the scene's
                 last line say it. This is the round that waves its own change through
     waveworse, waveblind      ... worse / cannot tell: left, with the class of that answer
     seats2      a finding with two seats: both outside sessions say cured: closed
     waveone     ... one of the two says still there: every seat must see the cure; left
     noclock     the outside seats do not answer before the stage's clock ends: left (bounds), and it says so
     watchwaved  two shots; a finding the first question found cured, whose lock a round for the other finding
                 replaced: its own seats see it cured on the new lock and the outside seats do not: left; so is
                 the other finding
   No note stays untold (Reopen.late; no key of the ledger's other package: nobody else asks):
     qcnote      beside the round's finding the shot has two NOTES that nobody asks of the new lock: one the check
                 of a preview raised (by the triage seat, no reach; the check of the farm's frames, CONSTRUCTED
                 here as read whole, finds no fault and closes nothing) and one of another source. The round is
                 kept. At the scene's end both are LEFT by the stage (unverified, what they were under `was`):
                 the delivery record names them (`lacks.closure`) and the scene's last line counts them. The
                 round's own finding is credited as in `seats`
   The answer of the ledger's other package (a stand-in for checks/closure.py `checks_of`, which the stage calls
   before it reads the items):
     vcured      the item carries `verify` about the new lock, cured, by seats that are not the round's: closed
                 on that record, nobody asked again
     vstill, vworse, vblind    ... still there / worse / unverified: left with that outcome, nobody asked again
     vother      the record is about the lock the round REPLACED: no answer about the new one; the stage asks
     vround      the record names the round's own seats: no outside answer; the stage asks
     vnameless   the record says cured about the new lock and one of its votes carries no name: `closing.by` could
                 not be exactly the names of its votes, so it is no credit; the stage asks
     vpin        the record says still there under the NEW lock's name and names another saved file than that
                 lock's own check states: no answer about what goes on, the stage asks; its seats answer cured.
                 Two answers under one version name close nothing: left (class still), both named. vpinplant:
                 the same with the stage not looking for the other answer (a planted fault): the seats' cured
                 closes the item, and what `vpin` asserts must FAIL on it
     stands      that package has settled the finding itself meanwhile (left by `verify`): not written over
   A finding a rule raised (`reopen.credit: rule`; the rows decided for this credit):
     rule        the program that makes the rule again says cured, of the trial version and the new lock, with the
                 limits the finding was raised with: the round is kept and the finding is closed on that report;
                 the closing names the program's task, the rule, the limits on both sides, the lock and its file;
                 no seat is asked; the delivery record says on what it was closed (`reopen_rule`, no lack)
     ruleother   it says cured of ANOTHER version (the data in use, the lock before the round): not credited
     rulelimits  it says cured with OTHER limits than the finding was raised with: not credited
     rulebare    it says cured and names neither rule nor limits nor what it read: not credited
     seatprogram a finding a SEAT raised, handed to such a program (a planted order), which says cured in the full
                 form: not credited
                 In each of the four the round is not kept, no locked data changes, the finding is left with
                 "shown cured by the program of the round only, of <version>", and the delivery record names it
   Planted faults of the stage; what the rows above assert must FAIL on each:
     plantabout  the stage does not hold what the report is about            (the assertions of ruleother)
     plantlimits it does not compare the limits                               (rulelimits)
     plantseat   it takes a seat's finding as raised by a rule                (seatprogram)
     plantcredit it closes a finding on the answer of the round's own seats   (waved)
"""
import hashlib
import json
import sys
import tempfile
import time
import traceback
import types
from pathlib import Path

from _revise import root, rj, tree
from _reopen import ITEM, CLOSINGS, scenes, ended, journal, st, ledger, going, farm, untouched, last_line, credited, uncredited, close_tasks, standard, seated, task_records

sys.path.insert(0, str(tree))
import c2vtree  # noqa: E402,F401
import closure  # noqa: E402
import lib      # noqa: E402
import reopen   # noqa: E402

SEAT, RULE, TWO = 'review:S1:sway', 'proof:S1:energy_s1@lock', 'review:S2:motion1'
QCNOTE, PLAIN = 'qc:S1:reel_judder_4-9', 'critic:S1:tint'      # (_reopen_scene.py: qcnote, plainnote)
LIMITS = dict(test='energy', tolerance=0.02, frames=[4, 9])      # (_reopen_scene.py)
ONLY = 'shown cured by the program of the round only'

# ---------------------------------------------------------------- the scenes are started first
base = root('reopen_credit')
ON = dict(reopen_rounds=1)
RULED, SEATED, PAIR = 'nolabel proofshot proofnow again', 'nolabel seatlabel seatprogram', 'nolabel seatlabel twoseats'
CASES = dict(seats='', waved='closestill', waveworse='closeworse', waveblind='closeblind', seats2=PAIR, waveone=PAIR + ' closestill closeone',
             oneblind='closeblind closeone', vone='hookcured recordone', vonestill='hookcured recordone closestill closeone',
             watchwaved='both seencured firstonly closestill', qcnote='qcnote plainnote',
             vcured='hookcured', vstill='hookstill', vworse='hookworse', vblind='hookblind', vother='hookother', vround='hookround', vnameless='hooknameless',
             vpin='hookpin', vpinplant='hookpin plantbeside', stands='hookleft',
             rule=RULED, ruleother=RULED + ' againother', rulelimits=RULED + ' againlimits', rulebare=RULED + ' againbare', seatprogram=SEATED,
             plantabout=RULED + ' againother plantabout', plantlimits=RULED + ' againlimits plantlimits', plantseat=SEATED + ' plantseat',
             plantcredit='closestill plantcredit')
JOBS = {n: (base / n, dict(config=ON, case=case)) for n, case in CASES.items()}
JOBS['noclock'] = (base / 'noclock', dict(config=dict(ON, reopen_min=1.5), case='closelate'))
got = scenes(JOBS, width=8)
print('%d scenes ended' % len(JOBS), flush=True)

# ---------------------------------------------------------------- 1. in process
assert reopen.rule_of(dict(verify_by=dict(rule='proof', phase='lock'))) == 'proof' and reopen.rule_of(dict(source='proof')) == 'proof', 'the two forms of a rule-raised finding'
for it in (dict(source='review'), dict(source='proof', verify_by=dict(rule='seat')), dict(source='proof', verify_by=dict(phase='lock')), dict(source='qc', reach_by='look')):
    assert reopen.rule_of(it) is None, ('no rule raised this one', it)
assert reopen.rechecks(dict(source='review')) is None and reopen.rechecks(dict(verify_by=dict(rule='another'))) is None, 'no program makes a seat\'s finding, or an unknown rule, again'

run = Path(tempfile.mkdtemp(prefix='reopen_credit-'))
for d in ('tasks', 'stage', 'reopen', 'film'):
    (run / d).mkdir(parents=True)
lib.write_json(run / 'config.json', dict(reopen_rounds=1, closure='report', data=True))
ver = run / 'reopen' / 'r1' / 'version'
task_records(run, 'proof_again_lock_1', 'cmd')     # the task the stand-in report names: a program's task of the run that ended (no scheduler in this section)
out = lambda name: str(run / 's' / ('lock_' + name) / 'work' / 'out')
entry = lambda name, pin: dict(name=name, dir=out(name), proof='proof-of-' + name, check=dict(blend_sha256=pin) if pin else {})
after = dict(S1=entry('S1fixre1', 'aa'), S2=entry('S2are1', 'bb'))
LIM = dict(test='e', tolerance=0.02)
item = dict(id='proof:S1:e@lock', source='proof', shot='S1', text='the test "e: S1" fails', verify_by=dict(rule='proof', phase='lock', test='e: S1'))
whole = dict(version=str(ver), locks={sid: e['dir'] for sid, e in after.items()})
ans = lambda **kw: dict(dict(outcome='cured', reason='as expected', by=['proof_again_lock_1'], record='proof_at/again/proof_again_lock_1', rule='proof', limits=dict(LIM),
                             raised=dict(record='proof_at/lock', limits=dict(LIM)), about=whole), **kw)
stage = reopen.Reopen(dict(RUN=run, CFG=rj(run / 'config.json'), SET=run / 'set', SIM=types.SimpleNamespace(version=lambda: 2),
                           CLOSURE=types.SimpleNamespace(mode=lambda: 'report')), None)
stage.until = time.time() + 600
stage.current = dict(S1=entry('S1fix', 'a0'), S2=entry('S2a', 'b0'))      # the locks in use when the round is tried: the round makes both again

ok, said = stage.ruled(item, ans(), ver, after)
assert ok is True and said == dict(rule='proof', limits=LIM, raised=dict(record='proof_at/lock', limits=LIM),
                                   about=dict(version='S1fixre1', pin='aa', pins={'S1fixre1': 'aa'}, read=dict(version=str(ver), locks=dict(S1=out('S1fixre1'))))), said
ok, both = stage.ruled(dict(item, shot=None), ans(), ver, after)      # an item of the data itself: every lock of the round
assert ok is True and both['about']['version'] == ['S1fixre1', 'S2are1'] and both['about']['pins'] == {'S1fixre1': 'aa', 'S2are1': 'bb'} \
    and both['about']['pin'] == lib.fingerprint(both['about']['pins']), both
# the fingerprint, by its recipe: the SHA-256, in hex, of json.dumps(pins, sort_keys=True, separators=(',', ':')) in UTF-8
assert both['about']['pin'] == hashlib.sha256(json.dumps(both['about']['pins'], sort_keys=True, separators=(',', ':')).encode('utf-8')).hexdigest(), both['about']
# the form follows the item: a list never stands on an item that has a shot, and an item of the data itself has one even where the round made one lock
assert reopen.rule_file({'S1fixre1': 'aa'}, 'S1') == dict(version='S1fixre1', pin='aa')
assert reopen.rule_file({'S1fixre1': 'aa'}, None) == dict(version=['S1fixre1'], pins={'S1fixre1': 'aa'}, pin=lib.fingerprint({'S1fixre1': 'aa'}))
stage.current = dict(S1=entry('S1fix', 'a0'))        # a scene of one shot
ok, single = stage.ruled(dict(item, shot=None), ans(about=dict(whole, locks=dict(S1=out('S1fixre1')))), ver, dict(S1=after['S1']))
assert ok is True and single['about']['version'] == ['S1fixre1'] and single['about']['pins'] == {'S1fixre1': 'aa'}, single
# An item of the data itself is about the data as EVERY lock in use holds it. A lock that goes on as it is (the round did not make it again) was
# not read by the program: no credit, whatever the report says of the others. An item of a shot is about its shot's lock alone
stage.current = dict(S1=entry('S1fix', 'a0'), S2=entry('S2a', 'b0'))
one_of_two = dict(about=dict(whole, locks=dict(S1=out('S1fixre1'))))
ok, why = stage.ruled(dict(item, shot=None), ans(**one_of_two), ver, dict(S1=after['S1']))
assert ok is False and why == 'of S1fixre1: S2a goes on too, and the report is not about it', why
stage.current = dict(S1=entry('S1fix', 'a0'), S2=entry('S2a', 'b0'), S3=entry('S3b', 'c0'))
ok, why = stage.ruled(dict(item, shot=None), ans(**one_of_two), ver, dict(S1=after['S1']))
assert ok is False and why == 'of S1fixre1: S2a, S3b go on too, and the report is not about it', why
ok, why = stage.ruled(dict(item, shot=None), ans(), ver, after)                    # two of three made again and read
assert ok is False and why == 'of S1fixre1 S2are1: S3b goes on too, and the report is not about it', why
ok, said = stage.ruled(item, ans(**one_of_two), ver, dict(S1=after['S1']))          # the same round, an item of S1: its own lock is what it is about
assert ok is True and said['about']['version'] == 'S1fixre1', said
stage.current = dict(S1=entry('S1fix', 'a0'), S2=entry('S2a', 'b0'))


def refuse(words, it=item, locks=after, **kw):
    ok, why = stage.ruled(it, ans(**kw), ver, locks)
    assert ok is False and words in why and why.startswith('of '), (words, ok, why)
    return why


refuse('no rule raised this finding', it=dict(id=SEAT, source='review', shot='S1', text='t'))
refuse('no rule raised this finding', it=dict(item, verify_by=dict(rule='seat')))
refuse('its answer does not name', about=None)
refuse('its answer does not name', about=dict(version=str(ver)))
refuse('its answer does not name', about=dict(locks=whole['locks']))
refuse('not of S1fixre1, the trial version', about=dict(whole, version=str(run / 'data' / 'chosen')))                # the data in use
refuse('not of S1fixre1, the trial version', about=dict(whole, locks=dict(S1=out('S1fix'))))                          # the lock before the round
refuse('not of S1fixre1, the trial version', about=dict(whole, locks=dict(S2=out('S2are1'))))                         # another shot's lock
refuse('not of S1fixre1 S2are1, the trial version', it=dict(item, shot=None), about=dict(whole, locks=dict(S1=out('S1fixre1'))))      # not every lock of the round
refuse('states no saved file', locks=dict(after, S1=entry('S1fixre1', None)))
refuse('the rule made again is', rule='qc')
refuse('the rule made again is', rule=None)
refuse('does not name the limits', limits=None)
refuse('does not name the limits', raised=None)
refuse('does not name the limits', raised=dict(limits=dict(LIM)))                                                      # no record that raised it
refuse('does not name the limits', limits={}, raised=dict(record='proof_at/lock', limits={}))                             # limits that say nothing, the same on both sides
refuse('does not name the limits', limits=None, raised=dict(record='proof_at/lock', limits=None))
refuse('does not name the limits', limits=dict(LIM), raised=dict(record='proof_at/lock', limits={}))
refuse('names no task of the program', by=[])
refuse('names no task of the program', by=None)
refuse('the limits differ', limits=dict(LIM, tolerance=0.5))
refuse('the limits differ', raised=dict(record='proof_at/lock', limits=dict(LIM, frames=[1, 2])))
# the words say WHERE the limits differ: a lock of another kind than the one the finding was raised on reads so, by the key
KIND = lambda k: dict(LIM, pin=True, shots=[dict(id='S1', kind=k, frames=[1, 9]), dict(id='S2', kind='burst', frames=[1, 9])])
why = refuse('the limits differ in shots[0].kind: raised with "burst", made again with "reel"', limits=KIND('reel'), raised=dict(record='proof_at/lock', limits=KIND('burst')))
assert 'S2' not in why.split(' (raised with')[0], why
why = refuse('the limits differ in tolerance: raised with 0.02, made again with 0.5', limits=dict(LIM, tolerance=0.5))
why = refuse('the limits differ in pin: raised with true, made again with null', limits=dict(LIM), raised=dict(record='proof_at/lock', limits=dict(LIM, pin=True)))
ok, said = stage.ruled(item, ans(limits=KIND('reel'), raised=dict(record='proof_at/lock', limits=KIND('reel'), phase='lock', generation=3, list='ab' * 32)), ver, after)
assert ok is True and said['raised'] == dict(record='proof_at/lock', limits=KIND('reel'), phase='lock', generation=3, list='ab' * 32), ('`raised` is kept whole', said['raised'])
# where the item states the limits it was raised with (`verify_by.limits`), they are held too; limits that say nothing are not a statement
stated = lambda lim: dict(item, verify_by=dict(item['verify_by'], limits=lim))
refuse('the limits differ from the limits the item states', it=stated(dict(LIM, tolerance=0.5)))
refuse('the limits differ from the limits the item states', it=stated(dict(test='e')))
for lim in (dict(LIM), {}, None):
    ok, said = stage.ruled(stated(lim), ans(), ver, after)
    assert ok is True and said['limits'] == LIM, (lim, said)
# `raised` is what the program finds when the rule is made again: the report that stands NOW under the name of the one that raised the finding.
# An item raised BEFORE its phase was made once more (a redo: the task of that name handed out again, another list, its own limits) is not
# credited on the limits of the later making, though they equal the limits made again. A CONSTRUCTED state: no redo of this tree leaves such an item
AT = time.time() - 600
before = dict(item, raised_by=['proof_lock'], at=AT)
ok, said = stage.ruled(before, ans(), ver, after)                      # the journal holds no task of that name: nothing to hold the item against
assert ok is True, said
lib.write_json(run / 'tasks' / 'proof_lock.json', dict(name='proof_lock', kind='cmd', born=AT - 120))
ok, said = stage.ruled(before, ans(), ver, after)                      # the task that raised it was handed out before the item was raised, and not again
assert ok is True and said['raised']['record'] == 'proof_at/lock', said
lib.write_json(run / 'tasks' / 'proof_lock.json', dict(name='proof_lock', kind='cmd', born=AT + 300))
why = refuse('proof_lock, the task that raised the finding, was handed out again after the finding was raised; the report that stands under its name (proof_at/lock) '
             'is another making, and nothing says with which limits the finding was raised', it=before)
assert why.startswith('of S1fixre1: '), why
refuse('the task that raised the finding, was handed out again', it=before, limits=KIND('reel'), raised=dict(record='proof_at/lock', limits=KIND('reel'), phase='lock', generation=1, list='cd' * 32))
refuse('the task that raised the finding, was handed out again', it=dict(before, shot=None))      # ... and a finding of the data itself alike
refuse('does not name the limits', it=before, raised=None)             # the program finds no list that raised it: no credit either, by the rule above
for it in (dict(item, at=AT), dict(item, raised_by=['proof_lock']), dict(item, raised_by='proof_lock', at=AT), dict(item, raised_by=['another_task'], at=AT)):
    ok, said = stage.ruled(it, ans(), ver, after)                      # an item that does not say who raised it, or when, or names another task: nothing to hold
    assert ok is True, (it, said)
ANSWER, reopen.rechecks, _held = ans(), (lambda it: lambda run, cfg, it, version, locks, until=None: ANSWER), reopen.rechecks
try:                                                                   # ... and the round makes of it what it makes of every report it cannot credit: unverified, not kept
    c = stage.recheck(dict(id=item['id'], item=before), ver, after)
    assert (c['outcome'], c['own']) == ('unverified', 'cured') and 'was handed out again after the finding was raised' in c['refused'] and 'rule' not in c, c
finally:
    reopen.rechecks = _held
(run / 'tasks' / 'proof_lock.json').unlink()
print('ruled: a program\'s `cured` is credited only as the rule that raised the finding, made again on the trial version and its new lock(s) with the limits on both sides; '
      '31 refusals, each beginning with the version the report is of and, where limits differ, saying where; a finding of the data itself only where every lock in use is a lock the report read; '
      'an item raised before its phase was made once more is not credited on the limits of the later making', flush=True)

# recheck(): what the round makes of the program's answer
point = dict(id=item['id'], item=item)
reopen.rechecks, _rechecks = (lambda it: lambda run, cfg, it, version, locks, until=None: ANSWER), reopen.rechecks
try:
    ANSWER = ans()
    c = stage.recheck(point, ver, after)
    assert c['outcome'] == 'cured' and c['rule'] == 'proof' and c['about']['pins'] == {'S1fixre1': 'aa'} and c['by'] == ['proof_again_lock_1'] and 'own' not in c, c
    ANSWER = ans(limits=dict(LIM, tolerance=0.5))
    c = stage.recheck(point, ver, after)
    assert (c['outcome'], c['own']) == ('unverified', 'cured') and 'the limits differ' in c['refused'] and c['reason'].startswith(ONLY + ', of S1fixre1') and 'rule' not in c, c
    ANSWER = ans(about=None, newly_failed=[dict(test='program', why='w')])
    c = stage.recheck(point, ver, after)
    assert (c['outcome'], c['own'], c['newly_failed']) == ('worse', 'cured', ['program']) and ONLY in c['reason'], c
    ANSWER = dict(outcome='still there', reason='not as expected', by=['proof_again_lock_1'], record='x')
    c = stage.recheck(point, ver, after)
    assert c['outcome'] == 'still there' and not {'rule', 'limits', 'raised', 'about', 'own', 'refused'} & set(c), c
    # T14. An answer in no agreed form is `unverified`, whatever else it says: an outcome that is none of the four words (also in a report
    # that is whole otherwise, which `ruled` would credit), no outcome, no dict, nothing. It is never read as a cure, and names no task
    for ANSWER in (ans(outcome='fixed'), ans(outcome='Cured'), ans(outcome=None), dict(outcome='ok'), 'cured', ['cured'], None):
        c = stage.recheck(point, ver, after)
        assert c['outcome'] == 'unverified' and c['by'] == [] and c['record'] is None and c['votes'] == [] and not {'own', 'refused', 'rule', 'limits', 'raised', 'about'} & set(c), \
            ('an answer in no agreed form was read', ANSWER, c)
    assert c['reason'] == 'no answer in the agreed form', c
    ANSWER = ans()
    good = stage.recheck(point, ver, after)
finally:
    reopen.rechecks = _rechecks
print('recheck: a `cured` that cannot be credited is `unverified` for the round (own: cured, refused: the words); with a test newly failed it is `worse`', flush=True)
print('recheck (T14): an answer in no agreed form (another word for the outcome in a report that is whole otherwise, no outcome, no dict, nothing) is `unverified`, never a cure',
      flush=True)

# settle(): the lock that goes on is held to the file the program read, once more, when the round is settled
fid = closure.add(run, 'proof', 'S1', 'e@lock', item['text'], kind='test failed', phase='lock', version='S1fix', reach='data', reach_by='proof', verify_by=item['verify_by'])['id']
assert fid == item['id'], fid
closure.settle(run, fid, 'left', 'proofrun', 'a test of the motion fails; its cure lies in the data', open_reason={'class': 'upstream_not_offered', 'detail': 'd', 'needs': ['data']})
trial = dict(round=1, kept=True, order=[fid], checks={fid: good}, locks=dict(S1=dict(name='S1fixre1', replaces='S1fix', proof='proof-of-S1fixre1')),
             to=dict(version=2, pin={'data/channels.npz': 'x'}), writer='sim_re1', why='kept')
one = lambda: dict({x['id']: x for x in closure.items(run)}[fid], reopen_label=dict(order=True, verify='check', verdict='unlabelled'))
stage.points, stage.places = [dict(id=fid, question='the check that raised it, made again')], {}
stage.current = dict(S1=entry('S1fixre1', 'zz'))     # the lock of that name is another file now
stage.settle([one()], [trial], {fid})
it = {x['id']: x for x in closure.items(run)}[fid]
assert (it['state'], it['by'], it['reopen']['credit'], it['reopen']['decision']) == ('left', 'reopen', 'none', 'kept') and 'closing' not in it and it['open_reason']['class'] == 'unverified', it
assert ONLY + ', of S1fixre1 as it was when the program read it' in it['why'] and 'S1fixre1 is another file now (aa then, zz now)' in it['why'] and 'the cure is not credited' in it['why'], it['why']
assert (it['reopen_credit']['how'], it['reopen_credit']['outcome'], it['after'], it['after_version']) == ('rule', 'unverified', 'unverified', 'S1fixre1'), it['reopen_credit']
left_cure = it['round_cure']
stage.current = dict(S1=entry('S1fixre1', 'aa'))     # the file the program read
stage.settle([one()], [trial], {fid})
it = {x['id']: x for x in closure.items(run)}[fid]
cl = it['closing']
assert (it['state'], it['by'], it['reopen']['credit'], it['after'], it['after_version']) == ('repair', 'reopen', 'rule', 'cured', 'S1fixre1') and it.get('open_reason') is None, it
assert cl['by'] == ['proof_again_lock_1'] and cl['rule'] == 'proof' and cl['limits'] == cl['raised']['limits'] == LIM and cl['raised']['record'] == 'proof_at/lock', cl
assert cl['asked_of'] == dict(version='S1fixre1', proof='proof-of-S1fixre1', frames=None, pin='aa') and cl['answer'] == 'cured', cl
# the round's own answer beside it, with who gave it (the program's task), on the credited item and on the one left before
assert it['round_cure']['by'] == cl['by'] and it['round_cure']['answer'] == 'cured' and it['round_cure']['asked_of'] == dict(version='S1fixre1', proof='proof-of-S1fixre1', frames=None, pin='aa') \
    and not {'rule', 'limits', 'raised'} & set(it['round_cure']) and it['round_cure']['evidence']['record'] == 'reopen/r1/round.json', it['round_cure']
assert left_cure['by'] == ['proof_again_lock_1'] and left_cure['answer'] == 'cured' and left_cure['asked_of']['version'] == 'S1fixre1', left_cure
# no margin is written for a rule's report: no seat was asked, and "1 asked, 1 cured" would name nobody. The key is there and says null, in all three records
assert 'margin' in cl and cl['margin'] is None and it['round_cure']['margin'] is None and 'margin' in left_cure and left_cure['margin'] is None, (cl, left_cure)
assert it['evidence']['record'] == 'reopen/r1/round.json' and it['evidence']['report'] == 'proof_at/again/proof_again_lock_1' and it['evidence']['about']['pins'] == {'S1fixre1': 'aa'}, it['evidence']
assert 'closed on %s: the rule that raised it (proof)' % reopen.REPORT in it['why'] and 'No seat was asked' in it['why'] and it['reopen_credit']['says'] in it['why'], it['why']
assert reopen.REPORT == 'the program\'s own report with the same list and contract' and not [w for w in ('the same test', 'same measurement') if w in it['why']], it['why']
assert seated(run, fid) == ['proof_again_lock_1']   # the closing names a program's task of the run that ended, and counts no seat
print('settle: a rule\'s cure is closed only while the lock that goes on is the file the program read; made again under its name since: left, "%s"' % ONLY, flush=True)

# settle(), a finding of the data itself (no shot): the closing names every lock in use with its file, and the stage holds once more that it does
whole_item = dict(id='proof:-:e@data', source='proof', shot=None, text='the test "e" fails on the data', verify_by=dict(rule='proof', phase='data', test='e'))
wid = closure.add(run, 'proof', None, 'e@data', whole_item['text'], kind='test failed', phase='data', reach='data', reach_by='proof', verify_by=whole_item['verify_by'])['id']
assert wid == whole_item['id'], wid
closure.settle(run, wid, 'left', 'proofrun', 'a test of the data fails; its cure lies in the data', open_reason={'class': 'upstream_not_offered', 'detail': 'd', 'needs': ['data']})
stage.current = dict(S1=entry('S1fix', 'a0'), S2=entry('S2a', 'b0'))
reopen.rechecks, _rechecks = (lambda it: lambda run, cfg, it, version, locks, until=None: ans()), reopen.rechecks
try:
    of_data = stage.recheck(dict(id=wid, item=whole_item), ver, after)
finally:
    reopen.rechecks = _rechecks
assert of_data['outcome'] == 'cured' and of_data['about']['version'] == ['S1fixre1', 'S2are1'] and sorted(of_data['about']['read']['locks']) == ['S1', 'S2'], of_data
both_locks = dict(S1=dict(name='S1fixre1', replaces='S1fix', proof='proof-of-S1fixre1'), S2=dict(name='S2are1', replaces='S2a', proof='proof-of-S2are1'))
trial2 = dict(round=1, kept=True, order=[wid], checks={wid: of_data}, locks=both_locks, to=dict(version=2, pin={'data/channels.npz': 'x'}), writer='sim_re1', why='kept')
two = lambda: dict({x['id']: x for x in closure.items(run)}[wid], reopen_label=dict(order=True, verify='check', verdict='unlabelled'))
stage.points = [dict(id=wid, question='the check that raised it, made again')]
stage.current = dict(S1=entry('S1fixre1', 'aa'), S2=entry('S2are1', 'bb'), S3=entry('S3b', 'c0'))      # a lock in use that the round did not make again
stage.settle([two()], [trial2], {wid})
it = {x['id']: x for x in closure.items(run)}[wid]
assert (it['state'], it['by'], it['reopen']['credit'], it['open_reason']['class']) == ('left', 'reopen', 'none', 'unverified') and 'closing' not in it, it
assert 'S3b goes on too, and the report is not about it' in it['why'] and 'the cure is not credited' in it['why'] and 'another file now' not in it['why'], it['why']
stage.current = dict(S1=entry('S1fixre1', 'aa'), S2=entry('S2are1', 'bb'))      # every lock in use is a lock the report read
stage.settle([two()], [trial2], {wid})
it = {x['id']: x for x in closure.items(run)}[wid]
cl, PINS = it['closing'], {'S1fixre1': 'aa', 'S2are1': 'bb'}
assert (it['state'], it['by'], it['reopen']['credit'], it['after']) == ('repair', 'reopen', 'rule', 'cured') and it.get('open_reason') is None, it
assert cl['asked_of'] == dict(version=['S1fixre1', 'S2are1'], proof=None, frames=None, pins=PINS, pin=lib.fingerprint(PINS)) and cl['margin'] is None and cl['by'] == ['proof_again_lock_1'], cl
assert it['evidence']['about'] == dict(version=['S1fixre1', 'S2are1'], pin=lib.fingerprint(PINS), pins=PINS, read=dict(version=str(ver), locks=dict(S1=out('S1fixre1'), S2=out('S2are1')))), it['evidence']
assert it['round_cure']['asked_of'] == cl['asked_of'] and it['round_cure']['margin'] is None and (it['evidence']['lock'], it['evidence']['replaced']) == ('S1fixre1 S2are1', None), it['round_cure']
assert seated(run, wid) == ['proof_again_lock_1']
if '--show' in sys.argv:                            # the two records as they are written, for whoever reads them in another package
    print(json.dumps(dict(closing=cl, evidence=it['evidence']), indent=1, sort_keys=True).replace(str(run), '<RUN>'), flush=True)
print('settle: a finding of the data itself is closed with the list of every lock in use (%s), the file of each and the fingerprint of that map, no margin; '
      'with a lock in use that the round did not make again: left' % ' '.join(cl['asked_of']['version']), flush=True)

# counted(): one finding that stays open upstream is one fact in the scene's last line
lib.C.RUN = run
stage.cfg = dict(stage.cfg, reopen_report=True)
stage.rows = [dict(id='a', shot='S1', text='t', reach='data', reason='left by a round'), dict(id='b', shot=None, text='u', reach='set', reason='no round reopens the set')]
note = stage.counted(None)                           # no ledger's end in this scene: both are the lack `upstream`, one sentence
d = rj(run / 'film/delivery.json')
assert d['lacks']['upstream']['ids'] == ['a', 'b'] and d['lacks']['upstream']['what'].startswith('2 finding(s)') and sorted(d['lacks']) == ['upstream'], d['lacks']
assert d['upstream'] == note and note['counted'] == dict(closure=[], upstream=['a', 'b']) and note['items'] == stage.rows and note['told_by'] == 'reopen', note
note = stage.counted(dict(left=[dict(id='a', why='w')]))      # the ledger's end names one of them: that one is counted there
d = rj(run / 'film/delivery.json')
assert d['lacks']['upstream']['ids'] == ['b'] and d['lacks']['upstream']['what'].startswith('1 finding(s)') and 'a (' not in d['lacks']['upstream']['why'], d['lacks']
assert note['counted'] == dict(closure=['a'], upstream=['b']) and [x['id'] for x in d['upstream']['items']] == ['a', 'b'] and d['upstream']['what'].startswith('2 finding(s)'), note
note = stage.counted(dict(left=[dict(id='a'), dict(id='b'), dict(id='c')]))      # it names both: no lack of this stage
d = rj(run / 'film/delivery.json')
assert 'upstream' not in d['lacks'] and d['upstream']['counted'] == dict(closure=['a', 'b'], upstream=[]) and len(d['upstream']['items']) == 2, d
stage.rows = []
assert stage.counted(dict(left=[])) is None and 'upstream' not in rj(run / 'film/delivery.json'), 'nothing stays open upstream: the entry goes'
stage.cfg = dict(stage.cfg, reopen_report=False)
stage.rows = [dict(id='a', shot='S1', text='t', reach='data', reason='r')]
assert stage.counted(None) is None and 'upstream' not in rj(run / 'film/delivery.json') and 'upstream' not in rj(run / 'film/delivery.json')['lacks'], 'reopen_report off writes nothing'
print('counted: a finding the ledger\'s end names is counted by its lack alone; the lack `upstream` holds only what that end does not name; the rows stand in the entry beside `lacks`', flush=True)

# ---------------------------------------------------------------- 2. the scenes, one by one
for n in JOBS:
    ended(base / n, *got[n])
FAILED = []                                         # every scene is read, and what does not hold is said of all of them at once


def check(fn):
    try:
        fn()
    except Exception:
        FAILED.append((fn.__name__, traceback.format_exc()))
    return fn


def read(n):
    run = base / n
    return run, st(run, '5-reopen'), ledger(run), journal(run)


def restated(run):
    """The record of the step after the stage (Reopen.again)."""
    return rj(run / 'reopen/restated.json')['result']


def kept(n):
    """The round of a scene is kept whatever becomes of its finding afterwards: version 2 of the data is in use,
    the new locks go to the farm."""
    run, re_, led, t = read(n)
    go = going(run)
    assert [x['kept'] for x in re_['trials']] == [True] and sorted(re_['shots']) == sorted(go) and farm(run) == {sid: v + 're1' for sid, v in go.items()}, (n, re_['trials'][0]['why'])
    assert rj(run / 'data/choice.json')['version'] == 2 and re_['data']['version'] == 2 and re_['cured'] == [], (n, re_['data'], re_['cured'])
    return run, re_, led, t


WORSE = "The film is made of a new lock although seats that are not the round's call it worse than the lock before"


def worse_told(run, re_, fid, how, names):
    """A kept round whose finding seats that are not the round's call WORSE in the new lock: the film is made of the
    new lock all the same, and the delivery says so in ONE sentence of the stage's own: an entry beside the lacks
    (`reopen_worse`) that names both locks, the round, who said worse and the finding; the same sentence stands in the
    scene's log at its end. The finding itself stays left with "the cure is not credited" (uncredited), counted by
    the ledger's end; the entry is no lack of its own and is not counted in the last line. Returns the sentence."""
    rec = rj(run / 'film/delivery.json')
    e = rec.get('reopen_worse') or {}
    new, before = re_['shots']['S1']['name'], going(run)['S1']
    assert e.get('told_by') == 'reopen' and e.get('ledger') == [fid] and [r['id'] for r in e.get('items') or []] == [fid], ('the delivery does not say that the film is made of a lock called worse', sorted(rec), e)
    row = e['items'][0]
    assert {k: row[k] for k in ('shot', 'lock', 'before', 'round', 'how', 'by')} == dict(shot='S1', lock=new, before=before, round=1, how=how, by=names), row
    assert new != before and farm(run)['S1'] == new and row['data_version'] == 2 and row['shown'], ('the two locks: the one the film is made of and the one the round replaced', row, farm(run))
    what = e['what']
    assert what.startswith(WORSE + ': shot S1 goes on as %s, which round 1 kept in place of %s, and %s (shown %s beside it) call' % (new, before, ', '.join(names), row['shown'])), what
    assert 'the finding %s worse there' % fid in what and 'The round stays kept and the cure is not credited' in what and 'no lack of its own' in what, what
    lacks = rec['lacks']
    counted = [r for r in lacks.values() if isinstance(r, dict) and r.get('what')]
    assert 'reopen_worse' not in lacks and fid in json.dumps(lacks['closure']) and 'the cure is not credited' in json.dumps(lacks['closure']), ('the finding stays told by the ledger\'s end, beside the sentence', sorted(lacks))
    assert last_line(run)[0] == len(counted) and WORSE not in last_line(run)[1], ('the entry was counted as a lack', last_line(run), sorted(lacks))
    lines = [x for x in (run / 'sched.log').read_text(errors='replace').splitlines() if what in x]
    assert len(lines) == 1 and '5-reopen' in lines[0], ('the scene\'s log does not say the sentence once, at its end', what)
    return what


def not_worse(run, n):
    """No such entry, and no such sentence, where nobody called the new lock worse."""
    assert 'reopen_worse' not in rj(run / 'film/delivery.json') and WORSE not in (run / 'sched.log').read_text(errors='replace'), (n, 'the delivery says a lock was called worse')
    return ''


# ---- seats
@check
def seats():
    run, re_, led, t = kept('seats')
    not_worse(run, 'seats')
    it = credited(run, ITEM)
    c = it['reopen_credit']
    assert c['shown'] == dict(original=st(run, '4-shots')['shots']['S1']['winner'], trial=re_['shots']['S1']['name']), c['shown']
    # THE NUMBER: the finding has ONE seat, and a cure is credited on two outside seats or more: a further outside seat is asked (added1,
    # a new session, the same question and pictures), both say cured, and the closing names both and says of which model they are
    assert close_tasks(t) == c['by'] == ['reopenclose1_1_0', 'reopenclose1_1_1'] and len(it['round_cure']['by']) == 1 and c['need'] == 2 and c['added'] == ['added1'], \
        ('one outside seat in the item: a second is asked, and the cure is credited on two', close_tasks(t), c.get('added'))
    assert [(v['seat'], v['model']) for v in c['seats']][1] == ('added1', 'codex') and c['seats_said'] == it['closing'].get('seats_said') == '2 seats of one model (codex)', c['seats']
    files = {json.dumps(rj(run / 's' / x / 'attachments.json'), sort_keys=True) for x in c['by']}
    assert len(files) == 1 and 'short' not in c and 'two models' not in it['why'] and 'agree' not in it['why'], ('the two outside seats were not shown the same pictures', c['by'])
    print('seats      %s: the round\'s seats (%s) keep the round and close nothing; it waits, and is closed on the answer of %s (%s), shown %s beside %s'
          % (ITEM, ' '.join(it['round_cure']['by']), ' '.join(c['by']), c['seats_said'], c['shown']['original'], c['shown']['trial']), flush=True)


def waves(n, fid=ITEM):
    """What must hold of a scene whose round was kept on its own seats' `cured` while the seats that are not the
    round's still see the finding on the new lock: [what does not]."""
    bad = []
    try:
        run, re_, led, t = kept(n)
    except AssertionError as e:
        return ['the round does not stay kept: %s' % (e,)]
    it, mine = led[fid], close_tasks(t)
    if not mine:
        bad.append('no seat that is not the round\'s was asked about %s' % re_['shots']['S1']['name'])
    if (it['state'], it.get('by')) != ('left', 'reopen') or it.get('closing'):
        bad.append('%s is %s by %s%s: closed on the answer of the round\'s own seats' % (fid, it['state'], it.get('by'), ', with a closing' if it.get('closing') else ''))
    if (it.get('reopen') or {}).get('credit') != 'none':
        bad.append('the item says credit %s' % (it.get('reopen') or {}).get('credit'))
    if fid not in json.dumps((rj(run / 'film/delivery.json') or {}).get('lacks', {})) or last_line(run)[0] < 1:
        bad.append('the delivery record and the last line do not say that %s stays open' % fid)
    return bad


@check
def waved():
    lost = waves('waved')
    assert not lost, lost
    run, re_, led, t = kept('waved')
    it = uncredited(run, ITEM, 'still there', 'still')
    not_worse(run, 'waved')                         # (still there is not worse: the finding is told by the ledger's end alone)
    c, cure = it['reopen_credit'], it['round_cure']
    mine = close_tasks(t)
    assert c['by'] == mine and not set(mine) & set(cure['by']) and [v['answer'] for v in c['seats']] == ['still there', 'still there'] and c['question_says_a_cure_was_tried'] is False, c
    assert max(t[x]['born'] for x in cure['by']) <= min(t[x]['born'] for x in mine) and all(x.startswith('reopencheck1_') for x in cure['by']), (cure['by'], mine)
    text = (run / 's' / mine[0] / 'PROMPT.md').read_text()
    assert c['question'] in text and c['shown']['original'] in text and c['shown']['trial'] in text and 'to cure' not in text and 'was changed' not in text, text[-600:]
    assert [h for h in it['history'] if h.get('state') == 'open' and 'waits for one' in str(h.get('why'))] and 'answered of %s: still there' % c['version'] in it['why'], it['why']
    assert rj(run / 'reopen/restated.json')['result']['credit'][ITEM] == c and (run / 'stage' / '6-farm.json').is_file(), 'the record of the step holds the answer; the scene went on'
    print('waved      the round\'s seats (%s) say cured and the round is kept; %s, asked of %s beside %s without a word about a cure, say still there: %s is LEFT (%s); '
          'the last line counts %d thing(s)' % (' '.join(cure['by']), ' '.join(mine), c['shown']['trial'], c['shown']['original'], ITEM, ' '.join(it['why'].split())[:200], last_line(run)[0]), flush=True)


@check
def waveworse_waveblind():
    for n, out, cls in (('waveworse', 'worse', 'worse'), ('waveblind', 'unverified', 'unverified')):
        run, re_, led, t = kept(n)
        it = uncredited(run, ITEM, out, cls)
        assert it['after'] == ('still' if out == 'worse' else 'unverified') and close_tasks(t) == it['reopen_credit']['by'], it
        said = worse_told(run, re_, ITEM, 'seats', close_tasks(t)) if out == 'worse' else not_worse(run, n)
        print('%-10s the outside seats answer "%s": left, class %s%s' % (n, out, cls, '; the delivery and the scene\'s log say: ' + said[:330] if said else ''), flush=True)


@check
def seats2_waveone():
    run, re_, led, t = kept('seats2')
    it = credited(run, SEAT)
    assert len(it['closing']['by']) == 2 == len(it['round_cure']['by']) and it['closing']['margin']['for'] == 2, (it['closing'], it['round_cure']['by'])
    run, re_, led, t = kept('waveone')
    it = uncredited(run, SEAT, 'still there', 'still')
    assert [v['answer'] for v in it['reopen_credit']['seats']] == ['still there', 'cured'] and len(close_tasks(t)) == 2, it['reopen_credit']['seats']
    print('seats2     a finding of two seats: both outside sessions see it cured: closed. waveone: one of the two says still there: left (every seat must see the cure)', flush=True)


@check
def oneblind():
    # one outside seat says cured and one cannot tell: fewer valid cured answers than the number. Left and told, the round kept
    run, re_, led, t = kept('oneblind')
    it = uncredited(run, ITEM, 'unverified', 'unverified')
    c = it['reopen_credit']
    assert close_tasks(t) == c['by'] == ['reopenclose1_1_0', 'reopenclose1_1_1'] and [v['answer'] for v in c['seats']] == ['unverified', 'cured'] and c['need'] == 2, c
    assert not [h for h in it['history'] if h.get('by') == 'reopen' and h.get('state') in ('note', 'repair')], 'one cured closed it on the way'
    print('oneblind   one outside seat cannot tell and the further one says cured: nothing is credited on one cured; the round stays kept, %s is left (%s)'
          % (ITEM, it['open_reason']['class']), flush=True)


@check
def vone_vonestill():
    # the item carries a whole `cured` about the new lock by ONE seat that is not the round's: fewer names than the number. NOT ENOUGH, and NOT
    # COUNTED: the stage asks its own outside seats, the full number, and credits the cure only on those; the record stays beside for the reader
    # (`reopen_credit.short`, `evidence.short`). A closing names either the record's seats, all of them, or the stage's sessions: never a mix
    run, re_, led, t = kept('vone')
    it = led[ITEM]
    new = re_['shots']['S1']['name']
    name = 'verify_S1_%s_1' % new
    assert [v['name'] for v in it['verify']['votes']] == [name] and (it['verify']['outcome'], it['verify']['version']) == ('cured', new), it['verify']
    c = it.get('reopen_credit') or {}
    # read first: no name of the record in the closing, in the answer rows or in the credit
    assert it['state'] == 'repair' and name not in it['closing']['by'] and not [v for v in it['evidence']['votes'] if v['session'] == name] and name not in c['by'], \
        ('the names of a record of fewer seats were counted in the credit', it.get('closing'), c.get('by'))
    it = credited(run, ITEM)                        # (credit `seats`: on the stage's own outside sessions; the ledger's standard, where the tree has it: closed on evidence)
    c, cl, ev, mine = it['reopen_credit'], it['closing'], it['evidence'], close_tasks(t)
    assert cl['by'] == c['by'] == mine == ['reopenclose1_1_0', 'reopenclose1_1_1'] and c['added'] == ['added1'] and c['need'] == 2, ('the stage asks its own two outside seats', mine, c)
    assert 'short' in c and 'short' in ev, ('the record of fewer outside seats is not kept beside the credit for the reader (reopen_credit.short, evidence.short)', sorted(c), sorted(ev))
    short = c['short']
    assert (short['record'], short['by'], short['votes'], short['need']) == ('verify', [name], [dict(session=name, answer='cured')], 2) and ev['short'] == short, \
        ('the record is not named beside the credit', c.get('short'))
    assert c['seats_said'] == cl.get('seats_said') == '2 seats of one model (codex)' and cl['margin'] == {'asked': 2, 'for': 2, 'against': 0, 'flip': 1} and 'counted' not in c, (c['seats_said'], cl['margin'])
    # ... and ONE of the stage's own outside seats says still there: nothing is credited, and the words say whose answer held it
    run, re_, led, t = kept('vonestill')
    it = uncredited(run, ITEM, 'still there', 'still')
    c = it['reopen_credit']
    assert close_tasks(t) == c['by'] == ['reopenclose1_1_0', 'reopenclose1_1_1'] and 'short' in c and c['short']['by'] == ['verify_S1_%s_1' % it['after_version']], c
    assert [v['answer'] for v in c['seats']] == ['still there', 'cured'] and c['saw'] == ['reopenclose1_1_0'] and 'reopenclose1_1_0 saw it there' in it['why'], (c['seats'], it['why'])
    print('vone       it carries "cured" about %s by ONE outside seat (%s): not enough, not counted; the stage asks its own two outside seats (%s), both say cured: credited on '
          'those two, the record named beside. vonestill: one of them says still there (%s): nothing is credited' % (new, name, ' '.join(mine), c['saw'][0]), flush=True)


@check
def noclock():
    run, re_, led, t = kept('noclock')
    it = uncredited(run, ITEM, 'unverified', 'bounds')
    c = it['reopen_credit']
    # (two outside seats are to be asked. The stand-in of the first sleeps where it is started until the clock is over, so the second is never
    # started (checks/owner_stage.py ask: no seat is started after the clock). The record names both all the same, each with no answer, as the
    # base's rows of votes do: `by` says to whom the question was addressed, `seats` what each answered)
    assert c['clock'] is True and close_tasks(t) == ['reopenclose1_1_0'] and c['by'] == ['reopenclose1_1_0', 'reopenclose1_1_1'] \
        and [v['session'] for v in c['seats']] == c['by'] and all(v['answer'] is None for v in c['seats']), (close_tasks(t), c)
    assert 'no answer about %s came from seats that are not the round\'s' % c['version'] in it['why'] and 'the clock of the reopen stage ended before a seat answered' in it['why'], it['why']
    print('noclock    the outside seats do not answer before the clock of the stage ends: the round stays kept, %s is left (bounds): %s' % (ITEM, ' '.join(it['why'].split())[:230]), flush=True)


@check
def watchwaved():
    run, re_, led, t = kept('watchwaved')
    assert re_['ordered'] == [TWO] and re_['pending'] == sorted([ITEM, TWO]) and re_['seen_cured'] == [ITEM], (re_['ordered'], re_['pending'])
    it, two = uncredited(run, ITEM, 'still there', 'still'), uncredited(run, TWO, 'still there', 'still')
    assert it['reopen']['watch'] is True and 'kept for another finding' in it['why'] and all(x.startswith('reopenwatch1_') for x in it['round_cure']['by']), (it['reopen'], it['why'])
    assert 'watch' not in two['reopen'] and it['was']['state'] == 'open' and len(close_tasks(t)) == 4, (two['reopen'], close_tasks(t))      # (two findings, two outside seats each)
    print('watchwaved %s was not in %s; a round for %s replaced that lock, its own seats see it cured on the new one and the outside seats do not: both are left'
          % (ITEM, going(run)['S1'], TWO), flush=True)


# ---- no note stays untold
@check
def qcnote():
    run, re_, led, t = kept('qcnote')
    new, rec = re_['shots']['S1']['name'], rj(run / 'film/delivery.json')
    told = json.dumps(rec['lacks'].get('closure') or {})
    # THE DELIVERY NAMES THEM, asserted first: a note of a shot that a kept round locked again, which nobody asked of the version that goes on
    for fid in (QCNOTE, PLAIN):
        assert fid in told, (fid, 'a note that nobody asked of %s, the version that goes on, is not named by the delivery' % new, sorted(rec['lacks']), (led[fid]['state'], led[fid]['by']),
                             ' '.join(str(led[fid].get('why')).split())[:300])
    counted = [r for r in rec['lacks'].values() if isinstance(r, dict) and r.get('what')]
    assert last_line(run)[0] == len(counted) >= 1 and 'closure' in rec['lacks'], ('the scene\'s last line does not count it', last_line(run), sorted(rec['lacks']))
    assert 'reopen_restated' not in rec, ('a note that is left is the ledger\'s to name: no entry of the stage beside it', rec.get('reopen_restated'))
    for fid, by, words in ((QCNOTE, 'qcsort', 'it closes nothing'), (PLAIN, 'ck_S1', 'Nothing has asked it of %s since' % new)):
        it = led[fid]
        assert (it['state'], it['by']) == ('left', 'reopen') and it['open_reason'] == {'class': 'unverified', 'detail': it['why'], 'needs': []}, (fid, it['state'], it['by'], it.get('open_reason'))
        assert 'was' in it, (fid, 'the note left at the end does not keep what it was before (`was`)', sorted(it))
        assert it['was']['state'] == 'note' and str(it['was']['by']).startswith(by) and words in it['why'] and new in it['why'], (fid, it.get('was'), it['why'])
        assert it['restated']['version'] == new and it['restated']['verified'] is False and (it['after'], it['after_version']) == ('unverified', new), (fid, it['restated'])
        assert 'closing' not in it and 'reopen' not in it and 'reopen_credit' not in it, (fid, 'the stage closed or credited it', sorted(it))
        standard(run, fid, never=CLOSINGS)
    it = led[QCNOTE]
    assert it['restated']['farm'] == dict(check='stage/6b-qc.json', reports=['qc_scene'], faults=[], credits=False) and 'finds no fault of this kind in the shot (qc_scene)' in it['why'], it['restated']
    assert 'farm' not in led[PLAIN]['restated'] and 'was not made on it again' in led[PLAIN]['why'], led[PLAIN]['why']
    credited(run, ITEM)                               # (the round's own finding: credited on two outside seats, as in `seats`)
    assert ITEM not in told, 'the finding that was credited is told as a lack'
    print('qcnote     beside %s (credited) the shot has %s (a note by qcsort of the preview\'s check; the farm\'s check, constructed as read whole, finds nothing and closes nothing) '
          'and %s (a note by %s): nobody asked them of %s; at the scene\'s end both are left by reopen (unverified), the delivery names them, the last line counts %d'
          % (ITEM, QCNOTE, PLAIN, led[PLAIN]['was']['by'], new, last_line(run)[0]), flush=True)


# ---- the answer of the ledger's other package
@check
def vcured():
    run, re_, led, t = kept('vcured')
    it = credited(run, ITEM, how='verify')
    assert it['closing']['by'] == ['verify_S1_%s_1' % it['after_version'], 'verify_S1_%s_2' % it['after_version']] and restated(run)['checks'] == 'checks_of', it['closing']
    print('vcured     %s carries the answer "cured" about %s by seats that are not the round\'s (%s): closed on that record, nobody asked again' % (ITEM, it['after_version'], ' '.join(it['closing']['by'])),
          flush=True)


@check
def vstill_vworse_vblind():
    for n, out, cls in (('vstill', 'still there', 'still'), ('vworse', 'worse', 'worse'), ('vblind', 'unverified', 'unverified')):
        run, re_, led, t = kept(n)
        it = uncredited(run, ITEM, out, cls, how='verify')
        c = it['reopen_credit']
        assert close_tasks(t) == [] and c['record'] == 'verify' and c['by'] == [v['name'] for v in it['verify']['votes']] and it['verify']['outcome'] == out, c
        assert 'answered of %s: %s' % (c['version'], out) in it['why'], it['why']
        said = worse_told(run, re_, ITEM, 'verify', c['by']) if out == 'worse' else not_worse(run, n)
        print('%-10s it carries "%s" about %s: left with that outcome (class %s), nobody asked again%s' % (n, out, c['version'], cls, '; the delivery and the scene\'s log say: ' + said[:330] if said else ''),
              flush=True)


def two_answers(n):
    """A finding that waited, whose record of `verify` says still there under the new lock's name about another saved
    file, and whose outside seats, asked of the new lock, answer cured: left, class still, with both answers."""
    run, re_, led, t = kept(n)
    it = uncredited(run, ITEM, 'cured', 'still')
    c, new = it['reopen_credit'], it['after_version']
    two, file = c['beside'], rj(run / 's' / ('lock_' + new) / 'work/out/check/check.json')['blend_sha256']
    assert it['verify']['version'] == new and it['verify']['outcome'] == 'still there' and it['verify']['pin'] != file == c['pin'], (it['verify'], c.get('pin'))
    assert close_tasks(t) == c['by'] and c['by'] and all(v['answer'] == 'cured' for v in c['seats']) and it['reopen']['credit'] == 'none', c
    assert two == dict(record='verify', version=new, outcome='still there', says=['still there'], votes=[dict(session=v['name'], answer='still there') for v in it['verify']['votes']],
                       pin=it['verify']['pin'], why='the record of verify under this version name is about another file'), two
    assert 'is about another file' in it['why'] and 'the seats\' answer stands beside it and closes nothing' in it['why'] and it['after'] == 'still' and all(x in it['why'] for x in c['by']), it['why']
    assert not [h for h in it['history'] if h.get('by') == 'reopen' and h.get('state') in ('note', 'repair')], 'it was closed on the way'
    return run, it, t


@check
def vpin():
    run, it, t = two_answers('vpin')
    print('vpin       it carries "still there" under the name %s about another saved file; the stage asks, its seats answer cured (%s): two answers under one version name, '
          'left (still): %s' % (it['after_version'], ' '.join(close_tasks(t)), ' '.join(it['why'].split())[:330]), flush=True)
    try:
        two_answers('vpinplant')
    except AssertionError as e:
        lost = ' '.join(str(e).split())[:200]
    else:
        raise AssertionError('a stage that does not look for the other answer was not seen: what vpin asserts holds on it')
    run, re_, led, t = kept('vpinplant')
    it = led[ITEM]
    was = [it] + [h for h in it['history'] if h.get('by') == 'reopen']
    assert close_tasks(t) and any(h.get('state') == 'repair' and h.get('by') == 'reopen' for h in was) and it['verify']['outcome'] == 'still there', ('the plant did not close it', it['state'], it.get('by'))
    assert 'beside' not in (rj(run / 'reopen/restated.json')['result'].get('credit') or {}).get(ITEM, {}), 'the plant named the other answer'
    print('vpinplant  with the stage not looking for the other answer, the seats\' cured closes %s (repair by reopen) while it carries "still there" under that version name: '
          'what vpin asserts fails on it (%s)' % (ITEM, lost), flush=True)


@check
def vother_vround():
    run, re_, led, t = kept('vother')
    it = credited(run, ITEM)
    assert it['verify']['version'] == going(run)['S1'] != it['after_version'] and it['verify']['outcome'] == 'cured' and close_tasks(t) == it['closing']['by'], it['verify']
    print('vother     a record "cured" about %s, the lock the round replaced, is no answer about %s: the stage asks (%s)' % (it['verify']['version'], it['after_version'], ' '.join(close_tasks(t))),
          flush=True)
    run, re_, led, t = kept('vround')
    it = credited(run, ITEM)
    assert [v['name'] for v in it['verify']['votes']] == it['round_cure']['by'] and it['verify']['version'] == it['after_version'] and close_tasks(t) == it['closing']['by'], it['verify']
    print('vround     a record "cured" about %s that names the round\'s own seats is no outside answer: the stage asks (%s)' % (it['after_version'], ' '.join(close_tasks(t))), flush=True)
    run, re_, led, t = kept('vnameless')             # under credit `verify`, `closing.by` is EXACTLY the names of the record's votes: a vote without a name gives no such closing
    it = credited(run, ITEM)
    votes = it['verify']['votes']
    assert len(votes) == 2 and [v.get('name') for v in votes].count(None) == 1 and it['verify']['outcome'] == 'cured' and it['verify']['version'] == it['after_version'], votes
    assert close_tasks(t) == it['closing']['by'] and it['reopen']['credit'] == 'seats', (close_tasks(t), it['reopen'])
    print('vnameless  a record "cured" about %s with a vote that carries no name is not read as a credit: the stage asks (%s)' % (it['after_version'], ' '.join(close_tasks(t))), flush=True)


@check
def stands():
    run, re_, led, t = kept('stands')
    it = led[ITEM]
    c = it['reopen_credit']
    assert (it['state'], it['by']) == ('left', 'verify') and 'still there on' in it['why'] and 'closing' not in it and close_tasks(t) == [] and ITEM in re_['pending'], it
    assert it['reopen']['credit'] == 'none' and (c['how'], c['state'], c['by']) == ('stands', 'left', 'verify') and 'not written over' in c['why'] and it['round_cure']['answer'] == 'cured', (it['reopen'], c)
    assert restated(run)['credit'][ITEM] == c and ITEM in json.dumps(rj(run / 'film/delivery.json')['lacks']['closure']) and last_line(run)[0] >= 1, restated(run).get('credit')
    print('stands     the ledger\'s other package left %s itself (by verify) before the stage read it: not written over, nobody asked; open in the delivery' % ITEM, flush=True)


# ---- a finding a rule raised
@check
def rule():
    run, re_, led, t = read('rule')
    it, tr = led[RULE], re_['trials'][0]
    c, cl, new = tr['checks'][RULE], it['closing'], re_['shots']['S1']['name']
    pin = rj(run / 's' / ('lock_' + new) / 'work/out/check/check.json')['blend_sha256']
    assert tr['kept'] is True and re_['cured'] == [RULE] and re_['pending'] == [] and close_tasks(t) == [] and not [x for x in t if x.startswith(('reopencheck', 'reopenseen'))], (tr['why'], re_['pending'])
    assert farm(run) == {sid: v + 're1' for sid, v in going(run).items()} and rj(run / 'data/choice.json')['version'] == 2, farm(run)
    assert (it['state'], it['by'], it['after'], it['after_version']) == ('repair', 'reopen', 'cured', new) and it['reopen']['credit'] == 'rule', it
    assert it['round_cure']['by'] == c['by'] and it['round_cure']['answer'] == 'cured' and it['round_cure']['asked_of']['version'] == new, it['round_cure']
    assert 'margin' in cl and cl['margin'] is None and it['round_cure']['margin'] is None and cl['by'], ('a rule\'s report carries no margin, and names its task', cl)
    standard(run, RULE, want=('closed_rule',))
    assert cl['by'] == c['by'] == ['proof_data_trial1'] and cl['rule'] == c['rule'] == 'proof' and cl['limits'] == cl['raised']['limits'] == LIMITS, cl
    assert cl['raised']['record'] == 'proof_at/data/proof.json' and cl['asked_of']['version'] == new and cl['asked_of']['pin'] == pin and 'pins' not in cl['asked_of'] and cl['answer'] == 'cured', cl
    assert c['about']['pins'] == {new: pin} and c['about']['read']['locks'] == dict(S1=re_['final']['S1']['dir']) and Path(c['about']['read']['version']).is_dir(), c['about']
    ev, rc = it['evidence'], it['reopen_credit']
    assert (ev['record'], ev['report'], ev['rule'], ev['lock'], ev['data_version']) == ('reopen/r1/round.json', c['record'], 'proof', new, 2) and ev['about'] == c['about'], ev
    assert (rc['how'], rc['outcome'], rc['version'], rc['by'], rc['rule'], rc['record'], rc['report']) == ('rule', 'cured', new, cl['by'], 'proof', 'reopen/r1/round.json', c['record']), rc
    assert rc['limits'] == rc['raised']['limits'] == LIMITS and 'No seat was asked' in rc['says'] and rc['says'] in it['why'] and 'closed on %s: the rule that raised it (proof)' % reopen.REPORT in it['why'], it['why']
    d = rj(run / 'film/delivery.json')
    assert d['reopen_rule']['items'] == [dict(id=RULE, shot='S1', rule='proof', by=cl['by'], version=new, record='reopen/r1/round.json', report=c['record'])], d['reopen_rule']
    assert d['reopen_rule']['told_by'] == 'reopen' and 'no lack' in d['reopen_rule']['what'] and RULE not in json.dumps(d.get('lacks', {})), d['reopen_rule']['what']
    assert restated(run)['credit'][RULE] == rc, 'the record of the step after the stage names the credit'
    print('rule       %s, raised by the rule %s: made again by %s on the trial version and %s (file %s), with the limits it was raised with (%s): the round is kept, the finding '
          'closed on that report; no seat asked; the delivery record says so beside `lacks`' % (RULE, cl['rule'], ' '.join(cl['by']), new, pin[:12], cl['raised']['record']), flush=True)


def refused(n, fid, words):
    """What must hold of a scene in which the program that makes a rule again says `cured` and its report cannot
    be credited: [what does not]."""
    run, re_, led, t = read(n)
    it, bad = led[fid], []
    tr = re_['trials'][0] if re_['trials'] else {}
    c = (tr.get('checks') or {}).get(fid) or {}
    if tr.get('order') != [fid]:
        bad.append('no round was ordered for %s: %s' % (fid, re_.get('not_ordered')))
    if tr.get('kept') is not False or re_['shots'] != {} or farm(run) != going(run):
        bad.append('the round was kept on a report that credits nothing (%s)' % tr.get('why'))
    if (c.get('outcome'), c.get('own')) != ('unverified', 'cured') or words not in str(c.get('refused')) or ONLY not in str(c.get('reason')):
        bad.append('the record of the round does not say that the program said cured and why that is not credited: %s' % json.dumps(c)[:300])
    if (it['state'], it.get('by')) != ('left', 'reopen') or it.get('closing') or (it.get('open_reason') or {}).get('class') != 'unverified':
        bad.append('%s is %s by %s: closed without a report of the rule that raised it about the version that goes on' % (fid, it['state'], it.get('by')))
    if (it.get('reopen') or {}).get('credit') or (it.get('reopen') or {}).get('decision') != 'reverted':
        bad.append('the item says credit %s, decision %s' % ((it.get('reopen') or {}).get('credit'), (it.get('reopen') or {}).get('decision')))
    if ONLY not in str(it.get('why')) or words not in str(it.get('why')):
        bad.append('the item does not say "%s ... %s": %s' % (ONLY, words, it.get('why')))
    d = rj(run / 'film/delivery.json') or {}
    if fid not in json.dumps((d.get('lacks') or {}).get('closure')) or 'reopen_rule' in d or last_line(run)[0] < 1:
        bad.append('the delivery record does not name %s as open, or says it was closed on a rule' % fid)
    try:
        untouched(run)
    except AssertionError as e:
        bad.append('locked data changed: %s' % (e,))
    return bad


ROWS = dict(ruleother=(RULE, 'the trial version'), rulelimits=(RULE, 'the limits differ'), rulebare=(RULE, 'its answer does not name'), seatprogram=(SEAT, 'no rule raised this finding'))


@check
def not_credited():
    for n, (fid, words) in ROWS.items():
        lost = refused(n, fid, words)
        assert not lost, (n, lost)
        run, re_, led, t = read(n)
        c = re_['trials'][0]['checks'][fid]
        assert c['by'] == ['proof_data_trial1'] and close_tasks(t) == [], (n, c['by'], close_tasks(t))
        if n == 'ruleother':
            assert 'lock_%s (data chosen), not of %sre1' % (going(run)['S1'], going(run)['S1']) in c['refused'], c['refused']
        print('%-11s the program says cured, %s: not credited; the round is not kept, the data untouched, %s left: %s' % (n, c['refused'][:150], fid, ' '.join(led[fid]['why'].split())[:160]), flush=True)


# ---- the plants
@check
def plants():
    for n, row in (('plantabout', 'ruleother'), ('plantlimits', 'rulelimits'), ('plantseat', 'seatprogram')):
        fid, words = ROWS[row]
        lost = refused(n, fid, words)
        run, re_, led, t = read(n)
        it = led[fid]
        assert (it['state'], it['by'], it['reopen']['credit']) == ('repair', 'reopen', 'rule') and re_['trials'][0]['kept'] is True, (n, 'the plant did not take', it['state'], it.get('reopen'))
        assert len(lost) >= 4 and any('the round was kept' in x for x in lost) and any('closed without a report' in x for x in lost) and any('credit rule' in x for x in lost), (n, lost)
        print('%-11s with the stage not holding it, the round is kept and %s closed with credit `rule`: %d of the assertions of %s fail on it' % (n, fid, len(lost), row), flush=True)
    lost = waves('plantcredit')
    run, re_, led, t = read('plantcredit')
    it = led[ITEM]
    assert (it['state'], it['by']) == ('repair', 'reopen') and it['closing']['by'] == it['round_cure']['by'] and close_tasks(t) == [], ('the plant did not take', it['state'], it.get('closing'))
    assert len(lost) >= 3 and any('no seat that is not the round\'s was asked' in x for x in lost) and any('closed on the answer of the round\'s own seats' in x for x in lost), lost
    print('plantcredit with the stage closing on the round\'s own answer, %s is closed by %s and nobody else is asked: %d of the assertions of waved fail on it'
          % (ITEM, ' '.join(it['closing']['by']), len(lost)), flush=True)


for n, text in FAILED:
    print('FAILED %s\n%s' % (n, text), flush=True)
assert not FAILED, 'what does not hold: %s' % ', '.join(n for n, _ in FAILED)
print('reopen_credit ok')
