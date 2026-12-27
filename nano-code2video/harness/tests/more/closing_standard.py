# Copyright (c) 2026 NVIDIA CORPORATION & AFFILIATES. All rights reserved.
# SPDX-License-Identifier: Apache-2.0

"""closing.py without a scheduler: the margin a cure needs, the second panel for a cure one judge decides, what each
settlement of a scene is worth by the closing standard, the bound on a triage question and what the locked data
says about a moment. Judges are stand-ins; the looks are records written here. Without the keys nothing changes."""
import json
import struct
import sys
import tempfile
import zipfile
import zlib
from pathlib import Path

tree = Path(sys.argv[1]).resolve()
sys.path.insert(0, str(tree))
import c2vtree  # noqa: E402,F401  (the modules in the group folders of the install are found from here on)
import lib       # noqa: E402
import pilots    # noqa: E402
import closure   # noqa: E402
import closing   # noqa: E402

tmp = Path(tempfile.mkdtemp(prefix='closing_standard-'))
lib.C.S = tmp / 's'
quiet = lambda *a, **k: None  # noqa: E731
rd = lambda p: json.loads(Path(p).read_text())  # noqa: E731
BOTH = dict(fable=True)                                # two families of judges, three seats each


CLOCK = [1000.0]


def stage_rec(path, rec):
    """A stage's record as the scheduler's stage() writes it (common/lib.py): with the times the stage started and ended. Every record written by this
    helper ends a second after the one before; a record that carries its times already (one read back and written again) keeps them. A row about a
    record that says no time writes it with closure.write."""
    CLOCK[0] += 1.0
    closure.write(path, dict(dict(_start=CLOCK[0] - 0.5, _end=CLOCK[0]), **rec))


def planned(run, **shots):
    """The farm's plan as stage_farm writes it (farm/plan.json: a group for each shot with its `sid` and `version`, and when it was made): what is rendered,
    and so what the film is cut from. Written after every stage record this test has written so far."""
    CLOCK[0] += 1.0
    closure.write(Path(run) / 'farm' / 'plan.json', dict(groups=[dict(sid=sid, version=v, frames=48) for sid, v in shots.items()], created=CLOCK[0], chunks=1))


def hands_on(run, stage='5-fix', **shots):
    """The record of the stage that hands the versions of the shots on to the farm, as the fix stage leaves it: {shot: the version that goes on}."""
    stage_rec(Path(run) / 'stage' / (stage + '.json'), dict(shots={sid: dict(version=v, dir=str(Path(run) / ('lock_' + v) / 'work' / 'out')) for sid, v in shots.items()}))


def seated(run, *names, kind='claude', ended=True, form=('schema', 'answer'), **end):
    """The run's own records of a session, as the scheduler leaves them: that it was started (tasks/<name>.json, the journal written when a task is handed
    out; a seat that judges carries the form it answers by, `schema` and `answer`, as lib._ask writes them) and, with `ended`, that it ended with an answer
    (q/done/<name>.json: rc 0 and the task's own question). kind "cmd": a program's task (no form). form: which of the two the journal carries. end: other
    fields of the record of its end."""
    for n in names:
        closure.write(run / 'tasks' / (n + '.json'), dict(dict(name=n, dir=str(run / 's' / n), kind=kind, question='q:' + n, born=1.0),
                                                           **({k: k + '.json' for k in form} if kind != 'cmd' else {})))
        if ended:
            closure.write(run / 'q' / 'done' / (n + '.json'), dict(dict(name=n, rc=0, kind=kind, question='q:' + n, generation='g1'), **end))


def triaged(run, seat, *fids):
    """The run's own records of a triage seat that settled these findings: a judging seat that ended (seated) and the record of its question (closure/end/), which
    held each of them with a picture of its own."""
    seated(run, seat)
    f = run / 'closure' / 'end' / (seat + '.json')
    st = rd(f) if f.is_file() else dict(name=seat, answered=seat, ids={}, pictures=[])
    for fid in fids:
        k = 'F%d' % (len(st['ids']) + 1)
        st['ids'][k] = fid
        st['pictures'].append(['x.png', k + '.png'])
    closure.write(f, st)


_begin = closing._panel_begin


def _begin_seated(run, f, st, schema, ask=None, log=print):
    """A door of closing.py asks its seats through `ask`, and the scheduler behind the real one journals every seat it starts. The `ask` of this test starts
    nothing: the run's records of the seats a door asked are written here, from the door's own record of whom it asked (`asked`). The standard reads
    them for every closing that counts seats, also one that is read from the answer of the seats of closure_verify alone. (A ledger that is written by
    hand goes through no door: its rows seat their runs themselves, and the rows about a run with no such record are of that kind.)"""
    out = _begin(run, f, st, schema, ask=ask, log=log)
    seated(Path(run), *((out or {}).get('asked') or []))
    return out


closing._panel_begin = _begin_seated


def rec(codex, claude, what='the grip', level=None, **kw):
    """The record of a close look: so many of three judges of each family reject the element."""
    raised = max(codex, claude) >= 2
    return dict(dict(status='examined', what=what, kind='contact', named='contact', findings=['touches (2 of 6 judges): it floats'] if raised else [],
                     level=level or ('address' if min(codex, claude) >= 2 else 'advise' if raised else 'none'), frame=40,
                     votes=dict(codex=dict(asked=3, answered=3, fail=codex), claude=dict(asked=3, answered=3, fail=claude))), **kw)


def looks(run, tag, **elements):
    d = pilots.load(run)
    d['looks'][tag] = dict(shot='S1', close=elements)
    pilots.save(run, d)
    pilots.write(pilots.state_file(run, 'S1', tag), dict(tag=tag, sid='S1', elements=[dict(k=k) for k in elements]))


def scene(name):
    """A shot whose first look raised three elements; two went to the author, one is still open."""
    run = tmp / name
    run.mkdir()
    looks(run, 'S1a', t0=rec(0, 2), t1=rec(0, 3), t2=rec(0, 2, what='the lid'))
    closure.follow(run, 'S1', 'S1a')
    for k in ('t0', 't1'):
        closure.settle(run, 'close:S1:%s' % k, 'note', 'triage_S1', 'for the author of the fix')
    looks(run, 'S1fix', t0=rec(0, 1), t1=rec(0, 1), t2=rec(0, 1, what='the lid'))
    hands_on(run, S1='S1fix')                           # the fix stage hands S1fix on
    return run


item = lambda run, k: next(x for x in closure.items(run, 'S1') if x['id'] == 'close:S1:' + k)  # noqa: E731

# ---------------------------------------------------------------- 1. the margin
assert closing.cure('flag', [4, 2], [5, 1]) is None, 'as before: a look that does not raise it cures it'
assert 'fewer than 2 judges' in closing.cure('drop', [4, 2], [5, 1]) and closing.cure('drop', [4, 2], [6, 0]) is None
assert closing.cure('drop', [3, 3], [5, 1]) is None and closing.cure('drop', [4, 2], [5, 1], drop=1) is None
assert 'still rejects' in closing.cure('clear', [4, 2], [5, 1]) and closing.cure('clear', [4, 2], [6, 0]) is None
assert 'fewer judges answered' in closing.cure('clear', [4, 2], [5, 0]), 'a judge who did not answer cures nothing'
assert 'not on record' in closing.cure('drop', None, [6, 0])
assert closing.cure('drop', [4, 2], [9, 1], scale=.6) and closing.cure('drop', [4, 2], [10, 0], scale=.6) is None, 'a larger second panel is measured by shares'
assert closing.scale({}) is None and closing.scale(dict(closure_second_judges=3)) is None and closing.scale(dict(closure_second_judges=5)) == .6
assert closing.second_cfg(dict(a=1)) == dict(a=1) and closing.second_cfg(dict(closure_second_judges=5))['pilot_close_judges'] == 5
assert closing.flip(rec(0, 1)) == 1 and closing.flip(rec(0, 0)) == 2 and closing.flip(dict(status='not examined')) is None
assert closure.regression(rec(0, 0), rec(1, 1)) and closure.regression(rec(0, 0), dict(rec(0, 0), votes=dict(
    codex=dict(asked=5, answered=5, fail=1), claude=dict(asked=5, answered=5, fail=1))), scale=.6) is None, 'two of ten are not two of six'
for bad in (dict(closure_standard='yes'), dict(closure_cure='margin'), dict(closure_repeat=-1), dict(closure_label='on'), dict(closure_verify_seats=0),
            dict(closure_data_facts='yes'), dict(closure_label_min=-1), dict(closure_triage_load=1.5)):
    try:
        closure.validate(bad)
        raise SystemExit('accepted %r' % bad)
    except ValueError:
        pass
closure.validate(dict(closure_standard='act', closure_cure='drop', closure_repeat=1, closure_second_judges=5, closure_label='act', closure_verify='report',
                      closure_verify_seats=2, closure_triage_load=12, closure_data_facts=True))
print('the margin: flag as before, drop asks what "worse" asks, clear asks every judge; a panel of another size by shares', flush=True)

# ---------------------------------------------------------------- 2. a cure that one judge decides
off = scene('off')
closure.follow(off, 'S1', 'S1fix', {})
assert [item(off, k).get('after') for k in ('t0', 't1')] == ['cured', 'cured'] and 'cure_rule' not in item(off, 't0')
assert item(off, 't2')['state'] == 'dismissed' and item(off, 't2')['by'] == 'rule', 'as before: the next look takes an open finding back'
kinds = {r['id']: r['kind'] for r in closing.classify(off)}
assert kinds == {'close:S1:t0': 'margin_one', 'close:S1:t1': 'closed_evidence', 'close:S1:t2': 'margin_one'}, kinds

drop = scene('drop')
cfg = dict(BOTH, closure_cure='drop')
closure.follow(drop, 'S1', 'S1fix', cfg)
a, b, c = (item(drop, k) for k in ('t0', 't1', 't2'))
assert a['after'] == 'unverified' and a['cure_rule'] == 'drop' and '1 of 6 judges reject it, before 2 of 6' in a['after_why'], a
assert b['after'] == 'cured' and 'cure_rule' not in b, 'two judges fewer: cured'
assert c['state'] == 'open' and c['after'] == 'unverified' and c['after_version'] == 'S1fix', 'a look that one judge decides takes nothing back'
at = [x['at'] for x in (a, b, c)]
closure.follow(drop, 'S1', 'S1fix', cfg)
assert [item(drop, k).get('after') for k in ('t0', 't1', 't2')] == ['unverified', 'cured', 'unverified'], 'the same call again: the same'
assert item(drop, 't2')['at'] == at[2] and item(drop, 't1')['at'] == at[1]
kinds = {r['id']: r['kind'] for r in closing.classify(drop)}
assert kinds == {'close:S1:t0': 'note_not_followed', 'close:S1:t1': 'closed_evidence', 'close:S1:t2': 'open'}, kinds

clear = scene('clear')
closure.follow(clear, 'S1', 'S1fix', dict(BOTH, closure_cure='clear'))
assert [item(clear, k).get('after') for k in ('t0', 't1')] == ['unverified', 'unverified'] and item(clear, 't2')['state'] == 'open'
print('a cure by one judge: kept with the default, not verified with closure_cure drop; an open finding is not taken back by it', flush=True)

# ---------------------------------------------------------------- 3. the second panel
card = [i['id'] for i in pilots.cards(False)['contact']['items']]
said = lambda fail: dict(checks=[dict(id=card[0], verdict='fail' if fail else 'pass', note='it floats' if fail else 'none')],  # noqa: E731
                         accept='fail' if fail else 'pass', reason='it floats' if fail else 'none')


def panel(name, second):
    """The fix look of scene(): t0 is cured by one judge. The first panel's judges answer as its record says; the
    second panel's judges answer `second` ({seat: rejects}, a seat that is missing stays silent)."""
    run = scene(name)
    first = [dict(name='close_S1fix_t0_%s%d' % (m, j), family=m) for m in ('codex', 'claude') for j in range(3)]
    e = dict(k='t0', kind='contact', named='contact', what='the grip', source='plan', picture=str(run / 'crop.png'), judges=first)
    pilots.write(pilots.state_file(run, 'S1', 'S1fix'), dict(tag='S1fix', sid='S1', lock=str(run / 'lock'), elements=[e, dict(k='t1'), dict(k='t2')]))
    cfg = dict(BOTH, closure_repeat=1)
    closure.follow(run, 'S1', 'S1fix', cfg)
    asked = []
    st = closing.repeat_begin(run, cfg, 'S1', 'S1fix', ask=lambda name, prompt, pics, schema, **kw: asked.append((name, schema, kw['model'], [n for _, n in pics])))
    got = {j['name']: said(j['name'] == 'close_S1fix_t0_claude0') for j in first}
    got.update({n: said(f) for n, f in second.items()})
    done = closing.repeat_step(run, cfg, 'S1', 'S1fix', answer=got.get, finished=lambda n: n in got, final=True)
    assert done and st['stage'] == 'asked'
    return run, asked


run, asked = panel('twice', {'closeb_S1fix_t0_%s%d' % (m, j): False for m in ('codex', 'claude') for j in range(3)})
assert [a[0] for a in asked] == ['closeb_S1fix_t0_%s%d' % (m, j) for m in ('codex', 'claude') for j in range(3)], asked
assert asked[0][1] == 'close_schema.json' and asked[0][3] == ['CROP.png'] and {a[2] for a in asked} == {'codex', 'claude'}
it = item(run, 't0')
assert it['after'] == 'cured' and it['repeat']['level'] == 'none' and it['repeat']['passes'] == [11, 1] and len(it['repeat']['judges']) == 6, it
assert {r['id']: r['kind'] for r in closing.classify(run)}['close:S1:t0'] == 'closed_evidence', 'two panels that do not raise it are a closing'
assert closing.repeat_begin(run, dict(BOTH, closure_repeat=1), 'S1', 'S1fix', ask=lambda *a, **k: 1 / 0)['stage'] == 'done', 'asked once'

run, _ = panel('raised', {'closeb_S1fix_t0_claude0': True, 'closeb_S1fix_t0_claude1': True, 'closeb_S1fix_t0_claude2': True,
                          'closeb_S1fix_t0_codex0': False, 'closeb_S1fix_t0_codex1': False, 'closeb_S1fix_t0_codex2': False})
it = item(run, 't0')
assert it['after'] == 'still' and it['cure_rule'] == 'repeat' and it['after_level'] == 'advise' and 'two panels together' in it['after_why'], it
assert {r['id']: r['kind'] for r in closing.classify(run)}['close:S1:t0'] == 'note_not_followed'

run, _ = panel('silent', {})
it = item(run, 't0')
assert it['after'] == 'unverified' and 'gave no answer' in it['after_why'], 'a panel that did not answer confirms nothing'

run = scene('norepeat')
closure.follow(run, 'S1', 'S1fix', BOTH)
assert closing.repeat_begin(run, BOTH, 'S1', 'S1fix', ask=lambda *a, **k: 1 / 0)['stage'] == 'done' and 'repeat' not in item(run, 't0'), 'without the key nobody is asked'
print('the second panel: asked once about a cure that one judge decides; cured by both, still when together they raise it, not verified when silent', flush=True)

# ---------------------------------------------------------------- 4. what each settlement is worth
run = tmp / 'worth'
run.mkdir()
hands_on(run, S1='S1a')                                 # S1a goes on: the owner's lock S1aowner1 raised its finding again and was not kept
seated(run, 'triage_S1', 'qcj_f_S1_flicker')           # the two seats are judging seats of the run that ended (the run's own records of them)
rows = [
    ('critic', 'S1', 'n1', 'the lamp is too bright', dict(version='round1'), ('note', 'critic', 'see the notes before round two')),
    ('qc', 'S1', 'flicker', 'a flicker', dict(version='S1a'), ('explained', 'qcj_f_S1_flicker', 'a planned lamp')),
    ('qc', 'S1', 'flicker2', 'a flicker later', dict(version='S1a', proxy='a flicker at frame 40'), ('explained', 'qcj_f_S1_flicker', 'a planned lamp')),
    ('real', 'S1', 'sky', 'the sky is flat', dict(version='S1a', pictures=['x.png']), ('dismissed', 'triage_S1', 'overcast as planned')),
    ('real', 'S1', 'wall', 'the wall is flat', dict(version='S1a'), ('dismissed', 'triage_S1', 'as planned')),
    ('review', 'S1', 'motion1', '1. the cup arrives late', dict(version='S1a'), ('left', 'sched', 'the data is fixed since stage 2: no later session may move what the data moves')),
    ('qc', 'S1', 'step', 'a step', dict(version='S1a'), ('explained', 'rule', 'the plan cuts here')),
    ('election', 'S1', 'ck_0', 'the flame is uniform', dict(version='S1a', element='the flame', question='Are the flames uniform?'), ('repair', 'owner', 'confirmed on S1aowner1')),
    ('relock', 'S1', 'ck_2', 'the flame crowns are uniform', dict(version='S1aowner1', element='the flame'), ('left', 'owner', 'a new finding on the last lock cannot start another round')),
    ('compose', 'S1', 'cross', 'two things cross', dict(version='S1a'), ('left', 'closure', 'no seat settled it')),
    ('session', 'S1', 'w01_unobserved', 'w01 (ROOM, unobserved) Other packages were proxies in this build. Verify the insert during assembly.',
     dict(version='w01', kind='unobserved'), ('dismissed', 'triage_S1', 'a note from a build with stand-ins, and nothing looks wrong in the frames')),
]
for source, shot, key, text, more, (state, by, why) in rows:
    closure.settle(run, closure.add(run, source, shot, key, text, **more)['id'], state, by, why)
with closure.ledger(run) as d:                          # what the owner's check wrote beside its repair
    next(x for x in d['items'] if x['id'] == 'election:S1:ck_0')['owner_checks'] = [dict(votes=[dict(name='ownercheck1_ck_0', answer=dict(outcome='cured'))])]
# the triage seat's question: it was shown the sky, not the wall
closure.write(run / 'closure' / 'S1' / 'pre.json', dict(name='triage_S1', answered='triage_S1', ids={'F1': 'real:S1:sky', 'F2': 'real:S1:wall'}, pictures=[['x.png', 'F1.png']]))
want = {'critic:S1:n1': 'note_not_followed', 'qc:S1:flicker': 'one_seat_look', 'qc:S1:flicker2': 'proxy', 'real:S1:sky': 'one_seat_look', 'real:S1:wall': 'single_seat',
        'review:S1:motion1': 'label_unchecked', 'qc:S1:step': 'closed_rule', 'election:S1:ck_0': 'raised_again', 'relock:S1:ck_2': 'open_reason',
        'compose:S1:cross': 'unexamined', 'session:S1:w01_unobserved': 'single_seat'}
got = {r['id']: r['kind'] for r in closing.classify(run)}
assert got == want, {k: (got[k], want[k]) for k in want if got[k] != want[k]}
assert {r['id'] for r in closing.classify(run) if r['group'] == 'measures'} == {'compose:S1:cross', 'session:S1:w01_unobserved'}
before = closure.load(run)
assert 'standard' not in closure.summary(run, {}), 'without the key the report is what it was'
s = closure.summary(run, dict(closure_standard='report'))['standard']
assert s['findings'] == dict(note_not_followed=1, one_seat_look=2, proxy=1, single_seat=1, label_unchecked=1, closed_rule=1, raised_again=1, open_reason=1), s
assert s['measures'] == dict(unexamined=1, single_seat=1) and sorted(s['not_met']) == sorted(k for k, v in want.items() if v in closing.NOT_MET)
assert closure.load(run) == before, 'a report writes nothing into the items'

d = closure.load(run)
assert closing.enforce(run, dict(closure_standard='report'), d) == [] and [x['state'] for x in d['items']] == [x['state'] for x in before['items']]
by_id = {x['id']: x for x in d['items']}
assert by_id['qc:S1:step']['closing']['by'] == 'rule:rule' and by_id['critic:S1:n1']['open_reason']['class'] == 'unverified'
assert by_id['review:S1:motion1']['open_reason']['class'] == 'unverified' and by_id['relock:S1:ck_2']['open_reason']['class'] == 'bounds'
assert by_id['compose:S1:cross']['open_reason']['class'] == 'unexamined' and by_id['real:S1:wall']['closing']['lacks'] == ['the seat was shown no picture of it']
assert by_id['election:S1:ck_0']['closing']['lacks'] == ['the review of the new version raised it again: relock:S1:ck_2']
NO_QUESTION = 'no question of that seat that held this finding is on record (`closure/`)'
assert by_id['session:S1:w01_unobserved']['closing']['lacks'] == ['it records that a check was not made: no look at a picture closes it', NO_QUESTION]

d = closure.load(run)
changed = closing.enforce(run, dict(closure_standard='act'), d)
assert sorted(changed) == ['critic:S1:n1', 'election:S1:ck_0', 'qc:S1:flicker2', 'real:S1:wall', 'session:S1:w01_unobserved'], changed
by_id = {x['id']: x for x in d['items']}
for fid, cls in (('critic:S1:n1', 'unverified'), ('election:S1:ck_0', 'still'), ('qc:S1:flicker2', 'unexamined'), ('real:S1:wall', 'unexamined'),
                 ('session:S1:w01_unobserved', 'unverified')):
    x = by_id[fid]
    assert x['state'] == 'left' and x['by'] == 'closure' and x['open_reason']['class'] == cls and x['history'][-1]['state'] != 'left', x
    assert x['why'].startswith('the settlement is no closing on evidence (closure_standard)')
assert by_id['real:S1:sky']['state'] == 'dismissed' and by_id['qc:S1:flicker']['state'] == 'explained' and by_id['qc:S1:step']['state'] == 'explained', \
    'a seat that was shown the finding and a rule keep their word'
assert closing.enforce(run, dict(closure_standard='act'), d) == [], 'the same call again changes nothing'
assert all(closing.reason_class(x) in closing.REASONS + ('label',) for x in d['items'] if x['state'] == 'left'), 'every open item has a reason of the list'
print('the standard: eleven settlements told apart; a report writes records, act leaves what is no closing open with its reason', flush=True)

# a triage question about more findings than a seat can be shown is no look at them
many = tmp / 'many'
many.mkdir()
ids = [closure.add(many, 'compose', 'S1', 'c%d' % i, 'crossing %d' % i, version='S1a')['id'] for i in range(14)]
seated(many, 'triage_end_S1')
for fid in ids:
    closure.settle(many, fid, 'dismissed', 'triage_end_S1', 'a measure, not a fault')
closure.write(many / 'closure' / 'end' / 'S1.json', dict(name='triage_end_S1', answered='triage_end_S1', ids={'F%d' % (i + 1): f for i, f in enumerate(ids)},
                                                         pictures=[['p.png', 'F%d.png' % (i + 1)] for i in range(12)]))
rows = closing.classify(many)
assert {r['kind'] for r in rows} == {'single_seat'} and {r['group'] for r in rows} == {'measures'}
assert 'its question carried 14 findings' in rows[0]['record']['closing']['lacks']
todo = [dict(id='a', source='compose', level='report'), dict(id='b', source='close', level='report'), dict(id='c', source='session', level='address'),
        dict(id='d', source='review', level='address'), dict(id='e', source='qc', level='report')]
keep, rest = closing.triage_cut(todo, 3)
assert [x['id'] for x in keep] == ['b', 'd', 'e'] and [x['id'] for x in rest] == ['a', 'c'], 'findings of judges and reviews go before measures and notes'
assert closing.triage_cut(todo, 0) == (todo, []) and closing.triage_cut(todo, 9) == (todo, [])
print('one seat, one question: 14 findings in one question are told as not looked at; the bound keeps the judges\' findings', flush=True)

# a repair that was confirmed on a version that is not the one that goes on
stale = tmp / 'stale'
stale.mkdir()
seated(stale, 'ownercheck1_ck_3a', 'ownercheck1_ck_3b')         # the two seats of the owner's check, by the run's own records
fid = closure.add(stale, 'election', 'S1', 'ck_3', 'the flame is uniform', version='S1a', element='the flame', question='Are the flames uniform?')['id']
closure.settle(stale, fid, 'repair', 'owner', 'confirmed on S1aowner1')
with closure.ledger(stale) as d:
    d['items'][0]['owner_checks'] = [dict(votes=[dict(name='ownercheck1_ck_3a', answer=dict(outcome='cured')), dict(name='ownercheck1_ck_3b', answer=dict(outcome='cured'))])]
row = lambda: closing.classify(stale)[0]  # noqa: E731
r = row()
assert r['kind'] == 'note_not_followed' and closing.delivered(stale) == {} and r['record']['was']['asked_of']['version'] == 'S1aowner1' \
    and r['record']['open_reason'] == {'class': 'unverified', 'detail': 'asked of S1aowner1; ' + closing.NOTHING_GOES}, \
    ('no record of the run names what goes on: a confirmation is no closing by a version that is missing (this row read closed_evidence before every closing '
     'was held to what goes on)', r)
stage_rec(stale / 'stage' / '5-fix.json', dict(shots=dict(S1=dict(version='S1aowner1', dir=str(stale / 'lock_S1aowner1' / 'work' / 'out')))))
assert row()['kind'] == 'closed_evidence' and row()['record']['closing']['asked_of']['version'] == 'S1aowner1', 'confirmed on the version that goes on'
stage_rec(stale / 'stage' / '5-fix.json', dict(shots=dict(S1=dict(version='S1fix', dir=str(stale / 'lock_S1fix' / 'work' / 'out')))))
r = row()
assert r['kind'] == 'note_not_followed' and r['record']['open_reason'] == {
    'class': 'unverified', 'detail': 'confirmed on S1aowner1; nobody asked its question of the version that goes on, S1fix'}, r
assert [x['id'] for x in closing.to_verify(stale, 'S1', 'S1fix')] == [fid] and closing.to_verify(stale, 'S1', 'S1aowner1') == [], \
    'its own question goes to the seats that look at a kept fix'
d = closure.load(stale)
assert closing.enforce(stale, dict(closure_standard='act'), d) == [fid] and d['items'][0]['state'] == 'left' and d['items'][0]['open_reason']['class'] == 'unverified'
# ... the seats of closure_verify that saw it cured in the version that goes on are held against the run's own records, as the seats of the owner's check
#     are: with no record of them their answer is no closing; with the records the scheduler leaves for a seat that judged and ended, it is
with closure.ledger(stale) as d:
    d['items'][0]['verify'] = dict(version='S1fix', outcome='cured', question='Are the flames uniform?', votes=[dict(name='verify_S1fix_claude%d' % j) for j in range(2)])
r = row()
assert r['kind'] == 'note_not_followed' and r['record']['was']['by'] == ['verify_S1fix_claude0', 'verify_S1fix_claude1'] and r['record']['open_reason'] == {
    'class': 'unverified', 'detail': 'the answer of the seats of closure_verify that the item carries names verify_S1fix_claude0, verify_S1fix_claude1, '
    'and the run has no task of those names'}, r
seated(stale, 'verify_S1fix_claude0', 'verify_S1fix_claude1')
for votes, said, kind, cls in ((2, 'cured', 'closed_evidence', None), (1, 'cured', 'one_seat_check', None), (2, 'still there', 'note_not_followed', 'still'),
                               (2, 'unverified', 'note_not_followed', 'unverified')):
    with closure.ledger(stale) as d:
        d['items'][0]['verify'] = dict(version='S1fix', outcome=said, question='Are the flames uniform?', votes=[dict(name='verify_S1fix_claude%d' % j) for j in range(votes)])
    r = row()
    assert r['kind'] == kind and (r['record'].get('open_reason') or {}).get('class') == cls, (votes, said, r)
    if kind == 'closed_evidence':
        assert r['record']['closing']['asked_of']['version'] == 'S1fix' and r['record']['closing']['margin']['asked'] == 2
    assert (r['record'].get('not_checked') == closing.NOT_READ) == (cls is None), r     # a closing that counts seats says what the run's records do not let it check
# a repair of a finding that has a look of its own (the close look's card): when that look was made again of the version
# that goes on, its answer is the repair's answer about that version, as it is for a note of that look
own = tmp / 'ownlook'
own.mkdir()
oid, goes = 'close:S1:t1', lambda v: stage_rec(own / 'stage' / '5-fix.json', dict(shots=dict(S1=dict(version=v, dir=str(own / ('lock_' + v) / 'work' / 'out')))))  # noqa: E731
looks(own, 'S1a', t1=rec(3, 3, what='the lamp'))
closure.follow(own, 'S1', 'S1a')
closure.settle(own, oid, 'repair', 'owner', 'confirmed on S1aowner1')
with closure.ledger(own) as d:
    d['items'][0].update(question='Does the lamp stand on the table?', owner_checks=[dict(votes=[dict(name='ownercheck1_t1%s' % x, answer=dict(outcome='cured')) for x in 'ab'])])
goes('S1fix')
row = lambda: next(r for r in closing.classify(own) if r['id'] == oid)  # noqa: E731
r = row()
assert r['kind'] == 'note_not_followed' and r['record']['open_reason']['detail'] == 'confirmed on S1aowner1; nobody asked its question of the version that goes on, S1fix', r
assert [x['id'] for x in closing.to_verify(own, 'S1', 'S1fix')] == [oid], 'no look of its own at S1fix yet: its question goes to the picture seats'
PICTURE = dict(version='S1fix', question='Does the lamp stand on the table?', votes=[dict(name='verify_S1fix_claude%d' % j) for j in range(2)])


def seats_say(said):
    """What the picture seats said of S1fix (None: they were not asked)."""
    with closure.ledger(own) as d:
        d['items'][0].pop('verify', None)
        if said:
            d['items'][0]['verify'] = dict(PICTURE, outcome=said, **({'why': closing.NOT_SHOWN, 'said': 'cured'} if said == 'unverified' else {}))


looks(own, 'S1fix', t1=rec(0, 0, what='the lamp'))
closure.follow(own, 'S1', 'S1fix')
it = closure.load(own)['items'][0]
assert (it['state'], it['by'], it['after'], it['after_version'], it['passes'], it['after_passes']) == ('repair', 'owner', 'cured', 'S1fix', [0, 6], [6, 0]), it
LOOK = dict(question='the close look\'s card of the lamp', asked_of=dict(version='S1fix', frames=it.get('frames')), by='the judges of the look at S1fix', answer='cured',
            margin=dict(before=[0, 6], after=[6, 0], changed=6))
r = row()
assert r['kind'] == 'closed_evidence' and r['record']['closing'] == LOOK and r['record']['confirmed']['asked_of']['version'] == 'S1aowner1' \
    and len(r['record']['confirmed']['by']) == 2 and 'picture_seats' not in r['record'], r
assert closing.to_verify(own, 'S1', 'S1fix') == [], 'its own look answered of S1fix: it is not put to the picture seats as well'
assert closing.own_look(it, 'S1fix') == 'cured' and closing.own_look(it, 'S1fix2') is None and closing.own_look(dict(it, source='election'), 'S1fix') is None \
    and closing.own_look(dict(it, after='unverified'), 'S1fix') is None
d = closure.load(own)
assert closing.enforce(own, dict(closure_standard='act'), d) == [] and d['items'][0]['state'] == 'repair' and d['items'][0]['by'] == 'owner', 'closed on the look at the version that goes on'
# picture seats that were asked of it all the same: "could not tell" (here: not shown the frames it names) adds nothing and
# undoes nothing; "cured" is their closing as before; "still there" is evidence against the look
seats_say('unverified')
r = row()
assert r['kind'] == 'closed_evidence' and r['record']['closing'] == LOOK and r['record']['picture_seats'] == dict(
    version='S1fix', outcome='could not tell', seats=['verify_S1fix_claude0', 'verify_S1fix_claude1'], why=closing.NOT_SHOWN,
    says='closed by the look at S1fix; the picture seats that were asked of it could not tell'), r
d = closure.load(own)
assert closing.enforce(own, dict(closure_standard='act'), d) == [], 'the row of the bench: seen cured by its own look, and not left open on seats that were shown other frames'
seats_say('cured')
r = row()       # nothing on record shows that those seats were ever started: their "cured" is no closing (nor is the look's read in its place, as where their answer is about another file)
assert r['kind'] == 'note_not_followed' and r['record']['open_reason'] == {'class': 'unverified', 'detail': (
    'the answer of the seats of closure_verify that the item carries names verify_S1fix_claude0, verify_S1fix_claude1, and the run has no task record at all (`tasks/`): '
    'nothing on record shows that a session was started')}, r
seated(own, 'verify_S1fix_claude0', 'verify_S1fix_claude1')
r = row()
assert r['kind'] == 'closed_evidence' and r['record']['closing']['by'] == ['verify_S1fix_claude0', 'verify_S1fix_claude1'] and r['record']['closing']['asked_of']['version'] == 'S1fix' \
    and r['record']['not_checked'] == closing.NOT_READ, r
seats_say('still there')
r = row()
assert r['kind'] == 'note_not_followed' and r['record']['open_reason'] == {'class': 'still', 'detail': 'confirmed on S1aowner1; asked of the version that goes on, S1fix: still there'}, r
# the look speaks of the version it was made of, and of no other
seats_say(None)
goes('S1fix2')
r = row()
assert r['kind'] == 'note_not_followed' and r['record']['open_reason'] == {
    'class': 'unverified', 'detail': 'confirmed on S1aowner1; nobody asked its question of the version that goes on, S1fix2'}, r
assert [x['id'] for x in closing.to_verify(own, 'S1', 'S1fix2')] == [oid], 'a later version has no look of its own yet'
goes('S1fix')
# the look still finds it there: open, whatever the picture seats said; it is not put to them either
looks(own, 'S1fix', t1=rec(3, 3, what='the lamp'))
closure.follow(own, 'S1', 'S1fix')
STILL = {'class': 'still', 'detail': 'confirmed on S1aowner1; the look at the version that goes on, S1fix, still finds it'}
for said in (None, 'cured', 'unverified'):
    seats_say(said)
    r = row()
    assert r['kind'] == 'note_not_followed' and r['record']['open_reason'] == STILL and r['record']['was']['asked_of']['version'] == 'S1aowner1', (said, r)
seats_say(None)
assert closing.to_verify(own, 'S1', 'S1fix') == []
d = closure.load(own)
assert closing.enforce(own, dict(closure_standard='act'), d) == [oid] and d['items'][0]['state'] == 'left' and d['items'][0]['open_reason']['class'] == 'still'
# a look that could not verify it is no answer: the picture seats are asked, and nothing is closed
looks(own, 'S1fix', t1=rec(0, 0, what='the lamp', status='failed'))
closure.follow(own, 'S1', 'S1fix')
assert closure.load(own)['items'][0]['after'] == 'unverified' and [x['id'] for x in closing.to_verify(own, 'S1', 'S1fix')] == [oid]
r = row()
assert r['kind'] == 'note_not_followed' and r['record']['open_reason']['detail'] == 'confirmed on S1aowner1; nobody asked its question of the version that goes on, S1fix', r
# one judge fewer is a margin of one, as for a note of that look
looks(own, 'S1a', t1=rec(2, 0, what='the lamp'))
looks(own, 'S1fix', t1=rec(1, 0, what='the lamp'))
with closure.ledger(own) as d:
    d['items'][0]['passes'] = [4, 2]
closure.follow(own, 'S1', 'S1fix')
r = row()
assert r['kind'] == 'margin_one' and r['record']['closing']['margin'] == dict(before=[4, 2], after=[5, 1], changed=1), r
# the same for a finding of the target probe, which is a rule
with closure.ledger(own) as d:
    d['items'][0].update(source='targets', after='cured', after_version='S1fix', after_passes=None)
r = row()
assert r['kind'] == 'closed_rule' and r['record']['closing']['by'] == 'rule:the target probe' and r['record']['closing']['asked_of']['version'] == 'S1fix', r
# `after` on an item that has a look of its own is that look's and has one writer, closure.follow: with "act" the picture
# seats' answer about such an item is its `verify` and nothing else, and where the look gave no answer about the version
# they were asked of (here: it could not verify the item), theirs is the one that is read. An item without such a look
# keeps `after` from the seats, as before. The fix stage makes the look's reading again after the seats (settle_fix)
for said, kind, cls in (('cured', 'closed_evidence', None), ('still there', 'note_not_followed', 'still'), ('unverified', 'note_not_followed', 'unverified')):
    one = tmp / ('writer_' + said.split()[0])
    one.mkdir()
    seated(one, 'verify_S1fix_claude0', 'verify_S1fix_claude1')      # (the record of the picture seats' question is written by hand below: the run's records of the two seats)
    looks(one, 'S1a', t1=rec(3, 3, what='the lamp'))
    closure.follow(one, 'S1', 'S1a')
    closure.settle(one, oid, 'note', 'triage_S1', 'for the author of the fix')
    cid = closure.add(one, 'real', 'S1', 'cloth', 'the cloth has no weave', version='S1a')['id']
    closure.settle(one, cid, 'note', 'triage_S1', 'for the author of the fix')
    stage_rec(one / 'stage' / '5-fix.json', dict(shots=dict(S1=dict(version='S1fix', dir=str(one / 'lock_S1fix' / 'work' / 'out')))))
    looks(one, 'S1fix', t1=rec(0, 0, what='the lamp', status='failed'))
    closure.follow(one, 'S1', 'S1fix')
    assert [x['id'] for x in closing.to_verify(one, 'S1', 'S1fix')] == [oid, cid], 'the look could not verify it: its question goes to the picture seats'
    votes = [dict(name='verify_S1fix_claude%d' % j, outcome=None if said == 'unverified' else said, reason='seen') for j in range(2)]
    closure.write(closing.verify_file(one, 'S1', 'S1fix'), dict(sid='S1', tag='S1fix', before='S1a', stage='done', at=1.0, ids=dict(V1=oid, V2=cid), questions={oid: 'q1', cid: 'q2'}, seats=[],
                                                              result={k: dict(outcome=said, votes=votes, question=q) for k, q in ((oid, 'q1'), (cid, 'q2'))}))
    assert closing.verify_step(one, dict(closure_verify='act'), 'S1', 'S1fix') is True
    a, b = (next(x for x in closure.load(one)['items'] if x['id'] == k) for k in (oid, cid))
    assert (a['after'], a['after_version'], a['verify']['outcome'], a['verify']['version']) == ('unverified', 'S1fix', said, 'S1fix') and a['after_why'].startswith('nobody answered'), \
        'the seats do not write the look\'s field: %s' % a
    assert (b['after'], b['after_version']) == ({'cured': 'cured', 'still there': 'still'}.get(said, 'unverified'), 'S1fix'), 'an item without a look of its own: as before'
    led = closure.load(one)
    closure.follow(one, 'S1', 'S1fix')
    assert closure.load(one) == led, 'one writer: the look\'s reading made again after the seats changes nothing'
    r = next(r for r in closing.classify(one) if r['id'] == oid)
    assert r['kind'] == kind and (r['record'].get('open_reason') or {}).get('class') == cls, (said, r)
    if said == 'cured':
        assert r['record']['closing']['by'] == ['verify_S1fix_claude0', 'verify_S1fix_claude1'] and r['record']['closing']['asked_of']['version'] == 'S1fix', r
    else:
        assert r['record']['open_reason']['detail'] == (
            'the look at S1fix could not verify it; the seats that were asked of S1fix found it still there' if said == 'still there' else
            'the look at S1fix could not verify it: nobody answered about the delivered version, or the probe did not measure it'), r
    # the look answered of that version after all: its answer is the one that is read, and the seats' is beside it
    looks(one, 'S1fix', t1=rec(3, 3, what='the lamp'))
    closure.follow(one, 'S1', 'S1fix')
    r = next(r for r in closing.classify(one) if r['id'] == oid)
    assert r['kind'] == 'note_not_followed' and r['record']['open_reason'] == {'class': 'still', 'detail': 'the look at S1fix still finds it'}, (said, r)
print('a repair confirmed on another version, with a look of its own at the version that goes on: that look is its answer (cured, still, a margin of one);\n'
      '  picture seats that could not tell undo nothing, and it is not put to them where the look answered; `after` on an item with a look of its own\n'
      '  has one writer, that look, and the picture seats\' answer is read where the look gave none', flush=True)

# a note that a look at one version cured, when another version goes on: no closing until that one is asked
moved = tmp / 'moved'
moved.mkdir()
looks(moved, 'S1a', t1=rec(0, 3, what='the lamp'))
closure.follow(moved, 'S1', 'S1a')
closure.settle(moved, 'close:S1:t1', 'note', 'triage_S1', 'for the author of the fix')
looks(moved, 'S1fix', t1=rec(0, 0, what='the lamp'))
closure.follow(moved, 'S1', 'S1fix')
row = lambda: next(r for r in closing.classify(moved) if r['id'] == 'close:S1:t1')  # noqa: E731
r = row()
assert r['kind'] == 'note_not_followed' and r['record']['was']['asked_of']['version'] == 'S1fix' and r['record']['open_reason']['detail'] == 'asked of S1fix; ' + closing.NOTHING_GOES, \
    ('no record of the run names what goes on: the look\'s cure is no closing by a version that is missing (closed_evidence before)', r)
for goes, kind in (('S1fix', 'closed_evidence'), ('S1a', 'note_not_followed'), ('S1fix2', 'note_not_followed')):
    stage_rec(moved / 'stage' / '5-fix.json', dict(shots=dict(S1=dict(version=goes, dir=str(moved / ('lock_' + goes) / 'work' / 'out')))))
    r = row()
    assert r['kind'] == kind, (goes, r)
    if kind != 'closed_evidence':
        assert r['record']['open_reason'] == {'class': 'unverified', 'detail': 'cured on S1fix; nobody asked its question of the version that goes on, %s' % goes} \
            and r['record']['was']['asked_of']['version'] == 'S1fix', r
# a later stage locked the shot again: the version that goes on is the one its record names, not the fix stage's
fix_row = dict(version='S1fix', dir=str(moved / 'lock_S1fix' / 'work' / 'out'))
stage_rec(moved / 'stage' / '5-fix.json', dict(shots=dict(S1=fix_row)))
assert closing.delivered(moved) == dict(S1='S1fix') and row()['kind'] == 'closed_evidence'
again = dict(fix_row, version='S1fixre1', dir=str(moved / 'lock_S1fixre1' / 'work' / 'out'), reopen=dict(round=1, of='S1fix'))
for later, goes, kind in ((dict(shots=dict(S1=dict(name='S1fixre1', of='S1fix')), final=dict(S1=again)), 'S1fixre1', 'note_not_followed'),
                          (dict(shots={}, final=dict(S1=fix_row)), 'S1fix', 'closed_evidence'),           # no round was kept
                          (dict(shots={}, final={}), 'S1fix', 'closed_evidence'), (dict(trials=[]), 'S1fix', 'closed_evidence')):
    stage_rec(moved / 'stage' / '5-reopen.json', later)
    r = row()
    assert closing.delivered(moved) == dict(S1=goes) and r['kind'] == kind, (later, closing.delivered(moved), r)
    if kind != 'closed_evidence':
        assert r['record']['open_reason']['detail'] == 'cured on S1fix; nobody asked its question of the version that goes on, S1fixre1', r
(moved / 'stage' / '5-reopen.json').unlink()
stage_rec(moved / 'stage' / '5-fix.json', dict(shots=dict(S1=dict(version='S1fix2', dir=str(moved / 'lock_S1fix2' / 'work' / 'out')))))
d = closure.load(moved)
assert closing.enforce(moved, dict(closure_standard='act'), d) == ['close:S1:t1'] and next(x for x in d['items'] if x['id'] == 'close:S1:t1')['state'] == 'left'
print('a repair confirmed on another version than the one that goes on: not verified until its question is asked of that one; the same for a cure a look saw,\n'
      '  and for a shot that a later stage locked again', flush=True)

# the record that a check was not made is no question for a judge of pictures
assert closing.not_made(dict(kind='unobserved')) and closing.not_made(dict(kind='not checked')) and closing.not_made(dict(source='unverified'))
assert not closing.not_made(dict(kind='crossing', source='compose', open_reason={'class': 'bounds'}))
assert not closing.not_made(dict(kind='motion', source='look', open_reason={'class': 'unverified'})), 'a finding whose cure nobody verified is a finding, not a check that was not made'
assert closing.not_made(dict(kind='not checked', open_reason={'class': 'unverified'}))


def unmade(name):
    """A shot at the end of its scene with three open items: a flicker, and two records that a check was not made."""
    r = tmp / name
    out = r / 'lock_S1a' / 'work' / 'out'
    (out / 'check').mkdir(parents=True)
    raw = b''.join(b'\x00' + b'\x40\x40\x40' * 8 for _ in range(8))
    chunk = lambda t, b: struct.pack('>I', len(b)) + t + b + struct.pack('>I', zlib.crc32(t + b))  # noqa: E731
    (out / 'check' / 'strip.png').write_bytes(b'\x89PNG\r\n\x1a\n' + chunk(b'IHDR', struct.pack('>IIBBBBB', 8, 8, 8, 2, 0, 0, 0)) + chunk(b'IDAT', zlib.compress(raw))
                                              + chunk(b'IEND', b''))
    (out / 'check' / 'mid_small.jpg').write_bytes((out / 'check' / 'strip.png').read_bytes())
    ids = [closure.add(r, 'qc', 'S1', 'flicker', 'a flicker at frame 40', version='S1a', pictures=[str(out / 'check' / 'strip.png')])['id'],
           closure.add(r, 'compose', 'S1', 'lock_S1a_unobserved', 'lock_S1a (compose, unobserved) Incomplete earlier comparisons: integration', version='lock_S1a',
                       kind='unobserved')['id'],
           closure.add(r, 'kit', 'S1', 'not_made_scan', 'the contact scan ended without a report', version='S1a', kind='not checked')['id']]
    return r, out, ids


seat = []
ask = lambda name, prompt, pics, schema, **kw: seat.append((name, prompt))  # noqa: E731
r, out, ids = unmade('unmade_off')
st = closure.triage_begin(r, dict(BOTH), 'S1', 'end', 'S1a', out, ask=ask, log=quiet)
assert sorted(st['ids'].values()) == sorted(ids) and 'Incomplete earlier comparisons' in seat[-1][1], 'as before: the seat is asked about all three'
r, out, ids = unmade('unmade_act')
st = closure.triage_begin(r, dict(BOTH, closure_standard='act'), 'S1', 'end', 'S1a', out, ask=ask, log=quiet)
assert list(st['ids'].values()) == [ids[0]] and 'Incomplete earlier comparisons' not in seat[-1][1] and 'contact scan' not in seat[-1][1], st['ids']
for fid in ids[1:]:
    x = next(i for i in closure.items(r) if i['id'] == fid)
    assert x['state'] == 'left' and x['by'] == 'closure' and x['open_reason']['class'] == 'unverified' and x['why'] == closing.NOT_MADE_WHY, x
assert {k['id']: k['kind'] for k in closing.classify(r)}[ids[1]] == 'open_reason'
r, out, ids = unmade('unmade_pre')
st = closure.triage_begin(r, dict(BOTH, closure_standard='act'), 'S1', 'pre', 'S1a', out, ask=ask, log=quiet)
assert list(st['ids'].values()) == [ids[0]] and all(i['state'] == 'open' for i in closure.items(r)), 'before the fix stage it stays open: the check may still be made'
r, out, ids = unmade('unmade_report')
st = closure.triage_begin(r, dict(BOTH, closure_standard='report'), 'S1', 'end', 'S1a', out, ask=ask, log=quiet)
assert sorted(st['ids'].values()) == sorted(ids), 'a report changes nothing in what a seat is asked'
print('a check that was not made: not put to the triage seat with act, left as unverified; a seat\'s dismissal of one does not stand', flush=True)

# a rule that made the check after all writes the closing itself: the record stands as the rule wrote it
r = tmp / 'rulecure'
r.mkdir()
hands_on(r, S1='S1a')                                   # S1a goes on
ids = [closure.add(r, 'kit', 'S1', 'not_made_' + k, 'the check of %s ended without a report' % k, version='S1a', kind='not checked')['id'] for k in ('edges', 'depth', 'gap')]
for i in ids:
    closure.settle(r, i, 'left', 'rule', 'the task ended without a result', open_reason={'class': 'unverified', 'detail': 'the task ended without a result'})
wrote = lambda fid, **c: closure.settle(r, fid, 'note', 'rule', 'the task ended without a result', after='cured', after_version='S1a', open_reason=None,  # noqa: E731
                                        closing=dict(dict(asked_of=dict(version='S1a', proof=None), by='rule:notmade', author=None, answer='cured'), **c))
wrote(ids[0], question='edges', evidence=['compose_report.json: edges ok on S1a'])
wrote(ids[1], question='depth', evidence=[])
wrote(ids[2], question=None, evidence=['a second start'])
rows = {x['id']: x for x in closing.classify(r)}
assert rows[ids[0]]['kind'] == 'closed_rule' and rows[ids[0]]['record']['closing']['evidence'] == ['compose_report.json: edges ok on S1a'], rows[ids[0]]
assert [rows[i]['kind'] for i in ids[1:]] == ['note_not_followed'] * 2 and 'no fact that it read' in rows[ids[1]]['record']['open_reason']['detail'] \
    and 'no question' in rows[ids[2]]['record']['open_reason']['detail'], 'a rule\'s word without its question or the fact it read is no closing'
with closure.ledger(r) as d:
    changed = closing.enforce(r, dict(BOTH, closure_standard='act'), d)
kept = {x['id']: x for x in closure.items(r, 'S1')}
assert sorted(changed) == sorted(ids[1:]) and kept[ids[0]]['state'] == 'note' and kept[ids[0]]['closing']['by'] == 'rule:notmade' \
    and kept[ids[0]]['closing']['question'] == 'edges', 'the rule\'s own record is not replaced'
assert all(kept[i]['state'] == 'left' and kept[i]['open_reason']['class'] == 'unverified' for i in ids[1:])
print('a cure by a rule: closed by rule with the record the rule wrote; without its question or its fact it is left as unverified', flush=True)

# like with like: a cure seen on something the shot was built from (a set's assembly) holds for the version that goes
# on only where the closing names which one was measured (its hash) and the records of that version name the same one
r = tmp / 'assembly'
H = {k: (k * 64)[:64] for k in 'abcdef'}
stage_rec(r / 'stage' / '5-fix.json', dict(shots=dict(S1=dict(version='S1fix', dir=str(r / 'lock_S1fix' / 'work' / 'out')))))
seated(r, 'notmade', kind='cmd')       # MADE UP (`notmade` is a name of this test only: no program of the tree makes a task of that name, and no run writes a
# closing by "rule:notmade"; these rows are counted apart at the end of this file). The program that made the check after all
# settles the note under its own name, which is none of the scheduler's own
# rules (closing.OWN_RULES): its closing names its task, a program's task of the run that ended with a report (rule_task)


def chain(integration=H['a'], held=H['a']):
    """The composition records of S1 as a scene writes them: each version names its predecessor and the hash it held it to."""
    rows = [('sets', 'integration', None, None, integration), ('sets', 'look', 'integration', held, H['b']),
            ('shots', 'lock_S1a', 'look', H['b'], H['c']), ('shots', 'lock_S1fix', 'lock_S1a', H['c'], H['d'])]
    for area, tag, previous, before, sha in rows:
        closure.write(r / 'compose' / area / tag / 'S1.json', dict(dict(version=tag, shot='S1', previous=previous, sha256=sha),
                                                                   **({'before_sha256': before} if before else {})))


chain()
assert [(a['name'], a['is']) for a in closing.ancestry(r, 'S1', 'S1fix')] == [('lock_S1a', H['c']), ('look', H['b']), ('integration', H['a'])] \
    and closing.ancestry(r, 'S1', 'S1x') == [] and closing.ancestry(r, 'S2', 'S1fix') == []
SAW = {'same': ('integration', H['a']), 'again': ('integration', H['e']), 'nopin': ('integration', None), 'lock': ('lock_S1fix', None),
       'older': ('lock_S1a', H['c']), 'bare': ('S1a', H['c']), 'other': ('cams', H['f'])}
ids = {}
for k, (version, pin) in SAW.items():
    ids[k] = closure.add(r, 'compose', 'S1', 'not_made_' + k, 'the composition of %s was not measured' % version, version=version, kind='not checked')['id']
    closure.settle(r, ids[k], 'left', 'notmade', 'the task ended without a result', open_reason={'class': 'unverified', 'detail': 'the task ended without a result'})
    closure.settle(r, ids[k], 'note', 'notmade', 'the task ended without a result', after='cured', after_version=version, open_reason=None,
                   closing=dict(question='composition of %s' % version, asked_of=dict(dict(version=version, proof=None), **({'pin': pin} if pin else {})),
                                by='rule:notmade', author=None, answer='cured', evidence=['compose/sets/integration/S1.json']))
rows = {k: next(x for x in closing.classify(r) if x['id'] == i) for k, i in ids.items()}
why = {k: (x['record'].get('open_reason') or {}).get('detail') for k, x in rows.items()}
assert rows['same']['kind'] == 'closed_rule' and rows['same']['record']['built_from'] == dict(version='S1fix', of='integration', pin=H['a'],
                                                                                              record='compose/sets/integration/S1.json'), rows['same']
assert rows['lock']['kind'] == 'closed_rule' and 'built_from' not in rows['lock']['record'], 'lock_S1fix is the lock of the version that goes on'
assert [rows[k]['kind'] for k in ('again', 'nopin', 'older', 'bare', 'other')] == ['note_not_followed'] * 5, rows
assert why['again'] == 'cured on integration (%s); the version that goes on, S1fix, was built from another integration (%s): it was made again ' \
    'since, and nobody asked the question of that one' % (H['e'][:12], H['a'][:12]), why['again']
assert 'no `pin` in `asked_of`' in why['nopin'] and 'compose/sets/integration/S1.json' in why['nopin'], why['nopin']
assert why['older'] == 'cured on lock_S1a; nobody asked its question of the version that goes on, S1fix' \
    and why['bare'] == 'cured on S1a; nobody asked its question of the version that goes on, S1fix', 'a version of the shot: the rule as it was, whatever it pins'
assert why['other'] == 'cured on cams (%s); no record of the version that goes on, S1fix, says that it was built from it' % H['f'][:12], why['other']
assert all(x['record']['open_reason']['class'] == 'unverified' and x['record']['was']['by'] == 'rule:notmade' for k, x in rows.items() if k not in ('same', 'lock'))
# the set was assembled again and the record of its assembly is a new one: the closing that measured the new one does
# not speak of a version that was built from the one before; the closing that measured the one before still does
chain(integration=H['e'])
rows = {k: next(x for x in closing.classify(r) if x['id'] == i)['kind'] for k, i in ids.items()}
assert rows['same'] == 'closed_rule' and rows['again'] == 'note_not_followed', rows
# ... and when the shot was built again from the new assembly, it is the other way round
chain(integration=H['e'], held=H['e'])
rows = {k: next(x for x in closing.classify(r) if x['id'] == i) for k, i in ids.items()}
assert rows['again']['kind'] == 'closed_rule' and rows['same']['kind'] == 'note_not_followed' and 'was built from another integration' in \
    rows['same']['record']['open_reason']['detail'], rows
# a record that does not say which assembly the version after it was held to ties nothing
closure.write(r / 'compose' / 'sets' / 'look' / 'S1.json', dict(version='look', shot='S1', previous='integration', sha256=H['b'], no_baseline=True))
x = next(x for x in closing.classify(r) if x['id'] == ids['again'])
assert x['kind'] == 'note_not_followed' and 'do not say which integration it was built from' in x['record']['open_reason']['detail'], x
chain()
before = {x['id']: (x['kind'], json.dumps(x['record'], sort_keys=True)) for x in closing.classify(r)}
with closure.ledger(r) as d:
    closing.enforce(r, dict(BOTH, closure_standard='report'), d)
assert {x['id']: (x['kind'], json.dumps(x['record'], sort_keys=True)) for x in closing.classify(r)} == before, 'a report changes no reading'
with closure.ledger(r) as d:
    changed = closing.enforce(r, dict(BOTH, closure_standard='act'), d)
kept = {x['id']: x for x in closure.items(r, 'S1')}
assert sorted(changed) == sorted(ids[k] for k in ('again', 'nopin', 'older', 'bare', 'other')), changed
assert all(kept[ids[k]]['state'] == 'note' and kept[ids[k]]['closing']['by'] == 'rule:notmade' for k in ('same', 'lock'))
assert all(kept[ids[k]]['state'] == 'left' and kept[ids[k]]['open_reason']['class'] == 'unverified' for k in ('again', 'nopin', 'older', 'bare', 'other'))
print('a cure seen on what the shot was built from: closed by rule when the closing pins the assembly that the version that goes on was built '
      'from; not followed when that was made again since, when the closing pins nothing, when no record ties them', flush=True)


# the same name, another file. A closing that was asked of the version that goes on, by its name, holds; where it says which
# file was asked (`pin`) and a record of that version states its saved file (the lock's own check, the composition's record
# of what it measured as that lock), it holds only while every such record states that very file: a version that is made
# again under its name is another file, and nobody asked the question of that one
r2 = tmp / 'samename'
lock2 = r2 / 's' / 'lock_S1fix' / 'work' / 'out'
stage_rec(r2 / 'stage' / '5-fix.json', dict(shots=dict(S1=dict(version='S1fix', dir=str(lock2)))))
seated(r2, 'notmade', kind='cmd')           # (MADE UP: `notmade` is a name of this test only, as above)


def files(check=H['d'], measured=H['d']):
    closure.write(lock2 / 'check' / 'check.json', dict(shot='S1', **({'blend_sha256': check} if check else {})))
    closure.write(r2 / 'compose' / 'shots' / 'lock_S1fix' / 'S1.json', dict(version='lock_S1fix', shot='S1', previous=None, **({'sha256': measured} if measured else {})))


files()
assert closing.file_of(r2, 'S1', 'S1fix') == [(H['d'], 's/lock_S1fix/work/out/check/check.json'), (H['d'], 'compose/shots/lock_S1fix/S1.json')] \
    and closing.file_of(r2, 'S1', 'S1a') == [] and closing.file_of(r2, 'S2', 'S1fix') == [(H['d'], 's/lock_S1fix/work/out/check/check.json')]
NAMED = {'same': ('lock_S1fix', H['d']), 'other': ('lock_S1fix', H['e']), 'none': ('lock_S1fix', None), 'bare': ('S1fix', H['d'])}
ids2 = {}
for k, (version, pin) in NAMED.items():
    ids2[k] = closure.add(r2, 'compose', 'S1', 'not_made_' + k, 'the composition of %s was not measured' % version, version=version, kind='not checked')['id']
    closure.settle(r2, ids2[k], 'note', 'notmade', 'the task ended without a result', after='cured', after_version=version, open_reason=None,
                   closing=dict(question='composition of %s' % version, asked_of=dict(dict(version=version, proof=None), **({'pin': pin} if pin else {})),
                                by='rule:notmade', author=None, answer='cured', evidence=['compose/shots/lock_S1fix/S1.json']))


def read2():
    rows = {k: next(x for x in closing.classify(r2) if x['id'] == i) for k, i in ids2.items()}
    return {k: x['kind'] for k, x in rows.items()}, {k: (x['record'].get('open_reason') or {}).get('detail') for k, x in rows.items()}


ANOTHER = 'cured on lock_S1fix (%s); the version of that name that goes on is another file (%s, by %s): it was made again under its name since, and nobody asked the question of that one'
kinds, why = read2()
assert kinds == dict(same='closed_rule', other='note_not_followed', none='closed_rule', bare='closed_rule'), kinds
assert why['other'] == ANOTHER % (H['e'][:12], H['d'][:12], 's/lock_S1fix/work/out/check/check.json'), why['other']
item2 = lambda k: next(x for x in closure.items(r2, 'S1') if x['id'] == ids2[k])  # noqa: E731
assert closing.rule_closing(r2, item2('same'), 'S1fix') and closing.rule_closing(r2, item2('other'), 'S1fix') is None and closing.rule_closing(r2, item2('none'), 'S1fix')
# the planted change "the name is enough" is seen
keep = closing.file_of
closing.file_of = lambda *a: []
assert read2()[0]['other'] == 'closed_rule', 'the plant is seen: a closing that names another file is carried on the name'
closing.file_of = keep
# the lock is made again under its name: its check states another file; the composition's record is the old one still
files(check=H['e'])
kinds, why = read2()
assert kinds == dict(same='note_not_followed', other='note_not_followed', none='closed_rule', bare='note_not_followed'), kinds
assert why['same'] == ANOTHER % (H['d'][:12], H['e'][:12], 's/lock_S1fix/work/out/check/check.json') \
    and why['other'] == ANOTHER % (H['e'][:12], H['d'][:12], 'compose/shots/lock_S1fix/S1.json'), 'every record that states a file must state the one that was asked: %s' % why
assert why['bare'] == ANOTHER.replace('lock_S1fix (', 'S1fix (') % (H['d'][:12], H['e'][:12], 's/lock_S1fix/work/out/check/check.json'), why['bare']
# ... measured again as that file: the closing that was asked of the new file holds, the one of the file before does not
files(check=H['e'], measured=H['e'])
assert read2()[0] == dict(same='note_not_followed', other='closed_rule', none='closed_rule', bare='note_not_followed')
# no record states a file: the name is all there is to compare, as before
files(check=None, measured=None)
assert closing.file_of(r2, 'S1', 'S1fix') == [] and read2()[0] == dict(same='closed_rule', other='closed_rule', none='closed_rule', bare='closed_rule')
files(check=H['e'], measured=H['e'])
with closure.ledger(r2) as d:
    changed = closing.enforce(r2, dict(BOTH, closure_standard='act'), d)
assert sorted(changed) == sorted([ids2['same'], ids2['bare']]) and item2('same')['state'] == 'left' and item2('same')['open_reason']['class'] == 'unverified' \
    and 'another file' in item2('same')['open_reason']['detail'] and item2('other')['state'] == 'note', changed
print('the same name, another file: a closing that says which file was asked holds while every record of the version that goes on states that file; '
      'made again under its name it is not followed; without a pin or without such a record the name is compared as before', flush=True)


# a closing by rule that is carried on the version that goes on is evidence on that version. Seats that are shown
# pictures of it and cannot tell add no evidence and undo none; seats that find the thing still there reopen it
def seats(name, said, mode='act', keys=('same', 'again', 'nopin', 'lock'), evidence=True):
    """The findings above (closed by rule on an assembly, each with its pin), and a kept fix S1fix whose stated problems
    are asked of it by two seats that answer `said` for every one of them. evidence: False when the closings name
    nothing the rule read (no evidence, no proof). Returns ({key: its row}, {key: its item})."""
    global r
    r = tmp / name
    outs = [r / ('lock_%s' % tag) / 'work' / 'out' for tag in ('S1a', 'S1fix')]
    for out in outs:
        (out / 'check').mkdir(parents=True)
        (out / 'check' / 'strip.png').write_bytes(b'strip of ' + str(out).encode())
    stage_rec(r / 'stage' / '5-fix.json', dict(shots=dict(S1=dict(version='S1fix', dir=str(outs[1])))))
    seated(r, 'notmade', kind='cmd')        # (MADE UP: `notmade` is a name of this test only, as above)
    chain()
    ids = {}
    for k in keys:
        version, pin = SAW[k]
        ids[k] = closure.add(r, 'compose', 'S1', 'not_made_' + k, 'the composition of %s was not measured' % version, version=version, kind='not checked')['id']
        closure.settle(r, ids[k], 'note', 'notmade', 'the task ended without a result', after='cured', after_version=version, open_reason=None,
                       closing=dict(question='composition of %s' % version, asked_of=dict(dict(version=version, proof=None), **({'pin': pin} if pin else {})),
                                    by='rule:notmade', author=None, answer='cured', **({'evidence': ['compose/sets/integration/S1.json']} if evidence else {})))
    cfg = dict(BOTH, closure_verify=mode)
    st = closing.verify_begin(r, cfg, 'S1', outs[0], outs[1], ask=quiet, log=quiet)
    assert sorted(st['ids'].values()) == sorted(ids.values()) and len(st['seats']) == 2, 'every one of them is asked of the new version, as any stated problem'
    got = {x['name']: dict(items=[dict(id=k, outcome=said, reason='the pictures: %s' % said) for k in st['ids']]) for x in st['seats']}
    for _ in range(2):                                  # a stage that asks again writes nothing more
        assert closing.verify_step(r, cfg, 'S1', 'S1fix', answer=got.get, finished=lambda n: True, final=True, log=quiet)
    return ({k: next(x for x in closing.classify(r) if x['id'] == i) for k, i in ids.items()},
            {k: next(x for x in closure.items(r, 'S1') if x['id'] == i) for k, i in ids.items()})


rows, its = seats('seats_cannot', 'cannot tell')
assert all(its[k]['verify']['outcome'] == 'unverified' and len(its[k]['verify']['votes']) == 2 for k in its), 'what the seats said is on every item'
assert [its[k]['after'] for k in ('same', 'lock')] == ['cured', 'cured'] and [its[k]['after_version'] for k in ('same', 'lock')] == ['integration', 'lock_S1fix'], \
    'carried on the version that goes on: seats that cannot tell undo nothing'
both = rows['same']['record']
assert rows['same']['kind'] == 'closed_rule' and both['closing']['by'] == 'rule:notmade' and both['built_from']['pin'] == H['a'], rows['same']
assert both['picture_seats'] == dict(version='S1fix', outcome='could not tell', seats=['verify_S1fix_codex0', 'verify_S1fix_claude0'], why=None,
                                     says='closed by rule:notmade on integration; the picture seats that were asked of S1fix could not tell'), 'the record says both'
assert rows['lock']['kind'] == 'closed_rule' and rows['lock']['record']['picture_seats']['outcome'] == 'could not tell'
# not carried (made again since, or no pin): as it was, the seats' answer is what the ledger says, and it is not followed
assert [its[k]['after'] for k in ('again', 'nopin')] == ['unverified', 'unverified'] and [rows[k]['kind'] for k in ('again', 'nopin')] == ['note_not_followed'] * 2, rows
assert all(rows[k]['record']['open_reason']['class'] == 'unverified' and rows[k]['record']['was']['by'] == 'rule:notmade' and 'picture_seats' not in rows[k]['record']
           for k in ('again', 'nopin'))
with closure.ledger(r) as d:
    changed = closing.enforce(r, dict(BOTH, closure_standard='act'), d)
kept = {x['id'].split('not_made_')[-1]: x for x in closure.items(r, 'S1')}
assert sorted(changed) == sorted(i['id'] for k, i in its.items() if k in ('again', 'nopin')) and kept['same']['state'] == 'note' and kept['again']['state'] == 'left'
assert kept['same']['picture_seats']['says'].endswith('could not tell') and kept['same']['closing']['by'] == 'rule:notmade', 'both are on the item'

# a closing that names nothing the rule read (no evidence and no proof) is no evidence about any version: it is not
# carried, whatever its pin says, and seats that cannot tell leave it as not verified
assert closing.rule_closing(r, its['same'], 'S1fix') is not None and closing.rule_closing(
    r, dict(its['same'], closing={k: v for k, v in its['same']['closing'].items() if k != 'evidence'}), 'S1fix') is None, 'the same closing without what the rule read'
rows, its = seats('seats_bare', 'cannot tell', evidence=False)
assert [its[k]['after'] for k in ('same', 'lock')] == ['unverified', 'unverified'] and all('picture_seats' not in rows[k]['record'] and rows[k]['kind'] != 'closed_rule'
                                                                                              for k in rows), {k: (its[k]['after'], rows[k]['kind']) for k in rows}

rows, its = seats('seats_still', 'still there')
assert all(its[k]['after'] == 'still' and its[k]['after_version'] == 'S1fix' for k in its), 'seats that find it still there are evidence against every closing'
assert all(rows[k]['kind'] == 'note_not_followed' and rows[k]['record']['open_reason']['class'] == 'still' and rows[k]['record']['was']['by'] == 'rule:notmade'
           for k in rows), rows
with closure.ledger(r) as d:
    changed = closing.enforce(r, dict(BOTH, closure_standard='act'), d)
assert len(changed) == 4 and all(x['state'] == 'left' and x['open_reason']['class'] == 'still' for x in closure.items(r, 'S1')), 'reopened'
rows, its = seats('seats_cured', 'cured')
assert all(rows[k]['kind'] == 'closed_evidence' and its[k]['after'] == 'cured' and its[k]['after_version'] == 'S1fix' for k in rows), 'two seats who see it cured close it on evidence'
# a report changes no word of the ledger; the standard still reads what the seats said of the version that goes on
rows, its = seats('seats_report', 'still there', mode='report')
assert all(its[k]['after'] == 'cured' and its[k]['after_version'] != 'S1fix' and its[k]['verify']['outcome'] == 'still there' for k in its)
assert rows['same']['kind'] == 'note_not_followed' and rows['same']['record']['open_reason'] == {
    'class': 'still', 'detail': 'closed by rule:notmade on integration; the seats that were asked of S1fix found it still there'}, rows['same']
rows, its = seats('seats_report2', 'cannot tell', mode='report')
assert rows['same']['kind'] == 'closed_rule' and rows['same']['record']['picture_seats']['outcome'] == 'could not tell' and rows['again']['kind'] == 'note_not_followed'


def planted(**names):
    """The same module with a rule taken out (a planted change): what it was, to put back."""
    was = {k: getattr(closing, k) for k in names}
    for k, v in names.items():
        setattr(closing, k, v)
    return was


# two planted changes, each seen by the assertions above: seats that cannot tell undo a carried closing; seats that
# find it still there are not heard
was = planted(rule_closing=lambda run, it, now: None)
rows, its = seats('plant_undone', 'cannot tell')
assert its['same']['after'] == 'unverified' and rows['same']['kind'] == 'note_not_followed', 'the plant is seen: a carried closing was undone by "cannot tell"'
planted(**was)
was = planted(_stands=lambda run, it, tag, outcome: closing.rule_closing(run, it, tag) is not None)
rows, its = seats('plant_deaf', 'still there')
assert its['same']['after'] == 'cured' and its['again']['after'] == 'still', 'the plant is seen: "still there" was not written on a carried closing'
planted(**was)
rows, its = seats('plant_back', 'cannot tell')
assert rows['same']['kind'] == 'closed_rule' and its['same']['after'] == 'cured'
print('a closing by rule and the picture seats: carried on the version that goes on it stands when they cannot tell (the record says both) and is '
      'reopened when they find it still there; not carried it is not followed, as it was; two planted changes are each seen', flush=True)

# ... the word `proxy` from the path that writes it in a run. The seat of the quality check (qcact.seat) is asked ONE question for a shot and kind, about
#     the finding with the largest measure, and its answer is taken for every finding of that shot and kind. With the standard on, the seat's record
#     says of each finding whether it was shown it; qcact.item() makes `proxy` of that and qcact.ledger() hands it on to closure.add(), null too (the
#     ledger keeps what it is not handed, and a finding the seat is shown on a later pass must not keep the word of an earlier one). At the heads
#     before, ledger() handed on `pictures` and `fact` only: the word never reached the ledger, and a finding the seat had not seen read "one seat
#     looked". Stand-ins here: the session (lib.judge, lib.ballot, the wait for it) and the picture (no ffmpeg); seat(), item(), ledger() are the tree's.
#     The record of the stage says what its ledger says: `not_shown` of the record's `judge` lists every finding a seat answered for without being
#     shown it, with the seat, the answer that was taken for it and the finding that answer was given about (the counts of the record call such a
#     finding the seat's, as they always did); qcact.unshown_said() makes the sentence of it that the log and the cut's READ.md carry.
import qcact    # noqa: E402
import qcsort   # noqa: E402
qdir = tmp / 'seat_frames'
qdir.mkdir()
for k in range(10, 40):
    (qdir / ('%04d.png' % k)).write_bytes(b'a picture of frame %d' % k)
SAID = 'the lamp is lit by a match that flares'
flash = lambda frame, z: dict(id='f%d' % frame, kind='flash', shot='S1', shot_frames=[frame, frame], why='one frame is brighter in one place', verdict='unexplained',  # noqa: E731
                              pics=dict(a=frame, b=frame, lo=10, hi=39, dir=str(qdir), fmt='%04d.png'), measure=dict(z=z), **{'class': 'content'})


def seat_pass(qrun, z15, z30, standard=True):
    """One pass of stage 6b-qc over two flashes of one shot: the seat is asked about the one with the larger measure, its answer is taken for both,
    and the items go to the ledger as Scene.farm() builds them (item('qc', f, 'report', 'explained', the seat, its reason, the version, 'farm_'))."""
    found, rec, put = [flash(15, z15), flash(30, z30)], {}, []
    qcact.seat(found, [dict(id='S1', frames=48, title='the lamp room', intent='the keeper lights the lamp')], {}, dict(judge=2, judge_min=1, standard=standard), rec, 'f',
               qrun / 'qcact' / 'seat', lambda *a: put.append(a))
    assert {k: v for k, v in rec['judge'].items() if k != 'not_shown'} == dict(asked=1, planned=1, fault=0, cannot_tell=0, no_answer=0, not_asked=[]) and not put, (rec, put)
    assert ('not_shown' in rec['judge']) == bool(standard), rec['judge']        # the list is in the record with the standard on, and only then
    seat_pass.rec = rec
    items = [qcact.item('qc', f, 'report', 'explained', f['seat']['name'], f['seat']['reason'], 'S1b', 'farm_') for f in found if f.get('rule') == 'seat']
    assert len(items) == 2 and qcact.ledger(qrun, items) == [], items
    return found, {i['id'].rsplit('_', 1)[-1]: i for i in closure.load(qrun)['items']}, {r['id'].rsplit('_', 1)[-1]: r for r in closing.classify(qrun)}


real = lib.judge, lib.ballot, qcact.picture, qcact.wait_done
asked_of = []
lib.judge = lambda name, prompt, pics, schema, **kw: asked_of.append(prompt) or (tmp / 'seat_sessions' / name)
lib.ballot = lambda name, prompt, pics, schema, model: dict(verdict='planned', reason=SAID)
qcact.picture = lambda ffm, src, dst, **kw: (Path(dst).parent.mkdir(parents=True, exist_ok=True), Path(dst).write_bytes(Path(src).read_bytes()), True)[-1]
qcact.wait_done = lambda name, until=None: dict(name=name, rc=0)
try:
    qrun = tmp / 'seat_proxy'
    qrun.mkdir()
    planned(qrun, S1='S1b')             # the quality check reads the farm's frames: the farm's plan is there, and it names the version that is rendered
    seated(qrun, 'qcj_f_S1_flash')      # (the stand-in for lib.judge starts no session: the run's records of the seat are written here)
    TOP15, TOP30 = qcsort.sentence(flash(15, 0)), qcsort.sentence(flash(30, 0))
    # pass 1: the seat is shown the flash at frame 15, and its answer is taken for the one at frame 30
    found, book, rows = seat_pass(qrun, 9.0, 5.0)
    assert 'FINDING: shot S1, frame 15: flash.' in asked_of[-1] and 'these other frames of the shot: 30' in asked_of[-1], asked_of[-1]
    assert found[0]['seat'] == dict(name='qcj_f_S1_flash', verdict='planned', reason=SAID, shown=True) \
        and found[1]['seat'] == dict(name='qcj_f_S1_flash', verdict='planned', reason=SAID, shown=False, of=TOP15), found[1]['seat']
    assert all((i['state'], i['by'], i['why']) == ('explained', 'qcj_f_S1_flash', SAID) for i in book.values()), book
    assert book['15-15'].get('proxy') is None and book['30-30']['proxy'] == TOP15, book
    assert {k: r['kind'] for k, r in rows.items()} == {'15-15': 'one_seat_look', '30-30': 'proxy'}, rows
    assert rows['30-30']['record']['closing']['lacks'] == ['the seat was shown another finding: %s' % TOP15] and 'lacks' not in rows['15-15']['record']['closing'], rows['30-30']
    s = closure.summary(qrun, dict(closure_standard='report'))['standard']
    assert s['findings'] == dict(one_seat_look=1, proxy=1) and s['not_met'] == ['qc:S1:farm_flash_30-30'], s
    # ... and the record of the stage counts and names it: one finding, the one at frame 30, with the seat, its answer and what that answer was about
    UN30 = dict(id='f30', shot='S1', frames=[30, 30], kind='flash', seat='qcj_f_S1_flash', verdict='planned', of=TOP15)
    assert seat_pass.rec['judge']['not_shown'] == [UN30], ('the record of the stage does not say which finding the seat was not shown', seat_pass.rec['judge'])
    assert qcact.unshown_said(seat_pass.rec) == (
        'Of the findings a seat answered for, 1 was not shown to it (one question is asked for a shot and kind, and the answer is taken for the others): '
        'f30 (shot S1, flash, frame 30; qcj_f_S1_flash says planned of another).'), qcact.unshown_said(seat_pass.rec)
    # a later pass of the same version in which the seat is shown the other one: the finding it was not shown before is one it has seen now, and
    # the word of the earlier pass does not stay on it; the one it was shown before now stands by an answer about the other
    found, book, rows = seat_pass(qrun, 5.0, 9.0)
    assert 'FINDING: shot S1, frame 30: flash.' in asked_of[-1] and found[1]['seat']['shown'] is True and found[0]['seat']['of'] == TOP30, found
    assert book['30-30']['proxy'] is None and book['15-15']['proxy'] == TOP30 and all(i['version'] == 'S1b' and not i.get('history') for i in book.values()), book
    assert {k: r['kind'] for k, r in rows.items()} == {'15-15': 'proxy', '30-30': 'one_seat_look'}, rows
    assert seat_pass.rec['judge']['not_shown'] == [dict(UN30, id='f15', frames=[15, 15], of=TOP30)], seat_pass.rec['judge']
    # ... and the other way round again
    found, book, rows = seat_pass(qrun, 9.0, 5.0)
    assert book['15-15']['proxy'] is None and book['30-30']['proxy'] == TOP15 and {k: r['kind'] for k, r in rows.items()} == {'15-15': 'one_seat_look', '30-30': 'proxy'}, book
    # with the key off the seat's record says nothing of what it was shown, and the ledger's items carry no such key
    qoff = tmp / 'seat_proxy_off'
    qoff.mkdir()
    found, book, rows = seat_pass(qoff, 9.0, 5.0, standard=False)
    assert all(f['seat'] == dict(name='qcj_f_S1_flash', verdict='planned', reason=SAID) for f in found) and all('proxy' not in i for i in book.values()), (found, book)
    assert all(sorted(i) == ['at', 'by', 'frames', 'id', 'level', 'shot', 'source', 'state', 'text', 'version', 'why'] for i in book.values()), book
    assert 'not_shown' not in seat_pass.rec['judge'] and qcact.unshown_said(seat_pass.rec) is None, seat_pass.rec['judge']      # ... nor does the record of the stage

    def asked_about(found, answer, standard=True):
        """The seat alone, over the findings given, with the answer given (None: the seat gave none): the record of the stage."""
        rec = {}
        lib.ballot = lambda name, prompt, pics, schema, model: answer
        qcact.seat(found, [dict(id='S1', frames=48, title='the lamp room', intent='the keeper lights the lamp')], {}, dict(judge=2, judge_min=1, standard=standard), rec, 'f',
                   qrun / 'qcact' / 'seat', lambda *a: None)
        return rec
    # the only finding of its kind in the shot: the seat is shown it; the list is in the record, and empty, and there is no sentence
    rec = asked_about([flash(15, 9.0)], dict(verdict='planned', reason=SAID))
    assert rec['judge']['not_shown'] == [] and rec['judge']['planned'] == 1 and qcact.unshown_said(rec) is None, rec['judge']
    # three of one kind, one of them a passage, and the seat reads a fault: two that it was not shown, each with the answer that was taken for it, in the
    # order of the check; the same where the seat gave no answer; with the key off the record lists nothing
    three = lambda: [flash(15, 9.0), flash(30, 5.0), dict(flash(22, 3.0), shot_frames=[22, 25])]      # noqa: E731
    rec = asked_about(three(), dict(verdict='fault', reason='a block of the picture is brighter for one frame'))
    assert rec['judge']['not_shown'] == [dict(UN30, verdict='fault'), dict(UN30, id='f22', frames=[22, 25], verdict='fault')] and rec['judge']['fault'] == 1, rec['judge']
    assert qcact.unshown_said(rec) == (
        'Of the findings a seat answered for, 2 were not shown to it (one question is asked for a shot and kind, and the answer is taken for the others): '
        'f30 (shot S1, flash, frame 30; qcj_f_S1_flash says fault of another); f22 (shot S1, flash, frames 22 to 25; qcj_f_S1_flash says fault of another).'), qcact.unshown_said(rec)
    rec = asked_about(three(), None)
    assert [(x['id'], x['verdict'], x['of']) for x in rec['judge']['not_shown']] == [('f30', 'no answer', TOP15), ('f22', 'no answer', TOP15)] and rec['judge']['no_answer'] == 1, rec['judge']
    rec = asked_about(three(), dict(verdict='fault', reason='x'), standard=False)
    assert rec['judge'] == dict(asked=1, planned=0, fault=1, cannot_tell=0, no_answer=0, not_asked=[]) and qcact.unshown_said(rec) is None, rec['judge']
    # a seat that is not asked (the bound is used up) answered for nothing: nothing is listed as not shown
    rec = {}
    qcact.seat(three(), [dict(id='S1', frames=48)], {}, dict(judge=0, judge_min=1, standard=True), rec, 'g', qrun / 'qcact' / 'seat', lambda *a: None)
    assert rec['judge']['asked'] == 0 and rec['judge']['not_asked'] == ['S1 flash'] and rec['judge']['not_shown'] == [], rec['judge']
finally:
    lib.judge, lib.ballot, qcact.picture, qcact.wait_done = real
print('the seat of the quality check: with the standard on, the ledger\'s item of a finding the seat was not shown names the finding its answer was given about\n'
      '  (`proxy`, through qcact.seat, item and ledger), and the standard reads it as that; the item of the finding it was shown carries null; a later pass\n'
      '  in which the seat is shown the other one moves the word; the record of the stage counts and names what a seat answered for without being shown\n'
      '  it (planned, fault or no answer; none where it was shown all, or was not asked); with the key off neither the seat\'s record, nor the ledger,\n'
      '  nor the record of the stage says anything of it', flush=True)

# ---------------------------------------------------------------- 5. what the locked data says about a moment
data = tmp / 'data' / 'hand' / 'data'
data.mkdir(parents=True)


def npy(rows):
    """A .npy file of little-endian doubles, as the data programs save a channel."""
    head = ("{'descr': '<f8', 'fortran_order': False, 'shape': (%d, %d), }" % (len(rows), len(rows[0]))).ljust(117) + '\n'
    return b'\x93NUMPY\x01\x00' + struct.pack('<H', len(head)) + head.encode() + b''.join(struct.pack('<%dd' % len(r), *r) for r in rows)


rate = 240                                              # samples a second; the film has 24 frames a second
closure.write(data / 'META.json', dict(fps=24, rate=rate, t0=0, channels=dict(cup=dict(unit='m m m qw qx qy qz'), arm=dict(unit='m m m qw qx qy qz', what='the arm\'s tip'),
                                                                           heat=dict(unit='K'), load=dict(unit='N', what='loads on three feet'))))
with zipfile.ZipFile(data / 'channels.npz', 'w') as z:
    z.writestr('c_cup.npy', npy([[0.0, 0.0, 1.0, 1, 0, 0, 0] for _ in range(960)]))                 # stands still
    z.writestr('c_arm.npy', npy([[i / rate, 0.0, 1.0, 1, 0, 0, 0] for i in range(960)]))            # one metre a second towards and past it
    z.writestr('c_heat.npy', npy([[300.0 + i] for i in range(960)]))
    z.writestr('c_load.npy', npy([[1.0, 2.0, 3.0 + i] for i in range(960)]))                       # three numbers that are no place
(data / 'events.jsonl').write_text('\n'.join(json.dumps(e) for e in (dict(t=1.02, kind='contact', a='arm', b='cup'), dict(t=3.5, kind='release'))) + '\n')
closure.write(data.parent / 'contracts.json', dict(data=dict(channels=[dict(name='cup', to='RIG_teaCup'), dict(name='arm', to='RIG_robotArm')])))
run = data.parent.parent
facts = closing.data_facts(run, [25, 25], names=('cup', 'arm'))
assert facts[0].startswith('event "contact" at 1.0200 s: frame 25, 0.48 of a frame after it begins (a arm, b cup)'), facts
cup, arm = (next(ln for ln in facts if ln.startswith('channel %s ' % n)) for n in ('cup', 'arm'))
assert 'channel cup (m m m qw qx qy qz): at the start of frame 25 at (0.0000, 0.0000, 1.0000)' in cup and 'speed 0.000 then 0.000' in cup
assert 'channel arm (m m m qw qx qy qz; the arm\'s tip): at the start of frame 25 at (1.0000, 0.0000, 1.0000)' in arm and 'speed 1.000 then 1.000' in arm
assert facts[3] == 'distance between the centres of arm and cup: 1.0000 at the start of frame 25, 1.0417 at the end of frame 25', facts[3]
assert closing.data_facts(run, [60, 62], text='the tea cup wobbles as the robot arm leaves')[0] == 'the data has no event in frames 60 to 62 or in the frame before and after'
assert len(closing.data_facts(run, [60, 62], text='the tea cup wobbles as the robot arm leaves')) == 4, 'a channel is found by the name of what it moves'
assert closing.data_facts(run, [25, 25], names=('heat',))[1] == 'channel heat (K): 540 at the start of frame 25, 550 at the end of frame 25'
assert closing.data_facts(run, [25, 25], names=('load',))[1] == 'channel load (N; loads on three feet): [1, 2, 243] at the start of frame 25, [1, 2, 253] at the end of frame 25', \
    'three numbers that the data does not call metres are no place and have no speed'
assert closing.data_facts(tmp / 'worth', [25, 25]) == [] and closing.data_facts(run, None) == [], 'a scene without data, a finding without frames: nothing'
fid = closure.add(run, 'close', 'S1', 't0', 'the arm passes through the cup', frames=[25, 25], version='S1a')['id']
text = closing.with_facts(run, closure.items(run, 'S1'), {'F1': fid}, 'QUESTION')
assert text.startswith('QUESTION\n\nWhat the scene\'s data says') and 'F1: event "contact" at 1.0200 s' in text and closure.items(run, 'S1')[0]['facts'][0].startswith('event "contact"')
print('the data\'s statement: events at their frame, positions, speeds and distances, read without numpy; kept on the item', flush=True)

# ---------------------------------------------------------------- items that bring their own record (made-up items: no other module is needed)
own = tmp / 'own'
(own / 'stage').mkdir(parents=True)
stage_rec(own / 'stage' / '5-fix.json', dict(shots=dict(S1=dict(version='S1fix', dir=str(own / 'lock_S1fix' / 'work' / 'out')))))
kind = lambda fid, run=own: next(r for r in closing.classify(run) if r['id'] == fid)  # noqa: E731
# 1. a finding named before there was a locked shot (source look): raised_by, cure, fact, open_reason
CURE = dict(question='Does the bob swing wider than its own size?', asked_of=dict(version='sim_look1', proof='motionlook/data/r1/look.json', frames=[1, 240]),
            by=['mlookv1_data_S1_codex', 'mlookv1_data_S1_claude'], author='sim_look1', answer='cured', margin={'asked': 2, 'for': 2, 'against': 0, 'flip': 1})
FACT = 'Before this shot was built the motion was revised for this (sim_look1). A program\'s numbers of bob: before {"px": 9.0}; after {"px": 41.0}.'
WAIT = {'class': 'unverified', 'needs': [], 'detail': 'the revision sim_look1 was taken for it before the lock; its question has not been asked of a locked shot'}
STILL = {'class': 'still', 'needs': ['data:bob'], 'detail': 'round 1: the seats still see it'}
look = lambda key, **more: closure.add(own, 'look', 'S1', key, 'the bob hardly moves', frames=[1, 240], kind='motion', reach='data',  # noqa: E731
                                       question=CURE['question'], **more)['id']
a = look('data1', raised_by=['mlook_sim_a_S1_codex', 'mlook_sim_a_S1_claude'], cure=CURE, fact=FACT, handed='sim_look1', open_reason=WAIT)
assert kind(a)['kind'] == 'open', 'cured on the revision and not yet asked of a locked shot: open'
closure.settle(own, a, 'left', 'closure', 'no seat settled it')
r = kind(a)
assert r['kind'] == 'open_reason' and r['record']['open_reason'] == WAIT, r
closure.settle(own, a, 'note', 'triage_S1', 'a viewer would see it', after='cured')
r = kind(a)
assert r['kind'] == 'note_not_followed' and r['record']['was'] == CURE and r['record']['open_reason'] == {
    'class': 'unverified', 'detail': 'cured on sim_look1 before the lock; nobody asked its question of the version that goes on, S1fix'}, r
with closure.ledger(own) as d:
    next(x for x in d['items'] if x['id'] == a)['verify'] = dict(version='S1fix', outcome='cured', question=CURE['question'], votes=[dict(name='verify_S1fix_claude%d' % j) for j in range(2)])
r = kind(a)         # (written by hand: the run has no record of those two seats, and their answer is no closing; with the records the scheduler leaves, it is)
assert r['kind'] == 'note_not_followed' and r['record']['open_reason']['detail'].startswith('the answer of the seats of closure_verify that the item carries names '
                                                                                             'verify_S1fix_claude0, verify_S1fix_claude1, and the run has no task'), r
seated(own, 'verify_S1fix_claude0', 'verify_S1fix_claude1')
assert kind(a)['kind'] == 'closed_evidence' and kind(a)['record']['closing']['asked_of']['version'] == 'S1fix', 'two seats asked its question of the version that goes on'
# (the seat at the scene's end is asked of the version that goes on, closure.close_scene: its dismissals below are of S1fix; one asked of S1a is the row after them)
b = look('data2', raised_by=['mlook_sim_a_S1_codex', 'mlook_sim_a_S1_claude'], cure=CURE, fact=FACT, handed='sim_look1', open_reason=WAIT)
triaged(own, 'triage_S1', b)
closure.settle(own, b, 'dismissed', 'triage_S1', 'no fault on the locked shot', version='S1fix')
r = kind(b)
assert r['kind'] == 'one_seat_look' and r['record']['closing']['earlier'] == CURE and r['record']['closing']['evidence'] == FACT and r['record']['closing']['lacks'] == [], r
c = look('data3', raised_by=['mlook_sim_a_S1_codex', 'mlook_sim_a_S1_claude'], open_reason=STILL)
triaged(own, 'triage_S1', c)
closure.settle(own, c, 'dismissed', 'triage_S1', 'no fault on the locked shot', version='S1fix')
r = kind(c)
assert r['kind'] == 'single_seat' and r['record']['closing']['lacks'] == ['it was raised before the lock by mlook_sim_a_S1_codex, mlook_sim_a_S1_claude and no revision cured it'] \
    and r['record']['closing']['margin']['against'] == 2, r
e = look('data4', raised_by=['rule'], open_reason=dict(STILL, **{'class': 'upstream_not_offered'}))
triaged(own, 'triage_S1', e)
closure.settle(own, e, 'dismissed', 'triage_S1', 'no fault on the locked shot', version='S1fix')
assert kind(e)['kind'] == 'single_seat', 'one seat does not take back a number of a program'
f = look('data5', raised_by=['mlook_sim_a_S1_claude'], open_reason=STILL)
triaged(own, 'triage_S1', f)
closure.settle(own, f, 'dismissed', 'triage_S1', 'no fault on the locked shot', version='S1fix')
assert kind(f)['kind'] == 'one_seat_look', 'one seat against one seat: a look decided by one answer'
before = {x: kind(x)['kind'] for x in (a, b, c, e, f)}
d = closure.load(own)
assert closing.enforce(own, {'closure_standard': 'report'}, d) == [] and {x: next(r for r in closing.classify(own, d) if r['id'] == x)['kind'] for x in before} == before, 'a report changes no reading'
assert sorted(closing.enforce(own, {'closure_standard': 'act'}, d)) == sorted([c, e])
got = {x['id']: x for x in d['items']}
assert got[c]['state'] == 'left' and got[c]['open_reason']['class'] == 'still' and got[c]['open_reason']['needs'] == ['data:bob'] \
    and got[c]['open_reason']['detail'].startswith('round 1: the seats still see it; dismissed by triage_S1'), got[c]
assert got[e]['open_reason']['class'] == 'upstream_not_offered' and got[b]['state'] == 'dismissed' and got[a]['state'] == 'note'
print('a finding named before the lock: a cure on a revision is no closing; a seat\'s "no fault" on the locked shot is a look by one seat when the cure and its\n'
      '  fact are on record, and does not stand against two seats or a program\'s number when nothing cured it; its own reason stands again', flush=True)

# 2. a repair by a round that reopened a locked result (state repair, by reopen): closing, evidence, verify_by, reopen (decision, credit),
#    round_cure (what the round's own seats saw), verify (what the seats of closure_verify answered). A round closes nothing on the answer of
#    its own seats: its repair is a closing only where the round's stage credits it to an answer about the version that goes on by others
again = tmp / 'again'
(again / 'stage').mkdir(parents=True)
stage_rec(again / 'stage' / '5-fix.json', dict(shots=dict(S1=dict(version='S1fix', dir=str(again / 'lock_S1fix' / 'work' / 'out')))))
stage_rec(again / 'stage' / '5-reopen.json', dict(final=dict(S1=dict(version='S1fixre1', dir=str(again / 'lock_S1fixre1' / 'work' / 'out')))))
closure.write(again / 'lock_S1fixre1' / 'work' / 'out' / 'check' / 'check.json', dict(blend_sha256='b' * 64))
SEATS = ['re1_review_S1_motion1_codex', 're1_review_S1_motion1_claude']      # the round's own seats
OUT = ['verify_S1fixre1_codex0', 'verify_S1fixre1_claude0']                    # the seats of closure_verify, asked of the version that goes on
ASK = ['re1_again_S1_codex', 're1_again_S1_claude']                            # other seats, which the round's stage asked itself
Q = 'Does the cup leave the table as the arm lifts?'


def repair(key, credit='verify', by=None, answers=None, named=None, author='sim_re1', version='S1fixre1', seen=None, decision='kept', tasks=True, pin='b' * 64, **more):
    """A repair by reopen as the stage of a round writes it once the round is over. The round's own seats (SEATS) saw
    it cured on the round's lock (`round_cure`). credit "verify": the seats `by` (default OUT) answered `answers`
    about the version `seen` (default `version`), which the item carries as `verify`, and the closing is built from
    that (named: the seats the closing names, where they are others); credit "seats": the closing is by seats that
    the stage asked itself (default ASK), their votes are its evidence; credit None: no credit, and the closing is
    the round's own seats' (as a stage before this form wrote it). pin: the file the seats of closure_verify were
    asked of, as their door records it of the lock's own check (closing.pinned()), on their answer and on the
    closing built from it; None: neither names a file."""
    fid = closure.add(again, 'review', 'S1', key, 'the cup leaves the table too late', frames=[80, 96])['id']
    by = list(OUT if credit == 'verify' else ASK if credit == 'seats' else SEATS) if by is None else list(by)
    answers = answers or ['cured'] * len(by)
    own = dict(question=Q, asked_of=dict(version='S1fixre1', proof='abc', frames=[80, 96]), by=list(SEATS), author=author, answer='cured',
               margin={'asked': 2, 'for': 2, 'against': 0, 'flip': 1})
    filed = {'pin': pin} if pin and credit == 'verify' else {}
    c = dict(question=Q, asked_of=dict(version=version, frames=[80, 96], **filed), by=list(named or by), author=author, answer='cured',
             margin={'asked': len(by) or 1, 'for': len(by) or 1, 'against': 0, 'flip': 1})
    mine = [dict(seat='ck_S1', model='m', session=n, answer='cured') for n in SEATS]          # the round's own seats' rows
    votes = list(named or by) if credit == 'verify' else [dict(seat='ck_S1', model='m', session=n, answer=answers[i]) for i, n in enumerate(by)]
    new = dict(evidence=dict(record='reopen/r1/round.json', lock='S1fixre1', votes=votes, round=dict(votes=mine)), round_cure=own, closing=c,
               reopen=dict(round=1, record='reopen/r1/round.json', decision=decision, outcome='cured', **({'credit': credit} if credit else {})))
    if credit == 'verify':
        new['verify'] = dict(version=seen or version, before='S1fix', outcome='cured' if set(answers) == {'cured'} else 'still there', question=Q,
                             votes=[dict(name=n, outcome=answers[i], reason='seen') for i, n in enumerate(by)], **filed)
    if tasks:                                       # the seats that answered were started and ended: the run's own records of them
        seated(again, *dict.fromkeys(list(named or by) + by))
    closure.settle(again, fid, 'repair', 'reopen', 'cured on %s with version 2 of the data (round 1)' % version, **dict(new, **more))
    return fid


LIM = dict(tolerance=0.02, frames=[80, 96])
BY = dict(rule='proof', phase='data', test='energy')


def ruled(key, source='proof', verify_by=BY, version='S1fixre1', pin='b' * 64, by='proof:energy', rule='proof', limits=LIM, raised=LIM, record='reopen/r1/round.json', credit='rule',
          report=None, tasks=True, **more):
    """A repair by reopen of a finding that a rule raised, credited to that rule made again on the round's trial
    version (`reopen.credit` rule): never pending, no `round_cure`; the closing names the program's task, the rule,
    the limits it was made again with and those it was raised with, and the file the report is about."""
    fid = closure.add(again, source, 'S1', key, 'the energy of the cup rises between frames 80 and 96', frames=[80, 96], **({'verify_by': verify_by} if verify_by else {}))['id']
    c = dict(question='Does the energy of the cup stay within the limit?', asked_of=dict(version=version, **({'pin': pin} if pin else {})), answer='cured', rule=rule, margin=None,
             **({'by': by} if by else {}), **({'limits': limits} if limits is not None else {}), **({'raised': dict(record='proof/energy.json', limits=raised)} if raised is not None else {}))
    c.update(report or {})
    if tasks and c.get('by'):                       # the program's task is a task of the run
        seated(again, *([c['by']] if isinstance(c['by'], str) else c['by']), kind='cmd')
    closure.settle(again, fid, 'repair', 'reopen', 'the proof made again on %s passes (round 1)' % version, closing=c, evidence=dict(lock=version, **({'record': record} if record else {})),
                   reopen=dict(round=1, record='reopen/r1/round.json', decision='kept', outcome='cured', **({'credit': credit} if credit else {})), **more)
    return fid


kinds = lambda: {r['id'].split(':')[-1]: (r['kind'], ((r['record'] or {}).get('open_reason') or {}).get('class')) for r in closing.classify(again)}  # noqa: E731
NO = ('note_not_followed', 'unverified')
# credited to the seats of closure_verify: read from the answer the item carries about the version that goes on
repair('two')
repair('one', by=OUT[:1])
repair('split', answers=['cured', 'still there'])
repair('mine', by=[OUT[0], SEATS[1]])
repair('named', named=ASK)
repair('older', seen='S1fix')
repair('bare', verify=None)
repair('reverted', decision='reverted')
# no credit: the closing of the round's own seats, as it was written before this form; and a credit that is none
repair('own', credit=None)
repair('waiting', credit='pending')
repair('none', credit='none')
# credited to other seats that the round's stage asked itself
repair('seats', credit='seats')
repair('seats_one', credit='seats', by=ASK[:1])
repair('seats_split', credit='seats', answers=['cured', 'still there'])
repair('seats_author', credit='seats', by=ASK + ['sim_re1'])
repair('seats_mine', credit='seats', by=[ASK[0], SEATS[0]])
repair('seats_nobody', credit='seats', by=[])
repair('seats_older', credit='seats', version='S1fix')
repair('seats_rule', credit='seats', by=['proof:energy'], verify_by=BY, evidence=dict(record='reopen/r1/round.json', lock='S1fixre1', votes=[]),
       tasks=False)       # (the program's task stays a program's in the run's records: ruled() journals it)
# credited to the rule that raised it, made again of the version that goes on
ruled('rule')
ruled('rule_stated', verify_by=dict(BY, limits=LIM))
ruled('rule_named', source='review', verify_by=dict(rule='compose'), rule='compose', by='compose:S1')
ruled('rule_item', verify_by=dict(BY, limits=dict(LIM, tolerance=0.05)))
ruled('rule_older', version='S1fix')
ruled('rule_seat', source='review', verify_by=None)
ruled('rule_seat2', source='review', verify_by=dict(rule='seat'))
ruled('rule_limits', limits=dict(LIM, tolerance=0.05))
ruled('rule_unwritten', limits=None)
ruled('rule_unraised', raised=None)
ruled('rule_other', rule='compose')
ruled('rule_nopin', pin=None)
ruled('rule_notask', by=None)
ruled('rule_norecord', record=None)
ruled('rule_nocredit', credit=None)
ruled('rule_remade', pin='c' * 64)
want = dict(two=('closed_evidence', None), one=('one_seat_check', None), split=NO, mine=NO, named=NO, older=NO, bare=NO, reverted=('note_not_followed', 'upstream_refused'),
            own=NO, waiting=NO, none=NO, seats=('closed_evidence', None), seats_one=('one_seat_check', None), seats_split=NO, seats_author=NO, seats_mine=NO, seats_nobody=NO,
            seats_older=NO, seats_rule=NO, rule=('closed_rule', None), rule_stated=('closed_rule', None), rule_named=('closed_rule', None), rule_item=NO, rule_older=NO, rule_seat=NO,
            rule_seat2=NO, rule_limits=NO, rule_unwritten=NO, rule_unraised=NO, rule_other=NO, rule_nopin=NO, rule_notask=NO, rule_norecord=NO, rule_nocredit=NO, rule_remade=NO)
assert kinds() == want, {k: v for k, v in kinds().items() if want.get(k) != v}
rows = {r['id'].split(':')[-1]: r for r in closing.classify(again)}
words = {k: r['record']['open_reason']['detail'] for k, r in rows.items() if (r['record'] or {}).get('open_reason')}
KEPT = 'round 1 was kept on the answer of its own seats (%s)' % ', '.join(sorted(SEATS))
c = rows['two']['record']['closing']
assert c['by'] == OUT and c['asked_of']['version'] == 'S1fixre1' and c['margin'] == dict(asked=2, cured=2, flip=1) and rows['two']['record']['round']['by'] == SEATS, rows['two']
assert rows['one']['record']['closing']['margin'] == dict(asked=1, cured=1, flip=1), 'one seat that was asked after the round and saw it cured is one seat\'s check'
assert words['split'] == KEPT + '; the seats that were asked of S1fixre1, the version that goes on, did not see it cured (still there)', words['split']
assert words['mine'] == KEPT + '; the seats its closing names (%s) are not the seats that answered about S1fixre1 (%s), or are the round\'s' % ((', '.join([OUT[0], SEATS[1]]),) * 2), words['mine']
assert words['named'] == KEPT + '; the seats its closing names (%s) are not the seats that answered about S1fixre1 (%s), or are the round\'s' % (', '.join(ASK), ', '.join(OUT)), words['named']
assert words['older'] == words['bare'] == KEPT + ('; its cure is credited to the seats of closure_verify, and the item carries no answer of theirs about S1fixre1, '
                                                  'the version that goes on'), words['older']
assert words['own'] == words['waiting'] == words['none'] == KEPT + ', and no answer about the version that goes on by anyone else is credited to it', words['own']
assert words['reverted'] == 'the round that was to cure it (round 1) was not kept (reverted): the version that goes on is the one before it', words
assert words['seats_split'] == '1 of the 2 seats that were asked say cured' and words['seats_author'] == 'the session that made the change (sim_re1) is among those who answered', words
assert words['seats_mine'] == KEPT + '; its cure is credited to other seats, and a seat of the round is among those its closing names (%s)' % ', '.join([ASK[0], SEATS[0]]), words['seats_mine']
assert words['seats_nobody'] == KEPT + '; its cure is credited to other seats, and its closing names none', words['seats_nobody']
assert words['seats_older'] == 'cured on S1fix; nobody asked its question of the version that goes on, S1fixre1', words['seats_older']
assert words['seats_rule'] == KEPT + '; its cure is credited to other seats (proof:energy), and no answer of theirs is on record', words['seats_rule']
# a rule's cure: the item alone shows that a rule raised it, that the same rule was made again with the limits it was raised with, of which
# file, by which task; the record of the closing says which limits were compared
assert rows['rule']['record']['limits'] == 'limits as written in the closing; the item states none' and rows['rule']['record']['closing']['by'] == 'proof:energy', rows['rule']
assert rows['rule_stated']['record']['limits'] == 'the limits of the closing, of the record that raised it and of the item are the same', rows['rule_stated']
L1, L2 = '{"frames": [80, 96], "tolerance": 0.02}', '{"frames": [80, 96], "tolerance": 0.05}'
assert words['rule_item'] == 'proof was made again with the limits %s; the item states %s' % (L1, L2), words['rule_item']
assert words['rule_older'] == 'the report of proof made again is of S1fix; the version that goes on is S1fixre1', words['rule_older']
assert words['rule_seat'] == words['rule_seat2'] == ('its cure is credited to the report of a program, and no rule raised it: a program\'s report closes only what a '
                                                     'program raised'), words['rule_seat']
assert words['rule_limits'] == 'proof was made again with the limits %s; it was raised with the limits %s' % (L2, L1), words['rule_limits']
assert words['rule_unwritten'] == 'proof was made again with limits that are not written; it was raised with the limits %s' % L1, words['rule_unwritten']
assert words['rule_unraised'] == 'proof was made again with the limits %s; it was raised with limits that are not written' % L1, words['rule_unraised']
assert words['rule_other'] == 'raised by proof; the program that was made again is compose', words['rule_other']
assert words['rule_nopin'] == 'the report of proof made again does not name the file it is about', words['rule_nopin']
assert words['rule_notask'] == 'the report of proof made again names no task of the program' and words['rule_norecord'] == 'the report of proof made again names no record of the round that holds it'
assert words['rule_nocredit'] == 'round 1 was kept on the answer of its own seats, and no answer about the version that goes on by anyone else is credited to it', words['rule_nocredit']
assert words['rule_remade'] == ('cured on S1fixre1 (cccccccccccc); the version of that name that goes on is another file (bbbbbbbbbbbb, by lock_S1fixre1/work/out/check/check.json): '
                                'it was made again under its name since, and nobody asked the question of that one'), words['rule_remade']
assert all(r['kind'] != 'closed_other' for r in closing.classify(again)), 'every repair of a round has a reading'
d = closure.load(again)
assert closing.enforce(again, {'closure_standard': 'report'}, d) == [] and {r['id'].split(':')[-1]: (r['kind'], ((r['record'] or {}).get('open_reason') or {}).get('class'))
                                                                           for r in closing.classify(again, d)} == want, 'a report changes no reading'
changed = closing.enforce(again, {'closure_standard': 'act'}, d)
got = {x['id'].split(':')[-1]: x for x in d['items']}
assert sorted(i.split(':')[-1] for i in changed) == sorted(k for k, v in want.items() if v[0] == 'note_not_followed'), changed
assert got['reverted']['state'] == 'left' and got['reverted']['open_reason']['class'] == 'upstream_refused' and got['two']['state'] == 'repair' and got['rule']['state'] == 'repair' \
    and got['own']['state'] == 'left' and got['own']['open_reason']['class'] == 'unverified' and got['seats']['state'] == 'repair'
# a round that was not kept, as the round itself leaves the item: its own reason stands; without one the words are read
closure.add(again, 'review', 'S1', 'kept_before', 'the lid drifts')
closure.settle(again, 'review:S1:kept_before', 'left', 'reopen', 'the data was reopened and the earlier version kept (version 1, round 1 of 1): the close look rejected it',
               open_reason={'class': 'worse', 'detail': 'the close look rejected it', 'needs': ['data']})
closure.add(again, 'review', 'S1', 'kept_words', 'the lid drifts')
closure.settle(again, 'review:S1:kept_words', 'left', 'reopen', 'the data was reopened and the earlier version kept (version 1, round 1 of 1): refused')
assert kinds()['kept_before'] == ('open_reason', 'worse') and kinds()['kept_words'] == ('open_reason', 'upstream_refused'), kinds()
print('a repair by a round that reopened a locked result is a closing only where it is credited to an answer about the version that goes on by others: the seats\n'
      '  of closure_verify (read from the answer the item carries: two see it cured, closed on evidence; one, one seat\'s check; a split, a seat of the round, other\n'
      '  names, another version, no answer: none), other seats of the stage (none where a seat of the round or the author is among them), or the rule that raised\n'
      '  it made again with the limits it was raised with, of the file that goes on (none on a seat\'s finding, with other limits, another rule, another version\n'
      '  or file); no credit, and the round\'s own seats close nothing; a round that was not kept cured nothing (upstream_refused)', flush=True)

# 2b. the fields the stage of a round really writes, and what the standard leaves of them
stage_rec(again / 'stage' / '5-reopen.json', dict(final=dict(S1=dict(version='S1fixre1', dir=str(again / 'lock_S1fixre1' / 'work' / 'out'), reopen=dict(round=1, of='S1fix', proof='abc')))))
RO = dict(round=1, record='reopen/r1/round.json', decision='kept', outcome='cured')
ROUND = dict(question=Q, asked_of=dict(version='S1fixre1', proof='abc', frames=[80, 96], pin='b' * 64), by=list(SEATS), author='sim_re1', answer='cured',
             margin={'asked': 2, 'for': 2, 'against': 0, 'flip': 1}, evidence=dict(votes=[dict(seat='ck_S1', model='m', session=n, answer='cured') for n in SEATS]))
said = lambda names, answers=None: [dict(seat='ck_S1', model='m', session=n, answer=(answers or ['cured'] * len(names))[i]) for i, n in enumerate(names)]  # noqa: E731


def credited(key, credit='seats', by=None, answered=None, of=None, verify=True, tasks=True, **more):
    """A repair by reopen with every field the stage writes. credit "seats": `evidence.votes` holds one row for each seat the closing names
    (`session`: its name; `seat`: the finding's seat it stood for), the round's own rows are under `evidence.round`; credit "verify": the
    names only, and the rows are the item's `verify`. answered: the rows on record, where they are others; of: what the closing says it is of."""
    fid = closure.add(again, 'review', 'S1', key, 'the cup leaves the table too late', frames=[80, 96])['id']
    by = list((OUT if credit == 'verify' else ASK) if by is None else by)
    c = dict(question=Q, asked_of=dict(dict(version='S1fixre1', pin='b' * 64, proof='abc', frames=[80, 96]), **(of or {})), by=by, author='sim_re1', answer='cured',
             margin={'asked': len(by), 'for': len(by), 'against': 0, 'flip': 1})
    ev = dict(record='reopen/r1/round.json', lock='S1fixre1', replaced='S1fix', data_version=2, votes=(list(by) if credit == 'verify' else said(by)) if answered is None else answered,
              round=dict(votes=ROUND['evidence']['votes']))
    new = dict(closing=c, evidence=ev, round_cure=ROUND, after='cured', after_version='S1fixre1', reach='data', reopen=dict(RO, credit=credit), reopen_credit=dict(how=credit))
    if credit != 'verify' and isinstance(verify, dict):
        new['verify'] = verify                      # what the seats of closure_verify said of it, beside a cure credited to others
    if credit == 'verify' and verify:
        new['verify'] = dict(version='S1fixre1', before='S1fix', pin='b' * 64, outcome='cured', question=Q, shown='asked on its own frames of both versions',
                             votes=[dict(name=n, outcome='cured', reason='seen') for n in by])
        if verify == 'no pin':                      # the lock's check stated no file when the seats were asked
            del new['verify']['pin']
    if tasks:
        seated(again, *by)
    closure.settle(again, fid, 'repair', 'reopen', 'cured on S1fixre1 with version 2 of the data (round 1)', **dict(new, **more))
    return fid


credited('r_seats')
credited('r_three', by=ASK + ['re1_again_S1_x'])
credited('r_round', answered=said(SEATS))                          # the rows are the round's own seats', as many as the closing names
credited('r_twice', answered=said([ASK[0], ASK[0]]))
credited('r_twice_named', by=[ASK[0], ASK[0]])                     # the closing names one seat twice, and its two rows are on record: one session is one answer
credited('r_unnamed', answered=[dict(seat='ck_S1', answer='cured'), dict(seat='ck_S1', session=ASK[1], answer='cured')])
credited('r_norows', answered=[])
credited('r_said', answered=said(ASK, ['cured', 'still there']))
credited('r_verify', credit='verify', was=dict(state='note', by='reopen', why='seen cured by the first question'))
credited('r_verify_of', credit='verify', of=dict(version='S1fix'))
credited('r_verify_pin', credit='verify', of=dict(pin='c' * 64))
credited('r_verify_nopin', credit='verify', of=dict(pin=None))
credited('r_verify_bare', credit='verify', of=dict(pin=None), verify='no pin')        # no file named on either side: what the answer was asked of is not named
credited('r_verify_onlymine', credit='verify', verify='no pin')                       # the closing names a file, the answer names none
lapsed = closure.add(again, 'review', 'S1', 'r_lapsed', 'the cup leaves the table too late', frames=[80, 96])['id']
LAPSE = 'round 2 locked the shot again: what was credited on S1fixre1 is not an answer about the version that goes on'
closure.settle(again, lapsed, 'left', 'reopen', LAPSE, open_reason={'class': 'unverified', 'detail': LAPSE, 'needs': []}, round_cure=ROUND,
               reopen=dict(RO, round=2, credit='none', credited=dict(how='seats', on='S1fixre1', pin='b' * 64, round=1, record='reopen/r1/round.json', closing=dict(ROUND, by=ASK))))
bare = closure.add(again, 'review', 'S1', 'r_bare', 'the lid drifts', frames=[80, 96])['id']
closure.settle(again, bare, 'repair', 'reopen', 'the look no longer raises it', closing=dict(ROUND), was=dict(state='note', by='triage_S1', why='for the author'))
more = dict(r_seats=('closed_evidence', None), r_three=('closed_evidence', None), r_round=NO, r_twice=NO, r_twice_named=NO, r_unnamed=NO, r_norows=NO, r_said=NO, r_verify=('closed_evidence', None),
            r_verify_of=NO, r_verify_pin=NO, r_verify_nopin=NO, r_verify_bare=NO, r_verify_onlymine=NO, r_bare=NO, r_lapsed=('open_reason', 'unverified'))
got = {k: v for k, v in kinds().items() if k in more}
assert got == more, {k: v for k, v in got.items() if more[k] != v}
rows = {r['id'].split(':')[-1]: r for r in closing.classify(again)}
words = {k: r['record']['open_reason']['detail'] for k, r in rows.items() if (r['record'] or {}).get('open_reason')}
assert words['r_round'] == 'the answers on record (%s) are not one for each seat its closing names (%s)' % (', '.join(SEATS), ', '.join(ASK)), words['r_round']
assert words['r_twice'] == 'the answers on record (%s) are not one for each seat its closing names (%s)' % (', '.join([ASK[0], ASK[0]]), ', '.join(ASK)), words['r_twice']
assert words['r_twice_named'] == 'the answers on record (%s) are not one for each seat its closing names (%s)' % ((', '.join([ASK[0], ASK[0]]),) * 2), words['r_twice_named']
assert words['r_unnamed'] == 'the answers on record (a row with no name, %s) are not one for each seat its closing names (%s)' % (ASK[1], ', '.join(ASK)), words['r_unnamed']
assert words['r_norows'] == KEPT + '; its cure is credited to other seats (%s), and no answer of theirs is on record' % ', '.join(ASK), words['r_norows']
assert words['r_said'] == '1 of the 2 seats that were asked say cured', words['r_said']
assert words['r_verify_of'] == KEPT + '; its closing is of S1fix (the file bbbbbbbbbbbb), and the answer it is credited to is about S1fixre1 (the file bbbbbbbbbbbb)', words['r_verify_of']
assert words['r_verify_pin'] == KEPT + '; its closing is of S1fixre1 (the file cccccccccccc), and the answer it is credited to is about S1fixre1 (the file bbbbbbbbbbbb)', words['r_verify_pin']
assert words['r_verify_nopin'] == KEPT + '; its closing is of S1fixre1, naming no file, and the answer it is credited to is about S1fixre1 (the file bbbbbbbbbbbb)', words['r_verify_nopin']
assert words['r_bare'] == ('a repair by the stage of a round: it names no round and no credit, so nobody is on record as having asked its question of the version that '
                           'goes on'), words['r_bare']
# no file named on either side is NO closing: a missing pin does not agree with a missing pin (this row read closed_evidence before the reader asked for the
# file the seats were asked of); a file on one side only is none either
assert words['r_verify_bare'] == KEPT + '; the answer of the seats of closure_verify about S1fixre1 does not name the file they were asked of (`verify.pin`)', words['r_verify_bare']
assert words['r_verify_onlymine'] == words['r_verify_bare'], 'the answer names no file, whatever the closing names: the same lack (its words named the two sides before)'
# an item whose credit lapsed (the stage was made again and its kept round locked the shot again): left by reopen with its reason, no closing beside it; the
# round's stage wrote it, and nobody is asked about it here
it = next(x for x in closure.load(again)['items'] if x['id'] == lapsed)
assert rows['r_lapsed']['record'] == dict(open_reason=it['open_reason']) and closing.round_item(it) and closing.round_cure(it) is None \
    and lapsed not in [x['id'] for x in closing.to_verify(again, 'S1', 'S1fixre2')], rows['r_lapsed']
# the standard's own writing at the end of the scene: a round's item that reads as a closing stays exactly as the round's stage wrote it (its
# closing with the stage's margin and what it was asked of, no copy of the round's record beside it); on one that is no closing the closing that
# did not stand goes under `no_closing`, and `was` stays what the stage wrote there (the item before the round)
for mode in ('report', 'act'):
    d = closure.load(again)
    before = {x['id'].split(':')[-1]: dict(x) for x in d['items']}
    changed = [i.split(':')[-1] for i in closing.enforce(again, {'closure_standard': mode}, d)]
    after = {x['id'].split(':')[-1]: x for x in d['items']}
    for k in ('r_seats', 'r_three', 'r_verify', 'r_lapsed', 'two', 'one', 'seats', 'rule', 'rule_stated'):
        assert after[k] == before[k], 'a closing of a kept round is left as its stage wrote it (%s, %s): %s' % (k, mode, {f: (before[k].get(f), after[k].get(f)) for f in after[k] if after[k].get(f) != before[k].get(f)})
    assert after['r_verify']['closing']['margin'] == {'asked': 2, 'for': 2, 'against': 0, 'flip': 1} and after['r_verify']['closing']['asked_of']['proof'] == 'abc' and 'round' not in after['r_verify']
    assert after['r_bare']['was'] == dict(state='note', by='triage_S1', why='for the author') and after['r_bare']['no_closing'] == ROUND, after['r_bare']
    assert after['r_round']['no_closing']['by'] == ASK and 'was' not in after['r_round'] and after['r_round']['open_reason']['detail'] == words['r_round'], after['r_round']
    assert (after['r_round']['state'], after['r_round']['by']) == (('left', 'closure') if mode == 'act' else ('repair', 'reopen')) and ('r_round' in changed) is (mode == 'act')
    # ... and with act it is the standard's item from then on, an open finding left with its reason like every other the standard left: the last word
    # on it is no longer the round's stage's (round_item is False), the round's record stays on it as it was written
    assert closing.round_item(after['r_round']) is (mode == 'report') and closing.round_wrote(after['r_round']) is (mode == 'report') and after['r_round']['reopen'] == before['r_round']['reopen']
    if mode == 'act':
        assert closing._settled_since(after['r_round']) == 'left by closure since the label was written', 'a late answer of the label seat is not written over it'
        snap = json.dumps(d, sort_keys=True)
        assert closing.enforce(again, {'closure_standard': 'act'}, d) == [] and json.dumps(d, sort_keys=True) == snap, 'a second enforcement writes nothing'
        assert next(x for x in closing.classify(again, d) if x['id'].endswith(':r_round'))['kind'] == 'open_reason'
    assert {x['id'].split(':')[-1]: (x['kind'], ((x['record'] or {}).get('open_reason') or {}).get('class')) for x in closing.classify(again, d) if x['id'].split(':')[-1] in more
            and (mode == 'report' or more[x['id'].split(':')[-1]] != NO)} == {k: v for k, v in more.items() if mode == 'report' or v != NO}, 'what the standard wrote changes no reading'
print('the fields a round\'s stage writes: a credit to seats it asked itself needs their answers on record, one row for each seat the closing names, by the name of its\n'
      '  session (the round\'s own rows, a name twice, a row with no name, no rows: no closing); a credit to the seats of closure_verify needs a closing that is of the\n'
      '  version and the file their answer is about; a repair with no round and no credit says so. At the end of the scene a closing of a kept round stays exactly as\n'
      '  its stage wrote it, and what did not stand is kept under no_closing, never over the stage\'s `was`', flush=True)

# 2b'. three more of the same kind
# - who the round's own seats were is known from the item alone (`round_cure.by`): a cure credited to seats, of an item that names none, is no
#   closing, whoever its closing names (here: the round's own two). A rule's cure needs no such list: a program's report is no seat's answer
credited('h_seats', by=SEATS, round_cure=None)
credited('h_verify', credit='verify', by=SEATS, round_cure=None)
credited('h_seats_empty', round_cure=dict(ROUND, by=[]))
credited('h_verify_named', credit='verify', by=SEATS)             # the same with the round's record on it: its own seats are refused as such
# - credit seats: no answer rows, no closing, also for a finding that says a SEAT is to show its cure (`verify_by.rule` "seat": it names no rule). In an earlier version
#   that word was taken for a rule's name, the rows were not asked for, and such an item closed on the names and the margin of its closing alone. The
#   same for a finding that a rule raised (`seats_rule`, above): a program's task named as a seat, with no rows, is no answer of a seat
credited('h_seat_norows', answered=[], verify_by=dict(rule='seat'))
credited('h_seat_rows', verify_by=dict(rule='seat'))
# - limits that are written as nothing are no limits: null or {} on both sides is not "the same limits"
ruled('h_null', limits=None, raised=None, report=dict(limits=None, raised=dict(record='proof/energy.json', limits=None)))
ruled('h_empty', limits={}, raised={})
ruled('h_item_null', verify_by=dict(BY, limits=None))
# - the report of a rule made again says cured, and names its question
ruled('h_said', report=dict(answer='still there'))
ruled('h_noquestion', report=dict(question=None))
# - the ground of a rule's closing is the report's own fields, each of them: the rule, the record that raised it, the limits on both sides, the
#   version and its file, cured with its question, the round's record, a task. What `by` names is no part of the ground: a report with every field
#   closes though the round's own record names the same task (under this credit the program is the round's own measure). But what `by` names is the
#   task of the program, by the run's own records: a report with every field whose `by` names seats (sessions that judge) is no closing, since only
#   the report of a program stands behind a rule; and a closing with seats' names and a margin and none of the rule's fields closes nothing
ruled('g_norule', report=dict(rule=None))
ruled('g_noraised', report=dict(raised=dict(limits=LIM)))
ruled('g_noversion', version=None)
ruled('g_seats', by=list(ASK), tasks=False)        # (the seats the stage asked itself: journaled as sessions that judge, and ended)
ruled('g_round', round_cure=dict(ROUND, by=['proof:energy']))
ruled('g_names', pin=None, by=list(ASK), rule=None, limits=None, raised=None, report=dict(margin={'asked': 2, 'for': 2, 'against': 0, 'flip': 1}), tasks=False)
# - seats who saw the cure on something the shot was built from were not asked of the shot's version, though the records tie the two by hash
#   (a rule's measurement of it would be carried, held(); the answer of seats who looked at pictures is not)
closure.write(again / 'compose' / 'shots' / 'lock_S1fixre1' / 'S1.json', dict(previous='set_a', before_sha256='7' * 64))
closure.write(again / 'compose' / 'sets' / 'set_a' / 'S1.json', dict(sha256='7' * 64))
credited('h_built', of=dict(version='set_a', pin='7' * 64))
assert closing.carried_on(again, 'S1', 'set_a', 'S1fixre1', dict(pin='7' * 64))[0] is True, 'the records do tie the two'
want_h = dict(h_seats=NO, h_verify=NO, h_seats_empty=NO, h_verify_named=NO, h_seat_norows=NO, h_seat_rows=('closed_evidence', None), h_null=NO, h_empty=NO, h_item_null=('closed_rule', None), h_said=NO, h_noquestion=NO, h_built=NO,
              g_norule=NO, g_noraised=NO, g_noversion=NO, g_seats=NO, g_round=('closed_rule', None), g_names=NO)
got = {k: v for k, v in kinds().items() if k in want_h}
assert got == want_h, {k: v for k, v in got.items() if want_h[k] != v}
rows = {r['id'].split(':')[-1]: r for r in closing.classify(again)}
words = {k: r['record']['open_reason']['detail'] for k, r in rows.items() if (r['record'] or {}).get('open_reason')}
BLIND = 'round 1 was kept on the answer of its own seats; the item does not name those seats (no `round_cure.by`), so the seats its cure is credited to cannot be told from them'
assert words['h_seats'] == words['h_verify'] == words['h_seats_empty'] == BLIND, words['h_seats']
assert words['h_verify_named'] == KEPT + '; the seats its closing names (%s) are not the seats that answered about S1fixre1 (%s), or are the round\'s' % ((', '.join(SEATS),) * 2), words['h_verify_named']
assert words['h_seat_norows'] == KEPT + '; its cure is credited to other seats (%s), and no answer of theirs is on record' % ', '.join(ASK), words['h_seat_norows']
assert rows['rule']['record']['closing'].get('round_cure') is None and 'round_cure' not in next(x for x in closure.load(again)['items'] if x['id'].endswith(':rule')), 'a rule\'s cure is closed with no list of seats'
assert words['h_null'] == words['h_empty'] == 'proof was made again with limits that are not written; it was raised with limits that are not written', words['h_null']
assert rows['h_item_null']['record']['limits'] == 'limits as written in the closing; the item states none', rows['h_item_null']
assert words['h_said'] == words['h_noquestion'] == 'the report of proof made again does not say cured of a named version with its question', words['h_said']
assert words['h_built'] == 'cured on set_a; nobody asked its question of the version that goes on, S1fixre1', words['h_built']
GROUND = 'the report of proof made again of S1fixre1 (the file bbbbbbbbbbbb), with the limits it was raised with (proof/energy.json); the record of the round: reopen/r1/round.json'
assert rows['rule']['record']['ground'] == rows['g_round']['record']['ground'] == GROUND and 'not_checked' not in rows['g_round']['record'], rows['g_round']['record']
assert words['g_seats'] == ('its closing names %s as the task of the program, and the run\'s records say of those tasks: a session (kind `claude`), a session (kind `claude`): '
                            'only the report of a program stands behind a rule' % ', '.join(ASK)) and rows['g_seats']['record']['was']['by'] == ASK, words['g_seats']
assert words['g_norule'] == 'raised by proof; the program that was made again is not named', words['g_norule']
assert words['g_noraised'] == 'the report of proof made again does not name the record that raised the finding', words['g_noraised']
assert words['g_noversion'] == 'the report of proof made again does not say cured of a named version with its question', words['g_noversion']
assert words['g_names'] == 'the report of proof made again does not name the file it is about', words['g_names']
print('a cure credited to seats is no closing where the item does not name the round\'s own seats; limits written as null or {} are no limits; a rule\'s report that does not\n'
      '  say cured, or names no question, closes nothing; the ground of a rule\'s closing is the report\'s fields, each of them, and never what `by` names; seats who saw\n'
      '  the cure on what the shot was built from were not asked of the shot\'s version', flush=True)

# 2b''. an item of the data itself (no shot) under the credit of a rule: the report is about every lock in use, each with its file
PINS = {'S1fixre1': '1' * 64, 'S2are1': '2' * 64}
PRINT = lambda pins: __import__('hashlib').sha256(json.dumps(pins, sort_keys=True, separators=(',', ':')).encode('utf-8')).hexdigest()  # noqa: E731
assert lib.fingerprint(PINS) == PRINT(PINS) == PRINT(dict(reversed(list(PINS.items())))), 'the fingerprint of the map of files, whatever the order it was written in'


def scene_of(name, locks, stated=None):
    """A scene whose shots go on as `locks` ({shot: version}); the check of each lock states its file (stated: {version: hash}, default PINS)."""
    run = tmp / name
    (run / 'stage').mkdir(parents=True)
    for tag_ in locks.values():
        h = (PINS if stated is None else stated).get(tag_)
        closure.write(run / 's' / ('lock_' + tag_) / 'work' / 'out' / 'check' / 'check.json', dict(blend_sha256=h) if h else {})
    stage_rec(run / 'stage' / '5-reopen.json', dict(final={sid_: dict(version=tag_, dir=str(run / 's' / ('lock_' + tag_) / 'work' / 'out')) for sid_, tag_ in locks.items()}))
    return run


wide = scene_of('wide', dict(S1='S1fixre1', S2='S2are1'))


def data_rule(key, names=('S1fixre1', 'S2are1'), pins=PINS, pin=True, shot=None, of=None, run=wide):
    fid = closure.add(run, 'proof', shot, key, 'the energy of the cup rises between frames 80 and 96', verify_by=BY)['id']
    of = dict(version=list(names), pins=dict(pins), **({'pin': PRINT(pins) if pin is True else pin} if pin else {})) if of is None else of
    seated(run, 'proof:energy', kind='cmd')
    closure.settle(run, fid, 'repair', 'reopen', 'the proof made again on every new lock passes (round 1)', evidence=dict(record='reopen/r1/round.json'),
                   closing=dict(question='Does the energy of the cup stay within the limit?', asked_of=of, answer='cured', rule='proof', by='proof:energy', limits=LIM,
                                raised=dict(record='proof/energy.json', limits=LIM)), reopen=dict(RO, credit='rule'), round_cure=dict(ROUND, by=['proof:energy']))
    return fid.split(':')[-1]


ONE = {'S1fixre1': '1' * 64}
data_rule('w_all')
data_rule('w_lacks', names=('S1fixre1',), pins=ONE)                                           # a lock in use that the report is not about
data_rule('w_nofile', pins=ONE)
data_rule('w_other', names=('S1fixre1', 'S2a'), pins={'S1fixre1': '1' * 64, 'S2a': '2' * 64})
data_rule('w_more', names=('S1fixre1', 'S2are1', 'S3a'), pins=dict(PINS, S3a='3' * 64))        # one more than is in use
data_rule('w_pins_more', pins=dict(PINS, S3a='3' * 64))                                        # the files of one more lock than the list names (the fingerprint is of that map)
data_rule('w_remade', pins=dict(PINS, S2are1='3' * 64))
data_rule('w_print', pin='f' * 64)
data_rule('w_noprint', pin=None)
data_rule('w_shot', shot='S1')
data_rule('w_empty', of=dict(version=[], pins={}, pin=PRINT({})))
data_rule('w_nopins', of=dict(version=sorted(PINS), pin=PRINT(PINS)))                          # a missing key
data_rule('w_name', of=dict(version='S1fixre1', pin='1' * 64))                                # the form of an item of a shot, on an item of the data
data_rule('w_nothing', of=dict(version='no-such-version', pin='1' * 64))                      # a version of nothing
data_rule('w_folder', of=dict(version=str(wide / 'data' / 'versions' / 'v2'), pin='1' * 64))  # the folder a trial was made in
data_rule('w_nothing_list', names=('no-such-version',), pins={'no-such-version': '1' * 64})
data_rule('w_one', names=('S1fixre1',), pins=ONE, run=scene_of('wide_one', dict(S1='S1fixre1')))                       # the round made one lock, the only one in use: the same form
data_rule('w_unstated', run=scene_of('wide_unstated', dict(S1='S1fixre1', S2='S2are1'), stated=ONE))                   # the check of a lock in use states no file
got = {r['id'].split(':')[-1]: r for run_ in (wide, tmp / 'wide_one', tmp / 'wide_unstated') for r in closing.classify(run_)}
assert {k: r['kind'] for k, r in got.items()} == dict({k: 'note_not_followed' for k in got}, w_all='closed_rule', w_one='closed_rule') and len(got) == 18, {k: r['kind'] for k, r in got.items()}
words = {k: r['record']['open_reason']['detail'] for k, r in got.items() if (r['record'] or {}).get('open_reason')}
assert got['w_all']['record']['ground'] == ('the report of proof made again of S1fixre1, S2are1 (the files S1fixre1: 111111111111, S2are1: 222222222222), with the limits it was raised with '
                                            '(proof/energy.json); the record of the round: reopen/r1/round.json') and got['w_all']['record']['not_checked'] == 'that the locks that go on are the locks the round made', got['w_all']
assert words['w_lacks'] == 'the report of proof made again is of S1fixre1; S2are1 goes on too, and the report is not about it', words['w_lacks']
assert words['w_nofile'] == words['w_nopins'].replace('names none', 'names S1fixre1') == 'the report of proof made again is of S1fixre1, S2are1, and does not name the file of each (`asked_of.pins` names S1fixre1)', words['w_nopins']
assert words['w_other'] == 'the report of proof made again is of S1fixre1, S2a; S2a is not a version that goes on', words['w_other']
assert words['w_pins_more'] == 'the report of proof made again is of S1fixre1, S2are1, and does not name the file of each (`asked_of.pins` names S1fixre1, S2are1, S3a)', words['w_pins_more']
assert words['w_more'] == 'the report of proof made again is of S1fixre1, S2are1, S3a; S3a is not a version that goes on', words['w_more']
assert words['w_remade'] == ('the report of proof made again is of the file 333333333333 as S2are1; the records state another for it (s/lock_S2are1/work/out/check/check.json: 222222222222): '
                             'it was made again under its name'), words['w_remade']
assert words['w_print'] == 'the report of proof made again names ffffffffffff as the fingerprint of its files; the files it names (S1fixre1, S2are1) come to %s' % PRINT(PINS)[:12], words['w_print']
assert words['w_noprint'] == 'the report of proof made again names nothing as the fingerprint of its files; the files it names (S1fixre1, S2are1) come to %s' % PRINT(PINS)[:12], words['w_noprint']
assert words['w_shot'] == 'the report of proof made again is of 2 versions (S1fixre1, S2are1); the item is of one shot, whose version that goes on is S1fixre1', words['w_shot']
assert words['w_empty'] == 'the report of proof made again does not say cured of a named version with its question', words['w_empty']
NOLIST = 'the report of proof made again is of %s; the item is of no shot, and a report about it names every lock in use with its file'
assert words['w_name'] == NOLIST % 'S1fixre1' and words['w_nothing'] == NOLIST % 'no-such-version' and words['w_folder'] == NOLIST % str(wide / 'data' / 'versions' / 'v2'), words['w_name']
assert words['w_nothing_list'] == 'the report of proof made again is of no-such-version; no-such-version is not a version that goes on', words['w_nothing_list']
assert words['w_unstated'] == ('the report of proof made again is of the file 222222222222 as S2are1; no record of the run states the file of S2are1, so the two cannot be held '
                               'together'), words['w_unstated']
print('an item of the data itself under the credit of a rule is held against the locks in use: closed by a report that names every version that goes on with its file and the\n'
      '  fingerprint of those files, each the file the records state; not with a lock in use left out, a version that does not go on (a version of nothing, one more), a file\n'
      '  missing, the file of one lock more, another file, a file no record states, another fingerprint or none, an empty list, a missing key, a string in place of the list (a name, the folder of a\n'
      '  trial), or on an item of one shot. That the locks in use are the round\'s is not checked here, and the record says so', flush=True)

# 2c. a finding that the stage's first question closed (a note by reopen: seats of that stage saw it cured in the version that goes on, no round)
FQ = ['reopencheck0_point1_codex', 'reopencheck0_point1_claude']


def first(key, by=FQ, answers=None, on='S1fixre1', state='note', pin=None, margin=True, rows=True, proof=None, record='reopen/seen/check0', tasks=True, **more):
    """A note by reopen as the first question of a round's stage writes it. margin: True, as that stage writes it; a dict or None, written as given;
    False, no such key. rows: the answers of the seats are on record (`evidence.votes`), none are, or ("names") only the seats' names are there, as
    where that stage read the answer from a record of the seats of closure_verify. proof: the proof id of the lock, as that stage names it. record:
    what the evidence names as its record ("verify": the answer was read from the item's own record of those seats, and nobody was started)."""
    fid = closure.add(again, 'review', 'S1', key, 'the cup leaves the table too late', frames=[80, 96])['id']
    c = dict(question='Is the finding still there in the trial view?', asked_of=dict(version=on, frames=[80, 96], **({'pin': pin} if pin else {}), **({'proof': proof} if proof else {})),
             by=list(by), answer='cured', **({} if margin is False else {'margin': {'asked': len(by), 'for': len(by), 'against': 0, 'flip': 1} if margin is True else margin}))
    votes = {'votes': list(by) if rows == 'names' else said(by, answers)} if rows else {}
    if tasks:                                       # the seats it names were started and ended: the run's own records of them
        seated(again, *by)
    closure.settle(again, fid, state, 'reopen', 'seen cured on %s' % on, **dict(dict(after='cured', after_version=on, closing=c, was=dict(state='left', by='sched', why='the data is fixed'),
                                                                                   evidence=dict(record=record, **votes)), **more))
    return fid


first('f_two')
first('f_one', by=FQ[:1])
first('f_older', on='S1fix')
want2 = dict(f_two=('closed_evidence', None), f_one=('one_seat_check', None), f_older=NO)
got = {k: v for k, v in kinds().items() if k in want2}
assert got == want2, got
rows = {r['id'].split(':')[-1]: r for r in closing.classify(again)}
assert rows['f_two']['record']['closing']['by'] == FQ and rows['f_two']['record']['closing']['question'] == 'Is the finding still there in the trial view?', rows['f_two']
assert rows['f_older']['record']['open_reason']['detail'] == 'cured on S1fix; nobody asked its question of the version that goes on, S1fixre1', rows['f_older']
# ... the forms other hands write, read by the same rule. The first question of a round's stage as the lane of the rounds writes it (a note by `reopen`,
# asked of the version that goes on, by the tasks of its seats, the stage's own record named as evidence): what the names stand for is read from the
# run's records of those tasks, never from the shape of a name
T4 = ['reopenseen0_point1_codex', 'reopenseen0_point1_claude']
first('t4_seen', by=T4, record='reopen/input.json')
first('t4_older', by=T4, on='S1fix', record='reopen/input.json')
first('t4_ghosts', by=['reopenseen0_point2_codex', 'reopenseen0_point2_claude'], record='reopen/input.json', tasks=False)
rows = {r['id'].split(':')[-1]: r for r in closing.classify(again)}
assert rows['t4_seen']['kind'] == 'closed_evidence' and rows['t4_seen']['record']['closing']['by'] == T4 and rows['t4_seen']['record']['closing']['asked_of']['version'] == 'S1fixre1', rows['t4_seen']
assert rows['t4_older']['kind'] == 'note_not_followed' and rows['t4_older']['record']['open_reason']['detail'] == 'cured on S1fix; nobody asked its question of the version that goes on, S1fixre1'
assert rows['t4_ghosts']['kind'] == 'note_not_followed' and 'the run has no task of those names' in rows['t4_ghosts']['record']['open_reason']['detail'], rows['t4_ghosts']
print('the first question of a round\'s stage in the form of the lane of the rounds: closed where its seats are tasks of the run that ended and it was asked of\n'
      '  the version that goes on', flush=True)
# ... how many were asked and how many said cured is READ, never assumed, and read from the answers on record only (one row for each seat the closing
#     names). A closing that names seats and has no rows counts nothing, whatever margin it states: a margin is the writer's word of how many said cured.
#     (In an earlier version every seat such a closing named counted as one that was asked and said cured; the first cure of that read a written
#     margin in the place of the rows, and that reading is taken back: rows f_margin and f_mine closed there and do not close now.)
first('f_rows', margin=False)                                                   # the answers on record, no margin
first('f_margin', rows=False)                                                   # the margin as the stage writes it, no answers on record: the writer's word
first('f_mine', rows=False, margin=dict(asked=2, cured=2, flip=1))              # the margin in this module's own form
first('f_names', rows=False, margin=False)                                      # two names and nothing else
first('f_null', rows=False, margin=None)                                        # the margin written as null
first('f_half', rows=False, margin={'asked': 2})                                # how many said cured is not written
first('f_word', rows=False, margin={'asked': 'two', 'for': 'two'})              # words in the place of the numbers
first('f_true', rows=False, by=FQ[:1], margin={'asked': True, 'for': True})     # true is not the number 1
first('f_short', rows=False, margin={'asked': 2, 'for': 1})                     # a margin that says one of the two did not say cured: no answers either
first('f_twice', rows=False, by=[FQ[0], FQ[0]])                                 # one seat named twice, "2 of 2" by the margin: one seat is one answer
first('f_short_rows', answers=['cured', 'still there'])                         # the answers on record: one of the two did not say cured
first('f_twice_rows', by=[FQ[0], FQ[0]])                                        # two rows of one session
first('f_against', margin={'asked': 2, 'for': 2, 'against': 1, 'flip': 1})         # every answer on record says cured, and the closing's own margin counts one against
first('f_against_one', by=FQ[:1], margin={'asked': 1, 'for': 1, 'against': 2, 'flip': 1})
first('f_against_none', margin={'asked': 2, 'for': 2, 'against': 0, 'flip': 1})    # (a margin that counts none against is the form the stage writes: row f_two)
first('f_against_split', answers=['cured', 'still there'], margin={'asked': 2, 'for': 1, 'against': 1, 'flip': 1})    # the rows and the margin agree: one did not say cured
# ... a rule's cure has no margin BY FORM (null) and rests on the report: under the credit of a rule it is not counted at all (ruled(): every such
#     closing of this file carries `margin: null`, as the stage writes it)
# ... a closing is a rule's report ONLY under the credit of a rule. A finding that a rule raised and that seats saw cured at the first question is counted
#     as seats, by the rule of every seats' closing: one seat with its answer on record is one seat's check, also where the closing names the lock's proof
#     id; votes that are names only are no answers, here as on any finding (in an earlier version that read "closed by rule": no answer rows on a rule's finding was
#     taken for the rule made again, and any named record for its report); a closing that names a program's task, with no margin and no answers, counts
#     nothing here
first('f_rule_one', by=FQ[:1], rows='names', proof='abc', verify_by=BY)
first('f_rule_two', rows='names', proof='abc', verify_by=BY)
first('f_rule_rows', proof='abc', verify_by=BY)
first('f_rule_one_rows', by=FQ[:1], proof='abc', verify_by=BY)
first('f_rule', by=['proof:energy'], rows=False, margin=None, verify_by=BY, tasks=False)       # (the program's task stays a program's in the run's records)
got = {k: v for k, v in kinds().items() if k.startswith('f_rule')}
assert got == dict(f_rule_one=NO, f_rule_two=NO, f_rule_rows=('closed_evidence', None), f_rule_one_rows=('one_seat_check', None), f_rule=NO), got
NOROWS = 'its closing names %s as having answered, and no answer of theirs is on record (`evidence.votes`): seats are counted from their answers, and a margin alone counts nothing'
for key, names in (('f_rule', 'proof:energy'), ('f_rule_one', FQ[0]), ('f_rule_two', ', '.join(FQ))):      # names with no answer rows are no answers, on a rule's finding as on any
    r = next(r for r in closing.classify(again) if r['id'].endswith(':' + key))
    assert r['record']['open_reason']['detail'] == NOROWS % names, r
# ... a first question's closing that was READ from the answer of the seats of closure_verify on the item (its evidence says so: `evidence.record` "verify";
#     nobody was started) is held against that record: the item carries `verify` of the version the closing names, cured, every vote named, the names distinct
#     and those the closing names, every vote's own outcome cured, the same file; rows beside it are those votes, none more, none fewer. Anything else: no closing
VR = dict(version='S1fixre1', before='S1fix', outcome='cured', question=Q, votes=[dict(name=n, outcome='cured', reason='seen') for n in OUT])
MARK = dict(by=OUT, record='verify')
first('v_names', rows='names', verify=VR, **MARK)                                   # names and the margin
first('v_rows', verify=VR, **MARK)                                                  # the votes restated as rows
first('v_pin', rows='names', pin='b' * 64, verify=dict(VR, pin='b' * 64), **MARK)   # both name the file
first('v_norecord', rows='names', **MARK)                                           # the item carries no such record
first('v_older', rows='names', verify=dict(VR, version='S1fix'), **MARK)            # the record is about another version
first('v_still', rows='names', verify=dict(VR, outcome='still there'), **MARK)      # the record does not say cured
first('v_one_still', rows='names', verify=dict(VR, votes=[VR['votes'][0], dict(VR['votes'][1], outcome='still there')]), **MARK)      # one vote's own outcome
first('v_novotes', rows='names', verify=dict(VR, votes=[]), **MARK)                 # cured, with no vote on record
first('v_noname', rows='names', verify=dict(VR, votes=[VR['votes'][0], dict(outcome='cured')]), **MARK)
first('v_others', rows='names', verify=VR, by=ASK, record='verify')                 # the closing names other seats than the record
first('v_fewer', rows='names', verify=VR, by=OUT[:1], record='verify')              # one of the record's two
first('v_more', rows='names', verify=VR, by=OUT + ASK[:1], record='verify')         # one more
first('v_twice', rows='names', verify=dict(VR, votes=[VR['votes'][0], VR['votes'][0]]), by=[OUT[0], OUT[0]], record='verify')
first('v_pin_other', rows='names', pin='b' * 64, verify=dict(VR, pin='c' * 64), **MARK)
first('v_pin_none', rows='names', pin='b' * 64, verify=VR, **MARK)                  # the closing names a file, the record none
first('v_row_other', verify=VR, answers=['cured', 'still there'], **MARK)           # a row that says other than its vote
first('v_unmarked', rows='names', by=OUT)                                           # the same names with no mark and no record: names and a margin are no answers
first('v_unmarked_rows', by=OUT)                                                    # ... and with their answers on record: seats the stage asked, as before
STILL_THERE = ('note_not_followed', 'still')           # the record the closing restates itself says that a seat found it there
want4 = dict({k: NO for k in ('v_norecord', 'v_older', 'v_novotes', 'v_noname', 'v_others', 'v_fewer', 'v_more', 'v_twice', 'v_pin_other', 'v_pin_none',
                              'v_row_other', 'v_unmarked')}, v_still=STILL_THERE, v_one_still=STILL_THERE, v_names=('closed_evidence', None), v_rows=('closed_evidence', None), v_pin=('closed_evidence', None), v_unmarked_rows=('closed_evidence', None))
got = {k: v for k, v in kinds().items() if k in want4}
assert got == want4, {k: v for k, v in got.items() if want4[k] != v}
rows = {r['id'].split(':')[-1]: r for r in closing.classify(again)}
words = {k: r['record']['open_reason']['detail'] for k, r in rows.items() if (r['record'] or {}).get('open_reason')}
SAYS = 'its closing restates the answer of the seats of closure_verify (`evidence.record`), and '
V2 = ', '.join(OUT)
assert words['v_norecord'] == SAYS + 'the item carries no answer of those seats about S1fixre1' \
    and words['v_older'] == SAYS + 'the item carries no answer of those seats about S1fixre1 (the one it carries is about S1fix)', words['v_older']
assert words['v_still'] == SAYS + 'the answer the item carries about S1fixre1 is not "cured" by every seat (%s: cured, %s: cured)' % tuple(OUT) \
    and words['v_one_still'] == SAYS + 'the answer the item carries about S1fixre1 is not "cured" by every seat (%s: cured, %s: still there)' % tuple(OUT) \
    and words['v_novotes'] == SAYS + 'the answer the item carries about S1fixre1 is not "cured" by every seat (no answer of a seat is on record)', words['v_one_still']
assert words['v_noname'] == SAYS + 'the answer the item carries about S1fixre1 has a vote with no name, or one seat twice (%s, no name)' % OUT[0] \
    and words['v_twice'] == SAYS + 'the answer the item carries about S1fixre1 has a vote with no name, or one seat twice (%s, %s)' % (OUT[0], OUT[0]), words['v_twice']
assert words['v_others'] == SAYS + 'the seats its closing names (%s) are not the seats of the answer the item carries about S1fixre1 (%s)' % (', '.join(ASK), V2) \
    and words['v_fewer'] == SAYS + 'the seats its closing names (%s) are not the seats of the answer the item carries about S1fixre1 (%s)' % (OUT[0], V2) \
    and words['v_more'].startswith(SAYS + 'the seats its closing names ('), words['v_others']
assert words['v_pin_other'] == SAYS + 'its closing is of the file bbbbbbbbbbbb, and the answer the item carries is about the file cccccccccccc' \
    and words['v_pin_none'] == SAYS + 'its closing is of the file bbbbbbbbbbbb, and the answer the item carries is about no named file', words['v_pin_other']
PAIRS = lambda answers: ', '.join('%s: %s' % x for x in sorted(zip(OUT, answers)))  # noqa: E731
OTHER_ROWS = 'the rows its evidence restates (%s) are not the votes of the answer the item carries (%s)' % (PAIRS(['cured', 'still there']), PAIRS(['cured', 'cured']))
assert words['v_row_other'] == SAYS + OTHER_ROWS, words['v_row_other']
# ... a round's cure under the credit "verify" is read from that record itself, and rows beside the closing are held the same way (names only: as before)
ROWS = lambda names, answers=None: [dict(session=n, answer=(answers or ['cured'] * len(names))[i]) for i, n in enumerate(names)]  # noqa: E731
credited('e_rows', credit='verify', answered=ROWS(OUT))
credited('e_rows_other', credit='verify', answered=ROWS(OUT, ['cured', 'still there']))
credited('e_rows_more', credit='verify', answered=ROWS(OUT + ASK[:1]))
credited('e_rows_fewer', credit='verify', answered=ROWS(OUT[:1]))
credited('e_rows_names', credit='verify', answered=ROWS(ASK))
credited('e_twice', credit='verify', by=[OUT[0], OUT[0]])
want5 = dict(e_rows=('closed_evidence', None), e_rows_other=NO, e_rows_more=NO, e_rows_fewer=NO, e_rows_names=NO, e_twice=NO)
got = {k: v for k, v in kinds().items() if k in want5}
assert got == want5, {k: v for k, v in got.items() if want5[k] != v}
rows = {r['id'].split(':')[-1]: r for r in closing.classify(again)}
words = {k: r['record']['open_reason']['detail'] for k, r in rows.items() if (r['record'] or {}).get('open_reason')}
assert words['e_rows_other'] == KEPT + '; ' + OTHER_ROWS, words['e_rows_other']
assert words['e_rows_fewer'].startswith(KEPT + '; the rows its evidence restates (') and words['e_rows_more'].startswith(KEPT + '; the rows its evidence restates (') \
    and words['e_rows_names'].startswith(KEPT + '; the rows its evidence restates ('), words['e_rows_fewer']
assert words['e_twice'] == KEPT + '; one seat is named twice among those who answered about S1fixre1 (%s, %s)' % (OUT[0], OUT[0]), words['e_twice']
# ... a closing WITHOUT the mark whose rows name sessions that the round's stage never started (the run has no task of those names) is no closing: the
#     names and the rows are that stage's word, and the run's own records of its tasks do not bear them out (block 2e below)
first('f_ghost', by=['never_started_a', 'never_started_b'], tasks=False)
r = next(r for r in closing.classify(again) if r['id'].endswith(':f_ghost'))
assert r['kind'] == 'note_not_followed' and r['record']['open_reason']['detail'] == 'its closing names never_started_a, never_started_b, and the run has no task of those names', r
print('a first question\'s closing that restates the answer of the seats of closure_verify is held against the item\'s record of them (the version, cured by every\n'
      '  named seat, the same seats, the same file, the same rows), and a round\'s cure credited to those seats has its rows held the same way; a closing\n'
      '  whose rows name sessions that are no tasks of the run is no closing', flush=True)
# ... the two forms of a rule's closing with every key the stage of a round writes (its successor's record: `margin: null` in the
#     closing and in `round_cure`, `votes: []` in the evidence, `about.read` = what the program read): a finding of one shot, and one of the data itself
def exact(run, key, shot, pins, proof=None):
    names = sorted(pins)
    of = dict(version=names, pins=dict(pins), pin=PRINT(pins), proof=None, frames=None) if shot is None else dict(version=names[0], pin=pins[names[0]], proof=proof, frames=None)
    fid = closure.add(run, 'proof', shot, key, 'the energy of the cup rises between frames 80 and 96', verify_by=BY)['id']
    seated(run, 're1_proof_energy', kind='cmd')
    c = dict(question='Does the energy of the cup stay within the limit?', asked_of=of, by=['re1_proof_energy'], author='sim_re1', answer='cured', margin=None, rule='proof', limits=LIM,
             raised=dict(record='proof_at/energy.json', limits=LIM, generation=1))
    ev = dict(record='reopen/r1/round.json', report='reopen/r1/proof/energy.json', rule='proof', lock=' '.join(names), replaced=None, data_version=2, data_pin='9' * 64, frames=None, view=None,
              votes=[], about=dict(version=of['version'], pins=dict(pins), pin=of['pin'], read=dict(
                  version=str(run / 'reopen' / 'r1' / 'version'), locks={'S%d' % (i + 1): str(run / 's' / ('lock_' + n) / 'work' / 'out') for i, n in enumerate(names)})))
    closure.settle(run, fid, 'repair', 'reopen', 'the proof made again on %s passes (round 1)' % ' '.join(names), closing=c, evidence=ev,
                   round_cure=dict({k: v for k, v in c.items() if k not in ('rule', 'limits', 'raised')}, evidence=ev), reopen=dict(RO, credit='rule'), reopen_credit=dict(how='rule'))
    return fid.split(':')[-1]


exact(again, 'x_shot', 'S1', {'S1fixre1': closing.file_of(again, 'S1', 'S1fixre1')[0][0]}, proof='abc')
exact(wide, 'x_data', None, PINS)
for run_, key in ((again, 'x_shot'), (wide, 'x_data')):
    r = next(r for r in closing.classify(run_) if r['id'].split(':')[-1] == key)
    assert r['kind'] == 'closed_rule' and r['record']['closing']['margin'] is None and r['record']['closing']['by'] == ['re1_proof_energy'] and r['record']['ground'].startswith(
        'the report of proof made again of %s (the file' % ('S1fixre1' if key == 'x_shot' else 'S1fixre1, S2are1')), r
    assert (r['record'].get('not_checked') == 'that the locks that go on are the locks the round made') is (key == 'x_data'), r
# ... and a cure credited to seats or to the seats of closure_verify whose closing names nobody closes nothing, whatever its margin says (0 of 0, as the stage writes it)
credited('m_seats_nobody', by=[])
credited('m_verify_nobody', credit='verify', by=[])
want3 = dict(f_rows=('closed_evidence', None), f_margin=NO, f_mine=NO, f_names=NO, f_null=NO, f_half=NO, f_word=NO, f_true=NO, f_short=NO, f_twice=NO, f_short_rows=NO, f_twice_rows=NO,
             f_against=NO, f_against_one=NO, f_against_none=('closed_evidence', None), f_against_split=NO,
             m_seats_nobody=NO, m_verify_nobody=NO)
got = {k: v for k, v in kinds().items() if k in want3}
assert got == want3, {k: v for k, v in got.items() if want3[k] != v}
rows = {r['id'].split(':')[-1]: r for r in closing.classify(again)}
words = {k: r['record']['open_reason']['detail'] for k, r in rows.items() if (r['record'] or {}).get('open_reason')}
assert all(words[k] == NOROWS % ', '.join(FQ) for k in ('f_margin', 'f_mine', 'f_names', 'f_null', 'f_half', 'f_word', 'f_short')) and words['f_true'] == NOROWS % FQ[0], words['f_margin']
assert words['f_twice'] == NOROWS % ('%s, %s' % (FQ[0], FQ[0])), words['f_twice']
assert words['f_short_rows'] == '1 of the 2 seats that were asked say cured', words['f_short_rows']
AGAINST = 'the %s on record %s cured, and the closing\'s own margin counts %d against: the record does not agree with itself'
assert words['f_against'] == AGAINST % ('2 answers', 'all say', 1) and words['f_against_one'] == AGAINST % ('1 answer', 'says', 2), (words['f_against'], words['f_against_one'])
assert words['f_against_split'] == '1 of the 2 seats that were asked say cured', words['f_against_split']
assert words['f_twice_rows'] == 'the answers on record (%s, %s) are not one for each seat its closing names (%s, %s)' % ((FQ[0],) * 4), words['f_twice_rows']
assert 'margin' not in rows['f_rows']['record']['closing'], rows['f_rows']
assert all(rows[k]['kind'] == 'closed_rule' and 'margin' in rows[k]['record']['closing'] and rows[k]['record']['closing']['margin'] is None for k in ('rule', 'g_round')), \
    'a rule\'s report closes with no margin: %s' % rows['rule']
assert words['m_seats_nobody'] == KEPT + '; its cure is credited to other seats, and its closing names none', words['m_seats_nobody']
assert words['m_verify_nobody'] == KEPT + '; the seats that were asked of S1fixre1, the version that goes on, did not see it cured (no answer of a seat is on record)', words['m_verify_nobody']
print('a finding the first question of a round\'s stage closed is read from the closing that stage wrote: two seats that saw it cured in the version that goes on, closed\n'
      '  on evidence; one, one seat\'s check; of another version, none. How many were asked and said cured is read from the answers on record, one row for each\n'
      '  seat: names alone and names with a margin (as the stage writes it, in this module\'s form, null, half written, words, true) count nothing, and a seat\n'
      '  named twice is one seat; a rule\'s report has no margin by form and closes on the report under the credit of a rule, never as seats without rows;\n'
      '  a closing of seats that names nobody closes nothing', flush=True)

# 2d. an item that a kept round left as it stood (`reopen.outcome` unchanged): the round's stage compared the bytes of every picture of its views
#     in both locks and wrote both digests of each. A cure seen on the version that round replaced holds for the version it made, held to that record
VIEWS = [dict(view='main', source='reel', frames=[80, 96], original='a' * 64, trial='a' * 64), dict(view='cut', source='strip', frames=[88, 88], box=[0, 0, 64, 64], original='d' * 64, trial='d' * 64)]
UN = dict(round=1, record='reopen/r1/round.json', decision='kept', outcome='unchanged', credit='none', replaced='S1fix', lock='S1fixre1', views=VIEWS,
          says='round 1 changed nothing of what it shows')
BY_ROUND = dict(by='reopen', compared='2 views of the item in S1fix and S1fixre1', record='reopen/r1/round.json')
BY_DOOR = dict(by='closure_verify', compared='the pictures of its question in S1fix and S1fixre1', record='closure/S1/verify_S1fixre1.json')
# (the record of the door of closure_verify for S1fixre1, written below, names no file of that lock at first: the tie says so)
NOFILE = ('that S1fixre1 was not made again under its name since its views were compared: the round\'s record names no file of it, and the record of the door of '
          'closure_verify names none either')
TIE = dict(version='S1fixre1', of='S1fix', round=1, record='reopen/r1/round.json', views=2, door=None, rests_on=[BY_ROUND], not_checked=NOFILE)


def owners(key, on='S1fix', **more):
    fid = closure.add(again, 'election', 'S1', key, 'the lamp floats above the table', frames=[80, 96], question='Does the lamp stand on the table?')['id']
    closure.settle(again, fid, 'repair', 'owner', 'confirmed on %s' % on, owner_checks=[dict(votes=[dict(name='ownercheck1_%s%s' % (key, x), answer=dict(outcome='cured')) for x in 'ab'])], **more)
    seated(again, *('ownercheck1_%s%s' % (key, x) for x in 'ab'))
    return fid


def noted(key, on='S1fix', **more):
    """A note that the seats of closure_verify saw cured in `on`; the two seats are judging seats of the run that ended (the run's own records of them)."""
    fid = closure.add(again, 'review', 'S1', key, 'the cup leaves the table too late', frames=[80, 96])['id']
    seated(again, *('verify_%s_%s0' % (on, x) for x in ('codex', 'claude')))
    closure.settle(again, fid, 'note', 'triage_S1', 'for the author', after='cured', after_version=on, **dict(dict(
        verify=dict(version=on, before='S1', outcome='cured', question=Q, votes=[dict(name='verify_%s_%s0' % (on, x), outcome='cured', reason='seen') for x in ('codex', 'claude')])), **more))
    return fid


first('u_first', on='S1fix', reopen=dict(UN, watch=True))
first('u_pin', on='S1fix', pin='e' * 64, reopen=dict(UN, watch=True))
owners('u_owner', reopen=UN)
owners('u_owner_plain')
first('u_two_back', on='S1', reopen=dict(UN, watch=True))
first('u_noviews', on='S1fix', reopen=dict(UN, views=[]))
first('u_digest', on='S1fix', reopen=dict(UN, views=[VIEWS[0], dict(VIEWS[1], trial=None)]))
first('u_differs', on='S1fix', reopen=dict(UN, views=[VIEWS[0], dict(VIEWS[1], trial='f' * 64)]))
first('u_nodigest', on='S1fix', reopen=dict(UN, views=[VIEWS[0], dict(VIEWS[1], original=None, trial=None)]))      # two digests that are both missing are not two that are equal
first('u_form', on='S1fix', reopen=dict(UN, views=[VIEWS[0], dict(VIEWS[1], original='same', trial='same')]))      # a word in the place of the digests, twice the same
first('u_upper', on='S1fix', reopen=dict(UN, views=[VIEWS[0], dict(VIEWS[1], original='D' * 64, trial='D' * 64)]))  # not the form hashlib writes
first('u_lock', on='S1fix', reopen=dict(UN, lock='S1fixre2'))
first('u_noreplaced', on='S1fix', reopen={k: v for k, v in UN.items() if k != 'replaced'})
first('u_stage', on='S1', reopen=dict(UN, replaced='S1'))
first('u_reverted', on='S1fix', reopen=dict(UN, decision='reverted'))
# ... a first question's closing that restates the answer of the seats of closure_verify about the version the round replaced: held against the item's record
#     of THAT version (the round's record then carries it), or of the round's lock where their door carried the answer to it (`verify.seen_on`); a record that
#     is about another version since (the seats were asked again) is no record of what the closing says
VB = dict(VR, version='S1fix', before='S1')
first('u_restated', on='S1fix', rows='names', by=OUT, record='verify', verify=VB, reopen=UN)
first('u_restated_carried', on='S1fix', rows='names', by=OUT, record='verify', verify=dict(VB, version='S1fixre1', before='S1fix', seen_on='S1fix'), reopen=UN)
first('u_restated_gone', on='S1fix', rows='names', by=OUT, record='verify', verify=VR, reopen=UN)
differ = first('u_differ', on='S1fix', reopen=UN)
stood = noted('u_mine_door', reopen=UN)
noted('u_mine_alone', reopen=UN)
noted('u_mine_plain')
noted('u_mine_older', on='S1', reopen=UN)                          # the seats of closure_verify saw it cured two versions back: the round's record ties S1fix to S1fixre1, no other
owners('u_owner_older', on='S1', reopen=UN)                        # the same for an owner's check
both = owners('u_owner_door', reopen=UN)                           # the door of closure_verify compared its pictures too, found them the same bytes and asked nobody
WAS = [dict(name='verify_S1fix_%s0' % x, outcome='cured', reason='seen') for x in ('codex', 'claude')]
LEFT_BEFORE = dict(state='left', by='sched', why='the data is fixed')
kept = noted('u_mine_carried', on='S1fixre1', reopen=UN, was=LEFT_BEFORE, verify=dict(version='S1fixre1', before='S1fix', seen_on='S1fix', pictures=['9' * 64], outcome='cured', question=Q, votes=WAS,
                                                                    why='the pictures the seats answered on (of S1fix) are the same in this version, byte for byte: their answer stands for it'))
closure.write(again / 's' / 'lock_S1fix' / 'work' / 'out' / 'check' / 'check.json', dict(blend_sha256='d' * 64))
closure.write(closing.verify_file(again, 'S1', 'S1fixre1'), dict(sid='S1', tag='S1fixre1', before='S1fix', stage='done', ids={'V1': differ}, differ={differ: closing.DIFFER % (1, 'the strips')},
                                                                  stood={stood: dict(of='S1fix', pictures=['9' * 64]), both: dict(of='S1fix', pictures=['9' * 64])}, same=[],
                                                                  carried={kept: dict(outcome='cured', votes=WAS, question=Q, seen_on='S1fix', pictures=['9' * 64])}, questions={}, shown={}, seats=[]))
want3 = dict(u_first=('closed_evidence', None), u_pin=NO, u_owner=('closed_evidence', None), u_owner_plain=NO, u_two_back=NO, u_noviews=NO, u_digest=NO, u_differs=NO, u_lock=NO,
             u_noreplaced=NO, u_stage=NO, u_reverted=NO, u_differ=NO, u_mine_door=NO, u_mine_alone=('closed_evidence', None), u_mine_plain=NO, u_owner_door=('closed_evidence', None), u_nodigest=NO,
             u_mine_carried=('closed_evidence', None), u_form=NO, u_upper=NO, u_mine_older=NO, u_owner_older=NO, u_restated=('closed_evidence', None),
             u_restated_carried=('closed_evidence', None), u_restated_gone=NO)
got = {k: v for k, v in kinds().items() if k in want3}
assert got == want3, {k: v for k, v in got.items() if want3[k] != v}
r = next(r for r in closing.classify(again) if r['id'].endswith(':u_restated_gone'))
assert r['record']['open_reason']['detail'] == SAYS + 'the item carries no answer of those seats about S1fix (the one it carries is about S1fixre1)', r
rows = {r['id'].split(':')[-1]: r for r in closing.classify(again)}
words = {k: r['record']['open_reason']['detail'] for k, r in rows.items() if (r['record'] or {}).get('open_reason')}
PLAIN = 'cured on S1fix; nobody asked its question of the version that goes on, S1fixre1'
LEFT = '; round 1 left it as it stood, which carries nothing here: '
for k in ('u_first', 'u_owner', 'u_mine_alone'):
    assert rows[k]['record']['same_views'] == TIE and rows[k]['record']['closing']['asked_of']['version'] == 'S1fix', rows[k]
# whose comparison of bytes the carry rests on, in each case: the round's stage alone where the door of closure_verify did not look at the item; the round's
# stage and the door where the door compared the pictures of the item's question itself, or carried its own seats' answer on the pictures it was given on
FILE = 'closure/S1/verify_S1fixre1.json'
assert rows['u_owner_door']['record']['same_views'] == dict(TIE, door='found the pictures it would show the same bytes and asked nobody (%s)' % FILE, rests_on=[BY_ROUND, BY_DOOR]), rows['u_owner_door']
c = rows['u_mine_carried']['record']
assert c['closing']['asked_of'] == dict(version='S1fixre1', seen_on='S1fix', same_pictures=['9' * 64]) and c['same_views'] == dict(
    TIE, door='carried the answer its seats gave of S1fix (%s)' % FILE,
    rests_on=[BY_ROUND, dict(by='closure_verify', compared='the pictures its seats answered on, of S1fix, with those of S1fixre1', record=FILE)]), c
assert 'same_views' not in rows['f_two']['record'] and words['u_owner_plain'] == 'confirmed on S1fix; nobody asked its question of the version that goes on, S1fixre1' and words['u_mine_plain'] == PLAIN
assert words['u_two_back'] == 'cured on S1; nobody asked its question of the version that goes on, S1fixre1', words['u_two_back']
assert words['u_pin'] == ('cured on S1fix (eeeeeeeeeeee); the version of that name that goes on is another file (dddddddddddd, by s/lock_S1fix/work/out/check/check.json): it was made '
                          'again under its name since, and nobody asked the question of that one'), words['u_pin']
assert words['u_noviews'] == PLAIN + LEFT + 'no digests of its views in the two versions are on record', words['u_noviews']
assert words['u_digest'] == words['u_differs'] == words['u_nodigest'] == PLAIN + LEFT + '1 of the 2 views on record lack a digest or have two that differ', words['u_digest']
assert words['u_form'] == words['u_upper'] == words['u_digest'], 'the form of a digest is held (64 hexadecimal characters, as hashlib writes them): %s' % words['u_form']
assert words['u_mine_older'] == 'cured on S1; nobody asked its question of the version that goes on, S1fixre1' and 'same_views' not in rows['u_mine_older']['record'], words['u_mine_older']
assert words['u_owner_older'] == 'confirmed on S1; nobody asked its question of the version that goes on, S1fixre1' and 'same_views' not in rows['u_owner_older']['record'], words['u_owner_older']
assert words['u_lock'] == PLAIN + LEFT + 'that round made S1fixre2, and the version that goes on is S1fixre1', words['u_lock']
assert words['u_noreplaced'] == PLAIN + LEFT + 'its record does not name the version the round replaced', words['u_noreplaced']
assert words['u_stage'] == ('cured on S1; nobody asked its question of the version that goes on, S1fixre1' + LEFT +
                            'its record names S1 as the version the round replaced, and the record of the stage names S1fix'), words['u_stage']
assert words['u_reverted'] == PLAIN, 'a round that was not kept left nothing as it stood: %s' % words['u_reverted']
assert words['u_differ'] == PLAIN + LEFT + ('the pictures of the question that was asked of S1fixre1 are not the same bytes in the two versions (closure/S1/verify_S1fixre1.json): '
                                            'the two comparisons disagree'), words['u_differ']
assert words['u_mine_door'] == PLAIN + ('; the seats of closure_verify answered it of S1fix, and their door did not carry that answer to S1fixre1 (found the pictures it would show '
                                        'the same bytes and asked nobody (closure/S1/verify_S1fixre1.json))'), words['u_mine_door']
d = closure.load(again)
assert closing.enforce(again, {'closure_standard': 'act'}, d) and {x['id'].split(':')[-1]: x['state'] for x in d['items'] if x['id'].split(':')[-1] in ('u_first', 'u_owner', 'u_mine_alone', 'u_differ')} == dict(
    u_first='note', u_owner='repair', u_mine_alone='note', u_differ='left'), 'with act, what a round left as it stood stays settled where its record carries the cure'
got = {x['id'].split(':')[-1]: x for x in d['items']}
assert got['u_mine_carried']['was'] == LEFT_BEFORE and 'no_closing' not in got['u_mine_carried'] and got['u_differ']['no_closing']['by'] == FQ and got['u_differ']['by'] == 'closure', \
    'what was left before a cure is not a closing that did not stand: %s' % got['u_mine_carried']
# the file of the round's lock. The round's mark names the lock and no file of it. The door of closure_verify writes the file its pictures are of into its record
# (pinned()); where the run's records state that very file for the lock, the tie is held to it; where they state another, the lock was made again under its name
# since and nothing is carried. What no record lets check is said in the tie
before_file = {r['id']: r for r in closing.classify(again)}
door = json.loads(closing.verify_file(again, 'S1', 'S1fixre1').read_text())
(HAS, CHECK), = closing.file_of(again, 'S1', 'S1fixre1')
closure.write(closing.verify_file(again, 'S1', 'S1fixre1'), dict(door, pin=HAS, pin_of=str(again / CHECK)))
rows = {r['id'].split(':')[-1]: r for r in closing.classify(again)}
assert rows['u_owner_door']['kind'] == 'closed_evidence' and 'not_checked' not in rows['u_owner_door']['record']['same_views'], 'the door compared the pictures of this very file: %s' % rows['u_owner_door']
assert rows['u_first']['kind'] == 'closed_evidence' and rows['u_first']['record']['same_views'] == dict(TIE, not_checked=(
    'that the round\'s stage compared the file of S1fixre1 that goes on (%s): its record names no file, and the door of closure_verify, which looked at that file afterwards, compared '
    'nothing of the item' % HAS[:12])), rows['u_first']
closure.write(closing.verify_file(again, 'S1', 'S1fixre1'), dict(door, pin='c' * 64, pin_of=str(again / CHECK)))      # the door looked at another file than the records state now
rows = {r['id'].split(':')[-1]: r for r in closing.classify(again)}
words = {k: r['record']['open_reason']['detail'] for k, r in rows.items() if (r['record'] or {}).get('open_reason')}
REMADE = LEFT + ('the door of closure_verify looked at S1fixre1 as the file cccccccccccc (closure/S1/verify_S1fixre1.json); the records state another file for the version of that name '
                 'now (%s, by %s): it was made again under its name since, and no comparison on record is of that one' % (HAS[:12], CHECK))
assert words['u_first'] == PLAIN + REMADE and words['u_owner'] == words['u_owner_door'] == 'confirmed on S1fix; nobody asked its question of the version that goes on, S1fixre1' + REMADE, words.get('u_first')
assert rows['u_mine_alone']['kind'] == 'note_not_followed' and all('same_views' not in (r['record'] or {}) for r in rows.values()), 'no carry by the name of a lock that is another file now'
# ... the door named the file it looked at, and no record of the run states the lock's file any more: there is nothing to hold the door's word against, and the tie says so
closure.write(closing.verify_file(again, 'S1', 'S1fixre1'), dict(door, pin=HAS, pin_of=str(again / CHECK)))
stated = json.loads((again / CHECK).read_text())
closure.write(again / CHECK, {k: v for k, v in stated.items() if k != 'blend_sha256'})
rows = {r['id'].split(':')[-1]: r for r in closing.classify(again)}
assert closing.file_of(again, 'S1', 'S1fixre1') == [] and all(rows[k]['kind'] == 'closed_evidence' and rows[k]['record']['same_views']['not_checked'] == (
    'that S1fixre1 was not made again under its name since its views were compared: no record of the run states its file now') for k in ('u_first', 'u_owner', 'u_owner_door')), rows['u_owner_door']
closure.write(again / CHECK, stated)
closure.write(closing.verify_file(again, 'S1', 'S1fixre1'), door)
assert {r['id']: r for r in closing.classify(again)} == before_file, 'the records are as they were'
print('an item a kept round left as it stood: a cure seen on the version that round replaced (the first question\'s, an owner\'s check, the seats of closure_verify where\n'
      '  their door did not look) holds for the version it made, and the record says on whose comparison it rests (the round\'s stage: the two versions, the views\n'
      '  compared; beside it the door of closure_verify where that compared the pictures of the question, or carried its seats\' answer); not a cure of a\n'
      '  version two back (the first question\'s, the verify seats\', an owner\'s), not with no digests, one missing, a word or another form in its place, two that differ, another lock, no replaced version, a stage record that names another, a round not kept,\n'
      '  a file that is another now; and never against the door\'s own evidence (its pictures differ, or it looked and did not carry its seats\' answer); not where the\n'
      '  door looked at the round\'s lock as one file and the records state another now; what no record lets check of the lock\'s file is said in the tie', flush=True)

# 2e. the sessions that a closing by the stage of a round names are tasks of the run, by the run's own records (named_tasks). The stand-ins above
#     leave those records for every seat they name (seated(): tasks/<name>.json and q/done/<name>.json). Here: names with no record, a session that
#     was started and never ended, one that ended with no answer (an exit code, lost, an error, the end of another question), a program's task counted
#     as a seat, a session with no form to answer by, a session that a stage record names among those that made a version, a path, a record of another
#     name, the names of the verify record the standard reads, and a run with no task record at all
seated(again, 'here_a', 'here_b')
seated(again, 'open_b', ended=False)
seated(again, 'fail_b', rc=1)
seated(again, 'lost_b', lost=True)
seated(again, 'err_b', is_error=True)
seated(again, 'prog_b', kind='cmd')
seated(again, 'prog_open', kind='cmd', ended=False)
seated(again, 'prog_fail', kind='cmd', rc=2)
seated(again, 'prog_otherq', kind='cmd', question='q:another')
seated(again, 'otherq_b', question='q:another')         # the record of its end is of another question than the task's
seated(again, 'worker_b', form=())                      # a session that works: no form to answer by
seated(again, 'halfform_b', form=('schema',))
seated(again, 'noschema_b', form=('answer',))
seated(again, 'rcfalse_b', rc=False)                  # false is not the number 0
seated(again, 'rcword_b', rc='0')
seated(again, 'maker_b')                                # a session with a form that a stage record names among those that made a version
stage_rec(again / 'stage' / '5-fix.json', dict(json.loads((again / 'stage' / '5-fix.json').read_text()), sessions=dict(maker_b=dict(name='maker_b', kind='codex', rc=0))))
seated(again, 'seat_as_prog')                           # a judging seat's session named as the program's: under the credit of a rule only a program's task stands
closure.write(again / 'tasks' / 'alias_b.json', dict(name='here_b', dir=str(again / 's' / 'here_b'), kind='claude', question='q:here_b'))
closure.write(again / 'q' / 'done' / 'alias_b.json', dict(name='here_b', rc=0, kind='claude', question='q:here_b', generation='g1'))
closure.write(again / 'tasks' / 'nokind_b.json', dict(name='nokind_b', dir=str(again / 's' / 'nokind_b'), question='q:nokind_b'))
closure.write(again / 'q' / 'done' / 'nokind_b.json', dict(name='nokind_b', rc=0, question='q:nokind_b', generation='g1'))
closure.write(again / 'tasks' / 'evil.json', dict(name='../tasks/evil', dir=str(again / 's' / 'evil'), kind='claude', question='q:evil'))       # a record that names a path as itself
GHOST = ['never_asked_a', 'never_asked_b']
GHOST_VOTES = dict(VR, votes=[dict(name=n, outcome='cured', reason='seen') for n in GHOST])
HERE = ['here_a', 'here_b']
first('g_both', by=HERE, tasks=False)
first('g_margin', by=HERE, rows=None, tasks=False)                              # names and a margin, no rows: no closing, whatever the run holds of the sessions
first('g_one_ghost', by=['here_a', GHOST[1]], tasks=False)
first('g_lone_ghost', by=GHOST[:1], tasks=False)
first('g_open', by=['here_a', 'open_b'], tasks=False)
first('g_fail', by=['here_a', 'fail_b'], tasks=False)
first('g_lost', by=['here_a', 'lost_b'], tasks=False)
first('g_error', by=['here_a', 'err_b'], tasks=False)
first('g_program', by=['here_a', 'prog_b'], tasks=False)
first('g_nokind', by=['here_a', 'nokind_b'], tasks=False)
first('g_path', by=['here_a', 'reopen/seen/check0.json'], tasks=False)
first('g_up', by=['here_a', '../tasks/here_b'], tasks=False)
first('g_alias', by=['here_a', 'alias_b'], tasks=False)
first('g_evil', by=['here_a', '../tasks/evil'], tasks=False)
first('g_question', by=['here_a', 'otherq_b'], tasks=False)
first('g_noform', by=['here_a', 'worker_b'], tasks=False)
first('g_noanswer', by=['here_a', 'halfform_b'], tasks=False)
first('g_noschema', by=['here_a', 'noschema_b'], tasks=False)
first('g_rc_false', by=['here_a', 'rcfalse_b'], tasks=False)
first('g_rc_word', by=['here_a', 'rcword_b'], tasks=False)
first('g_maker', by=['here_a', 'maker_b'], tasks=False)
first('g_maker_author', by=['here_a', 'maker_b'], tasks=False, author='someone_else')
first('g_record', by=HERE, tasks=False, verify=GHOST_VOTES)
first('g_mark', by=GHOST, tasks=False, rows='names', record='verify', verify=GHOST_VOTES)
credited('g_seats', by=HERE, tasks=False)
credited('g_seats_ghost', by=GHOST, tasks=False)
credited('g_seats_lone', by=GHOST[:1], tasks=False)
credited('g_seats_open', by=['here_a', 'open_b'], tasks=False)
credited('g_verify_ghost', credit='verify', by=GHOST, tasks=False)
credited('g_verify_names', credit='verify', answered=list(GHOST))      # the seats of closure_verify are tasks of the run; the names its evidence lists as votes are not
ruled('g_rule', by='prog_b', tasks=False)
ruled('g_rule_open', by='prog_open', tasks=False)
ruled('g_rule_fail', by='prog_fail', tasks=False)
ruled('g_rule_question', by='prog_otherq', tasks=False)
ruled('g_rule_kind', by='seat_as_prog', tasks=False)
ruled('g_rule_maker', by='maker_b', tasks=False)
ruled('g_rule_worker', by='worker_b', tasks=False)
ruled('g_rule_nokind', by='nokind_b', tasks=False)
ruled('g_rule_ghost', by='proof:never', tasks=False)
NAMES = 'its closing names %s, and the run has no task of %s'
NEVER = ('its closing names %s among the seats that answered, and the run has no record that that session ended with an answer (`q/done/`: %s): a seat that never ended '
         'cannot have said cured')
PROG = 'its closing names %s among the seats that answered, and the run\'s records say of that task: %s: a seat is a session that judges by a form and made no version'
ENDED = 'its closing names %s as the task of the program, and the run has no record that that task ended with a report (`q/done/`: %s): a program that never ended made no report'
NOPROG = 'its closing names %s as the task of the program, and the run\'s records say of that task: %s: only the report of a program stands behind a rule'
want5 = dict(
    g_both=None, g_seats=None, g_rule=None, g_margin=NOROWS % ', '.join(HERE),
    g_rule_kind=NOPROG % ('seat_as_prog', 'a session (kind `claude`)'), g_rule_maker=NOPROG % ('maker_b', 'a session that made a version (stage/5-fix.json, `sessions`)'),
    g_rule_worker=NOPROG % ('worker_b', 'a session (kind `claude`)'), g_rule_nokind=NOPROG % ('nokind_b', 'no kind of task is on record'),
    g_rule_open=ENDED % ('prog_open', 'no record'), g_rule_fail=ENDED % ('prog_fail', 'rc 2'), g_rule_question=ENDED % ('prog_otherq', 'the end of another question than the task\'s'),
    g_question=NEVER % ('otherq_b', 'the end of another question than the task\'s'), g_noform=PROG % ('worker_b', 'a session with no form to answer by (no `schema`, no `answer`)'),
    g_noanswer=PROG % ('halfform_b', 'a session with no form to answer by (no `answer`)'), g_noschema=PROG % ('noschema_b', 'a session with no form to answer by (no `schema`)'),
    g_rc_false=NEVER % ('rcfalse_b', 'rc false'), g_rc_word=NEVER % ('rcword_b', 'rc "0"'),
    g_maker=PROG % ('maker_b', 'a session that made a version (stage/5-fix.json, `sessions`)'), g_maker_author=PROG % ('maker_b', 'a session that made a version (stage/5-fix.json, `sessions`)'),
    g_one_ghost=NAMES % (GHOST[1], 'that name'), g_lone_ghost=NAMES % (GHOST[0], 'that name'),
    g_open=NEVER % ('open_b', 'no record'), g_fail=NEVER % ('fail_b', 'rc 1'), g_lost=NEVER % ('lost_b', 'lost'),
    g_error=NEVER % ('err_b', 'an error'), g_program=PROG % ('prog_b', 'a program\'s task'), g_nokind=PROG % ('nokind_b', 'no kind of session is on record'),
    g_path=NAMES % ('reopen/seen/check0.json', 'that name'), g_up=NAMES % ('../tasks/here_b', 'that name'), g_alias=NAMES % ('alias_b', 'that name'),
    g_evil=NAMES % ('../tasks/evil', 'that name'), g_verify_names=NAMES % (', '.join(GHOST), 'those names'),
    # g_record: the stage's two seats are tasks of the run and saw it cured on what goes on: the closing that stands is the stage's. The record of the
    # seats of closure_verify beside it names seats the run has no task of: it is not followed, and it does not take the item away (it did before)
    g_record=None,
    # (the record of g_mark is read from the item's `verify`, as its mark says: the seats of that record are held first, then the names of the closing)
    g_mark='the answer of the seats of closure_verify that the item carries names %s, and the run has no task of those names' % ', '.join(GHOST), g_seats_ghost=NAMES % (', '.join(GHOST), 'those names'), g_seats_lone=NAMES % (GHOST[0], 'that name'),
    g_seats_open=NEVER % ('open_b', 'no record'), g_verify_ghost=NAMES % (', '.join(GHOST), 'those names'), g_rule_ghost=NAMES % ('proof:never', 'that name'))
rows = {r['id'].split(':')[-1]: r for r in closing.classify(again)}
got = {k: ((rows[k]['record'] or {}).get('open_reason') or {}).get('detail') for k in want5}
assert got == want5, {k: v for k, v in got.items() if want5[k] != v}
assert [rows[k]['kind'] for k in ('g_both', 'g_seats', 'g_rule')] == ['closed_evidence'] * 2 + ['closed_rule'], [rows[k]['kind'] for k in ('g_both', 'g_seats', 'g_rule')]
ps = rows['g_record']['record']['picture_seats']
assert rows['g_record']['kind'] == 'closed_evidence' and rows['g_record']['record']['closing']['by'] == HERE and ps['outcome'] == 'not followed' and ps['seats'] == GHOST \
    and ps['why'] == 'the answer of the seats of closure_verify that the item carries names %s, and the run has no task of those names' % ', '.join(GHOST), rows['g_record']
# what the run's records of the sessions do not let this reading check is said in the record of every closing that counts seats, and in no other
assert rows['g_both']['record']['not_checked'] == rows['g_seats']['record']['not_checked'] == rows['f_two']['record']['not_checked'] == rows['r_verify']['record']['not_checked'] \
    == closing.NOT_READ and 'not_checked' not in rows['g_rule']['record'] and 'answer in each session\'s folder' in closing.NOT_READ, rows['g_both']
assert all(rows[k]['kind'] == 'note_not_followed' and rows[k]['record']['open_reason']['class'] == 'unverified' for k in want5 if want5[k]), 'each is open with its reason'
# a planted change, seen by the rows above: what kind of task the one name is, is not read (a repair under the credit of a rule)
was = planted(no_program=lambda t, made=None: None)
got = {r['id']: r['kind'] for r in closing.classify(again)}
assert [got['proof:S1:' + k] for k in ('g_rule_kind', 'g_rule_maker', 'g_rule_worker', 'g_rule_nokind', 'g_seats')] == ['closed_rule'] * 5, \
    'the plant is seen: a seat\'s session, a session that made a version and a task with no kind stood behind a rule\'s repair'
planted(**was)
# ... a run with no task record at all: that is not "all named". The same closing closes once the run's records of its seats are there
bare = scene_of('notasks', dict(S1='S1fixre1'))
fid = closure.add(bare, 'review', 'S1', 'g_bare', 'the cup leaves the table too late', frames=[80, 96])['id']
closure.settle(bare, fid, 'note', 'reopen', 'seen cured on S1fixre1', after='cured', after_version='S1fixre1', evidence=dict(record='reopen/seen/check0', votes=said(FQ)),
               closing=dict(question='Is the finding still there in the trial view?', asked_of=dict(version='S1fixre1', frames=[80, 96]), by=list(FQ), answer='cured',
                            margin={'asked': 2, 'for': 2, 'against': 0, 'flip': 1}))
one = lambda: (lambda r: (r['kind'], ((r['record'] or {}).get('open_reason') or {}).get('detail')))(closing.classify(bare)[0])  # noqa: E731
NOTHING = ('note_not_followed', 'its closing names %s, and the run has no task record at all (`tasks/`): nothing on record shows that a session was started' % ', '.join(FQ))
assert not (bare / 'tasks').exists() and one() == NOTHING, one()
(bare / 'tasks').mkdir()
assert one() == NOTHING, 'an empty folder is no record either: %s' % (one(),)
seated(bare, 'someone_else')
assert one() == ('note_not_followed', NAMES % (', '.join(FQ), 'those names')), one()
seated(bare, *FQ, ended=False)
assert one() == ('note_not_followed', 'its closing names %s among the seats that answered, and the run has no record that those sessions ended with an answer (`q/done/`: no record, no record): '
                 'a seat that never ended cannot have said cured' % ', '.join(FQ)), one()
seated(bare, *FQ)
assert one() == ('closed_evidence', None), one()
print('a closing by the stage of a round stands only where the sessions it names are tasks of the run, by the run\'s own records: started (tasks/), and where they\n'
      '  are counted as seats: a session that judges by a form (not a program\'s task, not a session with no form, not one a stage record names among those\n'
      '  that made a version) and that ended with an answer to its own question (q/done/: rc 0, not lost, no error, the task\'s question); seats are counted from\n'
      '  their answer rows, never from a margin; a run with no task record at all is not "all named"; under the credit of a rule the one name is a program\'s\n'
      '  task of the run that ended (not a seat\'s session, not a session that made a version, not a task with no kind on record); what is not checked of the\n'
      '  sessions is said in the record', flush=True)

# 2f. two answers about one version, and a closing that names seats of the answer of closure_verify without saying that it restates it.
#     (1) The mark `evidence.record: "verify"` is the writer's. A closing by the stage of a round that NAMES a seat of the item's `verify` puts that
#         record forward again, with the mark, with another word in its place, or with none: it is held against the record like a marked one (at the
#         head before, the same closing with the mark left out, and rows that say cured beside it, closed while the record said still there).
#     (2) A closing by OTHER seats (the first question; a round's cure credited to seats; the rule made again) of a version is no closing while the
#         seats of closure_verify that were asked of that version, or of the version that goes on, found it still there or worse, by the outcome or
#         by any one vote: the finding stands by a seat's word. Seats who could not tell hold nothing back, and an answer about the version before
#         says nothing of this one.
STILL = dict(VR, outcome='still there', votes=[dict(v, outcome='still there') for v in VR['votes']])
ONE_STILL = dict(VR, outcome='still there', votes=[VR['votes'][0], dict(VR['votes'][1], outcome='still there')])
WORSE = dict(VR, outcome='worse', votes=[dict(v, outcome='worse') for v in VR['votes']])
VOTE_ONLY = dict(VR, votes=[VR['votes'][0], dict(VR['votes'][1], outcome='still there')])       # the outcome says cured, one vote does not
CANNOT = dict(VR, outcome='unverified', why='the pictures do not show it', votes=[dict(v, outcome='unverified') for v in VR['votes']])
OLDER = dict(STILL, version='S1fix')                                             # about the version before
CARRIED = dict(STILL, seen_on='S1fix')                                           # said of the version before and carried to this one on the same pictures
first('z_marked_still', rows='names', verify=STILL, **MARK)                      # the mark is there: held since the mark was read
first('z_unmarked_still', rows='names', by=OUT, verify=STILL)                    # the same closing, the mark left out
first('z_unmarked_still_rows', by=OUT, verify=STILL)                             # ... and rows that say cured beside it
first('z_other_record', rows='names', by=OUT, verify=STILL, record='verify_S1fixre1')      # the evidence names the record by another word
first('z_other_record_rows', by=OUT, verify=STILL, record='verify_S1fixre1')
first('z_unmarked_cured', rows='names', by=OUT, verify=VR)                       # the record says cured: read from the record, as a marked one
first('z_unmarked_cured_rows', by=OUT, verify=VR)
first('z_unmarked_fewer', by=OUT[:1], verify=VR)                                 # one of the record's two, with its row: not what the record says
first('z_mixed', by=[OUT[0], ASK[0]], verify=VR)                                 # one seat of the record and one other
first('z_mixed_still', by=[OUT[0], ASK[0]], verify=STILL)
first('z_ask_still', rows='names', by=ASK, verify=STILL)                         # other seats than the record's; the record says still there
first('z_ask_still_rows', by=ASK, verify=STILL)
first('z_ask_one_still', by=ASK, verify=ONE_STILL)                               # one of the two seats found it there
first('z_ask_worse', by=ASK, verify=WORSE)
first('z_ask_vote_only', by=ASK, verify=VOTE_ONLY)
first('z_ask_carried', by=ASK, verify=CARRIED)
first('z_ask_seen_on', by=ASK, verify=dict(STILL, version='S1fixre2', seen_on='S1fixre1'))       # said on the pictures of this version, and carried to one that does not go on
first('z_ask_cannot', by=ASK, verify=CANNOT)                                     # seats who could not tell hold nothing back
first('z_ask_cured', by=ASK, verify=VR)                                          # both say cured
first('z_ask_cured_pin', by=ASK, pin='c' * 64, verify=dict(VR, pin='b' * 64))    # both say cured; the stage's closing is of another file than the one that goes on
first('z_ask_older', by=ASK, verify=OLDER)                                       # the record is about the version before
first('z_ask_none', by=ASK)                                                      # no record of those seats
first('z_stood_none', on='S1fix', by=ASK, reopen=dict(UN, watch=True))           # seen cured on the version a kept round replaced and left as it stood: carried
first('z_stood_still', on='S1fix', by=ASK, reopen=dict(UN, watch=True), verify=STILL)      # ... and the seats that were asked of the version that goes on found it there
first('z_stood_before', on='S1fix', by=ASK, reopen=dict(UN, watch=True), verify=OLDER)     # ... or those that were asked of the version it was seen on
credited('z_seats_still', verify=STILL)                                          # a round's cure credited to other seats
credited('z_seats_one_still', verify=ONE_STILL)
credited('z_seats_cannot', verify=CANNOT)
credited('z_seats_older', verify=OLDER)
credited('z_seats_named_still', by=OUT, verify=STILL)                            # "other seats" that are the record's own, and the record says still there
credited('z_seats_named_cured', by=OUT, verify=dict(VR, pin='b' * 64))           # ... and where the record says what the closing says, of the same file
credited('z_seats_named_pin', by=OUT, verify=VR)                                 # ... cured, and the closing names a file where the record names none
ruled('z_rule_still', verify=STILL)                                              # a round's cure credited to the rule made again
ruled('z_rule_cannot', verify=CANNOT)
ruled('z_rule_older', verify=OLDER)
UNMARKED = 'its closing names %s, of the answer of the seats of closure_verify that the item carries: it restates that answer, and '
NOT_CURED = 'the answer the item carries about S1fixre1 is not "cured" by every seat (%s)'
BOTH_STILL = ', '.join('%s: still there' % n for n in OUT)
TWO = 'two answers about one version: the seats of closure_verify that were asked of S1fixre1 found it %s (%s); the finding stands by a seat\'s word'
TWO_ON = TWO.replace('asked of S1fixre1 found', 'asked of %s, on the pictures of %s, found')
NOT_SEATS = 'the seats its closing names (%s) are not the seats of the answer the item carries about S1fixre1 (%s)'
want6 = dict(
    z_marked_still=('still', SAYS + NOT_CURED % BOTH_STILL),
    z_unmarked_still=('still', UNMARKED % V2 + NOT_CURED % BOTH_STILL), z_unmarked_still_rows=('still', UNMARKED % V2 + NOT_CURED % BOTH_STILL),
    z_other_record=('still', UNMARKED % V2 + NOT_CURED % BOTH_STILL), z_other_record_rows=('still', UNMARKED % V2 + NOT_CURED % BOTH_STILL),
    z_unmarked_cured=None, z_unmarked_cured_rows=None,
    z_unmarked_fewer=('unverified', UNMARKED % OUT[0] + NOT_SEATS % (OUT[0], V2)),
    z_mixed=('unverified', UNMARKED % OUT[0] + NOT_SEATS % ('%s, %s' % (OUT[0], ASK[0]), V2)), z_mixed_still=('still', UNMARKED % OUT[0] + NOT_CURED % BOTH_STILL),
    z_ask_still=('still', TWO % ('still there', BOTH_STILL)), z_ask_still_rows=('still', TWO % ('still there', BOTH_STILL)),
    z_ask_one_still=('still', TWO % ('still there', '%s: still there' % OUT[1])), z_ask_worse=('still', TWO % ('worse', ', '.join('%s: worse' % n for n in OUT))),
    z_ask_vote_only=('still', TWO % ('still there', '%s: still there' % OUT[1])), z_ask_carried=('still', TWO_ON % ('S1fixre1', 'S1fix', 'still there', BOTH_STILL)),
    z_ask_seen_on=('still', TWO_ON % ('S1fixre2', 'S1fixre1', 'still there', BOTH_STILL)),
    z_ask_cannot=None, z_ask_cured=None, z_ask_cured_pin=None, z_ask_older=None, z_ask_none=None, z_stood_none=None,
    z_stood_still=('still', TWO % ('still there', BOTH_STILL)), z_stood_before=('still', TWO.replace('S1fixre1', 'S1fix') % ('still there', BOTH_STILL)),
    z_seats_still=('still', KEPT + '; ' + TWO % ('still there', BOTH_STILL)), z_seats_one_still=('still', KEPT + '; ' + TWO % ('still there', '%s: still there' % OUT[1])),
    z_seats_cannot=None, z_seats_older=None,
    z_seats_named_still=('still', KEPT + '; ' + UNMARKED % V2 + NOT_CURED % BOTH_STILL), z_seats_named_cured=None,
    z_seats_named_pin=('unverified', KEPT + '; ' + UNMARKED % V2 + 'its closing is of the file bbbbbbbbbbbb, and the answer the item carries is about no named file'),
    z_rule_still=('still', 'the report of the rule made again says cured of S1fixre1; ' + TWO % ('still there', BOTH_STILL)), z_rule_cannot=None, z_rule_older=None)
rows = {r['id'].split(':')[-1]: r for r in closing.classify(again)}
got = {k: (lambda o: (o['class'], o['detail']) if o else None)((rows[k]['record'] or {}).get('open_reason')) for k in want6}
assert got == want6, {k: v for k, v in got.items() if want6[k] != v}
assert all(rows[k]['kind'] == 'note_not_followed' for k in want6 if want6[k]), 'each is open with its reason'
got = {k: rows[k]['kind'] for k in want6 if not want6[k]}
assert got == dict(z_unmarked_cured='closed_evidence', z_unmarked_cured_rows='closed_evidence', z_ask_cannot='closed_evidence', z_ask_cured='closed_evidence', z_ask_cured_pin='closed_evidence', z_ask_older='closed_evidence',
                   z_ask_none='closed_evidence', z_stood_none='closed_evidence', z_seats_cannot='closed_evidence', z_seats_older='closed_evidence', z_seats_named_cured='closed_evidence', z_rule_cannot='closed_rule',
                   z_rule_older='closed_rule'), got
# ... a closing that restates the record: the record of the seats of closure_verify is the one that is read (as for every note they saw cured), and
#     nothing stands beside it. Where the stage asked seats of its own, two of them, and both groups say cured: the closing that stands is the stage's,
#     as it wrote it, and the answer of the seats of closure_verify is beside it (before: that answer was the record, and the stage's closing was not
#     read). Where they could not tell, the closing is the other seats' and its record says both
assert rows['z_unmarked_cured']['record']['closing']['by'] == OUT and 'picture_seats' not in rows['z_unmarked_cured']['record'] and 'picture_seats' not in rows['z_unmarked_cured_rows']['record'], \
    rows['z_unmarked_cured']
assert rows['z_ask_cured']['record']['closing']['by'] == rows['z_ask_none']['record']['closing']['by'] == ASK and rows['z_ask_cured']['record']['closing'] == rows['z_ask_none']['record']['closing'], \
    rows['z_ask_cured']
ps = rows['z_ask_cured']['record'].get('picture_seats')
assert ps == dict(version='S1fixre1', outcome='cured', seats=OUT, asked_of=dict(version='S1fixre1'), says='seen cured on S1fixre1 by the seats the stage of a round asked (%s); the picture seats '
                  'that were asked of S1fixre1 saw it cured too (%s)' % (', '.join(ASK), ', '.join(OUT))) and rows['z_ask_cured']['record']['not_checked'] == closing.NOT_READ, ps
# ... and where the stage's closing names another file than the one that goes on, it does not stand in front: the record of the seats that were asked of
#     the file that goes on is read, as before, and nothing is beside it
r = rows['z_ask_cured_pin']['record']
assert r['closing']['by'] == OUT and r['closing']['asked_of']['pin'] == 'b' * 64 and 'picture_seats' not in r, r
ps = rows['z_ask_cannot']['record']['picture_seats']
assert rows['z_ask_cannot']['record']['closing']['by'] == ASK and ps['outcome'] == 'could not tell' and ps['seats'] == OUT and ps['version'] == 'S1fixre1' and ps['why'] == 'the pictures do not show it' \
    and 'picture_seats' not in rows['z_ask_none']['record'] and 'picture_seats' not in rows['z_ask_older']['record'], rows['z_ask_cannot']
print('two answers about one version: a closing by the stage of a round that names a seat of the answer of closure_verify on the item is held against that answer,\n'
      '  with the mark, with another word in its place or with none (the reason is `still` where that answer says a seat found it there); a cure that other\n'
      '  seats, or the rule made again, state of a version is no closing while the seats of closure_verify that were asked of it, or of the version that\n'
      '  goes on, found it still there or worse, by the outcome or by one vote; seats who could not tell hold nothing back (the record says both), and an\n'
      '  answer about the version before says nothing of this one', flush=True)

# ---------------------------------------------------------------- who settled it is a seat of the run, by the run's own records
# A settlement names who made it: the triage seat, the seat of the quality check, the seats of the owner's check. A name in the ledger is no evidence that
# anybody looked. The standard reads the run's own records of each name (named_tasks: a judging seat that was started and that ended with its question);
# for the triage seat also the record of a question of that seat that held the finding; and it counts the owner's check from its votes: at least one,
# every one cured, one vote for each seat. A seat that found it there keeps the finding. Each row both ways.
who = tmp / 'who'
who.mkdir()
stage_rec(who / 'stage' / '5-fix.json', dict(shots=dict(S1=dict(version='S1fix', dir=str(who / 'lock_S1fix' / 'work' / 'out'))), sessions=dict(fix_S1='the fix session', oc_made_b='a session that judged its own work')))
seated(who, 'fix_S1', form=())      # (the run has a journal; and one session of it made a version)
row_of = lambda fid, run=who: next(r for r in closing.classify(run) if r['id'] == fid)  # noqa: E731
QO = 'Does the lamp stand on the table?'


def owner_check(key, *votes):
    """An owner's repair confirmed on the version that goes on by these votes of its last check: (seat's name, outcome)."""
    fid = closure.add(who, 'election', 'S1', key, 'the lamp floats above the table', frames=[80, 96], question=QO, version='S1fix')['id']
    closure.settle(who, fid, 'repair', 'owner', 'confirmed on S1fix', owner_checks=[dict(votes=[dict(name=n, answer=dict(outcome=o)) for n, o in votes])])
    return fid


def not_followed(fid, cls, detail):
    r = row_of(fid)
    assert r['kind'] == 'note_not_followed' and r['record']['open_reason'] == {'class': cls, 'detail': detail}, r
    assert r['record']['was']['question'] == QO and r['record']['was']['asked_of']['version'] == 'S1fix', r
    return r


seated(who, 'oc_two_a', 'oc_two_b', 'oc_one_a', 'oc_half_a', 'oc_still_a', 'oc_still_b', 'oc_cannot_a', 'oc_cannot_b', 'oc_twice_a', 'oc_open_a', 'oc_made_a', 'oc_made_b')
seated(who, 'oc_open_b', ended=False)                # started, and no record that it ended
seated(who, 'oc_lost_a', 'oc_lost_b', lost=True)      # a record of an end is also written for a task nobody ran
seated(who, 'oc_prog_a')
seated(who, 'oc_prog_b', kind='cmd')                 # a program's task
o = {k: owner_check(k, *v) for k, v in dict(
    two=[('oc_two_a', 'cured'), ('oc_two_b', 'cured')], one=[('oc_one_a', 'cured')], none=[],
    ghosts=[('oc_ghost_a', 'cured'), ('oc_ghost_b', 'cured')], half=[('oc_half_a', 'cured'), ('oc_half_b', 'cured')],
    still=[('oc_still_a', 'cured'), ('oc_still_b', 'still there')], cannot=[('oc_cannot_a', 'cured'), ('oc_cannot_b', 'cannot tell')],
    twice=[('oc_twice_a', 'cured'), ('oc_twice_a', 'cured')], noname=[('oc_two_a', 'cured'), (None, 'cured')],
    open=[('oc_open_a', 'cured'), ('oc_open_b', 'cured')], lost=[('oc_lost_a', 'cured'), ('oc_lost_b', 'cured')],
    prog=[('oc_prog_a', 'cured'), ('oc_prog_b', 'cured')], made=[('oc_made_a', 'cured'), ('oc_made_b', 'cured')], noform=[('oc_made_a', 'cured'), ('fix_S1', 'cured')], path=[('oc_two_a', 'cured'), ('../tasks/oc_two_b', 'cured')]).items()}
r = row_of(o['two'])
assert r['kind'] == 'closed_evidence' and r['record']['closing']['by'] == ['oc_two_a', 'oc_two_b'] and r['record']['closing']['margin'] == dict(asked=2, cured=2, flip=1), r
assert row_of(o['one'])['kind'] == 'one_seat_check', 'one seat that is on record: a check decided by one answer'
not_followed(o['none'], 'unverified', 'an owner\'s repair that no seat confirmed: no vote is on record')
not_followed(o['ghosts'], 'unverified', 'its owner\'s check names oc_ghost_a, oc_ghost_b, and the run has no task of those names')
not_followed(o['half'], 'unverified', 'its owner\'s check names oc_half_b, and the run has no task of that name')
not_followed(o['still'], 'still', '1 of the 2 seats that were asked say cured; oc_still_b says still there: the finding stands by a seat\'s word')
not_followed(o['cannot'], 'unverified', '1 of the 2 seats that were asked say cured')
not_followed(o['twice'], 'unverified', 'the votes of its owner\'s check are not one for each seat (oc_twice_a, oc_twice_a): one seat is one answer')
not_followed(o['noname'], 'unverified', 'the votes of its owner\'s check are not one for each seat (oc_two_a, a vote with no name): one seat is one answer')
not_followed(o['open'], 'unverified', 'its owner\'s check names oc_open_b among the seats that answered, and the run has no record that that session ended with an answer '
             '(`q/done/`: no record): a seat that never ended cannot have said cured')
not_followed(o['lost'], 'unverified', 'its owner\'s check names oc_lost_a, oc_lost_b among the seats that answered, and the run has no record that those sessions ended with an answer '
             '(`q/done/`: lost, lost): a seat that never ended cannot have said cured')
not_followed(o['prog'], 'unverified', 'its owner\'s check names oc_prog_b among the seats that answered, and the run\'s records say of that task: a program\'s task: '
             'a seat is a session that judges by a form and made no version')
not_followed(o['made'], 'unverified', 'its owner\'s check names oc_made_b among the seats that answered, and the run\'s records say of that task: a session that made a version '
             '(stage/5-fix.json, `sessions`): a seat is a session that judges by a form and made no version')
not_followed(o['noform'], 'unverified', 'its owner\'s check names fix_S1 among the seats that answered, and the run\'s records say of that task: a session with no form to answer by '
             '(no `schema`, no `answer`): a seat is a session that judges by a form and made no version')
not_followed(o['path'], 'unverified', 'its owner\'s check names ../tasks/oc_two_b, and the run has no task of that name')
# a run with no journal at all shows nothing of the kind, and that is not "all named"
bare = tmp / 'who_bare'
bare.mkdir()
fid = closure.add(bare, 'election', 'S1', 'two', 'the lamp floats above the table', question=QO, version='S1fix')['id']
closure.settle(bare, fid, 'repair', 'owner', 'confirmed on S1fix', owner_checks=[dict(votes=[dict(name='oc_two_%s' % x, answer=dict(outcome='cured')) for x in 'ab'])])
r = row_of(fid, bare)
assert r['kind'] == 'note_not_followed' and r['record']['open_reason'] == {'class': 'unverified', 'detail': (
    'its owner\'s check names oc_two_a, oc_two_b, and the run has no task record at all (`tasks/`): nothing on record shows that a session was started')}, r

# the triage seat: a judging seat of the run that ended, and a question of that seat that held this finding
seated(who, 'triage_S1', 'triage_S2', 'triage_S4')
seated(who, 'triage_S3', kind='cmd')
seated(who, 'triage_S5', ended=False)


def dismissed(key, seat, state=None):
    fid = closure.add(who, 'real', 'S1', key, 'the wall is flat', version='S1fix')['id']
    if state:
        closure.write(who / 'closure' / 'end' / (state + '.json'), dict(name=state, answered=state, ids={'F1': fid}, pictures=[['x.png', 'F1.png']]))
    closure.settle(who, fid, 'dismissed', seat, 'as planned')
    return fid


t = dict(seen=dismissed('wall_seen', 'triage_S1', 'triage_S1'), ghost=dismissed('wall_ghost', 'triage_S9', 'triage_S9'), unasked=dismissed('wall_unasked', 'triage_S2'),
         other=dismissed('wall_other', 'triage_S4'), prog=dismissed('wall_prog', 'triage_S3', 'triage_S3'), open=dismissed('wall_open', 'triage_S5', 'triage_S5'))
closure.write(who / 'closure' / 'end' / 'triage_S4.json', dict(name='triage_S4', answered='triage_S4', ids={'F1': t['seen']}, pictures=[['x.png', 'F1.png']]))   # its question held another finding
lacks = lambda fid: (row_of(fid)['kind'], row_of(fid)['record']['closing'].get('lacks', []))  # noqa: E731
NO_QUESTION_OF = 'no question of that seat that held this finding is on record (`closure/`)'
assert lacks(t['seen']) == ('one_seat_look', []), lacks(t['seen'])
assert lacks(t['ghost']) == ('single_seat', ['it was settled by triage_S9, and the run has no task of that name']), lacks(t['ghost'])
assert lacks(t['unasked']) == ('single_seat', [NO_QUESTION_OF]) and lacks(t['other']) == ('single_seat', [NO_QUESTION_OF]), (lacks(t['unasked']), lacks(t['other']))
assert lacks(t['prog']) == ('single_seat', ['it was settled by triage_S3 among the seats that answered, and the run\'s records say of that task: a program\'s task: '
                                            'a seat is a session that judges by a form and made no version']), lacks(t['prog'])
assert lacks(t['open']) == ('single_seat', ['it was settled by triage_S5 among the seats that answered, and the run has no record that that session ended with an answer '
                                            '(`q/done/`: no record): a seat that never ended cannot have looked at it']), lacks(t['open'])

# the seat of the quality check: the same of its one name; a finding it was not shown is said first
seated(who, 'qcj_f_S1_flash')


def explained(key, seat, **more):
    fid = closure.add(who, 'qc', 'S1', key, 'a flash', version='S1fix', **more)['id']
    closure.settle(who, fid, 'explained', seat, 'a planned lamp')
    return fid


q = dict(seen=explained('farm_seen', 'qcj_f_S1_flash'), ghost=explained('farm_ghost', 'qcj_f_S1_step'), both=explained('farm_both', 'qcj_f_S1_step', proxy='a flash at frame 40'))
r = row_of(q['seen'])
assert r['kind'] == 'one_seat_look' and 'lacks' not in r['record']['closing'], r
assert lacks(q['ghost']) == ('single_seat', ['it was settled by qcj_f_S1_step, and the run has no task of that name']), lacks(q['ghost'])
assert lacks(q['both']) == ('proxy', ['the seat was shown another finding: a flash at frame 40', 'it was settled by qcj_f_S1_step, and the run has no task of that name']), lacks(q['both'])

# five more readings of the same, each held by a row of its own
# (1) the triage seat's question: a question of ANOTHER seat that held the finding is no question of the seat that settled it
seated(who, 'triage_S6')
t['theirs'] = dismissed('wall_theirs', 'triage_S2')
closure.write(who / 'closure' / 'end' / 'triage_S6.json', dict(name='triage_S6', answered='triage_S6', ids={'F1': t['theirs']}, pictures=[['x.png', 'F1.png']]))
assert lacks(t['theirs']) == ('single_seat', [NO_QUESTION_OF]), 'triage_S6 was asked about it and triage_S2 settled it: %s' % (lacks(t['theirs']),)
closure.write(who / 'closure' / 'end' / 'triage_S2.json', dict(name='triage_S2', answered='triage_S2', ids={'F1': t['theirs']}, pictures=[['x.png', 'F1.png']]))
assert lacks(t['theirs']) == ('one_seat_look', []) and lacks(t['unasked']) == ('single_seat', [NO_QUESTION_OF]), 'the same finding with a question of its own seat on record'
(who / 'closure' / 'end' / 'triage_S2.json').unlink()
assert lacks(t['theirs']) == ('single_seat', [NO_QUESTION_OF])
# (2) the seat of the quality check is a JUDGING seat: a program's task, a session that made a version, a session with no form to answer by and a session
#     that never ended are tasks of the run under the seat's name, and none of them looked at a picture as a judge
seated(who, 'qcj_f_S1_prog', kind='cmd')
seated(who, 'qcj_f_S1_made', 'qcj_f_S2_made')
seated(who, 'qcj_f_S1_noform', form=())
seated(who, 'qcj_f_S1_open', ended=False)
stage_rec(who / 'stage' / '5-fix.json', (lambda st: dict(st, sessions=dict(st['sessions'], qcj_f_S1_made='a session that made a version under a seat\'s name')))(
    json.loads((who / 'stage' / '5-fix.json').read_text())))
q.update({k: explained('farm_' + k, 'qcj_f_S1_' + k) for k in ('prog', 'made', 'noform', 'open')}, judge=explained('farm_judge', 'qcj_f_S2_made'))
SETTLED = 'it was settled by qcj_f_S1_%s among the seats that answered, and the run\'s records say of that task: %s: a seat is a session that judges by a form and made no version'
assert lacks(q['prog']) == ('single_seat', [SETTLED % ('prog', 'a program\'s task')]), lacks(q['prog'])
assert lacks(q['made']) == ('single_seat', [SETTLED % ('made', 'a session that made a version (stage/5-fix.json, `sessions`)')]), lacks(q['made'])
assert lacks(q['noform']) == ('single_seat', [SETTLED % ('noform', 'a session with no form to answer by (no `schema`, no `answer`)')]), lacks(q['noform'])
assert lacks(q['open']) == ('single_seat', ['it was settled by qcj_f_S1_open among the seats that answered, and the run has no record that that session ended with an answer '
                                            '(`q/done/`: no record): a seat that never ended cannot have looked at it']), lacks(q['open'])
assert lacks(q['judge']) == ('one_seat_look', []), 'a session of the same form that no stage record names as having made a version: %s' % (lacks(q['judge']),)
# (3) "worse" keeps the finding as "still there" does, and the reason says that a seat found it there
seated(who, 'oc_worse_a', 'oc_worse_b', 'oc_first_a', 'oc_first_b', 'oc_last_a', 'oc_last_b')
o['worse'] = owner_check('worse', ('oc_worse_a', 'cured'), ('oc_worse_b', 'worse'))
not_followed(o['worse'], 'still', '1 of the 2 seats that were asked say cured; oc_worse_b says worse: the finding stands by a seat\'s word')
o['both_worse'] = owner_check('both_worse', ('oc_worse_a', 'worse'), ('oc_worse_b', 'still there'))
not_followed(o['both_worse'], 'still', '0 of the 2 seats that were asked say cured; oc_worse_a says worse, oc_worse_b says still there: the finding stands by a seat\'s word')


# (4) the owner's check that counts is its LAST one: the checks before it were of the repairs before
def owner_checks(key, *checks):
    fid = closure.add(who, 'election', 'S1', key, 'the lamp floats above the table', frames=[80, 96], question=QO, version='S1fix')['id']
    closure.settle(who, fid, 'repair', 'owner', 'confirmed on S1fix', owner_checks=[dict(votes=[dict(name=n, answer=dict(outcome=x)) for n, x in votes]) for votes in checks])
    return fid


CURED, FOUND = [('oc_first_a', 'cured'), ('oc_first_b', 'cured')], [('oc_last_a', 'cured'), ('oc_last_b', 'still there')]
o['last_found'] = owner_checks('last_found', CURED, FOUND)
o['last_empty'] = owner_checks('last_empty', CURED, [])
o['last_ghosts'] = owner_checks('last_ghosts', CURED, [('oc_ghost_a', 'cured'), ('oc_ghost_b', 'cured')])
o['last_cured'] = owner_checks('last_cured', FOUND, [], [('oc_ghost_a', 'cured')], CURED)
not_followed(o['last_found'], 'still', '1 of the 2 seats that were asked say cured; oc_last_b says still there: the finding stands by a seat\'s word')
not_followed(o['last_empty'], 'unverified', 'an owner\'s repair that no seat confirmed: no vote is on record')
not_followed(o['last_ghosts'], 'unverified', 'its owner\'s check names oc_ghost_a, oc_ghost_b, and the run has no task of those names')
r = row_of(o['last_cured'])
assert r['kind'] == 'closed_evidence' and r['record']['closing']['by'] == ['oc_first_a', 'oc_first_b'] and r['record']['closing']['margin'] == dict(asked=2, cured=2, flip=1), r


# (5) the same where a kept round carries the repair: the round left the item's views the same bytes, so the owner's check of the version it replaced is the
#     closing of the version that goes on, and it is held like every owner's check (in the run of the rounds above, where S1fixre1 replaced S1fix)
def carried(key, *votes):
    fid = closure.add(again, 'election', 'S1', key, 'the lamp floats above the table', frames=[80, 96], question=QO)['id']
    closure.settle(again, fid, 'repair', 'owner', 'confirmed on S1fix', owner_checks=[dict(votes=[dict(name=n, answer=dict(outcome=x)) for n, x in votes])], reopen=UN)
    return fid


seated(again, 'occ_two_a', 'occ_two_b', 'occ_one_a', 'occ_twice_a', 'occ_fail_a', 'occ_found_a', 'occ_found_b')
seated(again, 'occ_fail_b', rc=1)
c = {k: carried('occ_' + k, *v) for k, v in dict(
    two=[('occ_two_a', 'cured'), ('occ_two_b', 'cured')], one=[('occ_one_a', 'cured')], none=[], ghosts=[('occ_ghost_a', 'cured'), ('occ_ghost_b', 'cured')],
    twice=[('occ_twice_a', 'cured'), ('occ_twice_a', 'cured')], fail=[('occ_fail_a', 'cured'), ('occ_fail_b', 'cured')], found=[('occ_found_a', 'cured'), ('occ_found_b', 'still there')]).items()}
rows = {r['id']: r for r in closing.classify(again)}
assert closing.delivered(again) == dict(S1='S1fixre1'), closing.delivered(again)
for k in ('two', 'one'):
    r = rows[c[k]]['record']
    assert r['same_views']['of'] == 'S1fix' and r['same_views']['version'] == 'S1fixre1' and r['closing']['asked_of']['version'] == 'S1fix', r
assert rows[c['two']]['kind'] == 'closed_evidence' and rows[c['one']]['kind'] == 'one_seat_check', (rows[c['two']], rows[c['one']])
got = {k: (rows[c[k]]['kind'], rows[c[k]]['record'].get('open_reason'), 'same_views' in rows[c[k]]['record']) for k in c if k not in ('two', 'one')}
assert got == dict(
    none=('note_not_followed', {'class': 'unverified', 'detail': 'an owner\'s repair that no seat confirmed: no vote is on record'}, False),
    ghosts=('note_not_followed', {'class': 'unverified', 'detail': 'its owner\'s check names occ_ghost_a, occ_ghost_b, and the run has no task of those names'}, False),
    twice=('note_not_followed', {'class': 'unverified', 'detail': 'the votes of its owner\'s check are not one for each seat (occ_twice_a, occ_twice_a): one seat is one answer'}, False),
    fail=('note_not_followed', {'class': 'unverified', 'detail': (
        'its owner\'s check names occ_fail_b among the seats that answered, and the run has no record that that session ended with an answer '
        '(`q/done/`: rc 1): a seat that never ended cannot have said cured')}, False),
    found=('note_not_followed', {'class': 'still', 'detail': '1 of the 2 seats that were asked say cured; occ_found_b says still there: the finding stands by a seat\'s word'}, False)), got
assert all(rows[c[k]]['record']['was']['asked_of']['version'] == 'S1fix' for k in got), 'what it was is the owner\'s check of the version the round replaced'

# a report changes no reading; with act what nobody on record looked at is left with its reason, and what a seat on record closed stays
before = {r['id']: r['kind'] for r in closing.classify(who)}
d = closure.load(who)
assert closing.enforce(who, {'closure_standard': 'report'}, d) == [] and {r['id']: r['kind'] for r in closing.classify(who, d)} == before, 'a report changes no reading'
moved = closing.enforce(who, {'closure_standard': 'act'}, d)
got = {x['id']: x for x in d['items']}
kept = [o['two'], o['one'], t['seen'], q['seen'], q['judge'], o['last_cured']]
assert sorted(moved) == sorted(set(before) - set(kept)), (sorted(moved), kept)
assert all((got[x]['state'], got[x]['by']) == ('left', 'closure') for x in moved) and [(got[x]['state'], got[x]['by']) for x in kept] == [
    ('repair', 'owner'), ('repair', 'owner'), ('dismissed', 'triage_S1'), ('explained', 'qcj_f_S1_flash'), ('explained', 'qcj_f_S2_made'), ('repair', 'owner')], got
assert {k: got[o[k]]['open_reason']['class'] for k in ('worse', 'both_worse', 'last_found', 'last_empty', 'last_ghosts')} == dict(
    worse='still', both_worse='still', last_found='still', last_empty='unverified', last_ghosts='unverified'), 'the reason on the item is the one that was read'
assert all(got[x]['open_reason']['class'] == 'unexamined' for x in list(t.values()) + list(q.values()) if x in moved and x != q['both']), got
assert sorted(k for k, x in t.items() if x in moved) == ['ghost', 'open', 'other', 'prog', 'theirs', 'unasked'] and sorted(k for k, x in q.items() if x in moved) == [
    'both', 'ghost', 'made', 'noform', 'open', 'prog'], (t, q, moved)
assert got[o['still']]['open_reason']['class'] == 'still' and got[o['ghosts']]['open_reason']['class'] == 'unverified' \
    and got[t['ghost']]['open_reason']['class'] == 'unexamined' and got[q['ghost']]['open_reason']['class'] == 'unexamined', got
assert 'the run has no task of that name' in got[t['ghost']]['open_reason']['detail'] and 'the run has no task of that name' in got[q['ghost']]['open_reason']['detail'], got[t['ghost']]
# planted changes, each seen by the rows above: the run's records of who settled it are not read; a seat that found it there is counted like one that
# could not tell; the triage seat's question is not asked for
was = planted(named_tasks=lambda *a, **k: None)
assert row_of(o['ghosts'])['kind'] == 'closed_evidence' and lacks(t['ghost'])[0] == 'one_seat_look' and lacks(q['ghost'])[0] == 'one_seat_look', 'the plant is seen: names nobody was started under closed it'
planted(**was)
assert row_of(o['ghosts'])['kind'] == 'note_not_followed' and lacks(t['ghost'])[0] == 'single_seat' and lacks(q['ghost'])[0] == 'single_seat'
print('who settled it: the owner\'s check is counted from its votes (at least one, every one cured, one for each seat; a seat that found it there keeps it) and\n'
      '  its seats, the triage seat and the seat of the quality check are judging seats of the run that ended with their question, by the run\'s own records;\n'
      '  the triage seat\'s question held the finding; without that the settlement is no closing, and with act it is left with its reason', flush=True)

# ---------------------------------------------------------------- two more paths held against the run's own records
# (1) A note whose closing is read from the answer of the seats of closure_verify ALONE (nobody else answered; whoever settled the item), and an owner's
#     repair that those seats saw cured in the version that goes on: the seats its `verify` names are judging seats of the run that ended with their
#     question (verify_seats, named_tasks), one answer for each seat. A name in a record is no evidence that anybody looked. A closing that stands says
#     what the run's records do not let the reading check (`not_checked`), as every closing that counts seats does.
# (2) A rule's closing on a note, read by who settled the note. Where one of the scheduler's own rules settled it (closing.OWN_RULES, the one list the
#     settlements of a rule are read by), the closing stands as that rule wrote it: its question and the fact it read. On every other note (the stage
#     of a round, a seat, a session, another program, nobody on record) the closing names a program after "rule:", and the run's records show that
#     task handed out, a program's task, and ended with a report, or it is no closing: a check named in words, a name that never ran, a judging
#     seat's session and a session that made a version are none. Each row both ways; a report changes nothing; with act what does not stand is left
#     with its reason.
# (3) The record read from `verify` (1) on a note that the stage of a round settled and that also carries a closing of that stage's own seats: its
#     seats are held the same way (at least one answer, one for each seat, each a judging seat of the run that ended), and the names of that
#     stage's closing are held as well.
held = tmp / 'held'
held.mkdir()
stage_rec(held / 'stage' / '5-fix.json', dict(shots=dict(S1=dict(version='S1fix', dir=str(held / 'lock_S1fix' / 'work' / 'out'))), sessions=dict(vs_made_a='a session that made a version')))
seated(held, 'fix_S1', form=())                             # (the run has a journal)
seated(held, 'vs_a', 'vs_b', 'vs_made_a', 'vs_other_a')
seated(held, 'vs_open_a', ended=False)
seated(held, 'vs_fail_a', rc=1)
seated(held, 'vs_otherq_a', question='q:another')
seated(held, 'vs_work_a', form=())
seated(held, 'vs_prog_a', 'check_made', 'check_twin', kind='cmd')
seated(held, 'check_open', kind='cmd', ended=False)
seated(held, 'check_fail', kind='cmd', rc=3)
QV = 'Does the cup leave the table as the arm lifts?'


def seen_cured(key, *names, by='triage_S1', run=held, state='note', **more):
    """A note that went to its author and that the seats named saw cured in the version that goes on (`verify`): nothing else answers it."""
    fid = closure.add(run, 'review', 'S1', key, 'the cup leaves the table too late', frames=[80, 96])['id']
    closure.settle(run, fid, state, by, 'for the author', after='cured', after_version='S1fix', **dict(dict(
        verify=dict(version='S1fix', before='S1a', outcome='cured', question=QV, votes=[dict(name=n, outcome='cured', reason='seen') if n else dict(outcome='cured') for n in names])), **more))
    return fid


def ruled(key, by_rule, by='reopen', run=held, **more):
    """A note with a rule's closing, as a check that was made again writes it: the question, the version, the fact it read."""
    fid = closure.add(run, 'compose', 'S1', key, 'the cup passes through the saucer', frames=[80, 96])['id']
    closure.settle(run, fid, 'note', by, 'for the author', after='cured', after_version='S1fix', **dict(dict(closing=dict(
        question='Do the two still cross?', asked_of=dict(version='S1fix', proof='e' * 64), by=by_rule, author=None, answer='cured', evidence=['compose/shots/S1fix/S1.json'])), **more))
    return fid


v = dict(two=seen_cured('vs_two', 'vs_a', 'vs_b'), one=seen_cured('vs_one', 'vs_a'), one_ghost=seen_cured('vs_one_ghost', 'vs_ghost_a'), sched=seen_cured('vs_sched', 'vs_a', 'vs_b', by='sched'),
         ghosts=seen_cured('vs_ghosts', 'vs_ghost_a', 'vs_ghost_b'), half=seen_cured('vs_half', 'vs_a', 'vs_ghost_b'), none=seen_cured('vs_none'),
         twice=seen_cured('vs_twice', 'vs_a', 'vs_a'), noname=seen_cured('vs_noname', 'vs_a', None), open=seen_cured('vs_open', 'vs_a', 'vs_open_a'),
         fail=seen_cured('vs_fail', 'vs_a', 'vs_fail_a'), otherq=seen_cured('vs_otherq', 'vs_a', 'vs_otherq_a'), work=seen_cured('vs_work', 'vs_a', 'vs_work_a'),
         prog=seen_cured('vs_prog', 'vs_a', 'vs_prog_a'), made=seen_cured('vs_made', 'vs_made_a', 'vs_b'), path=seen_cured('vs_path', 'vs_a', '../tasks/vs_b'),
         # the item also carries a closing of somebody else's (a rule's, by the program that made a check again): what that names is not read here
         beside=seen_cured('vs_beside', 'vs_a', 'vs_b', by='intake', closing=dict(question='Do the two still cross?', asked_of=dict(version='S1fix', proof='e' * 64), by='rule:crossing',
                                                                                 author=None, answer='cured', evidence=['compose/shots/S1fix/S1.json'])),
         beside_ghosts=seen_cured('vs_beside_ghosts', 'vs_ghost_a', 'vs_ghost_b', by='intake', closing=dict(
             question='Do the two still cross?', asked_of=dict(version='S1fix', proof='e' * 64), by='rule:crossing', author=None, answer='cured', evidence=['compose/shots/S1fix/S1.json'])))
row_of = lambda fid, run=held: next(r for r in closing.classify(run) if r['id'] == fid)  # noqa: E731
SEATS = 'the answer of the seats of closure_verify that the item carries names '


def refused(fid, detail, run=held, was=True):
    r = row_of(fid, run)
    assert r['kind'] == 'note_not_followed' and r['record']['open_reason'] == {'class': 'unverified', 'detail': detail} and (r['record'].get('was') is not None) == was, r


for k, names, kind_ in (('two', ['vs_a', 'vs_b'], 'closed_evidence'), ('one', ['vs_a'], 'one_seat_check'), ('sched', ['vs_a', 'vs_b'], 'closed_evidence'),
                        ('beside', ['vs_a', 'vs_b'], 'closed_evidence')):
    r = row_of(v[k])
    assert r['kind'] == kind_ and r['record']['closing']['by'] == names and r['record']['closing']['margin'] == dict(asked=len(names), cured=len(names), flip=1) \
        and r['record'].get('not_checked') == closing.NOT_READ, r
refused(v['ghosts'], SEATS + 'vs_ghost_a, vs_ghost_b, and the run has no task of those names')
refused(v['one_ghost'], SEATS + 'vs_ghost_a, and the run has no task of that name')      # a check decided by one answer is held like one decided by two
refused(v['beside_ghosts'], SEATS + 'vs_ghost_a, vs_ghost_b, and the run has no task of those names')
refused(v['half'], SEATS + 'vs_ghost_b, and the run has no task of that name')
refused(v['none'], 'the answer of the seats of closure_verify that the item carries says cured, and no answer of a seat is on record in it (`verify.votes`)')
refused(v['twice'], 'the answers of the seats of closure_verify that the item carries are not one for each seat (vs_a, vs_a): one seat is one answer')
refused(v['noname'], 'the answers of the seats of closure_verify that the item carries are not one for each seat (vs_a, an answer with no name): one seat is one answer')
refused(v['open'], SEATS + 'vs_open_a among the seats that answered, and the run has no record that that session ended with an answer (`q/done/`: no record): '
        'a seat that never ended cannot have said cured')
refused(v['fail'], SEATS + 'vs_fail_a among the seats that answered, and the run has no record that that session ended with an answer (`q/done/`: rc 1): '
        'a seat that never ended cannot have said cured')
refused(v['otherq'], SEATS + 'vs_otherq_a among the seats that answered, and the run has no record that that session ended with an answer (`q/done/`: the end of another '
        'question than the task\'s): a seat that never ended cannot have said cured')
refused(v['work'], SEATS + 'vs_work_a among the seats that answered, and the run\'s records say of that task: a session with no form to answer by (no `schema`, no `answer`): '
        'a seat is a session that judges by a form and made no version')
refused(v['prog'], SEATS + 'vs_prog_a among the seats that answered, and the run\'s records say of that task: a program\'s task: a seat is a session that judges by a form and made no version')
refused(v['made'], SEATS + 'vs_made_a among the seats that answered, and the run\'s records say of that task: a session that made a version (stage/5-fix.json, `sessions`): '
        'a seat is a session that judges by a form and made no version')
refused(v['path'], SEATS + '../tasks/vs_b, and the run has no task of that name')
assert all(row_of(v[k])['record']['was']['by'] == [x for x in names] for k, names in (('ghosts', ['vs_ghost_a', 'vs_ghost_b']), ('half', ['vs_a', 'vs_ghost_b']))), 'what did not stand is on record'
# ... a run with no task record at all: that is not "all named"; the same answer closes once the run's records of its seats are there
bare = tmp / 'held_bare'
bare.mkdir()
stage_rec(bare / 'stage' / '5-fix.json', dict(shots=dict(S1=dict(version='S1fix', dir=str(bare / 'lock_S1fix' / 'work' / 'out')))))
lone = seen_cured('vs_bare', 'vs_a', 'vs_b', run=bare)
refused(lone, SEATS + 'vs_a, vs_b, and the run has no task record at all (`tasks/`): nothing on record shows that a session was started', run=bare)
seated(bare, 'vs_a', 'vs_b')
assert row_of(lone, bare)['kind'] == 'closed_evidence', row_of(lone, bare)
# ... an owner's repair that was confirmed on the owner's trial version, and that the seats of closure_verify saw cured in the version that goes on
ow = {}
for k, names in (('seats', ('vs_a', 'vs_b')), ('ghosts', ('vs_ghost_a', 'vs_ghost_b')), ('twice', ('vs_a', 'vs_a'))):
    ow[k] = closure.add(held, 'election', 'S1', 'vo_' + k, 'the lamp floats above the table', frames=[80, 96], question='Does the lamp stand on the table?')['id']
    closure.settle(held, ow[k], 'repair', 'owner', 'confirmed on S1a_o1', owner_checks=[dict(votes=[dict(name='vs_other_a', answer=dict(outcome='cured'))])],
                   verify=dict(version='S1fix', outcome='cured', question='Does the lamp stand on the table?', votes=[dict(name=n, outcome='cured') for n in names]))
r = row_of(ow['seats'])
assert r['kind'] == 'closed_evidence' and r['record']['closing']['by'] == ['vs_a', 'vs_b'] and r['record']['closing']['asked_of']['version'] == 'S1fix' and r['record']['not_checked'] == closing.NOT_READ, r
refused(ow['ghosts'], SEATS + 'vs_ghost_a, vs_ghost_b, and the run has no task of those names')
refused(ow['twice'], 'the answers of the seats of closure_verify that the item carries are not one for each seat (vs_a, vs_a): one seat is one answer')

# (3) the same record on a note that the stage of a round settled, which also carries a closing of that stage's own seats (other seats than those of
#     `verify`, journaled judging seats that ended; it does not restate the `verify` record): read from `verify`, and its seats are held as above.
#     Where that record stands and the stage's own answers are a closing on evidence by themselves (the number or more, every one cured, of the
#     version that goes on), the closing that stands is the stage's, as it wrote it, with the answer of the seats of closure_verify beside it
#     (`picture_seats`): ONE answer of theirs stood in front of TWO of the stage's before, and the item read as one seat's check. Where the record
#     does not stand (its seats are no seats of the run, one seat twice, no vote), nothing is read in its place, as before; where the stage's own
#     answers are fewer than the number, the record is read, as before; a closing that names a seat of the record beside its own is a mix and no
#     closing, as before; and a seat of the record that found it still there keeps it, whatever the stage's seats say
seated(held, 'st_a', 'st_b')


def staged(key, *names, stage=('st_a', 'st_b'), votes=None, outcome='cured', said=None, against=None, on='S1fix'):
    """A note by `reopen` with the closing of the first question of a round's stage (its seats: `stage`; said: what each answered, default cured;
    against: what its margin counts against; on: the version it asked of), and a `verify` that says `outcome` of the version that goes on with the
    votes of `names` (None: a vote with no name; votes: the list as it is)."""
    fid = closure.add(held, 'review', 'S1', key, 'the cup leaves the table too late', frames=[80, 96])['id']
    closure.settle(held, fid, 'note', 'reopen', 'the first question of the round\'s stage', after='cured', after_version='S1fix',
                   closing=dict(question=QV, asked_of=dict(version=on), by=list(stage), answer='cured', margin=dict(dict(asked=2, cured=2, flip=1), **({'against': against} if against else {}))),
                   evidence=dict(votes=[dict(name=n, answer=a) for n, a in zip(stage, said or ['cured'] * len(stage))]),
                   verify=dict(version='S1fix', before='S1a', outcome=outcome, question=QV, votes=votes if votes is not None else [
                       dict(name=n, outcome='cured', reason='seen') if n else dict(outcome='cured', reason='seen') for n in names]))
    return fid


sx = dict(good=staged('vx_good', 'vs_a', 'vs_b'), one=staged('vx_one', 'vs_a'), twice=staged('vx_twice', 'vs_a', 'vs_a'), none=staged('vx_none'), noname=staged('vx_noname', None, 'vs_a'),
          words=staged('vx_words', votes=['vs_a', 'vs_b']), ghosts=staged('vx_ghosts', 'vs_ghost_a', 'vs_ghost_b'), prog=staged('vx_prog', 'vs_a', 'vs_prog_a'),
          open=staged('vx_open', 'vs_a', 'vs_open_a'), stage_ghosts=staged('vx_stage_ghosts', 'vs_a', 'vs_b', stage=('st_ghost_a', 'st_ghost_b')),
          stage_one=staged('vx_stage_one', 'vs_a', 'vs_b', stage=('st_a',)), stage_one_one=staged('vx_stage_one_one', 'vs_a', stage=('st_a',)),
          mix=staged('vx_mix', 'vs_a', 'vs_b', stage=('st_a', 'vs_b')),
          still=staged('vx_still', votes=[dict(name='vs_a', outcome='cured', reason='seen'), dict(name='vs_b', outcome='still there', reason='seen')], outcome='still there'),
          vote_still=staged('vx_vote_still', votes=[dict(name='vs_a', outcome='cured', reason='seen'), dict(name='vs_b', outcome='still there', reason='seen')]),
          own_still=staged('vx_own_still', 'vs_a', 'vs_b', said=('cured', 'still there')), own_cannot=staged('vx_own_cannot', 'vs_a', 'vs_b', said=('cured', 'unverified')),
          own_against=staged('vx_own_against', 'vs_a', 'vs_b', against=1), own_older=staged('vx_own_older', 'vs_a', 'vs_b', said=('cured', 'still there'), on='S1a'),
          own_one_still=staged('vx_own_one_still', 'vs_a', 'vs_b', stage=('st_a',), said=('still there',)))
STAGE = dict(question=QV, asked_of=dict(version='S1fix'), by=['st_a', 'st_b'], answer='cured', margin=dict(asked=2, cured=2, flip=1))       # the closing as the stage wrote it
BESIDE = 'seen cured on S1fix by the seats the stage of a round asked (st_a, st_b); the picture seats that were asked of S1fix saw it cured too (%s)'
# two seats of the stage's own and two of the record, all cured: the stage's closing, the record beside it (before: closed on vs_a, vs_b, the record's seats)
r = row_of(sx['good'])
assert r['kind'] == 'closed_evidence' and r['record']['closing'] == STAGE and r['record']['not_checked'] == closing.NOT_READ and r['record'].get('picture_seats') == dict(
    version='S1fix', outcome='cured', seats=['vs_a', 'vs_b'], asked_of=dict(version='S1fix'), says=BESIDE % 'vs_a, vs_b'), r
# two seats of the stage's own and ONE of the record: closed on the stage's two (before: one_seat_check by vs_a, margin asked 1, the stage's two not read)
r = row_of(sx['one'])
assert r['kind'] == 'closed_evidence' and r['record']['closing'] == STAGE and r['record']['not_checked'] == closing.NOT_READ and r['record'].get('picture_seats') == dict(
    version='S1fix', outcome='cured', seats=['vs_a'], asked_of=dict(version='S1fix'), says=BESIDE % 'vs_a'), r
# ONE seat of the stage's own: the record is read, as before, whatever margin that stage wrote beside its one row
r = row_of(sx['stage_one'])
assert r['kind'] == 'closed_evidence' and r['record']['closing']['by'] == ['vs_a', 'vs_b'] and r['record']['closing']['margin'] == dict(asked=2, cured=2, flip=1) \
    and 'picture_seats' not in r['record'] and r['record']['not_checked'] == closing.NOT_READ, r
r = row_of(sx['stage_one_one'])
assert r['kind'] == 'one_seat_check' and r['record']['closing']['by'] == ['vs_a'] and r['record']['closing']['margin'] == dict(asked=1, cured=1, flip=1) and 'picture_seats' not in r['record'], r
# a seat of the record beside the stage's own: a mix, held against the record, no closing
refused(sx['mix'], 'its closing names vs_b, of the answer of the seats of closure_verify that the item carries: it restates that answer, and the seats its closing names '
        '(st_a, vs_b) are not the seats of the answer the item carries about S1fix (vs_a, vs_b)')
# a seat of the record found it still there in the version that goes on (by the outcome, or by one vote under an outcome that says cured): the stage's two
# cured answers do not close it. Every seat that was asked of that version must say cured
for k in ('still', 'vote_still'):
    r = row_of(sx[k])
    assert r['kind'] == 'note_not_followed' and r['record']['open_reason'] == {'class': 'still', 'detail': 'two answers about one version: the seats of closure_verify that were asked of S1fix '
                                                                                'found it still there (vs_b: still there); the finding stands by a seat\'s word'} and r['record']['was'] == STAGE, r
# the record beside the stage's closing is no record of seats: one name twice, no vote, a vote with no name (with `one` above: the four shapes of the join's
# bench), votes that are words, seats the run has no task of, a program's task, a seat that never ended. The stage's two own seats are tasks of the run
# and saw it cured on what goes on: a record that cannot be followed never takes such an item away. The closing that stands is the stage's, as it wrote it;
# the record is beside it with its lack, and it counts for nothing. (Each of these read note_not_followed before: the record was read in front.)
NOT_FOLLOWED = 'seen cured on S1fix by the seats the stage of a round asked (st_a, st_b); the answer of the picture seats that the item carries is not followed: %s'
for k, seats, lack in (
        ('twice', ['vs_a', 'vs_a'], 'the answers of the seats of closure_verify that the item carries are not one for each seat (vs_a, vs_a): one seat is one answer'),
        ('none', [], 'the answer of the seats of closure_verify that the item carries says cured, and no answer of a seat is on record in it (`verify.votes`)'),
        ('noname', [None, 'vs_a'], 'the answers of the seats of closure_verify that the item carries are not one for each seat (an answer with no name, vs_a): one seat is one answer'),
        ('words', [None, None], 'the answers of the seats of closure_verify that the item carries are not one for each seat (an answer with no name, an answer with no name): '
                                'one seat is one answer'),
        ('ghosts', ['vs_ghost_a', 'vs_ghost_b'], SEATS + 'vs_ghost_a, vs_ghost_b, and the run has no task of those names'),
        ('prog', ['vs_a', 'vs_prog_a'], SEATS + 'vs_prog_a among the seats that answered, and the run\'s records say of that task: a program\'s task: a seat is a session that judges '
                                        'by a form and made no version'),
        ('open', ['vs_a', 'vs_open_a'], SEATS + 'vs_open_a among the seats that answered, and the run has no record that that session ended with an answer (`q/done/`: no record): '
                                        'a seat that never ended cannot have said cured')):
    r = row_of(sx[k])
    assert r['kind'] == 'closed_evidence' and r['record']['closing'] == STAGE and r['record']['not_checked'] == closing.NOT_READ and r['record']['picture_seats'] == dict(
        version='S1fix', outcome='not followed', seats=seats, why=lack, says=NOT_FOLLOWED % lack), (k, r)
refused(sx['stage_ghosts'], 'its closing names st_ghost_a, st_ghost_b, and the run has no task of those names')       # the names of the stage's closing are held as before
assert row_of(sx['stage_ghosts'])['record']['was']['by'] == ['st_ghost_a', 'st_ghost_b'], 'what did not stand is on record'

# (2) a rule's closing on a note
RULE = 'its closing is a rule\'s (`%s`) on a note that the stage of a round settled, which closes on a rule only by the report of a program; '
OTHER = 'its closing is a rule\'s (`%s`) on a note settled by %s, which is not a rule of the scheduler\'s own: such a note closes on a rule only by the report of a program; '
NOPROGRAM = 'it names %s as the task of the program, and the run\'s records say of that task: %s: only the report of a program stands behind a rule'
closure.write(held / 'tasks' / 'check_nokind.json', dict(name='check_nokind', dir=str(held / 's' / 'check_nokind'), question='q:check_nokind'))      # a task with no kind on record, which ended
closure.write(held / 'q' / 'done' / 'check_nokind.json', dict(name='check_nokind', rc=0, question='q:check_nokind', generation='g1'))
u = dict(made=ruled('ru_made', 'rule:check_made'), check=ruled('ru_check', 'rule:crossing'), empty=ruled('ru_empty', 'rule:'), open=ruled('ru_open', 'rule:check_open'),
         fail=ruled('ru_fail', 'rule:check_fail'), path=ruled('ru_path', 'rule:../tasks/check_made'),
         nofact=ruled('ru_nofact', 'rule:check_made', closing=dict(question='Do the two still cross?', asked_of=dict(version='S1fix'), by='rule:check_made', author=None, answer='cured')),
         # what kind of task the name after "rule:" is, by the run's own records: a judging seat's session, a session that made a version, a session that
         # works with no form, a task with no kind on record. Each ended; none is a program's task
         seat=ruled('ru_seat', 'rule:vs_a'), maker=ruled('ru_maker', 'rule:vs_made_a'), work=ruled('ru_work', 'rule:vs_work_a'), nokind=ruled('ru_nokind', 'rule:check_nokind'),
         # seats of closure_verify that found it still there keep it, whoever the rule names
         still=ruled('ru_still', 'rule:check_made', verify=dict(version='S1fix', outcome='still there', question=QV, votes=[dict(name='vs_a', outcome='still there'), dict(name='vs_b', outcome='cured')])))
r = row_of(u['made'])
assert r['kind'] == 'closed_rule' and r['record']['closing']['by'] == 'rule:check_made' and 'not_checked' not in r['record'], r      # a program's task of the run that ended with a report
refused(u['check'], RULE % 'rule:crossing' + 'it names crossing, and the run has no task of that name')
refused(u['empty'], RULE % 'rule:' + 'the closing names no program')
refused(u['open'], RULE % 'rule:check_open' + 'it names check_open as the task of the program, and the run has no record that that task ended with a report (`q/done/`: no record): '
        'a program that never ended made no report')
refused(u['fail'], RULE % 'rule:check_fail' + 'it names check_fail as the task of the program, and the run has no record that that task ended with a report (`q/done/`: rc 3): '
        'a program that never ended made no report')
refused(u['path'], RULE % 'rule:../tasks/check_made' + 'it names ../tasks/check_made, and the run has no task of that name')
refused(u['nofact'], 'closed by rule:check_made with no fact that it read on record')      # a rule's word without the fact is no closing, as before, whoever settled the note
refused(u['seat'], RULE % 'rule:vs_a' + NOPROGRAM % ('vs_a', 'a session (kind `claude`)'))
refused(u['maker'], RULE % 'rule:vs_made_a' + NOPROGRAM % ('vs_made_a', 'a session that made a version (stage/5-fix.json, `sessions`)'))
refused(u['work'], RULE % 'rule:vs_work_a' + NOPROGRAM % ('vs_work_a', 'a session (kind `claude`)'))
refused(u['nokind'], RULE % 'rule:check_nokind' + NOPROGRAM % ('check_nokind', 'no kind of task is on record'))
r = row_of(u['still'])
assert r['kind'] == 'note_not_followed' and r['record']['open_reason']['class'] == 'still' and 'found it still there' in r['record']['open_reason']['detail'], r
# ... who settled the note. One of the scheduler's own rules: its closing stands as that rule wrote it, a check named in words too (no task is asked for)
assert closing.OWN_RULES == ('rule', 'qcact', 'qcsort', 'closure', 'lock'), 'the one list as it stood: no name is added to it'
own = {k: ruled('ru_own_' + k, 'rule:crossing', by=k) for k in closing.OWN_RULES}
for k in closing.OWN_RULES:
    r = row_of(own[k])
    assert r['kind'] == 'closed_rule' and r['record']['closing']['by'] == 'rule:crossing' and r['record']['closing']['evidence'] == ['compose/shots/S1fix/S1.json'], r
dis = closure.add(held, 'qc', 'S1', 'ru_dismissed', 'the lamp flickers', frames=[40, 52], version='S1fix')['id']      # (a dismissal by a rule: read by the same list)
closure.settle(held, dis, 'dismissed', 'rule', 'the contract plans a lamp that fails at frame 40')
assert row_of(dis)['kind'] == 'closed_rule' and row_of(dis)['record']['closing']['by'] == 'rule:rule' and row_of(dis)['record']['closing']['asked_of']['version'] == 'S1fix', row_of(dis)
# ... the same dismissal on an item that names no version (no program of the tree writes such an item; this stand-in did until the reader held every closing
# to what goes on): what the rule's word was asked of is not named, and it is no closing. Nor is one of a version that does not go on
bare_dis = closure.add(held, 'qc', 'S1', 'ru_dismissed_bare', 'the lamp flickers', frames=[40, 52])['id']
old_dis = closure.add(held, 'qc', 'S1', 'ru_dismissed_old', 'the lamp flickers', frames=[40, 52], version='S1a')['id']
for fid in (bare_dis, old_dis):
    closure.settle(held, fid, 'dismissed', 'rule', 'the contract plans a lamp that fails at frame 40')
refused(bare_dis, 'its closing names neither a version nor a report that it was asked of')
refused(old_dis, 'asked of S1a; the version of S1 that goes on is S1fix, and nothing on record ties the two')
# ... anybody else (and the stage of a round, above): a seat, a session that made a version, the name of a round, another program, nobody on record
ELSE = dict(seat='triage_S1', session='vs_made_a', round='sim_re1', intake='intake', nobody=None)
worded = {k: ruled('ru_%s_words' % k, 'rule:crossing', by=b) for k, b in ELSE.items()}       # a check named in words: nothing of that name ever ran
seat_s = {k: ruled('ru_%s_seat' % k, 'rule:vs_a', by=b) for k, b in ELSE.items()}            # a judging seat's session that ended
tasked = {k: ruled('ru_%s_task' % k, 'rule:check_twin', by=b) for k, b in ELSE.items()}      # a program's task of the run that ended with a report
never = ruled('ru_never', 'rule:never_ran', by='sim_re1')                                      # a name that never ran, on a note that a round's own name settled
for k, b in ELSE.items():
    whom = '`%s`' % b if b else 'no name on record'
    refused(worded[k], OTHER % ('rule:crossing', whom) + 'it names crossing, and the run has no task of that name')
    refused(seat_s[k], OTHER % ('rule:vs_a', whom) + NOPROGRAM % ('vs_a', 'a session (kind `claude`)'))
    r = row_of(tasked[k])
    assert r['kind'] == 'closed_rule' and r['record']['closing']['by'] == 'rule:check_twin' and 'not_checked' not in r['record'], r
refused(never, OTHER % ('rule:never_ran', '`sim_re1`') + 'it names never_ran, and the run has no task of that name')
# ... and the names a program signs a settlement with outside those five (`notmade`: the record that a check was not made; `owner`; `sched`), and a name
# made when this test starts, which no list anywhere can hold. The gate is the one list and nothing beside it: a note by each of them with a rule's
# closing is held like the five above (a check named in words; a judging seat's session; a program's task that ended). (STAND-IN notes, laid by this
# test through the ledger's door: on this head no program writes a rule's closing under these names; the rows hold the gate by the NAME.)
MADE_UP = 'prog_' + __import__('os').urandom(4).hex()
MORE = dict(notmade='notmade', owner='owner', sched='sched', made_up=MADE_UP)
assert not set(MORE.values()) & set(closing.OWN_RULES) and not set(MORE.values()) & {b for b in ELSE.values() if b}
worded2 = {k: ruled('ru_%s_words' % k, 'rule:crossing', by=b) for k, b in MORE.items()}
seat_s2 = {k: ruled('ru_%s_seat' % k, 'rule:vs_a', by=b) for k, b in MORE.items()}
tasked2 = {k: ruled('ru_%s_task' % k, 'rule:check_twin', by=b) for k, b in MORE.items()}
for k, b in MORE.items():
    refused(worded2[k], OTHER % ('rule:crossing', '`%s`' % b) + 'it names crossing, and the run has no task of that name')
    refused(seat_s2[k], OTHER % ('rule:vs_a', '`%s`' % b) + NOPROGRAM % ('vs_a', 'a session (kind `claude`)'))
    r = row_of(tasked2[k])
    assert r['kind'] == 'closed_rule' and r['record']['closing']['by'] == 'rule:check_twin' and 'not_checked' not in r['record'], (k, r)
# ... what kind of task stands behind a rule: a program's alone (kind "cmd"). A session of the other model family (kind `codex`) that ended with an
# answer, and a task of a kind made when this test starts, are sessions like a judging seat's, on a note of a round's stage and on a note by anybody else
KIND_UP = 'kind_' + __import__('os').urandom(3).hex()
seated(held, 'vs_codex_a', kind='codex')
seated(held, 'vs_kind_a', kind=KIND_UP)
for name, kind_ in (('vs_codex_a', 'codex'), ('vs_kind_a', KIND_UP)):
    refused(ruled('ru_task_%s' % name, 'rule:' + name), RULE % ('rule:' + name) + NOPROGRAM % (name, 'a session (kind `%s`)' % kind_))
    refused(ruled('ru_task_%s_intake' % name, 'rule:' + name, by='intake'), OTHER % ('rule:' + name, '`intake`') + NOPROGRAM % (name, 'a session (kind `%s`)' % kind_))
# ... and a settlement that is NO NOTE, with no closing of its own: it reads as a rule's by the five names alone. A dismissal by a name outside them
# (`intake`, `notmade`, the name made above) is no rule's closing; the standard counts it as settled by something it does not read (closed_other)
dis_else = {}
for k, b in (('intake', 'intake'), ('notmade', 'notmade'), ('made_up', MADE_UP)):
    dis_else[b] = closure.add(held, 'qc', 'S1', 'ru_dismissed_by_' + k, 'the lamp flickers', frames=[40, 52], version='S1fix')['id']
    closure.settle(held, dis_else[b], 'dismissed', b, 'the contract plans a lamp that fails at frame 40')
    r = row_of(dis_else[b])
    assert r['kind'] == 'closed_other' and not (r['record'] or {}).get('closing'), (k, r)
lone = ruled('ru_bare', 'rule:check_made', run=bare)
(bare / 'tasks').rename(bare / 'tasks_away')
refused(lone, RULE % 'rule:check_made' + 'it names check_made, and the run has no task record at all (`tasks/`): nothing on record shows that a session was started', run=bare)
(bare / 'tasks_away').rename(bare / 'tasks')
refused(lone, RULE % 'rule:check_made' + 'it names check_made, and the run has no task of that name', run=bare)
seated(bare, 'check_made', kind='cmd')
assert row_of(lone, bare)['kind'] == 'closed_rule', row_of(lone, bare)

# the version a triage seat was SHOWN. The record of its question names the version whose pictures the seat was shown (`tag`, as the hook writes it), and
# the seat's look is a look at that version: its closing names that one, whatever the item carries (the name of the stage that raised it, as real ledgers
# do; nothing; an older version; the version that goes on, where the item was raised again since), and the ONE rule holds it to what goes on. A record
# that names none, or names something that is no word: the item's own version, as before. (STAND-IN records, in the form closure.py writes them.)
shown = tmp / 'shown'
shown.mkdir()
stage_rec(shown / 'stage' / '5-fix.json', dict(shots=dict(S1=dict(version='S1fix', dir=str(shown / 'lock_S1fix' / 'work' / 'out'))), sessions=dict(fix_S1='the fix session')))
seated(shown, 'fix_S1', form=())
seated(shown, *['triage_sh_%s' % x for x in 'abcdefghijklmn'])


def shown_to(key, seat, version, tag=None, where='end', name=None, answered=None):
    """A finding that a triage seat dismissed, and the record of that seat's question, which held it with a picture of its own: at the end of the scene
    (closure/end/) or before the lock (closure/<folder>/pre.json). tag: the version whose pictures the record says the seat was shown (None: it says none)."""
    shf = closure.add(shown, 'real', 'S1', key, 'the wall is flat', **({'version': version} if version else {}))['id']
    f = shown / 'closure' / 'end' / (seat + '.json') if where == 'end' else shown / 'closure' / where / 'pre.json'
    closure.write(f, dict(dict(name=name or seat, answered=answered or seat, ids={'F1': shf}, pictures=[['x.png', 'F1.png']]), **({} if tag is None else {'tag': tag})))
    closure.settle(shown, shf, 'dismissed', seat, 'as planned')
    return shf


sh = dict(stage=shown_to('sh_stage', 'triage_sh_a', 'integ', 'S1fix'),                       # the item carries the name of the stage that raised it
          bare=shown_to('sh_bare', 'triage_sh_b', None, 'S1fix'),                            # ... no version at all
          older=shown_to('sh_older', 'triage_sh_c', 'S1a', 'S1fix'),                         # ... an older version; the seat was shown what goes on
          pre=shown_to('sh_pre', 'triage_sh_d', 'S1a', 'S1fix', where='S1'),                 # ... the same by the record of the question before the lock
          since=shown_to('sh_since', 'triage_sh_e', 'S1fix', 'S1a'),                         # the item names what goes on; the seat was shown the older version
          since_pre=shown_to('sh_since_pre', 'triage_sh_f', 'S1fix', 'S1a', where='S2'),     # ... the same before the lock
          untold=shown_to('sh_untold', 'triage_sh_g', 'S1fix'),                              # the record names no version
          number=shown_to('sh_number', 'triage_sh_h', 'S1fix', 7),                           # a `tag` that is no word
          empty=shown_to('sh_empty', 'triage_sh_i', 'S1fix', ''),                            # ... and an empty one
          asked=shown_to('sh_asked', 'triage_sh_j', 'S1a', 'S1fix', name='triage_sh_j_ask'),          # the task of the question has another name than who answered
          named=shown_to('sh_named', 'triage_sh_k', 'S1a', 'S1fix', answered='triage_sh_k_again'),    # ... and the seat settled it under the task's name
          # two questions held the finding, each shown another version: the record of the seat that settled it is the one that is read
          two_first=shown_to('sh_two_first', 'triage_sh_l', 'S1a', 'S1fix'), two_last=shown_to('sh_two_last', 'triage_sh_n', 'S1a', 'S1fix'))
sh['theirs'] = shown_to('sh_theirs', 'triage_sh_m', 'S1fix', 'S1a')                           # (the other seat: it was shown S1a, settled this one of its own ...
closure.write(shown / 'closure' / 'end' / 'triage_sh_m.json', dict(name='triage_sh_m', answered='triage_sh_m', ids={'F1': sh['two_first'], 'F2': sh['two_last'], 'F3': sh['theirs']},
                                                                   pictures=[['x.png', 'F%d.png' % n_] for n_ in (1, 2, 3)], tag='S1a'))      # ... and its question held the two; its name
#                                                                                                                                               is after one settler's and before the other's)
# a finding the seat settled and none of its questions held: no version of that seat's other question is lent to it
sh['unheld'] = closure.add(shown, 'real', 'S1', 'sh_unheld', 'the wall is flat', version='S1a')['id']
closure.settle(shown, sh['unheld'], 'dismissed', 'triage_sh_a', 'as planned')
SH_OLD = 'asked of S1a; the version of S1 that goes on is S1fix, and nothing on record ties the two'
for shk in ('stage', 'bare', 'older', 'pre', 'untold', 'number', 'empty', 'asked', 'named', 'two_first', 'two_last'):
    shr = row_of(sh[shk], shown)
    assert shr['kind'] == 'one_seat_look' and shr['record']['closing']['asked_of']['version'] == 'S1fix' and shr['record']['closing']['lacks'] == [], (shk, shr)
for shk in ('since', 'since_pre', 'theirs'):
    refused(sh[shk], SH_OLD, run=shown)
    assert row_of(sh[shk], shown)['record']['was']['asked_of']['version'] == 'S1a', (shk, row_of(sh[shk], shown))
shr = row_of(sh['unheld'], shown)
assert shr['kind'] == 'single_seat' and shr['record']['closing']['lacks'] == [NO_QUESTION_OF] and shr['record']['closing']['asked_of']['version'] == 'S1a', shr
# a report writes each record with the version the seat was shown; with act the three that were asked of the older version, and the one no question held,
# are left with their reason and the others stay dismissed by their seat
sh_before = {r_['id']: r_['kind'] for r_ in closing.classify(shown)}
sh_d = closure.load(shown)
assert closing.enforce(shown, {'closure_standard': 'report'}, sh_d) == [] and {r_['id']: r_['kind'] for r_ in closing.classify(shown, sh_d)} == sh_before, 'a report changes no reading'
sh_got = {x['id']: x for x in sh_d['items']}
assert all(sh_got[sh[shk]]['closing']['asked_of']['version'] == 'S1fix' for shk in ('stage', 'bare', 'older', 'pre', 'asked', 'named', 'two_first', 'two_last')), sh_got[sh['stage']]
assert all(sh_got[sh[shk]]['was']['asked_of']['version'] == 'S1a' and sh_got[sh[shk]]['open_reason'] == {'class': 'unverified', 'detail': SH_OLD} for shk in ('since', 'since_pre', 'theirs')), \
    sh_got[sh['since']]
sh_moved = closing.enforce(shown, {'closure_standard': 'act'}, sh_d)
assert sorted(sh_moved) == sorted(sh[shk] for shk in ('since', 'since_pre', 'theirs', 'unheld')), sh_moved
sh_got = {x['id']: x for x in sh_d['items']}
assert all((sh_got[x]['state'], sh_got[x]['by']) == ('left', 'closure') for x in sh_moved) and all(
    sh_got[fid_]['state'] == 'dismissed' and sh_got[fid_]['by'].startswith('triage_sh_') for k_, fid_ in sh.items() if fid_ not in sh_moved), [sh_got[x] for x in sh_moved][:1]
assert {r_['id']: r_['kind'] for r_ in closing.classify(shown, sh_d) if r_['id'] not in sh_moved} == {k_: v_ for k_, v_ in sh_before.items() if k_ not in sh_moved}, 'what stood reads the same after it'
# planted changes, each seen by the rows above: the reader knows of no version a seat was shown (the item's own stands in, as before the reader's cure);
# the item's version is read first; the version of any question that held the finding, whoever's
was = planted(_seat_tags=lambda run: {})
assert row_of(sh['stage'], shown)['kind'] == 'note_not_followed' and row_of(sh['older'], shown)['kind'] == 'note_not_followed' and row_of(sh['since'], shown)['kind'] == 'one_seat_look', \
    'the plant is seen: a look at what goes on is not followed, and a look at an older version closes'
planted(**was)
sh_tags = closing._seat_tags
was = planted(_seat_tags=lambda run: {(n_, f_): 'S1fix' if f_ in (sh['since'], sh['theirs']) else v_ for (n_, f_), v_ in sh_tags(run).items()})
assert row_of(sh['since'], shown)['kind'] == 'one_seat_look' and row_of(sh['theirs'], shown)['kind'] == 'one_seat_look', 'the plant is seen: the item\'s version stood in for the one the seat was shown'
planted(**was)
was = planted(_seat_tags=lambda run: {(n_, f_): sorted(v2 for (n2, f2), v2 in sh_tags(run).items() if f2 == f_)[0] for (n_, f_) in sh_tags(run)})
assert row_of(sh['two_first'], shown)['kind'] == 'note_not_followed' and row_of(sh['two_last'], shown)['kind'] == 'note_not_followed', \
    'the plant is seen: the version another seat was shown stood in for the settler\'s'
planted(**was)
assert all(row_of(sh[shk], shown)['kind'] == sh_before[sh[shk]] for shk in sh), 'the plants are put back'

# the other way round: a seat the STAGE asked of that version did not say cured (a row beside its closing; its closing's own margin), and the picture
# seats say cured, both of them. Before this was built the picture seats' answer closed it and the stage's own seat was not heard. A closing of the
# stage's about another version says nothing of this one
OWN = 'two answers about one version: the seats that the stage of a round asked of S1fix (%s); the answer of the picture seats does not close it'
for k, cls, words in (('own_still', 'still', 'st_b says still there: not every seat that was asked says cured'), ('own_cannot', 'unverified', 'st_b says unverified: not every seat that was asked says cured'),
                      ('own_against', 'unverified', 'its own margin counts 1 against'), ('own_one_still', 'still', 'st_a says still there: not every seat that was asked says cured')):
    r = row_of(sx[k])
    assert r['kind'] == 'note_not_followed' and r['record']['open_reason'] == {'class': cls, 'detail': OWN % words} and r['record']['was']['by'] == ['vs_a', 'vs_b'], (k, r)
r = row_of(sx['own_older'])
assert r['kind'] == 'closed_evidence' and r['record']['closing']['by'] == ['vs_a', 'vs_b'] and 'picture_seats' not in r['record'], r

# a report changes no reading and writes each record; with act what does not stand is left by the standard with its reason, and what stands stays
before = {r['id']: r['kind'] for r in closing.classify(held)}
d = closure.load(held)
assert closing.enforce(held, {'closure_standard': 'report'}, d) == [] and {r['id']: r['kind'] for r in closing.classify(held, d)} == before, 'a report changes no reading'
got = {x['id']: x for x in d['items']}
assert got[v['two']]['closing']['by'] == ['vs_a', 'vs_b'] and got[v['two']]['not_checked'] == closing.NOT_READ and got[v['ghosts']]['open_reason']['class'] == 'unverified' \
    and got[v['ghosts']]['was']['by'] == ['vs_ghost_a', 'vs_ghost_b'] and got[u['check']]['no_closing']['by'] == 'rule:crossing' and 'was' not in got[u['check']], (got[v['ghosts']], got[u['check']])
# (the closing that the stage of a round wrote on its first question stays as that stage wrote it, byte for byte: the reader writes over no closing it did
# not write. What the record of `verify` beside it came to is beside it, `picture_seats`: cured too, or not followed with its lack; where the item carries
# no closing of a writer's, the record that was read is written as before)
assert all(got[sx[k]]['closing'] == STAGE and [x['name'] for x in got[sx[k]]['evidence']['votes']] == ['st_a', 'st_b'] and got[sx[k]]['not_checked'] == closing.NOT_READ
           and got[sx[k]]['picture_seats']['seats'] == names for k, names in (('good', ['vs_a', 'vs_b']), ('one', ['vs_a']))) \
    and all(got[sx[k]]['closing'] == STAGE and got[sx[k]]['picture_seats']['outcome'] == 'not followed' and 'no_closing' not in got[sx[k]] and got[sx[k]]['state'] == 'note'
            for k in ('twice', 'none', 'noname', 'words', 'ghosts', 'prog', 'open')), got[sx['twice']]
assert got[sx['stage_one']]['closing']['by'] == ['st_a'] and 'picture_seats' not in got[sx['stage_one']] and got[sx['still']]['no_closing'] == STAGE and got[sx['still']]['state'] == 'note', got[sx['stage_one']]
# an item that carries a closing somebody else wrote (a rule's, by intake) and is read from the answer of the seats of closure_verify: the writer's closing
# stays as it was written, and the reader's own reading is beside it in a field of its own (`read_as`). (The reader wrote its reading over that closing before.)
assert got[v['beside']]['closing']['by'] == 'rule:crossing' and got[v['beside']]['closing']['evidence'] == ['compose/shots/S1fix/S1.json'] \
    and got[v['beside']][closing.READ_AS]['by'] == ['vs_a', 'vs_b'] and closing.READ not in got[v['beside']] and got[own['rule']]['closing']['by'] == 'rule:crossing', got[v['beside']]
moved = closing.enforce(held, {'closure_standard': 'act'}, d)
kept = [v[k] for k in ('two', 'one', 'sched', 'beside')] + [ow['seats']] + [sx['good'], sx['one'], sx['stage_one'], sx['stage_one_one'], sx['own_older'], u['made']] + [sx[k] for k in ('twice', 'none', 'noname', 'words', 'ghosts', 'prog', 'open')] + list(own.values()) + list(tasked.values()) + list(tasked2.values()) + [dis]
assert sorted(moved) == sorted(set(before) - set(kept) - set(dis_else.values())), (sorted(set(moved) ^ (set(before) - set(kept) - set(dis_else.values()))))
got = {x['id']: x for x in d['items']}
assert all((got[x]['state'], got[x]['by']) == ('left', 'closure') and got[x]['open_reason']['class'] in ('unverified', 'still') for x in moved), [got[x] for x in moved][:2]
assert [got[x]['state'] for x in kept] == ['note'] * 4 + ['repair'] + ['note'] * (len(kept) - 6) + ['dismissed'] and got[u['still']]['open_reason']['class'] == 'still', [got[x]['state'] for x in kept]
assert all((got[fid]['state'], got[fid]['by']) == ('dismissed', b) and 'closing' not in got[fid] for b, fid in dis_else.items()), 'a settlement the standard does not read stays as it was settled'
assert {r['id']: r['kind'] for r in closing.classify(held, d) if r['id'] in kept} == {k: before[k] for k in kept}, 'what stood reads the same after it'
# planted changes, each seen by the rows above: the run's records of the seats of closure_verify are not read; a rule's closing is taken at its word on
# every note; a name is added to the list of the scheduler's own rules; the list is empty (ONE list: the notes and the dismissal move together)
was = planted(verify_seats=lambda run, votes: None)
assert row_of(v['ghosts'])['kind'] == 'closed_evidence' and row_of(ow['ghosts'])['kind'] == 'closed_evidence' and row_of(lone, bare)['kind'] == 'closed_rule', 'the plant is seen: names nobody was started under closed it'
assert row_of(sx['twice'])['record']['picture_seats']['outcome'] == 'cured' and row_of(sx['none'])['record']['picture_seats']['outcome'] == 'cured', \
    'the plant is seen: two votes of one seat, and no vote, stand beside the stage\'s closing as "cured too"'
planted(**was)
# ... the stage's own closing is never read where the record says cured (as before this was built): one answer of the record stands in front of the stage's two
was = planted(stage_asked=lambda it: False)
r = row_of(sx['one'])
assert r['kind'] == 'one_seat_check' and r['record']['closing']['by'] == ['vs_a'] and row_of(sx['good'])['record']['closing']['by'] == ['vs_a', 'vs_b'] and 'picture_seats' not in r['record'], \
    'the plant is seen: the record\'s one answer is the closing again'
assert row_of(sx['own_still'])['kind'] == 'closed_evidence', 'the plant is seen: the stage\'s own seat that found it still there is not heard'
planted(**was)
was = planted(own_against=lambda it, of: None)
assert [row_of(sx[k])['kind'] for k in ('own_still', 'own_cannot', 'own_against', 'own_one_still')] == ['closed_evidence'] * 4, 'the plant is seen: the picture seats closed it against the stage\'s own seat'
planted(**was)
was = planted(rule_task=lambda run, c, by=None: None)
assert [row_of(i)['kind'] for i in (u['check'], u['empty'], u['seat'], worded['intake'], worded['seat'], seat_s['round'], never)] == ['closed_rule'] * 7, \
    'the plant is seen: a rule\'s closing that names no program\'s task of the run closed a note'
planted(**was)
was = planted(no_program=lambda t, made=None: None)
assert [row_of(i)['kind'] for i in (u['seat'], u['maker'], u['work'], u['nokind'], seat_s['intake'], seat_s['seat'])] == ['closed_rule'] * 6, \
    'the plant is seen: a seat\'s session, a session that made a version and a task with no kind stood behind a rule\'s closing on a note'
planted(**was)
was = planted(OWN_RULES=closing.OWN_RULES + ('intake', 'reopen'))
assert [row_of(i)['kind'] for i in (worded['intake'], seat_s['intake'], u['check'], u['seat'])] == ['closed_rule'] * 4 and row_of(worded['seat'])['kind'] == 'note_not_followed', \
    'the plant is seen: a name added to the list closes its notes on a rule\'s word'
planted(**was)
was = planted(OWN_RULES=())
assert [row_of(own[k])['kind'] for k in was['OWN_RULES']] == ['note_not_followed'] * 5 and row_of(dis)['kind'] == 'closed_other', 'the plant is seen, and it is ONE list: the notes and the dismissal move together'
planted(**was)
assert row_of(v['ghosts'])['kind'] == 'note_not_followed' and row_of(u['check'])['kind'] == 'note_not_followed' and row_of(own['rule'])['kind'] == 'closed_rule' and row_of(dis)['kind'] == 'closed_rule'
print('two more paths held against the run\'s own records: a closing that is read from the answer of the seats of closure_verify alone (a note, an owner\'s repair\n'
      '  seen cured in the version that goes on, a round\'s note that also carries a closing of the stage\'s own seats) stands only where each seat it counts is a\n'
      '  judging seat of the run that ended with its question, at least one answer and one for each seat, and says what is not checked; a rule\'s closing on a\n'
      '  note stands as it was written where one of the scheduler\'s own rules settled the note (one list, the one a rule\'s dismissal is read by), and on every\n'
      '  other note only where the name after "rule:" is a program\'s task of the run that ended with a report (not a check named in words, not a name that\n'
      '  never ran, not a seat\'s session, not a session that made a version); with act what does not stand is left with its reason;\n'
      '  the gate is the one list and no other name: a note by `notmade`, by `owner`, by `sched` and by a name made when this test started is held like every\n'
      '  other; a session of kind `codex` and a task of a kind made when this test started are no program\'s; a dismissal with no closing by `intake`, by\n'
      '  `notmade` and by the made name is no rule\'s closing (counted as closed by something the standard does not read);\n'
      '  a triage seat\'s closing names the version whose pictures the record of its own question says it was shown, whatever version the item carries, and is\n'
      '  held to what goes on by that (11 looks at what goes on stand, 3 at an older version are not followed; a record that names none: the item\'s own)', flush=True)

# ---------------------------------------------------------------- a second reading is the first one
twice = tmp / 'read_twice'
twice.mkdir()
hands_on(twice, S1='S1fix')                             # S1fix goes on
closure.add(twice, 'targets', 'S1', 'lamp', 'the lamp is not visible where the contract says', frames=[10, 20])
closure.settle(twice, 'targets:S1:lamp', 'note', 'triage_S1', 'for the author', after='cured', after_version='S1fix')
closure.add(twice, 'review', 'S1', 'motion1', 'the cup leaves the table late')
closure.settle(twice, 'review:S1:motion1', 'left', 'sched', 'the data is fixed since stage 2: no later session may move what the data moves')
closure.add(twice, 'review', 'S1', 'motion2', 'the lid drifts')
closure.settle(twice, 'review:S1:motion2', 'left', 'sched', 'the data is fixed since stage 2: no later session may move what the data moves',
               label=dict(claim='upstream', check=dict(verdict='upheld', needs=['data#ch:lid'], reach='data', seat='label_S1')))
d = closure.load(twice)
read = lambda: {r['id']: r['kind'] for r in closing.classify(twice, d)}  # noqa: E731
one = read()
assert one == {'targets:S1:lamp': 'closed_rule', 'review:S1:motion1': 'label_unchecked', 'review:S1:motion2': 'open_reason'}, one
assert closing.enforce(twice, {'closure_standard': 'report'}, d) == [] and read() == one, 'the records a report writes do not change what the items are read as'
assert next(x for x in d['items'] if x['id'] == 'review:S1:motion1')['open_reason']['class'] == 'unverified'
print('read twice: a report writes the records, and the second reading is the first (a label nobody confirmed stays one; a label a seat upheld is a reason)', flush=True)
# ---------------------------------------------------------------- a finding that states its measurement closes on a measurement
# A finding that carries `measured_on` (what was measured of each version's file; no program of this tree writes it: the items are stand-ins laid through
# the ledger's door) closes only on a measurement of the version that goes on that no longer finds it: the report of a rule made of that version, where the
# item states no measurement of that version with the finding. An answer of seats about pictures does not stand in for it, whoever gave it: the picture
# seats of closure_verify, one seat or two, or the seats the stage of a round asked itself. The answer stays on the item, the record keeps it (`was`) and
# the reason says what is owed. The door's side (what closure_verify writes without the standard) is closing_label, section 12. A ledger of its own.
meas = tmp / 'meas'
meas.mkdir()
stage_rec(meas / 'stage' / '5-fix.json', dict(shots=dict(S1=dict(version='S1fix', dir=str(meas / 'lock_S1fix' / 'work' / 'out'))), sessions=dict(fix_S1='the fix session')))
seated(meas, 'fix_S1', form=())
seated(meas, 'vs_a', 'vs_b', 'st_a', 'st_b', 'st_c')
seated(meas, 'check_made', kind='cmd')
M_OLD, M_NOW = dict(amount=3, unit='mm', nth=1, assembly='a' * 64), dict(amount=2, unit='mm', nth=2)


def ms_stage(key, *names, said=('cured', 'cured'), on='S1fix', by='reopen', rows=None, seen_on=None, **more):
    """A note with a closing of the seats st_a and st_b, as the first question of a round's stage writes it (asked of `on`; rows: its answer rows, default
    one for each of the two with what `said` says), and the answer of the picture seats `names` about the version that goes on (seen_on: given on the
    pictures of that earlier version). by: who settled the note."""
    fid = closure.add(meas, 'review', 'S1', key, 'the cup leaves the table too late', frames=[80, 96])['id']
    closure.settle(meas, fid, 'note', by, 'the first question of the round\'s stage', after='cured', after_version='S1fix',
                   closing=dict(question=QV, asked_of=dict(version=on), by=['st_a', 'st_b'], answer='cured', margin=dict(asked=2, cured=2, flip=1)),
                   evidence=dict(votes=rows if rows is not None else [dict(name=n, answer=a) for n, a in zip(('st_a', 'st_b'), said)]),
                   verify=dict(dict(version='S1fix', before='S1a', outcome='cured', question=QV, votes=[dict(name=n, outcome='cured', reason='seen') for n in names]),
                               **({'seen_on': seen_on, 'pictures': ['p' * 64]} if seen_on else {})), **more)
    return fid


PICS = dict(version='S1fix', outcome='cured', question=QV, votes=[dict(name='vs_a', outcome='cured', reason='seen'), dict(name='vs_b', outcome='cured', reason='seen')])
ms = dict(plain=seen_cured('ms_plain', 'vs_a', 'vs_b', run=meas), null=seen_cured('ms_null', 'vs_a', 'vs_b', run=meas, measured_on=None),
          two=seen_cured('ms_two', 'vs_a', 'vs_b', run=meas, measured_on={'lock_S1a': M_OLD}), one=seen_cured('ms_one', 'vs_a', run=meas, measured_on={'lock_S1a': M_OLD}),
          none=seen_cured('ms_none', 'vs_a', 'vs_b', run=meas, measured_on={}), word=seen_cured('ms_word', 'vs_a', 'vs_b', run=meas, measured_on='measured'),
          two_entry=seen_cured('ms_two_entry', 'vs_a', 'vs_b', run=meas, measured_on={'lock_S1a': M_OLD, 'lock_S1fix': M_NOW}),
          one_entry=seen_cured('ms_one_entry', 'vs_a', run=meas, measured_on={'lock_S1a': M_OLD, 'S1fix': M_NOW}),
          rule=ruled('ms_rule', 'rule:check_made', run=meas, measured_on={'lock_S1a': M_OLD}), rule_plain=ruled('ms_rule_plain', 'rule:check_made', run=meas),
          rule_seats=ruled('ms_rule_seats', 'rule:check_made', run=meas, measured_on={'lock_S1a': M_OLD}, verify=PICS),
          rule_entry=ruled('ms_rule_entry', 'rule:check_made', run=meas, measured_on={'lock_S1a': M_OLD, 'lock_S1fix': M_NOW}),
          rule_null=ruled('ms_rule_null', 'rule:check_made', run=meas, measured_on={'S1fix': None}), rule_empty=ruled('ms_rule_empty', 'rule:check_made', run=meas, measured_on={'lock_S1fix': {}}),
          stage_plain=ms_stage('ms_stage_plain', 'vs_a'), stage=ms_stage('ms_stage', 'vs_a', measured_on={'lock_S1a': M_OLD}),
          stage_seen=ms_stage('ms_stage_seen', 'vs_a', 'vs_b', seen_on='S1a', measured_on={'lock_S1a': M_OLD}),
          stage_entry=ms_stage('ms_stage_entry', 'vs_a', measured_on={'lock_S1a': M_OLD, 'lock_S1fix': M_NOW}))
OWED_BY = closing.OWED + ' (S1fix): cured on S1fix by %s; that answer is kept and does not close a finding that states its measurement (`measured_on`). Owed: a measurement of that ' \
    'version that no longer finds it (a rule\'s report made of it)'
MEAS_STILL = 'cured on S1fix by %s; the item itself states the finding as measured of that version (`measured_on.%s`): an answer does not stand against the measurement of the same version'
mrow = lambda k: row_of(ms[k], meas)  # noqa: E731
# the controls: nothing measured, and a field that is None
assert [mrow(k)['kind'] for k in ('plain', 'null', 'rule_plain', 'stage_plain')] == ['closed_evidence', 'closed_evidence', 'closed_rule', 'closed_evidence'], [mrow(k) for k in ('plain', 'null')]
# measured, no measurement of the version that goes on, and seats said cured: open, with what is owed; the answer is kept. Two picture seats, one, a table
# with no entry at all, a word in place of a table; and the two seats of a round's stage, with one picture seat beside and where the picture seats' answer
# was seen on a version that was measured with the finding (before: closed on the stage's two, the refused answer beside as "saw it cured too")
for k, names in (('two', 'vs_a, vs_b'), ('one', 'vs_a'), ('none', 'vs_a, vs_b'), ('word', 'vs_a, vs_b'), ('stage', 'st_a, st_b'), ('stage_seen', 'st_a, st_b')):
    r = mrow(k)
    assert r['kind'] == 'note_not_followed' and r['record']['open_reason'] == {'class': 'unverified', 'detail': OWED_BY % names} and r['record']['was']['by'] == names.split(', ') \
        and r['record']['was']['answer'] == 'cured', (k, r)
# measured, and the report of a rule made of the version that goes on, no measurement of that version with the finding: closed on the measurement, with the
# picture seats' answer on the item or without it (their answer is not what closes it, and it is not read in front of the report)
for k in ('rule', 'rule_seats'):
    r = mrow(k)
    assert r['kind'] == 'closed_rule' and r['record']['closing']['by'] == 'rule:check_made' and r['record']['closing']['asked_of']['version'] == 'S1fix', (k, r)
# measured of the version that goes on with the finding: still there, whoever says cured: two seats, ONE seat, a rule's report, the stage of a round; and
# an entry that is None or empty is an entry (the version was measured with the finding)
for k, names, under in (('two_entry', 'vs_a, vs_b', 'lock_S1fix'), ('one_entry', 'vs_a', 'S1fix'), ('rule_entry', 'rule:check_made', 'lock_S1fix'), ('rule_null', 'rule:check_made', 'S1fix'),
                        ('rule_empty', 'rule:check_made', 'lock_S1fix'), ('stage_entry', 'st_a, st_b', 'lock_S1fix')):
    r = mrow(k)
    assert r['kind'] == 'note_not_followed' and r['record']['open_reason'] == {'class': 'still', 'detail': MEAS_STILL % (names, under)}, (k, r)
# planted changes, seen by the rows above: the seats' answer closes a measured finding; only a closing of many is held; the stage's and a rule's are let through
was = planted(measured_owed=lambda *a: None)
assert [mrow(k)['kind'] for k in ('two', 'one', 'none', 'word', 'stage', 'stage_seen')] == ['closed_evidence', 'one_seat_check', 'closed_evidence', 'closed_evidence', 'closed_evidence',
                                                                                          'closed_evidence'], 'the plant is seen: seats close a finding that states its measurement'
planted(**was)
was = planted(measured_there=lambda *a: None)
assert [mrow(k)['kind'] for k in ('rule_entry', 'rule_null', 'rule_empty')] == ['closed_rule'] * 3 and mrow('one_entry')['record']['open_reason']['class'] == 'unverified', \
    'the plant is seen: a rule\'s report closes against the measurement of its own version'
planted(**was)
# a report changes no reading; with act the ten that are no closing are left by the standard with their reason, and what stands stays as it was settled
before = {r['id']: r['kind'] for r in closing.classify(meas)}
d = closure.load(meas)
assert closing.enforce(meas, {'closure_standard': 'report'}, d) == [] and {r['id']: r['kind'] for r in closing.classify(meas, d)} == before, 'a report changes no reading'
with closure.ledger(meas) as d:
    moved = closing.enforce(meas, {'closure_standard': 'act'}, d)
its = {x['id']: x for x in closure.load(meas)['items']}
gone_ = [ms[k] for k in ('two', 'one', 'none', 'word', 'stage', 'stage_seen', 'two_entry', 'one_entry', 'rule_entry', 'rule_null', 'rule_empty', 'stage_entry')]
assert sorted(moved) == sorted(gone_) and all(its[f]['state'] == 'left' and its[f]['by'] == 'closure' for f in gone_) \
    and its[ms['two']]['open_reason'] == {'class': 'unverified', 'detail': OWED_BY % 'vs_a, vs_b'} and its[ms['two']]['verify']['outcome'] == 'cured' \
    and all(its[ms[k]]['state'] == 'note' for k in ('plain', 'null', 'rule', 'rule_seats', 'rule_plain', 'stage_plain')), sorted(moved)
print('a finding that states its measurement closes on a measurement only: a rule\'s report of the version that goes on closes it; an answer of seats about pictures '
      '(two, one, the stage\'s own) is kept and is no closing, with what is owed; an entry for that version keeps it, whoever says cured', flush=True)

# rows that five planted changes of a verifier passed without (the stage's own closing, section (3) above), on items of which nothing is measured
fe = dict(by_intake=ms_stage('fe_by_intake', 'vs_a', by='intake'), by_triage=ms_stage('fe_by_triage', 'vs_a', by='triage_S1'),
          lock_one=ms_stage('fe_lock_one', 'vs_a', on='lock_S1fix'), lock_two=ms_stage('fe_lock_two', 'vs_a', 'vs_b', on='lock_S1fix'),
          seen_still=ms_stage('fe_seen_still', 'vs_a', 'vs_b', said=('cured', 'still there'), on='S1a', seen_on='S1a'),
          seen_cured=ms_stage('fe_seen_cured', 'vs_a', 'vs_b', on='S1a', seen_on='S1a'),
          third=ms_stage('fe_third', 'vs_a', 'vs_b', rows=[dict(name='st_a', answer='cured'), dict(name='st_b', answer='cured'), dict(name='st_c', answer='still there')]))
frow = lambda k: row_of(fe[k], meas)  # noqa: E731
# a closing of seats on a note that another name than the stage of a round settled is not that stage's own: the answer of the picture seats is what is read
for k in ('by_intake', 'by_triage'):
    r = frow(k)
    assert r['kind'] == 'one_seat_check' and r['record']['closing']['by'] == ['vs_a'] and 'picture_seats' not in r['record'], (k, r)
# the stage's closing stands in front only where it was asked of the version that goes on: one that names the lock's folder is not
r = frow('lock_one')
assert r['kind'] == 'one_seat_check' and r['record']['closing']['by'] == ['vs_a'] and 'picture_seats' not in r['record'], r
r = frow('lock_two')
assert r['kind'] == 'closed_evidence' and r['record']['closing']['by'] == ['vs_a', 'vs_b'] and 'picture_seats' not in r['record'], r
# a seat of the stage's that found it still there is heard also where it was asked of the version the picture seats' answer was SEEN ON
r = frow('seen_still')
assert r['kind'] == 'note_not_followed' and r['record']['open_reason'] == {'class': 'still', 'detail': (
    'two answers about one version: the seats that the stage of a round asked of S1a (st_b says still there: not every seat that was asked says cured); the answer of the picture '
    'seats does not close it')} and r['record']['was']['by'] == ['vs_a', 'vs_b'], r
assert frow('seen_cured')['kind'] == 'closed_evidence', frow('seen_cured')
# every answer row beside the stage's closing is heard, also one of a seat the closing does not name
r = frow('third')
assert r['kind'] == 'note_not_followed' and r['record']['open_reason']['class'] == 'still' and 'st_c says still there' in r['record']['open_reason']['detail'], r
# ---------------------------------------------------------------- a settlement that did not run is no pass
# The scheduler's hook guards the settlement at the end of the scene (closure.Closure.end): an error in it is logged, the step is left out and the scene goes
# on: nothing is settled, nothing is enforced, and the delivery names nothing that stays open. With the standard acting the scene is HELD as not settled
# (closing.hold): the delivery says so, a record says so, the ledger is as the error left it, and a later start settles it. With "report" the reading of this
# module must not take the scene's own close away. Without the key the hook is what it was. The rows play the hook itself, as the scheduler calls it.
import shutil     # noqa: E402
import time       # noqa: E402
import deliver    # noqa: E402

said = []
hook = lambda r, **cfg: closure.Closure(dict(CFG=dict(dict(fix_min=10, closure='act'), **cfg), RUN=str(r), SCENE_LINE='A room.',  # noqa: E731
                                             log=lambda *a: said.append(' '.join(map(str, a)))))
ACT_STD, FX = dict(closure_standard='act'), dict(shots={})
LISTED = ' The findings are listed in closure/end/held.json (`not_settled`).'
held_file = lambda r: r / 'closure' / 'end' / closing.HELD  # noqa: E731
lacks = lambda r: rd(r / 'film' / 'delivery.json')['lacks'] if (r / 'film' / 'delivery.json').is_file() else None  # noqa: E731
states = lambda r: {x['id']: (x['state'], x.get('by')) for x in closure.load(r)['items']}  # noqa: E731
real_time = time.time


def boom(*a, **k):
    raise RuntimeError('boom')


ROUND_WROTE, count = closing.round_wrote, {'n': 0}


def third(it):
    """closing.round_wrote, and the third item it is asked about raises: two items have their records by then."""
    count['n'] += 1
    if count['n'] == 3:
        raise RuntimeError('boom')
    return ROUND_WROTE(it)


def play(r, plant=None, frozen=False, **cfg):
    """One call of the hook at the end of the scene `r`, with `plant` ({(module, name): stand-in}) in place while it runs. frozen: every clock reads the same
    (two scenes are then compared byte for byte). Returns (what the hook returned or the error it raised, the lines it logged)."""
    del said[:]
    was = {k: getattr(k[0], k[1]) for k in (plant or {})}
    for k, v in (plant or {}).items():
        setattr(k[0], k[1], v)
    if frozen:
        time.time = lambda: 1700000000.0
    try:
        out = hook(r, **cfg).end(FX)
    except Exception as e:                           # noqa: BLE001  (what the hook lets through is part of the row)
        out = e
    finally:
        time.time = real_time
        for k, v in was.items():
            setattr(k[0], k[1], v)
    return out, list(said)


# the scene before its settlement: a journal, and six findings as the stages left them
stood = tmp / 'unsettled'
stood.mkdir()
stage_rec(stood / 'stage' / '5-fix.json', dict(shots=dict(S1=dict(version='S1fix', dir=str(stood / 'lock_S1fix' / 'work' / 'out'))), sessions=dict(fix_S1='the fix session')))
seated(stood, 'fix_S1', form=())
seated(stood, 'oc_a', 'oc_b')
QH = 'Does the lamp stand on the table?'
hid = {}
hid['ghost'] = closure.add(stood, 'real', 'S1', 'wall', 'the wall is flat', version='S1fix')['id']
closure.settle(stood, hid['ghost'], 'dismissed', 'triage_S9', 'as planned')          # a seat that is no task of the run
hid['seen'] = closure.add(stood, 'real', 'S1', 'floor', 'the floor is flat', version='S1fix')['id']
closure.settle(stood, hid['seen'], 'dismissed', 'triage_S1', 'as planned')
triaged(stood, 'triage_S1', hid['seen'])                                             # a seat of the run, and its question held the finding
hid['open'] = closure.add(stood, 'review', 'S1', 'late', 'the cup leaves the table late')['id']
hid['left'] = closure.add(stood, 'review', 'S1', 'lid', 'the lid drifts')['id']
closure.settle(stood, hid['left'], 'left', 'sched', 'the data is fixed since stage 2: no later session may move what the data moves')
for key, votes in (('two', [dict(name='oc_a', answer=dict(outcome='cured')), dict(name='oc_b', answer=dict(outcome='cured'))]),
                   ('noname', [dict(name='oc_a', answer=dict(outcome='cured')), dict(answer=dict(outcome='cured'))]),      # a vote that names no seat
                   ('words', ['cured', 'cured'])):                                                                         # votes that are words, not records
    hid[key] = closure.add(stood, 'election', 'S1', key, 'the lamp floats above the table', frames=[80, 96], question=QH, version='S1fix')['id']
    closure.settle(stood, hid[key], 'repair', 'owner', 'confirmed on S1fix', owner_checks=[dict(votes=votes)])
BEFORE = (stood / 'findings.json').read_bytes()


def fresh(name, **edit):
    r = tmp / name
    shutil.copytree(stood, r)
    return r


# 1. the settlement runs. Both kinds of record that once raised inside it (a vote with no name, votes that are words) are read: no closing, each with its reason
r = fresh('settled')
out, lines = play(r, frozen=True, **ACT_STD)
assert isinstance(out, dict) and 'held' not in out and not held_file(r).exists() and lacks(r) is None and not [x for x in lines if 'HELD' in x or 'left out' in x], \
    'the settlement of a scene whose owner\'s checks hold a vote with no name and votes that are words runs to its end: %s' % ((out if not isinstance(out, dict) else out.get('held'), lines),)
g = {x['id']: x for x in closure.load(r)['items']}
assert (r / 'closure' / 'end' / 'done.json').is_file() and closure.load(r).get('closed') and out['tally']['open'] == 0, out['tally']
assert g[hid['ghost']]['state'] == 'left' and g[hid['ghost']]['by'] == 'closure' and g[hid['ghost']]['open_reason']['class'] == 'unexamined', g[hid['ghost']]
assert g[hid['seen']]['state'] == 'dismissed' and g[hid['two']]['state'] == 'repair' and g[hid['two']]['closing']['by'] == ['oc_a', 'oc_b'], (g[hid['seen']], g[hid['two']])
assert g[hid['noname']]['state'] == 'left' and g[hid['noname']]['open_reason'] == {'class': 'unverified', 'detail': (
    'the votes of its owner\'s check are not one for each seat (oc_a, a vote with no name): one seat is one answer')}, g[hid['noname']]
assert g[hid['words']]['state'] == 'left' and g[hid['words']]['open_reason'] == {'class': 'unverified', 'detail': '0 of the 2 seats that were asked say cured'}, g[hid['words']]
assert g[hid['open']]['state'] == 'left' and g[hid['open']]['why'] == 'it belongs to no delivered shot of this scene', g[hid['open']]
SETTLED = (r / 'findings.json').read_bytes()

# 2. the settlement raises, and the standard acts: the scene is HELD. Five errors: a record the reader does not know (the owner's checks are a word: raised by
#    the standard's own reading, with no stand-in), a raise of the test's inside the standard's reading, one after two items have their records, one inside the
#    count alone (every item has its record then, and none is written: the close is one write), and one inside the scene's own part of the settlement
word = fresh('held_word')
with closure.ledger(word) as d:
    next(x for x in d['items'] if x['id'] == hid['two'])['owner_checks'] = ['a word']
for name, r, plant, err, place in (('a record the reader does not know', word, None, 'AttributeError("\'str\' object has no attribute \'get\'")', 'closing.py:'),
                                    ('a raise inside the standard\'s reading', fresh('held_mine'), {(closing, 'classify'): boom}, "RuntimeError('boom')", 'closing_standard.py:'),
                                    ('a raise after two items have their records', fresh('held_mid'), {(closing, 'round_wrote'): third}, "RuntimeError('boom')", 'closing_standard.py:'),
                                    ('a raise inside the count alone', fresh('held_count'), {(closing, 'standard'): boom}, "RuntimeError('boom')", 'closing_standard.py:'),
                                    ('a raise inside the scene\'s own part', fresh('held_base'), {(closure, 'take_in'): boom}, "RuntimeError('boom')", 'closing_standard.py:')):
    was, ids, count['n'] = (r / 'findings.json').read_bytes(), sorted(states(r)), 0
    out, lines = play(r, plant, **ACT_STD)
    assert isinstance(out, dict) and out.get('held'), '%s: with the standard acting the hook returns the hold, not None and not a summary: %s' % (name, out)
    assert out['held']['error'] == err and str(out['held']['where']).startswith(place) and out['mode'] == 'act', (name, out['held'])
    # the ledger: as the error left it. Not closed, no state changed, no record written; and no word that the scene has ended
    assert (r / 'findings.json').read_bytes() == was and not closure.load(r).get('closed') and not (r / 'closure' / 'end' / 'done.json').exists(), name
    # what the scheduler is handed: EVERY finding, the left ones with their reasons first, then the open ones, then those the ledger carries as settled
    got = [(x['id'], x['state']) for x in out['left']]
    assert sorted(i for i, _ in got) == ids and [st for _, st in got] == sorted((st for _, st in got), key=lambda st: 0 if st == 'left' else 1 if st == 'open' else 2), got
    why = {x['id']: x['why'] for x in out['left']}
    assert why[hid['left']] == 'the data is fixed since stage 2: no later session may move what the data moves' and why[hid['open']] == 'the settlement at the end of the scene did not run' \
        and why[hid['ghost']] == 'the settlement at the end of the scene did not run: it is carried as dismissed by triage_S9, and the closing standard did not read it', why
    assert out['tally']['items'] == len(ids) and out['tally']['open'] == 1 and out['tally']['dismissed'] == 2, out['tally']
    # the delivery: one sentence under its own key, with the error
    row = lacks(r) or {}
    assert sorted(row) == ['settlement'] and row['settlement']['what'] == 'the settlement at the end of the scene did not run: 7 finding(s) of the checks are not settled', row
    assert row['settlement']['error'] == err and row['settlement']['findings'] == 7 and row['settlement']['place'] == out['held']['where'] \
        and err in row['settlement']['why'] and 'the scene is held as not settled (2 dismissed, 1 left, 1 open, 3 repair)' in row['settlement']['why'], row
    # ... and, the record being written, where every finding is listed: the delivery's rows are cut to a length and cannot name them all
    assert row['settlement'].get('listed') == 'closure/end/held.json' and row['settlement']['why'].endswith(LISTED), row['settlement']
    # the record
    assert held_file(r).is_file(), '%s: the hold has no record' % name
    h = rd(held_file(r))
    assert h['times'] == 1 and h['first'] == h['at'] and h['error'] == err and h['where'] == out['held']['where'] and h['findings'] == 7 and sorted(h.get('not_settled') or []) == ids \
        and h['states'] == dict(dismissed=2, left=1, open=1, repair=3) and h['delivery'] is True and h['ledger'] is None and h['settled_before'] is None, h
    # (the place of the record is given under the run, in the words of the delivery's `listed`: a run folder that is moved reads the same)
    assert out['held']['record'] == 'closure/end/held.json' == row['settlement']['listed'] and r / out['held']['record'] == held_file(r), out['held']
    # the REPORT of the held scene (report.py asks closure.report): it says the hold before every count, with the place of the record, and is not lost to
    # the error that held the scene (the first of the five is a record the standard's reading raises on, every time it is read: before this was built
    # closure.report raised that error, and report.py with it; in the other four it gave the ledger's states and no word of the hold). The run's
    # config.json is the scheduler's: this test's hook is handed its config, so the row writes the file as a run has it, and takes it away again
    closure.write(r / 'config.json', dict(closure='act', **ACT_STD))
    try:
        rep = closure.report(r)
    except Exception as e:                           # noqa: BLE001  (the row is that there is none)
        rep = e
    assert isinstance(rep, dict), '%s: the report of a held scene raises: %r' % (name, rep)
    assert rep.get('held') == dict(at=h['at'], first=h['first'], times=1, error=err, where=out['held']['where'], findings=7, states=dict(dismissed=2, left=1, open=1, repair=3),
                                   ledger=None, record='closure/end/held.json'), (name, rep.get('held'))
    assert rep['tally'] == out['tally'] and [x['id'] for x in rep['left']] == [hid['left']] and rep['ended'] is False and sorted(rep) == ['ended', 'held', 'left', 'spent', 'tally'], (name, rep)
    rl = closure.report_lines(rep)
    assert rl[0] == ('HELD as not settled (closure_standard "act"): the settlement at the end of the scene did not run: %s (%s). 7 finding(s) of the checks are not settled '
                     '(2 dismissed, 1 left, 1 open, 3 repair); they are listed in closure/end/held.json (`not_settled`). The counts below are the states the ledger carries as it '
                     'stands: no finding was judged.' % (err, out['held']['where'])) and rl[1] == 'findings of the report-only checks: 7 (note 0, dismissed 2, explained 0, repair 3, left 1, open 1)' \
        and len([x for x in rl if 'HELD' in x]) == 1, rl[:2]
    # ... the key absent from the run's config, and no config at all: the report is the one without the key, value by value, and the record of the hold is not read
    closure.write(r / 'config.json', dict(closure='act'))
    off = closure.report(r)
    assert off == {k: v for k, v in rep.items() if k != 'held'} and closure.report_lines(off) == rl[1:], (name, off)
    (r / 'config.json').unlink()
    assert closure.report(r) == off and (r / 'findings.json').read_bytes() == was, name
    assert not set(h) & {'ids', 'pictures', 'answered', 'name', 'open'}, 'the record lies beside the records of the triage seats at the end, and is none: %s' % sorted(h)
    # the log: the hook's line as ever, and the line that the scene is held
    assert lines[0] == 'closure: the settlement at the end of the scene left out: ' + err and len(lines) == 2 and lines[1].startswith(
        'closure: the scene is HELD as not settled (closure_standard "act"): the settlement at the end of the scene did not run: 7 finding(s) of the checks are not settled ; at '
        + place) and lines[1].endswith('; the delivery says so ; the record is closure/end/held.json'), lines
# ... the report of a FILM whose scene is held names that scene's hold, before the counts, and the other scene's none
film_ = tmp / 'films' / 'held_film'
film_.mkdir(parents=True)
closure.write(film_ / 'config.json', dict(scene_runs=['../held_mine', '../settled'], **ACT_STD))
for n_ in ('held_mine', 'settled'):
    closure.write(tmp / n_ / 'config.json', dict(closure='act', **ACT_STD))
rep = closure.report(film_)
rl = closure.report_lines(rep)
assert sorted(rep['scenes']) == ['../held_mine', '../settled'] and rep['scenes']['../held_mine']['held']['record'] == 'closure/end/held.json' and 'held' not in rep['scenes']['../settled'] \
    and 'held' not in rep, rep['scenes']
assert rl[0].startswith('../held_mine HELD as not settled (closure_standard "act"): the settlement at the end of the scene did not run: RuntimeError(\'boom\') (closing_standard.py:') \
    and rl[1].startswith('findings of the report-only checks: 14 (') and len([x for x in rl if 'HELD' in x]) == 1, rl[:2]
# ... and a film that keeps a ledger of its own which the standard's reading raises on (the record of `held_word`): its report is made, the counts of the
# three ledgers together
shutil.copy(word / 'findings.json', film_ / 'findings.json')
try:
    rep = closure.report(film_)
except Exception as e:                               # noqa: BLE001  (the row is that there is none)
    rep = e
assert isinstance(rep, dict) and rep['tally']['items'] == 21 and rep['scenes']['../held_mine']['held']['times'] == 1, 'the report of a film is lost to a record of its own ledger: %r' % (rep,)
(film_ / 'findings.json').unlink()
# ... a run folder that was moved says the same of its hold, and the place it names is there
moved_ = Path(shutil.copytree(tmp / 'held_mine', tmp / 'films' / 'moved' / 'held_mine'))
assert closure.report(moved_)['held'] == closure.report(tmp / 'held_mine')['held'] and (moved_ / closure.report(moved_)['held']['record']).is_file(), closure.report(moved_)['held']
# ... a file under the hold's name that is no record of a hold (no file, a list, an empty record, a seat's record) is no hold
for text_ in (None, '[1, 2]', '{}', '{"ids": {"F1": "x"}, "name": "triage_S1", "times": "1"}', '{"error": "x"'):
    (held_file(moved_)).unlink()
    if text_ is not None:
        held_file(moved_).write_text(text_)
    assert closing.held_of(moved_) is None and 'held' not in closure.report(moved_), text_
    held_file(moved_).touch()
# a planted change, seen by the rows above: the report does not ask for the hold (as before this was built: the ledger's states and no word of the hold)
was = planted(held_of=lambda run: None)
assert 'held' not in closure.report(tmp / 'held_mine') and not [x for x in closure.report_lines(closure.report(film_)) if 'HELD' in x], 'the plant is seen: a held scene is reported as its ledger\'s states'
planted(**was)
assert closure.report(tmp / 'held_mine')['held']['times'] == 1
for n_ in ('held_mine', 'settled'):
    (tmp / n_ / 'config.json').unlink()
# ... the record lists EVERY finding, however many there are: 267 here (the delivery's own rows are cut to a length; this list is the place that is not)
r = fresh('held_many')
with closure.ledger(r) as d:
    one_ = next(x for x in d['items'] if x['id'] == hid['seen'])
    d['items'].extend(dict(one_, id='%s_%03d' % (one_['id'], k_)) for k_ in range(260))
out, lines = play(r, {(closing, 'classify'): boom}, **ACT_STD)
h = rd(held_file(r))
assert isinstance(out, dict) and out.get('held') and h['findings'] == 267 and len(h['not_settled']) == 267 == len(set(h['not_settled'])) == len(out['left']) \
    and sorted(h['not_settled']) == sorted(states(r)), (h.get('findings'), len(h.get('not_settled') or []))
# a changed question is not held: it stops the scene, as everywhere
r = fresh('held_question')
out, lines = play(r, {(closing, 'classify'): lambda *a, **k: (_ for _ in ()).throw(lib.QuestionChanged('another question'))}, **ACT_STD)
assert isinstance(out, lib.QuestionChanged) and not held_file(r).exists() and lacks(r) is None and not lines, (out, lines)
# a ledger that cannot be read: nothing can be listed, the hold stands all the same and says that
r = fresh('held_ledger')
(r / 'findings.json').write_text('{"version": 1, "items": [{"id": 3}]}')
out, lines = play(r, **ACT_STD)
assert out is None and lacks(r)['settlement']['what'] == 'the settlement at the end of the scene did not run: the ledger of the findings could not be read' \
    and 'findings' not in lacks(r)['settlement'] and rd(held_file(r))['ledger'].startswith('ValueError(') and rd(held_file(r))['findings'] == 0, (out, lacks(r), lines)
# ... and its report: not counted, as a ledger that cannot be read ever was, and HELD, with that word (the hold is not lost with the ledger)
closure.write(r / 'config.json', dict(closure='act', **ACT_STD))
rep = closure.report(r)
assert rep['tally'] == {} and rep['left'] == [] and rep['unreadable'].startswith('held_ledger: ') and rep['held']['ledger'] == rd(held_file(r))['ledger'] and rep['held']['findings'] == 0 \
    and rep['held']['record'] == 'closure/end/held.json', rep
rl = closure.report_lines(rep)
assert rl[0].startswith('HELD as not settled (closure_standard "act"): the settlement at the end of the scene did not run: ') and '. The ledger of the findings could not be read (ValueError(' in rl[0] \
    and rl[1].startswith('findings of the report-only checks: 0 (') and rl[2].startswith('    NOT COUNTED, a ledger that could not be read'), rl
closure.write(r / 'config.json', dict(closure='act'))
assert closure.report(r) == {k: v for k, v in rep.items() if k != 'held'}, 'without the key: the report of a ledger that cannot be read, as it ever was'
(r / 'config.json').unlink()
assert held_file(r).is_file() and closure.report(r) == {k: v for k, v in rep.items() if k != 'held'}, \
    'no config at all: the report of a ledger that cannot be read says no hold, as with the key absent (the record of the hold is there and is not read)'

# the records of the triage seats at the end lie in one folder with done.json and the record of a hold, and the standard reads that folder file by file:
# a file there that is no seat's record is passed over, not raised on (the first record of a hold carried a key of a seat's record, and the next start
# of the scene raised on it: a hold that held itself). Every kind of file that is no seat's record, beside one that is
r = fresh('end_folder')
endf = r / 'closure' / 'end'
for name, text in (('held.json', '{"ids": ["%s"], "pictures": "none", "name": "triage_S1"}' % hid['seen']), ('broken.json', '{"ids": '),
                   ('empty.json', ''), ('pairs.json', '{"ids": {"F1": ["a list"]}, "pictures": [["x.png"], "F1.png", 3], "name": ["a list"], "answered": 7}'),
                   ('done.json', '{"at": 1.0}'), ('was_held.json', '{"not_settled": ["%s"], "times": 2}' % hid['seen'])):
    (endf / name).write_text(text)
try:
    rows, raised = {x['id']: x for x in closing.classify(r)}, None
except Exception as e:                               # noqa: BLE001  (the row is that there is none)
    rows, raised = {}, repr(e)
assert raised is None, 'a file in closure/end/ that is no seat\'s record makes the standard\'s reading raise: %s' % raised
assert rows[hid['seen']]['kind'] == 'one_seat_look' and rows[hid['ghost']]['kind'] == 'single_seat', 'the seat\'s own record is read as before: %s' % rows[hid['seen']]
assert closing._seat_states(r) == {('triage_S1', hid['seen']): dict(load=1, own=1)}, closing._seat_states(r)
out, lines = play(r, **ACT_STD)                       # and the settlement of that scene runs
assert isinstance(out, dict) and 'held' not in out and not [x for x in lines if 'HELD' in x], (out if not isinstance(out, dict) else out.get('held'), lines)
# (a file there whose JSON is no object, a list or a word, is passed over by the standard's reading too; the scene's own reader of late answers, which is
# the reference's, raises on it: with the standard acting the scene is held and names that place, and without the key the hook logs it as it ever did)
r = fresh('end_folder_list')
(r / 'closure' / 'end' / 'list.json').write_text('[1, 2]')
(r / 'closure' / 'end' / 'word.json').write_text('"a word"')
assert closing._seat_states(r) == {('triage_S1', hid['seen']): dict(load=1, own=1)} and len(closing.classify(r)) == 7
out, lines = play(r, **ACT_STD)
assert isinstance(out, dict) and out.get('held') and out['held']['where'].startswith('closure.py:') and out['held']['where'].endswith(' in late_answers'), (out, lines)
(held_file(r)).unlink()
out, lines = play(r)
assert out is None and lines == ['closure: the settlement at the end of the scene left out: AttributeError("\'list\' object has no attribute \'get\'")'], (out, lines)

# 3. the hold's own steps. The delivery is told first; a record that cannot be written leaves the sentence in the delivery, and a delivery that cannot be
#    written leaves the record: each step is tried on its own, none raises into the hook, and the log says which did not work
r = fresh('held_norecord')
(held_file(r) / 'x').mkdir(parents=True)             # (a folder with something in it where the record goes: no file can take its name, whoever runs the test)
out, lines = play(r, {(closing, 'classify'): boom}, **ACT_STD)
assert isinstance(out, dict) and out['held']['record'] is None and lacks(r)['settlement']['error'] == "RuntimeError('boom')" and held_file(r).is_dir(), (out, lacks(r))
assert len(lines) == 2 and '; the delivery says so ; the record could NOT be written: ' in lines[1], lines
assert 'listed' not in lacks(r)['settlement'] and 'are listed in' not in lacks(r)['settlement']['why'], 'a record that was not written is named as the place of the list: %s' % lacks(r)['settlement']
if hasattr(os_ := __import__('os'), 'geteuid') and os_.geteuid() != 0:      # the same with a folder that gives no right to write (a root user writes anywhere: not played)
    r = fresh('held_norights')
    (r / 'closure' / 'end').chmod(0o500)
    out, lines = play(r, {(closing, 'classify'): boom}, **ACT_STD)
    (r / 'closure' / 'end').chmod(0o700)
    assert isinstance(out, dict) and out['held']['record'] is None and not held_file(r).exists() and lacks(r)['settlement']['error'] == "RuntimeError('boom')" \
        and 'the record could NOT be written: PermissionError(' in lines[1] and 'listed' not in lacks(r)['settlement'], (out, lines)
r = fresh('held_nodelivery')
(r / 'film' / 'delivery.json').mkdir(parents=True)
out, lines = play(r, {(closing, 'classify'): boom}, **ACT_STD)
assert isinstance(out, dict) and held_file(r).is_file(), 'a delivery that cannot be written leaves the record, and the hook gets the hold: %s' % repr(out)[:300]
h = rd(held_file(r))
assert isinstance(out, dict) and out['held']['record'] == 'closure/end/held.json' and h['times'] == 1 and str(h['delivery']).startswith('RecordError(') \
    and '; the delivery could NOT be told: RecordError(' in lines[1] and lines[1].endswith('; the record is closure/end/held.json'), (out, h, lines)


# 4. the error's own words: one line, printable, bounded, in the record, the delivery and the log
class Odd(Exception):
    def __repr__(self):
        return 'line one\nline two\ttab \x00 nul \x1b[31m colour \udc80 half a sign \u2028 caf\xe9 ' + 'x' * 5000


class Mute(Exception):
    def __repr__(self):
        raise ValueError('no words')


def odd(*a, **k):
    raise Odd()


def mute(*a, **k):
    raise Mute()


plain = lambda t: len(t) <= 300 and t.isascii() and t.isprintable()  # noqa: E731
r = fresh('held_odd')
out, lines = play(r, {(closing, 'classify'): odd}, **ACT_STD)
t = out['held']['error']
assert plain(t) and len(t) == 300 and t.startswith('line one line two tab \\x00 nul \\x1b[31m colour \\udc80 half a sign caf\\xe9 xxxx'), t      # (a line separator is white space: one blank)
assert rd(held_file(r))['error'] == t and lacks(r)['settlement']['error'] == t and t in lacks(r)['settlement']['why'] and len(lacks(r)['settlement']['why']) < 900, lacks(r)
assert all(x.isascii() and x.isprintable() for x in lines) and lines[0] == 'closure: the settlement at the end of the scene left out: ' + t, lines
assert (r / 'film' / 'delivery.json').read_bytes().isascii() and held_file(r).read_bytes().isascii()
r = fresh('held_mute')
out, lines = play(r, {(closing, 'classify'): mute}, **ACT_STD)
assert isinstance(out, dict) and out.get('held'), 'an error whose own words raise is held like any other: %s' % repr(out)[:300]
assert out['held']['error'] == 'Mute (its words could not be read)' and lacks(r)['settlement']['error'] == out['held']['error'] and len(lines) == 2, (out['held'], lines)

# 5. a later start. The settlement raises again: the hold stays, is said once more, and nothing is doubled. Then it runs: the hold is taken back (its record
#    is kept under another name beside done.json, the delivery's sentence goes), and the close is the close of a scene that was never held, byte for byte
r = fresh('held_again')
first, _ = play(r, {(closing, 'classify'): boom}, **ACT_STD)
h1 = rd(held_file(r))
again, lines = play(r, {(closing, 'classify'): boom}, **ACT_STD)
h2 = rd(held_file(r))
assert h2['times'] == 2 and h2['first'] == h1['first'] == h1['at'] and h2['at'] >= h1['at'] and sorted(lacks(r)) == ['settlement'] and again['left'] == first['left'], (h1, h2, lacks(r))
assert len(lines) == 2 and lines[1].startswith('closure: the scene is HELD as not settled') and (r / 'findings.json').read_bytes() == BEFORE, lines
assert lacks(r)['settlement'].get('listed') == 'closure/end/held.json' and lacks(r)['settlement']['why'].count(LISTED) == 1, lacks(r)['settlement']
assert sorted(p.name for p in (r / 'closure' / 'end').iterdir() if p.name.startswith(('held', 'was_held', 'done'))) == ['held.json'], sorted(p.name for p in (r / 'closure' / 'end').iterdir())
out, lines = play(r, frozen=True, **ACT_STD)
assert isinstance(out, dict) and 'held' not in out and lacks(r) == {} and not held_file(r).exists(), (out.get('held'), lacks(r))
assert (r / 'closure' / 'end' / closing.WAS_HELD).is_file() and rd(r / 'closure' / 'end' / closing.WAS_HELD) == h2 and (r / 'closure' / 'end' / 'done.json').is_file(), \
    'the record of the hold is kept beside done.json, as it was: %s' % sorted(p.name for p in (r / 'closure' / 'end').iterdir())
assert (r / 'findings.json').read_bytes() == SETTLED, 'the close of a scene that was held twice is the close of a scene that was never held'
assert lines[-1] == 'closure: the settlement at the end of the scene ran: the hold of an earlier start is taken back (its record is kept as closure/end/was_held.json)', lines
closure.write(r / 'config.json', dict(closure='act', **ACT_STD))      # (its report: a hold that was taken back is no hold; twice in a row was said while it stood)
assert 'held' not in closure.report(r) and closure.report(r)['ended'] is True and closing.held_line(dict(h2, record='closure/end/held.json')).startswith(
    'HELD as not settled (closure_standard "act"): the settlement at the end of the scene did not run: RuntimeError(\'boom\') (closing_standard.py:') \
    and ', 2 times in a row. 7 finding(s) of the checks are not settled' in closing.held_line(dict(h2, record='closure/end/held.json')), closure.report(r)
(r / 'config.json').unlink()
out, lines = play(r, frozen=True, **ACT_STD)          # once more: nothing to take back, nothing said, nothing written
assert not [x for x in lines if 'hold' in x] and rd(r / 'closure' / 'end' / closing.WAS_HELD) == h2 and lacks(r) == {} and (r / 'findings.json').read_bytes() == SETTLED, lines
# a scene that was settled, and a later start raises: held all the same, and the record says that it was settled before
out, lines = play(r, {(closing, 'classify'): boom}, **ACT_STD)
assert out.get('held') and rd(held_file(r))['settled_before'] == 1700000000.0 and rd(held_file(r))['times'] == 1 and sorted(lacks(r)) == ['settlement'], (out.get('held'), rd(held_file(r)))

# 6. "report": the scene's own close stands, byte for byte as without the key, whatever this module's reading does; the count says that it could not be read
off = fresh('report_off')
out0, lines0 = play(off, frozen=True)
OFF, DONE = (off / 'findings.json').read_bytes(), (off / 'closure' / 'end' / 'done.json').read_bytes()
assert isinstance(out0, dict) and 'standard' not in out0 and b'closing' not in OFF and b'open_reason' not in OFF and lacks(off) is None
for name, plant, counted in (('the reading raises at once', {(closing, 'classify'): boom}, False),
                              ('it raises after two items have their records', {(closing, 'round_wrote'): third}, True)):
    r = fresh('report_' + name.split()[1])
    count['n'] = 0
    out, lines = play(r, plant, frozen=True, closure_standard='report')
    assert isinstance(out, dict) and 'held' not in out and not held_file(r).exists() and lacks(r) is None, (name, out if not isinstance(out, dict) else out.get('held'))
    std = out['standard']
    assert std.get('unread') == "RuntimeError('boom')" and str(std.get('where')).startswith('closing_standard.py:') and (('not_met' in std) is counted), (name, std)
    led = rd(r / 'findings.json')
    assert led['scene'].pop('standard') == std and json.dumps(led, indent=1, sort_keys=True).encode() == OFF, '%s: the ledger is the ledger of the scene without the key' % name
    assert (r / 'closure' / 'end' / 'done.json').read_bytes() == DONE and {k: v for k, v in out.items() if k != 'standard'} == out0, name
    assert [x for x in lines if 'left out' in x or 'HELD' in x] == [] and len(lines) == len(lines0), lines
# ... also where only the count raises: the records are written as a report writes them, and the count is the word
rep = fresh('report_whole')
outR, _ = play(rep, frozen=True, closure_standard='report')
r = fresh('report_count')
out, lines = play(r, {(closing, 'standard'): boom}, frozen=True, closure_standard='report')
led, ledR = rd(r / 'findings.json'), rd(rep / 'findings.json')
assert out['standard'] == led['scene']['standard'] and sorted(out['standard']) == ['unread', 'where'] and led['items'] == ledR['items'] and outR['standard']['not_met'], out['standard']
assert states(r) == states(off) and {x['id']: x.get('why') for x in led['items']} == {x['id']: x.get('why') for x in rd(off / 'findings.json')['items']}, 'a report changes no state'
# a changed question inside this module's reading is not such an error: with "report" too it stops the scene, as everywhere (in the reading, and in the count)
changed = lambda *a, **k: (_ for _ in ()).throw(lib.QuestionChanged('another question'))  # noqa: E731
for name, plant in (('reading', {(closing, 'enforce'): changed}), ('count', {(closing, 'standard'): changed}), ('reading and the count', {(closing, 'classify'): changed})):
    r = fresh('report_question_' + name.replace(' ', '_'))
    out, lines = play(r, plant, closure_standard='report')
    assert isinstance(out, lib.QuestionChanged), 'with "report" a changed question inside the %s of the standard is taken for an error of the reading, and the scene goes on: %s' % (
        name, out if not isinstance(out, dict) else out.get('standard'))
    assert not lines and (r / 'findings.json').read_bytes() == BEFORE and not (r / 'closure' / 'end' / 'done.json').exists() and lacks(r) is None, (name, lines)
# and an error in the scene's own part of the settlement is the hook's, as it ever was: logged, the step left out, nothing held
r = fresh('report_base')
out, lines = play(r, {(closure, 'take_in'): boom}, closure_standard='report')
assert out is None and lines == ["closure: the settlement at the end of the scene left out: RuntimeError('boom')"] and not held_file(r).exists() and lacks(r) is None \
    and (r / 'findings.json').read_bytes() == BEFORE, (out, lines)

# 7. without the key: the hook as it was (the log's line, None, nothing written), and a settlement that runs writes what it wrote (OFF above)
r = fresh('off_base')
out, lines = play(r, {(closure, 'take_in'): boom})
assert out is None and lines == ["closure: the settlement at the end of the scene left out: RuntimeError('boom')"] and (r / 'findings.json').read_bytes() == BEFORE, (out, lines)
assert sorted(p.name for p in r.iterdir()) == sorted(p.name for p in stood.iterdir()) and not (r / 'closure' / 'end' / 'done.json').exists(), sorted(p.name for p in r.iterdir())
r = fresh('off_held')                                # a hold of an earlier start, and the key is gone: nothing of it is read, taken back or written
play(r, {(closing, 'classify'): boom}, **ACT_STD)
h, d = held_file(r).read_bytes(), (r / 'film' / 'delivery.json').read_bytes()
out, lines = play(r, {(closing, 'hold'): boom, (closing, 'unhold'): boom, (closing, 'enforced'): boom, (closing, 'counted'): boom}, frozen=True)
assert isinstance(out, dict) and (r / 'findings.json').read_bytes() == OFF and held_file(r).read_bytes() == h and (r / 'film' / 'delivery.json').read_bytes() == d, out
r = fresh('report_held')                             # ... and the key is "report" now: the settlement runs, so the hold of the earlier start is taken back
play(r, {(closing, 'classify'): boom}, **ACT_STD)
h = rd(held_file(r))
out, lines = play(r, closure_standard='report')
assert isinstance(out, dict) and not held_file(r).exists() and (r / 'closure' / 'end' / closing.WAS_HELD).is_file() and rd(r / 'closure' / 'end' / closing.WAS_HELD) == h \
    and lacks(r) == {} and states(r) == states(off), (lines, lacks(r))
# 8. the hold, and what the scheduler does after the hook. sched.py hands what the hook returned to the notice of the base's `compose` (checks/compose.py
#    Scene.notice: with the key `compose` on it keeps of `left` the findings that are in state `left` in the ledger and describe the cut) and writes the
#    delivery's row `closure` from what is left of it. Under a hold the hook hands EVERY finding, and none was judged: the notice takes none out, the row
#    `closure` counts what the row `settlement` counts and is not taken out, and the sentence of the hold says where the findings are listed. Where the
#    settlement ran, the notice gives what it gave, byte for byte. The rows play the scheduler's own three statements, taken out of sched.py by their form
#    (the hook, the notice, the row `closure`); what else stands between them in the scheduler is not played here.
import ast        # noqa: E402
import compose    # noqa: E402

SCHED, ENDS = (tree / 'sched.py').read_text(), {}
for n in ast.walk(ast.parse(SCHED)):
    call = n.value if isinstance(n, (ast.Assign, ast.Expr)) and isinstance(n.value, ast.Call) and isinstance(n.value.func, ast.Attribute) \
        and isinstance(n.value.func.value, ast.Name) else None
    if call is None:
        continue
    name = (call.func.value.id, call.func.attr)
    to_closed = isinstance(n, ast.Assign) and len(n.targets) == 1 and isinstance(n.targets[0], ast.Name) and n.targets[0].id == 'closed'
    key = 'hook' if name == ('CLOSURE', 'end') and to_closed else 'notice' if name == ('COMPOSE', 'notice') and to_closed else \
        'row' if name == ('deliver', 'told') and isinstance(n, ast.Expr) and call.args and isinstance(call.args[0], ast.Constant) and call.args[0].value == 'closure' else None
    if key:
        assert key not in ENDS, 'sched.py has two statements of the form of the %s (lines %d and %d): the rows do not know which they play' % (key, ENDS[key][0], n.lineno)
        ENDS[key] = (n.lineno, ast.get_source_segment(SCHED, n))
assert sorted(ENDS) == ['hook', 'notice', 'row'] and ENDS['hook'][0] < ENDS['notice'][0] < ENDS['row'][0], \
    'the end of the scene in sched.py is not the hook, then the notice of compose, then the row `closure`: %s' % {k: v[0] for k, v in ENDS.items()}
BASE_NOTICE = {}
exec('def notice(self, closed):\n'                  # the function as the base has it (v0.1.0 checks/compose.py:515), word for word
     "    if not self.on or not closed or not closed.get('left'):\n"
     '        return closed\n'
     "    current = report.delivered(self.run, closure.items(self.run, state='left'))\n"
     "    ids = {it['id'] for it in current}\n"
     "    return dict(closed, left=[it for it in closed['left'] if it['id'] in ids])\n", dict(report=compose.report, closure=closure), BASE_NOTICE)
was_notice = BASE_NOTICE['notice']
keep_all = lambda self, closed: closed               # a notice that keeps every row, whatever it is handed  # noqa: E731
HOLD = closing.hold
few = lambda run, e, log=print: (lambda h: dict(h, left=[x for x in h['left'] if x['state'] == 'left']))(HOLD(run, e, log=log))  # a hold that hands the ledger's `left` only  # noqa: E731
N_OPEN = '%d findings of the checks stay open at the end of the scene'


def ends(r, plant=None, on=True, frozen=False, **cfg):
    """The end of the scene `r` as the scheduler plays it: the hook, the notice of `compose` (the key `compose` is `on`), the delivery's row `closure`.
    Returns (`closed` as the scheduler holds it after the notice, what the hook handed, the lines logged)."""
    del said[:]
    was = {k: getattr(k[0], k[1]) for k in (plant or {})}
    for k, v in (plant or {}).items():
        setattr(k[0], k[1], v)
    if frozen:
        time.time = lambda: 1700000000.0
    c_run = getattr(lib.C, 'RUN', None)
    lib.C.RUN = r                                    # the scheduler's row goes to the delivery of the run (deliver.folder)
    ns = dict(CLOSURE=hook(r, **cfg), COMPOSE=compose.Scene(dict(CFG=dict(compose=on), RUN=r)), deliver=deliver, fx=FX)
    try:
        exec(ENDS['hook'][1], ns)
        handed = ns['closed']
        exec(ENDS['notice'][1], ns)
        exec(ENDS['row'][1], ns)
    finally:
        time.time = real_time
        lib.C.RUN = c_run
        for k, v in was.items():
            setattr(k[0], k[1], v)
    return ns['closed'], handed, list(said)


# the scene with a cut on record: two warnings of the kit that are left, one of the version in the cut and one of a version that is not
cut = tmp / 'unsettled_cut'
shutil.copytree(stood, cut)
kit = dict(cut=closure.add(cut, 'kit', 'S1', 'chatter', 'the top of the pile moves too fast', frames=[3, 6], version='lock_S1fix')['id'],
           other=closure.add(cut, 'kit', 'S1', 'miss', 'the top of the pile is missing', frames=[3, 4], version='lock_S1a')['id'])
for k in kit.values():
    closure.settle(cut, k, 'left', 'sched', 'a warning of the kit about the lock: no later session may move what the lock holds')
closure.write(cut / 'compose' / 'shots' / 'delivery.json', dict(S1=dict(kit=['lock_S1fix'], compose=['finish'], session=[])))
RAISE = {(closing, 'classify'): boom}


def of(base, name):
    return Path(shutil.copytree(base, tmp / name))


def noleft(name):
    """The scene with nothing in state `left` in the ledger, and a row `closure` in the delivery from an earlier start."""
    r = of(stood, name)
    with closure.ledger(r) as d:
        next(x for x in d['items'] if x['id'] == hid['left']).update(state='open', by=None, why=None)
    deliver.lack('closure', N_OPEN % 3, 'of an earlier start', where=r / 'film')
    return r


# a hold: (the scene, the key `compose`, how many findings the row `closure` counted with the base's notice in place of the tree's: None, the row was taken out)
for name, make, on, base_counts in (('compose off', lambda x: of(stood, 'h1_off' + x), False, 7),
                                    ('compose on', lambda x: of(stood, 'h1_on' + x), True, 1),
                                    ('compose on, the cut names another version of a warning', lambda x: of(cut, 'h1_cut' + x), True, 2),
                                    ('compose on, nothing left in the ledger, a row `closure` of an earlier start', lambda x: noleft('h1_noleft' + x), True, None)):
    r = make('')
    ids = sorted(states(r))
    closed, handed, lines = ends(r, RAISE, on=on, **ACT_STD)
    assert isinstance(handed, dict) and handed.get('held') and closed is handed, '%s: the notice does not hand on the hold as the hook returned it: %s' % (name, closed)
    assert sorted(x['id'] for x in closed['left']) == ids, '%s: the scheduler is left with %d of the %d findings of a held scene' % (name, len(closed['left']), len(ids))
    row = lacks(r) or {}
    # the delivery: two rows, and they count the same findings; the row `closure` names them as far as its length goes, the sentence of the hold says where all are listed
    assert sorted(row) == ['closure', 'settlement'], '%s: the delivery of a held scene has the rows %s' % (name, sorted(row))
    assert row['closure']['what'] == N_OPEN % len(ids) and row['settlement']['findings'] == len(ids) and ('%d finding(s)' % len(ids)) in row['settlement']['what'], \
        '%s: two counts of one delivery disagree: %r and %r' % (name, row['closure']['what'], row['settlement']['what'])
    assert row['closure']['why'] == '; '.join('%s: %s' % (x['id'], x['why']) for x in handed['left'])[:900], (name, row['closure']['why'])
    assert row['settlement'].get('listed') == 'closure/end/held.json' and row['settlement']['why'].endswith(LISTED), (name, row['settlement'])
    said_last = deliver.lines(where=r / 'film')[0]
    assert len(said_last) == 2 and said_last[0].startswith(N_OPEN % len(ids) + ' [') and said_last[1].startswith(
        'the settlement at the end of the scene did not run: %d finding(s) of the checks are not settled [the error: ' % len(ids)), (name, said_last)
    # the record lists every finding, and the log has its two lines
    h = rd(held_file(r))
    assert sorted(h['not_settled']) == ids and h['findings'] == len(ids) and h['delivery'] is True, (name, h)
    assert len(lines) == 2 and lines[0].startswith('closure: the settlement at the end of the scene left out: ') and lines[1].startswith('closure: the scene is HELD as not settled'), (name, lines)
    # planted: the base's notice in place of the tree's. The row `closure` then counts the ledger's `left` that describe the cut, or is taken out
    r = make('_base')
    closed, handed, lines = ends(r, {**RAISE, (compose.Scene, 'notice'): was_notice}, on=on, **ACT_STD)
    row = lacks(r) or {}
    assert row['settlement']['findings'] == len(ids) and (row.get('closure') or {}).get('what') == (N_OPEN % base_counts if base_counts is not None else None), \
        '%s, the base\'s notice planted: the row `closure` reads %r beside %d in the row `settlement`' % (name, (row.get('closure') or {}).get('what'), len(ids))
    assert (len(closed['left']) == len(ids)) is (base_counts == len(ids)), (name, len(closed['left']))
# planted: a hold that hands the ledger's `left` only. The two rows of the delivery then disagree (the row above holds them to one count)
r = of(stood, 'h1_few')
closed, handed, lines = ends(r, {**RAISE, (closing, 'hold'): few}, on=False, **ACT_STD)
assert lacks(r)['closure']['what'] == N_OPEN % 1 and lacks(r)['settlement']['findings'] == 7, lacks(r)
# a held scene with no finding at all: nothing stays open, the row `closure` of an earlier start goes, and no place of a list is named
r = of(stood, 'h1_empty')
with closure.ledger(r) as d:
    del d['items'][:]
deliver.lack('closure', N_OPEN % 3, 'of an earlier start', where=r / 'film')
closed, handed, lines = ends(r, RAISE, **ACT_STD)
row = lacks(r)
assert closed is handed and handed['held'] and handed['left'] == [] and sorted(row) == ['settlement'] and row['settlement']['what'].endswith(': nothing is settled') \
    and row['settlement']['findings'] == 0 and 'listed' not in row['settlement'] and rd(held_file(r))['not_settled'] == [], (handed, row)

# the settlement runs (no hold): the notice gives what the base's gives, byte for byte, with the key absent, "report" and "act"; the delivery and the ledger too.
# The warning of a version that is not in the cut is taken out, the others stay
for name, cfg in (('absent', {}), ('report', dict(closure_standard='report')), ('act', ACT_STD)):
    a, b = of(cut, 'h1_settled_%s_tree' % name), of(cut, 'h1_settled_%s_base' % name)
    mine, handed, lines = ends(a, frozen=True, **cfg)
    theirs, _, _ = ends(b, {(compose.Scene, 'notice'): was_notice}, frozen=True, **cfg)
    assert isinstance(mine, dict) and 'held' not in mine and mine is not handed and json.dumps(mine, sort_keys=True, default=str) == json.dumps(theirs, sort_keys=True, default=str), \
        'closure_standard %s: where the settlement ran the notice does not give what the base\'s gives' % name
    assert (a / 'film' / 'delivery.json').read_bytes() == (b / 'film' / 'delivery.json').read_bytes() and (a / 'findings.json').read_bytes() == (b / 'findings.json').read_bytes(), name
    got = [x['id'] for x in mine['left']]
    assert kit['other'] not in got and kit['cut'] in got and hid['left'] in got and kit['other'] in [x['id'] for x in handed['left']] \
        and lacks(a)['closure']['what'] == N_OPEN % len(got) and 'settlement' not in lacks(a), (name, got)
    # planted: a notice that keeps every row. The warning of the version that is not in the cut is then delivered as open
    c = of(cut, 'h1_settled_%s_all' % name)
    every, _, _ = ends(c, {(compose.Scene, 'notice'): keep_all}, frozen=True, **cfg)
    assert kit['other'] in [x['id'] for x in every['left']] and lacks(c)['closure']['what'] == N_OPEN % (len(got) + 1), (name, lacks(c))
# what the notice is handed without a hold, value by value: the tree's and the base's give the same, and the same object where the base hands its own back
scene_on, scene_off = (compose.Scene(dict(CFG=dict(compose=x), RUN=cut)) for x in (True, False))
rows_l = [dict(id=kit['cut'], why='w'), dict(id=kit['other'], why='w'), dict(id=hid['open'], why='w'), dict(id='no:such:item', why='w')]
for c in (None, {}, dict(left=[]), dict(left=rows_l), dict(left=rows_l, mode='act', tally={}), dict(left=rows_l, held=None), dict(left=rows_l, held={}), dict(left=rows_l, held=False)):
    for s in (scene_on, scene_off):
        got, want = s.notice(c), was_notice(s, c)
        assert got == want and (got is c) is (want is c), 'the notice of compose (key %s) gives %r for %r; the base\'s gives %r' % (s.on, got, c, want)
assert [x['id'] for x in scene_on.notice(dict(left=rows_l))['left']] == [kit['cut']] and scene_on.notice(dict(left=rows_l, held=dict(error='x')))['left'] == rows_l
# "report" never holds: a scene held with "act" whose record still raises, started again with "report", is settled by the scene's own close and the hold is taken back
r = Path(shutil.copytree(word, tmp / 'report_still_raises'))
assert held_file(r).is_file() and sorted(lacks(r)) == ['settlement']
out, lines = play(r, closure_standard='report')
assert isinstance(out, dict) and 'held' not in out and str(out['standard'].get('unread')).startswith('AttributeError(') and not held_file(r).exists() \
    and (r / 'closure' / 'end' / closing.WAS_HELD).is_file() and (r / 'closure' / 'end' / 'done.json').is_file() and lacks(r) == {} and closure.load(r).get('closed'), (out, lines)
print('the hold beside compose: with the key `compose` on or off, with a cut on record that names another version of a warning, and with nothing left in the\n'
      '  ledger, the scheduler is left with every finding of a held scene, the rows `closure` and `settlement` of the delivery count the same findings, the\n'
      '  row `closure` is not taken out, the sentence of the hold names the record where all are listed (and names none where the record was not written or\n'
      '  nothing is to list); the base\'s notice planted, the row `closure` counts the ledger\'s left alone or goes; where the settlement ran (key absent,\n'
      '  "report", "act") the notice, the delivery and the ledger are those of the base\'s notice byte for byte, and a notice that keeps every row is seen;\n'
      '  with "report" a changed question inside the reading or the count stops the scene, and a scene held with "act" whose record still raises is settled\n'
      '  and its hold taken back', flush=True)
print('a settlement that did not run: with the standard acting the scene is held as not settled (the delivery\'s sentence first, then the record, the ledger\n'
      '  as the error left it, every finding handed to the scheduler as not settled), whether the error comes from a record the reader does not know, from the\n'
      '  standard\'s reading (at once, half way, in the count alone) or from the scene\'s own part; a changed question still stops the scene; the error is one\n'
      '  bounded printable line; a later start that raises again holds again and doubles nothing, one that runs takes the hold back and closes as a scene that\n'
      '  was never held, byte for byte; a vote with no name and votes that are words are read, each as no closing; with "report" the scene\'s own close is the\n'
      '  close without the key, byte for byte, and the count says that it could not be read; without the key the hook is what it was,\n'
      '  and a hold of an earlier start is neither read nor taken back; a file beside the triage seats\' records at the end that is no seat\'s record is\n'
      '  passed over by the standard\'s reading', flush=True)

import copy       # noqa: E402

UNHELD9 = dict(held_ledger='ValueError', held_word='AttributeError', report_still_raises='AttributeError')        # (the rows of the hold about a ledger and a record that cannot be read)
# ---------------------------------------------------------------- 9. what goes on: ONE answer for a shot, from the records of what is filmed
# closing.what_goes_on(run) is the one reader of it: delivered(), file_of(), classify() and asked_on() ask it, and nothing else in the module reads a
# stage's record for it. Its witnesses are the farm's plan (farm/plan.json: what is rendered, and the film is cut from the farm's frames) and the
# records in which a stage hands its versions on (stage/*.json). No flow is known by a list and no config is read. EVERY record below is a STAND-IN
# written by this test (no scheduler ran): a stage's record carries `_start` and `_end` as the scheduler's stage() writes them, the plan its `created`.
WG, WG_LOCKS, wg_n = closing.what_goes_on, tmp / 'wg_locks', [0]
wg_row = lambda v, **more: dict(dict(version=v, dir=str(WG_LOCKS / ('lock_' + v) / 'work' / 'out')), **more)  # noqa: E731  (a row as a stage hands a shot on)
wg_fx = lambda **shots: dict(shots={sid: wg_row(v) for sid, v in shots.items()})  # noqa: E731  (what the scheduler holds as the scene's result after a stage)


def wg_run(*records):
    """(stand-in) A run folder with these records, written in this order, each a second after the one before: (a stage's name, its record), or
    ('plan', {shot: version}) for the farm's plan. A record under the name `<stage>!` is written with NO time (no `_end`). The run has a journal, two
    judging seats that ended (vs_a, vs_b) and a program's task that ended with a report (check_twin)."""
    wg_n[0] += 1
    run = tmp / ('wg%d' % wg_n[0])
    run.mkdir()
    for name, rec_ in records:
        if name == 'plan':
            planned(run, **rec_)
        elif name.endswith('!'):
            closure.write(run / 'stage' / (name[:-1] + '.json'), rec_)
        else:
            stage_rec(run / 'stage' / (name + '.json'), rec_)
    seated(run, 'fix_S1', form=())
    seated(run, 'vs_a', 'vs_b')
    seated(run, 'check_twin', kind='cmd')
    return run


def wg_seen(run, key, version, shot='S1', **more):
    """A note that went to its author and that two seats of closure_verify saw cured in `version` (`verify`): nothing else answers it."""
    fid = closure.add(run, 'review', shot, key, 'the cup leaves the table too late', frames=[80, 96])['id']
    closure.settle(run, fid, 'note', 'triage_S1', 'for the author', after='cured', after_version=version, **dict(dict(
        verify=dict(version=version, before='S1a', outcome='cured', question=QV, votes=[dict(name=n, outcome='cured', reason='seen') for n in ('vs_a', 'vs_b')])), **more))
    return fid


def wg_ruled(run, key, of, shot=None, by='rule', **more):
    """A note with the closing of a program of the run (check_twin), asked of `of`, settled by `by` (default: one of the scheduler's own rules): an item
    of `shot` (None: of no shot, a finding about the scene as a whole)."""
    fid = closure.add(run, 'compose', shot, key, 'the cup passes through the saucer', frames=[80, 96], **more)['id']
    closure.settle(run, fid, 'note', by, 'for the author', after='cured', closing=dict(question='Do the two still cross?', asked_of=of, by='rule:check_twin', author=None, answer='cured',
                                                                                         evidence=['compose/scene.json']))
    return fid


FIX, LATE = ('5-fix', dict(wg_fx(S1='S1fix'), sessions={})), ('9-late', wg_fx(S1='S1late'))
REOPEN = ('5-reopen', dict(final=dict(S1=wg_row('S1fixre1', reopen=dict(round=1, of='S1fix'))), pending=[]))
STRAY = ('9-late', dict(rounds=dict(r1=dict(S1=wg_row('S1late'), kept=True))))        # a record that names a version of the shot by a whole row, and not as what it hands on
TIED = dict(_start=5.0, _end=7.0)
assert WG(wg_run()) == ({}, {}, {}) and WG(tmp / 'no-such-run') == ({}, {}, {}), 'no record names a version: nothing goes on by record, and nothing is said of any shot'
# the forms in which the scheduler's flows and the stages after them hand a version on, and a stage this module has never heard of: each is followed,
# the last one written where they differ; the plan where it is there, whatever a stage's record before it said (the plan is what is rendered)
for name, records, goes, row_at in (
        ('the usual flow: the fix stage', [FIX], 'S1fix', 0),
        ('the usual flow with a finish after the fix stage', [FIX, ('5b-look', wg_fx(S1='S1fixlook'))], 'S1fixlook', 1),
        ('a continued scene', [('5-revise', dict(shots=dict(S1=wg_row('S1rev', adopted=True))))], 'S1rev', 0),
        ('a solo scene: the stage\'s `final`', [('1-solo', dict(final=wg_fx(S1='S1solo'), sessions={}))], 'S1solo', 0),
        ('a round after the fix stage: `final` is the rows', [FIX, REOPEN], 'S1fixre1', 1),
        ('the fix stage run again after the round', [REOPEN, FIX], 'S1fix', 1),
        ('a fifth writer, in the form', [FIX, LATE], 'S1late', 1),
        ('the plan after the stages', [FIX, ('plan', dict(S1='S1fix'))], 'S1fix', 0),
        ('the plan names a later version than the stage before it', [FIX, ('plan', dict(S1='S1fix3'))], 'S1fix3', None),
        ('the plan, and a later record that agrees', [FIX, ('plan', dict(S1='S1fix')), ('9-late', wg_fx(S1='S1fix'))], 'S1fix', 2),
        ('a whole row elsewhere, of the same version', [FIX, ('9-late', dict(rounds=dict(r1=dict(S1=wg_row('S1fix')))))], 'S1fix', 0),
        ('a whole row elsewhere, written before', [STRAY, FIX], 'S1fix', 1),
        ('a record with no time that agrees', [FIX, ('5-reopen!', dict(final=dict(S1=wg_row('S1fix'))))], 'S1fix', 0),
        ('a record with no time, and the plan agrees with the other', [('5-fix!', wg_fx(S1='S1fix')), ('plan', dict(S1='S1fix'))], 'S1fix', 0)):
    run = wg_run(*records)
    row = {} if row_at is None else (lambda r_: (r_.get('final') or r_).get('shots', r_.get('final'))['S1'])(records[row_at][1])
    assert WG(run) == (dict(S1=goes), dict(S1=row), {}) and closing.delivered(run) == dict(S1=goes) and closing._decided(run) == dict(S1=row), (name, WG(run))
    now, old = wg_seen(run, 'now', goes), wg_seen(run, 'old', 'S1a')
    r = row_of(now, run)
    assert r['kind'] == 'closed_evidence' and r['record']['closing']['asked_of']['version'] == goes and r['record']['closing']['by'] == ['vs_a', 'vs_b'], (name, r)
    refused(old, 'cured on S1a; nobody asked its question of the version that goes on, %s' % goes, run=run)
# a cure of an OLDER version through the ledger's door, by a program of the run that ended (a note by `intake` with that program's closing), in a run
# of the solo form and in one of the usual form, like with like: eight findings raised on S1a, each said cured of S1a while S1now goes on. None reads as a
# closing in either form; the same eight said cured of S1now all do. (Before the reader read the record of a solo scene's stage, the solo form read 8 of 8
# as closed by the rule and the usual form 0 of 8: the version that goes on was not on record for the reader, and a missing piece read as agreement.)
for form9, records in (('solo', [('1-solo', dict(final=wg_fx(S1='S1now'), sessions={}))]), ('usual', [('5-fix', dict(wg_fx(S1='S1now'), sessions={}))])):
    run = wg_run(*records)
    old8 = [wg_ruled(run, 'old%d' % k, dict(version='S1a'), shot='S1', by='intake', version='S1a') for k in range(8)]
    now8 = [wg_ruled(run, 'now%d' % k, dict(version='S1now'), shot='S1', by='intake', version='S1a') for k in range(8)]
    kinds8 = {r['id']: r['kind'] for r in closing.classify(run)}
    assert [kinds8[i] for i in old8] == ['note_not_followed'] * 8 and [kinds8[i] for i in now8] == ['closed_rule'] * 8, (form9, kinds8)
    for fid in old8:
        refused(fid, 'cured on S1a; nobody asked its question of the version that goes on, S1now', run=run)
# where the records do not let tell it, the answer is that it cannot be told, with the two records named, and nothing closes on either version: a
# stage's record that differs from the plan and was written after it (the shot was locked again after the farm was planned) or says no time; without a
# plan, records that differ where one says no time or two say the same; a later record that hands nothing on in the form and names another version of
# the shot by a whole row (a fifth writer of another form: never the earlier version in silence); a plan that names two versions of one shot
at = lambda run, name: rd(run / 'stage' / (name + '.json'))['_end']  # noqa: E731
made = lambda run: rd(run / 'farm' / 'plan.json')['created']  # noqa: E731
NOTIME = 'which says no time it was written at'
for name, records, versions, words in (
        ('the plan, then a stage locks again', [FIX, ('plan', dict(S1='S1fix')), REOPEN], ('S1fix', 'S1fixre1'), lambda run: (
            'the farm\'s plan (farm/plan.json, written at %.0f) names S1fix as the version of S1 that is rendered, and stage/5-reopen.json (written at %.0f) names S1fixre1: '
            'whether the shot was locked again after the farm was planned is not on record' % (made(run), at(run, '5-reopen')))),
        ('the plan, and a stage\'s record with no time', [('5-fix!', wg_fx(S1='S1fix')), ('plan', dict(S1='S1fix3'))], ('S1fix', 'S1fix3'), lambda run: (
            'the farm\'s plan (farm/plan.json, written at %.0f) names S1fix3 as the version of S1 that is rendered, and stage/5-fix.json (%s) names S1fix: '
            'whether the shot was locked again after the farm was planned is not on record' % (made(run), NOTIME))),
        ('no plan, one record with no time', [FIX, ('5-reopen!', REOPEN[1])], ('S1fix', 'S1fixre1'), lambda run: (
            'the stages\' records name 2 versions of S1 as what goes on (stage/5-fix.json: S1fix, written at %.0f; stage/5-reopen.json: S1fixre1, %s) and which of them was '
            'written last is not on record' % (at(run, '5-fix'), NOTIME))),
        ('no plan, no record says a time', [('5-fix!', wg_fx(S1='S1fix')), ('5-reopen!', REOPEN[1])], ('S1fix', 'S1fixre1'), lambda run: (
            'the stages\' records name 2 versions of S1 as what goes on (stage/5-fix.json: S1fix, %s; stage/5-reopen.json: S1fixre1, %s) and which of them was written last is '
            'not on record' % (NOTIME, NOTIME))),
        ('no plan, two records of one time', [('5-fix', dict(FIX[1], **TIED)), ('5-reopen', dict(REOPEN[1], **TIED))], ('S1fix', 'S1fixre1'), lambda run: (
            'the stages\' records name 2 versions of S1 as what goes on (stage/5-fix.json: S1fix, written at 7; stage/5-reopen.json: S1fixre1, written at 7) and which of them was '
            'written last is not on record')),
        ('a fifth writer of another form, later', [FIX, STRAY], ('S1fix', 'S1late'), lambda run: (
            'stage/5-fix.json (written at %.0f) names S1fix as the version of S1 that goes on, and stage/9-late.json (written at %.0f) names version S1late of that shot at '
            '`rounds.r1`, which is not the form in which a stage hands on what goes on: whether that one goes on instead is not on record' % (at(run, '5-fix'), at(run, '9-late')))),
        ('a fifth writer of another form, after the plan', [FIX, ('plan', dict(S1='S1fix')), STRAY], ('S1fix', 'S1late'), lambda run: (
            'farm/plan.json (written at %.0f) names S1fix as the version of S1 that goes on, and stage/9-late.json (written at %.0f) names version S1late of that shot at '
            '`rounds.r1`, which is not the form in which a stage hands on what goes on: whether that one goes on instead is not on record' % (made(run), at(run, '9-late')))),
        ('a fifth writer of another form, with no time', [FIX, ('9-late!', STRAY[1])], ('S1fix', 'S1late'), lambda run: (
            'stage/5-fix.json (written at %.0f) names S1fix as the version of S1 that goes on, and stage/9-late.json (%s) names version S1late of that shot at '
            '`rounds.r1`, which is not the form in which a stage hands on what goes on: whether that one goes on instead is not on record' % (at(run, '5-fix'), NOTIME)))):
    run = wg_run(*records)
    assert WG(run) == ({}, {}, dict(S1=words(run))) and closing.delivered(run) == {} and closing._decided(run) == {} and closing.file_of(run, 'S1', versions[0]) == [], (name, WG(run))
    for v_ in versions:
        refused(wg_seen(run, 'on_' + v_, v_), 'asked of %s; what goes on of S1 cannot be told: %s' % (v_, words(run)), run=run)
run = wg_run(FIX)
closure.write(run / 'farm' / 'plan.json', dict(groups=[dict(sid='S1', version='S1fix'), dict(sid='S1', version='S1fix3')], created=CLOCK[0] + 5.0))
TWO = 'the farm\'s plan (farm/plan.json) names 2 versions of S1 as what is rendered (S1fix, S1fix3): which of them the film is cut from is not on record'
assert WG(run) == ({}, {}, dict(S1=TWO)), WG(run)
refused(wg_seen(run, 'two', 'S1fix'), 'asked of S1fix; what goes on of S1 cannot be told: ' + TWO, run=run)
# one answer for each shot: a shot is in the versions or among what cannot be told, never in both, and the one does not take the other along. A
# finding about the scene as a whole (an item of no shot, asked of a list of versions) is not closed while one shot's version cannot be told
run = wg_run(('5-fix', wg_fx(S1='S1fix', S2='S2fix')), ('plan', dict(S1='S1fix', S2='S2fix')), ('5-reopen', dict(final=dict(S2=wg_row('S2fixre1')))))
versions, decided, cannot = WG(run)
assert versions == dict(S1='S1fix') and decided == dict(S1=wg_row('S1fix')) and list(cannot) == ['S2'] and 'stage/5-reopen.json' in cannot['S2'] and 'S2fixre1' in cannot['S2'], WG(run)
assert row_of(wg_seen(run, 's1', 'S1fix'), run)['kind'] == 'closed_evidence'
refused(wg_seen(run, 's2', 'S2fix', shot='S2'), 'asked of S2fix; what goes on of S2 cannot be told: ' + cannot['S2'], run=run)
refused(wg_ruled(run, 'whole', dict(version=['S1fix', 'S2fix'])), 'asked of the versions S1fix, S2fix; what goes on cannot be told of S2: ' + cannot['S2'], run=run)
# records that are no records are passed over, and none of them raises: a plan that is a list, groups that are no list, a group with no shot or no
# version by a word; a stage's record that is a list, a `final` that is a list, rows that are no rows, a lock's folder too short to name a lock
run = wg_run(FIX, ('6-odd', dict(final=[1, 2], shots=7)), ('7-odd', dict(shots=dict(S1=7, S2=dict(version=None, dir=None), S3=dict(dir='x'), S4=dict(version=7), S5='S5a'))))
closure.write(run / 'stage' / '8-list.json', [dict(shots=dict(S1=wg_row('S1other')))])
closure.write(run / 'stage' / '.9-hidden.json', dict(wg_fx(S1='S1hidden'), _end=CLOCK[0] + 9.0))
assert WG(run) == (dict(S1='S1fix'), dict(S1=wg_row('S1fix')), {}), WG(run)
for plan_ in ([dict(sid='S1', version='S1other')], dict(groups=dict(S1='S1other')), dict(groups=[7, None, dict(sid=1, version='S1other'), dict(sid='S1', version=None),
                                                                                                    dict(sid='S1', version=''), dict(sid='S1', version=['S1other']), dict(version='S1other')]), 'S1other', None):
    closure.write(run / 'farm' / 'plan.json', plan_)
    assert WG(run) == (dict(S1='S1fix'), dict(S1=wg_row('S1fix')), {}), (plan_, WG(run))
# a plan whose time is no time (a word, true, not a number): a stage's record that differs cannot be put before it
for stamp in ('yesterday', True, None, float('nan')):
    closure.write(run / 'farm' / 'plan.json', dict(groups=[dict(sid='S1', version='S1fix3')], **({} if stamp is None else {'created': stamp})))
    assert WG(run)[0] == {} and 'farm/plan.json, which says no time it was written at' in WG(run)[2]['S1'], (stamp, WG(run))
# LIMITS, on the owner's list: these rows hold what the reader does today, and are no claim that it is right. (a) Before there is a plan, a later
# record that names the later version in a form that is neither the form of what a stage hands on nor a whole row under the shot's id (a bare name, a
# list) is not seen, and the earlier version is read. (c) A plan that was written again and kept its old `created` is still read as the plan.
run = wg_run(FIX, ('9-late', dict(kept=['S1late'], S1='S1late', now=dict(S1=dict(version='S1late')))))
assert WG(run)[0] == dict(S1='S1fix'), 'limit (a): %r' % (WG(run),)
# (b) the other way: a later record of an unknown form that lists an OLDER version beside what goes on reads as "cannot be told" (errs to open, and names the record)
run = wg_run(FIX, ('9-late', dict(history=dict(S1=wg_row('S1a')))))
assert WG(run)[0] == {} and 'stage/9-late.json' in WG(run)[2]['S1'] and '`history`' in WG(run)[2]['S1'], 'limit (b): %r' % (WG(run),)
print('what goes on: one answer for a shot, read from the farm\'s plan and from the records in which a stage hands its versions on (stand-in records, each with its\n'
      '  time as real ones): the usual flow with and without a finish, a continued scene, a solo scene, a round after the fix stage, a fix stage run again, a stage\n'
      '  this module does not know; the plan where it is there; cannot be told (and nothing closes) where a stage\'s record differs from the plan and is later or says\n'
      '  no time, where records without a plan differ and one says no time or two say one, where a later record names another version by a whole row in another\n'
      '  form, where the plan names two; one shot that cannot be told takes no other shot along; records that are no records are passed over', flush=True)

# the worth of the settlements above (run `worth`, where S1a goes on) where the owner's lock goes on instead: a seat's look at S1a, a triage seat's
# dismissal of what it was shown in S1a and a rule's word about S1a say nothing of S1aowner1. Whoever wrote the closing, the ONE rule holds it
twin = Path(shutil.copytree(tmp / 'worth', tmp / 'worth_owner'))
hands_on(twin, S1='S1aowner1')
got = {r['id']: r for r in closing.classify(twin)}
for fid in ('qc:S1:flicker', 'real:S1:sky', 'qc:S1:step'):
    assert got[fid]['kind'] == 'note_not_followed' and got[fid]['record']['open_reason'] == {
        'class': 'unverified', 'detail': 'asked of S1a; the version of S1 that goes on is S1aowner1, and nothing on record ties the two'}, got[fid]
there = {r['id']: r['kind'] for r in closing.classify(tmp / 'worth')}                 # (where S1a goes on: the three are a seat's look, a seat's look and a rule's closing)
assert [there[k] for k in ('qc:S1:flicker', 'real:S1:sky', 'qc:S1:step')] == ['one_seat_look', 'one_seat_look', 'closed_rule'] and len(got) == len(there) == 11 \
    and all(got[k]['kind'] == there[k] for k in there if k not in ('qc:S1:flicker', 'real:S1:sky', 'qc:S1:step')), {k: (got[k]['kind'], there[k]) for k in there}

# an item of no shot, and a closing asked of a list: a finding about the scene as a whole is about everything that goes on. Followed only where the
# names are exactly the versions that go on; an item of one shot is not closed by a list, and an item of no shot not by one version
run = wg_run(('5-fix', wg_fx(S1='S1fix', S2='S2fix')), ('plan', dict(S1='S1fix', S2='S2fix')))
r = row_of(wg_ruled(run, 'l_exact', dict(version=['S2fix', 'S1fix'])), run)
assert r['kind'] == 'closed_rule' and r['record']['closing']['by'] == 'rule:check_twin', r
ONE_V = ('asked of the one version %s, and the item is of no shot of the scene (its `shot`: %s): which of the versions that go on (%s) the answer speaks of is not known; '
         'an answer about the scene as a whole names every version that goes on')
for key, of, shot, words in (
        ('l_older', dict(version=['S1a', 'S2fix']), None, 'asked of the versions S1a, S2fix; what goes on is S1fix, S2fix: S1a is not among it: S1fix goes on too and was not asked'),
        ('l_short', dict(version=['S1fix']), None, 'asked of the versions S1fix; what goes on is S1fix, S2fix: S2fix goes on too and was not asked'),
        ('l_more', dict(version=['S1fix', 'S2fix', 'S3a']), None, 'asked of the versions S1fix, S2fix, S3a; what goes on is S1fix, S2fix: S3a is not among it'),
        ('l_twice', dict(version=['S1fix', 'S1fix', 'S2fix']), None, 'asked of the versions S1fix, S1fix, S2fix; what goes on is S1fix, S2fix: a name stands twice'),
        ('l_one_shot', dict(version=['S1fix', 'S2fix']), 'S1', "cured on ['S1fix', 'S2fix']; nobody asked its question of the version that goes on, S1fix"),
        ('l_single', dict(version='S1fix'), None, ONE_V % ('S1fix', 'None', 'S1fix, S2fix')),
        ('l_empty', dict(version=[]), None, 'its closing names neither a version nor a report that it was asked of'),
        ('l_none', dict(version=None), None, 'its closing names neither a version nor a report that it was asked of'),
        ('l_absent', dict(frames=[80, 96]), None, 'its closing names neither a version nor a report that it was asked of'),
        ('l_number', dict(version=7), 'S1', 'cured on 7; nobody asked its question of the version that goes on, S1fix'),
        ('l_object', dict(version=dict(S1='S1fix')), 'S1', "cured on {'S1': 'S1fix'}; nobody asked its question of the version that goes on, S1fix")):
    refused(wg_ruled(run, key, of, shot=shot), words, run=run)
# ... the same through a dismissal by a rule, whose closing is asked of what the item itself names as its version (`version`): a list on an item of one
# shot, a number, an object
for key, ver, words in (('d_list', ['S1fix', 'S2fix'], 'asked of 2 versions (S1fix, S2fix); the item is of one shot, S1, whose version that goes on is S1fix'),
                        ('d_number', 7, 'what its closing was asked of is no version by name (7)'),
                        ('d_object', dict(S1='S1fix'), "what its closing was asked of is no version by name ({'S1': 'S1fix'})")):
    fid = closure.add(run, 'qc', 'S1', key, 'the lamp flickers', frames=[40, 52], version=ver)['id']
    closure.settle(run, fid, 'dismissed', 'rule', 'the contract plans a lamp that fails at frame 40')
    refused(fid, words, run=run)
bare_run = wg_run()
refused(wg_ruled(bare_run, 'l_nothing', dict(version=['S1fix', 'S2fix'])), 'asked of S1fix, S2fix; ' + closing.NOTHING_GOES, run=bare_run)

# what stands in the field `shot` of an item is a shot of the scene only where it is a word and a shot of which the records say what goes on: anything
# else (nothing, an empty word, a dash, a number, a word that is no shot, a shot the records do not name, true, false, zero, a list, an object, no such
# field) is the shot of no version, an answer about one version does not close the item, and no value raises
run = wg_run(FIX, ('plan', dict(S1='S1fix')))
GONE = object()
odd_shots = [None, '', '-', 7, 'word', 'S9', True, False, 0, 1.5, ['S1'], dict(S1=1), GONE]
ids9 = [wg_seen(run, 'shot%d' % k, 'S1fix') for k in range(len(odd_shots))]
with closure.ledger(run) as d:
    for fid, val in zip(ids9, odd_shots):
        x = next(x for x in d['items'] if x['id'] == fid)
        if val is GONE:
            del x['shot']
        else:
            x['shot'] = val
for fid, val in zip(ids9, odd_shots):
    refused(fid, ONE_V % ('S1fix', repr(None if val is GONE else val)[:40], 'S1fix'), run=run)
for mode in ('report', 'act'):                              # ... and the enforcement of such a ledger runs to its end
    with closure.ledger(Path(shutil.copytree(run, tmp / ('wg_shots_' + mode)))) as d:
        assert sorted(closing.enforce(tmp / ('wg_shots_' + mode), dict(closure_standard=mode), d)) == (sorted(ids9) if mode == 'act' else [])
# the version the seats of closure_verify were asked of is the record's own word: a record that names none, or names it by a number or a list, closes nothing
for key, ver, words in (('v_none', None, 'its closing names neither a version nor a report that it was asked of'), ('v_empty', '', 'its closing names neither a version nor a report that it was asked of'),
                        ('v_number', 7, 'what its closing was asked of is no version by name (7)'), ('v_gone', GONE, 'its closing names neither a version nor a report that it was asked of')):
    fid = wg_seen(run, key, 'S1fix')
    with closure.ledger(run) as d:
        x = next(x for x in d['items'] if x['id'] == fid)
        if ver is GONE:
            del x['verify']['version']
        else:
            x['verify']['version'] = ver
    r = row_of(fid, run)
    assert r['kind'] == 'note_not_followed' and r['record']['open_reason']['class'] == 'unverified', (key, r)
print('an item of no shot is closed by an answer about every version that goes on, each once, and by nothing less; what stands in `shot` is a shot only where it is\n'
      '  a word and a shot the records name (thirteen other values close nothing and raise nothing); a record of the seats of closure_verify that names no\n'
      '  version by a word closes nothing', flush=True)

# a closing asked of a REPORT (K1): followed only where the item itself names that report (`report`, written when the item was born), the closing names the
# same path, a plain path inside the run, the file is there and its bytes are the bytes that were read (`asked_of.pin`). (Stand-in for the writer: a note by
# `intake` with the closing of a program of the run, the form of the ledger's intake for a proof of the scene as a whole. No program on this head writes it.)
run = wg_run(FIX, ('plan', dict(S1='S1fix')))
REPORT, BYTES = 'reports/proof.json', b'{"energy": "within the limit"}\n'
sha = lambda b: __import__('hashlib').sha256(b).hexdigest()  # noqa: E731
(run / 'reports').mkdir()
(run / REPORT).write_bytes(BYTES)
(run / 'reports' / 'other.json').write_bytes(BYTES)
(run / 'reports' / 'folder.json').mkdir()
(tmp / 'outside.json').write_bytes(BYTES)
(run / 'reports' / 'link.json').symlink_to(tmp / 'outside.json')
PIN = sha(BYTES)


def wg_report(key, of, report=REPORT, shot=None, by='intake', run_=None):
    """An item that the program that made it tied to a report of the run (`report`), settled as a note by `by` with a closing asked of `of`."""
    return wg_ruled(run_ or run, key, of, shot=shot, by=by, **({} if report is None else {'report': report}))


k_right = wg_report('k_right', dict(report=REPORT, pin=PIN))
k_shot = wg_report('k_shot', dict(report=REPORT, pin=PIN, version='S1fix'), shot='S1')
k_rule = wg_report('k_rule', dict(report=REPORT, pin=PIN), by='rule')
k_null = wg_report('k_null', dict(report=REPORT, pin=PIN, version=None))                    # (the form with `version` written as nothing: a report's pin and no version)
for fid in (k_right, k_shot, k_rule, k_null):
    r = row_of(fid, run)
    assert r['kind'] == 'closed_rule' and r['record']['closing']['asked_of']['report'] == REPORT and r['record']['closing']['asked_of']['pin'] == PIN, r
ASKED = 'its closing was asked of the report %s' % REPORT
for key, of, kw, words in (
        ('k_nopin', dict(report=REPORT), {}, ASKED + ' and does not name the file that was read (`asked_of.pin`)'),
        ('k_badpin', dict(report=REPORT, pin='the right one'), {}, ASKED + ' and does not name the file that was read (`asked_of.pin`)'),
        ('k_upper', dict(report=REPORT, pin=PIN.upper()), {}, ASKED + ' and does not name the file that was read (`asked_of.pin`)'),
        ('k_otherpin', dict(report=REPORT, pin='c' * 64), {}, ASKED + ' as the file cccccccccccc; the run holds another file there now (%s): it was made again since, and nobody read that one' % PIN[:12]),
        ('k_other_path', dict(report='reports/other.json', pin=PIN), {}, 'its closing was asked of the report reports/other.json; the report of the item is ' + REPORT),
        ('k_noreport', dict(report=REPORT, pin=PIN), dict(report=None), 'its closing was asked of a report (%s), and the item names no report of its own (`report`)' % REPORT),
        ('k_number', dict(report=REPORT, pin=PIN), dict(report=7), 'its closing was asked of a report (%s), and the item names no report of its own (`report`)' % REPORT),
        ('k_abs', dict(report=str(tmp / 'outside.json'), pin=PIN), dict(report=str(tmp / 'outside.json')), 'the report its closing names (%s) is no plain path inside the run' % str(tmp / 'outside.json')[:120]),
        ('k_dots', dict(report='reports/../reports/proof.json', pin=PIN), dict(report='reports/../reports/proof.json'), 'the report its closing names (reports/../reports/proof.json) is no plain path inside the run'),
        ('k_up', dict(report='../outside.json', pin=PIN), dict(report='../outside.json'), 'the report its closing names (../outside.json) is no plain path inside the run'),
        ('k_link', dict(report='reports/link.json', pin=PIN), dict(report='reports/link.json'), 'the report its closing names (reports/link.json) leads out of the run: it is not read'),
        ('k_gone', dict(report='reports/gone.json', pin=PIN), dict(report='reports/gone.json'), 'the report its closing names (reports/gone.json) is not there'),
        ('k_folder', dict(report='reports/folder.json', pin=PIN), dict(report='reports/folder.json'), 'the report its closing names (reports/folder.json) is not there'),
        ('k_older', dict(report=REPORT, pin=PIN, version='S1a'), dict(shot='S1'), 'cured on S1a (%s); no record of the version that goes on, S1fix, says that it was built from it' % PIN[:12]),
        ('k_noshot', dict(report=REPORT, pin=PIN, version='S1fix'), {}, ONE_V % ('S1fix', 'None', 'S1fix'))):
    refused(wg_report(key, of, **kw), words, run=run)
# ... ONE field, two readings: where a closing names a report AND a version, its `pin` is read as the report's bytes here and as the version's saved file by
# the reading of a rule's closing (file_of). Where the lock's own check states its file, a report's digest is not that file, and the closing is refused
# (it errs to open). No program on this head writes both; a writer that wants both pinned needs a field of its own for one of them
both = wg_run(('5-fix', dict(shots=dict(S1=dict(version='S1fix', dir=str(tmp / 'wg_both_locks' / 'lock_S1fix' / 'work' / 'out'))))))
closure.write(tmp / 'wg_both_locks' / 'lock_S1fix' / 'work' / 'out' / 'check' / 'check.json', dict(blend_sha256='d' * 64))
(both / 'reports').mkdir()
(both / REPORT).write_bytes(BYTES)
r = row_of(wg_report('k_both', dict(report=REPORT, pin=PIN, version='S1fix'), shot='S1', run_=both), both)
assert r['kind'] == 'note_not_followed' and r['record']['open_reason']['class'] == 'unverified' and 'dddddddddddd' in r['record']['open_reason']['detail'], r
# ... the very same bytes written again are the same report; another report at the path is one nobody read (so in a solo scene, where the proof made again
# sets the report aside and writes another under its path: the closing over the report that was set aside does not stand); a report that is gone is none
(run / REPORT).write_bytes(BYTES)
assert all(row_of(fid, run)['kind'] == 'closed_rule' for fid in (k_right, k_shot, k_rule)), 'the same bytes made again read as followed'
(run / REPORT).rename(run / 'reports' / 'proof.aside1.json')
(run / REPORT).write_bytes(b'{"energy": "above the limit"}\n')
AGAIN_ = ASKED + ' as the file %s; the run holds another file there now (%s): it was made again since, and nobody read that one' % (PIN[:12], sha(b'{"energy": "above the limit"}\n')[:12])
for fid in (k_right, k_shot, k_rule):
    refused(fid, AGAIN_, run=run)
with closure.ledger(Path(shutil.copytree(run, tmp / 'wg_report_act'))) as d:
    left9 = closing.enforce(tmp / 'wg_report_act', dict(closure_standard='act'), d)
    assert {k_right, k_shot, k_rule} <= set(left9) and all(x['state'] == 'left' and x['open_reason'] == {'class': 'unverified', 'detail': AGAIN_}
                                                           for x in d['items'] if x['id'] in (k_right, k_shot, k_rule)), left9
(run / REPORT).unlink()
for fid in (k_right, k_shot, k_rule):
    refused(fid, 'the report its closing names (%s) is not there' % REPORT, run=run)
print('a closing asked of a report: followed where the item names that report itself, the path is a plain one inside the run and the file there is the file that\n'
      '  was read; not with no pin, a word or upper case for it, another pin, another path, no report on the item, a path outside the run, with `..`, through a\n'
      '  link that leads out, to nothing or to a folder, nor with a version beside it that does not go on; the same bytes made again are the same report, another\n'
      '  report at the path is one nobody read, a report that is gone is none', flush=True)

# the reader's own closing and a writer's. The reader writes a closing only on an item that carries none or carries the reader's own (its mark, READ, is
# the digest of that very closing); it rewrites its own when its reading changes; a closing that a writer puts on the item AFTER the reader marked one is
# the writer's (the mark no longer fits) and stays byte for byte, with "report" as with "act"; the reader's reading then goes beside it (READ_AS)
for mode in ('report', 'act'):
    run = wg_run(FIX)
    cfg9 = dict(closure_standard=mode)
    fid = wg_seen(run, 'mine', 'S1fix')
    with closure.ledger(run) as d:
        assert closing.enforce(run, cfg9, d) == []
    x = next(x for x in closure.load(run)['items'] if x['id'] == fid)
    assert x['closing']['by'] == ['vs_a', 'vs_b'] and x[closing.READ] == closing._mark(x['closing']) and closing.READ_AS not in x and x['state'] == 'note', x
    # ... its reading changes (the seats of a later version that goes on have answered): the reader's own closing is written again, and marked again
    stage_rec(run / 'stage' / '5-reopen.json', REOPEN[1])
    seated(run, 'vs_c', 'vs_d')
    with closure.ledger(run) as d:
        y = next(y for y in d['items'] if y['id'] == fid)
        y.update(after_version='S1fixre1', verify=dict(y['verify'], version='S1fixre1', before='S1fix', votes=[dict(name=n, outcome='cured', reason='seen') for n in ('vs_c', 'vs_d')]))
        assert closing.enforce(run, cfg9, d) == []
    x2 = next(x for x in closure.load(run)['items'] if x['id'] == fid)
    assert x2['closing']['by'] == ['vs_c', 'vs_d'] and x2['closing']['asked_of']['version'] == 'S1fixre1' and x2[closing.READ] == closing._mark(x2['closing']) != x[closing.READ], x2
    # ... a writer puts its closing on the item (a program of the run, through the ledger's door): from then on the closing is the writer's
    THEIRS = dict(question='Do the two still cross?', asked_of=dict(version='S1fixre1', proof='e' * 64), by='rule:check_twin', author=None, answer='cured', evidence=['compose/shots/S1fixre1/S1.json'])
    closure.settle(run, fid, 'note', 'intake', 'the check made again passes', after='cured', after_version='S1fixre1', closing=THEIRS)
    for _ in range(2):
        with closure.ledger(run) as d:
            assert closing.enforce(run, cfg9, d) == []
        x3 = next(x for x in closure.load(run)['items'] if x['id'] == fid)
        assert x3['closing'] == THEIRS and x3.get(closing.READ) != closing._mark(x3['closing']) and x3[closing.READ_AS]['by'] == ['vs_c', 'vs_d'] and x3['state'] == 'note', (mode, x3)
print('the reader writes over its own closing (its mark is the digest of that closing) and over no other: one that a writer put on the item after the mark stays\n'
      '  byte for byte with "report" and with "act", and the reader\'s reading stands beside it', flush=True)

# one item, one reading, and the readings come to rest. What a pass of the enforcement writes can change what the next reading finds: an owner's repair
# stands while the finding that the review of the new version raised on the same element is dismissed; where that dismissal is no closing (a seat that
# was shown no picture of it) the standard leaves the finding, and the repair is then one that was raised again. The passes can only LEAVE: the one
# state a pass writes is `left`, an item that is left is never read as a closing again, and no pass closes an item
run = wg_run(('5-fix', wg_fx(S1='S1aowner1')))
seated(run, 'triage_S1', 'ownercheck1_ck_0', 'ownercheck2_ck_0')
for source, key, text, more, (state, by, why) in (
        ('election', 'ck_0', 'the flame is uniform', dict(version='S1a', element='the flame', question='Are the flames uniform?'), ('repair', 'owner', 'confirmed on S1aowner1')),
        ('relock', 'ck_2', 'the flame crowns are uniform', dict(version='S1aowner1', element='the flame'), ('dismissed', 'triage_S1', 'as planned')),
        ('real', 'open1', 'the wall is flat', dict(version='S1aowner1'), ('open', None, None))):
    fid = closure.add(run, source, 'S1', key, text, **more)['id']
    if state != 'open':
        closure.settle(run, fid, state, by, why)
with closure.ledger(run) as d:
    next(x for x in d['items'] if x['id'] == 'election:S1:ck_0')['owner_checks'] = [dict(votes=[dict(name=n, answer=dict(outcome='cured')) for n in ('ownercheck1_ck_0', 'ownercheck2_ck_0')])]
    # the open finding carries an answer of two seats that saw it cured: a reading, and no pass makes a settlement of it
    next(x for x in d['items'] if x['id'] == 'real:S1:open1').update(verify=dict(version='S1aowner1', before='S1a', outcome='cured', question=QV, votes=[
        dict(name=n, outcome='cured', reason='seen') for n in ('vs_a', 'vs_b')]))
kinds9 = lambda d=None: {r['id'].split(':')[-1]: r['kind'] for r in closing.classify(run, d)}  # noqa: E731
assert kinds9()['ck_0'] == 'closed_evidence' and kinds9()['ck_2'] == 'single_seat', kinds9()
d = closure.load(run)
assert closing.enforce(run, dict(closure_standard='report'), d) == [] and kinds9(d)['ck_0'] == 'closed_evidence' and [x['state'] for x in d['items']] == ['repair', 'dismissed', 'open']
d = closure.load(run)
first_pass = closing._enforce(run, dict(closure_standard='act'), copy.deepcopy(d))
assert first_pass == (['relock:S1:ck_2'], True), 'one pass leaves the dismissal that is no closing, and the repair still stands in it: %r' % (first_pass,)
changed = closing.enforce(run, dict(closure_standard='act'), d)
by_id = {x['id'].split(':')[-1]: x for x in d['items']}
assert changed == ['relock:S1:ck_2', 'election:S1:ck_0'] and by_id['ck_0']['state'] == 'left' and by_id['ck_0']['open_reason']['class'] == 'still' \
    and 'the review of the new version raised it again: relock:S1:ck_2' in by_id['ck_0']['open_reason']['detail'], (changed, by_id['ck_0'])
assert by_id['open1']['state'] == 'open', 'an open finding that two seats saw cured is not settled by a pass: %r' % by_id['open1']
snap = json.dumps(d, sort_keys=True)
assert closing.enforce(run, dict(closure_standard='act'), d) == [] and json.dumps(d, sort_keys=True) == snap and closing._enforce(run, dict(closure_standard='act'), d) == ([], False), \
    'at rest: the same call again writes nothing'
# ... over every ledger of this test: the only state the enforcement writes is `left`, a second call writes nothing, and no item is closed by it. (The
# ledgers of the rows about a record that cannot be read or a reading that raises are named, each with its error: none is passed over in silence.)
unheld9 = {}
for run_ in sorted(p_ for p_ in tmp.iterdir() if (p_ / 'findings.json').is_file() and not p_.name.startswith('wg_')):
    for mode in ('report', 'act'):
        try:
            d = closure.load(run_)
            was9 = {x['id']: x['state'] for x in d['items']}
            theirs9 = {x['id']: copy.deepcopy(x['closing']) for x in d['items'] if isinstance(x.get('closing'), dict) and x.get(closing.READ) != closing._mark(x['closing'])}
            changed = closing.enforce(run_, dict(BOTH, closure_standard=mode), d)
        except Exception as e:
            unheld9[run_.name] = type(e).__name__
            continue
        now9 = {x['id']: x['state'] for x in d['items']}
        over9 = [x['id'] for x in d['items'] if x['id'] in theirs9 and x.get('closing') != theirs9[x['id']]]
        assert over9 == [], 'the enforcement wrote over a closing it did not write (%s, %s): %s' % (run_.name, mode, over9)
        assert {k for k in was9 if now9[k] != was9[k]} == set(changed) and all(now9[k] == 'left' for k in changed) and (mode == 'act' or not changed), (run_.name, mode, changed)
        snap = json.dumps(d, sort_keys=True, default=str)
        assert closing.enforce(run_, dict(BOTH, closure_standard=mode), d) == [] and json.dumps(d, sort_keys=True, default=str) == snap, (run_.name, mode, 'a second call wrote')
assert unheld9 == UNHELD9, unheld9
# ... by value, the closings that the stage of a round wrote and that the reader reads from the answer of the seats of closure_verify on the item (the same
# names): before this was built the enforcement wrote its own record over them, with "report" as with "act" (the names stayed, `asked_of` lost the frames
# the stage asked on, `margin` and `question` were the reader's). They stay as the stage wrote them, and the reader's reading stands beside them
SEVEN = ('v_names', 'v_rows', 'v_pin', 'u_restated', 'u_restated_carried', 'z_unmarked_cured', 'z_unmarked_cured_rows')
wrote9 = {x['id'].split(':')[-1]: copy.deepcopy(x['closing']) for x in closure.load(tmp / 'again')['items'] if x['id'].split(':')[-1] in SEVEN}
assert sorted(wrote9) == sorted(SEVEN) and all(c['asked_of'].get('frames') == [80, 96] and c.get('margin') and c.get('question') for c in wrote9.values()), wrote9
for mode in ('report', 'act'):
    d = closure.load(tmp / 'again')
    closing.enforce(tmp / 'again', {'closure_standard': mode}, d)
    for x in d['items']:
        k = x['id'].split(':')[-1]
        if k in SEVEN:
            assert x['closing'] == wrote9[k] and x['by'] == 'reopen' and closing.READ not in x and x[closing.READ_AS]['by'] == wrote9[k]['by'] \
                and 'frames' not in x[closing.READ_AS]['asked_of'] and x[closing.READ_AS]['question'] != wrote9[k]['question'], (mode, k, x)
# ... readings that never come to rest are not settled: it raises, and no ledger of such readings is carried as settled
keep9, flip = closing.classify, [0]


def restless(run_, d=None, drop=2):
    flip[0] += 1
    return [dict(r, record=dict(r['record'] or {}, turn=flip[0])) for r in keep9(run_, d, drop)]


closing.classify = restless
try:
    d = closure.load(run)
    try:
        closing.enforce(run, dict(closure_standard='act'), d)
        raise SystemExit('readings that never come to rest were carried as settled')
    except ValueError as e:
        assert 'did not come to rest in %d passes' % (len(d['items']) + 2) in str(e), e
    d = closure.load(run)
    was9 = copy.deepcopy(d['items'])
    out9 = closing.enforced(run, dict(closure_standard='report'), d)
    assert out9[0] == [] and str(out9[1]['unread']).startswith('ValueError(') and d['items'] == was9, out9
finally:
    closing.classify = keep9
print('the readings come to rest: a pass can only leave, a finding that is left is no longer what another reading counted on (an owner\'s repair whose\n'
      '  element the review raised again is left by the second pass), no pass closes an item, the same call again writes nothing, over every ledger of this\n'
      '  test; readings that never come to rest raise', flush=True)


# MADE UP, counted apart. The rows whose closing names a task `notmade` (by "rule:notmade": a program's task that this test seats by hand) are on a form
# that no run writes: no program of the tree makes a task of that name. They hold the reader's rule for a closing that names a program's task of the run
# that ended with a report, on a stand-in name; they are no evidence of what a run leaves, and are to be made again on the form a run writes (the task
# the composition names for its own check) once a tree with that form is what this test runs on.
made_up = sorted((p_.name, sum(1 for x in json.loads((p_ / 'findings.json').read_text())['items'] if 'rule:notmade' in json.dumps(x))) for p_ in tmp.iterdir()
                 if (p_ / 'findings.json').is_file() and 'rule:notmade' in (p_ / 'findings.json').read_text())
assert (len(made_up), sum(n for _, n in made_up)) == (12, 50), made_up
print('MADE UP (a form no run writes), counted apart: 50 findings in 12 ledgers of this test carry a closing by the task `notmade`, a name this test seats by hand', flush=True)
print('closing_standard: ok')
