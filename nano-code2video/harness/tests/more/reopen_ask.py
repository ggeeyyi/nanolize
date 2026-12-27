# Copyright (c) 2026 NVIDIA CORPORATION & AFFILIATES. All rights reserved.
# SPDX-License-Identifier: Apache-2.0

"""Before a reopen round makes the locks again, the author of each shot's module is asked again on the new version
(lanework/reopen.py: Reopen.ask, roles/REOPEN_ASK.md; config `reopen_ask`, on with the rounds). The module was
written with the earlier version of the data in view: what its author typed in from what it saw follows no data.
Whole scenes with stand-in sessions (_scene.py, _reopen_scene.py), side by side.

  asked       every author answers "nothing depends" (the tree's stand-in session): one session per shot that is
              locked again, before its lock; the locks are made from the unchanged modules; the round is kept; the
              answer is in the round's record as the author's statement; no finding is left for it; the film's
              delivery record lists each module that goes on on its author's statement, as a statement
  none        the authors hand in no answer: the round is kept (the finding of its order was cured), the modules go
              on as they were, and one finding per module is left at delivery, saying that its author did not
              answer for it on the new version
  off         `reopen_ask: false`: no session is started; the same findings, saying that the key is off
  broken      the author of S1 says it changed its module and hands in one that does not compile: by its own
              word the module depends on what changed, and the round has no module to lock: not kept, the earlier
              version of the data stays, the finding of the order is left with that
  depends     the author of S1 says a value in its module depends on what changed and changes nothing: the same
  changed     the author of S1 changes its module, in a scene without a look at a whole new lock (closure "report"):
              the lock is made from the changed module and nothing can verify the change: the round is not kept,
              the earlier version of the data stays, the finding of the order is left as unverified
  actchanged  the same with closure "act": the lock is made from the changed module, the close look compares it
              with the lock before, nothing came out worse: kept, and the changed module goes to the farm
  asklate     T24: the session of the author of S1 ends AFTER the clock of the stage (the stand-in sleeps where it
              is started until the clock is over; `reopen_min` 1.5), with its line NOTHING DEPENDS written: that is
              no answer ("its session gave no answer by the deadline"), nothing of it is read into the round's
              record; the author of S2 is not started (out of time); the round is not kept"""
import json

from _revise import root, rj
from _reopen import ITEM, scenes, ended, journal, st, ledger, going, farm, round_tasks, untouched, carried_places, last_line

import c2vtree  # noqa: E402,F401
import reopen   # noqa: E402  (the words of the delivery record are the program's: STATEMENT, WRITTEN_AGAIN)

base = root('reopen_ask')
LIMIT = 'a round that needs a module written again cannot be kept in this run'      # reopen.limits(): said at the start of a run without closure "act"
ONE = dict(reopen_rounds=1)
ACT = dict(ONE, closure='act', fable=True, checks_for='all', election_short=False, inject=['tagged'])
JOBS = dict(asked=dict(config=ONE), none=dict(config=ONE, case='asknone'), off=dict(config=dict(ONE, reopen_ask=False)), broken=dict(config=ONE, case='askbroken'),
            depends=dict(config=ONE, case='askdepends'), changed=dict(config=ONE, case='askchange'), actchanged=dict(config=ACT, case='askchange'),
            asklate=dict(config=dict(ONE, reopen_min=1.5), case='asklate'))
got = scenes({n: (base / n, kw) for n, kw in JOBS.items()}, width=8)
for n in JOBS:
    ended(base / n, *got[n])
print('%d scenes ended' % len(JOBS), flush=True)


def module(run, task, sid, where='inputs/out'):
    return (run / 's' / task / where / ('shot_%s.py' % sid.lower())).read_bytes()


def read(n):
    run = base / n
    re_ = st(run, '5-reopen')
    tr, = re_['trials']
    return run, journal(run), re_, tr, going(run), ledger(run)


def carried(led):
    return sorted(x['id'] for x in led.values() if x['source'] == 'reopen')


run, t, re_, tr, went, led = read('asked')
asks = sorted(n for n in t if n.startswith('reask'))
assert tr['kept'] is True and sorted(tr['asked']) == sorted(tr['locks']) == sorted(went) and asks == ['reask1_%s' % sid for sid in sorted(went)], (tr['why'], tr['asked'], asks)
for sid, v in went.items():
    a = tr['asked'][sid]
    assert a['task'] == 'reask1_' + sid and a['of'] == v and a['answer'] == 'nothing depends' and 'stand-in' in a['statement'] and 'why' not in a, a
    assert t[a['task']]['born'] <= t['lock_%sre1' % v]['born'], 'the lock was made before its author was asked'
    assert module(run, 'lock_%sre1' % v, sid) == module(run, 'lock_' + v, sid), 'an author who changed nothing: the module of the version before'
    assert rj(run / 'reopen' / 'asked' / (a['task'] + '.json'))['result'] == a
assert carried(led) == [] and re_['unasked'] == [] and led[ITEM]['state'] == 'repair' and farm(run) == {sid: v + 're1' for sid, v in went.items()}, carried(led)
told = rj(run / 'film/delivery.json')
assert 'carried_' not in json.dumps(told)
said = told['lacks']['reopen_statements']
assert reopen.STATEMENT in said['what'] and len(said['items']) == len(went), said
for row in said['items']:
    a = tr['asked'][row['shot']]
    assert row['asked'] == a['task'] and row['says'] == a['statement'] and row['data_from'] == 1 and row['data_to'] == 2 and row['record'] == 'reopen/asked/%s.json' % a['task'], row
    assert row['session'].startswith('task:') and (run / 's' / row['session'][5:]).is_dir(), row
print('asked      %s answered "nothing depends" before the locks were made again; kept; the statements are in the round\'s record and in the film\'s delivery '
      'record, as statements; no finding is left' % ', '.join(asks), flush=True)

WHY = dict(none='wrote no line NOTHING DEPENDS', off='reopen_ask is off')
for n, words in WHY.items():
    run, t, re_, tr, went, led = read(n)
    quiet = sorted(went)
    assert 'reopen_statements' not in rj(run / 'film/delivery.json')['lacks'], n
    assert tr['kept'] is True and led[ITEM]['state'] == 'repair' and farm(run) == {sid: v + 're1' for sid, v in went.items()}, (n, tr['why'])
    assert (n == 'off') == (not [x for x in t if x.startswith('reask')]), (n, sorted(x for x in t if x.startswith('reask')))
    ids = carried(led)
    assert len(ids) == len(quiet) and re_['unasked'] == ids and sorted(led[i]['shot'] for i in ids) == quiet, (n, ids)
    # the delivery record names each of them, by the ledger's id, exactly once and not as a lack of its own: where the gate before
    # the farm did not check the dependency record (this scene has none, or config deps is off) in the stage's entry
    # `reopen_carried`, beside lacks
    said, lack, every = carried_places(run)
    told = rj(run / 'film/delivery.json')
    gone = told.get('reopen_carried') or {}
    assert every == ids and (lack == ids or rj(run / 'reopen' / 'gate.json').get('checked')), (n, said, lack, ids)
    assert not lack or (gone['told_by'] == 'reopen' and 'NOT VERIFIED' in gone['what'] and all(words in x['unasked'] for x in gone['items'])), (n, gone)
    # the scene's LAST LINE counts the matter once: what stays open is said by the ledger's end, in one sentence; the entry beside
    # lacks adds no sentence, and no id stands in the line twice
    count, line = last_line(run)
    print('%-10s the scene\'s last line: %s' % (n, line[-2200:]), flush=True)
    assert count == len(told['lacks']) and line.count('findings of the checks stay open at the end of the scene') == 1, (n, sorted(told['lacks']), line)
    assert all(line.count(i) <= 1 for i in ids) and 'gave no answer when asked again, or were not asked' not in line, (n, line)
    for sid in sorted(went):
        a, v = tr['asked'][sid], went[sid]
        assert module(run, 'lock_%sre1' % v, sid) == module(run, 'lock_' + v, sid), (n, 'the module that goes on is not the one of the version before')
        if sid not in quiet:
            assert a['answer'] == 'nothing depends', a
            continue
        assert a['answer'] is None and words in a['why'], (n, a)
        it, = [led[i] for i in ids if led[i]['shot'] == sid]
        assert it['id'].startswith('reopen:%s:carried_' % sid) and it['state'] == 'left' and it['by'] == 'reopen' and it['version'] == v + 're1', it
        assert it['open_reason']['class'] == 'unverified' and words in it['why'] and 'did not answer for it on the new version' in it['why'], it['why']
        assert it['reopen_carried']['asked'] is None and it['reopen_carried']['data_from'] == 1 and it['reopen_carried']['data_to'] == 2 and it['reopen_carried']['round'] == 1, it['reopen_carried']
        assert 'version 1 of the data in view' in it['text'] and 'version 2' in it['text'], it['text']
        assert it['id'] in json.dumps(rj(run / 'film/delivery.json')), (n, 'the film\'s delivery record does not name the finding')
    print('%-10s kept; %d module(s) went on without their author\'s answer (%s): left at delivery as %s' % (n, len(quiet), words, ', '.join(ids)), flush=True)

for n, words in dict(broken='does not compile', depends='handed in the module as it was given').items():
    run, t, re_, tr, went, led = read(n)
    pin = untouched(run)
    a = tr['asked']['S1']
    assert a['answer'] == 'depends' and words in a['why'] and a['statement'] and tr['depends'] == dict(shots=['S1'], others=[]), (n, a, tr.get('depends'))
    assert tr['kept'] is False and 'the module of S1 depends on what changed and was not written again in this round' in tr['why'] and tr['locks'] == {}, (n, tr['why'], tr['locks'])
    assert not [x for x in t if x.startswith('lock_') and x.endswith('re1')] and not [x for x in t if x.startswith('reopencheck')], (n, 'a lock or a seat after the author said depends')
    assert re_['shots'] == {} and re_['data'] == dict(version=1, pin=pin) and farm(run) == went and carried(led) == [] and re_['unasked'] == [], (n, re_['shots'])
    it = led[ITEM]
    assert it['state'] == 'left' and it['by'] == 'reopen' and it['open_reason']['class'] == 'upstream_refused' and it['reopen']['decision'] == 'reverted' and words in it['why'], (n, it)
    print('%-10s the author of S1 says its module depends on what changed (%s) and the round has no module to lock: not kept, the earlier version stays, '
          '%s is left with that' % (n, words, ITEM), flush=True)

run, t, re_, tr, went, led = read('changed')
pin = untouched(run)
a, v = tr['asked']['S1'], went['S1']
assert a['answer'] == 'changed' and a['modules'] == ['shot_s1.py'] and 'exposure' in a['statement'] and tr['asked']['S2']['answer'] == 'nothing depends', tr['asked']
new = module(run, 'reask1_S1', 'S1', 'work/out')
assert module(run, 'lock_%sre1' % v, 'S1') == new != module(run, 'lock_' + v, 'S1'), 'the trial lock was not made from the module its author handed in'
assert tr['kept'] is False and 'changed the module (shot_s1.py)' in tr['why'] and 'looks at the new lock as a whole' in tr['why'], tr['why']
assert re_['shots'] == {} and re_['data'] == dict(version=1, pin=pin) and farm(run) == went and carried(led) == [] and re_['unasked'] == [], (re_['shots'], carried(led))
it = led[ITEM]
assert it['state'] == 'left' and it['by'] == 'reopen' and it['open_reason']['class'] == 'unverified' and it['reopen']['decision'] == 'reverted', it
assert tr['checks'][ITEM]['outcome'] == 'cured', 'the seats were asked before the change was found unverified'
# what a cure needs, for whoever reads the delivery: the data, and a look at the whole new lock, which this run does not have; the
# key that would have let the round be kept is named, and the run said so once at its start (a line in the log, no refusal)
assert it['open_reason']['needs'] == ['data', 'close_look'] and it['open_reason']['config'] == dict(closure='act') and tr['unseen'] == ['S1'], (it['open_reason'], tr.get('unseen'))
assert 'nothing in this scene looks at the new lock as a whole (the close look of closure "act"): the change is not verified' in it['why'], it['why']
assert (run / 'sched.log').read_text().count(LIMIT) == 1, 'the run did not say once, at its start, that a round with a module written again cannot be kept'
assert LIMIT not in (base / 'off' / 'sched.log').read_text(), 'a run that asks no author again says what a round with a module written again needs'
print('changed    the author of S1 changed its module; the trial lock was made from it; nothing looks at a whole new lock in this scene: not kept, '
      'the earlier version stays, %s is left as unverified' % ITEM, flush=True)

run, t, re_, tr, went, led = read('actchanged')
a, v = tr['asked']['S1'], went['S1']
looks = sorted(n for n in t if n.startswith('close_%sre1_' % v))
assert v == 'S1fix2' and a['answer'] == 'changed' and a['of'] == v and tr['kept'] is True and 'worse' not in tr and looks, (v, a, tr['why'], looks)
new = module(run, 'reask1_S1', 'S1', 'work/out')
assert module(run, 'lock_%sre1' % v, 'S1') == new != module(run, 'lock_' + v, 'S1')
assert farm(run) == {sid: x + 're1' for sid, x in went.items()} and re_['final']['S1']['version'] == v + 're1' and led[ITEM]['state'] == 'repair', farm(run)
assert rj(run / 'data/choice.json')['version'] == 2 and carried(led) == [] and re_['unasked'] == [], carried(led)
said = rj(run / 'film/delivery.json')['lacks']['reopen_statements']
rows = {x['shot']: x for x in said['items']}
assert sorted(rows) == sorted(went) and rows['S1']['answer'] == 'changed' and rows['S1']['session'] == 'task:' + v and rows['S1']['asked'] == 'reask1_S1', said
assert 'changed the module and handed it in for the new version (shot_s1.py)' in rows['S1']['says'] and rows['S2']['answer'] == 'nothing depends', rows
assert reopen.WRITTEN_AGAIN in said['what'] and reopen.STATEMENT in said['what'], said['what']
# beside the statement, never in its place: what the round itself checked on the version it kept; for the module that was written
# again the close look at the whole new lock is among it, and is a file of the run
c = rows['S1']['checks']
assert c == dict(record='reopen/r1/round.json', key='result.checked', shots=['S1']), c      # (a pointer: the round's record by path and key)
seen = rj(run / c['record'])['result']['checked']
assert seen['locks']['S1']['lock'] == v + 're1' and seen['items'][ITEM]['outcome'] == 'cured' and seen['items'][ITEM]['by'], seen
assert ITEM not in json.dumps(rj(run / 'film/delivery.json')['lacks']), 'a finding that was cured is named among what the film lacks'
assert seen['look']['S1'] and (run / seen['look']['S1']).is_file() and 'neither stands for the other' in said['what'], (seen, said['what'])
assert LIMIT not in (run / 'sched.log').read_text(), 'a run with closure "act" says that no round with a module written again can be kept'
late = [n for n in t if n.startswith('lk_') and t[n]['born'] >= re_['_end']]
assert late and all(module(run, n, 'S1') == new for n in late if (run / 's' / n / 'inputs/out/shot_s1.py').is_file()), 'a finish after the round was given another module than the one that was locked'
print('actchanged closure "act": the lock was made from the changed module, %d judge(s) of the close look compared it with the lock before, nothing came out worse: '
      'kept; the farm and %d finish(es) take the changed module' % (len(looks), len(late)), flush=True)

# T24. An answer that comes after the clock of the stage is no answer
run, t, re_, tr, went, led = read('asklate')
started = sorted(n for n in t if n.startswith('reask'))
# (the scene's own case first: ONE author was started inside the clock, its session ended well AFTER the clock, and it left its line NOTHING DEPENDS)
assert len(started) == 1 and len(tr.get('asked') or {}) == 2, ('the scene did not make its case: one author started, the other not', started, sorted(tr.get('asked') or {}))
late, = [sid for sid, row in tr['asked'].items() if row['task'] == started[0]]
other, = [sid for sid in tr['asked'] if sid != late]
done, said = rj(run / 'q' / 'done' / (started[0] + '.json')) or {}, run / 's' / started[0] / 'work' / 'out' / reopen.ASK
assert t[started[0]]['born'] < re_['until'] < (done.get('end') or 0) and said.is_file() and 'NOTHING DEPENDS' in said.read_text(), (
    'the scene did not make its case: an author started inside the clock whose session ended after it with its answer written', t[started[0]]['born'], re_['until'], done.get('end'))
a = tr['asked']
assert a[late].get('why') == 'its session gave no answer by the deadline' and a[late].get('answer') is None and not a[late].get('statement') and not a[late].get('modules'), (
    'T24: the answer of a session that ended after the clock of the stage was read into the round\'s record', a[late])
assert a[other].get('why') == 'out of time' and a[other].get('answer') is None and not (run / 'reopen' / 'asked' / (started[0] + '.json')).exists(), (a[other], started)
assert tr['kept'] is False and re_['shots'] == {} and farm(run) == went and (led[ITEM]['state'], led[ITEM]['by']) == ('left', 'reopen'), (tr['why'], led[ITEM]['state'])
untouched(run)
print('asklate    T24: the author of %s ended after the clock of the stage with its line written: no answer by the deadline, nothing read; the author of %s not started; '
      'the round is not kept (%s): %s' % (late, other, led[ITEM]['open_reason']['class'], ' '.join(str(tr['why']).split())[:160]), flush=True)
print('reopen_ask ok')
