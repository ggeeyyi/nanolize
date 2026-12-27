# Copyright (c) 2026 NVIDIA CORPORATION & AFFILIATES. All rights reserved.
# SPDX-License-Identifier: Apache-2.0

"""The one machine of the backend `local` (node/machine.py): what it reads, derives, keeps and tells.

No GPU and no Blender are needed here: `nvidia-smi`, the driver's folder and Blender are stand-ins that this test
writes. What a real card does (the benchmark, a card short of memory) is measured in jobs on GPU nodes and is not
claimed here.

1. The site keys (`wanted`): `local.gpus` names 1, 2, 4 or 8 cards by index or UUID; a wrong shape, a card named
   twice, a limit that is no whole number above 0, more render workers than GPUs and an unknown
   `local.frame_seconds` are refused with one message that names the key.
2. The cards (`cards`, `named`): what `nvidia-smi` lists is read, with the device file the driver names; a card
   is found by index or by UUID, in the order written; a card that is not there, or one named by both, is refused
   with what the machine shows. Without `nvidia-smi` the message says so.
3. The limits (`limits`): a limit of the site file is taken as written; one left out is derived from the size of
   the smallest card, the CPU threads and the memory, and the facts say which is which.
4. The facts (`measure`, `write`, `read`, `refresh`, `to_run`): the fields that `check` reads; kept whole; a file
   that is not the facts is an error and never "no facts"; a run gets the pool's facts once and keeps them.
5. The benchmark's plumbing (`benchmark`, with a stand-in Blender): one Blender per card, and each sees its own
   card alone, by UUID, and writes the site's GPU cache (the folder is made); the factor is the slowest card
   against REFERENCE and never below 1; a benchmark that fits is kept and no render is started; another driver,
   other cards, an emptied cache or facts measured under another name of the benchmark measure again, and nothing
   of the old facts is kept; a run made under another name keeps the seconds it was made with; a Blender that ends
   with the words of
   a card out of memory, or that rendered on no card or on two, stops with the reason.
   The folder the benchmark makes for what its Blenders write (under the folder for temporary files) is gone at
   each of these ends: after a measure, and after every stop, also when Blender could not be started.
5b. A card that was not free while it was measured (`load`, `free`, `busy`): the benchmark reads before and
   after what else used each card (how much it worked, the compute programs on it), keeps both readings with the
   result and says free, not free or not known; the facts and the check's lines say a card that was not free,
   with the numbers and without a correction; such a measure is not kept (the next `auto` renders again) but is
   not thrown away where no render may run; facts written before this field are kept as they are.
   The number of "not free" is held as a number: 10 per cent of work is not free, 9 is. A card of which the
   driver gave no whole reading has one line in the check ("NOT KNOWN"), and its measure is kept; facts written
   before the field have no such line.
6. REFERENCE was measured with the benchmark as it stands (`bench_id`). The benchmark's name follows what its three
   functions do. In each of the three: spaces at the end of every line, a line of comment and a blank line after
   every line, comments taken out, a docstring worded anew, other spacing and other line breaks inside a statement
   leave the name; another number, another string, a statement taken out, added, moved into another block or out
   of its block, two statements in the other order and another argument of the function give another one. So does
   another setting; a constant of the module that is no setting of the benchmark does not. The three call no other
   function of the module, and they hold no f-string (the one form of code that Pythons of different versions do
   not read alike).
7. What the worker is given (`kinds`, `worker_env`, `visible`, `device_files`, `stretch`), and a run's render
   times as the machine needs them (`stretched`): the keys SECONDS times the factor, whole numbers rounded up,
   nothing else touched; the same dict at a factor of 1 and with "reference"; an error without a measured speed.
8. Memory and samples (`memory_short`, `gpu_mem`, `reached`, `Said`): the words Cycles and the driver print when a
   card is out of memory (taken from real renders on a card made short) are known, ordinary lines
   are not; the samples a frame reached are the largest count of Blender's status lines; what a process writes
   to its output between start() and stop() is kept and still arrives where it was going.
9. What a session is told (`told`): the two points of kit/AGENTS.md that state the machine as fact are made true
   of the machine, every other line of the text stays byte for byte, and a kit text without those points is an
   error. Inside the first point the sentences that state no fact of this machine (what a Blender process holds,
   how to keep check renders, what nvidia-smi shows) are the kit's own, word for word and figure for figure."""
import inspect
import io
import json
import re
import shutil
import stat
import sys
import tempfile
import tokenize
from pathlib import Path

tree = Path(sys.argv[1]).resolve()
sys.path.insert(0, str(tree))
import c2vtree  # noqa: E402,F401
import machine  # noqa: E402
import siteconf  # noqa: E402

tmp = Path(tempfile.mkdtemp(prefix='port_PR2_machine-'))
REAL = dict(machine.REFERENCE)                  # as the tree has it: part 6
MSG = 'c2v machine:'


def refused(call, *words):
    try:
        call()
    except machine.MachineError as exc:
        said = str(exc)
        assert said.startswith(MSG), said
        for w in words:
            assert w in said, 'the message does not say %r: %s' % (w, said)
        return said
    raise AssertionError('not refused (wanted a message with %s)' % (words,))


def program(name, text):
    p = tmp / name
    p.write_text('#!%s\n%s' % (sys.executable, text))
    p.chmod(p.stat().st_mode | stat.S_IXUSR)
    return p


# ---------------------------------------------------------------- 1. the site keys
ok = {'local.gpus': [0]}
w = machine.wanted(ok)
assert w == dict(gpus=[0], sessions=None, seats_per_gpu=None, renders=None, frame_seconds='stretched'), w
for n in machine.COUNTS:
    assert len(machine.wanted({'local.gpus': list(range(n))})['gpus']) == n
assert machine.wanted({'local.gpus': ['GPU-a', 1]})['gpus'] == ['GPU-a', 1]
for bad in (None, 0, '0', [], [0, 1, 2], list(range(16)), [True], [-1], ['0'], [0.0], [0, 0], ['GPU-a', 'GPU-a']):
    refused(lambda: machine.wanted({'local.gpus': bad}), '`local.gpus`')
for key in ('sessions', 'seats_per_gpu', 'renders'):
    for bad in (0, -1, 1.5, '2', True):
        refused(lambda: machine.wanted(dict(ok, **{'local.' + key: bad})), '`local.%s`' % key)
    assert machine.wanted(dict(ok, **{'local.' + key: 1}))[key] == 1
refused(lambda: machine.wanted({'local.gpus': [0, 1], 'local.renders': 3}), '`local.renders`', 'GPU to itself')
assert machine.wanted({'local.gpus': [0, 1], 'local.renders': 2})['renders'] == 2
refused(lambda: machine.wanted(dict(ok, **{'local.frame_seconds': 'fast'})), '`local.frame_seconds`', '"stretched"', '"reference"')
assert machine.wanted(dict(ok, **{'local.frame_seconds': 'reference'}))['frame_seconds'] == 'reference'
assert set(machine.KEYS) == {'local.gpus', 'local.sessions', 'local.seats_per_gpu', 'local.renders', 'local.frame_seconds'}
print('1. the keys of the group `local` are read as written and a wrong shape is refused by name')

# ---------------------------------------------------------------- 2. the cards
UU = ['GPU-%08d-aaaa-bbbb-cccc-%012d' % (i, i) for i in range(4)]
SIZE = [24564, 24564, 12288, 81559]
smi = program('smi.py', 'import sys\nfor i, (u, m) in enumerate(zip(%r, %r)):\n    print("%%d, %%s, Card %%d, %%d, %%s, 550.120" %% (i, u, i, m, "[N/A]" if i == 2 else 300 + i))\n'
              % (UU, SIZE))
proc = tmp / 'drivers' / 'card' / 'gpus'            # the driver's folder of this test: node/machine.py finds it by listing tmp/drivers (driver_files)
for i, u in enumerate(UU[:3]):                      # the driver says the device file of three of the four; numbered otherwise than nvidia-smi
    (proc / ('0000:%02x:00.0' % i)).mkdir(parents=True)
    (proc / ('0000:%02x:00.0' % i) / 'information').write_text('Model: \t\t Card\nGPU UUID: \t %s\nDevice Minor: \t %d\n' % (u, 7 - i))
machine.DRIVERS, machine.DEVICES = str(tmp / 'drivers'), str(tmp / 'devices')
found = machine.cards(smi=[str(smi)])
assert [c['index'] for c in found] == [0, 1, 2, 3] and [c['uuid'] for c in found] == UU, found
assert [c['total_mb'] for c in found] == SIZE and [c['used_mb'] for c in found] == [300, 301, 0, 303], found
assert [c['minor'] for c in found] == [7, 6, 5, None] and {c['driver'] for c in found} == {'550.120'} and found[1]['name'] == 'Card 1', found
refused(lambda: machine.cards(smi=[str(tmp / 'no-such-program')]), '`nvidia-smi` did not answer', 'NVIDIA GPU')
refused(lambda: machine.cards(smi=[str(program('smi_fail.py', 'import sys\nprint("NVIDIA-SMI has failed")\nsys.exit(9)\n'))]), 'NVIDIA-SMI has failed')
refused(lambda: machine.cards(smi=[str(program('smi_odd.py', 'print("0, GPU-x")\n'))]), 'gave a line')
got = machine.named([2, UU[0]], found)
assert [c['index'] for c in got] == [2, 0], got
said = refused(lambda: machine.named([4], found), 'no such GPU', UU[3])
refused(lambda: machine.named(['GPU-nope'], found), "'GPU-nope'", 'no such GPU')
refused(lambda: machine.named([1, UU[1]], found), 'twice')
refused(lambda: machine.named([0], []), 'it shows: none')
print('2. the cards are read from the driver, found by index or UUID, and a card that is not there is refused')

# ---------------------------------------------------------------- 3. the limits
none = dict(sessions=None, seats_per_gpu=None, renders=None)


def lim(sizes, threads=32, ram=65536, **want):
    return machine.limits(dict(none, **want), [dict(total_mb=m) for m in sizes], threads, ram)


assert [lim([m])['seats_per_gpu'] for m in (81559, 49140, 24564, 16376, 12288, 8192, 6144, 4096)] == [6, 6, 4, 2, 2, 1, 1, 1]
assert lim([81559, 12288])['seats_per_gpu'] == 2, 'the smallest named card decides'
assert lim([24564])['sessions'] == 16 and lim([24564], threads=8)['sessions'] == 4 and lim([24564], ram=16384)['sessions'] == 4
assert lim([24564], threads=1, ram=1024)['sessions'] == 1 and lim([24564], threads=None, ram=None)['sessions'] > 1000
assert [lim([24564] * n)['renders'] for n in machine.COUNTS] == [1, 2, 4, 8]
one = lim([24564], sessions=3, seats_per_gpu=5)
assert (one['sessions'], one['seats_per_gpu'], one['renders']) == (3, 5, 1), one
assert one['source'] == dict(sessions='site', seats_per_gpu='site', renders='derived'), one
assert lim([24564])['source'] == dict(sessions='derived', seats_per_gpu='derived', renders='derived')
print('3. a limit of the site file is taken as written, one left out is derived, and the facts say which')

# ---------------------------------------------------------------- 4. the facts
blender_dir = tmp / 'blender'
blender_dir.mkdir()
flat = {'local.gpus': [1, UU[0]], 'blender.dir': str(blender_dir), 'blender.gpu_cache': str(tmp / 'gpu-cache'), 'local.sessions': 3}
facts = machine.measure(flat, bench=False, found=found)
FIELDS = {'version', 'at', 'host', 'gpus', 'all_gpus', 'driver', 'cpu_threads', 'ram_mb', 'blender', 'gpu_cache', 'frame_seconds', 'limits',
          'memory', 'bench', 'factor', 'reference'}
assert set(facts) == FIELDS, sorted(set(facts) ^ FIELDS)
assert [set(g) for g in facts['gpus']] == [{'index', 'uuid', 'name', 'total_mb', 'used_mb', 'minor', 'bench'}] * 2, facts['gpus']
assert [g['index'] for g in facts['gpus']] == [1, 0] and facts['all_gpus'] == 4 and facts['driver'] == '550.120'
assert facts['version'] == machine.VERSION and facts['blender'] is None and facts['gpu_cache'] is False
assert facts['bench'] is None and facts['factor'] is None and facts['frame_seconds'] == 'stretched'
assert facts['limits']['sessions'] == 3 and facts['limits']['seats_per_gpu'] == 4 and facts['limits']['renders'] == 2
assert facts['cpu_threads'] >= 1 and facts['reference'] == machine.REFERENCE
assert facts['memory'] == dict(process_mb=machine.PROCESS_MB, headroom_mb=machine.HEADROOM_MB)
(tmp / 'gpu-cache' / 'ComputeCache').mkdir(parents=True)
assert machine.measure(flat, bench=False, found=found)['gpu_cache'] is True
(tmp / 'gpu-cache' / 'ComputeCache').rmdir()
(tmp / 'gpu-cache').rmdir()
pool, run = tmp / 'pool', tmp / 'run'
pool.mkdir()
run.mkdir()
assert machine.read(pool) is None
refused(lambda: machine.to_run(pool, run), 'was not measured yet')
assert machine.write(pool, facts) == pool / machine.FILE and machine.read(pool) == facts
assert [p.name for p in pool.iterdir()] == [machine.FILE], 'nothing is left beside the file'
assert machine.to_run(pool, run) == facts and machine.read(run) == facts
machine.write(pool, dict(facts, host='another'))
assert machine.to_run(pool, run)['host'] == 'another' and machine.read(run) == facts, 'a run keeps the facts it was made with'
for bad in ('{', '[]', '{}', json.dumps(dict(facts, version=machine.VERSION + 1)), json.dumps(dict(facts, gpus=[]))):
    (pool / machine.FILE).write_text(bad)
    refused(lambda: machine.read(pool), machine.FILE)
again = machine.refresh(pool, flat, bench=False, found=found)       # a file that cannot be read is measured over
assert machine.read(pool) == again and again['limits'] == facts['limits']
lines = machine.lines(facts)
assert all(l.startswith('machine: ') for l in lines) and any('2 of the 4 GPUs' in l for l in lines), lines
assert any('WARNING' in l and 'not measured' in l for l in lines), lines
small = machine.measure({'local.gpus': [2], 'local.seats_per_gpu': 4, 'blender.dir': str(blender_dir)}, bench=False,
                        found=[dict(found[2], total_mb=4096, used_mb=2000)])
warns = [t for level, t in machine.verdicts(small) if level == 'warn']
assert any('may not fit' in t and machine.WORD in t for t in warns) and any('in use by other programs' in t for t in warns), warns
assert any('`local.seats_per_gpu` is 4' in t for t in warns), warns
assert any('device file' in t for t in [t for level, t in machine.verdicts(machine.measure({'local.gpus': [3]}, bench=False, found=found))
                                        if level == 'warn'])
print('4. the facts have the fields the check reads, are kept whole, and a run keeps the ones it was made with')

# ---------------------------------------------------------------- 5. the benchmark's plumbing
CALLS = tmp / 'calls.txt'
FAKE = '''import json, os, re, sys
if '--version' in sys.argv:
    print('Blender 4.5.17 LTS'); print('\\tbuild date: never'); sys.exit(0)
code = sys.argv[sys.argv.index('--python-expr') + 1]
assert sys.argv.index('--python-exit-code') < sys.argv.index('--python-expr') and '-b' in sys.argv and '--factory-startup' in sys.argv
out = re.search(r"in_blender\\('([^']+)'\\)", code).group(1)
seen = os.environ.get('CUDA_VISIBLE_DEVICES', '')
with open(%r, 'a') as f:
    f.write(seen + ' ' + os.environ.get('CUDA_CACHE_PATH', '-') + '\\n')
open(os.path.join(os.environ['CUDA_CACHE_PATH'], 'kernel-' + seen), 'w').close()      # as a render does: the cache is filled
plan = json.load(open(%r))
if plan.get('fail'):
    print(plan['fail']); sys.exit(1)
speed = plan['speed'][seen]
json.dump(dict(per_sample_s=speed, fixed_s=0.5, first_s=3.0, rounds=[[1.0, 2.0]], devices=plan.get('devices', ['Card']), blender='4.5.17 LTS',
               took_s=9.0, at=plan['at']), open(out, 'w'))
'''
PLAN = tmp / 'plan.json'
blender = program('blender/blender', FAKE % (str(CALLS), str(PLAN)))
ref = machine.REFERENCE['per_sample_s']
MADE, LEFT = [], []             # every folder made for temporary files from here on (Python's audit event), and what stayed of them
sys.addaudithook(lambda event, args: MADE.append(str(args[0])) if event == 'tempfile.mkdtemp' else None)


def left(end, benchmarks=1):
    """After an end of the benchmark. Each benchmark made one folder for what its Blenders write: one that is still
    there is noted with what it holds, and taken away. benchmarks: how many this row ran (None: one at least)."""
    made = [Path(p) for p in MADE]
    del MADE[:]
    assert len(made) == benchmarks if benchmarks else made, \
        'the row "%s" was to run %s benchmark(s), and %d folders were made for temporary files: %s' % (end, benchmarks or 'one or more', len(made), made)
    for p in made:
        if p.exists():
            LEFT.append('%s: %s stays, with %s' % (end, p, ', '.join(sorted(q.name for q in p.iterdir())) or 'nothing in it'))
            shutil.rmtree(p)


def plan(**kw):
    PLAN.write_text(json.dumps(kw))


def calls():
    out = CALLS.read_text().split('\n')[:-1] if CALLS.exists() else []
    CALLS.unlink(missing_ok=True)
    return out


# What else is on the cards: two stand-ins for the two `nvidia-smi` questions of load(). Each answers from LOAD, the
# first time it is asked with its rows `before`, from then on with `after` (the benchmark asks each twice).
LOAD = tmp / 'load.json'
ASK = 'import json, os\nd = json.load(open(%r))\nn = %r\nseen = os.path.exists(n)\nopen(n, "a").close()\n' \
      'for row in d[%r][1 if seen and len(d[%r]) > 1 else 0]:\n    print(", ".join(str(x) for x in row))\n'
machine.SMI_LOAD = [str(program('smi_load.py', ASK % (str(LOAD), str(tmp / 'load.asked'), 'load', 'load')))]
machine.SMI_APPS = [str(program('smi_apps.py', ASK % (str(LOAD), str(tmp / 'apps.asked'), 'apps', 'apps')))]
machine.PAUSE = 0.0


def others(load=None, apps=None):
    """What the two stand-ins say from now on: load [before, after] of rows (uuid, per cent, MiB), apps the same of
    rows (uuid, pid, MiB). Left out: every card idle and nobody on it."""
    idle = [[u, 0, 300] for u in UU]
    LOAD.write_text(json.dumps(dict(load=load or [idle], apps=apps or [[]])))
    for name in ('load.asked', 'apps.asked'):
        (tmp / name).unlink(missing_ok=True)


others()
machine.REFERENCE = dict(machine.REFERENCE, bench=machine.bench_id())      # part 6 holds the real one to this
plan(speed={UU[1]: ref * 2.0, UU[0]: ref * 3.5}, at=100.0)
got = machine.benchmark(machine.named([1, UU[0]], found), blender, str(tmp / 'gpu-cache'))
assert set(got) == {UU[0], UU[1]} and got[UU[0]]['per_sample_s'] == ref * 3.5, got
seen = calls()
assert sorted(l.split()[0] for l in seen) == sorted([UU[0], UU[1]]), 'each Blender sees its own card alone, by UUID: %s' % seen
assert {l.split()[1] for l in seen} == {str(tmp / 'gpu-cache' / 'ComputeCache')}, seen
assert sorted(p.name for p in (tmp / 'gpu-cache' / 'ComputeCache').iterdir()) == sorted('kernel-' + u for u in UU[:2]), 'the benchmark makes and fills the shared GPU cache'
m1 = machine.measure(flat, bench='auto', found=found)
assert len(calls()) == 2, 'one Blender per card'
assert m1['blender'] == '4.5.17 LTS' and m1['factor'] == 3.5 and m1['bench']['per_sample_s'] == ref * 3.5, m1
assert m1['gpu_cache'] is True and m1['bench']['first_s'] == 3.0 and m1['gpus'][0]['bench']['first_s'] == 3.0
assert m1['bench']['id'] == machine.bench_id() and (m1['bench']['low'], m1['bench']['high']) == (machine.BENCH['low'], machine.BENCH['high'])
assert [g['bench']['per_sample_s'] for g in m1['gpus']] == [ref * 2.0, ref * 3.5]
plan(speed={UU[1]: ref * 9, UU[0]: ref * 9}, at=200.0)
m2 = machine.measure(flat, before=m1, bench='auto', found=found)
assert calls() == [] and m2['factor'] == 3.5 and m2['bench'] == m1['bench'], 'a benchmark that fits is kept: no render is started'
m3 = machine.measure(flat, before=m1, bench=False, found=found)
assert m3['factor'] == 3.5 and calls() == []
m4 = machine.measure(flat, before=m1, bench=True, found=found)
assert m4['factor'] == 9.0 and len(calls()) == 2, 'asked for, it runs again'
m5 = machine.measure(flat, before=m1, bench='auto', found=[dict(c, driver='560.1') for c in found])
assert m5['factor'] == 9.0 and len(calls()) == 2, 'another driver: measured again'
plan(speed={UU[1]: ref * 1.5, UU[2]: ref * 1.25}, at=300.0)
m6 = machine.measure(dict(flat, **{'local.gpus': [1, 2]}), before=m1, bench='auto', found=found)
assert m6['factor'] == 1.5 and len(calls()) == 2, 'other cards: measured again'
for f in (tmp / 'gpu-cache' / 'ComputeCache').iterdir():
    f.unlink()
plan(speed={UU[1]: ref * 4, UU[0]: ref * 4}, at=350.0)
m7 = machine.measure(flat, before=m1, bench='auto', found=found)
assert m7['factor'] == 4.0 and len(calls()) == 2 and len(list((tmp / 'gpu-cache' / 'ComputeCache').iterdir())) == 2, 'an emptied cache: filled and measured again'
plan(speed={UU[1]: ref * 0.5, UU[0]: ref * 0.25}, at=400.0)
fast = machine.measure(flat, bench=True, found=found)
assert fast['factor'] == 1.0 and fast['bench']['per_sample_s'] == ref * 0.5, 'a quicker card gets no shorter seconds: never below 1'
for speed, factor in ((1.0, 1.0), (1 + machine.SAME - 0.005, 1.0), (1 + machine.SAME + 0.005, round(1 + machine.SAME + 0.005, 3))):
    plan(speed={UU[1]: ref, UU[0]: ref * speed}, at=410.0)
    assert machine.measure(flat, bench=True, found=found)['factor'] == factor, 'a card within SAME of the reference is as fast as it'
assert machine.stretch(fast) == 1.0 and machine.stretch(m1) == 3.5 and machine.stretch(facts) is None
assert machine.stretch(dict(m1, frame_seconds='reference')) == 1.0 and machine.stretch(dict(facts, frame_seconds='reference')) == 1.0
calls()
left('the measures that ended well', None)
plan(fail='Error: Out of memory in CUDA queue enqueue (integrator_shade_surface)')
refused(lambda: machine.measure(flat, bench=True, found=found), 'did not render on GPU', 'ran out of memory', 'exit code 1')
left('a Blender that ended with the words of a card out of memory')
plan(fail='Error: something else')
assert 'out of memory' not in refused(lambda: machine.measure(flat, bench=True, found=found), 'did not render on GPU', 'something else')
left('a Blender that ended with another error')
for devices in ([], ['Card', 'Card']):
    plan(speed={UU[1]: ref, UU[0]: ref}, at=500.0, devices=devices)
    refused(lambda: machine.measure(flat, bench=True, found=found), 'did not render on GPU')
    left('a Blender that rendered on %s' % ('two cards' if devices else 'no card'))
refused(lambda: machine.measure(dict(flat, **{'blender.dir': str(tmp / 'none')}), bench=True, found=found), 'could not start Blender')
left('a Blender that could not be started')
assert not LEFT, 'THE BENCHMARK LEFT THE FOLDER OF ITS BLENDERS BEHIND (at %d of 6 ends):\n  %s' % (len(LEFT), '\n  '.join(LEFT))
calls()
plan(speed={UU[1]: ref * 2, UU[0]: ref * 2}, at=600.0)
machine.REFERENCE = dict(machine.REFERENCE, bench='another one')
other = machine.measure(flat, bench=True, found=found)
assert other['factor'] is None and other['bench']['per_sample_s'] == ref * 2, 'a benchmark that is not the reference\'s is not compared with it'
assert any('not the one the reference was measured with' in t for level, t in machine.verdicts(other) if level == 'warn')
machine.REFERENCE = dict(machine.REFERENCE, bench=machine.bench_id())
said = [t for level, t in machine.verdicts(m1)]
assert any('3.50 times as long' in t and '"stretched"' in t for t in said), said
said = [t for level, t in machine.verdicts(dict(m1, frame_seconds='reference')) if level == 'warn']
assert any('1/3.50 of the samples' in t and '"reference"' in t for t in said), said
# facts measured under another name of the benchmark (a tree of before): measured again, nothing of the old measure is kept
calls()
plan(speed={UU[1]: ref * 2, UU[0]: ref * 2}, at=700.0)
assert machine.measure(flat, before=m1, bench='auto', found=found)['bench'] == m1['bench'] and calls() == [], 'm1 is kept here: the rows below differ from it by the name alone'
before = dict(m1, bench=dict(m1['bench'], id='a name of before'), reference=dict(m1['reference'], bench='a name of before'))
again = machine.measure(flat, before=before, bench='auto', found=found)
assert len(calls()) == 2 and again['bench']['id'] == machine.bench_id() and again['bench']['at'] == 700.0, 'facts of another name of the benchmark: one Blender per card renders again'
assert again['factor'] == 2.0 and again['bench']['per_sample_s'] == ref * 2 and [g['bench']['per_sample_s'] for g in again['gpus']] == [ref * 2, ref * 2] \
    and again['reference'] == machine.REFERENCE, 'the facts are those of the new measure, against the reference of this tree: nothing of the old ones is kept'
unknown = machine.measure(flat, before=before, bench=False, found=found)
assert calls() == [] and unknown['bench'] is None and unknown['factor'] is None, 'where no render may run, facts of another name give no factor: never the old one'
(tmp / 'pool-before').mkdir()
machine.write(tmp / 'pool-before', before)
assert machine.refresh(tmp / 'pool-before', flat, found=found)['bench']['id'] == machine.bench_id() and len(calls()) == 2 \
    and machine.read(tmp / 'pool-before')['bench']['id'] == machine.bench_id(), 'a pool whose file has another name is measured again at its next refresh, and the file is written anew'
# a run made under another name keeps the machine it was made on: its seconds are those it was made with
(tmp / 'run-before').mkdir()
machine.write(tmp / 'run-before', before)
kept = machine.read(tmp / 'run-before')
assert kept == json.loads(json.dumps(before)) and machine.stretch(kept) == 3.5 and machine.stretched({'budget': 10, 'view_s': {'a': 2}}, kept) == {'budget': 35, 'view_s': {'a': 7}}, \
    'a run made under another name of the benchmark is read as before and keeps its factor'
print('5. one Blender per card sees that card alone; the factor is the slowest card against the reference, never below 1; '
      'a benchmark that fits is kept; a failed one stops with its reason; facts of another name of the benchmark are measured '
      'again and nothing of them is kept; a run made under another name keeps its seconds')

# ---------------------------------------------------------------- 5b. a card that was not free while it was measured
others(load=[[[UU[0], 0, 300], [UU[1], '[N/A]', '[N/A]'], [UU[2], 97, 3412]]], apps=[[[UU[2], 4711, 3100], [UU[2], 4712, 12], [UU[0], 9, 5]]])
assert machine.load() == {UU[0]: dict(percent=0, used_mb=300, programs=1), UU[1]: dict(percent=None, used_mb=None, programs=0),
                          UU[2]: dict(percent=97, used_mb=3412, programs=2)}, machine.load()
assert machine.load(smi=[str(tmp / 'no-such-program')]) == {}, 'no answer is no reading, and nothing stops'
assert machine.load(apps=[str(tmp / 'no-such-program')])[UU[2]] == dict(percent=97, used_mb=3412, programs=None)
idle, work, held = dict(percent=0, used_mb=300, programs=0), dict(percent=machine.BUSY, used_mb=300, programs=0), dict(percent=0, used_mb=900, programs=1)
assert machine.free(dict(before=idle, after=idle)) is True and machine.free(dict(before=dict(idle, percent=machine.BUSY - 1), after=idle)) is True
assert machine.free(dict(before=work, after=idle)) is False and machine.free(dict(before=idle, after=work)) is False
assert machine.free(dict(before=idle, after=held)) is False and machine.free(dict(before=held, after=None)) is False
assert machine.free(dict(before=idle, after=None)) is None and machine.free(dict(before=None, after=None)) is None and machine.free(None) is None
assert machine.free(dict(before=idle, after=dict(idle, percent=None))) is None and machine.free(dict(before=idle, after=dict(idle, programs=None))) is None
assert machine.free(dict(before=dict(idle, percent=None), after=work)) is False, 'a card seen at work was not free, whatever else is not known'
# the threshold as a number, not as the name the program gives it (a program whose number moves must fail here): a card
# that worked 10 per cent of the time was not free, one that worked 9 per cent was
assert machine.free(dict(before=dict(idle, percent=10), after=idle)) is False and machine.free(dict(before=idle, after=dict(idle, percent=10))) is False
assert machine.free(dict(before=dict(idle, percent=9), after=dict(idle, percent=9))) is True
assert m1['bench']['free'] is True and all(g['bench']['free'] is True and g['bench']['others'] == dict(before=idle, after=idle) for g in m1['gpus']), m1['gpus']
assert machine.busy(m1) == [] and machine.busy(None) == [] and machine.busy(facts) == [] and not any('NOT FREE' in l for l in machine.lines(m1))
(tmp / 'gpu-cache' / 'ComputeCache' / 'kernel-kept').write_text('x')
calls()
# another render is on card 0 before the benchmark and still after it; card 1 is alone
others(load=[[[UU[0], 98, 3700], [UU[1], 0, 300]], [[UU[0], 96, 3650], [UU[1], 1, 300]]], apps=[[[UU[0], 4711, 3400]]])
plan(speed={UU[1]: ref * 2.0, UU[0]: ref * 2.29}, at=700.0)
b1 = machine.measure(flat, bench=True, found=found)
assert len(calls()) == 2 and b1['factor'] == 2.29 and b1['bench']['free'] is False, b1['bench']
by = {g['uuid']: g['bench'] for g in b1['gpus']}
assert by[UU[1]]['free'] is True and by[UU[0]]['free'] is False, by
assert by[UU[0]]['others'] == dict(before=dict(percent=98, used_mb=3700, programs=1), after=dict(percent=96, used_mb=3650, programs=1)), by[UU[0]]
said = machine.busy(b1)
assert len(said) == 1 and said[0].startswith('GPU 0 was NOT FREE while it was measured') and 'worked 98 % of the time' in said[0] \
    and '1 compute program held memory on it (3,700 MiB in use)' in said[0] and 'after the benchmark the card worked 96 %' in said[0] \
    and 'nothing is corrected' in said[0] and 'is not kept' in said[0], said
assert [t for level, t in machine.verdicts(b1) if level == 'warn' and 'NOT FREE' in t] == said
assert any(l == 'machine: WARNING: ' + said[0] for l in machine.lines(b1))
assert any('2.29 times as long' in t for level, t in machine.verdicts(b1)), 'the factor is said as it was measured: no correction'
# such a measure is not kept: with the card free again the next `auto` renders, and that one is kept
others()
plan(speed={UU[1]: ref * 2.0, UU[0]: ref * 1.0}, at=710.0)
b2 = machine.measure(flat, before=b1, bench='auto', found=found)
assert len(calls()) == 2 and b2['factor'] == 2.0 and b2['bench']['free'] is True and machine.busy(b2) == [], b2['bench']
b3 = machine.measure(flat, before=b2, bench='auto', found=found)
assert calls() == [] and b3['bench'] == b2['bench'], 'a measure of free cards is kept'
b4 = machine.measure(flat, before=b1, bench=False, found=found)
assert calls() == [] and b4['factor'] == 2.29 and b4['bench']['free'] is False and machine.busy(b4) == said, \
    'where no render may run the measure that is there stays, with what it says of itself'
# only a program on the card after the benchmark (it came while the card was measured)
others(load=[[[UU[0], 0, 300], [UU[1], 0, 300]], [[UU[0], 0, 300], [UU[1], 3, 2100]]], apps=[[], [[UU[1], 5000, 1800]]])
plan(speed={UU[1]: ref * 2.0, UU[0]: ref * 2.0}, at=720.0)
b5 = machine.measure(flat, bench=True, found=found)
assert [g['bench']['free'] for g in b5['gpus']] == [False, True] and b5['bench']['free'] is False and len(machine.busy(b5)) == 1, b5['gpus']
assert 'GPU 1 was NOT FREE' in machine.busy(b5)[0] and 'before the benchmark the card worked 0 % of the time, 0 compute programs' in machine.busy(b5)[0]
# the same number through a measure: card 0 at 10 per cent after the benchmark, card 1 at 9 per cent
others(load=[[[UU[0], 0, 300], [UU[1], 9, 300]], [[UU[0], 10, 300], [UU[1], 9, 300]]])
plan(speed={UU[1]: ref * 2.0, UU[0]: ref * 2.0}, at=725.0)
b5n = machine.measure(flat, bench=True, found=found)
assert [g['bench']['free'] for g in b5n['gpus']] == [True, False], [g['bench'] for g in b5n['gpus']]
assert len(machine.busy(b5n)) == 1 and 'GPU 0 was NOT FREE' in machine.busy(b5n)[0] and 'after the benchmark the card worked 10 % of the time' in machine.busy(b5n)[0]
# the driver gives no reading: not known. The check has ONE line for each such card (a note: `warn` here), no "NOT FREE";
# the measure is kept, like a measure of before this field, and of that one nothing is said
others(load=[[]])
plan(speed={UU[1]: ref * 2.0, UU[0]: ref * 2.0}, at=730.0)
b6 = machine.measure(flat, bench=True, found=found)
assert b6['bench']['free'] is None and all(g['bench']['others'] == dict(before=None, after=None) for g in b6['gpus']) and machine.busy(b6) == []
KNOWN = 'whether it was free while it was measured is NOT KNOWN'
said = [t for level, t in machine.verdicts(b6) if level == 'warn' and KNOWN in t]
assert len(said) == 2 and said[0].startswith('GPU 1: ' + KNOWN) and said[1].startswith('GPU 0: ' + KNOWN), machine.verdicts(b6)
assert all('nothing is corrected' in t and 'kept as it was measured' in t and '`nvidia-smi`' in t and '%.4f s' % (ref * 2.0) in t for t in said), said
assert sum(KNOWN in l and l.startswith('machine: WARNING: ') for l in machine.lines(b6)) == 2 and not any('NOT FREE' in l for l in machine.lines(b6))
assert not any(KNOWN in t for f in (m1, b1, b2, b5, b5n) for level, t in machine.verdicts(f)), 'a card whose two readings are whole has no such line'
calls()
b6k = machine.measure(flat, before=b6, bench='auto', found=found)
assert calls() == [] and b6k['bench'] == b6['bench'] and sum(KNOWN in t for level, t in machine.verdicts(b6k)) == 2, 'kept, and said again'
# one card with half a reading (the driver does not say how much card 1 worked after the benchmark), the other whole
others(load=[[[UU[0], 0, 300], [UU[1], 0, 300]], [[UU[0], 0, 300], [UU[1], '[N/A]', 300]]])
plan(speed={UU[1]: ref * 2.0, UU[0]: ref * 2.0}, at=735.0)
b6h = machine.measure(flat, bench=True, found=found)
assert [g['bench']['free'] for g in b6h['gpus']] == [None, True] and b6h['bench']['free'] is None, [g['bench'] for g in b6h['gpus']]
assert [t[:7] for level, t in machine.verdicts(b6h) if KNOWN in t] == ['GPU 1: '], machine.verdicts(b6h)
old = json.loads(json.dumps(b6))
for g in old['gpus']:
    del g['bench']['others'], g['bench']['free']
del old['bench']['free']
calls()
b7 = machine.measure(flat, before=old, bench='auto', found=found)
assert calls() == [] and b7['factor'] == 2.0 and b7['bench']['free'] is None and machine.busy(b7) == [], 'facts of before this field are kept'
assert not any(KNOWN in t for level, t in machine.verdicts(b7)) and not any(KNOWN in t for level, t in machine.verdicts(old)), \
    'facts written before the field existed say nothing of it'
others()
print('5b. a card another program used while it was measured is said with its two readings, in the facts and in the lines; '
      'nothing is corrected; such a measure is not kept; 10 per cent of work is not free and 9 is; a card the driver gave no '
      'whole reading of has one line that says so, and its measure is kept')

# ---------------------------------------------------------------- 6. the reference and the benchmark belong together
assert re.fullmatch(r'[0-9a-f]{12}', machine.bench_id()) and machine.bench_id() == machine.bench_id()
NAME, THREE = machine.bench_id(), ('_scene', '_timed', 'in_blender')


def put(old, new, count=1):
    """A change of a function's text: `old`, which must stand there `count` times, reads `new`."""
    def change(text):
        assert text.count(old) == count, 'the text %r stands %d times in the function, not %d: the row would not show what it says' % (old, text.count(old), count)
        return text.replace(old, new)
    return change


def name_when(fn, change):
    """The benchmark's name when machine.<fn> has the text change(its text). The changed text is a file of its own;
    the function made from it stands in the module for this one question."""
    was = getattr(machine, fn)
    text = change(inspect.getsource(was))
    assert text != inspect.getsource(was), 'the change of %s changed nothing: the row would show nothing' % fn
    file = tmp / ('changed_%d.py' % len(list(tmp.glob('changed_*.py'))))
    file.write_text(text)
    space = dict(vars(machine))
    exec(compile(text, str(file), 'exec'), space)
    setattr(machine, fn, space[fn])
    try:
        return machine.bench_id()
    finally:
        setattr(machine, fn, was)


after_every_line = lambda text: ''.join(l + '   \n# a line of comment\n\n' for l in text.split('\n')[:-1])
STAYS = [(fn, after_every_line, 'spaces at the end of every line of %s, a line of comment and a blank line after it' % fn) for fn in THREE] + [
    ('_scene', lambda text: re.sub(r'(?m)^ *#.*\n', '', text), 'every line of comment of _scene taken out'),
    ('in_blender', lambda text: re.sub(r'(import cuda_setup) +#.*\n', r'\1\n', text), 'the comment behind a statement of in_blender taken out'),
    ('_scene', put('"""The benchmark scene', '"""Other words. The benchmark scene'), 'other words in the docstring of _scene'),
    ('_timed', put('"""Seconds one render', '"""Other words. Seconds one render'), 'other words in the docstring of _timed'),
    ('in_blender', put('"""The benchmark itself', '"""Other words. The benchmark itself'), 'other words in the docstring of in_blender'),
    ('_scene', put('rnd = random.Random(7)', 'rnd  =  random.Random( 7 )'), 'other spacing inside a statement'),
    ('_scene', put("**{'Base Color': (.8, .8, .8, 1), 'Roughness': .9})]", "**{'Base Color': (.8, .8, .8, 1),\n                         'Roughness': .9})]"),
     'a statement broken into lines at another place')]
MOVES = [('_scene', put('random.Random(7)', 'random.Random(8)'), 'another number in _scene'),
         ('_scene', put("r.engine = 'CYCLES'", "r.engine = 'OTHER'"), 'another string in a statement of _scene'),
         ('_scene', put('    r.use_persistent_data, r.use_motion_blur = False, False\n', ''), 'a statement of _scene taken out'),
         ('_scene', put('    rnd = random.Random(7)\n', '    rnd = random.Random(7)\n    rnd.random()\n'), 'a statement added to _scene'),
         ('_scene', put('    sc = bpy.context.scene\n    rnd = random.Random(7)\n', '    rnd = random.Random(7)\n    sc = bpy.context.scene\n'), 'two statements of _scene in the other order'),
         ('_scene', put('    sc = bpy.context.scene\n', '            sc = bpy.context.scene\n'), 'a statement of _scene moved into the block before it'),
         ('_scene', put('            sc.collection.objects.link(o)\n', '        sc.collection.objects.link(o)\n'), 'a statement of _scene moved out of its block'),
         ('_scene', put('def mat(name, **kw):', "def mat(name='x', **kw):"), 'another argument of the function inside _scene'),
         ('_scene', put("    world.use_nodes = True\n", "    world.use_nodes = True\n    'a string that is a statement, and no docstring'\n"), 'a string as a statement of its own inside _scene'),
         ('_timed', put('sc.cycles.samples = samples\n', 'sc.cycles.samples = samples + 1\n'), 'another number in _timed'),
         ('_timed', put("'FINISHED'", "'CANCELLED'"), 'another string in a statement of _timed'),
         ('_timed', put('    sc.cycles.samples = samples\n', ''), 'a statement of _timed taken out'),
         ('_timed', put('    sc.cycles.samples = samples\n    t = time.time()\n', '    t = time.time()\n    sc.cycles.samples = samples\n'), 'two statements of _timed in the other order'),
         ('_timed', put('def _timed(bpy, sc, samples):', 'def _timed(bpy, sc, samples=1):'), 'another argument of _timed'),
         ('in_blender', put('if sum(rounds[-1]) > 90:', 'if sum(rounds[-1]) > 91:'), 'another number in in_blender'),
         ('in_blender', put("c2vtree.ROOT / 'kit'", "c2vtree.ROOT / 'other'"), 'another string in a statement of in_blender'),
         ('in_blender', put('    began = time.time()\n', ''), 'a statement of in_blender taken out'),
         ('in_blender', put('    began = time.time()\n    sc = _scene(bpy)\n', '    sc = _scene(bpy)\n    began = time.time()\n'), 'two statements of in_blender in the other order'),
         ('in_blender', put('def in_blender(out):', 'def in_blender(out=None):'), 'another argument of in_blender')]
for fn, change, what in STAYS:
    got = name_when(fn, change)
    assert got == NAME, '%s gives the benchmark another name (%s, not %s): nothing that runs has changed' % (what, got, NAME)
moved = [name_when(fn, change) for fn, change, what in MOVES]
for got, (fn, change, what) in zip(moved, MOVES):
    assert got != NAME, '%s leaves the benchmark its name %s: a result of the changed benchmark would be compared with the reference' % (what, NAME)
assert len(set(moved)) == len(MOVES), 'two different changes of the benchmark give one name: %r' % (moved,)
assert machine.bench_id() == NAME, 'the module was left with a changed function'
settings, same = machine.BENCH, machine.SAME
for key in sorted(settings):
    machine.BENCH = dict(settings, **{key: settings[key] + 1 if isinstance(settings[key], int) else list(settings[key]) + [1]})
    assert machine.bench_id() != NAME, 'another `%s` of the benchmark leaves it its name %s' % (key, NAME)
machine.BENCH, machine.SAME = settings, same * 2
assert machine.bench_id() == NAME, 'a constant of the module that is no setting of the benchmark changes its name'
machine.SAME = same
own = {n for n, f in vars(machine).items() if inspect.isfunction(f) and f.__module__ == machine.__name__}
for fn in THREE:
    tokens = list(tokenize.generate_tokens(io.StringIO(inspect.getsource(getattr(machine, fn))).readline))
    called = {x.string for i, x in enumerate(tokens) if tokenize.tok_name[x.type] == 'NAME' and x.string in own and tokens[i - 1].string != '.'} - {fn}
    assert called <= set(THREE), '%s uses %s of the module, whose statements are not in the name of the benchmark' % (fn, sorted(called - set(THREE)))
    odd = [x.string for x in tokens if tokenize.tok_name[x.type] != 'STRING' and 'STRING' in tokenize.tok_name[x.type]
           or tokenize.tok_name[x.type] == 'STRING' and re.match(r'[A-Za-z]*[fFtT]', x.string)]
    assert not odd, '%s holds an f-string (%r): Pythons of different versions do not read it alike, and the name would differ between them' % (fn, odd[:3])
assert REAL['bench'] == machine.bench_id(), ('REFERENCE was measured with the benchmark %s and the benchmark is now %s: measure the reference '
                                             'card again and write both into REFERENCE' % (REAL['bench'], machine.bench_id()))
assert REAL['per_sample_s'] > 0 and REAL['card'] and REAL['total_mb'] > 0 and REAL['driver'] and REAL['blender']
assert machine.BENCH['high'] > machine.BENCH['low'] > 0
print('6. the reference was measured with the benchmark as it stands (%s); the name follows what the three functions do: %d changes '
      'of text that change nothing that runs leave it; %d that do, and each setting, give another one; the three call no other '
      'function of the module and hold no f-string' % (machine.bench_id(), len(STAYS), len(MOVES)))

# ---------------------------------------------------------------- 7. what the worker is given
k = machine.kinds({'local.gpus': [0, 1, 2, 3]})
assert set(k) == set(siteconf.KINDS) and len(k) == 17 and set(k.values()) == {4}, k
assert machine.worker_env(flat) == {'PILOT_MAXSESS': '3'}, machine.worker_env(flat)
assert machine.worker_env({'local.gpus': [0]}) == {}
assert machine.worker_env(flat, m1) == {'PILOT_MAXPG': '4', 'PILOT_PACK': '4', 'PILOT_MAXSESS': '3', 'PILOT_RENDERS': '2'}
six = dict(m1, limits=dict(m1['limits'], seats_per_gpu=6))
assert machine.worker_env(flat, six)['PILOT_MAXPG'] == '6' and machine.worker_env(flat, six)['PILOT_PACK'] == '4'
assert machine.worker_env({'local.gpus': [0], 'local.seats_per_gpu': 2, 'local.renders': 1}) == {'PILOT_MAXPG': '2', 'PILOT_PACK': '2', 'PILOT_RENDERS': '1'}
assert machine.visible(m1, [0]) == UU[0] and machine.visible(m1, [1, 0]) == '%s,%s' % (UU[1], UU[0]) and machine.visible(m1, []) == ''
assert machine.device_files(m1, [0]) == [machine.DEV % 7] and machine.device_files(m1, [0, 1]) == [machine.DEV % 7, machine.DEV % 6]
assert machine.device_files(machine.measure({'local.gpus': [3]}, bench=False, found=found), [3]) is None
refused(lambda: machine.visible(m1, [2]), 'GPU 2 is not one of the GPUs')
# the fence of device files: a new /dev with the driver's own files that exist and the file of each card named by UUID, of no other
real = machine.PROC, machine.DEV, machine.DEV_OWN
dev = tmp / 'dev'
dev.mkdir()
machine.DEV, machine.DEV_OWN = str(dev / 'card%d'), (str(dev / 'ctl'), str(dev / 'uvm'), str(dev / 'absent'))
for name in ('ctl', 'uvm', 'card7', 'card6', 'card5', 'card9'):
    (dev / name).write_text('')
own = ['--dev', '/dev', '--dev-bind', str(dev / 'ctl'), str(dev / 'ctl'), '--dev-bind', str(dev / 'uvm'), str(dev / 'uvm')]
one = lambda n: ['--dev-bind'] + [str(dev / ('card%d' % n))] * 2
assert machine.fence(UU[0]) == own + one(7), machine.fence(UU[0])
assert machine.fence('%s,%s' % (UU[1], UU[0])) == own + one(6) + one(7) and machine.fence('%s,%s' % (UU[0], UU[0])) == own + one(7)
for none in ('', None, '-1', '0', '0,1', 'GPU-no-such-card', UU[3], 'card9'):          # no UUID of a card with a device file here: the driver's own files and no card
    assert machine.fence(none) == own, (none, machine.fence(none))
(dev / 'card5').unlink()                                # the driver names a file that is not there: it is not asked for
assert machine.fence(UU[2]) == own
machine.PROC = str(tmp / 'no-such-folder')              # a machine without the driver's folder: the sandbox is left as it is
assert machine.fence(UU[0]) == []
machine.PROC, machine.DEV, machine.DEV_OWN = real
assert machine.card(m1, 1)['uuid'] == UU[1]
print('7. every kind is the whole machine; the limits travel as PILOT_ variables; a task is given its cards by UUID and by device file')

# ---------------------------------------------------------------- 8. memory
for line in ('Out of memory in CUDA queue enqueue (integrator_shade_surface)',
             'Error: Out of memory in CUDA queue enqueue (integrator_shade_surface)',
             'Out of memory in cuMemsetD8_v2((CUdeviceptr)mem.device_pointer, 0, mem.memory_size()) (intern/cycles/device/cuda/device_impl.cpp:653)',
             'Failed to retain CUDA context (Out of memory)', 'Error: Failed to retain CUDA context (Out of memory)',
             'System is out of GPU memory', 'System is out of GPU and shared host memory', 'CUDA_ERROR_OUT_OF_MEMORY'):
    assert machine.memory_short('Fra:1 Mem:21.82M (Peak 46.96M) | Time:00:00.35\n%s\nBlender quit\n' % line), line
for line in ('', None, 'Fra:1 Mem:164.91M (Peak 164.91M) | Time:00:21.41 | Mem:1694.77M, Peak:1694.77M | Scene, ViewLayer | Sample 193/2048',
             'Invalid context in cuCtxPopCurrent(nullptr) (intern/cycles/device/cuda/util.cpp:19)', 'the plan is out of memory budget',
             'RuntimeError: no CUDA device found'):
    assert not machine.memory_short(line), line
assert machine.gpu_mem(81559, 80850.0) == dict(total_mb=81559, peak_mb=80850)
assert machine.gpu_mem(81559, 80850, free_mb=2551, scene_mb=5663.52) == dict(total_mb=81559, peak_mb=80850, free_mb=2551, scene_mb=5663)
assert machine.WORD == 'gpu_memory_short'
print('8. the words of a card out of memory are known, ordinary lines are not')

# ---------------------------------------------------------------- 9. what a session is told
text = (tree / 'kit' / 'AGENTS.md').read_text()
same = [dict(c, name='Made-up Card 24G') for c in found]
plan(speed={UU[1]: ref * 2.0, UU[0]: ref * 3.5}, at=700.0)
mine = machine.measure(flat, bench=True, found=same)


def point(t, begins):
    """(start, end) of the point of the text that begins so."""
    a = t.index(begins)
    b = t.find('\n- ', a)
    return a, (len(t) if b < 0 else b)


def without(t, *begins):
    for bg in begins:
        a, b = point(t, bg)
        t = t[:a] + t[b:]
    return t


new = machine.told(text, mine)
a, b = point(new, '- This is a headless Linux machine')
first = new[a:b]
flatline = ' '.join(first.split())
for w in ('one Made-up Card 24G GPU with 24,564 MiB of memory (driver 550.120)', 'the machine has %d CPU threads' % mine['cpu_threads'],
          '**You share the GPU with up to three other sessions of the team**', '`nvidia-smi` shows only your GPU',
          'do not make the picture smaller, lower its samples or leave frames out'):
    assert w in flatline, (w, first)
assert 'H100' not in first and 'five other sessions' not in new and 'compute node' not in first, first
# the sentences of the kit's first point that state no fact of this machine (what a Blender process holds, how to
# keep check renders, what nvidia-smi shows) are the kit's own, word for word and figure for figure
a, b = point(text, machine.BULLET)
kit_first = ' '.join(text[a:b].split())
kept = kit_first[kit_first.index('every Blender process holds'):]
assert kept.startswith('every Blender process holds about 4 GB of GPU memory while it runs. ') and kept.endswith('`nvidia-smi` shows only your GPU.'), kept
assert kept in flatline, 'the first point as a local session is told it does not keep the kit\'s own sentences word for word:\n%s\n%s' % (kept, flatline)
a, b = point(new, '- Measured on one ')
second = ' '.join(new[a:b].split())
assert second.startswith('- Measured on one %s, alone (one sample takes about 3.5 times as long on your GPU;' % machine.REFERENCE['card']), second
assert 'Instance, do not copy.' in second and 'this kind of GPU' not in new
assert all(len(l) <= 112 for l in (first + '\n' + new[a:b]).split('\n')), 'the two points are set as the kit sets its points'
assert without(new, '- This is a headless Linux machine', '- Measured on one ') == without(text, machine.BULLET, '- ' + machine.MEASURED), \
    'every other line of the kit text stays byte for byte'
alone = ' '.join(machine.told(text, dict(mine, limits=dict(mine['limits'], seats_per_gpu=1))).split())
assert '**No other session of the team uses the GPU while you have it**' in alone and 'You share the GPU' not in alone
two = ' '.join(machine.told(text, dict(mine, limits=dict(mine['limits'], seats_per_gpu=2))).split())
assert 'up to one other session of the team**' in two, two
assert 'your GPU is about as fast' in ' '.join(machine.told(text, dict(mine, factor=1.0)).split())
assert 'how fast your GPU is beside it was not measured' in ' '.join(machine.told(text, dict(mine, factor=None)).split())
mixed = ' '.join(machine.told(text, machine.measure(dict(flat, **{'local.gpus': [0, 2]}), bench=False, found=found)).split())
assert 'one GPU, which is one of these: Card 0 with 24,564 MiB of memory; Card 2 with 12,288 MiB of memory' in mixed, mixed
refused(lambda: machine.told(text, None), 'RUN/' + machine.FILE)
refused(lambda: machine.told(text.replace(machine.BULLET, '- This is a node'), mine), 'kit/AGENTS.md no longer has')
refused(lambda: machine.told(text.replace(machine.MEASURED, 'Measured:'), mine), 'kit/AGENTS.md no longer has')

# ---------------------------------------------------------------- 7b, 8b. render times of a run; samples reached; Said
cfg = dict(budget=dict(wide=80, medium=90, close=150), view_s=40, reel_min=12, set_min=12, lock_min=16, shot_min=22, frames=120, res=[3840, 2160])
got = machine.stretched(cfg, m1)                                   # factor 3.5
assert got['budget'] == dict(wide=280, medium=315, close=525) and got['view_s'] == 140 and got['reel_min'] == 42, got
assert {k: got[k] for k in cfg if k not in machine.SECONDS} == {k: cfg[k] for k in cfg if k not in machine.SECONDS}
assert cfg['budget'] == dict(wide=80, medium=90, close=150), 'the config that was given is not changed'
assert machine.stretched(dict(view_s=40, reel_min=7.5), dict(m1, factor=1.37)) == dict(view_s=55, reel_min=7.5 * 1.37)
assert machine.stretched(dict(view_s=True, budget=None, other=3), m1) == dict(view_s=True, budget=None, other=3)
assert machine.stretched(cfg, fast) is cfg and machine.stretched(cfg, dict(m1, frame_seconds='reference')) is cfg
refused(lambda: machine.stretched(cfg, facts), 'was not measured against the reference card', '"reference"')
refused(lambda: machine.stretched(cfg, None), 'RUN/' + machine.FILE)
lines9 = 'Fra:1 Mem:5790.78M (Peak 5790.78M) | Time:00:01.02 | Mem:901.3M, Peak:901.3M | Scene, ViewLayer | Sample 1/2048\n' \
         'Fra:1 Mem:5790.78M | Sample 129/2048\nFra:1 | Sample 193/2048\nFra:1 | Sample 0/2048\nSaved: x.png\n'
assert machine.reached(lines9) == 193 and machine.reached('Saved: x.png\n') is None and machine.reached('') is None and machine.reached(None) is None
import os  # noqa: E402
import subprocess  # noqa: E402
keep = tmp / 'said.py'
keep.write_text('import os, sys\nsys.path.insert(0, %r)\nimport c2vtree, machine\nprint("before", flush=True)\ns = machine.Said().start()\n'
                'print("python line", flush=True)\nos.system("echo Fra:1 Sample 7/64")\nassert s.stop() == s.text and s.stop() == s.text\n'
                'print("after", machine.reached(s.text), repr(s.text))\n' % str(tree))
out = subprocess.run([sys.executable, str(keep)], capture_output=True, text=True)
assert out.returncode == 0 and out.stdout == "before\npython line\nFra:1 Sample 7/64\nafter 7 'python line\\nFra:1 Sample 7/64\\n'\n", (out.stdout, out.stderr)
print('7b, 8b. a run\'s render times are stretched by the factor and nothing else is; samples reached are read from the status lines; '
      'kept output still arrives')
print('9. the two points of kit/AGENTS.md about the machine are made true of it; every other line stays; a kit text without them is an error')
print('PASS')
