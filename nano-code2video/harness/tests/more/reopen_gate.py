# Copyright (c) 2026 NVIDIA CORPORATION & AFFILIATES. All rights reserved.
# SPDX-License-Identifier: Apache-2.0

"""The gate before the farm of a scene whose data was reopened (lanework/reopen.py: standing, Reopen.gate,
Reopen.authors), against the dependency record (common/deps.py of another package; config `deps`).

1. On a stand-in of that module, in this process (no scene): the shots that go on are followed back (the call
   names them: before the farm there is no master, and a call without roots would follow nothing); a shot the
   record does not know is no answer and does not pass; a result on a replaced version below a reopened shot is
   refused, by standing() and by the gate itself, which stops the scene; rows that are no failure (carried,
   unverified, assumed, unrecorded) are listed and pass; the decisions of the round are recorded before the check
   is made. An author who wrote with the earlier version in view is kept on one of two grounds, never as checked:
   on its own statement (asked again in the round: the gate hands the answers to deps.settle) or unverified (no
   answer: the verdict is `findings`, never `holds`, and the gate writes one finding per author into the ledger,
   with the record's own sentence). Without the module, with an older one, or with config `deps` off, the answer
   is NOT CHECKED, never passed, the scheduler's own check of what every lock was given still holds and still
   refuses, and the film's delivery record says it. The delivery record lists every statement, as a statement.
   The gate hands the record EVERY shot that goes on, also one the round did not lock again (the film check is a
   function of its roots). And the record is told at the moment a round is kept (reopen.recorded ->
   deps.after_change), in the round's own words; without the module, its key or that call: nothing.
2. Where the tree has the module itself (a tree in which both packages are): eight scenes with `deps` and
   `reopen_rounds` on, to their end, side by side.
     both      every author the record names is asked before the locks are made again (the authors of the shots'
               modules and the authors of other work that goes on: the set's) and says "nothing depends": kept,
               the gate holds with verdict `holds`, nobody the record itself would ask (deps.to_ask, now that the
               version is in use) was left unasked, the statements are in the delivery record. An author from whose
               work the delivered module of a shot descends (the candidate a fix was made from) is asked too,
               in the form of its kind: about that module as it goes on. The kind is the record's (the lock
               reaches its result through authors' results alone), and the scene checks it against what the
               sessions handed in. Then the data of the finished run is given one more version in the record
               and nothing is made again: the same call must refuse and name the locks
     origin    such an author says that the module of S1 DEPENDS on what changed, and the author of S1 in the
               round does not write the module again: not kept, the earlier data stays; the finding is left
               with the reason of a shot's module (never "needs a round of the set")
     rewrote   closure "act"; the same answer, and the author of S1 in the round CHANGES the module: the lock is
               made from the changed module, the close look compares it, kept. What was said of the module
               before is answered by the one written in the round: the sessions it descends from are kept on
               that (answers `changed`, `rewritten`), the gate holds, no finding says that their work "goes on
               as it was written"
     quiet     no author answers: kept; the verdict is `findings`; one finding per author in the ledger and in
               the delivery record; the farm runs
     needsset  an author of other work says that it depends on what changed: this version cannot make that work
               again inside a round: not kept, the earlier data stays, the finding of the order is left and
               says that it needs a round of the set
     bothways  an author whose work lies behind the lock of S1 twice (a helper module of the shot holds its bytes,
               and the set does) is of the kind "work": it says DEPENDS, and the consequence is the set's (not
               kept, needs a round of the set), never the one of a shot's module
     unexplained  a planted fault of the record: it names authors below the shots and no longer says what their
               work is to the film. The round does not guess a kind: nobody is asked, the round is refused with a
               sentence that names them, the earlier data stays
     kept      the scene is stopped right after the stage kept its round, before the stage's own record is
               written (the stage end at which the dependency record is made again has not come): the record on
               disk (RUN/deps/log.jsonl) already knows every lock the round made again, because the stage told it
               when the round was kept (deps.after_change)
     keptplant a planted fault: the stage does not tell the record. The same stop: the record on disk knows none
               of the new locks. What `kept` asserts must FAIL on it
     lostfix   the fix of S2 is not kept (the elected candidate goes on): the author of that fix is the author of
               a result that does not go on. It is not asked, it is no finding, it is no reason not to keep the
               round: kept, the gate holds. (Its twin is in `rewrote`: there the version of S1 that goes on was
               made from a fix that does not go on itself; that fix's author is asked, about the module as it
               goes on.) In every scene the authors of the candidates that were not elected are not asked either."""
import json
import signal
import sys
import tempfile
import types
from pathlib import Path

from _revise import tree, root, rj
from _reopen import ITEM, scene, scenes, ended, st, going, farm, ledger, journal, untouched, carried_places, last_line
from _reopen import who_goes_on as asked_who_goes_on

import c2vtree  # noqa: E402,F401
import lib      # noqa: E402
import reopen   # noqa: E402

real = (tree / 'common' / 'deps.py').exists()
S = dict(known={'shot:S1', 'shot:S2'}, rows=[], calls=[])
fake = types.ModuleType('deps')
fake.on = lambda cfg: bool((cfg or {}).get('deps'))
fake.graph = lambda run: types.SimpleNamespace(current=lambda rid: dict(id=rid) if rid in S['known'] else None)
fake.ok = lambda rows, strict=False: not any(r['state'] in ('superseded', 'mixed') for r in rows)
fake.findings = lambda rows: [dict(result=r['result'], on=r['on'], by=r.get('by'), given=bool(r.get('given')), shown=list(r.get('shown') or []), check=r.get('check'),
                                   says='%s was shown the version that has been replaced and was kept without asking' % r['result']) for r in rows if r['state'] == 'unverified']
fake.verdict = lambda rows: 'stale' if not fake.ok(rows) else 'findings' if fake.findings(rows) else 'holds'
fake.to_ask = lambda g, roots=None: [dict(result=r['result'], on=r['on'], state=r['state']) for r in S['rows'] if r.get('class') == 'authored' and r['state'] in ('superseded', 'unverified')]


def _film_stale(g, roots=None):
    S['calls'].append(('film_stale', roots))
    return list(S['rows'])


def _keep(rid, by, why, checked_by, statement, check=None):
    """As the module: the row of a kept author is listed, as carried on its statement or as unverified."""
    S['rows'] = [dict(r, state='carried' if statement else 'unverified', ground='statement' if statement else 'unverified', by=by, why=why, checked_by=list(checked_by),
                      **(dict(statement=dict(statement)) if statement else {}), **(dict(check=check) if check else {})) if r['result'] == rid else r for r in S['rows']]


def _settle(run, roots, by, cfg=None, read=None, statements=None):
    S['calls'].append(('settle', list(roots), by, sorted(statements or {})))
    new = []
    for r in list(S['rows']):                        # an author none of whose programs reads the data: on its statement, else unverified
        if r['state'] == 'superseded' and r.get('class') == 'authored' and r.get('program') is not False:
            _keep(r['result'], by, 'settled', ['lock:S1fixre1'], (statements or {}).get(r['result']), check=dict(result='lock:S1fixre1', record='check.json'))
            new.append(dict(id=r['result']))
    for r in S['rows']:
        if r['state'] == 'superseded' and r.get('class') == 'authored':
            r['open'] = 'its own programs read the data and the author was not asked again'
    return dict(carried=new, left=[r for r in S['rows'] if r['state'] in ('superseded', 'mixed')], listed=[r for r in S['rows'] if r['state'] not in ('superseded', 'mixed')],
                findings=fake.findings(S['rows']))


def _carry(run, rid, by, why, checked_by=(), g=None, cfg=None, about=None, shown=(), check=None, ground=None, statement=None):
    assert ground in ('statement', 'unverified') and (ground == 'statement') == bool(statement), (ground, statement)
    S['calls'].append(('carry', rid, by, list(checked_by), ground) + ((sorted(x for r in shown for x in r['shown']),) if shown else ()))
    if not [r for r in S['rows'] if r['result'] == rid and r['state'] == 'superseded']:
        return None
    _keep(rid, by, why, checked_by, statement)
    return dict(id=rid)


fake.film_stale, fake.settle, fake.carry = _film_stale, _settle, _carry
ON, RUN = dict(deps=True, reopen_rounds=1), Path('/nowhere')
STALE = dict(result='lock:S1fixre1', on='set', state='superseded', built_from='a', current='b', path=['shot:S1'], basis='hash', **{'class': 'derived'})
KEPT = [dict(result='task:S1fix', on=['data'], state='superseded', given=True, path=['shot:S1', 'lock:S1fixre1'], **{'class': 'authored'}),
        dict(result='stage:5-fix', on='data', state='assumed', path=['shot:S1'], basis='time'), dict(result='task:r2_cc', on='plan', state='unrecorded', path=['shot:S2'])]
SAID = {'task:S1fix': dict(by='reask1_S1', says='the camera rides the channel', record='reopen/asked/reask1_S1.json')}

# ---------------------------------------------------------------- 1. standing(), on the stand-in
sys.modules['deps'] = None                           # as in a tree without the module
r = reopen.standing(RUN, ON, ['S1', 'S2'])
assert r['checked'] is False and r['ok'] is None and 'no dependency record' in r['why'], r
sys.modules['deps'] = fake
r = reopen.standing(RUN, dict(reopen_rounds=1), ['S1', 'S2'])
assert r['checked'] is False and r['ok'] is None and 'config deps is off' in r['why'] and S['calls'] == [], (r, S['calls'])

r = reopen.standing(RUN, ON, ['S2', 'S1'])
assert r['checked'] and r['ok'] is True and r['roots'] == ['shot:S1', 'shot:S2'] and r['failing'] == r['listed'] == [], r
assert S['calls'] == [('film_stale', ['shot:S1', 'shot:S2'])], 'the shots that go on are named: a call without roots follows the masters, and there is none yet'
S['known'] = {'shot:S1'}
r = reopen.standing(RUN, ON, ['S1', 'S2'])
assert r['checked'] and r['ok'] is False and 'does not know shot:S2' in r['why'] and len(S['calls']) == 1, 'a shot the record does not know was passed'
r = reopen.standing(RUN, ON, [])
assert r['checked'] and r['ok'] is False and 'nothing was followed back' in r['why'], 'no shot to follow back was passed'
S['known'] = {'shot:S1', 'shot:S2'}

S['rows'] = [STALE] + KEPT[1:]
r = reopen.standing(RUN, ON, ['S1', 'S2'])
assert r['ok'] is False and r['verdict'] == 'stale' and [x['result'] for x in r['failing']] == ['lock:S1fixre1'] and len(r['listed']) == 2 and 'lock:S1fixre1 on set (superseded)' in r['why'], r
S['rows'] = [dict(STALE, state='mixed', on=None)]
assert reopen.standing(RUN, ON, ['S1'])['ok'] is False, 'frames of two versions were passed'
S['rows'] = KEPT[1:]
r = reopen.standing(RUN, ON, ['S1', 'S2'])
assert r['ok'] is True and r['verdict'] == 'holds' and r['failing'] == [] and sorted(x['state'] for x in r['listed']) == ['assumed', 'unrecorded'], \
    ('what is listed without being a failure (an assumed link, a link without a version) must not stop the scene', r)

# an author who wrote with the earlier version in view. A question without a round behind it records nothing: it fails
S['rows'], S['calls'] = [dict(r) for r in KEPT], []
r = reopen.standing(RUN, ON, ['S1', 'S2'])
assert r['ok'] is False and r['verdict'] == 'stale' and [x['result'] for x in r['failing']] == ['task:S1fix'] and S['calls'] == [('film_stale', ['shot:S1', 'shot:S2'])], \
    ('a question without a round behind it recorded a decision', r, S['calls'])
# the round did not ask it (no statement): kept UNVERIFIED. The farm may run (ok), and the verdict is `findings`, not `holds`
S['rows'], S['calls'] = [dict(r) for r in KEPT], []
r = reopen.standing(RUN, ON, ['S1', 'S2'], by='reopen/r1')
row = next(x for x in r['listed'] if x['result'] == 'task:S1fix')
assert r['ok'] is True and r['verdict'] == 'findings' and [f['result'] for f in r['findings']] == ['task:S1fix'] and row['state'] == 'unverified' and row['ground'] == 'unverified', r
assert 'NOT VERIFIED' in r['why'] and 'task:S1fix' in r['why'] and 'every shot that goes on stands on the versions in use' not in r['why'], r['why']
assert r['carried'] == ['task:S1fix'] and S['calls'][0] == ('settle', ['shot:S1', 'shot:S2'], 'reopen/r1', []), S['calls']
# the round asked it and it said that nothing depends: kept on that statement; the verdict holds; the row says on what ground
S['rows'], S['calls'] = [dict(r) for r in KEPT], []
r = reopen.standing(RUN, ON, ['S1', 'S2'], by='reopen/r1', statements=SAID)
row = next(x for x in r['listed'] if x['result'] == 'task:S1fix')
assert r['ok'] is True and r['verdict'] == 'holds' and r['findings'] == [] and row['state'] == 'carried' and row['ground'] == 'statement' and row['statement'] == SAID['task:S1fix'], r
assert row['given'] is True and r['why'] == 'every shot that goes on stands on the versions in use' and S['calls'][0][3] == ['task:S1fix'], (row, S['calls'])

# the round's own list (an author whose programs read the data, and ran again in the new lock): the record's settle leaves
# it; the round keeps it, unverified without a statement, on the statement with one; what the session was shown is put to
# the decision; the decisions are recorded before the check is made
plan = [dict(result='task:r2_aa', why='its programs ran again', checked_by=['lock_S1fixre1'])]
VIEW = dict(result='task:r2_aa', on='data', state='superseded', path=['shot:S1', 'lock:S1fixre1', 'task:r2_aa'], basis='hash', shown=['task:set_L1', 'lock:S1a'],
            through=['task:set_L1'], program=False, **{'class': 'authored'})
S['rows'], S['calls'] = [dict(VIEW)], []
r = reopen.standing(RUN, ON, ['S1', 'S2'], by='reopen/r1')
assert r['ok'] is False and r['failing'][0]['shown'] == ['task:set_L1', 'lock:S1a'] and 'it was shown task:set_L1, lock:S1a' in r['why'] and 'was not asked again' in r['why'], r
S['rows'], S['calls'] = [dict(VIEW)], []
r = reopen.standing(RUN, ON, ['S1', 'S2'], by='reopen/r1', carry=plan)
assert [c[0] for c in S['calls']] == ['settle', 'film_stale', 'carry', 'settle'], ('the decisions are recorded before the check is made', S['calls'])
assert S['calls'][2] == ('carry', 'task:r2_aa', 'reopen/r1', ['lock_S1fixre1'], 'unverified', ['lock:S1a', 'task:set_L1']), ('what the session was shown was not put to the decision', S['calls'])
row, = r['listed']
assert r['ok'] is True and r['verdict'] == 'findings' and row['state'] == 'unverified' and row['shown'] == ['task:set_L1', 'lock:S1a'] and row['checked_by'] == ['lock_S1fixre1'], r
assert 'not verified' in row['why'], row['why']
S['rows'], S['calls'] = [dict(VIEW)], []
r = reopen.standing(RUN, ON, ['S1', 'S2'], by='reopen/r1', carry=plan, statements={'task:r2_aa': dict(by='reask1_r2_aa', says='no value of the swing in it', record='x')})
row, = r['listed']
assert r['verdict'] == 'holds' and S['calls'][2][4] == 'statement' and row['ground'] == 'statement' and reopen.STATEMENT in row['why'], (r, S['calls'])
# ... and a result the shots stand on by a program is no session's view: nothing here can keep it
UNDER = dict(result='lock:S1a', on='data', state='superseded', path=['shot:S1', 'lock:S1fixre1', 'lock:S1a'], basis='hash', **{'class': 'derived'})
S['rows'], S['calls'] = [UNDER], []
r = reopen.standing(RUN, ON, ['S1', 'S2'], by='reopen/r1', carry=plan)
assert r['ok'] is False and [x['result'] for x in r['failing']] == ['lock:S1a'] and not [x for x in r['listed'] if x['result'] == 'lock:S1a'], r
# a module that cannot say on what ground an author is kept: NOT CHECKED, nothing recorded with it
old = types.ModuleType('deps')
old.on = fake.on
sys.modules['deps'] = old
r = reopen.standing(RUN, ON, ['S1', 'S2'], by='reopen/r1')
assert r['checked'] is False and r['ok'] is None and 'cannot say on what ground' in r['why'], r
sys.modules['deps'] = fake
print('standing: the shots are named; an unknown shot, a replaced version and mixed frames do not pass; an author who saw the earlier version is kept on its '
      'statement (holds) or unverified (findings), never as checked', flush=True)


# ---------------------------------------------------------------- 1. the gate itself, on a run folder made here
class Refused(Exception):
    pass


ASKED = dict(S1=dict(task='reask2_S1', of='S1fix', answer='nothing depends', statement='the camera rides the channel'))


POINTER = dict(record='reopen/r2/round.json', key='result.checked', shots=['S1'])       # what the row of a statement holds: where, no list
CHECKED = dict(locks=dict(S1=dict(lock='S1fixre1', proof='p' * 8, placed_by_data=['Bob'])),
               items={ITEM: dict(shot='S1', outcome='cured', by=['reopencheck2_1_a', 'reopencheck2_1_b'])}, look=dict(S1=None))   # what the round's record holds
LOOKED = 'closure/S1/second_S1fixre1.json'


def gate(cfg, rows, given, kept=True, asked=ASKED, others=None, more=None, look=False, stale=None, also=(), twice=False):
    """Reopen.gate on a folder with one reopened shot: (what it raised or None, RUN/reopen/gate.json, the delivery's lacks, the ledger).
    more: other fields of the kept round's record; look: the close look of closure "act" was made at the new lock;
    stale: the ledger ids the dependency record's own entry of the delivery record holds when the scene ends.
    also: shots that go on with a lock the round did NOT make again (each took the version in use). twice: the gate
    is made a second time in the same folder (as in a scene held before its farm and started again). After the
    gate the scene's end is played (Reopen.named): S['told'] is the delivery record as it then stands."""
    with tempfile.TemporaryDirectory() as tmp:
        run = Path(tmp)
        pin = {'data/channels.npz': 'n' * 64, 'simulate.py': 's' * 64}
        task = run / 's' / 'lock_S1fixre1'
        (task / 'work' / 'out').mkdir(parents=True)
        (run / 'reopen').mkdir()
        (run / 'stage').mkdir()
        lib.write_json(task / 'attachments.json', {'out/' + k: v for k, v in dict(pin, **given).items()})
        others_going = {sid: run / 's' / ('lock_%sa' % sid) for sid in also}
        for q in others_going.values():
            (q / 'work' / 'out').mkdir(parents=True)
            lib.write_json(q / 'attachments.json', {'out/' + k: v for k, v in pin.items()})
        lib.write_json(run / 'reopen' / 'points.json', dict(result=[dict(id=ITEM, shot='S1'), dict(id='review:S2:motion1', shot='S2')]))
        two = dict(round=2, kept=kept, writer='sim_re2', deps=dict(carry=plan), locks=dict(S1=dict(name='S1fixre1', proof='p' * 8, followed=['Bob'])), asked=asked,
                   checks={ITEM: dict(outcome='cured', votes=[dict(name='reopencheck2_1_a'), dict(name='reopencheck2_1_b')])},
                   **(dict(others=others) if others else {}), **{'from': dict(version=1), 'to': dict(version=2)}, **(more or {}))
        lib.write_json(run / 'stage' / '5-reopen.json', dict(trials=[dict(round=1, kept=False, writer='sim_re1'), two]))
        if look:
            lib.write_json(run / 'pilots' / 'S1' / 'chosen.json', dict(tag='S1fixre1'))
            lib.write_json(run / LOOKED, dict(made=True))
        sim = types.SimpleNamespace(active=lambda: True, version=lambda: 2, pin=lambda: pin)
        S['rows'], S['calls'] = [dict(r) for r in rows], []
        lib.C.RUN, lib.C.T0 = run, 0
        r = reopen.Reopen(dict(RUN=run, CFG=cfg, SET=run / 'set', SIM=sim, Refused=Refused, locked=lambda name, sid: dict(name=name, dir=str(task / 'work' / 'out')),
                               CLOSURE=types.SimpleNamespace(second_file=lambda sid, d: run / 'closure' / sid / ('second_%s.json' % Path(d).parents[1].name[5:]))), None)
        S['checked'] = r.checked(two)                # (what a kept round writes into its own record, Reopen.trial)
        try:
            for _ in range(2 if twice else 1):
                r.gate([dict(id='S1'), dict(id='S0')] + [dict(id=sid) for sid in also],
                       dict(shots=dict(S1=dict(dir=str(task / 'work' / 'out')), S0=dict(), **{sid: dict(dir=str(q / 'work' / 'out')) for sid, q in others_going.items()})))
            said = None
        except Refused as e:
            said = str(e)
        if stale is not None:                        # (as common/deps.py writes its entry beside lacks at a stage's end)
            import deliver
            d = deliver.read()
            d['stale'] = dict(told_by='gate', ledger=list(stale))
            deliver._save(d)
        r.named()
        S['told'] = rj(run / 'film' / 'delivery.json') or {}
        return said, rj(run / 'reopen' / 'gate.json'), S['told'].get('lacks') or {}, {x['id']: x for x in (rj(run / 'findings.json') or {}).get('items') or []}


# the author of the shot's module was asked again in the round and said that nothing depends: the gate hands that to the record
# (deps.settle(statements=)), the row is kept on the statement, the verdict holds, nothing is left; the delivery record lists it
said, rec, lacks, led = gate(ON, KEPT, {})
assert said is None and rec['checked'] and rec['ok'] and rec['verdict'] == 'holds' and rec['roots'] == ['shot:S1'] and rec['version'] == 2 and 'reopen_gate' not in lacks, (said, rec, lacks)
assert S['calls'][0] == ('film_stale', ['shot:S1']) or S['calls'][0][0] == 'settle', S['calls']
assert ('settle', ['shot:S1'], 'reopen/r2', ['task:S1fix']) in S['calls'], ('the answers of the round were not handed to the record', S['calls'])
row = next(r for r in rec['listed'] if r['result'] == 'task:S1fix')
assert rec['left'] == [] and rec['findings'] == [] and led == {} and row['ground'] == 'statement' and 'left' not in row, (rec['left'], row, led)
assert row['asked'] == dict(task='reask2_S1', answer='nothing depends', statement='the camera rides the channel') and row['statement']['record'] == 'reopen/asked/reask2_S1.json', row
assert rec['to_ask'] == dict(names=['task:S1fix'], no_answer=[], asked_more=[], made_in_round=[], not_going_on=[]), rec['to_ask']
assert rec['set_aside'] == [] and rec['record'] == dict(verdict='holds', findings=0), rec
told = lacks['reopen_statements']
assert reopen.STATEMENT in told['what'] and told['items'] == [dict(
    session='task:S1fix', shot='S1', asked='reask2_S1', answer='nothing depends', says='the camera rides the channel', record='reopen/asked/reask2_S1.json',
    data_from=1, data_to=2, checks=POINTER)], told
# beside the statement, never in its place: a pointer to what the round itself checked on the version it kept (the round's record by
# path and key, the shot). The list itself (the new lock, the finding whose cure the seats saw on it; no close look in this scene) is
# what the round writes into its own record, and is nowhere under what the film lacks: a finding that was cured is nothing the film lacks
assert row['checks'] == POINTER and 'checks' not in row['statement'] and 'neither stands for the other' in told['what'], (row, told['what'])
assert S['checked'] == CHECKED, S['checked']
assert ITEM not in json.dumps(lacks) and len(told['what']) < 400, ('a cured finding is named among what the film lacks, or the sentence is cut', told)
# an author of other work, asked as well: its statement goes the same way, without a shot
said, rec, lacks, led = gate(ON, KEPT + [dict(result='task:r2_bb', on='data', state='superseded', shown=['task:set_L1'], path=['shot:S1', 'task:r2_bb'], **{'class': 'authored'})], {},
                             others={'task:r2_bb': dict(task='reask2_r2_bb', of='r2_bb', result='task:r2_bb', how='by program', answer='nothing depends', statement='no value of the swing')})
assert said is None and rec['verdict'] == 'holds' and led == {} and sorted(x['session'] for x in lacks['reopen_statements']['items']) == ['task:S1fix', 'task:r2_bb'], (said, rec, lacks)
assert next(r for r in rec['listed'] if r['result'] == 'task:r2_bb')['asked']['task'] == 'reask2_r2_bb'
# an author from whose work the delivered module descends (kind module: the candidate the fix was made from), asked as well: its
# statement goes the same way, and what is said of it is said of the shot
EARLY = dict(result='task:S1a', on='data', state='superseded', shown=['task:set_L1'], path=['shot:S1', 'task:S1fix', 'task:S1a'], **{'class': 'authored'})
ORIGIN = dict(task='reask2_S1a', of='S1a', result='task:S1a', how='by program', kind='module', shots=['S1'])
said, rec, lacks, led = gate(ON, KEPT + [EARLY], {}, others={'task:S1a': dict(ORIGIN, answer='nothing depends', statement='no frame of the swing in it')})
row = next(r for r in rec['listed'] if r['result'] == 'task:S1a')
assert said is None and rec['verdict'] == 'holds' and led == {} and ('settle', ['shot:S1'], 'reopen/r2', ['task:S1a', 'task:S1fix']) in S['calls'], (said, rec, S['calls'])
assert row['ground'] == 'statement' and row['asked'] == dict(task='reask2_S1a', answer='nothing depends', statement='no frame of the swing in it'), row
assert rec['to_ask'] == dict(names=['task:S1a', 'task:S1fix'], no_answer=[], asked_more=[], made_in_round=[], not_going_on=[]), rec['to_ask']
assert [(x['session'], x['shot'], x['asked']) for x in lacks['reopen_statements']['items']] == [('task:S1a', 'S1', 'reask2_S1a'), ('task:S1fix', 'S1', 'reask2_S1')], lacks
# ... no answer from it: its finding is the shot's
said, rec, lacks, led = gate(ON, KEPT + [EARLY], {}, others={'task:S1a': dict(ORIGIN, answer=None, why='its session gave no answer by the deadline')})
assert said is None and rec['verdict'] == 'findings' and rec['left'] == ['reopen:S1:carried_S1a'] == sorted(led) and rec['to_ask']['no_answer'] == ['task:S1a'], (rec, sorted(led))
assert 'gave no answer by the deadline' in led['reopen:S1:carried_S1a']['why'], led
# at the scene's end the finding is named in the delivery record once, in an entry BESIDE lacks (it is no lack of its own: what stays
# open is said by the ledger's end, and the scene's last line counts it once)
mine = S['told'].get('reopen_carried') or {}
assert mine.get('ledger') == ['reopen:S1:carried_S1a'] and mine['told_by'] == 'reopen' and 'reopen_carried' not in lacks, S['told']
assert mine['items'] == [dict(id='reopen:S1:carried_S1a', session='S1a', shot='S1', unasked='its session gave no answer by the deadline', data_from=1, data_to=2)], mine
# ... and where the dependency record's own entry holds the id (`stale`, beside lacks), the stage writes none: one place
said, rec, lacks, led = gate(ON, KEPT + [EARLY], {}, others={'task:S1a': dict(ORIGIN, answer=None, why='its session gave no answer by the deadline')}, stale=['reopen:S1:carried_S1a'])
assert sorted(led) == ['reopen:S1:carried_S1a'] and 'reopen_carried' not in S['told'] and 'reopen_carried' not in lacks and S['told']['stale']['ledger'] == sorted(led), S['told']
# ... an id that entry does not hold is still named, by the stage's entry
said, rec, lacks, led = gate(ON, KEPT + [EARLY], {}, others={'task:S1a': dict(ORIGIN, answer=None, why='its session gave no answer by the deadline')}, stale=['reopen:S9:carried_other'])
assert (S['told'].get('reopen_carried') or {}).get('ledger') == ['reopen:S1:carried_S1a'], S['told']
# ... no answer from it, and the record does not name it (nothing that goes on holds its own bytes): whoever the round asked and got
# no answer from is a finding all the same, the shot's, and the verdict is `findings`
said, rec, lacks, led = gate(ON, KEPT, {}, others={'task:S1a': dict(ORIGIN, answer=None, why='its session gave no answer by the deadline')})
assert said is None and rec['verdict'] == 'findings' and rec['left'] == rec['left_by_round'] == ['reopen:S1:carried_S1a'] == sorted(led) and rec['findings'] == [], (rec, sorted(led))
assert 'the round asked again gave no answer' in rec['why'] and 'gave no answer by the deadline' in led['reopen:S1:carried_S1a']['why'] and rec['record']['verdict'] == 'holds', (rec['why'], led)
# (THE FALLBACK STAYS: the gate did put "asked, no answer" to the record's one door for that author, about the data and checked by the
# lock that goes on; the door wrote nothing, as it does where it keeps nothing for that author, so the record has no row of it and
# `left_by_round` is the finding. Nobody the round asked and got no answer from is passed in silence, whatever the record can say)
door = [c for c in S['calls'] if c[0] == 'carry' and c[1] == 'task:S1a']
assert door == [('carry', 'task:S1a', 'reopen/r2', ['lock:S1fixre1'], 'unverified')] and not [r for r in rec['listed'] if r['result'] == 'task:S1a'], (door, rec['listed'])
# ... and where that door does write (a row the record decides nothing about by itself: settle() leaves it), the record names the
# author from then on: "asked, no answer" is unverified, a finding of the record with that author by name, and no `left_by_round`
ALONE = dict(EARLY, program=False)
said, rec, lacks, led = gate(ON, KEPT + [ALONE], {}, others={'task:S1a': dict(ORIGIN, use='origin', answer=None, why='its session gave no answer by the deadline')},
                             more=dict(use={'task:S1a': 'origin', 'task:S1fix': 'film'}))
row = next(r for r in rec['listed'] if r['result'] == 'task:S1a')
assert said is None and rec['verdict'] == 'findings' and [f['result'] for f in rec['findings']] == ['task:S1a'] and 'left_by_round' not in rec, rec
assert rec['left'] == ['reopen:S1:carried_S1a'] == sorted(led) and row['state'] == 'unverified' and row['by'] == 'reopen/r2' and row['checked_by'] == ['lock:S1fixre1'], (rec['left'], row)
assert 'gave no answer when the round asked again (reask2_S1a: its session gave no answer by the deadline): not verified' in row['why'] and row['use'] == 'origin', row
# ... its statement goes through the same door: listed as kept on that statement, with who was asked and the pointer beside it
said, rec, lacks, led = gate(ON, KEPT + [ALONE], {}, others={'task:S1a': dict(ORIGIN, use='origin', answer='nothing depends', statement='no frame of the swing in it')})
row = next(r for r in rec['listed'] if r['result'] == 'task:S1a')
assert said is None and rec['verdict'] == 'holds' and led == {} and row['state'] == 'carried' and row['ground'] == 'statement' and row['checks'] == POINTER, (rec, row)
assert row['asked'] == dict(task='reask2_S1a', answer='nothing depends', statement='no frame of the swing in it') and reopen.STATEMENT in row['why'], row
# ... it says that the module DEPENDS, and the author of the shot in the round changed the module (only then is such a round kept):
# both are said, as statements; the session whose module was changed goes on inside the changed one on that author's word
said, rec, lacks, led = gate(ON, KEPT + [EARLY], {}, asked=dict(S1=dict(task='reask2_S1', of='S1fix', answer='changed', modules=['shot_s1.py'],
                                                                         statement='the exposure of the moment the weight passes')),
                             others={'task:S1a': dict(ORIGIN, answer='depends', statement='the frame of the cut was read off the earlier swing')})
assert said is None and rec['verdict'] == 'holds' and led == {} and rec['left'] == [], (said, rec, led)
rows = {x['session']: x for x in lacks['reopen_statements']['items']}
assert rows['task:S1fix']['answer'] == 'changed' and 'changed the module and handed it in for the new version (shot_s1.py): the exposure' in rows['task:S1fix']['says'], rows
assert rows['task:S1a']['answer'] == 'rewritten' and rows['task:S1a']['asked'] == 'reask2_S1a' and rows['task:S1a']['shot'] == 'S1', rows
assert 'said that the module depends on what changed (the frame of the cut' in rows['task:S1a']['says'] and 'written again in the round by reask2_S1' in rows['task:S1a']['says'], rows
assert '2 ' + reopen.WRITTEN_AGAIN in lacks['reopen_statements']['what'] and reopen.STATEMENT in lacks['reopen_statements']['what'], lacks
assert next(r for r in rec['listed'] if r['result'] == 'task:S1fix')['asked'] == dict(task='reask2_S1', answer='changed', statement=rows['task:S1fix']['says']), rec['listed']
assert next(r for r in rec['listed'] if r['result'] == 'task:S1a')['asked']['answer'] == 'rewritten', rec['listed']
# ... what makes the module that was written again trustworthy is not that statement: beside it, in the gate's record and in the
# delivery record, the pointer to the round's own checks on the kept version; the close look at the whole new lock is among them
# (closure "act")
said, rec, lacks, led = gate(ON, KEPT + [EARLY], {}, look=True, asked=dict(S1=dict(task='reask2_S1', of='S1fix', answer='changed', modules=['shot_s1.py'], statement='the exposure')),
                             others={'task:S1a': dict(ORIGIN, answer='depends', statement='the frame of the cut was read off the earlier swing')})
rows = {x['session']: x for x in lacks['reopen_statements']['items']}
for rid in ('task:S1fix', 'task:S1a'):
    row = next(r for r in rec['listed'] if r['result'] == rid)
    assert row['checks'] == rows[rid]['checks'] == POINTER and 'checks' not in row['statement'] and 'look' not in row['asked'], (row, rows[rid])
assert S['checked'] == dict(CHECKED, look=dict(S1=LOOKED)) and ITEM not in json.dumps(lacks), (S['checked'], lacks)
# the record names a session the round itself started (its writer: it was given the version it replaced, and what it made is the new
# version): never read as "no answer", no finding of the round; the gate says who was set aside and why, and keeps the record's verdict
WRITER = dict(result='task:sim_re2', on='data', state='superseded', given=True, path=['shot:S1', 'lock:S1fixre1', 'data', 'task:sim_re2'], **{'class': 'authored'})
said, rec, lacks, led = gate(ON, KEPT + [WRITER], {})
assert said is None and rec['ok'] and rec['verdict'] == 'holds' and rec['left'] == [] and rec['findings'] == [] and led == {}, (said, rec, led)
assert rec['to_ask'] == dict(names=['task:S1fix'], no_answer=[], asked_more=[], made_in_round=['task:sim_re2'], not_going_on=[]), rec['to_ask']
assert rec['record'] == dict(verdict='findings', findings=1) and [(x['result'], x['why']) for x in rec['set_aside']] == [('task:sim_re2', 'made in the round; checked by the round\'s checks')], rec
assert 'not counted: task:sim_re2 (made in the round' in rec['why'] and next(r for r in rec['listed'] if r['result'] == 'task:sim_re2')['set_aside'], rec
# ... and an author whose result does not go on (the round's record names it: only shown to a session): the same; no finding says that
# its work "goes on as it was written"
GONE = dict(result='task:S2fix', on='data', state='superseded', given=True, path=['shot:S2', 'task:fj_S2_f1_0', 'lock:S2fix', 'task:S2fix'], **{'class': 'authored'})
said, rec, lacks, led = gate(ON, KEPT + [GONE], {}, more=dict(shown_only=['task:S2fix'], use={'task:S2fix': 'shown', 'task:S1fix': 'film'}))
assert said is None and rec['verdict'] == 'holds' and rec['left'] == [] and led == {} and rec['to_ask']['not_going_on'] == ['task:S2fix'] and rec['to_ask']['no_answer'] == [], (rec, led)
# (every row about an author says what the record called its work when the round asked: why it was asked, or not)
assert {r['result']: r.get('use') for r in rec['listed'] if r.get('use')} == {'task:S1fix': 'film', 'task:S2fix': 'shown'}, rec['listed']
assert 'its result does not go on' in rec['set_aside'][0]['why'] and rec['record']['verdict'] == 'findings', rec
# ... while an author the record names and the round's record does not set aside is a finding as before, beside them
said, rec, lacks, led = gate(ON, KEPT + [GONE, WRITER, dict(GONE, result='task:r2_bb', path=['shot:S1', 'task:r2_bb'])], {}, more=dict(shown_only=['task:S2fix']))
assert rec['verdict'] == 'findings' and rec['left'] == ['reopen:-:carried_r2_bb'] == sorted(led) and rec['to_ask']['no_answer'] == ['task:r2_bb'] and len(rec['set_aside']) == 2, (rec, led)
# THE RECORD'S FOURTH WORD, `holds?`: nothing stale, no finding, but a result on a replaced version is reached only through a link the
# record assumes. It is a pass of the gate (deps.PASSES), said with the count and the names, never as `holds`; with a finding of the
# round it is `findings`, as `holds` is; and a finding that is set aside leaves the record's pass word, not `holds`
assert reopen.passes(fake) == ('holds',)
plain = fake.verdict
fake.PASSES = ('holds?', 'holds')
fake.assumed = lambda rows: dict(n=len({r['result'] for r in rows if r['state'] == 'assumed'}), stage=sorted({r['result'] for r in rows if r['state'] == 'assumed'}), maker=[])
fake.verdict = lambda rows: 'holds?' if plain(rows) == 'holds' and fake.assumed(rows)['n'] else plain(rows)
said, rec, lacks, led = gate(ON, KEPT, {})
assert said is None and rec['ok'] is True and rec['verdict'] == 'holds?' and rec['verdict'] in reopen.passes() and rec['left'] == [] and led == {}, (said, rec)
assert rec['assumed'] == dict(n=1, stage=['stage:5-fix'], maker=[]) and rec['record'] == dict(verdict='holds?', findings=0), rec
assert 'NOT TOLD BY THE RECORD: 1 result(s)' in rec['why'] and 'stage:5-fix' in rec['why'], rec['why']
said, rec, lacks, led = gate(ON, KEPT, {}, others={'task:S1a': dict(ORIGIN, answer=None, why='its session gave no answer by the deadline')})
assert said is None and rec['verdict'] == 'findings' and rec['record']['verdict'] == 'holds?' and rec['left_by_round'] == ['reopen:S1:carried_S1a'], rec
said, rec, lacks, led = gate(ON, KEPT + [WRITER], {})
assert said is None and rec['ok'] and rec['verdict'] == 'holds?' and rec['record'] == dict(verdict='findings', findings=1) and len(rec['set_aside']) == 1 and led == {}, rec
fake.verdict = plain
del fake.PASSES, fake.assumed
assert reopen.passes(fake) == ('holds',) and gate(ON, KEPT, {})[1]['verdict'] == 'holds'
# ... it says DEPENDS and the module was NOT written again: such a round is never kept (Reopen.depends); the statements of a record that
# says otherwise hold nothing for it
r_ = reopen.Reopen(dict(RUN=RUN, CFG=ON, SET=RUN, SIM=None, Refused=Refused), None)
T = dict(asked=dict(S1=dict(task='reask2_S1', of='S1fix', answer='nothing depends', statement='x'), S2=dict(task='reask2_S2', of='S2fix', answer='changed')))
O = {'task:S1a': dict(ORIGIN, answer='depends', statement='the frame of the cut'), 'task:S2a': dict(ORIGIN, of='S2a', result='task:S2a', shots=['S2'], answer='depends', statement='y'),
     'task:r2_bb': dict(task='reask2_r2_bb', of='r2_bb', result='task:r2_bb', kind='work', answer='depends', statement='the height of the stand')}
assert r_.depends(T, O) == dict(shots=['S1'], others=['task:r2_bb']), r_.depends(T, O)
words = r_.says('S1', T, O)
assert 'reask2_S1a, asked for S1a, from whose work the module descends, says: the frame of the cut' in words and 'did not write the module again: nothing depends' in words, words
assert 'task:S1a' not in r_.statements(dict(T, others=O))[0] and r_.statements(dict(T, others=O))[0]['task:S2a']['answer'] == 'rewritten', r_.statements(dict(T, others=O))
# the kind of an author is read off the record (Reopen.origins): the lock that goes on reaches its result through authors' results alone,
# by links the record is sure of. What an author was only shown (the lock of the candidate), a folder the scheduler holds (the set), a
# link assumed from a name, and an author whose work lies behind the set as well, are no such way
link = lambda rid, basis='hash': dict(id=rid, basis=basis)
node = lambda cls, *frm: {'class': cls, 'from': list(frm)}
G = {'lock:S1fix': node('derived', link('task:S1fix'), link('set'), link('data'), link('task:named', 'name')),
     'task:S1fix': node('authored', link('task:S1a'), link('set'), link('lock:S1a'), link('task:ck_S1a'), link('task:both'), link('task:guess', 'time')),
     'task:S1a': node('authored', link('set'), link('data')), 'lock:S1a': node('derived', link('task:S1a'), link('set')),
     'task:ck_S1a': node('judgement', link('lock:S1a')), 'set': node('derived', link('task:r2_bb'), link('task:both')), 'data': node('derived'),
     'task:r2_bb': node('authored', link('data')), 'task:both': node('authored'), 'task:named': node('authored', link('task:behind')),
     'task:behind': node('authored'), 'task:guess': node('authored'),
     'lock:S2fix': node('derived', link('task:S2a'), link('set')), 'task:S2a': node('authored', link('set'))}
r_.current = dict(S1=dict(name='S1fix'), S2=dict(name='S2fix'), S3=dict(name='S3fix'))
got = r_.origins(types.SimpleNamespace(current=lambda rid: dict(G[rid], id=rid) if rid in G else None))
assert got == {'task:S1fix': ['S1'], 'task:S1a': ['S1'], 'task:S2a': ['S2']}, got
# no answer: kept unverified. The farm may run; the verdict is `findings`; ONE finding per author in the ledger, written by the gate,
# with the record's own sentence; nothing is listed as a statement
said, rec, lacks, led = gate(ON, KEPT, {}, asked=dict(S1=dict(task='reask2_S1', of='S1fix', answer=None, why='reopen_ask is off')))
row = next(r for r in rec['listed'] if r['result'] == 'task:S1fix')
assert said is None and rec['ok'] and rec['verdict'] == 'findings' and rec['left'] == ['reopen:S1:carried_S1fix'] == [row['left']] and 'asked' not in row and row['ground'] == 'unverified', (said, rec, row)
it = led['reopen:S1:carried_S1fix']
assert it['state'] == 'left' and it['open_reason']['class'] == 'unverified' and 'reopen_ask is off' in it['why'] and it['reopen_carried']['rules_held_by'] == ['lock:S1fixre1'], it
assert it['reopen_carried']['record_says'] == rec['findings'][0]['says'] and it['reopen_carried']['data_from'] == 1 and it['reopen_carried']['data_to'] == 2, it['reopen_carried']
assert 'reopen_statements' not in lacks and rec['to_ask']['no_answer'] == ['task:S1fix'] and ('settle', ['shot:S1'], 'reopen/r2', []) in S['calls'], (lacks, rec['to_ask'], S['calls'])
# an author the record names and the round never asked (no row for it in the round's record): the same finding, without a shot
said, rec, lacks, led = gate(ON, KEPT + [dict(result='task:r2_bb', on='data', state='superseded', shown=['task:set_L1'], path=['shot:S1', 'task:r2_bb'], **{'class': 'authored'})], {})
assert said is None and rec['verdict'] == 'findings' and rec['left'] == ['reopen:-:carried_r2_bb'] and 'it was not asked in the round' in led['reopen:-:carried_r2_bb']['why'], (rec, led)
assert led['reopen:-:carried_r2_bb']['reopen_carried']['shown'] == ['task:set_L1'] and rec['to_ask']['no_answer'] == ['task:r2_bb'], (led, rec['to_ask'])
said, rec, lacks, led = gate(ON, [STALE] + KEPT, {})
assert said and 'lock:S1fixre1 on set (superseded)' in said and rec['ok'] is False and rec['verdict'] == 'stale' and rec['failing'], ('a stale result under the reopened shot went to the farm', said)
said, rec, lacks, led = gate(dict(reopen_rounds=1), [STALE], {})
assert said is None and rec['checked'] is False and rec['ok'] is None and S['calls'] == [], 'without config deps nothing of the record is asked'
assert 'NOT CHECKED' in lacks['reopen_gate']['what'] and 'config deps is off' in lacks['reopen_gate']['what'], lacks
assert [x['session'] for x in lacks['reopen_statements']['items']] == ['task:S1fix'], 'without the record the statements of the round are still said at delivery'
said, rec, lacks, led = gate(dict(reopen_rounds=1), [], {'data/channels.npz': 'o' * 64})
assert said and 'built on a superseded version of the data (data/channels.npz)' in said and rec is None, ('the scheduler\'s own check must hold without the record', said)
said, rec, lacks, led = gate(ON, [], {'simulate.py': 'o' * 64})
assert said and 'superseded version of the data (simulate.py)' in said, said
print('gate: the answers of the round go to the record; kept on a statement: holds, listed at delivery as a statement; no answer: findings, one ledger item per author; '
      'a stale result stops the scene; without the record NOT CHECKED, and its own check still refuses a lock of another version', flush=True)
# what the gate hands the record: EVERY shot that goes on, also one the round did not lock again (the film check is a function of its roots:
# with the round's shots alone a result on a replaced version below another shot would never be looked for)
S['known'].add('shot:S3')
said, rec, lacks, led = gate(ON, KEPT, {}, also=['S3'])
S['known'].discard('shot:S3')
assert said is None and rec['roots'] == ['shot:S1', 'shot:S3'] and ('film_stale', ['shot:S1', 'shot:S3']) in S['calls'], (said, rec['roots'], S['calls'])
assert sorted(S['checked']['locks']) == ['S1'], 'the round of this row locked S1 alone'
print('gate: the roots are every shot that goes on (%s), the round locked %s again' % (rec['roots'], sorted(S['checked']['locks'])), flush=True)
# the record is told at the moment a round is kept, in the round's own words (deps.after_change); it is advisory there as everywhere
T = dict(round=2, to=dict(version=3), relocked=[dict(shot='S1', replaced='lock:S1fix', by='lock:S1fixre2')])
assert reopen.recorded(RUN, ON, T) is None, 'a module without that call was called'
S['calls'] = []
fake.after_change = lambda run, what, cfg, log=None: S['calls'].append(('after_change', str(run), what)) or ['one line']
told = reopen.recorded(RUN, ON, T)
assert told == dict(what=told['what'], lines=['one line']) and S['calls'] == [('after_change', str(RUN), told['what'])], (told, S['calls'])
assert 'round 2' in told['what'] and 'version 3 of the data' in told['what'] and 'lock:S1fixre2 replaces lock:S1fix' in told['what'], told['what']
assert reopen.recorded(RUN, dict(reopen_rounds=1), T) is None and len(S['calls']) == 1, 'config deps is off, and the record was called'
# ... and by the gate, when it has recorded on what ground an author is kept: the gate also runs outside every stage (a scene held before its
# farm, a start after the farm), where no stage end follows its lines. Told once for what was written, after the decisions; a gate that is made
# again and records nothing new tells nothing, and its record keeps when the record was told
said, rec, lacks, led = gate(ON, KEPT, {})
kinds = [c[0] for c in S['calls']]
calls = [c for c in S['calls'] if c[0] == 'after_change']
assert said is None and rec['carried'] == rec['written'] == ['task:S1fix'] and len(calls) == 1 and rec['recorded'] == dict(what=calls[0][2], lines=['one line']), (rec.get('recorded'), S['calls'])
assert 'the gate before the farm recorded' in calls[0][2] and 'task:S1fix' in calls[0][2] and 'round 2' in calls[0][2] and 'version 2 of the data' in calls[0][2], calls
assert kinds[-1] == 'after_change' and 'settle' in kinds[:-1], ('the record is told after the decisions are written', kinds)
said, again, lacks, led = gate(ON, KEPT, {}, twice=True)
assert said is None and len([c for c in S['calls'] if c[0] == 'after_change']) == 1 and again['written'] == [] and again['carried'] == ['task:S1fix'], (again, S['calls'])
assert again['recorded'] == rec['recorded'], ('the gate that was made again does not keep when the record was told', again.get('recorded'))
said, off, lacks, led = gate(dict(reopen_rounds=1), KEPT, {})
assert said is None and off['checked'] is False and 'recorded' not in off and S['calls'] == [], 'config deps is off, and the gate told the record'
print('gate: when the gate records a decision it tells the record once, after the decision (%s); made again with nothing new to record: no call' % calls[0][2][:100], flush=True)


def _broken(run, what, cfg, log=None):
    raise RuntimeError('no record')


fake.after_change, said_ = _broken, []
told = reopen.recorded(RUN, ON, T, lambda *a: said_.append(a))
assert told['failed'] == "RuntimeError('no record')" and said_ and 'was not made again' in ' '.join(map(str, said_[0])), (told, said_)
said, rec, lacks, led = gate(ON, KEPT, {})        # a record that cannot be told stops no gate: the failure is in the gate's record
assert said is None and rec['verdict'] == 'holds' and rec['recorded']['failed'] == "RuntimeError('no record')", rec.get('recorded')
del fake.after_change
said, rec, lacks, led = gate(ON, KEPT, {})        # a module without that call: nothing is told and nothing is said of it
assert said is None and rec['carried'] == ['task:S1fix'] and 'recorded' not in rec, rec.get('recorded')
sys.modules['deps'] = None
assert reopen.recorded(RUN, ON, T) is None, 'a tree without the module'
sys.modules['deps'] = fake
print('recorded: a kept round tells the dependency record at once (%s); nothing without the module, its key or that call; a failure is said and stops nothing' % told['what'][:110], flush=True)
del sys.modules['deps']

# ---------------------------------------------------------------- 2. with the module itself
if not real:
    print('this tree has no common/deps.py: part 2 (the module itself, in a scene) was not run')
    print('reopen_gate ok')
    sys.exit(0)
import deps  # noqa: E402
import gate as marker  # noqa: E402  (the tree's wait marker, gate.py; `gate` above is this test's own helper)
base = root('reopen_gate')
ACT = dict(ON, closure='act', fable=True, checks_for='all', election_short=False, inject=['tagged'])
got = scenes(dict(both=(base / 'both', dict(config=dict(ON))), quiet=(base / 'quiet', dict(config=dict(ON), case='asknone')),
                  needsset=(base / 'needsset', dict(config=dict(ON), case='askother')), origin=(base / 'origin', dict(config=dict(ON), case='askorigin')),
                  rewrote=(base / 'rewrote', dict(config=ACT, case='askchange askorigin')),
                  bothways=(base / 'bothways', dict(config=dict(ON), case='askboth')), lostfix=(base / 'lostfix', dict(config=dict(ON), case='fixlost')),
                  unexplained=(base / 'unexplained', dict(config=dict(ON), case='nouse')),
                  kept=(base / 'kept', dict(config=dict(ON), kill='before_5-reopen')), keptplant=(base / 'keptplant', dict(config=dict(ON), kill='before_5-reopen', case='norecord')),
                  held=(base / 'held', dict(config=dict(ON, farm_hold=True))), heldplant=(base / 'heldplant', dict(config=dict(ON, farm_hold=True), case='norecord')),
                  afterfarm=(base / 'afterfarm', dict(config=dict(ON)))),
             width=13)
STOPPED = ('kept', 'keptplant', 'held', 'heldplant')      # stopped on purpose: right after the stage kept its round; held before the farm


def who_goes_on(name, say=False):
    """_reopen.who_goes_on for the scene `name` of this test, against the module of this tree."""
    return asked_who_goes_on(base / name, deps, say)


def door_keeps(g, rid, o, went):
    """Does the record's one door keep the author `rid`, from whose work the module of o['shots'] descends, against the
    data in use: a lock that a program made from the work that descends from it holds its check record for that
    version (deps.kept_check, where the module has it), and the author was given the data itself?"""
    lock = ['lock:%sre1' % went[sid] for sid in o['shots']]
    return callable(getattr(deps, 'kept_check', None)) and bool(deps.kept_check(g, rid, 'data', lock)[0]) and any(e['id'] == 'data' for e in g.current(rid)['from'])


run = base / 'both'
g = deps.graph(run)
for r in (rj(run / 'reopen' / 'gate.json') or {}).get('failing') or []:      # (what a refusal stands on, for whoever reads the log)
    print('failing:', json.dumps(r, default=str)[:600], '| the way, with the class of each result:',
          ' <- '.join('%s (%s)' % (x, (g.current(x) or {}).get('class')) for x in r.get('path') or []), flush=True)
for n in got:
    if n not in STOPPED:
        ended(base / n, *got[n])


def told_when_kept(n):
    """A scene stopped right after its stage kept a round, before the stage's own record is written: {the id of each
    lock the round made again: does the dependency record ON DISK know it?}."""
    w = base / n
    rc, out = got[n]
    assert rc == -signal.SIGKILL and 'KILL' in out, (n, rc, out[-3000:])
    x = rj(w / 'reopen' / 'r1' / 'round.json')['result']
    assert x['kept'] is True and x['relocked'] and not (w / 'stage' / '5-reopen.json').exists() and rj(w / 'data' / 'choice.json')['version'] == 2, (n, x['why'])
    on_disk = deps.load(w)
    assert all(on_disk.current(r['replaced']) for r in x['relocked']), (n, 'the record does not know the locks before the round: it was not kept at all')
    return {r['by']: bool(on_disk.current(r['by'])) for r in x['relocked']}


there = told_when_kept('kept')
assert there and all(there.values()), ('a round was kept and the dependency record on disk does not know its new locks', there)
plant = told_when_kept('keptplant')
assert plant and not any(plant.values()), ('the plant did not take', plant)
print('kept       stopped right after the round was kept, before the stage\'s own end: the record on disk knows %s (told by the stage when it kept the round); '
      'keptplant: without that call it knows none of them (%s)' % (sorted(there), plant), flush=True)


def told_at_hold(n, rc, out):
    """A scene that is held before its farm (config farm_hold: the gate runs there, outside every stage, and no stage
    end follows while the scene waits): the gate's record."""
    w = base / n
    b = rj(w / 'blocked.json') or {}
    assert rc != 0 and b.get('kind') == 'FarmHold' and not (w / 'failed.flag').exists() and not (w / 'stage' / '6-farm.json').exists(), (n, rc, b, out[-3000:])
    x = rj(w / 'reopen' / 'gate.json')
    assert x['checked'] and x['carried'] and st(w, '5-reopen')['trials'][0]['kept'] is True, (n, 'the gate recorded no decision in this scene: the row shows nothing', x.get('carried'))
    return x


# case (a): the gate at the hold, outside every stage. It wrote the round's decisions there and told the record, once
x = told_at_hold('held', *got['held'])
assert x['written'] and set(x['written']) <= set(x['carried']), ('the gate at the hold wrote no decision: the row shows nothing', x.get('written'), x['carried'])
assert x['recorded']['what'].startswith('the gate before the farm recorded') and 'failed' not in x['recorded'] and all(str(c) in x['recorded']['what'] for c in x['written'][:3]), x.get('recorded')
y = told_at_hold('heldplant', *got['heldplant'])
assert y['written'] and 'recorded' not in y, ('the plant did not take', y.get('written'), y.get('recorded'))
# ... and the go-ahead (gate.py --resume: the marker is moved away and the scheduler starts again): the gate is made again at the hold and
# once more inside the farm stage, in ONE start. Neither writes anything, so nothing is told again; the gate's record keeps when it was told
w = base / 'held'
assert marker.resume(w)['kind'] == 'FarmHold' and not (w / marker.MARKER).exists()
ended(w, *scene(w, dict(ON, farm_hold=True)))
x2 = rj(w / 'reopen' / 'gate.json')
assert (w / 'stage' / '6-farm.json').is_file() and x2['written'] == [] and x2['carried'] == x['carried'] and x2['recorded'] == x['recorded'] and x2['verdict'] == x['verdict'], \
    ('after the go-ahead the gate wrote or told again', x2.get('written'), x2.get('recorded'))
print('held       held before the farm, outside every stage: the gate recorded %s and told the record there (%s; lines %s); after the go-ahead the gate is made twice more '
      'in one start (at the hold, in the farm stage): nothing written, nothing told; heldplant: without that call nothing tells it'
      % (x['written'], x['recorded']['what'][:90], str(x['recorded'].get('lines'))[:80]), flush=True)
# case (c): a start after the farm. The gate is made again outside every stage and no stage end follows (the film is cut). What the gate
# records is fixed by the kept round's record: it writes nothing, so it tells nothing, and the film check of the record is as it was,
# byte for byte. (A start after the farm in which the gate WRITES a decision is not shown by a scene; in process above: what is written is told.)
w = base / 'afterfarm'
ended(w, *got['afterfarm'])
first, film = rj(w / 'reopen' / 'gate.json'), (w / 'deps' / 'film.json').read_bytes()
assert first['written'] and first['recorded']['what'].startswith('the gate before the farm recorded') and (w / 'stage' / '7-film.json').is_file(), (first.get('written'), first.get('recorded'))
ended(w, *scene(w, dict(ON)))
after = rj(w / 'reopen' / 'gate.json')
assert after['written'] == [] and after['carried'] == first['carried'] and after['recorded'] == first['recorded'] and after['verdict'] == first['verdict'], (after.get('written'), after.get('recorded'))
assert (w / 'deps' / 'film.json').read_bytes() == film, 'a start after the farm changed the record\'s film check though the gate wrote nothing'
print('afterfarm  a finished scene started again: the gate is made again after the farm, writes nothing and tells nothing (recorded as before: %s ...); '
      'deps/film.json is byte for byte as it was' % first['recorded']['what'][:60], flush=True)
re_, went, t = st(run, '5-reopen'), going(run), journal(run)
tr, = re_['trials']
d = tr['deps']
print('the round\'s authors:', json.dumps({k: v for k, v in d.items() if k != 'parts'}, default=str)[:1500], flush=True)
assert tr['kept'] is True and d['checked'] is True and d['left'] == [] and d['parts'], (tr['why'], d)
rec = rj(run / 'reopen' / 'gate.json')
print('the gate:', json.dumps(rec, default=str)[:3000], flush=True)
assert rec['written'] and rec.get('recorded') and 'failed' not in rec['recorded'], ('the gate recorded decisions and did not tell the record', rec.get('written'), rec.get('recorded'))
# (a pass of the record: `holds`, or `holds?` where the module has that word and something is reached through an assumed link alone:
# the gate then says the count and the names, and never `holds`)
PASSES = reopen.passes(deps)
print('the gate\'s verdict: %s (the record\'s pass words: %s); what the record cannot tell: %s' % (rec['verdict'], list(PASSES), json.dumps(rec.get('assumed'))), flush=True)
assert rec['checked'] is True and rec['ok'] is True and rec['verdict'] in PASSES and rec['findings'] == [] and rec['left'] == [], rec
assert (rec['verdict'] == 'holds?') == bool((rec.get('assumed') or {}).get('n')) and (rec['verdict'] == 'holds' or 'NOT TOLD BY THE RECORD' in rec['why']), rec
assert rec['roots'] == ['shot:' + sid for sid in sorted(went)] and rec['failing'] == [], rec
# the round's record names every lock it made again, the one it replaced and the one that replaces it, by the record's own ids: both
# are results of the record, the second is what the shot goes on with
print('relocked:', json.dumps(tr['relocked']), flush=True)
assert tr['relocked'] == [dict(shot=sid, replaced='lock:' + v, by='lock:%sre1' % v) for sid, v in sorted(went.items())], tr['relocked']
assert all(g.current(x['replaced']) and g.current(x['by']) and any(e['id'] == x['by'] for e in g.current('shot:' + x['shot'])['from']) for x in tr['relocked']), tr['relocked']
# who was asked: the authors of the shots' modules and every other author the record names, each before the locks were made again
others = tr['others']
asks = sorted(a['task'] for a in list(tr['asked'].values()) + list(others.values()))
assert sorted(tr['asked']) == sorted(went) and others and asks == sorted(n for n in t if n.startswith('reask')), (sorted(tr['asked']), others, asks)
assert all(a['answer'] == 'nothing depends' for a in list(tr['asked'].values()) + list(others.values())), (tr['asked'], others)
assert all(t[n]['born'] <= min(t['lock_%sre1' % v]['born'] for v in went.values()) for n in asks), 'an author was asked after the locks were made again'
stated = sorted(d['stated'])
assert set(stated) >= set(others) and len(stated) > len(others) and not d['by_program'] and not d['carry'] and not d['rewritten'], d
# the kind of every other author asked is the record's, and it agrees with what the sessions of this scene handed in: an author from
# whose work the delivered module of a shot descends handed in a module of that shot; an author of other work did not
origin = {rid: a for rid, a in others.items() if a['kind'] == 'module'}
print('asked beside the authors of the shots, by kind:', json.dumps({rid: [a['kind'], a.get('shots')] for rid, a in sorted(others.items())}), flush=True)
assert origin and len(origin) < len(others), 'the record of this scene names no author of an earlier version of a shot\'s module, or no author of other work: the scene does not test that'
for rid, a in others.items():
    wrote = [sid for sid in sorted(went) if (run / 's' / a['of'] / 'work' / 'out' / ('shot_%s.py' % sid.lower())).is_file()]
    assert (a['kind'] == 'module') == bool(wrote) and (a.get('shots') or []) == wrote and a['of'] not in went.values(), (rid, a, wrote)
# only an author whose result goes on is asked: the authors of the candidates that were not elected wrote with the earlier version in
# view too, the record names them below the shots (the election was shown their locks), and nobody asks them
aside = tr.get('shown_only') or []
print('not asked, their result does not go on:', aside, flush=True)
elect = st(run, '4-shots')['shots']
lost = ['task:' + c['name'] for sid in sorted(went) for c in elect[sid]['candidates'] if c['name'] != elect[sid]['winner']]
print('the candidates that were not elected:', lost, flush=True)
assert lost and set(lost) & set(aside), 'this scene has no candidate that was not elected, or the record names none of them: the scene does not test that'
assert not [x for x in lost if x in others or x in d['stated'] or 'reask1_' + x[5:] in t or (run / 's' / ('reask1_' + x[5:])).exists()], ('a candidate that was not elected was asked', lost, asks)
assert not set(aside) & (set(others) | {'task:' + v for v in went.values()}) and not [n for n in t if n.startswith('reask') and 'task:' + n.split('_', 1)[1] in aside], (aside, asks)
assert not set(aside) & (set(d['stated']) | set(d['rewritten']) | set(d['by_program']) | {c['result'] for c in d['carry']}), ('an author whose result does not go on was kept by the round', aside, d)
# ... and that is no loosened check: each of them held against the record's path and against the files (who_goes_on)
print('who goes on, and who does not (the round\'s `use`: %s):' % json.dumps(tr['use'], sort_keys=True), flush=True)
assert who_goes_on('both', say=True) == len(aside)
# ... and the record itself, asked once the version was in use (deps.to_ask), names nobody the round has no answer from
print('to_ask:', json.dumps(rec['to_ask']), '| set aside:', json.dumps(rec['set_aside'], default=str)[:900], '| the record\'s own verdict:', rec['record'], flush=True)
assert rec['to_ask']['names'] and rec['to_ask']['no_answer'] == [], ('the record would ask an author the round did not ask', rec['to_ask'])
# a session the round itself started (its writer: it was given the version it replaced) and an author whose result does not go on are
# no finding of the round, whether the record of this tree names them or not: none of them among the names, none in the ledger
assert not [n for n in rec['to_ask']['names'] if n in aside or n == 'task:' + tr['writer']] and set(rec['to_ask']['made_in_round']) <= {'task:' + tr['writer']}, rec['to_ask']
assert set(rec['to_ask']['not_going_on']) <= set(aside) and {x['result'] for x in rec['set_aside']} <= set(aside) | {'task:' + tr['writer']}, (rec['to_ask'], rec['set_aside'])
assert not [x for x in rec['carried'] if x in rec['roots'] or x in ['lock:%sre1' % v for v in went.values()]], 'a result that goes to the farm was kept by decision'
kept = [r for r in rec['listed'] if r['state'] == 'carried']
print('kept on a statement:', json.dumps([{k: r.get(k) for k in ('result', 'ground', 'asked', 'checked_by', 'shown')} for r in kept], default=str)[:2500], flush=True)
assert kept and all(r.get('ground') == 'statement' and r.get('asked') and g.current(r['result'])['class'] == 'authored' for r in kept), ('kept on another ground than its statement', kept)
# (the record's names are taken with the authors from whose work a module descends, where the module names them by themselves; the
# statement of such an author goes to the record through its one door, and where that door keeps it the record lists it like any other)
names, held = sorted(r['result'] for r in kept), {rid: door_keeps(deps.graph(run), rid, o, went) for rid, o in origin.items() if o['use'] == 'origin'}
print('the statements of the authors a module descends from, in the record: %s' % json.dumps(held), flush=True)
assert set(names) <= set(rec['to_ask']['names']) and all(n in held and not held[n] for n in set(rec['to_ask']['names']) - set(names)), \
    ('the record names other authors than it then kept on their statements', names, rec['to_ask'])
assert all((rid in names) == ok for rid, ok in held.items()), ('the statement of an author a module descends from: kept by the door, and not listed (or the reverse)', held, names)
assert not [r for r in rec['listed'] if r['state'] == 'unverified' and not r.get('set_aside')], rec['listed']
assert [r for r in kept if r.get('shown')], 'no session of this scene was shown a result of the earlier version: the scene does not test that'
# beside every statement, never in its place: a pointer to what the round itself checked on the version it kept (the round's record by
# path and key; a statement about a shot's module points to that shot, any other to every shot that was locked again). The list is in
# the round's record: the new locks, the finding whose cure the seats saw; no close look in a scene without closure "act"
for r in kept:
    c, sid = r['checks'], next((x['shot'] for x in (rj(run / 'film/delivery.json') or {})['lacks']['reopen_statements']['items'] if x['session'] == r['result']), None)
    assert c == dict(record='reopen/r1/round.json', key='result.checked', shots=[sid] if sid else sorted(went)) and 'checks' not in r['statement'], (sid, r)
    seen = rj(run / c['record'])['result']['checked']
    assert all(seen['locks'][k]['lock'] == went[k] + 're1' and seen['locks'][k]['proof'] == re_['shots'][k]['proof'] for k in c['shots']), (sid, seen)
    assert seen['items'][ITEM] == dict(shot='S1', outcome='cured', by=seen['items'][ITEM]['by']) and seen['items'][ITEM]['by'], seen['items']
    assert set(seen['look']) == set(seen['locks']) == set(went) and not any(seen['look'].values()), ('a close look in a scene without closure "act"', seen['look'])
assert not [x for r in kept for x in r.get('shown') or [] if x in ['lock:%sre1' % v for v in went.values()]], kept
lacks = (rj(run / 'film/delivery.json') or {}).get('lacks', {})
assert 'reopen_gate' not in lacks and farm(run) == {sid: v + 're1' for sid, v in went.items()}, sorted(lacks)
assert sorted(x['session'] for x in lacks['reopen_statements']['items']) == stated and reopen.STATEMENT in lacks['reopen_statements']['what'], lacks.get('reopen_statements')
for x in lacks['reopen_statements']['items']:
    assert x['answer'] == 'nothing depends' and x['shot'] == ((origin.get(x['session']) or {}).get('shots') or [x['shot']])[0], x
    assert (x['shot'] is None) == (x['session'] in others and x['session'] not in origin), x
    assert x['checks'] == dict(record='reopen/r1/round.json', key='result.checked', shots=[x['shot']] if x['shot'] else sorted(went)), x
assert ITEM not in json.dumps(lacks), 'a finding that was cured is named among what the film lacks'
assert not [x for x in ledger(run).values() if x['source'] == 'reopen'] and 'reopen_carried' not in rj(run / 'film/delivery.json'), 'a finding was left although every author answered'
print('delivery, key stale (the record\'s own line):', json.dumps(lacks.get('stale'), default=str)[:600], flush=True)
g = deps.graph(run)
assert all(g.current(r) for r in rec['roots']), 'the record does not know the shots that went on'
cfg = rj(run / 'config.json')
again = reopen.standing(run, cfg, sorted(went))
assert again['ok'] is True and again['verdict'] in PASSES and again['failing'] == [], ('the same question after the scene', again)
# one more version of the data in the run, and nothing made again: every lock below the shots stands on a replaced
# version. The record reads the versions of the data from the run (data/choice.json: the one in use and the ones
# before it); a line added to its log alone makes no version, the run is asked again and wins.
choice = rj(run / 'data' / 'choice.json')
before = dict({k: v for k, v in choice.items() if k != 'history'}, folder='data/versions/v%d' % choice['version'], replaced_by='(this test)')
(run / 'data' / 'choice.json').write_text(json.dumps(dict(choice, pin={k: 'e' * 64 for k in choice['pin']}, version=choice['version'] + 1,
                                                           history=list(choice.get('history') or []) + [before])))
bad = reopen.standing(run, cfg, sorted(went))
assert bad['checked'] and bad['ok'] is False and bad['verdict'] == 'stale' and {r['result'] for r in bad['failing']} >= {'lock:%sre1' % v for v in went.values()}, bad
print('both       the round asked %d author(s) (%s) before the locks; all say nothing depends; kept; the gate holds on %s with every one of them kept on its '
      'statement; one more version of the data without a relock: refused (%s)' % (len(asks), ', '.join(asks), rec['roots'], bad['why'][:200]), flush=True)

run = base / 'quiet'
re_, went, led = st(run, '5-reopen'), going(run), ledger(run)
tr, = re_['trials']
rec = rj(run / 'reopen' / 'gate.json')
print('quiet, the gate:', json.dumps({k: rec.get(k) for k in ('ok', 'verdict', 'why', 'left', 'to_ask')}, default=str)[:1500], flush=True)
assert tr['kept'] is True and rec['ok'] is True and rec['verdict'] == 'findings' and 'NOT VERIFIED' in rec['why'] and farm(run) == {sid: v + 're1' for sid, v in went.items()}, (tr['why'], rec)
mine = sorted(x['id'] for x in led.values() if x['source'] == 'reopen')
named = sorted(f['result'] for f in rec['findings'])
more = sorted(rec.get('left_by_round') or [])
print('quiet, the ledger:', mine, '| named by the record:', named, '| asked by the round and not named by the record:', more, flush=True)
assert rec['findings'] and sorted(rec['left']) == mine and len(mine) == len(named) + len(more), (mine, rec['left'], named, more)
assert named == sorted(r['result'] for r in rec['listed'] if r['state'] == 'unverified' and not r.get('set_aside')), rec
# whoever the round asked and got no answer from is a finding: the authors of the shots' modules and of other work (the record names
# them), and an author from whose work a module descends (its finding is the shot's), whether or not the record names it
quiet = {'task:' + a['of']: sid for sid, a in tr['asked'].items()}
quiet.update({rid: (o.get('shots') or [None])[0] for rid, o in tr['others'].items()})
assert all(not a.get('answer') for a in list(tr['asked'].values()) + list(tr['others'].values())) and [o for o in tr['others'].values() if o['kind'] == 'module'], tr['others']
assert mine == sorted('reopen:%s:carried_%s' % (sid or '-', rid[5:]) for rid, sid in quiet.items()), (mine, quiet)
assert set(named) <= set(quiet) and more == sorted('reopen:%s:carried_%s' % (sid or '-', rid[5:]) for rid, sid in quiet.items() if rid not in named), (named, more, quiet)
# whom the record itself would ask (with the authors from whose work a module descends, where the module names them by themselves)
# gave no answer, every one; and each is a finding: by the record's name, or, where the record has no row of it, by `left_by_round`
fall = sorted(rid for rid in quiet if rid not in named)
assert sorted(rec['to_ask']['no_answer']) == sorted(rec['to_ask']['names']) and set(named) <= set(rec['to_ask']['names']) <= set(named) | set(fall), (rec['to_ask'], named, fall)
# AN ORIGIN THAT GAVE NO ANSWER (the candidate a fix was made from): the gate records "asked, no answer" through the record's one door;
# where that door keeps it (a lock that a program made from the work that descends from it holds its check for the data in use, and
# the origin was given the data itself) the record names the origin from then on, by name, as any author kept unverified; where the
# door writes nothing the record has no row of it and `left_by_round` is the finding. THE FALLBACK STAYS: never both, never neither
g = deps.graph(run)
for rid, o in sorted(tr['others'].items()):
    if o['kind'] != 'module' or o['use'] != 'origin':
        continue
    door = door_keeps(g, rid, o, went)
    row = next((r for r in rec['listed'] if r['result'] == rid), None)
    print('quiet, the origin %s: the record\'s door %s; named by %s' % (rid, 'keeps it (checked by the lock of %s that goes on)' % ', '.join(o['shots']) if door else
                                                                       'writes nothing for it', 'the record (unverified, by %s)' % row['by'] if rid in named else '`left_by_round`'), flush=True)
    assert (rid in named) == door and (rid in fall) == (not door), (rid, door, named, fall)
    assert not door or (row['state'] == 'unverified' and row['by'] == 'reopen/r1' and 'gave no answer when the round asked again (%s' % o['task'] in row['why']), row
for f in rec['findings']:
    row = next(r for r in rec['listed'] if r['result'] == f['result'])
    it = led[row['left']]
    assert it['state'] == 'left' and it['by'] == 'reopen' and it['open_reason']['class'] == 'unverified' and it['reopen_carried']['record_says'] == f['says'], it
    assert it['id'].endswith(':carried_' + f['result'][5:]) and it['reopen_carried']['data_from'] == 1 and it['reopen_carried']['data_to'] == 2, it
assert all(led[i]['state'] == 'left' and led[i]['open_reason']['class'] == 'unverified' for i in mine), [led[i] for i in mine]
# the film's delivery record names every one of them, each ONCE, and not as a lack of its own (the ledger's end says what stays
# open: `lacks.closure`, one sentence, cut at 900 characters): the ids stand, complete, in ONE entry beside lacks: the dependency
# record's own entry `stale` where that module writes one for a gate that checked the record, else the stage's entry
# `reopen_carried`; never in both, never in neither. With nobody answering there is no statement to list
told = rj(run / 'film/delivery.json')
print('quiet, the delivery record, lacks:', json.dumps(told['lacks'], default=str)[:3000], flush=True)
print('quiet, the delivery record, the entry `stale` beside lacks:', json.dumps(told.get('stale'), default=str)[:3000], flush=True)
said, lack, ids = carried_places(run)
print('quiet, delivery: the %d finding(s) of the round are named: %d in the entry `stale`, %d in the entry `reopen_carried`' % (len(ids), len(said), len(lack)), flush=True)
assert ids == mine and rec['checked'], (ids, mine)
assert not said or (said == sorted(rec['left']) and told['stale'].get('told_by') == 'gate' and 'reopen_carried' not in told), \
    ('the record\'s entry does not hold every finding the gate left', said, rec['left'])
gone = told.get('reopen_carried') or {}
assert not lack or (gone['told_by'] == 'reopen' and 'NOT VERIFIED' in gone['what'] and all(x['data_from'] == 1 and x['data_to'] == 2 and x['session'] and x['unasked'] for x in gone['items'])), gone
assert 'reopen_statements' not in told['lacks'], ('a statement is listed in a scene in which no author answered', told['lacks'].get('reopen_statements'))
# the scene's LAST LINE counts the matter once: one thing lacking (what the ledger's end says stays open: the seven), and no second
# sentence about the same authors from the round or from the dependency record; no id stands in it twice
count, line = last_line(run)
print('quiet, the scene\'s last line:', line[-2600:], flush=True)
assert sorted(told['lacks']) == ['closure'] and count == 1, ('the scene says the matter more than once', sorted(told['lacks']), line)
assert line.count('%d findings of the checks stay open at the end of the scene' % len(mine)) == 1 and all(line.count(i) <= 1 for i in mine), line
print('quiet      no author answered: kept; verdict findings; %d finding(s) in the ledger and, each by its id and each once, in the delivery record (%s: %s)'
      % (len(mine), 'the record\'s entry `stale`' if said else 'the entry `reopen_carried`', ', '.join(mine)), flush=True)

run = base / 'origin'
pin = untouched(run)
re_, went, led, t = st(run, '5-reopen'), going(run), ledger(run), journal(run)
tr, = re_['trials']
deep, a = tr['depends'], tr['asked']['S1']
said = {rid: o for rid, o in tr['others'].items() if o.get('answer') == 'depends'}
assert said and all(o['kind'] == 'module' and o['shots'] == ['S1'] and 'camera cuts in' in o['statement'] for o in said.values()), tr['others']
assert a['answer'] == 'nothing depends' and deep == dict(shots=['S1'], others=[]) and tr['kept'] is False and tr['locks'] == {}, (a, deep, tr['why'])
assert 'the module of S1 depends on what changed and was not written again in this round' in tr['why'] and 'from whose work the module descends' in tr['why'], tr['why']
assert 'needs a round of the set' not in tr['why'] and 'did not write the module again: nothing depends' in tr['why'], tr['why']
assert not [x for x in t if (x.startswith('lock_') and x.endswith('re1')) or x.startswith('reopencheck')], 'a lock or a seat after an author said that the module depends'
it = led[ITEM]
assert re_['shots'] == {} and re_['data'] == dict(version=1, pin=pin) and farm(run) == went and not (run / 'reopen' / 'gate.json').exists(), re_['shots']
assert it['state'] == 'left' and it['by'] == 'reopen' and it['open_reason']['class'] == 'upstream_refused' and it['open_reason']['needs'] == ['data'], it
print('origin     %s (asked as %s) say that the module of S1 as it goes on depends on what changed; the author of S1 in the round did not write it again: '
      'not kept, the earlier data stays, %s is left as a shot\'s module is (%s)' % (', '.join(sorted(said)), ', '.join(o['task'] for o in said.values()), ITEM, it['open_reason']['class']),
      flush=True)

run = base / 'rewrote'
re_, went, led, t = st(run, '5-reopen'), going(run), ledger(run), journal(run)
tr, = re_['trials']
d, a, v = tr['deps'], tr['asked']['S1'], went['S1']
rec = rj(run / 'reopen' / 'gate.json')
print('rewrote, the round\'s authors:', json.dumps({k: x for k, x in d.items() if k != 'parts'}, default=str)[:1200], flush=True)
print('rewrote, the gate:', json.dumps({k: rec.get(k) for k in ('ok', 'verdict', 'why', 'left', 'to_ask', 'findings', 'failing')}, default=str)[:2500], flush=True)
said = {rid: o for rid, o in tr['others'].items() if o.get('answer') == 'depends'}
assert said and all(o['kind'] == 'module' and o['shots'] == ['S1'] for o in said.values()) and 'depends' not in tr, (tr['others'], tr.get('depends'))
assert a['answer'] == 'changed' and a['of'] == v and tr['kept'] is True and 'worse' not in tr and d['left'] == [], (a, tr['why'], d)
assert 'task:' + v in d['rewritten'] and set(said) <= set(d['rewritten']) and 'task:' + v not in d['stated'], d
assert farm(run) == {sid: x + 're1' for sid, x in went.items()} and led[ITEM]['state'] == 'repair', farm(run)
assert rec['ok'] is True and rec['verdict'] in PASSES and rec['findings'] == [] and rec['left'] == [] and rec['failing'] == [], rec
assert not [x for x in led.values() if x['source'] == 'reopen'], 'a finding says that the work of a session goes on as it was written, and its module was written again'
rows = {x['session']: x for x in rj(run / 'film/delivery.json')['lacks']['reopen_statements']['items']}
assert rows['task:' + v]['answer'] == 'changed' and rows['task:' + v]['asked'] == 'reask1_S1' and 'changed the module' in rows['task:' + v]['says'], rows
assert all(rows[rid]['answer'] == 'rewritten' and rows[rid]['asked'] == o['task'] and 'written again in the round by reask1_S1' in rows[rid]['says'] for rid, o in said.items()), rows
# a session whose module was written again is kept on what the record knows two grounds for: the statement. The record of this tree
# may name such a session or not (nothing that goes on is made from its bytes any more): where it does, the ground is the statement
kept = {r['result']: r for r in rec['listed'] if r['state'] == 'carried' and (r.get('asked') or {}).get('answer') in ('changed', 'rewritten')}
print('rewrote, kept by the record on the answers changed / rewritten:', sorted(kept), '| listed at delivery:', sorted(rows), flush=True)
assert set(kept) <= set(['task:' + v] + list(said)) and all(r.get('ground') == 'statement' for r in kept.values()), (kept, said)
assert set(['task:' + v] + list(said)) <= set(rows), ('the delivery record does not list a session whose module was written again', sorted(rows))
# what makes the module that was written again trustworthy is not the statement: beside each of these statements the round's own
# checks on the kept version are named, and the close look at the whole new lock is among them, made, and a file of the run
look = 'closure/S1/second_%s.json'
for x in [rows[rid] for rid in ['task:' + v] + list(said)] + list(kept.values()):
    c = x['checks']
    assert c == dict(record='reopen/r1/round.json', key='result.checked', shots=['S1']), c
    seen = rj(run / c['record'])['result']['checked']
    assert seen['locks']['S1']['lock'] == v + 're1' and seen['items'][ITEM]['outcome'] == 'cured' and seen['items'][ITEM]['by'], seen
    assert seen['look']['S1'] and (run / seen['look']['S1']).is_file() and v + 're1' in seen['look']['S1'], ('no close look beside the statement of a module written again', seen)
assert ITEM not in json.dumps(rj(run / 'film/delivery.json')['lacks']), 'a finding that was cured is named among what the film lacks'
assert all('checks' not in (r.get('statement') or {}) and set(r['asked']) == {'task', 'answer', 'statement'} for r in kept.values()), kept
# the twin of `lostfix`: the version of S1 that goes on was made from a fix that does not go on itself (closure "act": a second
# round of fixing). The author of that fix IS asked: the module that goes on descends from its work
assert v != 'S1fix' and v.startswith('S1fix') and (run / 'tasks' / 'lock_S1fix.json').is_file(), ('S1 did not go through a second round of fixing: the scene does not test that', went)
o = tr['others'].get('task:S1fix') or {}
assert o.get('kind') == 'module' and o.get('shots') == ['S1'] and o['task'] == 'reask1_S1fix' and o['task'] in t and 'task:S1fix' not in (tr.get('shown_only') or []), (o, tr.get('shown_only'))
print('rewrote, not asked (their result does not go on):', tr.get('shown_only'), flush=True)
print('rewrote    %s say that the module of S1 depends on what changed; the author of S1 in the round changed it (%s); the lock was made from the changed '
      'module and the close look compared it; kept; the gate holds; the delivery record lists them with the answers "changed" and "rewritten"'
      % (', '.join(sorted(said)), ', '.join(a['modules'])), flush=True)

run = base / 'needsset'
pin = untouched(run)
re_, went, led, t = st(run, '5-reopen'), going(run), ledger(run), journal(run)
tr, = re_['trials']
deep = tr['depends']
assert tr['kept'] is False and deep['shots'] == [] and deep['others'] and 'needs a round of the set' in tr['why'] and tr['locks'] == {}, (tr['why'], deep)
assert all(tr['others'][rid]['answer'] == 'depends' and 'height of the stand' in tr['others'][rid]['statement'] for rid in deep['others']), tr['others']
assert not [x for x in t if (x.startswith('lock_') and x.endswith('re1')) or x.startswith('reopencheck')], 'a lock or a seat after an author said that its work depends'
it = led[ITEM]
assert re_['shots'] == {} and re_['data'] == dict(version=1, pin=pin) and farm(run) == went and not (run / 'reopen' / 'gate.json').exists(), re_['shots']
assert it['state'] == 'left' and it['by'] == 'reopen' and it['open_reason']['class'] == 'upstream_not_offered' and it['open_reason']['needs'] == ['data', 'set'], it
assert 'needs a round of the set' in it['why'] and it['reopen']['decision'] == 'reverted', it['why']
print('needsset   %d author(s) of other work say it depends on what changed (%s): the round is not kept, the earlier data stays, %s is left: needs a round '
      'of the set' % (len(deep['others']), ', '.join(deep['others']), ITEM), flush=True)

run = base / 'bothways'
pin = untouched(run)
re_, went, led, t = st(run, '5-reopen'), going(run), ledger(run), journal(run)
tr, = re_['trials']
g = deps.graph(run)
lock = g.current('lock:' + went['S1'])
helper = run / 's' / went['S1'] / 'work' / 'out' / 'shot_s1_stand.py'
print('bothways, the lock of S1 is made from:', json.dumps([[e['id'], e.get('basis')] for e in lock['from']])[:1200], flush=True)
print('bothways, asked beside the authors of the shots:', json.dumps({rid: [a['kind'], a.get('shots'), a.get('answer')] for rid, a in sorted(tr['others'].items())}), flush=True)
said = {rid: o for rid, o in tr['others'].items() if o.get('answer') == 'depends'}
assert helper.is_file() and len(said) == 1, ('one author made the bytes of the helper module', sorted(said), helper.is_file())
(rid, o), = said.items()
# the record reaches that author from the lock of S1 itself, by a link it is sure of, through authors' results alone (as it reaches the
# author of a shot's module) AND behind the set: by the rule (Reopen.origins) such an author is of the kind "work"
direct = [e for e in lock['from'] if e['id'] == rid and e.get('basis') in reopen.SURE]
behind, todo = set(), ['set']
while todo:
    x = todo.pop()
    if x not in behind:
        behind.add(x)
        todo += [e['id'] for e in (g.current(x) or {}).get('from') or []]
assert direct and rid in behind, ('the record of this scene does not reach the author both ways: the scene does not test that', rid, direct, rid in behind)
assert o['kind'] == 'work' and 'shots' not in o and 'width of the stand' in o['statement'], o
deep = tr['depends']
assert deep == dict(shots=[], others=[rid]) and tr['kept'] is False and tr['locks'] == {} and 'needs a round of the set' in tr['why'], (deep, tr['why'])
assert 'the module of S1 depends on what changed' not in tr['why'], ('an author behind the set was given the consequence of a shot\'s module', tr['why'])
assert not [x for x in t if (x.startswith('lock_') and x.endswith('re1')) or x.startswith('reopencheck')], 'a lock or a seat after an author said that its work depends'
it = led[ITEM]
assert re_['shots'] == {} and re_['data'] == dict(version=1, pin=pin) and farm(run) == went and not (run / 'reopen' / 'gate.json').exists(), re_['shots']
assert it['state'] == 'left' and it['by'] == 'reopen' and it['open_reason']['class'] == 'upstream_not_offered' and it['open_reason']['needs'] == ['data', 'set'], it
print('bothways   %s made bytes that are a helper module of S1 and a module of the set: asked as an author of other work (%s), it says DEPENDS: not kept, '
      'needs a round of the set; %s is left (%s)' % (rid, o['task'], ITEM, it['open_reason']['class']), flush=True)

run = base / 'unexplained'
pin = untouched(run)
re_, went, led, t = st(run, '5-reopen'), going(run), ledger(run), journal(run)
tr, = re_['trials']
print('unexplained, the round:', json.dumps({k: tr.get(k) for k in ('kept', 'why', 'unexplained', 'shown_only')}, default=str)[:1500], flush=True)
assert tr['kept'] is False and tr['unexplained'] and all(u is None for u in tr['unexplained'].values()) and tr['locks'] == {}, (tr['why'], tr.get('unexplained'))
assert 'nobody is asked again on a guess' in tr['why'] and all(rid in tr['why'] for rid in sorted(tr['unexplained'])[:8]), tr['why']
# an author from whose work a module descends is explained by the way from the lock, whatever the record says of its use: it is not
# among them; nobody was asked, no lock and no seat followed
assert not [rid for rid, o in (tr.get('others') or {}).items() if o['kind'] != 'module'] and not set(tr.get('others') or {}) & set(tr['unexplained']), tr.get('others')
assert not [x for x in t if x.startswith('reask') or (x.startswith('lock_') and x.endswith('re1')) or x.startswith('reopencheck')], 'a session, a lock or a seat in a round that was refused'
it = led[ITEM]
assert re_['shots'] == {} and re_['data'] == dict(version=1, pin=pin) and farm(run) == went and not (run / 'reopen' / 'gate.json').exists(), re_['shots']
assert it['state'] == 'left' and it['by'] == 'reopen' and it['open_reason']['class'] == 'unverified' and 'nobody is asked again on a guess' in it['why'], it
print('unexplained  the record names %d author(s) and does not say what their work is to the film (%s): no kind is guessed, nobody is asked, the round is '
      'refused and says so; %s is left (%s)' % (len(tr['unexplained']), ', '.join(sorted(tr['unexplained'])), ITEM, it['open_reason']['class']), flush=True)

run = base / 'lostfix'
re_, went, led, t = st(run, '5-reopen'), going(run), ledger(run), journal(run)
tr, = re_['trials']
rec = rj(run / 'reopen' / 'gate.json')
print('lostfix, what goes on:', went, '| not asked:', tr.get('shown_only'), '| asked:', sorted(a['task'] for a in list(tr['asked'].values()) + list((tr.get('others') or {}).values())), flush=True)
print('lostfix, the gate:', json.dumps({k: rec.get(k) for k in ('ok', 'verdict', 'why', 'left', 'to_ask', 'set_aside', 'record')}, default=str)[:2500], flush=True)
assert went['S2'] != 'S2fix' and (run / 'tasks' / 'lock_S2fix.json').is_file() and went['S1'] == 'S1fix', ('the fix of S2 was kept, or was never made: the scene does not test that', went)
# the author of the fix that was not kept wrote with the earlier version in view, and the record knows it (the judges of the fix were
# shown its lock): its result does not go on. Nobody asks it, nothing is decided about it, it is no reason not to keep the round
assert 'task:S2fix' in (tr.get('shown_only') or []), ('the record of this scene does not name the author of the fix that was not kept: the scene does not test that', tr.get('shown_only'))
assert 'task:S2fix' not in (tr.get('others') or {}) and 'reask1_S2fix' not in t and tr['asked']['S2']['of'] == went['S2'], (tr.get('others'), tr['asked'])
d = tr['deps']
assert tr['kept'] is True and d['left'] == [] and 'task:S2fix' not in d['stated'] + d['rewritten'] + d['by_program'] + [c['result'] for c in d['carry']], (tr['why'], d)
assert farm(run) == {sid: x + 're1' for sid, x in went.items()} and led[ITEM]['state'] == 'repair', (farm(run), led[ITEM])
assert rec['ok'] is True and rec['verdict'] in PASSES and rec['findings'] == [] and rec['left'] == [] and rec['failing'] == [], rec
assert 'task:S2fix' not in rec['to_ask']['names'] + rec['to_ask']['no_answer'] and not [x for x in led.values() if x['source'] == 'reopen'], (rec['to_ask'], sorted(led))
lacks = (rj(run / 'film/delivery.json') or {}).get('lacks', {})
assert 'task:S2fix' not in json.dumps(lacks.get('reopen_statements')) and 'reopen_carried' not in rj(run / 'film/delivery.json') and 'reopen_gate' not in lacks, sorted(lacks)
print('lostfix    the fix of S2 was not kept (%s goes on): its author is not asked, is no finding and no reason: the round is kept on its checks, the gate '
      'holds, %s is cured on %sre1' % (went['S2'], ITEM, went['S1']), flush=True)
# one fact, one place, over every scene of this test: each finding a kept round left for work that goes on without its author's
# answer is named in the film's delivery record exactly once (carried_places fails on both and on neither). And every round's
# record says which reading named the authors to ask: the dependency module's own field where it has one, else the stage's walk
where = {}
for name in ('both', 'quiet', 'needsset', 'origin', 'rewrote', 'bothways', 'unexplained', 'lostfix'):
    said, lack, ids = carried_places(base / name)
    where[name] = dict(carried=len(ids), stale_entry=len(said), reopen_carried=len(lack))
    if name != 'unexplained':                        # (there the record was made to say nothing of anybody's use, and nobody was asked)
        where[name]['not_asked'] = who_goes_on(name)
    for x in st(base / name, '5-reopen')['trials']:
        assert x.get('reading') == ('record' if reopen.says_who(deps) else 'walk'), (name, x.get('reading'))
print('carried findings, where the delivery record names them (each once):', json.dumps(where), '| reading:', 'record' if reopen.says_who(deps) else 'walk', flush=True)
assert sum(x['carried'] for x in where.values()), 'no scene of this test left a carried finding: the rule was not tested'
print('reopen_gate ok')
