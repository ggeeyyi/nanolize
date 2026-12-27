# Copyright (c) 2026 NVIDIA CORPORATION & AFFILIATES. All rights reserved.
# SPDX-License-Identifier: Apache-2.0

"""closing.py: five guards, each held by a row of its own. What a version that was not kept had cured counts only where
its look saw the element inside the frames the plan gives it; one seat's dismissal does not stand against the judges
who rejected the element; an answer that is not in the form of its schema is no answer; a label is upheld only where
every thing the seat names is locked; a seat's answer is not written over what another door settled since the seat was
asked. Seats are stand-ins; the looks and the seats' questions are records written here."""
import json
import sys
import tempfile
from pathlib import Path

tree = Path(sys.argv[1]).resolve()
sys.path.insert(0, str(tree))
import c2vtree  # noqa: E402,F401  (the modules in the group folders of the install are found from here on)
import lib       # noqa: E402
import pilots    # noqa: E402
import closure   # noqa: E402
import closing   # noqa: E402

tmp = Path(tempfile.mkdtemp(prefix='closing_guards-'))
lib.C.S = tmp / 's'
quiet = lambda *a, **k: None  # noqa: E731
rd = lambda p: json.loads(Path(p).read_text())  # noqa: E731
BOTH = dict(fable=True)                                # two families of judges, three seats each
CLOCK = [1000.0]


def rec(codex, claude, what='the grip', **kw):
    """The record of a close look: so many of three judges of each family reject the element."""
    raised = max(codex, claude) >= 2
    return dict(dict(status='examined', what=what, kind='contact', named='contact', findings=['touches (2 of 6 judges): it floats'] if raised else [],
                     level='address' if min(codex, claude) >= 2 else 'advise' if raised else 'none', frame=40,
                     votes=dict(codex=dict(asked=3, answered=3, fail=codex), claude=dict(asked=3, answered=3, fail=claude))), **kw)


def looks(run, tag, elements, **frames):
    """The close look at version `tag` of the shot. frames: {element: the frames the plan gives it}."""
    d = pilots.load(run)
    d['looks'][tag] = dict(shot='S1', close=elements)
    pilots.save(run, d)
    pilots.write(pilots.state_file(run, 'S1', tag), dict(tag=tag, sid='S1', elements=[dict(k=k, **({'frames': frames[k]} if k in frames else {})) for k in elements]))


def hands_on(run, **shots):
    """The record of the stage that hands the versions of the shots on to the farm, as the fix stage leaves it."""
    CLOCK[0] += 1.0
    closure.write(Path(run) / 'stage' / '5-fix.json', dict(
        _start=CLOCK[0] - 0.5, _end=CLOCK[0], shots={sid: dict(version=v, dir=str(Path(run) / ('lock_' + v) / 'work' / 'out')) for sid, v in shots.items()}))


def seated(run, *names):
    """The run's own records of a judging seat, as the scheduler leaves them: that it was started with the form it
    answers by (tasks/<name>.json) and that it ended with an answer (q/done/<name>.json)."""
    for n in names:
        closure.write(run / 'tasks' / (n + '.json'), dict(name=n, dir=str(run / 's' / n), kind='claude', question='q:' + n, born=1.0, schema='schema.json', answer='answer.json'))
        closure.write(run / 'q' / 'done' / (n + '.json'), dict(name=n, rc=0, kind='claude', question='q:' + n, generation='g1'))


item = lambda run, fid: next(x for x in closure.items(run, 'S1') if x['id'] == fid)  # noqa: E731

# ---------------------------------------------------------------- 1. a look outside the element's frames cured nothing
# The first look raised the lamp and the lid. The fix version was looked at and not kept. Its look raises neither: it saw
# the lamp at frame 40, inside the frames 30 to 50 the plan gives it, and the lid at frame 10, outside them. A look at
# another frame proves nothing about the lid: only the lamp was cured in the version that was not delivered
run = tmp / 'frames'
run.mkdir()
looks(run, 'S1a', dict(t1=rec(0, 3, what='the lamp'), t2=rec(0, 3, what='the lid')))
closure.follow(run, 'S1', 'S1a')
looks(run, 'S1fix', dict(t1=rec(0, 0, what='the lamp'), t2=rec(0, 0, what='the lid', frame=10)), t1=[30, 50], t2=[30, 50])
WHY = 'the grip passes 8 of 12 judges, before it passed 6 of 6 (two looks at the fix)'
out = closing.undelivered(run, dict(BOTH, closure_refused_cures='report'), 'S1', 'S1a', [dict(tag='S1fix', why=WHY)], log=quiet)
assert item(run, 'close:S1:t1')['undelivered']['version'] == 'S1fix' and item(run, 'close:S1:t1')['undelivered']['passes'] == [6, 0], item(run, 'close:S1:t1')
assert out == ['close:S1:t1'] and 'undelivered' not in item(run, 'close:S1:t2'), (out, item(run, 'close:S1:t2'))
print('a version that was not kept: what its look saw outside the element\'s frames is no cure', flush=True)

# ---------------------------------------------------------------- 2. one seat against the judges who rejected the element
# Four of six judges rejected the grip. The triage seat, a judging seat of the run that ended, was shown a picture of it
# in a question of two findings and dismissed it, with no fact on record: nothing else is missing, and its word alone does
# not stand against the four. The same seat's dismissal of the sky, which no judge rejected, is a look of one seat
run = tmp / 'judges'
run.mkdir()
looks(run, 'S1a', dict(t0=rec(2, 2)))
closure.follow(run, 'S1', 'S1a')
hands_on(run, S1='S1a')
seated(run, 'triage_S1')
sky = closure.add(run, 'real', 'S1', 'sky', 'the sky is flat', version='S1a', pictures=['x.png'])['id']
closure.write(run / 'closure' / 'S1' / 'pre.json', dict(name='triage_S1', answered='triage_S1', ids={'F1': 'close:S1:t0', 'F2': sky}, pictures=[['x.png', 'F1.png'], ['y.png', 'F2.png']]))
closure.settle(run, 'close:S1:t0', 'dismissed', 'triage_S1', 'a viewer would not see it')
closure.settle(run, sky, 'dismissed', 'triage_S1', 'overcast as planned')
rows = {r['id']: r for r in closing.classify(run)}
assert rows[sky]['kind'] == 'one_seat_look' and rows[sky]['record']['closing']['lacks'] == [], rows[sky]
assert rows['close:S1:t0']['kind'] == 'single_seat', rows['close:S1:t0']
assert rows['close:S1:t0']['record']['closing']['lacks'] == ['it stands against 4 judges who rejected the element'], rows['close:S1:t0']['record']
print('one seat\'s dismissal against four judges who rejected the element is no closing; where no judge rejected it, it is one seat\'s look', flush=True)

# ---------------------------------------------------------------- the seat that is asked what a cure needs
FACT = dict(locked=[], free=[], lens=None, acted=False, verdict='unchecked', why='no record of the run names what the request would have to change')
SEAT = 'label_S1_still'
ACT = dict(BOTH, closure_label='act')


def still(name, *keys):
    """A shot whose version S1fix goes on with findings that are still there (each a note for the author of the fix),
    and the seat that is asked what a cure of each needs: the record of its question, as the door leaves it when the
    seat has been asked. The path of the cup is a channel of the locked data. Returns (the run, the findings' ids)."""
    run = tmp / name
    run.mkdir()
    closure.write(run / 'hand' / 'contracts.json', dict(shots=[dict(id='S1', frames=48)], data=dict(channels=[dict(name='cup', what='the path of the cup')])))
    ids = []
    for k in keys:
        ids.append(closure.add(run, 'real', 'S1', k, 'the %s is wrong' % k, version='S1fix')['id'])
        closure.settle(run, ids[-1], 'note', 'triage_S1', 'for the author of the fix')
    keyed = {'L%d' % (i + 1): fid for i, fid in enumerate(ids)}
    CLOCK[0] += 1.0
    closure.write(closing.still_file(run, 'S1', 'S1fix'), dict(
        sid='S1', tag='S1fix', kept=True, stage='asked', at=CLOCK[0], facts={fid: dict(FACT) for fid in ids}, ids=keyed, depends=None,
        was={fid: ['note', 'triage_S1'] for fid in ids}, seats=[dict(name=SEAT, model='codex', prompt='What does a cure need?')], prompt='What does a cure need?',
        questions=[dict(seat=SEAT, keys=list(keyed), findings=ids)], pictures=[], minutes=6, asked=[SEAT]))
    return run, ids


def says(key, **more):
    """The seat's answer about one finding: no cure in the fix session's reach, a cure needs the cup's channel."""
    return dict(dict(id=key, in_reach='no', needs=['data#ch:cup'], cure='none', reason='the cup rides the data'), **more)


heard = lambda run, ans: closing._panel_step(run, closing.still_file(run, 'S1', 'S1fix'), closing.LABEL_SCHEMA, answer=lambda n: ans, finished=lambda n: True, final=True)  # noqa: E731
step = lambda run, ans: closing.still_step(run, ACT, 'S1', 'S1fix', answer=lambda n: ans, finished=lambda n: True, final=True, log=quiet)  # noqa: E731
result = lambda run, fid: rd(closing.still_file(run, 'S1', 'S1fix'))['result'][fid]  # noqa: E731

# ---------------------------------------------------------------- 3. an answer that is not in the form is no answer
# The seat's answer lacks a field of the form (`cure`). It is no answer: nobody has said what a cure needs, and the
# finding is not left on it
run, (hem,) = still('form', 'hem')
bad = dict(items=[{k: v for k, v in says('L1').items() if k != 'cure'}])
assert heard(run, bad) == (True, {}), heard(run, bad)
assert step(run, bad)
it, r = item(run, hem), result(run, hem)
assert r['verdict'] == 'unchecked' and r['seat'] is None and 'no seat answered' in r['why'], r
assert (it['state'], it['by']) == ('note', 'triage_S1') and it['label']['check']['verdict'] == 'unchecked', it
# the control: the same answer in the form is heard, and the finding is left with what a cure needs
run, (hem,) = still('form_ok', 'hem')
good = dict(items=[says('L1')])
assert heard(run, good) == (True, {SEAT: good}), heard(run, good)
assert step(run, good)
it, r = item(run, hem), result(run, hem)
assert r['verdict'] == 'upheld' and r['seat'] == SEAT and r['needs'] == ['data#ch:cup'] and r['reach'] == 'data', r
assert (it['state'], it['by']) == ('left', 'label') and it['needs'] == ['data#ch:cup'] and it['open_reason']['class'] == 'upstream_not_offered', it
print('an answer that is not in the form of its schema is no answer of the seat', flush=True)

# ---------------------------------------------------------------- 4. upheld only where every thing the seat names is locked
# The seat names the cup's channel, which is locked, beside a thing the run's records do not know, and beside the shot's
# own lens, which the fix session may change: one locked row among them is no ground to leave the finding
TABLE = [dict(id='data#ch:cup', kind='data', locked=True), dict(id='shot:S1#lens', kind='shot', locked=False)]
for needs in (['data#ch:cup', 'the grade of the film'], ['data#ch:cup', 'shot:S1#lens']):
    v = closing._label_verdict(TABLE, dict(FACT), says('L1', needs=needs))
    assert v['verdict'] == 'unchecked' and v['needs'] == ['data#ch:cup'] and v['reach'] is None, (needs, v)
v = closing._label_verdict(TABLE, dict(FACT), says('L1'))
assert v['verdict'] == 'upheld' and v['needs'] == ['data#ch:cup'] and v['reach'] == 'data', v
run, (hem,) = still('every', 'hem')
assert step(run, dict(items=[says('L1', needs=['data#ch:cup', 'the grade of the film'])]))
it, r = item(run, hem), result(run, hem)
assert r['verdict'] == 'unchecked' and r['seat'] == SEAT and r['needs'] == ['data#ch:cup'], r
assert (it['state'], it['by']) == ('note', 'triage_S1') and it['label']['check']['verdict'] == 'unchecked' and not it.get('needs'), it
print('a label is upheld only where every thing the seat names is a locked row of the table', flush=True)

# ---------------------------------------------------------------- 5. what another door settled since the seat was asked
# The seat is asked about the hem and the cuff. Before it answers, the seat of the scene's end dismisses the cuff. The
# answer is written on the hem; the cuff stays as that door left it, and the record of the question says so
run, (hem, cuff) = still('since', 'hem', 'cuff')
closure.settle(run, cuff, 'dismissed', 'triage_end_S1', 'a viewer would not see it')
led = item(run, cuff)
assert step(run, dict(items=[says('L1'), says('L2')]))
assert item(run, cuff) == led and (led['state'], led['by']) == ('dismissed', 'triage_end_S1') and 'label' not in led, item(run, cuff)
assert result(run, cuff)['overtaken'] == 'dismissed by triage_end_S1 since it was asked about' and result(run, cuff)['verdict'] == 'upheld', result(run, cuff)
it = item(run, hem)
assert (it['state'], it['by']) == ('left', 'label') and 'overtaken' not in result(run, hem), (it, result(run, hem))
print('a seat\'s answer is not written over what another door settled since the seat was asked', flush=True)
print('closing_guards: ok')
