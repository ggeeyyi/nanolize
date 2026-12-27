# Copyright (c) 2026 NVIDIA CORPORATION & AFFILIATES. All rights reserved.
# SPDX-License-Identifier: Apache-2.0

"""The stand-in for the check of a fix author's label (checks/closing.py, label_check), for the scenes of the
reopen tests: it answers as the environment LABEL says (JSON: verdict, needs, reach, why, cure), in the form the
module gives (needs: the ids of what must change, reach: their kinds), for every open item of the shot that its
author left to the data. install() is called in the scheduler's own process by a PLUG (_reopen_scene.py,
_reopen_joined_plug.py). In a tree that has the module only this one function is replaced; in a tree without it a
module of that name with this one function is put in its place. Either way reopen.labels() finds it."""
import json
import os
import sys
import types
from pathlib import Path


def install():
    try:
        import closing
    except ImportError:
        closing = sys.modules['closing'] = types.ModuleType('closing')
        closing.wants = lambda cfg, key: (cfg or {}).get(key, 'off') in ('report', 'act')      # (as the module answers for its keys)

    def label_check(run, cfg, sid, lock_out, ask=None, answer=None, finished=None, log=print, **kw):
        import closure
        say = json.loads(os.environ['LABEL'])
        assert (Path(lock_out) / 'check' / 'check.json').is_file(), lock_out
        log('stand-in label check: the items of %s, asked on the lock %s' % (sid, Path(lock_out).parents[1].name))
        return {it['id']: dict(verdict=say['verdict'], needs=say.get('needs', []), reach=say.get('reach'), why=say['why'], seat='label_' + sid,
                               family='claude', mechanical={}, cure=say.get('cure')) for it in closure.open_items(run, sid) if it.get('reach_by') == 'author'}
    closing.label_check = label_check
