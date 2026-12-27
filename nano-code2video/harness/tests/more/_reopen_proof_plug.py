# Copyright (c) 2026 NVIDIA CORPORATION & AFFILIATES. All rights reserved.
# SPDX-License-Identifier: Apache-2.0

"""Stand-ins for reopen_proof.py (PLUG of _scene.py), in a tree that has the proof's early phases and the program
that makes a test again on a trial version (drivers/proofrun.py `again`, tests/more/_intake_plug.py): the stand-ins
of that package, on top of the proof's own, on top of the stand-ins of the reopen stage (_reopen_scene.py, which
carries out the data lane's). What the tasks of the proof report is INTAKE_PLAY (see _intake_plug.py); the trial
version of a round is its label `r<round>`.
REOPEN_PROOF=other   in the report of a trial version the test of the bytes fails as well: a test of the same list
                     that held on the version in use (the row is changed before kit/proofs.py writes the report, so
                     the report is a whole one)"""
import json
import os
import runpy
from pathlib import Path

import proofrun

HERE = Path(__file__).resolve().parent
os.environ['INTAKE_LANE'] = str(HERE / '_proof_plug.py')
os.environ['PROOF_LANE'] = str(HERE / '_reopen_scene.py')
if os.environ.get('REOPEN_PROOF') == 'other':
    _real = proofrun._proofs

    def _proofs(cfg=None):
        mod = _real(cfg)
        report = mod.report

        def other(out, rows, **kw):
            spec = json.loads((Path(out).parent / 'SPEC.json').read_text())
            if spec.get('trial'):
                for r in rows:
                    if r.get('kind') == 'bytes':
                        r.update(ok=False, says='a stand-in: the trial version read other bytes than its pin names')
            return report(out, rows, **kw)
        mod.report = other
        return mod
    proofrun._proofs = _proofs
task_done = runpy.run_path(str(HERE / '_intake_plug.py'))['task_done']
