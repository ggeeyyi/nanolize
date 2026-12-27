# Copyright (c) 2026 NVIDIA CORPORATION & AFFILIATES. All rights reserved.
# SPDX-License-Identifier: Apache-2.0

"""closing.py on a whole scene: the stand-in scene of closure_scene.py (both judge families; S1 has an element that
every judge rejects in every version and a named thing that is never visible; the fix session of S2 hides a named
thing and leaves an element that 5 of 6 judges passed with 2 of 6), played three times.

A  `closure: "act"` and none of the keys of closing.py: the scene as closure_scene.py has it. The reference.
R  the same with every key of closing.py that has a "report": the same picks, the same reviews, the same states in
   the ledger and the same tasks but the seats the keys add; every item carries its record and the scene its count.
K  every key on ("act", the cure by drop, both repeats, the look before asked again): the look at the fix of S2 is
   asked again about the element that dropped, of both versions, and the drop holds; nothing is open at the end;
   no settlement that is no closing stands; every item that is left has a reason of the closed list.
V  the keys of K, and the verify seats say "cured": a problem they saw cured is closed on their answer, and the
   standard holds that answer against the run's own records of those seats. Here the tree's scheduler started the
   seats and wrote those records (the task's journal, the record of its end), under the names the votes carry.
H  the keys of K, and the standard's reading at the end of the scene raises an error: the scene is HELD as not
   settled. It ends as a scene with any other loss ends (the scheduler's last line names what it lacks, exit 0);
   the delivery and a record say that the settlement did not run; the ledger is not closed. Started again with
   the same error it is held again and nothing is doubled; started again without it, it is settled as K is."""
import json
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path

tree = Path(sys.argv[1]).resolve()
here = Path(__file__).resolve().parent
sys.path.insert(0, str(tree))
import c2vtree  # noqa: E402,F401
import closing   # noqa: E402

root = Path(tempfile.mkdtemp(prefix='closing_scene-'))
BASE = dict(fable=True, checks_for='all', election_short=False, inject=['tagged'], closure='act')
PLAY = dict(
    targets=dict(S2=[dict(part='BB_thing_02', mode='direct', what='a cube of the middle pile (stand-in: hide)'),
                     dict(part='AA_thing_01', mode='direct', what='a cube of the left pile (stand-in: no fault)'),
                     dict(box=[.4, .4, .6, .6], risk='contact', what='the cube that lies on its side (stand-in: pass)')]),
    seen=dict(S2={'1': False}),
    close=dict({'S2' + c: dict(t2=[0, 1]) for c in 'abc'}, S2fix=dict(t2=[1, 3])), finish=dict(S2=dict(t2=[1, 3])), asis=dict(S2=dict(t2=[0, 1])),
    card=dict(S1='three piles of boxes', S2='three piles of boxes (stand-in: no fault)'), motion=dict(S1=.002), round='new',
    again=dict(closew=dict(S2fix=dict(t2=[1, 3])), closev=dict(S2fix=dict(t2=[0, 1]))), verify='still there')
REPORT = dict(closure_standard='report', closure_label='report', closure_verify='report', closure_refused_cures='report')
ACT = dict(closure_standard='act', closure_label='act', closure_verify='act', closure_refused_cures='act', closure_cure='drop', closure_repeat=1,
           closure_refuse_repeat=2)
ADDED = ('label_', 'verify_', 'closew_', 'closev_', 'closeb_')


def scene(run, config, play=PLAY):
    env = dict(os.environ, CASE='healthy', CONFIG=json.dumps(config), PLUG=str(here / '_closing_scene.py'), PLAY=json.dumps(play))
    env.pop('KILL', None)
    p = subprocess.run([sys.executable, '-Bu', str(here / '_scene.py'), str(tree), str(run)], env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                       text=True, timeout=1500)
    assert p.returncode == 0 and (run / 'stop.flag').exists() and not (run / 'failed.flag').exists() and not (run / 'blocked.json').exists(), \
        'the scene with %s: exit %s\n%s' % (config, p.returncode, p.stdout[-5000:])
    return p.stdout


rd = lambda p: json.loads(Path(p).read_text())  # noqa: E731
ledger = lambda run: {x['id']: x for x in rd(run / 'findings.json')['items']}  # noqa: E731
tasks = lambda run: sorted(p.stem for p in (run / 'tasks').glob('*.json'))  # noqa: E731


def picks(run):
    st = lambda n: rd(run / 'stage' / (n + '.json'))  # noqa: E731
    return dict(look=st('3-look')['winner'], shots={sid: r['winner'] for sid, r in st('4-shots')['shots'].items()},
                fix={sid: [f['version'], f.get('fixed'), f.get('fix')] for sid, f in st('5-fix')['shots'].items()},
                finish={sid: v['winner'] for sid, v in st('5b-look')['look'].items()},
                reviews={p.name: p.read_text().replace(str(run), '<RUN>') for p in sorted((run / 'reviews').glob('*.md'))})


# ---------------------------------------------------------------- A: the reference, R: the keys report
A, R = root / 'A', root / 'R'
scene(A, BASE)
scene(R, dict(BASE, **REPORT))
pA, pR, gA, gR, tA, tR = picks(A), picks(R), ledger(A), ledger(R), tasks(A), tasks(R)
assert not [n for n in tA if n.startswith(ADDED)] and 'standard' not in rd(A / 'findings.json')['scene'], 'without the keys: no seat of closing.py and no count'
assert not [x for x in gA.values() if 'closing' in x or 'open_reason' in x], 'without the keys no item carries a record'
assert pR == pA, [k for k in pA if pR[k] != pA[k]]
more = sorted(set(tR) - set(tA))
assert not set(tA) - set(tR) and all(n.startswith(('label_', 'verify_')) for n in more), (sorted(set(tA) - set(tR))[:6], more[:10])
assert set(gR) == set(gA) and not [k for k in gA if (gR[k]['state'], gR[k]['by']) != (gA[k]['state'], gA[k]['by'])], \
    [(k, gA[k]['state'], gA[k]['by'], gR[k]['state'], gR[k]['by']) for k in gA if (gR[k]['state'], gR[k]['by']) != (gA[k]['state'], gA[k]['by'])][:6]
std = rd(R / 'findings.json')['scene']['standard']
rows = {r['id']: r for r in closing.classify(R)}
bare = [k for k, x in gR.items() if x['state'] != 'open' and rows[k]['record'] and not ('closing' in x or 'open_reason' in x)]
assert not bare, 'a report writes the record of every settlement: %s' % bare[:6]
seen = [n for n in more if n.startswith('verify_')]
asked = [x['id'] for x in gR.values() if isinstance(x.get('verify'), dict)]
assert bool(seen) == bool(asked), (seen, asked)
kinds = {}
for r in rows.values():
    kinds[r['kind']] = kinds.get(r['kind'], 0) + 1
print('report: the picks, reviews and ledger states of the scene without the keys; %d seats added (%s); the count: %s; kinds %s; %d problems put to verify seats'
      % (len(more), ', '.join(more[:6]), json.dumps(std, sort_keys=True)[:400], kinds, len(asked)), flush=True)

# ---------------------------------------------------------------- K: every key acts
K = root / 'K'
outK = scene(K, dict(BASE, **ACT))
pK, gK, tK, log = picks(K), ledger(K), tasks(K), (K / 'sched.log').read_text()
assert pK['shots'] == pA['shots'] and pK['look'] == pA['look'], (pK['shots'], pA['shots'])
# the fix of S2: the element that dropped is asked about again, in the fix version and in the version before
won = pA['shots']['S2']
again = sorted(n for n in tK if n.startswith(('closew_', 'closev_')))
want = sorted('close%s_S2fix_t2_%s%d' % (w, fam, j) for w in 'wv' for fam in ('codex', 'claude') for j in range(3))
assert [n for n in again if '_S2fix_' in n] == want, again
res = rd(K / 'closure' / 'S2' / 'refuse_S2fix.json')
r = res['result']['t2']
assert res['before'] == won and r['verdict'] == 'held' and r['first'] == [2, 4] and r['second'] == [2, 4] and r['both'] == [4, 8], r
assert r['before'] == [5, 1] and r['before_second'] == [5, 1] and r['before_both'] == [10, 2], r
words = pK['fix']['S2'][2]
assert pK['fix']['S2'][:2] == [won, False] and 'passes 4 of 12 judges, before it passed 10 of 12 (two looks at the fix, two at the version before)' in words \
    and 'BB_thing_02 (direct) was visible where the plan says and no longer is' in words, words
# the end of the scene: nothing open, no settlement that is no closing, every left item with a reason of the closed list
assert not [x for x in gK.values() if x['state'] == 'open'] and rd(K / 'findings.json')['scene']['tally']['open'] == 0
rows = {r['id']: r for r in closing.classify(K)}
weak = sorted(k for k, r in rows.items() if r['kind'] in closing.NOT_MET and r['kind'] != 'label_unchecked' and gK[k]['state'] != 'left')
assert not weak, [(k, rows[k]['kind'], gK[k]['state'], gK[k]['by']) for k in weak][:6]
left = {k: x for k, x in gK.items() if x['state'] == 'left'}
odd = sorted(k for k, x in left.items() if not (isinstance(x.get('open_reason'), dict) and x['open_reason'].get('class') in closing.REASONS))
assert not odd, [(k, left[k].get('by'), left[k].get('open_reason'), str(left[k].get('why'))[:120]) for k in odd][:6]
moved = sorted(k for k in gA if k in gK and gA[k]['state'] != gK[k]['state'])
lost = sorted(k for k, x in gK.items() if isinstance(x.get('undelivered'), dict))
ver = {k: (x['verify'].get('outcome'), len(x['verify'].get('votes') or [])) for k, x in gK.items() if isinstance(x.get('verify'), dict)}
assert all(o != 'cured' for o, _ in ver.values()), 'the verify seats said "still there": %s' % ver
assert all(gK[k]['state'] == 'left' and gK[k]['open_reason']['class'] in ('still', 'unverified') for k in ver), {k: (gK[k]['state'], gK[k].get('open_reason')) for k in ver}
cls = {}
for x in left.values():
    cls[x['open_reason']['class']] = cls.get(x['open_reason']['class'], 0) + 1
print('act: the drop of S2\'s element held in two looks of each version (%s against %s); %d findings, none open, %d left by class %s; '
      '%d changed state against the scene without the keys (%s); %d carried by a refused version; verify seats: %s; %d tasks added'
      % (r['both'], r['before_both'], len(gK), len(left), cls, len(moved), ', '.join('%s %s>%s' % (k, gA[k]['state'], gK[k]['state']) for k in moved[:8]),
         len(lost), ver, len([n for n in tK if n.startswith(ADDED)])), flush=True)

# ---------------------------------------------------------------- V: every key acts, and the verify seats say cured
V = root / 'V'
scene(V, dict(BASE, **ACT), dict(PLAY, verify='cured'))
gV, tV = ledger(V), tasks(V)
rows = {r['id']: r for r in closing.classify(V)}
cured = {k: [v.get('name') for v in x['verify'].get('votes') or []] for k, x in gV.items() if isinstance(x.get('verify'), dict) and x['verify'].get('outcome') == 'cured'}
assert cured, 'no problem of the scene was seen cured by the verify seats: %s' % {k: x['verify'].get('outcome') for k, x in gV.items() if isinstance(x.get('verify'), dict)}
assert all(names and all(n in tV for n in names) for names in cured.values()), 'a vote names a seat that is no task of the run: %s' % cured
on = {k: rows[k] for k in cured if ((rows[k]['record'] or {}).get('closing') or {}).get('by') == cured[k]}       # read as closed on that answer alone
assert on and all(r['kind'] in ('closed_evidence', 'one_seat_check') and r['record']['not_checked'] == closing.NOT_READ for r in on.values()), \
    {k: (rows[k]['kind'], rows[k]['record']) for k in cured}
SEATS = 'the answer of the seats of closure_verify that the item carries'
assert not [k for k in cured if SEATS in str(((rows[k]['record'] or {}).get('open_reason') or {}).get('detail'))], \
    'an answer of seats the scheduler started is refused: %s' % {k: rows[k]['record'] for k in cured}
assert all(gV[k]['state'] != 'left' for k in on), {k: (gV[k]['state'], gV[k].get('by'), gV[k].get('open_reason')) for k in on}
print('act, the verify seats say cured: %d problems seen cured, %d of them closed on that answer alone (%s), each by seats the scheduler started and ended (%s); '
      'none is left' % (len(cured), len(on), ', '.join('%s: %s' % (k, rows[k]['kind']) for k in sorted(on)), ', '.join(sorted({n for k in on for n in cured[k]})[:6])), flush=True)

# ---------------------------------------------------------------- H: every key acts, and the settlement at the end of the scene raises
H = root / 'H'
ERR = dict(PLAY, settle_error='the reading broke')
LAST = re.compile(r'THIS SCENE LACKS (\d+) THINGS? IT WAS ASKED TO CARRY: (.*)')
end, held, was_held, done = H / 'closure' / 'end', H / 'closure' / 'end' / closing.HELD, H / 'closure' / 'end' / closing.WAS_HELD, H / 'closure' / 'end' / 'done.json'
lacks = lambda run: rd(run / 'film' / 'delivery.json')['lacks']  # noqa: E731
other = LAST.search(outK)
assert other and 'closure' in lacks(K) and 'settlement' not in lacks(K) and 'scene finished in' in outK, 'K ends with a loss of another kind (findings that stay open): %s' % sorted(lacks(K))
for start in (1, 2):
    out = scene(H, dict(BASE, **ACT), ERR)
    assert held.is_file(), 'the scene whose settlement raised is not held: no %s, and closure/end holds %s' % (held.name, sorted(p.name for p in end.iterdir()) if end.is_dir() else 'nothing')
    gH, h, row, last = ledger(H), rd(held), lacks(H), LAST.search(out)
    # the scene ends as K ends: finished, exit 0 (scene), and the scheduler's last line names what it lacks; one of those things is the settlement
    assert 'scene finished in' in out and last and int(last.group(1)) == len(row) and 'settlement' in row and 'closure' in row, (sorted(row), out[-1500:])
    assert 'the settlement at the end of the scene did not run: %d finding(s) of the checks are not settled [the error: RuntimeError(\'the reading broke\')' % len(gH) in last.group(2), last.group(2)[:900]
    assert row['settlement']['error'] == "RuntimeError('the reading broke')" and row['settlement']['findings'] == len(gH) and row['settlement']['place'].startswith('_closing_scene.py:'), row['settlement']
    assert h['times'] == start and h['error'] == row['settlement']['error'] and sorted(h['not_settled']) == sorted(gH) and h['delivery'] is True and h['settled_before'] is None, h
    # the ledger is not closed, nothing of the standard is written, and no word says that the scene has ended
    assert not done.exists() and not was_held.exists() and 'closed' not in rd(H / 'findings.json') and 'scene' not in rd(H / 'findings.json'), sorted(rd(H / 'findings.json'))
    # (every finding of this scene is settled before its end, so the scene cannot show that an open one stays open: closing_standard.py holds the ledger's bytes after a hold against those before)
    wrote = sorted(k for k, x in gH.items() if 'closing' in x or str(x.get('why')).startswith('the settlement is no closing on evidence'))
    assert not wrote, 'a held scene carries what the settlement writes: %s' % [(k, gH[k]['state'], gH[k].get('by'), 'closing' in gH[k]) for k in wrote][:6]
    log = (H / 'sched.log').read_text()
    assert log.count('closure: the scene is HELD as not settled (closure_standard "act")') == start and log.count(
        "closure: the settlement at the end of the scene left out: RuntimeError('the reading broke')") == start, 'said once for each start'
h2 = rd(held)
assert h2['first'] < h2['at'], h2
out = scene(H, dict(BASE, **ACT))                    # started again, and the reading works: the scene is settled, the hold is taken back, its record is kept
gH, row = ledger(H), lacks(H)
assert not held.exists() and rd(was_held) == h2 and done.is_file() and 'settlement' not in row and rd(H / 'findings.json').get('closed'), (sorted(p.name for p in end.iterdir()), sorted(row))
assert 'the settlement at the end of the scene did not run' not in (LAST.search(out).group(2) if LAST.search(out) else ''), out[-1500:]
assert set(gH) == set(gK) and not [k for k in gK if (gH[k]['state'], gH[k].get('by'), (gH[k].get('open_reason') or {}).get('class')) !=
                                    (gK[k]['state'], gK[k].get('by'), (gK[k].get('open_reason') or {}).get('class'))], \
    [(k, gK[k]['state'], gK[k].get('by'), gH[k]['state'], gH[k].get('by')) for k in gK if k not in gH or (gH[k]['state'], gH[k].get('by')) != (gK[k]['state'], gK[k].get('by'))][:6]
assert not [x for x in gH.values() if x['state'] == 'open'] and ('closure' in row) == ('closure' in lacks(K)), sorted(row)
print('act, and the settlement raises: the scene is held as not settled twice over (%d findings, none carries a record of the settlement, the ledger not closed, the scheduler\'s last line and '
      'the delivery say that the settlement did not run, exit 0 as with any other loss: "%s"); started again without the error it is settled as the scene '
      'that was never held (%d findings, %d left), and the record of the hold is kept (%d times)'
      % (len(gH), LAST.search(outK).group(0)[:60], len(gH), len([x for x in gH.values() if x['state'] == 'left']), h2['times']), flush=True)
print('closing_scene: ok')
