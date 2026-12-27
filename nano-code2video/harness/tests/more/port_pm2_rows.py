# Copyright (c) 2026 NVIDIA CORPORATION & AFFILIATES. All rights reserved.
# SPDX-License-Identifier: Apache-2.0

"""Every row of a record that names the seat of a judge says, in a one-model run, which tool sat on it.

A row keeps `model` (or `family`): the NAME of its seat, which in a one-model run is the name of a panel. In the
modes `codex` and `claude` it also carries `tool`, the kind of session that sat. No reader has to take a seat's
name for the tool, and no record names a tool that did not sit. A run of both models gets nothing: its rows are
the reference's (tests/more/port_pm2_reference.py holds them to the print of v0.1.0, place by place).

The places are those of _port_pm2_ref.rows: 30 kinds of row. Four are made through the program's own function
(a finding with its seats in the ledger through closure.add, owner_review.findings into the ledger, the ledger
file, owner_review.point). The others are the program's own statement that makes the row together with the
program's own marking line beside it, run with sample values: the function around the statement is not run.
Each kind is made for the seat name `codex` and for the seat name `claude`.

Each mode is a process of its own (both, codex, claude). Compared here: a one-model run's rows are the rows of a
run of both with `tool` added, in every row that names a seat and nowhere else. Two kinds of row keep in `model`
what lib.seat answered (a tile of the full-size reading, the line of a control twin, the answer of a seat whose two
pictures are one picture): there `model` is the tool already, in every mode, and `tool` repeats it.

No session, no Blender.   python3 port_pm2_rows.py TREE"""
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / 'core'))
import _port_pm2 as P  # noqa: E402
import _port_pm2_ref as R  # noqa: E402

SEATED = ('frametiles tile', 'controls.jsonl line', 'identical answer')        # `model` is what lib.seat answered: the tool, in every mode


def seat_rows(obj):
    """The dicts inside obj that name a seat (`model` or `family`), to any depth."""
    if isinstance(obj, dict):
        return ([obj] if 'model' in obj or 'family' in obj else []) + [r for v in obj.values() for r in seat_rows(v)]
    return [r for v in obj for r in seat_rows(v)] if isinstance(obj, list) else []


def without(obj, key='tool'):
    if isinstance(obj, dict):
        return {k: without(v, key) for k, v in obj.items() if k != key}
    return [without(v, key) for v in obj] if isinstance(obj, list) else obj


if len(sys.argv) < 3:
    got = P.each(__file__, Path(sys.argv[1]).resolve(), P.MODES)
    b = got['both']['rows']
    refused = sorted(k for k, v in b.items() if 'REFUSED' in json.dumps(v))
    assert len(b) == 30 and not refused, 'no rows for: %s' % ', '.join(refused)
    assert not P.found(b), 'a run of both models has a field of a one-model run: %s' % P.found(b)
    n = 0
    for place, rows in sorted(b.items()):
        assert seat_rows(rows), 'the place %s made no row that names a seat: %s' % (place, rows)
        for m in P.MODES[1:]:
            one = got[m]['rows'][place]
            assert 'REFUSED' not in json.dumps(one), (place, m, one)
            named = seat_rows(one)
            assert named and all(r.get('tool') == m for r in named), 'mode %s, %s: a row names a seat and not the tool that sat: %s' % (m, place, one)
            assert len(P.found(one)) == len(named), 'mode %s, %s: `tool` stands where no seat is named: %s' % (m, place, one)
            if place in SEATED:
                assert all(r['model'] == m for r in named) and all(r['model'] in ('codex', 'claude') for r in seat_rows(rows)), (place, one, rows)
                assert without(without(one), 'model') == without(rows, 'model'), 'mode %s, %s: the row differs in more than `model` and `tool`' % (m, place)
            else:
                assert without(one) == rows, 'mode %s, %s: the row differs from the row of a run of both in more than `tool`:\n%s\n%s' % (m, place, one, rows)
            n += len(named)
    print('port_pm2_rows ok: %d kinds of row that name a seat (%d rows in the modes codex and claude) carry `tool`, the one tool of the run, and are '
          'otherwise the rows of a run of both models, which has no `tool` anywhere; 4 kinds through the program\'s own function, 26 through its own '
          'statement and marking line with sample values; the seat seam was %s; %s'
          % (len(b), n, 'a stand-in of this test' if got['both']['stood'] else "the tree's own", P.bound_all(got)))
    sys.exit(0)

MODE = sys.argv[2]
ONE = MODE if MODE != 'both' else None
import fixture as fx  # noqa: E402
lib, root, run = fx.lib, fx.root, fx.run
import onemodel  # noqa: E402

CFG = dict(res=[256, 144], frames=9, fable=True, view_s=1)
fx.write(run / 'config.json', CFG)
lib.C.CFG = None
BOUND = P.bound(fx.tree, root, run, MODE)                # (one tool: config and stamp of a run pool/mkrun.py makes on a site of that tool, P.site_fixture; both: no stamp)
out = dict(stood=P.seam(lib))
assert onemodel.mode() == ONE
out['rows'] = R.rows(fx, lib, [(str(root), 'ROOT'), (str(fx.tree), 'TREE')], dict(fable=True), made=lambda r: BOUND.extend(P.bound(fx.tree, root, r, MODE)))
assert onemodel.mode() == ONE and lib.C.RUN == root / 'rows', 'the rows were not made in a run of the mode %s' % MODE
print('%s: %d kinds of row' % (MODE, len(out['rows'])), flush=True)
line, out['bound'] = P.bound_said(MODE, BOUND)      # how the runs bound by hand in this mode came by config and stamp, said in a line
print(line, flush=True)
print('OUT ' + json.dumps(out))
