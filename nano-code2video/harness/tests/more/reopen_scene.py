# Copyright (c) 2026 NVIDIA CORPORATION & AFFILIATES. All rights reserved.
# SPDX-License-Identifier: Apache-2.0

"""The data of a scene is reopened for a finding of the review (config `reopen_rounds`, lanework/reopen.py), through
the whole scheduler on a CPU with stand-in sessions (_scene.py with the stand-ins of _reopen_scene.py: the fix
session of S1 leaves one problem of its review to the data, the session that reopens the simulation hands in other
data, the seats see the finding cured).

1. To the end: the stage 5-reopen runs between the fix stage and the finishes. One simulation session starts from
   the version in use; its program is run again by the scheduler and that run's data is the trial version; every
   lock that took the data is made again under a new name from the unchanged modules, the earlier locks are not
   touched; the seats look at the finding on the earlier and the new lock; the round is kept. The earlier version
   of the data stays (data/versions/v1), the choice says version 2 and its history, hand/ and set/ hold the new
   version, every task after the round was given it, the finishes and the farm are planned from the new locks, and
   the finding WAITS: the round's own seats close nothing. After the stage, seats that are not the round's (new
   sessions, tasks reopenclose1_*) are shown the version the finding was found in beside the new lock, asked
   whether it is cured there or still there, without a word of a cure; on their answer the finding is settled as
   repaired, with their record as its evidence and the round's own answer beside it.
2. Killed seven times inside and after the round and started again: no session, run, lock or seat of the round
   and no seat asked after it is made twice; the same version, the same locks, the same closing.
3. A stop inside the commit of a kept round (the choice is written, the files are not yet in their places; and the
   other way round): the next start finishes the commit, and the earlier version is still there.
4. redo.py: going back before the round of a scene whose data was reopened is refused with a sentence, nothing is
   changed; --from 6-farm plans the farm again from the same new locks and the same version.
5. The lock a kept round replaced stays as it was. A NEW file in its out folder (newfile1: the lock of a fix;
   newfile2: an elected candidate that went on), a write over its saved file (over2) or a file TAKEN AWAY from it
   (gone2) stops the scene before anything goes on, and the sentence names the lock and what was done to it.
   These four are written while the round's seats are asked, and the stage's hold after its record reads them
   (Reopen.after). latefile2: the new file is written LATER, when the first seat that is not the round's has
   answered: the stage's own hold has passed, the credit step is made, and the hold BEFORE THE FARM (Reopen.gate)
   stops the scene: no farm, no film."""
import json
import shutil
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import signal
import subprocess
import sys
import time

from _revise import tree, root, rj, events
from _reopen import ITEM, LABELLED, scene, scenes, chain, ended, journal, st, ledger, going, farm, round_tasks, close_tasks, credited, clock

import c2vtree  # noqa: E402,F401
import evidence  # noqa: E402
import simlane  # noqa: E402

base = root('reopen_scene')
ON = dict(reopen_rounds=1)


def state(run):
    """What a round decided, without the times."""
    re_ = st(run, '5-reopen')
    it = ledger(run)[ITEM]
    return dict(shots={sid: [r['name'], r['of'], r['round'], r['proof']] for sid, r in re_['shots'].items()}, cured=re_['cured'], pending=re_['pending'], data=re_['data'],
                choice={k: v for k, v in rj(run / 'data/choice.json').items() if k in ('chosen', 'pin', 'version')},
                item=[it['state'], it['by'], it['why'], it['evidence']['lock'], it['closing']['by'], it['closing']['answer']], farm=farm(run))


# ---------------------------------------------------------------- the scenes of parts 1 to 3, side by side
run, k = base / 'cured', base / 'killed'
LOCK, SEAT, CLOSE = 'lock_S1fixre1', 'reopencheck1_1_0', 'reopenclose1_1_0'      # (part 1 holds that these are the names)
KILLS = ['sim_re1', 'simrun_re1', LOCK, SEAT, 'before_5-reopen', CLOSE, 'before_5b-look']
WRITES = dict(newfile1='newfileS1', newfile2='newfileS2', over2='overS2', gone2='goneS2', latefile2='latefileS2')
with ThreadPoolExecutor(9) as pool:
    jobs = dict(cured=pool.submit(scene, run, ON), killed=pool.submit(chain, k, ON, KILLS),
                commit_a=pool.submit(chain, base / 'commit_a', ON, [SEAT, 'before_5-reopen']),
                commit_b=pool.submit(chain, base / 'commit_b', ON, [SEAT, 'before_5-reopen']),
                **{n: pool.submit(scene, base / n, ON, case=case) for n, case in WRITES.items()})
    made = {n: f.result() for n, f in jobs.items()}

# ---------------------------------------------------------------- 1. to the end
ended(run, *made['cured'])
t = journal(run)
build, fix, re_ = st(run, '2-build'), st(run, '5-fix'), st(run, '5-reopen')
first, choice, new = build['data'], rj(run / 'data/choice.json'), simlane.pinmap(run / 'data/chosen')
went = going(run)
assert sorted(went) == ['S1', 'S2'], went
locks = {sid: 'lock_%sre1' % v for sid, v in went.items()}
mine = round_tasks(t)
seats = [n for n in mine if n.startswith('reopencheck')]
asks = ['reask1_%s' % sid for sid in sorted(went)]      # (the author of each module that is locked again, asked before its lock: reopen_ask.py)
assert mine == sorted(['sim_re1', 'simrun_re1'] + list(locks.values()) + seats + asks) and seats and all(n.startswith('reopencheck1_1_') for n in seats), mine
assert locks['S1'] == LOCK and seats[0] == SEAT, (locks, seats)
assert t['sim_re1']['kind'] == 'codex' and t['sim_re1']['ngpu'] == 1 and t['sim_re1']['minutes'] == t['sim_a']['minutes'], t['sim_re1']
assert t['simrun_re1']['kind'] == 'cmd' and t['simrun_re1']['ngpu'] == 0 and t['simrun_re1']['cmd'] == t['simrun_a']['cmd'], 'the same run of the program as in stage 2'
for sid, n in locks.items():
    old = t['lock_' + went[sid]]
    assert t[n]['kind'] == old['kind'] and t[n]['ngpu'] == old['ngpu'] and t[n]['minutes'] == old['minutes'], (n, t[n], old)     # the lock every version gets
assert fix['_end'] <= re_['_start'] <= t['sim_re1']['born'] <= t['simrun_re1']['born'] <= min(t[n]['born'] for n in asks) \
    <= max(t[n]['born'] for n in asks) <= min(t[n]['born'] for n in locks.values()) \
    <= max(t[n]['born'] for n in locks.values()) <= min(t[n]['born'] for n in seats) <= re_['_end'], 'the order of a round'
assert re_['_end'] <= st(run, '5b-look')['_start'], 'the round runs before the finishes'

# the record of the round
rec = rj(run / 'reopen/r1/round.json')
tr = rec['result']
assert tr['kept'] is True and tr['round'] == 1 and tr['writer'] == 'sim_re1' and tr['level'] == 'data' and tr['order'] == [ITEM], tr
assert tr['from'] == dict(version=1, pin=first['pin']) and tr['to']['version'] == 2 and tr['to']['pin'] == new and tr['to']['folder'] == 'reopen/r1/version', tr['to']
assert 'data/channels.npz' in tr['changed'] and 'simulate.py' in tr['changed'] and tr['admission']['ok'] is True, (tr['changed'], tr['admission'])
assert {'lock_' + v for v in went.values()} <= set(tr['invalid']['locks']) and 'lock_S1a' in tr['invalid']['locks'], tr['invalid']
assert not [n for n in tr['invalid']['locks'] + tr['invalid']['sessions'] if t[n]['born'] < build['_end'] and n != 'sim_a'], 'stage 2 was built on the lead\'s first data'
assert {sid: r['name'] for sid, r in tr['locks'].items()} == {sid: v + 're1' for sid, v in went.items()}
assert all(r['replaces'] == went[sid] == r['of'] and r.get('why') is None and r['followed'] == [] for sid, r in tr['locks'].items()), tr['locks']
# (for whoever reads the record of the round by the ids of the dependency record: every lock made again, the one it replaced and the
# one that replaces it; only a kept round has the list)
assert tr['relocked'] == [dict(shot=sid, replaced='lock:' + v, by='lock:%sre1' % v) for sid, v in sorted(went.items())], tr['relocked']
check = tr['checks'][ITEM]
assert check['outcome'] == 'cured' and [v['name'] for v in check['votes']] == seats and all(v['answer']['outcome'] == 'cured' for v in check['votes']), check
shown = [Path(d) / 'check' / 'strip.png' for d in (fix['shots']['S1']['dir'], re_['final']['S1']['dir'])]       # the view of each lock the seats were sent
assert shown[0] != shown[1] and shown[0].read_bytes() != shown[1].read_bytes(), 'the seats were shown two different pictures'

# the versions of the data: the earlier one stays, whole; the choice names both
assert simlane.pinmap(run / 'data/versions/v1') == first['pin'] != new and simlane.whole(new) and simlane.pinmap(run / 'reopen/r1/version') == new
assert choice['version'] == 2 and choice['chosen'] == 'sim_re1' and choice['pin'] == new and choice['provisional'] is False, choice
past, = choice['history']
assert past['version'] == 1 and past['folder'] == 'data/versions/v1' and all(past[k] == v for k, v in first.items()), past
assert choice['reopen'] == dict(round=1, record='reopen/r1/round.json', order=[ITEM]), choice['reopen']
assert st(run, '2-build')['data'] == first, 'the record of stage 2 is not rewritten'
assert simlane.pinmap(run / 'hand') == new == simlane.pinmap(run / 'set') == simlane.pinned(run)
assert new['data/NOTES.md'] == simlane.sha(run / 's/sim_re1/work/out/SIM_NOTES.md')
core = lambda pin: {k: v for k, v in pin.items() if k != 'data/NOTES.md'}
assert simlane.pinmap(run / 's/simrun_re1/work/out') == core(new), 'what was taken is what the scheduler\'s own run made'

# who was given which version: the session of the round the version in use, the new locks the trial version, the
# earlier locks are as they were, and everything after the round the new version
given = {d.name: simlane.pinmap(d / 'inputs/out') for d in sorted((run / 's').iterdir()) if (d / 'inputs/out/data/channels.npz').exists()}
assert given['sim_re1'] == first['pin'] and all(given[n] == new for n in locks.values())
assert all(given['lock_' + v] == first['pin'] for v in went.values()), 'a lock that was replaced was touched'
late = sorted(n for n in given if t[n]['born'] >= re_['_end'])
assert all(given[n] == new for n in late), [n for n in late if given[n] != new]
# the lock a round replaced is as it was made, to the end of the scene (the seats of the round, the finishes, the farm and the film
# have all run by now): its saved file has the hash its own check recorded when it was locked, and no file of its out folder was
# written after the round began. Whoever verifies the later version can still open the earlier one beside it
for sid, v in went.items():
    out = Path(fix['shots'][sid]['dir'])
    saved = out / ('scene_%s.blend' % sid.lower())
    assert out == run / 's' / ('lock_' + v) / 'work' / 'out' and evidence.digest(saved) == rj(out / 'check' / 'check.json')['blend_sha256'], (sid, 'the saved file of the replaced lock changed')
    after = sorted(str(q.relative_to(out)) for q in out.rglob('*') if q.is_file() and q.stat().st_mtime >= re_['_start'])
    assert not after, ('a file of the lock that was replaced was written after the round began', sid, after)

# the stage record, the finishes and the farm
assert {sid: [r['name'], r['of'], r['round']] for sid, r in re_['shots'].items()} == {sid: [v + 're1', v, 1] for sid, v in went.items()}, re_['shots']
assert re_['pending'] == re_['items'] == [ITEM] and re_['cured'] == [] and re_['returned'] == [] and re_['not_ordered'] == [] and re_['rounds'] == 1, re_
for sid, v in went.items():                         # what the folder of each replaced lock held when the stage began (part 5)
    was = re_['shots'][sid]['replaced']
    assert was['name'] == v and was['proof'] and 'scene_%s.blend' % sid.lower() in was['files'] and 'check/check.json' in was['files'], was
    assert was['files'] == sorted(str(q.relative_to(fix['shots'][sid]['dir'])) for q in Path(fix['shots'][sid]['dir']).rglob('*') if q.is_file() and '__pycache__' not in q.parts), (sid, 'the folder of the replaced lock holds other files at the end of the scene')
assert re_['standin_labels'] == ([] if LABELLED else [ITEM]), 'a tree without a check of the label must say that the label was taken as it is; a tree with it must not'
assert re_['data'] == dict(version=2, pin=new) and len(re_['trials']) == 1 and re_['trials'][0] == tr
assert all(re_['final'][sid]['version'] == v + 're1' and re_['final'][sid]['dir'].endswith('/s/lock_%sre1/work/out' % v) for sid, v in went.items())
assert st(run, '5-fix') == fix and all(f['version'] == went[sid] for sid, f in fix['shots'].items() if f.get('dir')), 'the record of the fix stage is not rewritten'
look = st(run, '5b-look')
for sid, v in went.items():
    lk = sorted(n for n in t if n.startswith('lk_%s_' % sid))
    assert lk and all('/s/lock_%sre1/' % v in ' '.join(t[n]['ro']) for n in lk), (sid, [t[n]['ro'] for n in lk])
assert farm(run) == {sid: v + 're1' for sid, v in went.items()}, farm(run)
plan = rj(run / 'farm/plan.json')
assert not [g for g in plan['groups'] if '/lock_%s/' % went[g['sid']] in g['blend']], 'a file of a replaced lock goes to the farm'

# the finding: it waited for seats that are not the round's, and is repaired on THEIR answer, with the round's own answer beside it
it = credited(run, ITEM)
outside = close_tasks(t)
# (the finding has one seat: a cure is credited on two outside seats or more, so a second is asked, seat added1)
assert outside == [CLOSE, 'reopenclose1_1_1'] and len(seats) == 1 and it['reopen_credit']['added'] == ['added1'] and re_['_end'] <= min(t[n]['born'] for n in outside) <= st(run, '5b-look')['_start'], outside
assert it['state'] == 'repair' and it['by'] == 'reopen' and it['reach'] == 'data' and it['reach_by'] == 'author' and it['after'] == 'cured', it
ev, cl, cure = it['evidence'], it['closing'], it['round_cure']
assert ev['record'] == 'reopen/restated.json' and ev['lock'] == went['S1'] + 're1' and ev['replaced'] == went['S1'] and ev['data_version'] == 2, ev
assert ev['frames'] and ev['view'] and [v['session'] for v in ev['votes']] == outside and all(v['answer'] == 'cured' for v in ev['votes']), ev
assert ev['round']['record'] == 'reopen/r1/round.json' and [v['session'] for v in ev['round']['votes']] == seats == cure['by'], ev['round']
assert cl['asked_of'] == dict(version=went['S1'] + 're1', proof=re_['shots']['S1']['proof'], frames=ev['frames'],
                              pin=rj(Path(re_['final']['S1']['dir']) / 'check' / 'check.json')['blend_sha256']) and cl['by'] == outside, cl
assert cl['author'] == 'sim_re1' and cl['author'] not in cl['by'] and cl['answer'] == 'cured' and cl['margin'] == {'asked': len(outside), 'for': len(outside), 'against': 0, 'flip': 1}, cl
assert it['reopen'] == dict(round=1, record='reopen/r1/round.json', decision='kept', outcome='cured', credit='seats') and it['reopen_label']['standin'] is (not LABELLED) \
    and (LABELLED or 'label' not in it), it
assert it['reopen_credit']['shown'] == dict(original=st(run, '4-shots')['shots']['S1']['winner'], trial=went['S1'] + 're1'), it['reopen_credit']['shown']
assert [x for x in it.get('history', []) if x.get('state') == 'left'] == [], 'the finding was never left'
delivery = rj(run / 'film/delivery.json')
assert ITEM not in json.dumps(delivery), 'a finding that was cured is named among what the film lacks'
# the gate before the farm: the scheduler's own check held; the dependency record was not checked here (config deps is
# not set, and this tree may not have the module): the record of the gate and the film's delivery record say so
gate = rj(run / 'reopen/gate.json')
assert gate['checked'] is False and gate['ok'] is None and gate['version'] == 2 and tr['deps']['checked'] is False, (gate, tr['deps'])
assert 'NOT CHECKED' in delivery['lacks']['reopen_gate']['what'] and gate['why'] in delivery['lacks']['reopen_gate']['what'], delivery['lacks']
log = (run / 'sched.log').read_text()
assert '5-reopen round 1 sim_re1' in log and 'kept for the reopen stage' in log and 'data is fixed since stage 2' not in log
want = state(run)
print('stages of the scene in seconds:', clock(run), flush=True)
print('to the end: %d tasks, %d of the round (%s); version 2 of the data in use, version 1 kept; %d tasks after the round were given the new '
      'version; the farm is planned from %s; the round\'s %d seat(s) close nothing; %s is repaired on the answer of %d seat(s) that are not the round\'s '
      '(%s: %s beside %s, asked "%s"); %d data event(s)'
      % (len(t), len(mine), ' '.join(mine), len(late), sorted(farm(run).values()), len(seats), ITEM, len(outside), ' '.join(outside),
         it['reopen_credit']['shown']['original'], it['reopen_credit']['shown']['trial'], it['reopen_credit']['question'][-90:], len(events(run, 'data'))), flush=True)

# ---------------------------------------------------------------- 2. killed and started again
born = {}
for kill, rc, out, tasks in made['killed']:
    assert rc == -signal.SIGKILL and 'KILL' in out, (kill, rc, out[-3000:])
    for n, at in tasks.items():
        assert born.setdefault(n, at) == at, (kill, n, 'was handed out again')
    print('killed at', kill, 'with', sorted(born), flush=True)
assert not (k / 'failed.flag').exists() and not (k / 'blocked.json').exists()
ended(k, *scene(k, ON))
tk = journal(k)
assert sorted(tk) == sorted(t), (sorted(set(tk) - set(t)), sorted(set(t) - set(tk)))
assert all(tk[n]['born'] == b for n, b in born.items()) and sorted(born) == sorted(mine + outside) and not list((k / 's').glob('*re1.old*'))
assert state(k) == want, (state(k), want)
assert simlane.pinmap(k / 'data/versions/v1') == first['pin'] and simlane.pinmap(k / 'hand') == new == simlane.pinmap(k / 'set')
assert not [p for p in (k / 'reopen').iterdir() if p.name.startswith(('tmp', 'trialset'))], 'a trial copy of the set was left behind'
print('seven kills, eight starts: the same %d tasks, nothing of the round and no seat asked after it made twice, the same version, locks and closing' % len(tk), flush=True)

# ---------------------------------------------------------------- 3. a stop inside the commit
for name, back in (('commit_a', ('files',)), ('commit_b', ('files', 'choice'))):
    c = base / name
    (_, rc, out, _), (_, rc2, out2, _) = made[name]
    assert rc == -signal.SIGKILL and rc2 == -signal.SIGKILL and rj(c / 'data/choice.json')['version'] == 2, (out[-2000:], out2[-2000:])
    before = json.dumps(first).encode()               # the choice as stage 2 wrote it (the record of stage 2 holds the same)
    assert rj(c / 'reopen/r1/round.json')['result']['kept'] is True and not (c / 'stage/5-reopen.json').exists(), 'the round is kept and committed, the stage not yet recorded'
    # as if the stop had come earlier: the files of the earlier version are back in their places
    shutil.rmtree(c / 'data/chosen')
    shutil.copytree(c / 'data/versions/v1', c / 'data/chosen')
    for place in ('hand', 'set'):
        for rel in list(simlane.pinmap(c / place)):
            (c / place / rel).unlink()
        for rel in first['pin']:
            (c / place / rel).parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(c / 'data/versions/v1' / rel, c / place / rel)
    if 'choice' in back:                                          # ... and before the choice was written
        (c / 'data/choice.json').write_bytes(before)
    ended(c, *scene(c, ON))
    assert state(c) == want, (name, state(c), want)
    assert simlane.pinmap(c / 'data/versions/v1') == first['pin'] and simlane.pinmap(c / 'data/chosen') == new == simlane.pinmap(c / 'hand') == simlane.pinmap(c / 'set'), name
    assert sorted(p.name for p in (c / 'data/versions').iterdir()) == ['v1'], name
    print('a stop inside the commit (%s put back): the next start finished it; version 1 is kept, version 2 in use' % ' and '.join(back), flush=True)

# ---------------------------------------------------------------- 4. redo
keep = {n: (run / n).read_bytes() for n in ('data/choice.json', 'stage/2-build.json', 'stage/5-fix.json', 'stage/5-reopen.json', 'reopen/r1/round.json')}
# (2-build and 5-reopen: no stage redo.py goes back to in any run, it answers with its usage. So the stage of a kept round is not
# made a second time by the tree's tools: not under its own name, and not through a stage before it)
for stage in ('2-build', '5-reopen', '4-shots', '5-fix'):
    p = subprocess.run([sys.executable, str(tree / 'redo.py'), str(run), '--from', stage], capture_output=True, text=True)
    said = p.stdout + p.stderr
    assert p.returncode != 0 and all((run / n).read_bytes() == raw for n, raw in keep.items()), (stage, said)
    assert stage in ('2-build', '5-reopen') or ('the data of this scene was reopened' in said and '--from %s is not for such a run' % stage in said), (stage, said)
    assert stage not in ('2-build', '5-reopen') or 'redo.py RUN --from' in said, (stage, 'no usage', said[:300])
    assert (run / 'stage/7-film.json').exists() and simlane.pinmap(run / 'set') == new, stage
time.sleep(1.1)                                      # the folder of a redo is named by the second
p = subprocess.run([sys.executable, str(tree / 'redo.py'), str(run), '--from', '6-farm'], capture_output=True, text=True)
assert p.returncode == 0 and not (run / 'stage/6-farm.json').exists() and (run / 'stage/5-reopen.json').exists(), p.stdout + p.stderr
ended(run, *scene(run, ON))
assert all((run / n).read_bytes() == raw for n, raw in keep.items()) and state(run) == want and all(journal(run)[n]['born'] == t[n]['born'] for n in mine)
print('redo: going back before the round is refused with a sentence; from 6-farm the farm was planned again from the same new locks', flush=True)

# ---------------------------------------------------------------- 5. the lock a kept round replaced stays as it was
for n, (sid, what, word) in dict(newfile1=('S1', 'holds 1 file(s) that it did not hold when the round began (extra.txt)', 'newfileS1'),
                                 newfile2=('S2', 'holds 1 file(s) that it did not hold when the round began (extra.txt)', 'newfileS2'),
                                 over2=('S2', 'was written over', 'overS2'),
                                 gone2=('S2', '1 file(s) of its folder are gone (check/strip.png)', 'goneS2')).items():
    w = base / n
    rc, out = made[n]
    mark, tr5 = rj(w / 'blocked.json'), rj(w / 'reopen/r1/round.json')['result']
    lock = st(w, '5-fix')['shots'][sid]['version']
    if n == 'gone2':                                 # (the scene's own case: the file was in the folder when the stage began, and is not there now)
        assert 'check/strip.png' in rj(w / 'reopen/held.json')['result'][sid] and not (Path(st(w, '5-fix')['shots'][sid]['dir']) / 'check/strip.png').exists(), \
            (n, 'the scene did not make its case: a file the stage recorded in the folder of the lock, taken away since')
    assert rc != 0 and mark and not (w / 'failed.flag').exists() and not (w / 'stage/6-farm.json').exists() and not (w / 'film/film_1080.mp4').exists(), (n, rc, out[-3000:])
    assert tr5['kept'] is True and rj(w / 'data/choice.json')['version'] == 2, (n, 'the round was kept before the write was read', tr5['why'])
    assert 'the lock that a kept reopen round replaced was changed since (%s of %s)' % (lock, sid) in mark['reason'] and what in mark['reason'], (n, mark['reason'])
    assert 'no elected author' not in mark['reason'] and not close_tasks(journal(w)) and not (w / 'reopen/restated.json').exists(), (n, 'the scene went on', mark['reason'])
    assert (ledger(w)[ITEM]['state'], ledger(w)[ITEM]['reopen']['credit']) == ('open', 'pending'), (n, 'a finding was closed in a scene that stopped')
    print('%-9s %s into the folder of %s, the lock of %s that the round replaced: the scene stops before anything goes on: %s' % (n, word, lock, sid, mark['reason'][:230]), flush=True)

# N63. The same hold once more BEFORE THE FARM (Reopen.gate): a file written into the replaced lock's folder after the stage's own hold had passed
w = base / 'latefile2'
rc, out = made['latefile2']
lock, t5 = st(w, '5-fix')['shots']['S2']['version'], journal(w)
# (the scene's own case first: the stage's record was written and its hold passed, the step after it was made and the outside seats were asked: the
# write came after all that; a scene that stopped before the credit step did not make this case)
assert (w / 'stage/5-reopen.json').exists() and (w / 'reopen/restated.json').exists() and close_tasks(t5) and (Path(st(w, '5-fix')['shots']['S2']['dir']) / 'extra.txt').is_file(), \
    ('latefile2', 'the scene did not make its case: a file written into the replaced lock after the stage\'s own hold and the credit step', close_tasks(t5), out[-2000:])
mark = rj(w / 'blocked.json')
assert rc != 0 and mark and not (w / 'failed.flag').exists() and not (w / 'stage/6-farm.json').exists() and not (w / 'farm/plan.json').exists() and not (w / 'film/film_1080.mp4').exists(), \
    ('latefile2', 'N63: a file was written into the lock a kept round replaced, after the stage\'s hold, and the scene went on to the farm', rc, out[-3000:])
assert 'the lock that a kept reopen round replaced was changed since (%s of S2)' % lock in mark['reason'] and 'holds 1 file(s) that it did not hold when the round began (extra.txt)' in mark['reason'], mark['reason']
print('latefile2 a file written into the folder of %s (the lock of S2 that the round replaced) after the stage\'s own hold, when %s had answered: the hold before the farm '
      'stops the scene, no farm, no film: %s' % (lock, close_tasks(t5)[0], mark['reason'][:200]), flush=True)
print('reopen_scene ok')
