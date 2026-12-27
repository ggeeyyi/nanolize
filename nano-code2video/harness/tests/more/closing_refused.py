# Copyright (c) 2026 NVIDIA CORPORATION & AFFILIATES. All rights reserved.
# SPDX-License-Identifier: Apache-2.0

"""closing.py: a fix version is kept or dropped whole. With closure_refuse_repeat a drop of one element must hold
when the look is asked again before it refuses the version; with closure_refused_cures what a refused version had
cured stays on record with the findings. Judges are stand-ins; the looks are records written here. Without the
keys nothing is asked and nothing is written."""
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

tmp = Path(tempfile.mkdtemp(prefix='closing_refused-'))
lib.C.S = tmp / 's'
quiet = lambda *a, **k: None  # noqa: E731
BOTH = dict(fable=True)                                # two families of judges, three seats each
FAMS = ('codex', 'claude')


def rec(codex, claude, what='the grip', **kw):
    """The record of a close look: so many of three judges of each family reject the element."""
    raised = max(codex, claude) >= 2
    return dict(dict(status='examined', what=what, kind='contact', named='contact', findings=['touches (2 of 6 judges): it floats'] if raised else [],
                     level='address' if min(codex, claude) >= 2 else 'advise' if raised else 'none', frame=40,
                     votes=dict(codex=dict(asked=3, answered=3, fail=codex), claude=dict(asked=3, answered=3, fail=claude))), **kw)


def scene(name):
    """A shot whose first look raised the lamp (it went to the author), the lid (open) and the hinge (it went to the
    author); nobody had a finding about the grip. The fix cures the lamp and the lid, and in its look the grip passes
    two judges fewer and the hinge three fewer."""
    run = tmp / name
    run.mkdir()
    first = dict(t0=rec(0, 0), t1=rec(0, 3, what='the lamp'), t2=rec(0, 2, what='the lid'), t3=rec(0, 2, what='the hinge'))
    fix = dict(t0=rec(1, 1), t1=rec(0, 0, what='the lamp'), t2=rec(0, 1, what='the lid'), t3=rec(2, 3, what='the hinge'))
    d = pilots.load(run)
    d['looks']['S1a'], d['looks']['S1fix'] = dict(shot='S1', close=first), dict(shot='S1', close=fix)
    pilots.save(run, d)
    pilots.write(pilots.state_file(run, 'S1', 'S1a'), dict(tag='S1a', sid='S1', elements=[dict(k=k) for k in first]))
    closure.follow(run, 'S1', 'S1a')
    for k in ('t1', 't3'):
        closure.settle(run, 'close:S1:%s' % k, 'note', 'triage_S1', 'for the author of the fix')
    judges = lambda k: [dict(name='close_S1fix_%s_%s%d' % (k, m, j), family=m) for m in FAMS for j in range(3)]  # noqa: E731
    pilots.write(pilots.state_file(run, 'S1', 'S1fix'), dict(tag='S1fix', sid='S1', lock=str(run / 'lock'), elements=[
        dict(k=k, kind='contact', named='contact', what=fix[k]['what'], source='plan', picture=str(run / ('crop_%s.png' % k)), judges=judges(k)) for k in fix]))
    return run


item = lambda run, k: next(x for x in closure.items(run, 'S1') if x['id'] == 'close:S1:' + k)  # noqa: E731
card = [i['id'] for i in pilots.cards(False)['contact']['items']]
said = lambda fail: dict(checks=[dict(id=card[0], verdict='fail' if fail else 'pass', note='it floats' if fail else 'none')],  # noqa: E731
                         accept='fail' if fail else 'pass', reason='it floats' if fail else 'none')
# what the first panel of the fix look answered: one judge of each family rejects the grip; the hinge 2 and 3
FIRST = {'close_S1fix_t0_%s%d' % (m, j): said(j == 0) for m in FAMS for j in range(3)}
FIRST.update({'close_S1fix_t3_codex%d' % j: said(j < 2) for j in range(3)})
FIRST.update({'close_S1fix_t3_claude%d' % j: said(True) for j in range(3)})


def compared(run, cfg):
    """What Closure.second() saves when it compares the two looks, with the key on."""
    judged = []
    worse = closure.compare_looks(run, 'S1', 'S1a', 'S1fix', 2, [], None, judged=judged)
    assert worse == closure.compare_looks(run, 'S1', 'S1a', 'S1fix', 2, [], None), 'the key changes nothing in what the rule says'
    return dict(stage='done', before='S1a', after='S1fix', worse=worse, judged=judged)


def again(name, second, cfg=None):
    """The look at the fix is asked again; `second`: {seat: rejects}, a seat that is missing ended without an answer."""
    run, cfg, asked = scene(name), cfg or dict(BOTH, closure_refuse_repeat=1), []
    st2 = compared(run, cfg)
    got = dict(FIRST, **{n: said(f) for n, f in second.items()})
    stands = closing.refuse_check(run, cfg, 'S1', st2, ask=lambda n, prompt, pics, schema, **kw: asked.append((n, schema, kw['model'], [x for _, x in pics])),
                                  answer=got.get, finished=lambda n: True, sleep=quiet, log=quiet)
    return run, st2, stands, asked


# ---------------------------------------------------------------- 1. the rule, and what is asked
run, st2, stands, asked = again('back', {'closew_S1fix_t0_%s%d' % (m, j): False for m in FAMS for j in range(3)})
assert st2['worse'] == ['the grip passes 4 of 6 judges, before it passed 6 of 6', 'the hinge passes 1 of 6 judges, before it passed 4 of 6'], st2['worse']
assert [k for k, _ in st2['judged']] == ['t0', 't3']
assert [a[0] for a in asked] == ['closew_S1fix_%s_%s%d' % (k, m, j) for k in ('t0', 't3') for m in FAMS for j in range(3)], asked
assert asked[0][1] == 'close_schema.json' and asked[0][3] == ['CROP.png'] and {a[2] for a in asked} == set(FAMS), 'the same answer form, the element\'s own picture, both families'
res = closure.read(closing.refuse_file(run, 'S1', 'S1fix'))
assert res['elements'][0]['prompt'] == pilots.question(res['elements'][0]['element']), 'the question of the look itself'
assert res['elements'][0]['about'] == [] and res['elements'][1]['about'] == ['close:S1:t3'], 'nobody had a finding about the grip; the hinge had one'
r = res['result']['t0']
assert r['verdict'] == 'not_held' and r['before'] == [6, 0] and r['first'] == [4, 2] and r['second'] == [6, 0] and r['both'] == [10, 2], r
assert stands == [res['result']['t3']['sentence']] and res['result']['t3']['verdict'] == 'unconfirmed' and 'gave no answer' in stands[0], \
    'the grip\'s drop did not hold; the hinge\'s panel was silent, so the first look\'s word stands'
assert closing.refuse_check(run, dict(BOTH, closure_refuse_repeat=1), 'S1', st2, ask=lambda *a, **k: 1 / 0, answer=FIRST.get, finished=lambda n: True, sleep=quiet,
                            log=quiet) == stands, 'asked once: a second call reads the saved answer'
print('a drop of one element: the look is asked again with its own question; a drop that the second panel does not show is taken back', flush=True)

# ---------------------------------------------------------------- 2. a drop that holds, and a silent panel
sec = {'closew_S1fix_t0_%s%d' % (m, j): j == 0 for m in FAMS for j in range(3)}
sec.update({'closew_S1fix_t3_%s%d' % (m, j): True for m in FAMS for j in range(3)})
run, st2, stands, _ = again('held', sec)
res = closure.read(closing.refuse_file(run, 'S1', 'S1fix'))['result']
assert res['t0']['verdict'] == 'held' and res['t0']['both'] == [8, 4] and res['t3']['verdict'] == 'held' and res['t3']['both'] == [1, 11], res
assert stands == ['the grip passes 8 of 12 judges, before it passed 6 of 6 (two looks at the fix)',
                  'the hinge passes 1 of 12 judges, before it passed 4 of 6 (two looks at the fix)'], stands

run, st2, stands, _ = again('half', {'closew_S1fix_t0_codex0': True, 'closew_S1fix_t0_codex1': False, 'closew_S1fix_t0_codex2': False,
                                    'closew_S1fix_t0_claude0': False, 'closew_S1fix_t0_claude1': False, 'closew_S1fix_t0_claude2': False})
r = closure.read(closing.refuse_file(run, 'S1', 'S1fix'))['result']['t0']
assert r['verdict'] == 'not_held' and r['both'] == [9, 3] and len(stands) == 1, 'three of twelve are one and a half of six: fewer than closure_drop'

run, st2, stands, asked = again('silent', {})
assert len(asked) == 12 and len(stands) == 2 and all('gave no answer' in s for s in stands), 'a panel that did not answer frees no version'
print('a drop that both panels show stands, with both counts; a silent panel leaves the first look\'s word', flush=True)

# ---------------------------------------------------------------- 3. what is not a count of judges, and the key off
run = scene('gone')
d = pilots.load(run)
d['looks']['S1fix']['close']['t0'] = dict(status='failed', what='the grip', error='the element covers no pixel of frame 40')
pilots.save(run, d)
st2 = compared(run, {})
assert st2['worse'][0] == 'the grip is no longer in the frames it was looked at in' and [k for k, _ in st2['judged']] == ['t3']
asked = []
stands = closing.refuse_check(run, dict(BOTH, closure_refuse_repeat=1), 'S1', st2, ask=lambda n, *a, **k: asked.append(n), answer=FIRST.get, finished=lambda n: True,
                              sleep=quiet, log=quiet)
assert len(asked) == 6 and all('_t3_' in n for n in asked) and stands[0] == st2['worse'][0], 'an element that left the frame is a measure: nobody is asked about it again'
run = scene('nowait')
st2 = compared(run, {})
assert closing.refuse_check(run, dict(BOTH, closure_refuse_repeat=1, closure_wait_min=0), 'S1', st2, ask=lambda *a, **k: 1 / 0, sleep=quiet, log=quiet) == st2['worse'], \
    'no minutes to wait: nobody is asked'
for bad in (dict(closure_refuse_repeat=-1), dict(closure_refuse_repeat='yes'), dict(closure_refused_cures='on')):
    try:
        closure.validate(bad)
        raise SystemExit('accepted %r' % bad)
    except ValueError:
        pass
closure.validate(dict(closure_refuse_repeat=1, closure_refused_cures='act'))
print('a measure is not asked about again; without minutes nobody is asked', flush=True)

# ---------------------------------------------------------------- 3b. the look before is one look as well (value 2)
def twice(name, second, before):
    """As again(), with closure_refuse_repeat 2 and a look at S1a that left its pictures and its seats on record.
    before: {seat of the second panel of S1a: rejects}."""
    run = scene(name)
    first = pilots.load(run)['looks']['S1a']['close']
    for k in first:
        (run / ('crop0_%s.png' % k)).write_bytes(b'png')
    pilots.write(pilots.state_file(run, 'S1', 'S1a'), dict(tag='S1a', sid='S1', lock=str(run / 'lock0'), elements=[
        dict(k=k, kind='contact', named='contact', what=first[k]['what'], source='plan', picture=str(run / ('crop0_%s.png' % k)),
             judges=[dict(name='close_S1a_%s_%s%d' % (k, m, j), family=m) for m in FAMS for j in range(3)]) for k in first]))
    cfg, asked = dict(BOTH, closure_refuse_repeat=2), []
    st2 = compared(run, cfg)
    got = dict(FIRST, **{'close_S1a_t0_%s%d' % (m, j): said(False) for m in FAMS for j in range(3)})       # the grip's first look: 6 of 6
    got.update({n: said(f) for n, f in dict(second, **before).items()})
    stands = closing.refuse_check(run, cfg, 'S1', st2, ask=lambda n, prompt, pics, schema, **kw: asked.append((n, prompt, [str(x) for x, _ in pics])),
                                  answer=got.get, finished=lambda n: True, sleep=quiet, log=quiet)
    return run, stands, asked, closure.read(closing.refuse_file(run, 'S1', 'S1fix'))


GRIP = {'closew_S1fix_t0_%s%d' % (m, j): j == 0 for m in FAMS for j in range(3)}       # the fix look again: two of six reject, as the first time
run, stands, asked, res = twice('both', GRIP, {'closev_S1fix_t0_%s%d' % (m, j): j == 0 for m in FAMS for j in range(3)})
names = [a[0] for a in asked]
assert names[:12] == ['close%s_S1fix_t0_%s%d' % (w, m, j) for w in 'wv' for m in FAMS for j in range(3)], names
e = res['elements'][0]
assert asked[6][1] == pilots.question(e['look_before']['element']) and asked[6][2] == [str(run / 'crop0_t0.png')], 'the look before: its own question and its own picture'
r = res['result']['t0']
assert r['verdict'] == 'not_held' and r['both'] == [8, 4] and r['before_second'] == [4, 2] and r['before_both'] == [10, 2], r
assert not any('the grip' in s for s in stands), 'the version before, asked again, passes two judges fewer itself: four of six against five of six is no drop of two'

run, stands, asked, res = twice('before_holds', GRIP, {'closev_S1fix_t0_%s%d' % (m, j): False for m in FAMS for j in range(3)})
r = res['result']['t0']
assert r['verdict'] == 'held' and r['before_both'] == [12, 0] and stands[0] == 'the grip passes 8 of 12 judges, before it passed 12 of 12 (two looks at the fix, two at the version before)', (r, stands)

run, stands, asked, res = twice('before_silent', GRIP, {})
r = res['result']['t0']
assert r['verdict'] == 'held' and 'before_both' not in r and stands[0] == 'the grip passes 8 of 12 judges, before it passed 6 of 6 (two looks at the fix)', \
    'nobody of the second panel of the look before answered: its first look stands alone'
assert sum(n.startswith('closev_') for n in [a[0] for a in asked]) == 12, 'both elements\' looks before were asked'

run, st2, stands, asked = again('one', GRIP)
assert not any(a[0].startswith('closev_') for a in asked) and 'look_before' not in closure.read(closing.refuse_file(run, 'S1', 'S1fix'))['elements'][0], 'value 1 asks the fix look only'
closure.validate(dict(closure_refuse_repeat=2))
print('value 2: the look before is asked again too, and two looks are compared with two looks', flush=True)

# ---------------------------------------------------------------- 4. what the refused version had cured
WHY = 'the grip passes 8 of 12 judges, before it passed 6 of 6 (two looks at the fix)'


def refused(name, mode):
    """The fix stage has chosen: S1 delivers S1a, the look at S1fix refused it. Closure.lost() as sched.py calls it."""
    run = scene(name)
    closure.write(run / 'closure' / 'S1' / 'second_S1fix.json', dict(stage='done', before='S1a', after='S1fix', worse=[WHY]))
    cfg = dict(BOTH, **({'closure_refused_cures': mode} if mode else {}))
    h = closure.Closure(dict(CFG=cfg, RUN=str(run), log=quiet))
    keep = str(run / 'lock_S1a' / 'x' / 'out')
    h.lost(dict(shots=dict(S1=dict(dir=keep, fix='rejected: the close look at the fix: ' + WHY))), dict(S1=dict(dir=keep)))
    return run, cfg


run, cfg = refused('off', None)
before = json.dumps(closure.load(run), sort_keys=True)
assert all('undelivered' not in x for x in closure.items(run, 'S1')) and 'undelivered' not in closure.summary(run, cfg), 'without the key: nothing'
assert closing.undelivered(run, cfg, 'S1', 'S1a', [dict(tag='S1fix', why=WHY)]) == [] and json.dumps(closure.load(run), sort_keys=True) == before

run, cfg = refused('report', 'report')
lamp, lid, hinge, grip = (next((x for x in closure.items(run, 'S1') if x['id'] == 'close:S1:' + k), None) for k in ('t1', 't2', 't3', 't0'))
assert grip is None, 'the grip was no finding of the delivered version'
assert lamp['state'] == 'note' and lamp['undelivered'] == dict(version='S1fix', passes=[6, 0], before=[3, 3], refused=WHY, margin=None), lamp
assert lid['state'] == 'open' and lid['undelivered']['passes'] == [5, 1] and 'fewer than 2 judges' in lid['undelivered']['margin'], 'a cure that one judge decides says so'
assert 'undelivered' not in hinge, 'the look at the refused version raises the hinge: nothing was cured there'
assert [x['id'] for x in closure.summary(run, cfg)['undelivered']] == ['close:S1:t1', 'close:S1:t2']
assert closing.undelivered(run, cfg, 'S1', 'S1a', [dict(tag='S1fix', why=WHY)]) == [], 'said once'

run, cfg = refused('act', 'act')
lamp, lid = item(run, 't1'), item(run, 't2')
assert lamp['state'] == 'left' and lamp['by'] == 'closure' and lamp['open_reason']['class'] == 'undelivered' and lamp['history'][-1]['state'] == 'note', lamp
assert lamp['why'] == ('cured in a version that was not delivered: the look at S1fix does not raise it (6 of 6 judges pass it there, 3 of 6 in the delivered '
                       'version); that version was not kept (%s)' % WHY), lamp['why']
assert lid['state'] == 'open' and lid['undelivered']['version'] == 'S1fix', 'an open finding stays open for the seats that follow'
out = closure._close(run, cfg, lambda it: 'no seat settled it')
lid = item(run, 't2')
assert lid['state'] == 'left' and lid['open_reason']['class'] == 'undelivered' and lid['why'].startswith('cured in a version that was not delivered: the look at S1fix') \
    and lid['why'].endswith('. no seat settled it'), lid
assert [x['id'] for x in out['undelivered']] == ['close:S1:t1', 'close:S1:t2'] and [x['id'] for x in closure.load(run)['scene']['undelivered']] == ['close:S1:t1', 'close:S1:t2']
left = {x['id']: x['why'] for x in out['left']}
assert left['close:S1:t1'].startswith('cured in a version that was not delivered'), 'the list of what is left at delivery says so'
kinds = {r['id']: (r['kind'], (r['record'] or {}).get('open_reason', {}).get('class')) for r in closing.classify(run)}
assert kinds['close:S1:t1'] == ('open_reason', 'undelivered') and kinds['close:S1:t2'] == ('open_reason', 'undelivered'), kinds

# a version that is delivered loses nothing: the same shot with the fix kept
run = scene('kept')
closure.write(run / 'closure' / 'S1' / 'second_S1fix.json', dict(stage='done', before='S1a', after='S1fix', worse=[]))
h = closure.Closure(dict(CFG=dict(BOTH, closure_refused_cures='act'), RUN=str(run), log=quiet))
h.lost(dict(shots=dict(S1=dict(dir=str(run / 'lock_S1fix' / 'x' / 'out'), fix='accepted'))), dict(S1=dict(dir=str(run / 'lock_S1a' / 'x' / 'out'))))
assert all('undelivered' not in x for x in closure.items(run, 'S1'))
print('what a refused version had cured: on record with the finding, in the summary, and with act in the reason it is left with', flush=True)
print('closing_refused: ok')
