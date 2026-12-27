# Copyright (c) 2026 NVIDIA CORPORATION & AFFILIATES. All rights reserved.
# SPDX-License-Identifier: Apache-2.0

"""The three places where a line of the reference stands twice, once for a one-model run and once as it was, are
held together: the copy may differ from the line it copies only in what the one-model branch is for.

    checks/versions.py  send()         the question to a seat of the versions vote: the same name, prompt, pictures,
                                       schema and minutes; only the kind of session differs (lib.seat of the panel),
                                       and the row gets `tool`
    sched.py            silent()       the record of the seats that gave no answer: the same seats, of, families and
                                       views; the one-model record adds `tool`
    sched.py            tell_silent()  the line of the log: the same line, with "of the panel" before the name of a
                                       silent panel

Each mode is a process of its own (both, codex, claude) and prints what the three places gave for the same
inputs; the comparison is made here. So a change of one copy alone (one minute more, a view that is not named, a
clause that is lost) fails, whichever of the two lines it is made in.

No session, no Blender.   python3 port_pm2_pairs.py TREE"""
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
    assert len(b['silent']) == 5 and len(b['lines']) == 5 and len(b['asks']) == 2
    assert any(r['silent']['views'] for r in b['silent']) and any(r['silent']['families'] for r in b['silent']) and any(not r['silent']['views'] for r in b['silent'])
    assert all('tool' not in r['silent'] for r in b['silent']) and not P.found(b)
    for m in P.MODES[1:]:
        g = got[m]
        # sched.silent: the reference's record, and `tool`
        assert g['silent'] == [dict(silent=dict(r['silent'], tool=m)) for r in b['silent']], 'sched.silent, mode %s:\n%s\n%s' % (m, g['silent'], b['silent'])
        # sched.tell_silent: the reference's line, with "of the panel" where it names who was silent
        assert g['lines'] == [x.replace('no answer of ', 'no answer of the panel ') for x in b['lines']], 'sched.tell_silent, mode %s:\n%s\n%s' % (m, g['lines'], b['lines'])
        assert all('and the count is without them' in x for x in g['lines'] + b['lines'])
        # versions.send: the reference's question in every field but the kind of session
        for one, both in zip(g['asks'], b['asks']):
            assert [a[:5] for a in one['asked']] == [a[:5] for a in both['asked']], 'versions.send, mode %s: the question differs:\n%s\n%s' % (m, one['asked'][:2], both['asked'][:2])
            assert [a[5] for a in one['asked']] == [m] * len(both['asked']) and [a[5] for a in both['asked']] == [x[4] for x in both['seats']]
            assert one['seats'] == both['seats'], 'versions.send, mode %s: the seats that are waited for differ' % m
            assert one['rows'] == [dict(r, tool=m) for r in both['rows']], 'versions.send, mode %s: the rows differ in more than `tool`' % m
    assert b['asks'][0]['asked'][0][4] == 6 and b['asks'][1]['asked'][0][4] == 9
    print('port_pm2_pairs ok: versions.send (%d questions: name, prompt, pictures, schema, minutes), sched.silent (%d records) and sched.tell_silent '
          '(%d lines) give in the modes codex and claude what the reference\'s lines give in a run of both, apart from the kind of session, `tool` '
          'and the words "of the panel"; the seat seam was %s; %s'
          % (sum(len(a['asked']) for a in b['asks']), len(b['silent']), len(b['lines']), 'a stand-in of this test' if b['stood'] else "the tree's own", P.bound_all(got)))
    sys.exit(0)

MODE = sys.argv[2]
ONE = MODE if MODE != 'both' else None
from fixture import *  # noqa: E402,F401,F403
sys.path.insert(0, str(tree / 'kit' / 'animatic'))
import onemodel  # noqa: E402
import versions  # noqa: E402

CFG = dict(res=[256, 144], frames=9, fable=True, view_s=1)
write(run / 'config.json', CFG)
lib.C.CFG = None
BOUND = P.bound(tree, root, run, MODE)                # (one tool: config and stamp of a run pool/mkrun.py makes on a site of that tool, P.site_fixture; both: no stamp)
out = dict(stood=P.seam(lib), silent=[], lines=[], asks=[])
assert onemodel.mode() == ONE and [lib.seat('codex'), lib.seat('claude')] == ([ONE, ONE] if ONE else ['codex', 'claude'])

# ---------------------------------------------------------------- sched.silent and sched.tell_silent
P.bind(lib, run)
s = module()
heard = []
s.log = lambda *a: heard.append(' '.join(str(x) for x in a))
views = [k for k, _ in s.VIEWS][:3]
seven = [('pj_%s_%d' % (k, j), 'which?', [], 'pair_schema.json', m, j % 2 == 1, k) for k in views for j, m in enumerate(['codex', 'codex', 'claude'])]
five = [x[:5] for x in seven]
yes = dict(better='L', reason='the seats have dust')
INPUTS = (('a silent panel', seven, lambda x: x[4] == 'claude'),
          ('a view nobody answered about', seven, lambda x: x[6] == views[0]),
          ('a panel and a view', seven, lambda x: x[4] == 'claude' or x[6] == views[1]),
          ('seats that name no view', five, lambda x: x[4] == 'codex'),
          ('one seat of each, no panel and no view lost', seven, lambda x: x[0] in (seven[0][0], seven[5][0])))
for what, seats, quiet_seat in INPUTS:
    rec = s.silent({x[0]: None if quiet_seat(x) else yes for x in seats}, seats)
    assert rec and sorted(rec) == ['silent'], (what, rec)
    out['silent'].append(rec)
    n = len(heard)
    s.tell_silent('the contest', rec)
    assert len(heard) == n + 1, (what, heard[n:])
    out['lines'].append(heard[-1])
assert s.silent({x[0]: yes for x in seven}, seven) == {} and s.tell_silent('the contest', {}) is None and len(heard) == len(INPUTS)
print('%s: sched.silent and sched.tell_silent on %d inputs' % (MODE, len(INPUTS)), flush=True)

# ---------------------------------------------------------------- versions.send
ns = dict(jprompt=lambda name, **kw: 'which version is the better one? %s' % json.dumps(kw, sort_keys=True), CFG=dict(judge_min=6, fable=True))
pkg = dict(strip=None, title='the door', target=dict(what='its handle'), shot='S1', frame=3)
rows = dict(a=dict(usable=True, boxes=[1]), b=dict(usable=True, boxes=[1]))
pa, pb = root / 'a.png', root / 'b.png'
pa.write_bytes(b'a')
pb.write_bytes(b'b')
for minutes in (6, 9):
    asked, hj = [], []
    with patch.object(lib, '_ask', lambda name, prompt, pictures, schema, minutes, model, **kw: asked.append(
            [name, prompt, [[Path(p).name, n] for p, n in pictures], schema, minutes, model] + sorted(kw))), \
            patch.object(lib, '_same', lambda *a, **kw: False):
        v = versions.ask(dict(ns, CFG=dict(ns['CFG'], judge_min=minutes)), 'P', pkg, rows, {('P', 'a'): [pa], ('P', 'b'): [pb]}, hj)
    assert len(asked) == 6 and len(hj) == 6 and all(len(a) == 6 for a in asked), asked
    out['asks'].append(dict(asked=asked, seats=[[x[0], x[1], [[Path(p).name, n] for p, n in x[2]], x[3], x[4]] for x in hj],
                            rows=v['pairs'][0]['items'] + v['controls']))
print('%s: versions.ask put %d questions' % (MODE, len(asked)), flush=True)
line, out['bound'] = P.bound_said(MODE, BOUND)      # how the runs bound by hand in this mode came by config and stamp, said in a line
print(line, flush=True)
print('OUT ' + json.dumps(out))
