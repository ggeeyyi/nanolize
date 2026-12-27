# Copyright (c) 2026 NVIDIA CORPORATION & AFFILIATES. All rights reserved.
# SPDX-License-Identifier: Apache-2.0

"""A revision runs in the models mode of the run it adopts: one run tree never holds the votes of two modes.

adopt.seed() makes a run the continuation of a delivered scene. Before it writes anything it compares the mode
this run was made in (its stamp) with the mode the delivered scene was judged in (the `judged_by` of the delivered
scene's final stage record, which seed() has read anyway: a one-model run writes it into every stage record, a
run of both into none). No file is read for the question, and a run of both that adopts a run of both is asked
nothing.

    served       both adopts both; codex adopts codex: the scene is seeded (adopt/record.json, the delivered frames)
    not served   codex adopts both; both adopts codex; claude adopts codex: adopt.Problem with one sentence that
                 names the two modes, and nothing is written into the run

The delivered scene is a whole stand-in scene of both models (_revise.delivered). Its one-model twin is a copy
whose stamp says `codex` and whose stage records carry a `judged_by` of that mode (its field `mode` is what the
question reads; the whole record is tests/more/port_pm2_records.py's subject): a whole stand-in scene cannot be
judged in a one-model mode (the stand-in judges of the reference do not answer there), so the delivered
one-model scene is not a run that was made in that mode. Config and stamp of that copy, and of every revision
of one tool, are those of a run the tree's own pool/mkrun.py makes with the same config on a made-up site of
slurm and that tool (_port_pm2.site_fixture): where that command writes the stamp of a run the test lays none,
where it writes none the stamp is laid, and the last line says which. The `judged_by` of the copy's stage
records stays written by hand, and the folders of every run here stay this test's. What stops a revision before
its run folder exists (the launch) is another part's. RUN/revise.json names the mode a revision ran in:
tests/more/port_pm2_records.py.

No session of a model, no Blender.   python3 port_pm2_adopt.py TREE"""
import json
import shutil
import sys
from pathlib import Path

from _revise import tree, root, delivered, continued
import _port_pm2 as P  # noqa: E402
import c2vtree  # noqa: E402,F401
import adopt  # noqa: E402
import onemodel  # noqa: E402
import siteconf  # noqa: E402

base = root('port_pm2_adopt')
src = delivered(base)
assert not (src / siteconf.MADE).exists() and not any('judged_by' in json.loads(p.read_text()) for p in (src / 'stage').glob('*.json'))
quiet = lambda *a, **k: None
HOWS = []                                             # how each one-model run here came by config and stamp (P.site_fixture)


def twin(name, mode):
    """The delivered scene as a one-model run would have left it: config and stamp of a run that pool/mkrun.py makes
    with the delivered scene's config on a site of that tool, and `judged_by` in every stage record (by hand)."""
    run = base / name
    shutil.copytree(src, run, symlinks=True)
    HOWS.append(P.site_fixture(tree, base, run, 'slurm', mode))
    assert json.loads((run / siteconf.MADE).read_text()) == dict(backend='slurm', models=mode)
    by = dict(judged_by=dict(mode=mode, tool=mode, seats=dict(codex=mode, claude=mode)))
    for p in (run / 'stage').glob('*.json'):
        rec = json.loads(p.read_text())
        if isinstance(rec, dict):
            p.write_text(json.dumps(dict(rec, **by)))
    return run


def revision(name, of, mode):
    run = base / name
    run.mkdir()
    cfg = continued(run, of, res=json.loads((of / 'hand' / 'contracts.json').read_text())['resolution'])
    (run / 'config.json').write_text(json.dumps(cfg))
    if mode != 'both':                                # (config and stamp of a run pool/mkrun.py makes with this config on a site of that tool)
        HOWS.append(P.site_fixture(tree, base, run, 'slurm', mode))
        assert json.loads((run / siteconf.MADE).read_text()) == dict(backend='slurm', models=mode)
        cfg = json.loads((run / 'config.json').read_text())
    return run, cfg


def listing(run):
    return sorted(str(p.relative_to(run)) for p in run.rglob('*'))


one = twin('delivered_codex', 'codex')
served = (('both adopts both', src, 'both'), ('codex adopts codex', one, 'codex'))
refused = (('codex adopts both', src, 'codex', 'both'), ('both adopts codex', one, 'both', 'codex'), ('claude adopts codex', one, 'claude', 'codex'))
for i, (what, of, mode) in enumerate(served):
    run, cfg = revision('served%d' % i, of, mode)
    rec = adopt.seed(run, cfg=cfg, log=quiet)
    assert rec['from'] == str(of.resolve()) and (run / 'adopt' / 'record.json').exists() and (run / 'hand' / 'contracts.json').exists(), (what, sorted(rec))
    assert (onemodel.mode(run) or 'both') == mode
    print('served: %s (%d shots seeded)' % (what, len(rec['shots'])), flush=True)
for i, (what, of, mode, theirs) in enumerate(refused):
    run, cfg = revision('refused%d' % i, of, mode)
    was = listing(run)
    try:
        adopt.seed(run, cfg=cfg, log=quiet)
    except adopt.Problem as exc:
        text = str(exc)
    else:
        raise AssertionError('%s: the scene was seeded' % what)
    assert text == ('the delivered scene was made in the models mode "%s" and this run in the mode "%s": a revision runs in the mode of the run it adopts '
                    '(make the run with `models`: "%s")' % (theirs, mode, theirs)), text
    assert listing(run) == was, '%s: something was written into the refused run: %s' % (what, sorted(set(listing(run)) - set(was)))
    print('not served: %s: %s' % (what, text[:90]), flush=True)
# the question reads no file of the delivered run and decides by the record seed() holds
assert onemodel.two_modes(base / 'served0', dict(shots={})) == '' and onemodel.two_modes(base / 'served1', dict(judged_by=dict(mode='codex'))) == ''
assert onemodel.two_modes(base / 'served0', dict(judged_by=dict(mode='claude'))) and onemodel.two_modes(base / 'served1', None)
print('port_pm2_adopt ok: a revision is seeded in the mode of the run it adopts (%d cases) and refused before anything is written where the two modes '
      'differ (%d cases); the delivered one-model scene is a copy of a stand-in scene of both models with the stamp and the `judged_by` of the mode codex '
      '(`judged_by` written by hand); of the %d one-model runs here (that copy and %d revisions) %s'
      % (len(served), len(refused), len(HOWS), len(HOWS) - 1, P.how_said(HOWS, 'one')))
