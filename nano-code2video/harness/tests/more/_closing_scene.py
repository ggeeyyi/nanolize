# Copyright (c) 2026 NVIDIA CORPORATION & AFFILIATES. All rights reserved.
# SPDX-License-Identifier: Apache-2.0

"""Stand-ins for closing_scene.py (PLUG of _scene.py): those of _closure_scene.py, and the seats that closing.py adds.

  again   {"closew" | "closev" | "closeb": {version: {element: [a, b]}}}
                               the panel that is asked again about an element: of the three judges of each family
                               the first a (Codex) and b (Claude) reject it. closew: the look at a fix version that
                               is about to be refused; closev: the look at the version before it; closeb: the look
                               that would cure a finding
  verify  "cured" | "still there" | "worse" | "cannot tell"     what every verify seat says of every problem
  settle_error  words          the standard's reading at the end of the scene (closing.enforce) raises an error with
                               these words, in this start of the scheduler
"""
import json
import os
import re
import runpy
from pathlib import Path

import c2vtree  # noqa: E402
import lib

base = runpy.run_path(str(Path(__file__).with_name('_closure_scene.py')))
PLAY = json.loads(os.environ.get('PLAY') or '{}')

if PLAY.get('settle_error'):
    import closing

    def _raise(*a, **k):
        raise RuntimeError(PLAY['settle_error'])

    closing.enforce = _raise


def task_done(name, t, w, role):
    rc = base['task_done'](name, t, w, role)
    kind = name.split('_')[0]
    if kind in ('closew', 'closev', 'closeb'):
        tag, k, seat = name.split('_')[1], name.split('_')[-2], name.split('_')[-1]
        n = (((PLAY.get('again') or {}).get(kind) or {}).get(tag) or {}).get(k)
        if n is not None:
            ids = [i['id'] for i in json.loads((c2vtree.ROOT / 'judge/close/contact.json').read_text())['items']]
            fail = int(seat[-1]) < n[0 if seat.startswith('codex') else 1]
            (w / 'answer.json').write_text(json.dumps(dict(
                accept='fail' if fail else 'pass', reason='it does not rest on the pile' if fail else 'none',
                checks=[dict(id=i, verdict='fail' if fail and i == ids[0] else 'pass', note='there is a gap under it' if fail and i == ids[0] else 'none') for i in ids])))
    elif kind in ('verify', 'label') and (w / 'answer.json').is_file():
        try:
            text = (Path(lib.C.RUN) / 's' / name / 'PROMPT.md').read_text(errors='replace')
        except OSError:
            text = ''
        if kind == 'verify':
            items = [dict(id=i, outcome=PLAY.get('verify', 'cured'), reason='stand-in: the picture as it is')
                     for i in re.findall(r'^(V\d+)\. The problem as it was stated:', text, re.M)]
        else:
            items = [dict(id=i, in_reach='cannot tell', needs=['none'], cure='none', reason='stand-in: by what the finding is')
                     for i in re.findall(r'^(L\d+)\. The problem:', text, re.M)]
        (w / 'answer.json').write_text(json.dumps(dict(items=items)))
    return rc
