# Copyright (c) 2026 NVIDIA CORPORATION & AFFILIATES. All rights reserved.
# SPDX-License-Identifier: Apache-2.0

"""The dependency record read from a run folder (common/deps.py: derive, refresh, graph) and its two hooks in lib.py.

A small run is laid out by hand as the scheduler leaves one (tasks, their ends, what each was given, the data's
choice with a second candidate, hand/, set/ with set_r1/ before it, a lock with its check and pictures, two seats,
the farm's plan and frames, the sound's inputs, the film, the proof). No session, no Blender.

  - the reading: the candidate that was not chosen is a result of its own (a task that was given it does not stand
    on "a replaced version of the data"), the lock names the data, the modules of the set and its author by their
    bytes, the session that rewrote a module of the set is the succession of the set's versions, a seat names the
    lock and the picture it was shown (sources.json), a crop the scheduler cut is followed to the lock (assembled);
  - the log: refresh() writes it, a second refresh adds nothing, and a line stays as written: a frame exchanged after
    the cut makes the master and the proof stand on replaced frames; a frame of another file is `mixed`;
  - a kept reopen: a new version of the data with the lock made again and the farm on the new lock, the sound and
    the masters left as they were: the film check names exactly those;
  - lib.py: without the key new_session() and stage() write nothing of the record; with it sources.json and the log.
"""
import contextlib
import hashlib
import io
import json
import os
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(sys.argv[1]).resolve() / 'tests/core'))
from fixture import *  # noqa: E402,F401,F403  (lib, run, root, write, tree)
import deps  # noqa: E402

bad = []


def ck(name, cond, note=''):
    print('%-110s %s %s' % (name, 'ok' if cond else 'FAIL', '' if cond else str(note)[:1200]), flush=True)
    if not cond:
        bad.append(name)


def sha(b):
    return hashlib.sha256(b if isinstance(b, bytes) else b.encode()).hexdigest()


R = root / 'made'                                               # the run laid out by hand
T = 1000.0                                                      # its clock: every task is one minute, stages follow each other
clock = [T]


def put(rel, text):
    p = R / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_bytes(text if isinstance(text, bytes) else text.encode())
    os.utime(p, (clock[0], clock[0]))
    return sha(text)


def task(name, role, given=None, out=None, kind='cmd', src=None, check=None, long=60, gap=1):
    """A task that ended well: born now, one minute long. given: {path it was given under: bytes}; out: {path: bytes}."""
    born = clock[0]
    clock[0] += long
    write(R / 'tasks' / (name + '.json'), dict(born=born, kind=kind, question=sha(name + json.dumps(sorted((given or {}).items()), default=str))))
    d = R / 's' / name
    for rel, body in (given or {}).items():
        put('s/%s/inputs/%s' % (name, rel), body)
    put('s/%s/inputs/ROLE' % name, role + '\n')
    write(d / 'attachments.json', {rel: sha(body) for rel, body in (given or {}).items()})
    if src:
        write(d / 'sources.json', src)
    for rel, body in (out or {}).items():
        put('s/%s/gen/out/%s' % (name, rel), body)
    if check:
        write(d / 'gen' / 'out' / 'check' / 'check.json', check)
    (d / 'gen' / 'out').mkdir(parents=True, exist_ok=True)
    write(R / 'q' / 'done' / (name + '.json'), dict(name=name, rc=0, generation='gen', start=born, end=clock[0], kind=kind,
                                                 question=json.loads((R / 'tasks' / (name + '.json')).read_text())['question'], gpus=[0] if kind == 'cmd' else []))
    clock[0] += gap


def stage(name, start, **rec):
    write(R / 'stage' / ('.%s.start' % name), start)
    write(R / 'stage' / (name + '.json'), dict(rec, _start=start, _end=clock[0]))
    clock[0] += 1


for d in ('tasks', 'q/done', 's', 'stage', 'farm/out', 'film', 'proof', 'soundlane/in', 'data'):
    (R / d).mkdir(parents=True, exist_ok=True)
(R / 'T0').write_text(str(T))
write(R / 'config.json', dict(deps=True))
DATA = lambda tag: {'data/channels.npz': 'channels of ' + tag, 'data/events.jsonl': 'events of ' + tag, 'data/META.json': 'meta of ' + tag, 'simulate.py': 'program of ' + tag}
PIN = lambda tag: {k: sha(v) for k, v in DATA(tag).items()}
HAND = {'contracts.json': json.dumps(dict(shots=[dict(id='S1', frames=2)])), 'base.py': '# base\n'}
SET1 = dict(HAND, **{'region_a.py': '# first\n'})
SET2 = dict(HAND, **{'region_a.py': '# second, by r2_a\n', 'look.py': '# look\n'})

t0 = clock[0]
task('lead', 'lead', out=dict(HAND, **{('data/' + k if not k.startswith('data/') and k != 'simulate.py' else k): v for k, v in DATA('first').items()}), kind='codex')
for k, v in HAND.items():
    put('hand/' + k, v)
stage('1-lead', t0, session='lead', note=dict(data=dict(pin=PIN('first'))))
t0 = clock[0]
for c in 'ab':
    task('sim_' + c, 'simulation', given={'out/' + k: v for k, v in dict(HAND, **DATA('first')).items()}, out={'simulate.py': DATA(c)['simulate.py']}, kind='codex')
    task('simrun_' + c, 'code', given={'out/' + k: v for k, v in dict(HAND, **{'simulate.py': DATA(c)['simulate.py']}).items()}, out=DATA(c))
task('draft_b', 'code', given={'out/' + k: v for k, v in dict(HAND, **DATA('b')).items()}, out={'draft.png': 'draft of b'})
write(R / 'data' / 'choice.json', dict(chosen='sim_a', pin=PIN('a'), candidates=[dict(name='sim_a', ok=True, pin=PIN('a')), dict(name='sim_b', ok=True, pin=PIN('b'))]))
stage('2-build', t0, data=dict(pin=PIN('a')))
t0 = clock[0]
for k, v in SET1.items():
    put('set_r1/' + k, v)
    put('set/' + k, v)
stage('3-look', t0)
t0 = clock[0]
task('r2_a', 'region', given={'out/' + k: v for k, v in dict(SET1, **DATA('a')).items()}, out={'region_a.py': SET2['region_a.py']}, kind='codex')
task('pass_a', 'code', given={'region_a.py': SET2['region_a.py']}, out={'region_a.py': SET2['region_a.py'], 'joined.txt': 'joined'},     # (it holds the
     src={'region_a.py': 's/r2_a/gen/out/region_a.py'})                                                                                     # module last)
for k, v in SET2.items():
    if SET1.get(k) != v:
        put('set/' + k, v)
SHOT = '# the shot, with its camera\n'
BLEND = b'the saved scene of S1a'


def CHECK(blend, tag, **fail):
    """The check record of a lock as the kit writes it: the file, the pin of the data it held the file to, the rules."""
    rules = dict(dict.fromkeys(deps.RULES + ('must_see_ok', 'subject_in_frame_ok', 'not_black'), True), **{k: False for k in fail})
    return dict(blend_sha256=sha(blend), data=dict(pin=PIN(tag), channels={}), rules=rules, rules_failed=sorted(k for k, v in rules.items() if v is not True))


VIEW = 'a view of the set with the data a in it'
task('views_S1', 'code', given={'out/' + k: v for k, v in dict(SET2, **DATA('a')).items()}, out={'views/S1.png': VIEW})      # (a program's picture the author is shown)
task('S1a', 'shot S1 a', given=dict({'out/' + k: v for k, v in dict(SET2, **DATA('a')).items()}, **{'views/S1.png': VIEW}), out={'shot_s1.py': SHOT}, kind='codex')
task('lock_S1a', 'code', given={'out/' + k: v for k, v in dict(SET2, **DATA('a'), **{'shot_s1.py': SHOT}).items()},
     out={'scene_s1.blend': BLEND, 'proof/f0001.png': 'picture 1 of S1a', 'shot_s1.py': SHOT},      # (it passes the module on beside its file)
     check=CHECK(BLEND, 'a'))
task('lint_S1a', 'code', given={'shot_s1.py': SHOT, 'schema.json': 'a file of the install'}, out={'lint.txt': 'clean'},
     src={'shot_s1.py': 's/lock_S1a/gen/out/shot_s1.py', 'schema.json': 'install:judge/lint_schema.json'})
for k in 'ab':                                                  # two short tasks one after the other, each with a spec the scheduler wrote: a ends,
    put('pilots/%s/spec.json' % k, 'the spec of ' + k)          # b is born 0.3 s later and ends within a second of a's birth
    task('probe_' + k, 'code', given={'spec.json': 'the spec of ' + k}, out={'probe.json': 'measured ' + k}, src={'spec.json': 'pilots/%s/spec.json' % k},
         long=0.3, gap=0.3)
task('ck_S1a', 'judge', given={'frame1.png': 'picture 1 of S1a'}, src={'frame1.png': 's/lock_S1a/gen/out/proof/f0001.png'}, kind='claude')
put('closure/crop_S1a.png', 'a crop of picture 1 of S1a')
crop = deps.assembled(R, R / 'closure' / 'crop_S1a.png', [R / 's' / 'lock_S1a' / 'gen' / 'out' / 'proof' / 'f0001.png'], dict(deps=True))
task('close_S1a_t0', 'judge', given={'CROP.png': 'a crop of picture 1 of S1a'}, src={'CROP.png': 'closure/crop_S1a.png'}, kind='claude')
stage('4-shots', t0)
t0 = clock[0]
stage('5-fix', t0, shots=dict(S1=dict(version='S1a', election='e1')))
t0 = clock[0]


def farm(lock, blend, tag):
    write(R / 'farm' / 'plan.json', dict(created=clock[0], groups=[dict(sid='S1', version=lock[5:], frames=2, sha256=sha(blend),
                                                                    blend=str(R / 's' / lock / 'gen' / 'out' / 'scene_s1.blend'))]))
    for f in (1, 2):
        write(R / 'farm' / 'out' / ('%04d.json' % (1000 + f)), dict(blend_sha256=sha(blend), sha256=sha('frame %d of %s' % (f, tag))))


farm('lock_S1a', BLEND, 'S1a')
stage('6-farm', t0)
t0 = clock[0]
write(R / 'soundlane' / 'in' / 'inputs.json', {k: v for k, v in PIN('a').items() if k.startswith('data/')})
write(R / 'soundlane' / 'in' / 'picture.json', dict(shots=[dict(id='S1', version='S1a')]))
put('film/film_4k.mp4', 'the master of S1a')
stage('7-film', t0, files={'film_4k.mp4': dict(rc=0, seconds=1.0)}, sound_follow=dict(state='published', files={'sound.wav': 'w1'}, decided=clock[0], take={}))
write(R / 'proof' / 'state.json', dict(state='done', ok=True, tests=3, failed=[], bytes=PIN('a'), seconds=5, task='proof_scene'))
write(R / 'proof' / 'SPEC.json', dict(film='film/film_4k.mp4', shots=[dict(id='S1', blend='s/lock_S1a/gen/out/scene_s1.blend', check='s/lock_S1a/gen/out/check/check.json')]))

# ---------------------------------------------------------------- 1. the reading
g = deps.graph(R)                                               # (the log has one line so far: the crop)
of = lambda rid: {e['id']: e for e in g.current(rid)['from']}
ck('the candidate that was not chosen is a result of its own, and the task that was given it stands on that',
   g.current('data:sim_b') is not None and of('task:draft_b').get('data:sim_b', {}).get('basis') == 'hash' and 'data' not in of('task:draft_b'), of('task:draft_b'))
ck('the run of the chosen program is not made from the data it made', 'data' not in of('task:simrun_a') and {'task:simrun_a', 'task:sim_a'} <= set(of('data')), of('task:simrun_a'))
lk = of('lock:S1a')
ck('the lock is the saved file, and names the data and the modules of the set by their bytes',
   g.current('lock:S1a')['is'] == sha(BLEND) and lk['data']['basis'] == 'hash' and set(lk['data']['parts']) == set(PIN('a'))
   and lk['set']['basis'] == 'hash' and 'region_a.py' in lk['set']['parts'] and lk['set']['is'] == g.current('set')['is'], lk)
ck('a file of the set that is the plan\'s file, byte for byte, is the plan\'s (the set starts as the plan): no task\'s digests are needed for that',
   of('set')['plan']['basis'] == 'hash' and set(of('set')['plan']['parts']) == set(HAND) and g.current('set')['made']['base.py'] == ['plan']
   and 'base.py' not in (g.current('set').get('dark') or []), [of('set').get('plan'), g.current('set').get('made'), g.current('set').get('dark')])
ck('the set has two versions (set_r1/ before set/), and the session that rewrote a module read the first',
   len(g.versions['set']) == 2 and of('task:r2_a')['set']['is'] == g.versions['set'][0]['is'], [v['is'][:8] for v in g.versions['set']])
ck('the seat names the lock and the picture it was shown, by the place the picture was taken from, with its digest',
   of('task:ck_S1a')['lock:S1a']['basis'] == 'path' and deps.looked_at(g, 'task:ck_S1a') == [dict(
       result='lock:S1a', version=sha(BLEND), basis='path', parts=['out/proof/f0001.png'], through=None, files={'frame1.png': sha('picture 1 of S1a')})],
   deps.looked_at(g, 'task:ck_S1a'))
la = deps.looked_at(g, 'task:close_S1a_t0')
ck('a crop the scheduler cut is a result made from the lock\'s picture, and the seat that got it is followed to the lock',
   crop is not None and crop['id'] == 'file:closure/crop_S1a.png' and len(la) == 1 and la[0]['result'] == 'lock:S1a' and la[0]['version'] == sha(BLEND)
   and la[0]['through'] == 'file:closure/crop_S1a.png' and la[0]['files'] == {'out/proof/f0001.png': sha('picture 1 of S1a')}, la)
ck('the frames name the lock and the election, the master the frames, the proof the master, the frames and the data',
   {'lock:S1a', 'shot:S1'} <= set(of('frames:S1')) and 'frames:S1' in of('master:film_4k.mp4') and {'master:film_4k.mp4', 'frames:S1', 'data', 'lock:S1a'} <= set(of('proof'))
   and g.current('master:film_4k.mp4')['is'] == sha('the master of S1a'), [sorted(of('frames:S1')), sorted(of('proof'))])
rows = deps.film_stale(g)
ck('nothing stale in the film: holds (the rewritten module is the succession of the set, the other candidate is not the data)',
   deps.ok(rows) and not [r for r in rows if r['state'] in ('superseded', 'mixed')], rows[:3])
inv = deps.invalid(g, 'data')
state = {r['result']: (r['state'], r['sure']) for r in inv}
ck('a change of the data: lock, seats, frames, sound, master, proof surely stale; the two authors who were given it in view; the other candidate untouched',
   all(state.get(i) == ('stale', True) for i in ('lock:S1a', 'task:ck_S1a', 'task:close_S1a_t0', 'frames:S1', 'sound', 'master:film_4k.mp4', 'proof', 'shot:S1'))
   and state.get('task:S1a') == ('in view', True) and state.get('task:r2_a') == ('in view', True) and 'task:draft_b' not in state and 'task:lead' not in state, state)
inv = deps.invalid(g, 'set#region_a.py')
ck('a change of one module of the set reaches the lock that was given it; a change of a file nobody was given reaches nothing',
   {'lock:S1a', 'frames:S1', 'master:film_4k.mp4'} <= {r['result'] for r in inv if r['state'] == 'stale' and r['sure']} and not deps.invalid(g, 'set#no_such.py'))
tv = {v['by']: v['how'] for v in deps.to_verify(R, g, deps.invalid(g, 'data'))}
ck('the authors to verify: both wrote a program that does not read the data itself (by program)', tv == {'S1a': 'by program', 'r2_a': 'by program'}, tv)

# ---------------------------------------------------------------- 2. the log
new = deps.refresh(R, stage='7-film')
lines = (R / deps.LOG).read_text()
ck('refresh() writes the log (%d lines), and a second one adds nothing' % len(lines.splitlines()), len(new) > 15 and not deps.refresh(R) and (R / deps.LOG).read_text() == lines)
g = deps.graph(R)
ck('with the digests of what every task made, the lock names its author\'s module and the set the session that rewrote it, by their bytes',
   of('lock:S1a')['task:S1a']['basis'] == 'hash' and g.current('set')['made']['region_a.py'] == ['task:r2_a']
   and any(e['id'] == 'task:r2_a' and e['basis'] == 'hash' for e in g.current('set')['from']), [of('lock:S1a').get('task:S1a'), g.current('set').get('made')])
ck('PIN (the fault of the first joined scene): the maker of a file is where it comes from, not the last task that held it. A task that was given '
   'the rewritten module and passed it on, before the set took it, is not the maker of that file of the set; the session that rewrote it is, and '
   'its reading of the earlier set is the succession of versions',
   g.current('set')['made']['region_a.py'] == ['task:r2_a'] and not any(e['id'] == 'task:pass_a' and e['basis'] != 'time' for e in g.current('set')['from'])
   and [(e['id'], e['basis'], e.get('parts')) for e in g.current('task:pass_a')['from']] == [('task:r2_a', 'hash', ['region_a.py'])]
   and not [r for r in deps.film_stale(g) if r['result'] == 'task:r2_a'], [g.current('set')['made'], g.current('task:pass_a')['from']])
pa, pb = [{e['id']: e['basis'] for e in g.current('task:probe_' + k)['from']} for k in 'ab']
ck('PIN (a joined scene that failed by its timing): a task is not assumed to be made from one that was born after it, however short both are; '
   'the later one is assumed to stand on the earlier, and the order follows',
   'task:probe_b' not in pa and pb.get('task:probe_a') == 'time' and deps.order(g, ['task:probe_b', 'task:probe_a']) == ['task:probe_a', 'task:probe_b'], [pa, pb])
lint = g.current('task:lint_S1a')
ck('a file is made by the task it comes from, not by the last one that passed it on: the module the lock handed on is its author\'s; '
   'a file of the install is no result of the run (no link, and nothing left to assume)',
   [(e['id'], e['basis']) for e in lint['from']] == [('task:S1a', 'hash')] and not lint.get('unknown'), lint['from'])
ck('... and the film check still holds', deps.ok(deps.film_stale(g)) and not [r for r in deps.film_stale(g) if r['state'] in ('superseded', 'mixed')], deps.film_stale(g)[:3])
receipt = (R / 'farm' / 'out' / '1002.json').read_text()
write(R / 'farm' / 'out' / '1002.json', dict(blend_sha256=sha(BLEND), sha256=sha('frame 2, rendered again after the cut')))
rows = deps.film_stale(deps.graph(R))
ck('a frame exchanged after the cut: the master and the proof stand on replaced frames (their lines say what they were made from then)',
   not deps.ok(rows) and {(r['result'], r['on']) for r in rows if r['state'] == 'superseded'} == {('master:film_4k.mp4', 'frames:S1'), ('proof', 'frames:S1')}, rows)
ck('MB5\'s rule, the proof alone: an early verdict holds only for the frames it tested', not deps.ok(deps.film_stale(deps.graph(R), roots=['proof'])))
write(R / 'farm' / 'out' / '1002.json', dict(blend_sha256=sha(b'another file'), sha256=sha('frame 2 of another file')))
rows = deps.film_stale(deps.derive(R))                          # (read without the log: the run as it is now)
ck('a frame of another file than the plan\'s among the frames the film is cut from: mixed', [r['result'] for r in rows if r['state'] == 'mixed'] == ['frames:S1'] and not deps.ok(rows), rows[:2])
(R / 'farm' / 'out' / '1002.json').write_text(receipt)
ck('the frame put back: the film check holds again', deps.ok(deps.film_stale(deps.graph(R))), deps.film_stale(deps.graph(R))[:2])

# ---------------------------------------------------------------- 3. a reopened lock that was kept, with left-overs
clock[0] += 100
choice = json.loads((R / 'data' / 'choice.json').read_text())
t0 = clock[0]
task('sim_re1', 'simulation', given={'out/' + k: v for k, v in dict(HAND, **DATA('a')).items()}, out={'simulate.py': DATA('a2')['simulate.py']}, kind='codex')
task('simrun_re1', 'code', given={'out/' + k: v for k, v in dict(HAND, **{'simulate.py': DATA('a2')['simulate.py']}).items()}, out=DATA('a2'))
choice = dict(chosen='sim_re1', candidates=[dict(name='sim_re1', ok=True, pin=PIN('a2'))], version=2, pin=PIN('a2'),       # (as the round writes it:
              history=[dict(choice, version=1, folder='data/versions/v1', replaced_by='reopen/r1/round.json')])          # the earlier choice whole)
write(R / 'data' / 'choice.json', choice)
BLEND2 = b'the saved scene of S1a on the new data'
task('lock_S1are1', 'code', given={'out/' + k: v for k, v in dict(SET2, **DATA('a2'), **{'shot_s1.py': SHOT}).items()},
     out={'scene_s1.blend': BLEND2, 'proof/f0001.png': 'picture 1 of S1are1'}, check=CHECK(BLEND2, 'a2'))
stage('5-reopen', t0, shots=dict(S1=dict(name='S1are1', of='S1a', round=1)),                     # (the shots the round locked again, and
      final=dict(S1=dict(version='S1are1', election='e1', reopen=dict(round=1, of='S1a'))))        # the versions that go on: the round's record)
pre = (R / deps.LOG).read_text()


SAYS = lambda name: dict(by=name + '_ask1', says='nothing in my work depends on what changed', record='s/%s_ask1/gen/out/answer.json' % name)


def relock(tag='a2', statements=None, **fail):
    """The round's lock of the same module once more, with this check record; the record is read from before the round."""
    (R / deps.LOG).write_text(pre)
    write(R / 's' / 'lock_S1are1' / 'gen' / 'out' / 'check' / 'check.json', CHECK(BLEND2, tag, **fail))
    deps.refresh(R, stage='5-reopen')
    return deps.settle(R, ['shot:S1'], by='reopen/r1', cfg=dict(deps=True), statements=statements)


# the shot author S1a wrote its module with the data `a` and a picture made from it in view. What does the gate do when the module holds a number of
# that version? It depends on what the lock that was made again from the module, on the new data, says of it: the gate carries on that check only.
res = relock(data_match_ok=1)
why = {r['result']: r.get('open') for r in res['left']}
ck('(1) a number of the earlier data written into what the data drives: the lock made again fails data_match_ok; the author is NOT carried, and the gate says why',
   'task:S1a' in why and 'data_match_ok' in why['task:S1a'] and 'task:S1a' not in [c['id'] for c in res['carried']]
   and not deps.ok(deps.film_stale(deps.graph(R), roots=['shot:S1'])), [res['carried'], why])
res = relock(must_see_ok=1)
why = {r['result']: r.get('open') for r in res['left']}
ck('(1) a number read off the earlier version and written into the camera: a rule of the picture that held for this module on the earlier data fails on the new; '
   'the author is NOT carried, and the reason names the rule and the lock on which it held',
   'task:S1a' in why and 'must_see_ok' in why['task:S1a'] and 'lock:S1a' in why['task:S1a'] and 'task:S1a' not in [c['id'] for c in res['carried']], [res['carried'], why])
res = relock(tag='a')
why = {r['result']: r.get('open') for r in res['left']}
ck('(1) a lock made again from the module whose check record names the EARLIER data is no check of it against the data in use: not carried',
   'task:S1a' in why and 'another version' in why['task:S1a'] and not [c for c in res['carried'] if c['id'] == 'task:S1a'], [res['carried'], why])
res = relock(statements={'task:S1a': SAYS('S1a')}, data_match_ok=1)
why = {r['result']: r.get('open') for r in res['left']}
ck('(1) ... and the author\'s statement that nothing depends on the change does not outweigh a rule that failed on the new data: not carried, the reason stays',
   'task:S1a' in why and 'data_match_ok' in why['task:S1a'] and 'task:S1a' not in [c['id'] for c in res['carried']], [res['carried'], why])
(R / deps.LOG).write_text(pre)
write(R / 's' / 'lock_S1are1' / 'gen' / 'out' / 'check' / 'check.json', CHECK(BLEND2, 'a2'))
deps.refresh(R, stage='5-reopen')
g = deps.graph(R)
plain = deps.derive(R)                                          # (without the log: the run as a delivered one is read)
ck('read without the log after the round: the candidate of the EARLIER choice that was not chosen is still a result of its own',
   plain.current('data:sim_b') is not None and any(e['id'] == 'data:sim_b' and e['basis'] == 'hash' for e in plain.current('task:draft_b')['from'])
   and len(plain.versions['data']) == 2, [sorted(i for i in plain.ids() if i.startswith('data')), plain.current('task:draft_b')['from']])
gate = deps.film_stale(g, roots=['shot:S1'])
ck('before the farm, the version that goes on followed back: the new lock on the new data, made by the round\'s session and its run; the two authors '
   'who wrote with the old data in view are what the gate still names',
   {e['id'] for e in g.current('shot:S1')['from']} == {'lock:S1are1', 'stage:5-reopen'} and {'task:sim_re1', 'task:simrun_re1'} <= set(of('data'))
   and not deps.ok(gate) and {(r['result'], r['on']) for r in gate if r['state'] == 'superseded'} == {('task:S1a', 'data'), ('task:r2_a', 'data')},
   [sorted(of('data')), [(r['result'], r['on'], r['state']) for r in gate]])
ck('the picture a program made on the old data and the shot author was shown is not asked to be made again: it is said of the author, in the author\'s row',
   [r.get('shown') for r in gate if r['result'] == 'task:S1a'] == [['task:views_S1']] and not [r for r in gate if r['result'] == 'task:views_S1']
   and any(e['id'] == 'data' and e['is'] != g.current('data')['is'] for e in g.current('task:views_S1')['from']), [r for r in gate if r['state'] == 'superseded'])
kept = (R / deps.LOG).read_text()
put('s/r2_a/gen/out/sizes.py', 'import channels\nD = channels.load(".")\nWIDTH = D["x"].max()\n')       # (a program of its own that reads the data)
res = deps.settle(R, ['shot:S1'], by='reopen/r1', cfg=dict(deps=True))
ck('settle(): the shot author, whose module meets the data only through the lock that was made again, is kept with the new lock named as what a program '
   'checked; nobody asked the author, so the decision says unverified and settle() hands the finding on. The set author whose own program reads the data '
   'is left to decide, with the line that reads it',
   [(c['id'], c['carried']['checked_by'], c['carried']['ground']) for c in res['carried']] == [('task:S1a', ['lock:S1are1'], 'unverified')]
   and [(x['result'], x['given'], x['shown']) for x in res['findings']] == [('task:S1a', True, ['task:views_S1'])]
   and [(r['result'], r['on']) for r in res['left']] == [('task:r2_a', 'data')] and 'sizes.py:2' in res['left'][0]['open'] and 'not asked again' in res['left'][0]['open']
   and deps.settle(R, ['shot:S1'], by='x', cfg={})['carried'] == [], [res['carried'], res['left']])
dec = res['carried'][0]['carried']
ck('the hole of a value typed in: the author read a number off the data it was shown and wrote it into its module, which no line that reads the data shows and no '
   'rule of the lock made again looks at. The decision does not call that checked: it says the session was shown the earlier version and was kept WITHOUT asking, '
   'and what a program checked is named as what programs say',
   'kept WITHOUT asking the author again' in dec['why'] and 'may hold values taken from it' in dec['why'] and 'What programs say' in dec['why']
   and 'verified' not in dec['why'].replace('unverified', '') and [r['state'] for r in res['listed'] if r['result'] == 'task:S1a'] == ['unverified'], dec['why'])
ck('(1) ... the decision names the check: the lock\'s check record, the version of the data it names, the three rules that hold the file to the data, and that no '
   'seat has looked at the lock made again; the row of the kept author carries it into the delivery',
   dec['check']['record'] == 's/lock_S1are1/gen/out/check/check.json' and dec['check']['version'] == g.current('data')['is'] and set(deps.RULES) <= set(dec['check']['rules'])
   and dec['check']['seen_by'] == [] and 'no seat has looked at it yet' in dec['why'] and 'data_match_ok' in dec['why']
   and [r['check']['result'] for r in res['listed'] if r['result'] == 'task:S1a' and r['state'] == 'unverified'] == ['lock:S1are1'], dec)
ck('... the decision names the version of the data it was made for and what the author was shown of the earlier one; the row of the kept author says both',
   [(w['id'], w['now'] == g.current('data')['is'], w['is'] == g.versions['data'][0]['is']) for w in dec['was']] == [('data', True, True)] and 'task:views_S1' in dec['why']
   and [r.get('shown') for r in res['listed'] if r['result'] == 'task:S1a' and r['state'] == 'unverified'] == [['task:views_S1']], [dec, res['listed'][:3]])
res = deps.settle(R, ['shot:S1'], by='reopen/r1', cfg=dict(deps=True), statements={'task:r2_a': SAYS('r2_a')})
ck('... the set author is asked again and says that nothing in its work depends on the change: it is kept on that statement, which the decision names as the '
   'author\'s and as no verification, beside what programs say (its own program reads the data, with the line)',
   [(c['id'], c['carried']['ground'], c['carried']['statement']['by']) for c in res['carried']] == [('task:r2_a', 'statement', 'r2_a_ask1')] and not res['left']
   and 'which is no verification' in res['carried'][0]['carried']['why'] and 'sizes.py:2' in res['carried'][0]['carried']['why']
   and [x['result'] for x in res['findings']] == ['task:S1a'] and deps.verdict(deps.film_stale(deps.graph(R), roots=['shot:S1'])) == 'findings', res['carried'])
res = deps.settle(R, ['shot:S1'], by='reopen/r1', cfg=dict(deps=True), statements={'task:S1a': SAYS('S1a'), 'task:r2_a': SAYS('r2_a')})
ck('... the shot author\'s answer comes after it was kept unverified: the decision for the same version is replaced by the statement, the finding is gone, and '
   'the gate holds with both authors listed as kept on their own word. The old lock is still named in the list of a stage\'s tasks; the record names the '
   'lock the round made again from the same work as what took its place, so it is listed as `replaced` and not counted: the verdict is `holds`',
   [(c['id'], c['carried']['ground']) for c in res['carried']] == [('task:S1a', 'statement')] and not res['left'] and not res['findings']
   and {(r['result'], r['state'], r['statement']['by']) for r in res['listed'] if r['state'] == 'carried'} == {('task:S1a', 'carried', 'S1a_ask1'), ('task:r2_a', 'carried', 'r2_a_ask1')}
   and deps.verdict(deps.film_stale(deps.graph(R), roots=['shot:S1'])) == 'holds'
   and deps.assumed(deps.film_stale(deps.graph(R), roots=['shot:S1'])) == dict(n=0, stage=[], maker=[])
   and deps.settled(deps.film_stale(deps.graph(R), roots=['shot:S1']))['replaced'] == {'lock:S1a': 'lock:S1are1'}
   and deps.verdict_says(deps.film_stale(deps.graph(R), roots=['shot:S1'])) == 'holds', res)
(R / deps.LOG).write_text(kept)
(R / 's' / 'r2_a' / 'gen' / 'out' / 'sizes.py').unlink()
asks = deps.to_ask(deps.graph(R), roots=['shot:S1'])
ck('to_ask(): before the keep, the two authors whose sessions were shown the earlier data, each with the version it saw, the one in use and what it was shown',
   [(a['result'], a['on'], a['given'], a['shown'], a['state']) for a in asks] == [('task:S1a', 'data', True, ['task:views_S1'], 'superseded'), ('task:r2_a', 'data', True, [], 'superseded')]
   and all(a['was'] == g.versions['data'][0]['is'] and a['now'] == g.current('data')['is'] for a in asks), asks)
res = deps.settle(R, ['shot:S1'], by='reopen/r1', cfg=dict(deps=True))
ck('... nobody is asked (no home, a refusal): both authors are kept as what they are, the gate lets the round go on WITH two findings, and never says holds',
   sorted(c['id'] for c in res['carried']) == ['task:S1a', 'task:r2_a'] and not res['left'] and {r['result'] for r in res['listed'] if r['state'] == 'unverified'} == {'task:S1a', 'task:r2_a'}
   and {x['result'] for x in res['findings']} == {'task:S1a', 'task:r2_a'} and deps.ok(deps.film_stale(deps.graph(R), roots=['shot:S1']))
   and deps.verdict(deps.film_stale(deps.graph(R), roots=['shot:S1'])) == 'findings', res)
(R / deps.LOG).write_text(kept)                                 # (back to the round as it was kept: the decisions below are made one by one)
farm('lock_S1are1', BLEND2, 'S1are1')
deps.refresh(R, stage='5-reopen')
g = deps.graph(R)
ck('the new data is the current version and the old one is kept; the new lock stands on the new data, the old lock on the old',
   len(g.versions['data']) == 2 and of('lock:S1are1')['data']['is'] == g.current('data')['is'] and of('lock:S1a')['data']['is'] == g.versions['data'][0]['is'])
rows = deps.film_stale(g)
found = {(r['result'], r['on']) for r in rows if r['state'] == 'superseded'}
ck('the farm ran on the new lock, the sound and the master were left: the film check names them, and the author whose module was kept without a decision',
   not deps.ok(rows) and {('sound', 'data'), ('master:film_4k.mp4', 'frames:S1'), ('proof', 'data'), ('task:S1a', 'data')} <= found
   and not [r for r, _ in found if r in ('lock:S1are1', 'frames:S1', 'shot:S1')], sorted(found))
old = [r for r in rows if r['result'] in ('lock:S1a', 'task:ck_S1a', 'task:close_S1a_t0') and r['state'] == 'superseded']
ck('the old lock is in the film only through the sound that was left (made for it); its seats are not in the film', all('sound' in r['path'] for r in old)
   and {r['result'] for r in old} <= {'lock:S1a'}, old)
line = deps.carry(R, 'task:S1a', by='reopen/r1', why='its lock was made again on the new data and its rules held', checked_by=['lock_S1are1'], cfg=dict(deps=True))
ck('the author is kept by the round\'s decision (unverified: nobody asked it); without the key carry() writes nothing',
   line is not None and line['carried']['checked_by'] == ['lock:S1are1'] and line['carried']['check']['is'] == deps.graph(R).current('lock:S1are1')['is']
   and line['carried']['ground'] == 'unverified'
   and deps.carry(R, 'task:r2_a', by='x', why='y', cfg={}) is None)
superseded = lambda: {r['result'] for r in deps.film_stale(deps.graph(R)) if r['state'] == 'superseded'}
ck('now exactly the left-overs fail the film: the sound (and the old lock behind it), the master, the proof, and the set author nobody decided about',
   superseded() == {'sound', 'lock:S1a', 'master:film_4k.mp4', 'proof', 'task:r2_a'}, sorted(superseded()))
keep = (R / deps.LOG).read_text()
res = deps.settle(R, None, by='reopen/r1', cfg=dict(deps=True))
ck('(3) the lock on the earlier data that the film still stands on (the sound that was left was made for it) is never excused: settle() leaves it, and carry() '
   'writes nothing for what a program made',
   'lock:S1a' in [r['result'] for r in res['left']] and 'lock:S1a' not in [c['id'] for c in res['carried']]
   and deps.carry(R, 'lock:S1a', by='reopen/r1', why='kept as it is', cfg=dict(deps=True)) is None and 'lock:S1a' in superseded(), [res['carried'], sorted(superseded())])
(R / deps.LOG).write_text(keep)



def reader(*args):
    with contextlib.redirect_stdout(io.StringIO()):
        return deps.main([str(R)] + list(args))


ck('the reader says so by its exit code, as text and as JSON alike (and 0 when the film is not asked for)',
   (reader('--film', '--quiet'), reader('--film', '--json'), reader('--json')) == (1, 1, 0), (reader('--film', '--quiet'), reader('--film', '--json'), reader('--json')))
said = []
lacks = lambda: (json.loads((R / 'film' / 'delivery.json').read_text()) if (R / 'film' / 'delivery.json').exists() else {}).get('lacks') or {}
off = deps.stage_end(R, '7-film', {}, said.append) is None and 'stale' not in lacks() and not said
deps.stage_end(R, '7-film', dict(deps=True), said.append)
ck('the delivery is told by the record itself, whoever else asks for the verdict or does not: at the end of a stage with a film in which left-overs stand on '
   'the replaced data, RUN/film/delivery.json gets the sentence (key `stale`) with the results by name, and the log says DOES NOT HOLD; without the key the '
   'hook writes nothing and says nothing',
   off and 'made from a version that was replaced' in lacks()['stale']['what'] and 'sound' in lacks()['stale']['what'] and 'NOT all were made' in lacks()['stale']['why']
   and any('DOES NOT HOLD' in x for x in said), [off, lacks(), said[-1:]])
t0 = clock[0]                                                   # the sound and the master are made again, for the new lock on the new data
write(R / 'soundlane' / 'in' / 'inputs.json', {k: v for k, v in PIN('a2').items() if k.startswith('data/')})
write(R / 'soundlane' / 'in' / 'picture.json', dict(shots=[dict(id='S1', version='S1are1')]))
put('film/film_4k.mp4', 'the master of S1are1')
write(R / 'stage' / '7-film.json', dict(files={'film_4k.mp4': dict(rc=0, seconds=1.0)}, sound_follow=dict(state='published', files={'sound.wav': 'w2'}, decided=clock[0], take={}),
                                      _start=t0, _end=clock[0] + 1))
deps.refresh(R, stage='7-film')
ck('the sound and the master made again: the proof that tested the old film (and the old lock behind it) and the set author are what is left',
   superseded() == {'proof', 'lock:S1a', 'task:r2_a'}, sorted(superseded()))
write(R / 'proof' / 'state.json', dict(state='done', ok=True, tests=4, failed=[], bytes=PIN('a2'), seconds=5, task='proof_scene'))
write(R / 'proof' / 'SPEC.json', dict(film='film/film_4k.mp4', shots=[dict(id='S1', blend='s/lock_S1are1/gen/out/scene_s1.blend', check='s/lock_S1are1/gen/out/check/check.json')]))
deps.refresh(R, stage='7-film')
ck('the proof run again on the new film: only the author without a decision is left', superseded() == {'task:r2_a'}, sorted(superseded()))
deps.carry(R, 'task:r2_a', by='reopen/r1', why='its module does not read the data itself', checked_by=['deps.reads'], cfg=dict(deps=True))
rows = deps.film_stale(deps.graph(R))
ck('everything the change made stale is made again and both authors were kept without being asked: nothing stale is left in the film, and the two decisions are '
   'two findings',
   deps.ok(rows) and {r['result'] for r in rows if r['state'] == 'unverified'} == {'task:S1a', 'task:r2_a'} and not [r for r in rows if r['state'] in ('superseded', 'mixed')]
   and {x['result'] for x in deps.findings(rows)} == {'task:S1a', 'task:r2_a'}, [(r['result'], r['state'], r['on']) for r in rows])
ck('... the gate on the version that goes on says the same', deps.verdict(deps.film_stale(deps.graph(R), roots=['shot:S1'])) == 'findings')
res = deps.proof_result(deps.graph(R))
ck('proof_result(): a film delivered so is NOT ok on that ground: the test fails with verdict `findings`, the findings are in the result, and the sentence names '
   'who was kept without being asked and what each session had been shown of the old version',
   res['ok'] is False and res['verdict'] == 'findings' and {x['result'] for x in res['findings']} == {'task:S1a', 'task:r2_a'} and 'NOT VERIFIED: 2 author(s)' in res['says']
   and 'task:S1a (reopen/r1; shown its files and task:views_S1)' in res['says'] and 'task:r2_a (reopen/r1; shown its files)' in res['says'], res['says'])
ck('the reader says that with an exit code of its own: 2 (nothing stale in the film, but not verified), as text and as JSON alike',
   (reader('--film', '--quiet'), reader('--film', '--json')) == (2, 2), (reader('--film', '--quiet'), reader('--film', '--json')))
deps.stage_end(R, '7-film', dict(deps=True), said.append)
ck('... and the delivery says it without any gate having asked for a verdict or read a finding: the sentence under `stale` is now NOT VERIFIED, with both '
   'authors by name and the reason that no check looks for values taken from the replaced version; the log of the stage says NOT VERIFIED (2 finding(s))',
   'NOT VERIFIED' in lacks()['stale']['what'] and 'task:S1a' in lacks()['stale']['what'] and 'task:r2_a' in lacks()['stale']['what']
   and 'no check looks for them' in lacks()['stale']['why'] and any('NOT VERIFIED (2 finding(s))' in x for x in said), [lacks(), said[-1:]])
both = deps.settle(R, None, by='reopen/r1', cfg=dict(deps=True), statements={'task:S1a': SAYS('S1a'), 'task:r2_a': SAYS('r2_a')})
res = deps.proof_result(deps.graph(R))
ck('the two authors are asked after all and each says that nothing in its work depends on the change: the decisions become statements, the film check holds, '
   'the sentence names each author, who decided and whose statement it is, and says that a statement is no verification; the reader exits with 0',
   sorted((c['id'], c['carried']['ground']) for c in both['carried']) == [('task:S1a', 'statement'), ('task:r2_a', 'statement')] and not both['findings']
   and res['ok'] is True and res['verdict'] == 'holds' and res['assumed']['n'] == 0 and res['settled']['replaced'] == {'lock:S1a': 'lock:S1are1'}
   and '2 author(s) were asked again' in res['says'] and 'which is no verification' in res['says']
   and 'task:S1a (reopen/r1, on the statement of S1a_ask1; it was shown task:views_S1)' in res['says'] and 'task:r2_a (reopen/r1, on the statement of r2_a_ask1)' in res['says']
   and (reader('--film', '--quiet'), reader('--film', '--json')) == (0, 0), res['says'])
deps.stage_end(R, '7-film', dict(deps=True), said.append)
entry = json.loads((R / 'film' / 'delivery.json').read_text()).get('stale') or {}
ck('... and the sentence is taken back from the delivery: a film on which the check holds lacks nothing on that account. The old lock, which the list of a '
   'stage still names, is told of by the record (replaced by the lock made again) and counts for nothing; the choice that was made on the earlier lock is in '
   'the entry `stale` beside the lacks, with its count: no lack, no failure', 'stale' not in lacks() and 'stale_assumed' not in lacks() and 'stale_unmade' not in lacks()
   and 'NOTHING STALE IN THE FILM (at the end of stage 7-film): holds. ' in said[-1] and '1 replaced by the same making on the version in use (lock:S1a by lock:S1are1)' in said[-1]
   and entry.get('verdict') == 'holds' and 'assumed' not in entry and entry['choices']['seats'] == ['task:ck_S1a'] and entry['choices']['pictures'] == ['lock:S1a']
   and entry['choices']['on'] == ['data'], [lacks(), entry, said[-1:]])
whole = (R / 'film' / 'delivery.json').read_text()
(R / 'film' / 'delivery.json').write_text('{ not a record')
n_said, got = len(said), deps.stage_end(R, '7-film', dict(deps=True), said.append)
(R / 'film' / 'delivery.json').write_text(whole)
ck('a delivery record that cannot be read stops nothing: the results of the stage are recorded all the same, and the log says that the delivery was NOT told',
   got is not None and any('the delivery record was NOT told' in x for x in said[n_said:]) and not any('were not recorded' in x for x in said[n_said:]), said[n_said:])

clock[0] += 10                                                  # a file the scheduler writes into the plan, and says from what
put('hand/order.json', 'the order of the shots, from the contract')
dark = lambda rid: (deps.graph(R).current(rid).get('dark') or [])
deps.refresh(R)
was = dark('plan')
line = deps.assembled(R, R / 'hand' / 'order.json', [R / 's' / 'lead' / 'gen' / 'out' / 'contracts.json', tree / 'docs' / 'DEPS.md',
                                                     R / 's' / 'lead' / 'gen' / 'out' / 'NOTES_the_session_did_not_leave.md'], dict(deps=True))
put('hand/kit.py', '# a copy of a file of the install\n')
none = deps.assembled(R, R / 'hand' / 'kit.py', [tree / 'docs' / 'DEPS.md'], dict(deps=True))
deps.refresh(R)
plan = deps.graph(R).current('plan')
ck('assembled() for a file of the plan: the file is of unknown origin before, and afterwards the plan names what it was made from (the lead\'s contract; '
   'a source in the install adds no link, nor does one that is not there (the line is written all the same); a file made from the install alone is recorded '
   'as made from nothing of the run)',
   'order.json' in was and line is not None and [e['id'] for e in line['from']] == ['task:lead'] and none is not None and none['from'] == []
   and plan['made']['order.json'] == ['file:hand/order.json'] and plan['made']['kit.py'] == ['file:hand/kit.py'] and not {'order.json', 'kit.py'} & set(plan.get('dark') or []),
   [was, line, plan.get('made'), plan.get('dark')])

# ---------------------------------------------------------------- 3b. a file system that keeps whole seconds
# The project file system gives the time of a file cut to the whole second; a task's birth and end carry fractions.
# A task that is born in the second in which its file lands in a folder (a stand-in session, a quick program) must
# not lose its file for that: who made the file is told by the bytes first, the clock only rules out and orders.
def quick(name, born, text, long=0.02):
    clock[0] = born
    task(name, 'code', out={name + '.json': text}, long=long, gap=0)


def lands(rel, text, when):
    clock[0] = when
    put(rel, text)


B = float(int(clock[0]) + 10)
quick('q_same', B + 0.25, 'made within the second its copy lands in')
lands('hand/q_same.json', 'made within the second its copy lands in', B)                # the file system says B for B + 0.3
quick('q_frac', B + 10.25, 'a file that was there before the task was born')
lands('hand/q_frac.json', 'a file that was there before the task was born', B + 10.10)  # a time with its fraction, where the file system keeps one
quick('q_late', B + 20.25, 'a file of the second before the task was born')
lands('hand/q_late.json', 'a file of the second before the task was born', B + 19)
quick('q_long', B + 30.25, 'a task that had not ended when the file was there', long=2.5)
lands('hand/q_long.json', 'a task that had not ended when the file was there', B + 30)
quick('q_first', B + 40.00, 'two tasks made these bytes')
quick('q_second', B + 42.25, 'two tasks made these bytes')
lands('hand/q_two.json', 'two tasks made these bytes', B + 42)
quick('q_e1', B + 50.10, 'two tasks of one second made these bytes')
quick('q_e2', B + 50.30, 'two tasks of one second made these bytes')
lands('hand/q_pair.json', 'two tasks of one second made these bytes', B + 50)
clock[0] = B + 60
kept = (R / 'hand' / 'q_frac.json').stat().st_mtime != B + 10    # does the file system of this test keep the fraction of a file's time?
deps.refresh(R)
plan = deps.graph(R).current('plan')
made, unknown, second = plan['made'], set(plan.get('dark') or []), set(plan.get('same_second') or [])
ck('A TASK BORN IN THE SECOND OF ITS FILE: the file is the task\'s by its bytes (a link by `hash`), and the record says that the clock could not put '
   'the two in order (`same_second`)',
   made.get('q_same.json') == ['task:q_same'] and 'q_same.json' in second and 'q_same.json' not in unknown
   and any(e['id'] == 'task:q_same' and e['basis'] == 'hash' for e in plan['from']), [made.get('q_same.json'), sorted(second), sorted(unknown)])
ck('... A WHOLE SECOND BY CHANCE where the file system keeps fractions (a time a copy carried over from one that cuts them: tar, cp -p) cannot be told '
   'from a cut one: it goes the same way (the task born within that second is matched by its bytes) and it is SAID in the record (`same_second`); %s' % (
       'this file system keeps fractions, and the file above has the time %.1f on it: that case' % B if kept else 'this file system cuts them: every time here is one'),
   (R / 'hand' / 'q_same.json').stat().st_mtime == B and made.get('q_same.json') == ['task:q_same'] and 'q_same.json' in second,
   [kept, (R / 'hand' / 'q_same.json').stat().st_mtime, B, made.get('q_same.json'), sorted(second)])
ck('... the clock still rules out what it can: a file of the second BEFORE the task was born, and a task that had not ended a second after the file\'s '
   'second, are not matched (nobody is known to have made those files)',
   {'q_late.json', 'q_long.json'} <= unknown and not {'q_late.json', 'q_long.json'} & second
   and 'task:q_late' not in made.get('q_late.json', []) and 'task:q_long' not in made.get('q_long.json', []), [made.get('q_late.json'), made.get('q_long.json'), sorted(unknown)])
ck('... a file\'s time that carries its fraction is no whole second: a task born after it did not make the file (this file system %s the fraction)' % (
    'keeps' if kept else 'cuts'), ('q_frac.json' in unknown and 'q_frac.json' not in second) if kept else (made.get('q_frac.json') == ['task:q_frac'] and 'q_frac.json' in second),
   [kept, made.get('q_frac.json'), sorted(second)])
ck('... two tasks wrote equal bytes: the one the clock is sure of (ended and born before the file\'s time) is taken and nothing is said; of two born '
   'within the file\'s second the last one that ended, and it is said',
   made.get('q_two.json') == ['task:q_first'] and 'q_two.json' not in second and made.get('q_pair.json') == ['task:q_e2'] and 'q_pair.json' in second,
   [made.get('q_two.json'), made.get('q_pair.json'), sorted(second)])

# ---------------------------------------------------------------- 4. the two hooks in lib.py
called = []                                                     # (the gate in lib.py itself: with the key off the module is not even asked)
_stage_end, _sources = deps.stage_end, deps.sources
deps.stage_end = lambda *a, **k: (called.append('stage_end'), _stage_end(*a, **k))[1]
deps.sources = lambda *a, **k: (called.append('sources'), _sources(*a, **k))[1]
(run / 'hand' / 'x.txt').write_text('given')
d = lib.new_session('off_a', 'Look.', 'judge', files=[(run / 'hand' / 'x.txt', 'x.txt')], pool=None, warm=False, agents=False)
res = lib.stage('t-off', lambda: dict(done=1))
ck('without the key: new_session() leaves no sources.json, stage() no RUN/deps, and the run\'s config was not read for others',
   not (d / 'sources.json').exists() and not (run / 'deps').exists() and res['done'] == 1 and lib.C.CFG is None, [sorted(p.name for p in d.iterdir()), lib.C.CFG])
ck('THE GATE IN lib.py (K0): without the key lib._deps() is None and neither hook of the record is called at all (the module\'s own check of the key is a second '
   'one, not the only one)', lib._deps() is None and called == [], called)
write(run / 'config.json', dict(lib.read_json(run / 'config.json'), deps=True))
(run.parent / 'elsewhere.txt').write_text('made outside the run')
d2 = lib.new_session('on_a', 'Look.', 'judge', files=[(run / 'hand' / 'x.txt', 'x.txt'), (run / 'hand', 'all'), (tree / 'docs' / 'DEPS.md', 'DEPS.md'),
                                                      (run.parent / 'elsewhere.txt', 'e.txt')], pool=None, warm=False, agents=False)
lib.stage('t-on', lambda: dict(done=2))
src = lib.read_json(d2 / 'sources.json', {})
ck('with the key: sources.json says where each file was taken from (a folder file by file), and the end of a stage writes the log',
   src.get('x.txt') == 'hand/x.txt' and src.get('all/x.txt') == 'hand/x.txt' and (run / deps.LOG).is_file()
   and (lib.read_json(d2 / 'attachments.json') or {}).keys() == (lib.read_json(d / 'attachments.json') or {}).keys() | {k for k in src if k != 'x.txt'}, src)
ck('... and with the key lib._deps() is the module, and each hook was called once: sources() by new_session(), stage_end() by stage()',
   lib._deps() is deps and called == ['sources', 'stage_end'], called)
deps.stage_end, deps.sources = _stage_end, _sources
ck('... a file of the install is named as that, any other file by its whole path',
   src.get('DEPS.md') == 'install:docs/DEPS.md' and src.get('e.txt') == str((run.parent / 'elsewhere.txt').resolve()), src)
ck('the session folders of both are the same but for sources.json', sorted(p.name for p in d2.iterdir()) == sorted([p.name for p in d.iterdir()] + ['sources.json']),
   [sorted(p.name for p in d.iterdir()), sorted(p.name for p in d2.iterdir())])
log = (run / 'sched.log').read_text() if (run / 'sched.log').exists() else ''
ck('the record says in sched.log what it wrote, and nothing went wrong in it', 'deps:' in log and 'were not recorded' not in log, log[-400:])

print(('FAILED (%d): %s' % (len(bad), '; '.join(bad))) if bad else
      'deps_run: a run folder is read into the record, the log keeps what was made from what, a kept reopen with left-overs fails the film check, the hooks write only with the key')
sys.exit(1 if bad else 0)
