# Copyright (c) 2026 NVIDIA CORPORATION & AFFILIATES. All rights reserved.
# SPDX-License-Identifier: Apache-2.0

"""The stand-ins of the composition scene (_compose_plug.py) and, on top of them, what a test asks for in NOTMADE:

    fail: [task, ...]             the task ends with rc 1 and the last words of a build that found no device
          {task: words, ...}      the same with these last words, in the log that the task's command writes
    drop: {task: [package, ...]}  the task ends well, and its build report says that these packages kept their
                                  stand-ins after that error (kit/build.py goes on and saves)
    watch: true                   every call of notmade.made() in the scheduler's process is written to
                                  RUN/made_calls.json with what lay on disk, at that moment, under the name the call
                                  was given as its evidence (the test's own instrument; the call itself is untouched)
"""
import json
import os
import re
import runpy
from pathlib import Path

import lib

base = runpy.run_path(str(Path(__file__).with_name('_compose_plug.py')))['task_done']
WANT = json.loads(os.environ.get('NOTMADE') or '{}')
TRACE = ('Traceback (most recent call last):\n  File "/home/c2v/work/out/base.py", line 94, in build_base\n    cuda_setup.enable_cuda(sc)\n'
         '  File "/home/c2v/kit/cuda_setup.py", line 21, in enable_cuda\n    raise RuntimeError("no CUDA device found")\n'
         'RuntimeError: no CUDA device found\n')


def watch():
    """Put the watch on notmade.made(), once, in the scheduler's process (called when the first task of a start is done:
    the scheduler has its modules by then, and no composition has ended yet)."""
    import notmade
    if getattr(notmade.made, 'watched', False):
        return
    made_ = notmade.made

    def made(run, source, shot, check, version=None, evidence=(), pin=None, task=None):
        rows = [lib.read_json(Path(run) / str(e)) for e in evidence or ()]            # before the call: what the closing will name
        got = made_(run, source, shot, check, version, evidence, pin=pin, **({'task': task} if task is not None else {}))
        log = Path(run) / 'made_calls.json'
        calls = lib.read_json(log) or []
        calls.append(dict(shot=shot, check=check, version=version, evidence=[str(e) for e in evidence or ()], pin=pin, task=task, took=bool(got),
                          on_disk=[dict(there=isinstance(r, dict), sha256=(r or {}).get('sha256'), not_made=len((r or {}).get('not_made') or []),
                                        shards=[[s.get('name'), bool(s.get('observed')), s.get('sha256')] for s in (r or {}).get('shards') or []])
                                   for r in rows]))
        lib.write_json(log, calls)
        return got

    made.watched = True
    notmade.made = made


def task_done(name, task, work, role):
    if WANT.get('watch'):
        watch()
    rc = base(name, task, work, role)
    if name in WANT.get('fail', ()):
        if isinstance(WANT['fail'], dict):
            log = re.search(r'>\s*(out/[\w./-]+\.log)', str(task.get('cmd') or ''))
            (work / 'out').mkdir(exist_ok=True)
            (work / (log.group(1) if log else 'out/build.log')).write_text(WANT['fail'][name])
        else:
            (work / 'out/build.log').write_text(TRACE)
        return 1
    if name in WANT.get('drop', {}):
        p = work / 'out/preview/build_report.json'
        rep = lib.read_json(p)
        for row in rep['packages']:
            if row['id'] in WANT['drop'][name]:
                row.update(status='error, stand-ins kept', error=TRACE)
        lib.write_json(p, rep)
    return rc
