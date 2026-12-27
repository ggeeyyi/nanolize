# Copyright (c) 2026 NVIDIA CORPORATION & AFFILIATES. All rights reserved.
# SPDX-License-Identifier: Apache-2.0

"""What the tests port_PR2_* share: a site file of one local machine, a run made on such a machine by pool/mkrun.py
itself, the facts of a machine that a test writes in place of a measurement, and the node agent loaded without its
loop. Nothing here needs a GPU."""
import json
import os
import subprocess
import sys
import tempfile
import time
from pathlib import Path


def local_site(tree, **local):
    """A site file like the one in force (C2V_SITE, else TREE/site.json) with `backend: "local"` and the group
    `local`, written to a new folder and named in C2V_SITE. Call it before the first program of the tree reads
    the site. Keys of the group that other parts require (siteconf.LOCAL) get a value of their type. Returns the path."""
    p = local_site_file(tree, **local)
    os.environ['C2V_SITE'] = str(p)
    return p


def local_site_file(tree, **local):
    """The site file of local_site(), written and NOT put in force: the path. For a test whose own processes keep
    the site file they began with and that only has a run made on a local machine (made_local(..., site=PATH))."""
    sys.path.insert(0, str(tree))
    import siteconf
    data = json.loads(Path(os.environ.get('C2V_SITE') or Path(tree) / 'site.json').read_text())
    tmp = Path(tempfile.mkdtemp(prefix='port_PR2_site-'))
    group = dict(gpus=[0])
    group.update(local)
    for key, (kind, empty) in siteconf.LOCAL.items():
        name = key.split('.', 1)[1]
        if name not in group and not empty:
            group[name] = {str: str(tmp / name), int: 1, list: [0], dict: {}}.get(kind, '')
    data.update(backend='local', local=group)
    p = tmp / 'site.json'
    p.write_text(json.dumps(data))
    return p


SAID = 'siteconf.stamp('                            # in pool/mkrun.py: the command writes the stamp of the run it makes (a line of another part of this work; tests/more/_port_pm2.py reads a tree by the same words)


def stamp_by(tree, run, lay):
    """WHO wrote the stamp of the run that pool/mkrun.py of `tree` has just made under the site file of a local
    machine. An assertion, where a printed line alone would be no row:
      - mkrun.py of this tree names the stamp it writes (its text holds `siteconf.stamp(`): the test lays NONE.
        The run holds the stamp mkrun wrote, or this fails;
      - mkrun.py of this tree names none (this part by itself: no program of it writes a stamp): the run holds
        none, or this fails. lay(FILE) then writes the stamp, and the answer says that the test laid it.
    Gives the words for the line of a row."""
    file = os.path.join(str(run), 'stamp.json')
    if SAID in (Path(tree) / 'pool' / 'mkrun.py').read_text():
        assert os.path.lexists(file), ('pool/mkrun.py of this tree writes the stamp of the run it makes (its text names `%s`) and left none in %s, a run made '
                                       'under the site file of a local machine. On such a tree the test lays no stamp.' % (SAID, run))
        return 'pool/mkrun.py'
    assert not os.path.lexists(file), 'pool/mkrun.py of this tree names no `%s` and left a stamp.json in %s' % (SAID, run)
    lay(file)
    return 'the test, from siteconf.stamp() (pool/mkrun.py of this tree writes none)'


def made_local(tree, run, pinned=False, site=None):
    """The folder `run` made into a run of one local machine BY pool/mkrun.py ITSELF, the way a person makes one:
    `mkrun.py POOL NAME --hold --no-auth --config JSON` of the install `tree`, POOL the folder above `run`, under
    the site file of a local machine (the one in force, or `site`). The config given is the one the folder holds
    (the fixture's, or the test's own; `{}` when it holds none). What makes the run a local run is then what the
    doors of this tree wrote, and nothing a test wrote by hand:
      - the stamp is mkrun's where this tree's mkrun writes one: there the test lays none, and a run that
        mkrun left without a stamp fails here (stamp_by). Where mkrun names none (no program of this part writes
        a stamp), the stamp is siteconf.stamp() of the config that mkrun wrote, asked under the same site file
        and written here, and the answer says so;
      - no key is written into the config by the test: the keys mkrun added to it are named in the answer;
      - the facts of the machine are in the run only if the pool was measured before (POOL/machine.json): mkrun
        copies them, as it does for a person.
    pinned=True: the folder is the run of tests/core/fixture.py, which pins its run when it is imported
    (sched.json and release.sha256). mkrun makes no run where a sched.json is ("exists already") and writes both
    files itself, so the fixture's two are taken away first, and the pin mkrun wrote is checked against the
    config it wrote (release.verify, in a process of its own).
    The folder must be one that POOL/runs.txt does not name yet: a tree whose mkrun gives a stamp makes no run
    under a name its pool has had (lib.names_held there), and this helper does not touch runs.txt. So a test
    makes its local run first and registers it after (`--hold`: the one who made the run appends it), and a test
    whose first part runs the fixture's folder WITHOUT a stamp has its local part in a process of its own, on a
    fixture and a run of its own (child_of).
    The answer is a sentence for a row's printed line: who wrote the stamp and which keys mkrun added."""
    run, tree = Path(run), Path(tree)
    env = dict(os.environ) if site is None else dict(os.environ, C2V_SITE=str(site))
    had = json.loads((run / 'config.json').read_text()) if (run / 'config.json').exists() else {}
    if pinned:
        for name in ('sched.json', 'release.sha256'):
            (run / name).unlink()
    assert not (run / 'sched.json').exists() and not (run / 'stamp.json').exists(), 'made_local makes a run: %s holds one already' % run
    p = subprocess.run([sys.executable, '-B', str(tree / 'pool' / 'mkrun.py'), str(run.parent), run.name, '--hold', '--no-auth', '--hi', '1', '--med', '0',
                        '--config', json.dumps(had)], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, timeout=600, env=env)
    assert p.returncode == 0 and (run / 'sched.json').exists() and (run / 'config.json').exists(), \
        'pool/mkrun.py did not make the run %s: rc %s\n%s' % (run, p.returncode, p.stdout[-3000:])
    ask = ('import sys, json\nfrom pathlib import Path\nsys.path.insert(0, sys.argv[1])\nimport c2vtree, siteconf, release\nrun = Path(sys.argv[2])\n'
           'release.verify(run)\nprint(json.dumps(dict(site=siteconf.site().backend, '
           'stamp=siteconf.stamp(json.loads((run / "config.json").read_text())))))')
    q = subprocess.run([sys.executable, '-B', '-c', ask, str(tree), str(run)], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, timeout=600, env=env)
    assert q.returncode == 0, 'the run %s that pool/mkrun.py made: its pin does not hold, or its stamp cannot be asked for:\n%s' % (run, q.stdout[-3000:])
    got = json.loads(q.stdout.strip().splitlines()[-1])
    assert got['site'] == 'local', 'made_local makes a run under the site file of a local machine; the one given says the backend %r' % got['site']
    by = stamp_by(tree, run, lambda file: Path(file).write_text(json.dumps(got['stamp'])))
    stamp, config = json.loads((run / 'stamp.json').read_text()), json.loads((run / 'config.json').read_text())
    assert isinstance(stamp, dict) and stamp.get('backend') == 'local', 'the stamp of a run made on a local machine says the backend `local`: %s' % stamp
    changed = sorted(k for k in had if config.get(k) != had[k])
    assert not changed, 'pool/mkrun.py changed keys of the config it was given: %s' % changed
    return 'made by pool/mkrun.py itself; its stamp %s written by %s; keys mkrun.py added to its config: %s' % (
        json.dumps(stamp, sort_keys=True), by, ', '.join(sorted(set(config) - set(had))) or 'none')


def child_of(file, tree, word, timeout=900, mode='local'):
    """The local part of a test in a process of its own: `python3 FILE TREE local`, which has a fixture and a run
    of its own and makes that run local (made_local) before anything asks for its stamp. For a test whose first
    part runs the fixture's folder without a stamp: that folder is registered in its pool, and no door makes a
    local run under a name its pool has had. What the child printed is printed here; it must end with 0 and say
    `word`. When it fails, the end of what it printed is in the message, so that its own failing line is the last
    of the log. mode: the word the child is started with after TREE, for a test that has another child than its
    local part (port_PR2_pilots: `nostamp`, a run that is never made local under the site file of a local machine)."""
    p = subprocess.run([sys.executable, str(file), str(tree), mode], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, timeout=timeout)
    sys.stdout.write(p.stdout)
    sys.stdout.flush()
    assert p.returncode == 0 and word in p.stdout, \
        'the rows of %s (the child of this test): rc %d; the end of what it printed (its own failing line is the last):\n%s' % (
            'a local run' if mode == 'local' else 'the child `%s`' % mode, p.returncode, p.stdout[-6000:])


def uuid(i):
    return 'GPU-%08x-1111-2222-3333-%012x' % (i, i)


def facts(n=1, factor=1.0, mode='stretched', total_mb=24564, free='unsaid', **limits):
    """The facts of a machine with n cards (node/machine.py measure()), as a test states them. Their device files
    are /dev/nvidia240 and up: files that no node has, so nothing of a real card is ever shown by a test. free:
    what the measure says of its cards (True, False, None: machine.free()); left out, the facts are those of a
    measure made before that was said."""
    import machine
    lim = dict(sessions=4, seats_per_gpu=2, renders=n, source={})
    lim.update(limits)
    per = None if factor is None else machine.REFERENCE['per_sample_s'] * factor
    out = dict(version=machine.VERSION, at=round(time.time(), 1), host='testbox',
                gpus=[dict(index=i, uuid=uuid(i), name='TEST CARD 24GB', total_mb=total_mb, used_mb=300, minor=240 + i,
                           bench=None if per is None else dict(per_sample_s=per, first_s=5.0, at=time.time())) for i in range(n)],
                all_gpus=n, driver='000.00', cpu_threads=16, ram_mb=64000, blender='4.5.17 LTS', gpu_cache=True, frame_seconds=mode, limits=lim,
                memory=dict(process_mb=machine.PROCESS_MB, headroom_mb=machine.HEADROOM_MB),
                bench=None if per is None else dict(id=machine.REFERENCE['bench'], low=machine.BENCH['low'], high=machine.BENCH['high'],
                                                    size=list(machine.BENCH['size']), per_sample_s=per, first_s=5.0, at=time.time()),
                factor=factor, reference=dict(machine.REFERENCE))
    if free != 'unsaid' and out['bench']:
        out['bench']['free'] = free
        for g in out['gpus']:
            g['bench']['free'] = free
    return out


def agent(tree, pool, minutes=10):
    """The node agent's program up to its loop, loaded for POOL: its names as a dict. Its launch() is replaced by
    one that seats the task as the real one does (running, on_gpu, excl) and starts nothing; what it was given
    is in ag['taken'] as (task, gpus). The real one is kept as ag['launch_real'] (port_PR2_cards runs it)."""
    import c2vtree
    path = c2vtree.find('agent.py', tree)
    old = sys.argv
    sys.argv = ['agent.py', str(pool), str(minutes)]
    ag = {'__file__': str(path), '__name__': 'agent_head'}
    try:
        exec(compile(path.read_text().split('signal.signal(signal.SIGTERM')[0], str(path), 'exec'), ag)
    finally:
        sys.argv = old
    ag['T_END'] = time.time() + 7200
    ag['taken'] = []

    def launch(key, task, fname, mine, run, tries=0, topup=0):
        ag['taken'].append((task, list(mine)))
        ag['running'][key] = dict(proc=None, task=task, proof=None, fh=[], gpus=list(mine), start=time.time(), first=time.time(), file=fname, run=run,
                                  tries=tries, retry_at=None, suffix='', work=Path(task['dir']) / 'gen')
        for g in mine:
            ag['on_gpu'][g].add(key)
            if task.get('excl'):
                ag['excl'].add(g)
    ag['launch_real'] = ag['launch']                 # node/agent.py's own launch(), for the test that reads what a task is started with
    ag['launch'] = launch
    return ag


def leave(ag, name):
    """The task has ended: its seat is free again (agent.free), and its claim is gone."""
    for key, r in list(ag['running'].items()):
        if key[1] == name:
            ag['free'](key, r)
            try:
                os.unlink(Path(key[0]) / 'q' / 'run' / r['file'])
            except OSError:
                pass


def stops(ag):
    """The node agent stops: the lines it runs then (the `finally:` of its loop, the last lines of node/agent.py)
    are run on the loaded agent as they stand in the tree. A task that is running goes back to the queue. The
    agent's own helper processes are not there in a test (nvidia-smi, the sampler of its processes)."""
    import textwrap
    text = Path(ag['__file__']).read_text()
    mark = '\nfinally:\n'
    assert text.count(mark) == 1, 'node/agent.py has one top-level `finally:`, the end of its loop'
    ag['smi'] = None
    ag['sampler'] = type('NoSampler', (), dict(stop=lambda self: None))()
    exec(compile(textwrap.dedent(text[text.index(mark) + len(mark):]), ag['__file__'] + ' (the lines of its stop)', 'exec'), ag)
