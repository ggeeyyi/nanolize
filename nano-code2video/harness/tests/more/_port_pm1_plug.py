# Copyright (c) 2026 NVIDIA CORPORATION & AFFILIATES. All rights reserved.
# SPDX-License-Identifier: Apache-2.0

"""A plug of tests/more/_scene.py for tests/more/port_pm1_scene.py. It does what a test asks for by a variable of
the environment:
PORT_PM1_STAMP  gives the new run a stamp before its scheduler starts (the file pool/mkrun.py writes for a run of
                one tool or of the backend `local`); a run of the backend `local` also gets the facts of its
                machine (RUN/machine.json: tests/more/_port_pm1_facts.py), as a run of that backend has them;
PORT_PM1_LOOKS  a file: every call of the scene's process that names a stamp.json (os.stat, os.lstat, os.open,
                os.access, open) is added to it as one line, at the moment of the call;
PORT_PM1_GONE   "N FILE": the stamp of the run goes while the scheduler works: it is moved to stamp.away at the N-th
                session the scheduler would make (lib.new_session), before that call, and the name of that session
                is written to FILE. The keeper is told to look (fresh=True), as a keeper that holds its answer to
                the file sees by itself.
It stands in for nothing."""
import builtins
import io
import os
import sys
from pathlib import Path

_run = Path(sys.argv[1]).resolve()                  # _scene.py has put [sched.py, RUN] into sys.argv before it loads a plug
if os.environ.get('PORT_PM1_STAMP') and not (_run / 'stamp.json').exists():
    (_run / 'stamp.json').write_text(os.environ['PORT_PM1_STAMP'])
    if '"local"' in os.environ['PORT_PM1_STAMP'] and not (_run / 'machine.json').exists():
        import json
        from _port_pm1_facts import FACTS
        (_run / 'machine.json').write_text(json.dumps(FACTS))


def _watch(mod, name, key, book):
    real = getattr(mod, name)

    def call(*a, **kw):
        for x in list(a) + list(kw.values()):
            if isinstance(x, (str, bytes, os.PathLike)) and os.path.basename(os.fsdecode(x)) == 'stamp.json':
                fd = os.open(book, os.O_WRONLY | os.O_APPEND | os.O_CREAT)
                os.write(fd, ('%s %s\n' % (key, os.fsdecode(x))).encode())
                os.close(fd)
        return real(*a, **kw)
    setattr(mod, name, call)


if os.environ.get('PORT_PM1_LOOKS'):
    for _name in ('stat', 'lstat', 'access'):
        _watch(os, _name, 'os.' + _name, os.environ['PORT_PM1_LOOKS'])
    _watch(builtins, 'open', 'open', os.environ['PORT_PM1_LOOKS'])
    _watch(io, 'open', 'open', os.environ['PORT_PM1_LOOKS'])


if os.environ.get('PORT_PM1_GONE'):
    import lib  # noqa: E402  (_scene.py has loaded it; sched.py takes lib.new_session by name after this plug)
    import siteconf  # noqa: E402
    _nth, _book = os.environ['PORT_PM1_GONE'].split(' ', 1)
    _count, _real_new = [0], lib.new_session

    def _new_session(name, *a, **kw):
        _count[0] += 1
        if _count[0] == int(_nth) and (_run / 'stamp.json').exists():
            os.rename(_run / 'stamp.json', _run / 'stamp.away')
            siteconf.made(_run, fresh=True)
            Path(_book).write_text(name)
        return _real_new(name, *a, **kw)
    lib.new_session = _new_session
