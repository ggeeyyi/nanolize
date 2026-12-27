# Copyright (c) 2026 NVIDIA CORPORATION & AFFILIATES. All rights reserved.
# SPDX-License-Identifier: Apache-2.0

"""Stand-ins for intake_calls.py in the fake scene (PLUG of _scene.py): those of _intake_plug.py, and a reader of
the plan whose reading has the form that is asked for and names one thing a film should change."""
import json
import runpy
from pathlib import Path

_base = runpy.run_path(str(Path(__file__).resolve().parent / '_intake_plug.py'))
SAID = dict(what='hold the last shot two seconds longer', why='the turn of the part is not seen before the cut')
READING = dict(retelling='A thing is set down, turned and carried off.', about='A thing that changes hands.', untold=[], causes=[], unprepared=[], unpaid=[],
               cuts=[{'from': 'S1', 'to': 'S2', 'verdict': 'fine', 'why': 'the size changes'}], static=[],
               shots=[dict(shot=s, sees='boxes', does='shows the place', change='none') for s in ('S1', 'S2')], changes=[SAID])


def task_done(name, t, w, role):
    rc = _base['task_done'](name, t, w, role)
    if name.startswith('plan_read_'):
        (w / 'answer.json').write_text(json.dumps(READING))
    return rc
