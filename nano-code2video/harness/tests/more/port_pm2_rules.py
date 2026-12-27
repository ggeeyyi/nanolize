# Copyright (c) 2026 NVIDIA CORPORATION & AFFILIATES. All rights reserved.
# SPDX-License-Identifier: Apache-2.0

"""Every rule that counts votes, seats or families, in each models mode of a run: both, codex, claude.

In a one-model run the seat names `codex` and `claude` are two panels of the one model (common/onemodel.py,
docs/ONEMODEL.md). The claim tested here: on the same answers a one-model run decides what a run of both models
decides. No rule gets easier, none stops firing, no seat and no control is dropped; and nothing in its records
or its words calls two panels of one model two families.

Each mode is a process of its own (a run has one mode); the three print what they decided and this file compares.

1. The close look, pilots.outcome: every count of failing judges in the two groups of three (0..3 by 0..3, the
   same line failed or different lines), held against the rule written out here, and the same table in every mode.
   outcome() is the function it was; in a one-model run pilots.sat answers each seat name with itself, and
   onemodel.looks says in the record that the two groups are panels of one model.
   A run of both models whose config has `no_codex` (the older key, no stamp) still pools its six seats: unchanged.
   One group only (`fable`: false): never `address`, in every mode.
2. A whole close look by fakes (pilots.close_look): the level, the text for the fix, the fix that must address it,
   the rows of the judges, the pilots' record.
3. What reads `address` in closure.py: the rule before the fix, the review that moves an element judged outside
   its frames (it finds the head line the pilots wrote), the text of one more round, what is left after the last
   round, the ledger and the summary it keeps when the scene ends. A sentence a seat wrote is never reworded.
4. A pooled contest (sched.elect): the same winner and the same count in every mode; a panel that did not answer
   is named as a panel.
5. Independent versions (versions.judges, versions.ask): both orders and one control for each group of seats.
6. The photo controls (photofloor.calibrate, Floor.start): each group has its own seat on every control.
7. Before the run starts (profiles.models, scene_off, one_panel, preflight, lines): the close-look veto of a
   revision stays in a one-model run; a one-model run without its second panel says so, and what that drops.
   The maker of the run says the mode (profiles.models); not said, everything is what it was.

No session, no Blender.   python3 port_pm2_rules.py TREE"""
import json
import sys
from pathlib import Path
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / 'core'))
import _port_pm2 as P  # noqa: E402

if len(sys.argv) < 3:
    got = P.each(__file__, Path(sys.argv[1]).resolve(), P.MODES)
    b = got['both']
    for m in ('codex', 'claude'):
        for k in ('table', 'one_group', 'looks', 'closure', 'election', 'versions', 'photo'):
            assert got[m][k] == b[k], 'the mode %s decides %s otherwise than a run of both models:\n%s\n%s' % (m, k, got[m][k], b[k])
    assert sorted(set(b['table'].values())) == ['address', 'advise', 'none'], b['table']
    print('port_pm2_rules ok: %d counts of the close look, %d whole looks, the rule of closure, an election, the versions vote and the '
          'photo controls decide the same in the modes both, codex and claude; the seat seam was %s; %s'
          % (len(b['table']) + len(b['one_group']), len(b['looks']), 'a stand-in of this test' if b['stood'] else "the tree's own", P.bound_all(got)))
    sys.exit(0)

MODE = sys.argv[2]
ONE = MODE if MODE != 'both' else None
NAME = P.NAMES.get(MODE)
from fixture import *  # noqa: E402,F401,F403
sys.path.insert(0, str(tree / 'kit' / 'animatic'))
import closure  # noqa: E402
import onemodel  # noqa: E402
import photofloor  # noqa: E402
import pilots  # noqa: E402
import profiles  # noqa: E402
import versions  # noqa: E402

CFG = dict(res=[256, 144], frames=9, fable=True, view_s=1)
write(run / 'config.json', CFG)
lib.C.CFG = None
BOUND = P.bound(tree, root, run, MODE)                # (one tool: config and stamp of a run pool/mkrun.py makes on a site of that tool, P.site_fixture; both: no stamp)
out = dict(stood=P.seam(lib))
assert onemodel.mode() == ONE and onemodel.mode(run) == ONE and lib.models_mode() == MODE
assert [lib.seat('codex'), lib.seat('claude')] == ([ONE, ONE] if ONE else ['codex', 'claude'])

# ---------------------------------------------------------------- 1. pilots.outcome, every count
ids = [i['id'] for i in pilots.cards()['other']['items']]
assert len(ids) >= 6, 'six judges cannot each fail a line of their own on this card'


def ans(item=None):
    return dict(accept='fail' if item else 'pass', reason='the thumb is fused with the clay' if item else 'none',
                checks=[dict(id=i, verdict='fail' if i == item else 'pass', note='the thumb' if i == item else 'none') for i in ids])


def expect(nc, nl, same, groups=2):
    """The rule, written out: `address` is a majority of each of two groups; `advise` a majority of one, or one line
    failed by two judges."""
    if groups == 2 and nc >= 2 and nl >= 2:
        return 'address'
    return 'advise' if nc >= 2 or nl >= 2 or (same and nc + nl >= 2) else 'none'


def table(cfg, sat, one, want=expect):
    fams = pilots.families(cfg)
    e = dict(k='t0', kind='other', named='hand', what='the hands of the potter', source='tag',
             judges=[dict(name='c_%s%d' % (f, j), family=f) for f in fams for j in range(3)])
    rows = {}
    for same in (True, False):
        for nc in range(4):
            for nl in range(4 if len(fams) == 2 else 1):
                got, n = {}, 0
                for f, k in zip(fams, (nc, nl)):
                    for j in range(3):
                        got['c_%s%d' % (f, j)] = ans((ids[1] if same else ids[n]) if j < k else None)
                        n += j < k
                r = onemodel.looks(dict(t0=pilots.outcome(e, got, fams, sat)))['t0']
                key = '%s %d %d' % ('same' if same else 'apart', nc, nl)
                rows[key] = r['level']
                if want:
                    assert r['level'] == want(nc, nl, same, len(fams)), (MODE, key, r['level'], sat, one)
                if one:
                    assert r['one_model'] == one and r['panels'] == len(fams) and 'one_family' not in r, (key, r)
                    assert all(v['tool'] == one for v in r['votes'].values()) and sorted(r['votes']) == sorted(fams), r['votes']
                else:
                    assert not P.found(r), (key, P.found(r))
    return rows


two, alone = dict(fable=True), dict(fable=False)
out['table'] = table(two, pilots.sat(two), ONE)
out['one_group'] = table(alone, pilots.sat(alone), ONE)
if ONE:
    # one model sits on both names (lib.seat), and pilots.sat answers each name with itself: two panels, counted by
    # their names, also where the older key `no_codex` stands beside the mode
    assert pilots.sat(two) == pilots.sat(dict(two, no_codex=True)) == dict(codex='codex', claude='claude') and pilots.sat(alone) == dict(codex='codex')
    assert table(two, None, ONE) == out['table']
else:
    assert pilots.sat(two) == dict(codex='codex', claude='claude') and pilots.sat(dict(two, no_codex=True)) == dict(codex='claude', claude='claude')
    # a run of both models with the older key `no_codex` (no stamp): six seats of one family are pooled, as before
    pooled = table(two, dict(codex='claude', claude='claude'), None, want=None)
    assert 'address' not in pooled.values() and pooled['apart 2 2'] == 'advise' and pooled['apart 2 1'] == 'none' and pooled['apart 3 0'] == 'none', pooled
    assert pilots.outcome(dict(k='t0', kind='other', what='x', source='tag', judges=[]), {}, ['codex', 'claude'], dict(codex='claude', claude='claude')).get('one_family') == 'claude'
# nobody could tell anything: not observed, in every mode
void = dict(accept='pass', reason='none', checks=[dict(id=i, verdict='cannot tell', note='too dark') for i in ids])
e = dict(k='t0', kind='other', what='x', source='tag', judges=[dict(name='v_%s%d' % (f, j), family=f) for f in ('codex', 'claude') for j in range(3)])
r = pilots.outcome(e, {j['name']: void for j in e['judges']}, ['codex', 'claude'], pilots.sat(two))
assert r['status'] == 'not observed' and r['level'] == 'none', r
print('1. pilots.outcome: %d counts as the rule written out says' % (len(out['table']) + len(out['one_group'])), flush=True)

# ---------------------------------------------------------------- 2. whole close looks by fakes
F, PASS = P.F, P.P
cases = [('reject', dict(codex0=F, codex1=F, codex2=PASS, claude0=F, claude1=F, claude2=F), {}, 'address'),
         ('onegroup', dict(codex0=PASS, codex1=PASS, codex2=PASS, claude0=F, claude1=F, claude2=PASS), {}, 'advise'),
         ('other', dict(codex0=F, codex1=F, codex2=F, claude0=PASS, claude1=PASS, claude2=PASS), {}, 'advise'),
         ('fine', dict(codex0=PASS, codex1=PASS, codex2=('fail', ['grip']), claude0=PASS, claude1=PASS, claude2=PASS), {}, 'none'),
         ('solo', dict(codex0=F, codex1=F, codex2=F), dict(fable=False), 'advise')]
out['looks'], kept = {}, {}
for name, verdicts, more, level in cases:
    r, seen, text, d, state, lock_out = P.look(lib, root, name, verdicts, more, MODE, made=lambda x: BOUND.extend(P.bound(tree, root, x, MODE)))
    rec = d['close']['S1']['t0']
    out['looks'][name] = [rec['level'], len(seen), sorted({m for _, m in seen}), bool(pilots.must_address(r, 'S1'))]
    assert rec['level'] == level, (MODE, name, rec['level'])
    n = 3 if more else 6
    assert len(seen) == n and sorted({m for _, m in seen}) == (['codex'] if more else ['claude', 'codex']), 'the seats keep their names and their number'
    rows = [j for e in state['elements'] for j in e['judges']]
    if ONE:
        assert len(rows) == n and all(j['tool'] == ONE and j['family'] in ('codex', 'claude') for j in rows), rows
        P.marked(d['judged_by'], ONE, 1 if more else 2)
        assert rec['one_model'] == ONE and rec['panels'] == (1 if more else 2)
        assert P.HEAD not in text and P.REMARK not in text and 'family' not in text and 'families' not in text, text
        assert (P.head_one(ONE) in text) == (level == 'address') and (P.remark_one(ONE) in text) == (level == 'advise'), text
        assert level == 'none' or ('by one panel of judges of one model, %s.' if more else 'by two panels of judges of one model, %s.') % NAME in text, text
    else:
        assert not P.found(state) and not P.found(d), (P.found(state), P.found(d))
        assert (P.HEAD in text) == (level == 'address') and (P.REMARK in text) == (level == 'advise') and 'panel' not in text, text
    assert bool(pilots.must_address(r, 'S1')) == (level == 'address')
    kept[name] = (r, text, lock_out)
print('2. pilots.close_look: %s' % ', '.join('%s %s' % (k, v[0]) for k, v in out['looks'].items()), flush=True)

# ---------------------------------------------------------------- 3. what reads `address` in closure.py
r, text, lock_out = kept['reject']
lib.C.RUN, lib.C.S, lib.C.Q, lib.C.CFG = r, r / 's', r / 'q', None
closure.follow(r, 'S1', 'reject_S1')
closure.rules(r, 'S1', 'pre')
it = closure.items(r, 'S1')[0]
JUDGES = 'the %s judges of both panels' % NAME if ONE else 'the judges of every family'
why = '%s rejected the element: the review of the fix session lists it' % JUDGES
assert (it['id'], it['state'], it['by'], it['why']) == ('close:S1:t0', 'note', 'rule', why), it
raw = json.loads((r / 'findings.json').read_text())
ccfg = dict(lib.read_json(r / 'config.json'), closure='act')
if ONE:
    P.marked(raw['judged_by'], ONE)
    assert (raw['backend'], raw['models']) == ('slurm', ONE)
else:
    assert not P.found(raw) and 'backend' not in raw and 'models' not in raw
# the review of the fix: an element every group rejected on a frame outside its frames is moved to the remarks. The
# review finds it under the head line the pilots wrote, whatever the words of that line are in this run.
with closure.ledger(r) as d:
    for x in d['items']:
        if x['id'] == 'close:S1:t0':
            x['window'] = [1, 2]
hook = closure.Closure(dict(CFG=ccfg, RUN=r, log=P.quiet))
moved, must = hook.look('S1', text, True)
head = P.head_one(ONE) if ONE else P.HEAD
assert head in text and head not in moved and 'Judged outside the frames the plan gives them' in moved and must is False, moved
again = hook.round_text('S1', dict(dir=str(lock_out), version='S1fix', fixed=True), 2)
said = 'is still rejected by %s. Work on' % JUDGES
assert said in again and head in again and ('family' not in again if ONE else 'panel' not in again), again
# what is left after the last round (the sentence of Closure.settle_fix), and a sentence a seat wrote with the same words
STILL = 'the judges of every family still reject it in the delivered version %s; %s' % ('S1fix', 'one round')
closure.add(r, 'critic', 'S1', 'seat', 'a seat said it', version='S1a')
seat = closure.settle(r, 'critic:S1:seat', 'dismissed', 'triage_S1', STILL)
assert seat['why'] == STILL, 'a sentence a seat wrote was reworded: %s' % seat['why']
left = closure.settle(r, 'close:S1:t0', 'left', 'closure', STILL)
assert left['why'] == '%s still reject it in the delivered version S1fix; one round' % JUDGES, left['why']
# the summary the ledger keeps when the scene ends, and the summary a reader asks for
ended = closure._close(r, ccfg, lambda x: 'the scene ended')
kept = json.loads((r / 'findings.json').read_text())
asked_for, rep = closure.summary(r, ccfg), closure._report(r)
assert not P.found(asked_for) and not P.found(rep), 'summary() and the report of the ledger are the functions they were'
if ONE:
    assert ended['judged_by'] == kept['scene']['judged_by'] == kept['judged_by'] == raw['judged_by']
else:
    assert not P.found(ended) and not P.found(kept)
assert {k: v for k, v in ended.items() if k != 'judged_by'} == asked_for
out['closure'] = [it['state'], it['by'], must, 'Judged outside' in moved, left['state'], ended['tally']]
print('3. closure: the rule before the fix, the review, one more round and the ledger', flush=True)

# ---------------------------------------------------------------- 4. a pooled contest and a silent panel
P.bind(lib, run)
s = module()
heard = []
s.log = lambda *a: heard.append(' '.join(str(x) for x in a))
views = [k for k, _ in s.VIEWS][:3]
a, b = dict(name='S1a', check=dict(rules_failed=[])), dict(name='S1b', check=dict(rules_failed=[]))
seats = lambda tag, keys: [('%s_%s_%d' % (tag, k, j), 'which?', [], 'pair_schema.json', m, j % 2 == 1, k)
                           for k in keys for j, m in enumerate(['codex', 'codex', 'claude'])]
pj, mj = seats('pj', views), seats('mj', ['strip'])
SIDE = {False: 'R', True: 'L'}
full = lambda x: dict(better_frame=SIDE[x[5]], more_things=SIDE[x[5]], finer_detail=SIDE[x[5]], better=SIDE[x[5]], reason='the seats have dust')
win, rec, _ = s.elect([a, b], [(0, 1, pj, mj)], {x[0]: full(x) for x in pj + mj})
tools = P.found(rec, ('tool',))
assert win['name'] == 'S1b' and 'silent' not in rec
assert (len(tools) >= len(pj + mj) and json.dumps(rec).count('"tool": "%s"' % ONE) == len(tools)) if ONE else not P.found(rec), tools
out['election'] = [win['name'], rec['votes']]
win2, rec2, _ = s.elect([a, b], [(0, 1, pj, mj)], {x[0]: None if x[4] == 'claude' else full(x) for x in pj + mj})
q = rec2['silent']
s.tell_silent('the election of shot S1', rec2)
if ONE:
    # one model on every seat: the seats named `claude` are a panel, and a panel that did not answer is named as one
    assert q == dict(seats=4, of=12, families=['claude'], views=[], tool=ONE), q
    assert heard[-1].endswith('NOT OBSERVED: no answer of the panel claude'), heard[-1]
else:
    assert q == dict(seats=4, of=12, families=['claude'], views=[]), q
    assert heard[-1].endswith('NOT OBSERVED: no answer of claude'), heard[-1]
out['election'] += [win2['name'], rec2['votes'], q['seats'], q['families']]
print('4. sched.elect: %s wins; a silent panel: %s' % (win['name'], heard[-1][-60:]), flush=True)

# ---------------------------------------------------------------- 5. independent versions
asked = []
ns = dict(jprompt=lambda name, **kw: 'which version is the better one?', CFG=dict(judge_min=6, fable=True))
pkg = dict(strip=None, title='the door', target={}, shot='S1', frame=3)
rows = dict(a=dict(usable=True, boxes=[1]), b=dict(usable=True, boxes=[1]))
pa, pb = root / 'a.png', root / 'b.png'
pa.write_bytes(b'a')
pb.write_bytes(b'b')


def vote(cfg):
    del asked[:]
    hj = []
    with patch.object(lib, '_ask', lambda name, prompt, pictures, schema, minutes, model, **kw: asked.append((name, model))), \
            patch.object(lib, '_same', lambda *a, **kw: False):
        v = versions.ask(dict(ns, CFG=dict(ns['CFG'], **cfg)), 'P', pkg, rows, {('P', 'a'): [pa], ('P', 'b'): [pb]}, hj)
    return v, [m for _, m in asked], [x[4] for x in hj]


v, kinds, named = vote({})
assert versions.judges(two) == ['codex', 'claude'] and len(v['pairs'][0]['items']) == 4 and len(v['controls']) == 2, v
assert named == ['codex', 'codex', 'claude', 'claude', 'codex', 'claude'], named
if ONE:
    assert kinds == [ONE] * 6 and all(x['tool'] == ONE for x in v['pairs'][0]['items'] + v['controls']), (kinds, v)
    assert versions.judges(alone) == ['codex'] and versions.judges(dict(two, no_codex=True)) == ['codex', 'claude']
    assert onemodel.words('a pair had no family with answers in both orders') == 'a pair had no panel of %s judges with answers in both orders' % NAME
else:
    assert kinds == named and not P.found(v)
    assert onemodel.words('a pair had no family with answers in both orders') == 'a pair had no family with answers in both orders'
    # a run of both models with the older key: one family, half the seats and one control, as before
    lib.C.CFG = dict(CFG, no_codex=True)
    v1, kinds1, named1 = vote(dict(no_codex=True))
    assert versions.judges(dict(two, no_codex=True)) == ['claude'] and kinds1 == named1 == ['claude'] * 3 and not P.found(v1), (kinds1, v1)
    lib.C.CFG = None
out['versions'] = [len(v['pairs'][0]['items']), len(v['controls']), named]
print('5. versions: %d seats and %d controls, asked as %s' % (len(v['pairs'][0]['items']), len(v['controls']), sorted(set(kinds))), flush=True)

# ---------------------------------------------------------------- 6. the photo controls
pack, flora = tree / 'tests/data/real/pack/img', tree / 'kit/flora/thumbs'
examples = [dict(file=str(pack / ('photo_%s.jpg' % n)), truth='photo', source='a photograph') for n in ('forest', 'park', 'forest_slope')]
examples += [dict(file=str(flora / (n + '.jpg')), truth='render', source='a render') for n in ('oak', 'birch', 'spruce')]
sheet = root / 'controls.json'
sheet.write_text(json.dumps(examples))
fault = dict(kind='structure', element='branch', where='left', evidence='a gap at the fork', outcome='a continuous join')
yes, no = dict(impression='photo', why='overlapping leaves in shade', faults=[]), dict(impression='render', why='detached branch', faults=[fault])
sat_on = []


def calibrate(cfg, folder):
    del sat_on[:]
    answer = lambda seats, again: {n: no if examples[int(p[0][0].stem[7:])]['truth'] == 'render' else yes for n, _, p, _, m in seats}
    with patch.object(lib, 'judge', lambda name, text, pictures, form, minutes, model, advisory: sat_on.append(model)), patch.object(lib, 'judged', answer):
        folder.mkdir()
        return photofloor.calibrate(dict(res=[3840, 2160], photo_floor=str(sheet), judge_min=6, **cfg), folder)


c = calibrate(dict(fable=True), root / 'floor2')
assert sorted(c['families']) == ['claude', 'codex'] and len(sat_on) == 12 and all(g['usable'] for g in c['families'].values()), (sorted(c['families']), len(sat_on))
out['photo'] = [sorted(c['families']), len(sat_on)]
c1 = calibrate(dict(fable=False), root / 'floor1')
assert sorted(c1['families']) == ['codex'] and len(sat_on) == 6
assert not P.found(c) and not P.found(c1), 'calibrate() is the function it was: the record is marked where it is kept'


def floor(name, **cfg):                             # the record as Floor.start keeps it (photofloor/report.json of a run)
    fl = photofloor.Floor(root / name, dict(res=[3840, 2160], judge_min=6, **cfg))
    answer = lambda seats, again: {n: no if examples[int(p[0][0].stem[7:])]['truth'] == 'render' else yes for n, _, p, _, m in seats}
    with patch.object(lib, 'judge', lambda name, text, pictures, form, minutes, model, advisory: None), patch.object(lib, 'judged', answer), \
            patch.object(lib, 'log', P.quiet):
        fl.folder.mkdir(parents=True)
        fl.start()
    return json.loads(fl.path.read_text())


kept2, kept1, failed = floor('pf2', fable=True, photo_floor=str(sheet)), floor('pf1', fable=False, photo_floor=str(sheet)), floor('pf0', fable=True, photo_floor=str(root / 'none.json'))
assert sorted(kept2['families']) == ['claude', 'codex'] and sorted(kept1['families']) == ['codex'] and failed['error'] and failed['families'] == {}, (kept2, failed)
if ONE:
    P.marked(kept2['judged_by'], ONE)
    P.marked(kept1['judged_by'], ONE, 1)
    P.marked(failed['judged_by'], ONE)
    assert onemodel.words('no family passed the controls') == 'no panel of %s judges passed the controls' % NAME
else:
    assert not P.found(kept2) and not P.found(kept1) and not P.found(failed) and onemodel.words('no family passed the controls') == 'no family passed the controls'
print('6. photo controls: %d seats on 6 controls, groups %s' % (out['photo'][1], out['photo'][0]), flush=True)

# ---------------------------------------------------------------- 7. before the run starts
rev = dict(adopt=str(root), real_check='notes', closure='act', revise_close='gate')
VETO = 'the veto needs two judge families'
assert 'siteconf' not in (tree / 'pool' / 'profiles.py').read_text(), 'profiles.py asks a site: the maker of the run says the mode (profiles.models)'
assert profiles.MODELS == [None], 'no mode was said yet'
for both in ((), ('both',), (None,), ('slurm',)):     # the mode not said, said as both, or no mode at all: what it was
    if both:
        profiles.models(*both)
    assert profiles.MODELS == [None]
    assert 'revise_close' not in profiles.scene_off(rev)
    assert profiles.scene_off(dict(rev, no_codex=True))['revise_close'] == VETO and profiles.scene_off(dict(rev, fable=False))['revise_close'] == VETO
    assert profiles.one_panel(dict(fable=False), 'sched.py') == [] and profiles.one_panel(dict(scene_cfg=dict(fable=False)), 'film.py') == []
    assert profiles.preflight(dict(fable=False), 'sched.py', 'base') is None and profiles.preflight({}, 'sched.py', 'base') is None
for m in ('codex', 'claude'):
    profiles.models(m)
    # two panels of judges: the veto of a revision stays, also where the older key is set beside the mode
    assert 'revise_close' not in profiles.scene_off(rev) and 'revise_close' not in profiles.scene_off(dict(rev, no_codex=True))
    assert profiles.scene_off(dict(rev, fable=False))['revise_close'] == 'the veto needs two panels of judges'
    assert profiles.one_panel({}, 'sched.py') == [] and profiles.preflight({}, 'sched.py', 'base') is None
    said = profiles.one_panel(dict(fable=False), 'sched.py')
    assert len(said) == 6 and '"%s"' % m in said[0] and 'ONE panel' in said[0] and '"address" needs both panels' in said[1] and 'Leave `fable` out' in said[-1], said
    for word in ('cameras', 'lighting', 'shot pairs', 'the hero', 'the fix', 'the finishes', 'graphics', 'photographs', 'motion seats', 'critic', 'half the controls'):
        assert word in ' '.join(said), word
    record = profiles.preflight(dict(fable=False), 'sched.py', 'base')
    assert record == dict(profile='base', one_panel=said) and profiles.lines(record) == said
    film = profiles.one_panel(dict(fable=False, scene_cfg=dict(fable=False)), 'film.py')
    assert 'continuity' in film[0] and film[1] == 'In the scenes of this film (`scene_cfg`):' and film[2:] == said, film
    assert profiles.one_panel(dict(scene_cfg=dict(fable=False)), 'film.py') == ['In the scenes of this film (`scene_cfg`):'] + said
    waived = dict(fable=False, accept_off=sorted(profiles.checks_off(dict(fable=False), 'sched.py')))
    full_record = profiles.preflight(dict(waived), 'sched.py', 'base')
    assert full_record['one_panel'] == said and profiles.lines(full_record)[-6:] == said and profiles.lines(full_record)[0].startswith('Profile base. Checks off:')
profiles.models()
assert profiles.MODELS == [None] and profiles.preflight(dict(fable=False), 'sched.py', 'base') is None
print('7. profiles: the veto stays with two panels; a one-model run without its second panel says what that drops', flush=True)
line, out['bound'] = P.bound_said(MODE, BOUND)      # how the runs bound by hand in this mode came by config and stamp, said in a line
print(line, flush=True)
print('OUT ' + json.dumps(out, sort_keys=True))
