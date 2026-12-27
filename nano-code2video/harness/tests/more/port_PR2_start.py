# Copyright (c) 2026 NVIDIA CORPORATION & AFFILIATES. All rights reserved.
# SPDX-License-Identifier: Apache-2.0

"""The start of a scene's scheduler and the stamp of its run (sched.py: local_start, main).

The stamp of a run is judged once, at the start of its scheduler, behind lib.init. Nothing asks for it while
sched.py is loaded, and no question for it can end in a traceback.

A. By the text of sched.py: no statement outside a function asks for a stamp (hold.local_run, siteconf.made) or
   calls local_start(); main() calls local_start() once, as the statement right after the one that holds
   lib.init, and returns 78 with the line it gave; no other place calls it.
B. A run without a stamp, and a run whose stamp says `slurm` and `both` (every run of today), each in a process of
   its own: loading the scheduler does not call hold.local_run and leaves the run folder as it was. local_start()
   gives None, leaves the folder as it was, leaves the config the same dict with the same values, does not load
   node/machine.py, and looks at the stamp file once at most (the one keeper); asked again, it looks at no file.
   (The looks are the calls of the function by which the keeper of this tree looks at the file: siteconf._made_read
   on the later keeper, siteconf._made_now on the one before. A hook on a function the keeper does not call counts
   nothing: that was this row for a time. So both counts of this row are checked themselves, where a
   call is certain: local_start() asks hold.local_run, and siteconf.made(run, fresh=True) looks at the file. A
   count that does not move there fails the row.)
C. A run whose stamp.json is no stamp (bytes that are no JSON, an empty file, a field too many, a value that is
   no backend), each in a process of its own: loading the scheduler does not raise, does not call
   hold.local_run and leaves the folder as it was. main() returns 78 and writes ONE line to stderr, "stamp
   mismatch for RUN: ..." with the name of the file; no traceback; no task, no session, no stage record and no
   RUN/frame_seconds.json is there after. (On a tree whose lib.init judges the stamp that
   line is lib.init's and nothing at all is written into the run; this test holds what both have in common.)
D. A local run on a machine that needs twice the time, whose config asks for a `reel_min` that is in the range
   and is out of it once stretched: loading the scheduler takes the config as asked (the reference's check, on
   what was asked); local_start() writes RUN/frame_seconds.json and then stops with the reference's own
   sentence for the key, on the value in force. The seconds of a frame, stretched or kept: port_PR2_memory.
E. A local run whose scene meets a render that does not fit its GPU (lib.MemoryShort; raised here by a stand-in
   at the first step of the scene, `SIM.startup`, so that main()'s own lines for it run and nothing else of a
   scene does): the scene stops and WAITS. main() returns the exit code of a waiting scene (gate.EXIT),
   RUN/blocked.json has the kind `MemoryShort`, the stage, the sentence, the numbers of the card, the task and
   the two ways on of the refusal itself; there is no failed.flag and no stop.flag. It is not a failed scene.
   (What makes the sentence and the numbers: port_PR2_memory, rows 3 and 4.)

The local runs of D and E are made the way a run of one local machine is made (local_run below): the site file of
a local machine is in force, the pool holds the facts of its machine (POOL/machine.json; no card is measured here,
the test states them), and pool/mkrun.py ITSELF makes the run from the config. The scheduler is then started on
that run as mkrun.py left it: its config, its pin, its copy of the machine's facts and, on a tree whose mkrun.py
writes the stamp of a run, its stamp. This test writes nothing into the config of such a run. On a tree whose
mkrun.py writes no stamp (that door is another part's), the test lays the one that siteconf.stamp() gives for the
run's config under the same site file, and the line of the row says who wrote it. Which of the two it is is
ASSERTED (tests/more/_port_PR2.py, stamp_by): where the text of this tree's mkrun.py names the stamp it writes,
the test lays none, and a run that mkrun.py left without a stamp fails the row.
Of the two rows, E is the one that holds what a START asks of such a run: it goes through main(), behind lib.init
(on a tree whose start holds the config of a local run against its stamp, a run that lacks what mkrun.py writes
for that ends with 78 there). Row D calls local_start() alone and says nothing of that."""
import ast
import contextlib
import io
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

tree = Path(sys.argv[1]).resolve()
here = Path(__file__).resolve().parent
BAD = dict(bytes=b'\x00\xff this is no JSON', empty=b'', more=json.dumps(dict(backend='local', models='both', more=1)).encode(),
           value=json.dumps(dict(backend='cloud', models='both')).encode())
GOOD = dict(none=None, slurm=json.dumps(dict(backend='slurm', models='both')).encode())
LOCAL = ('over', 'short')                           # the two cases whose run is a run of one local machine, made by pool/mkrun.py (local_run)
MARK = 'port_PR2_start child: '
SHORT = dict(said='GPU memory is short: the render of this test did not fit its GPU (TEST CARD 24GB, 24564 MiB; 300 MiB were free on it). The scene waits.',
             ways=['go on with --resume when the card is free', 'or see docs/SITE.md for a card with more memory'],
             mem=dict(total_mb=24564, peak_mb=24400, free_mb=300, card='TEST CARD 24GB', alone=True), task='render')


def listing(r):
    return sorted(str(p.relative_to(r)) for p in Path(r).rglob('*'))


def local_run(F, cfg, facts):
    """A run of one local machine, made by pool/mkrun.py itself in a pool whose machine has these facts. Call it
    with the site file of a local machine in force (C2V_SITE), in this process and so in mkrun.py's.
    Gives (the run folder, what is to say of its making)."""
    import machine
    import siteconf
    pool = F.root / 'pool'
    pool.mkdir()
    machine.write(pool, facts)                      # the pool was measured: POOL/machine.json, as the measure of a pool writes it
    p = subprocess.run([sys.executable, '-B', str(tree / 'pool' / 'mkrun.py'), str(pool), 'run', '--hold', '--no-auth', '--hi', '1', '--med', '0',
                        '--config', json.dumps(cfg)], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, timeout=600)
    run = pool / 'run'
    assert p.returncode == 0 and (run / 'config.json').exists() and (run / 'sched.json').exists(), \
        'pool/mkrun.py did not make the run of one local machine: rc %d, %s' % (p.returncode, p.stdout[-2000:])
    import _port_PR2 as P
    # who wrote the stamp, as an assertion (stamp_by): where this tree's mkrun.py names the stamp it writes the test lays none; where it names none, the one file of the run that the test lays
    by = P.stamp_by(tree, run, lambda file: F.write(Path(file), siteconf.stamp(F.lib.read_json(run / 'config.json'))))
    stamp, config = F.lib.read_json(run / siteconf.MADE), F.lib.read_json(run / 'config.json')      # (read as files: the keeper of stamps is not asked before the start)
    assert isinstance(stamp, dict) and stamp.get('backend') == 'local', 'the run that was made under a local site file is not stamped `local`: %r (by %s)' % (stamp, by)
    assert machine.read(run) == machine.read(pool), 'the run does not keep the facts of the machine it was made on'
    return run, dict(stamp_by=by, stamp=stamp, added=sorted(set(config) - set(cfg)), changed=sorted(k for k in cfg if config.get(k) != cfg[k]))


def child(case):
    """One process, one run, one start. Prints one line of JSON and ends at once (a start leaves a thread behind:
    the scheduler's own, which looks at the run every 5 s and ends the process with 78 when the run is gone. So
    this process does not take its folder away; the one that started it does, when this one has ended)."""
    sys.path.insert(0, str(here))
    sys.path.insert(0, str(tree / 'tests' / 'core'))
    site = None
    if case in LOCAL:                               # one local machine: its site file is in force before a program of the tree reads a site
        import _port_PR2 as P
        site = P.local_site(tree, gpus=[0])
    import fixture as F
    import hold
    import siteconf
    lib, run = F.lib, F.run
    out = dict(case=case, root=str(F.root), site=None if site is None else str(site.parent))
    cfg = dict(res=[256, 144], frames=9, fable=False, view_s=1)
    if case == 'over':
        run, out['made'] = local_run(F, dict(cfg, reel_min=100), P.facts(1, factor=2.0))
    elif case == 'short':
        run, out['made'] = local_run(F, cfg, P.facts(1))
    elif BAD.get(case, GOOD.get(case)) is not None:
        (run / 'stamp.json').write_bytes(BAD.get(case, GOOD.get(case)))
    asked, looks = [], []
    reader = '_made_read' if hasattr(siteconf, '_made_read') else '_made_now'      # the function by which the keeper looks at the file (the later keeper's; the earlier one's)
    real_local, real_read = hold.local_run, getattr(siteconf, reader)
    hold.local_run = lambda r: (asked.append(str(r)), real_local(r))[1]
    setattr(siteconf, reader, lambda p: (looks.append(str(p)), real_read(p))[1])
    was = listing(run)
    try:
        s = F.module('sched', run)
    except BaseException as exc:                    # what this test is about: a load that ends in an error
        out.update(load='%s: %s' % (type(exc).__name__, exc))
        return out
    out.update(load=None, asked_at_load=list(asked), written_at_load=sorted(set(listing(run)) - set(was)))
    if case in GOOD:
        held, values, n = s.CFG, json.dumps(s.CFG, sort_keys=True, default=str), len(looks)
        out.update(start=s.local_start(), same_dict=s.CFG is held, same_values=json.dumps(s.CFG, sort_keys=True, default=str) == values,
                   written_at_start=sorted(set(listing(run)) - set(was)), machine_loaded='machine' in sys.modules, looks=len(looks) - n,
                   asked_at_start=len(asked))
        n = len(looks)
        out.update(start_again=s.local_start(), looks_again=len(looks) - n)
        n = len(looks)                              # the two counts are checked themselves: here a look at the file is certain
        siteconf.made(run, fresh=True)
        out.update(reader=reader, hook_fires=len(looks) - n)
    elif case == 'over':
        out.update(reel_min_loaded=s.CFG['reel_min'])
        try:
            out.update(start=s.local_start())
        except ValueError as exc:
            out.update(start='ValueError: %s' % exc)
        out.update(seconds=lib.read_json(run / 'frame_seconds.json'), reel_min_after=s.CFG['reel_min'], local=hold.local_run(run))
    elif case == 'short':
        import gate
        e = lib.MemoryShort(SHORT['said'], SHORT['ways'], SHORT['mem'], SHORT['task'])

        def short():
            raise e

        s.SIM.startup = short                       # the first step of a scene (sched.main): the stand-in for a render that did not fit
        err, std = io.StringIO(), io.StringIO()
        with contextlib.redirect_stderr(err), contextlib.redirect_stdout(std):
            try:
                rc = s.main()
            except BaseException as exc:
                rc = '%s: %s' % (type(exc).__name__, exc)
        out.update(rc=rc, exit=gate.EXIT, marker=lib.read_json(run / gate.MARKER), failed=(run / 'failed.flag').exists(), stopped=(run / 'stop.flag').exists(),
                   stage=s.NOW['stage'], local=hold.local_run(run), err=err.getvalue()[-1500:], std=std.getvalue()[-1500:])
    else:
        err, std = io.StringIO(), io.StringIO()
        with contextlib.redirect_stderr(err), contextlib.redirect_stdout(std):
            try:
                rc = s.main()
            except BaseException as exc:
                rc = '%s: %s' % (type(exc).__name__, exc)
        out.update(rc=rc, err=err.getvalue(), std=std.getvalue(), run=str(run),          # (std: a start whose lib.init does not judge the stamp has said its first line)
                   left={d: sorted(os.listdir(run / d)) if (run / d).is_dir() else [] for d in ('tasks', 'q/todo', 'q/run', 'stage', 's')},
                   seconds=(run / 'frame_seconds.json').exists())
    return out


if len(sys.argv) > 2 and sys.argv[2] == 'child':
    got = child(sys.argv[3])
    sys.stdout.flush()
    os.write(1, (MARK + json.dumps(got) + '\n').encode())
    os._exit(0)                                     # (no clean-up runs: start() below takes the fixture's folder away)


def start(case):
    p = subprocess.run([sys.executable, '-B', str(Path(__file__).resolve()), str(tree), 'child', case], stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                       text=True, timeout=600)
    rows = [line[len(MARK):] for line in p.stdout.split('\n') if line.startswith(MARK)]
    assert p.returncode == 0 and len(rows) == 1, (case, p.returncode, p.stdout[-1500:], p.stderr[-3000:])
    got = json.loads(rows[0])
    shutil.rmtree(got['root'], ignore_errors=True)
    if got.get('site'):                             # the folder of the local site file (_port_PR2.local_site)
        shutil.rmtree(got['site'], ignore_errors=True)
    return got


def made(got):
    """How the local run of a row was made, for the line of the row."""
    m = got['made']
    assert m['changed'] == [], 'pool/mkrun.py changed a value of the config it was given: %s' % m
    return 'the run made by pool/mkrun.py under the site file of a local machine; its stamp %s written by %s; keys mkrun.py added to its config: %s' \
        % (json.dumps(m['stamp'], sort_keys=True), m['stamp_by'], ', '.join(m['added']) or 'none')


# ---- A. the text
sys.path.insert(0, str(tree))
import c2vtree  # noqa: E402
text = Path(c2vtree.find('sched.py', tree)).read_text()
top = ast.parse(text)
STAMP = ('hold.local_run', 'siteconf.made', 'local_start')       # the ways this part of the tree asks for the stamp of a run


def name_of(call):
    return ast.unparse(call.func)


def outside(node):
    """The calls a statement makes when the module is loaded: not the ones inside a function or a class it defines."""
    for sub in ast.iter_child_nodes(node):
        if isinstance(sub, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef, ast.Lambda)):
            continue
        if isinstance(sub, ast.Call):
            yield sub
        yield from outside(sub)


at_load = [(c.lineno, name_of(c)) for st in top.body if not isinstance(st, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef))
           for c in outside(st) if name_of(c) in STAMP]
assert not at_load, 'sched.py asks for the stamp of its run while it is loaded, before its start: %s' % at_load
calls = [c.lineno for c in ast.walk(top) if isinstance(c, ast.Call) and name_of(c) == 'local_start']
main = next(st for st in top.body if isinstance(st, ast.FunctionDef) and st.name == 'main')
init = [i for i, st in enumerate(main.body) if any(isinstance(c, ast.Call) and ast.unparse(c.func) == 'lib.init' for c in ast.walk(st))]
mine = [i for i, st in enumerate(main.body) if any(isinstance(c, ast.Call) and name_of(c) == 'local_start' for c in ast.walk(st))]
assert len(calls) == 1 and len(init) == 1 and mine == [init[0] + 1], \
    'main() calls local_start() once, as the statement right after the one that holds lib.init: lib.init at %s, local_start at %s (calls at lines %s)' % (init, mine, calls)
call, then = main.body[mine[0]], main.body[mine[0] + 1]
assert isinstance(call, ast.Assign) and len(call.targets) == 1 and isinstance(then, ast.If) and ast.unparse(then.test) == ast.unparse(call.targets[0]) \
    and isinstance(then.body[-1], ast.Return) and ast.unparse(then.body[-1].value) == '78' and not then.orelse, \
    'what local_start() gives is a line that ends the start with 78, and nothing else is done with it'
print('A ok: nothing asks for the stamp while sched.py is loaded; main() asks once, right behind lib.init (line %d), and a line it gets ends the start with 78'
      % calls[0], flush=True)

# ---- B. every run of today
for case in GOOD:
    got = start(case)
    assert got['load'] is None and got['asked_at_load'] == [] and got['written_at_load'] == [], got
    assert got['start'] is None and got['same_dict'] and got['same_values'] and got['written_at_start'] == [] and not got['machine_loaded'], got
    assert got['asked_at_start'] >= 1, 'the count of hold.local_run never moved, though local_start() asks it: the count at the load holds nothing: %s' % got
    assert got['hook_fires'] >= 1, \
        'the count of the keeper\'s looks (a hook on siteconf.%s) did not move when the keeper was made to look (siteconf.made(run, fresh=True)): ' \
        'the keeper of this tree looks at the file by another function, and the counts of this row hold nothing' % got['reader']
    assert got['looks'] <= 1 and got['start_again'] is None and got['looks_again'] == 0, \
        'the start of a run %s looked at its stamp file %d times, and %d times more when it was asked again: %s' % (case, got['looks'], got['looks_again'], got)
print('B ok: a run without a stamp and a run stamped `slurm`, `both`: the load asks nothing, the start changes nothing, loads no node/machine.py, '
      'and looks at the stamp file once at most', flush=True)

# ---- C. a file that is no stamp
for case in BAD:
    got = start(case)
    assert got['load'] is None, 'loading the scheduler ended in an error on a stamp.json that is no stamp (%s): %s' % (case, got['load'])
    assert got['asked_at_load'] == [] and got['written_at_load'] == [], got
    lines = [x for x in got['err'].split('\n') if x.strip()]
    assert got['rc'] == 78, 'the start of a run whose stamp is no stamp (%s) ends with 78: %r, %s' % (case, got['rc'], got['err'][-1500:])
    assert 'Traceback' not in got['err'] and len(lines) == 1, 'ONE line, no traceback (%s): %s' % (case, got['err'][-1500:])
    assert lines[0].startswith('stamp mismatch for %s: ' % got['run']) and str(Path(got['run']) / 'stamp.json') in lines[0], lines[0]
    assert 'Traceback' not in got['std'] and 'stamp mismatch' not in got['std'] and not got['seconds'] and not any(got['left'].values()), got
print('C ok: %d files that are no stamp: the load does not raise; the start is one line and 78, no traceback, and nothing is started' % len(BAD), flush=True)

# ---- D. the checks of the config, on what is in force
got = start('over')
assert got['load'] is None and got['asked_at_load'] == [] and got['written_at_load'] == [] and got['reel_min_loaded'] == 100, got
assert str(got['start']).startswith('ValueError: config: "reel_min" is a number of minutes') and 'got 200' in got['start'], got['start']
assert got['seconds'] and got['seconds']['asked']['reel_min'] == 100 and got['seconds']['in_force']['reel_min'] == 200 and got['reel_min_after'] == 200, got
assert got['local'] is True, got
print('D ok: a `reel_min` that leaves its range once stretched stops the start with the key\'s own sentence, after RUN/frame_seconds.json says both values '
      '(%s)' % made(got), flush=True)

# ---- E. a render that does not fit: the scene waits
got = start('short')
assert got['load'] is None and got['local'] is True, got
m = got['marker']
assert got['rc'] == got['exit'] == 2 and m is not None, \
    'a scene whose render did not fit its GPU does not wait: main() gave %r (a waiting scene gives %r), RUN/blocked.json %s, failed.flag %s\n%s' \
    % (got['rc'], got['exit'], 'is there' if m else 'is not there', got['failed'], got['err'][-800:])
assert not got['failed'] and not got['stopped'], 'a scene that waits for memory has no failed.flag and no stop.flag: %s' % got
assert (m['kind'], m['gpu_mem'], m['task'], m['stage'], m['resume']) == ('MemoryShort', SHORT['mem'], SHORT['task'], got['stage'], SHORT['ways']), m
assert m['reason'] == ' '.join(SHORT['said'].split()) and m['state'] == 'WAITING', m
assert 'FAILED' not in got['std'] + got['err'], (got['std'], got['err'])
print('E ok: a render that does not fit its GPU makes the scene wait: main() gives %d, RUN/blocked.json has the kind, the stage, the numbers, the task and the two ways on; '
      'no failed.flag, no stop.flag (%s)' % (got['rc'], made(got)), flush=True)
print('port_PR2_start ok')
