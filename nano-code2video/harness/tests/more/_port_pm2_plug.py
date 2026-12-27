# Copyright (c) 2026 NVIDIA CORPORATION & AFFILIATES. All rights reserved.
# SPDX-License-Identifier: Apache-2.0

"""A plug of tests/more/_scene.py for the tests port_pm2_*. It stands in for no session. Before the scheduler of
the scene starts it does what a test asks for by a variable of the environment:
PORT_PM2_MODE   makes the new run a run of this tool (codex, claude): the run gets the config.json and the
                stamp.json of a twin that the tree's own pool/mkrun.py makes, with the config the scene has just
                written, on a made-up site of slurm whose `models.mode` is that tool (_port_pm2.site_fixture; site
                and pool lie beside the run). Where that command writes the stamp of the run it makes, the stamp
                is that command's and none is laid; where it writes none, the stamp is laid as siteconf.stamp
                says on that site. The plug says which in one line of the scene's output, `PORT_PM2_BOUND [how,
                what the config says beside what the scene wrote]`. It is done at the moment the scene pins its
                run (release.pin, passed through once, with the config the run then has): the config is there
                by then, and the scheduler has not started. Where the tree has no seat seam of its own, the
                stand-in of _port_pm2.py is put in its place (lib.models_mode, lib.seat, lib.review_effort,
                lib.sat_by: the same names and rules);
PORT_PM2_PLUG   then loads another plug (a test's stand-ins for the scene: its names become this plug's)."""
import json
import os
import runpy
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import _port_pm2 as _P  # noqa: E402
import c2vtree as _c2vtree  # noqa: E402
import lib as _lib  # noqa: E402

_tree = Path(_c2vtree.__file__).resolve().parent    # the tree whose scheduler makes the scene (_scene.py has imported its c2vtree; sys.argv[0] is this file while it loads)
_run = Path(sys.argv[1]).resolve()                  # _scene.py has put [TREE/sched.py, RUN] into sys.argv before it loads a plug
_mode = os.environ.get('PORT_PM2_MODE')
if _mode:
    assert (_tree / 'sched.py').exists() and _mode in ('codex', 'claude'), (_tree, _mode)
    if not (_run / 'stamp.json').exists():           # (a scene that starts again keeps what it has)
        _pin = _lib.release.pin

        def _bound(run, cfg, script='sched.py'):
            _lib.release.pin = _pin
            assert Path(run).resolve() == _run and not (_run / 'stamp.json').exists() and cfg == _lib.read_json(_run / 'config.json'), run
            how, added = _P.site_fixture(_tree, _run.parent, _run, 'slurm', _mode)
            print('PORT_PM2_BOUND ' + json.dumps([how, added], sort_keys=True), flush=True)
            return _pin(run, _lib.read_json(_run / 'config.json'), script)
        _lib.release.pin = _bound
    if not hasattr(_lib, 'models_mode'):
        _P.seam(_lib)
if os.environ.get('PORT_PM2_PLUG'):
    globals().update({k: v for k, v in runpy.run_path(os.environ['PORT_PM2_PLUG']).items() if not k.startswith('__')})
