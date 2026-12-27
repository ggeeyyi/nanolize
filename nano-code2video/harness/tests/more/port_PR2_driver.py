# Copyright (c) 2026 NVIDIA CORPORATION & AFFILIATES. All rights reserved.
# SPDX-License-Identifier: Apache-2.0

"""Where the files of the GPU driver are is asked of the machine and written nowhere in the tree (node/machine.py,
driver_files()): the kernel lists its drivers in one folder, the GPU driver's folder there is the one that holds a
folder `gpus`, and the name of that folder is the name of the driver's device files. Where more than one folder
holds `gpus` (a real node: the part of the driver that manages memory has one too), the driver's is
the one whose `gpus` holds the file `information` of a card.

No GPU is needed. The kernel's folder and the device files are stand-ins that this test makes, and every case runs
in a process of its own, because the machine is asked once a process. In each process the calls that list the
kernel's folder are counted and every call that writes is recorded (Python's audit events, from before the first
question).

0. The two folders the program asks are the kernel's own, the endings of the driver's own device files are the
   four that are written out, and before anything asks none of the three paths is known.
1. One folder holds `gpus`, beside folders that do not and one that holds a FILE of that name. The three paths are
   that folder's, by its name; the cards' numbers are read there; the fence shows the driver's own files that
   exist and the file of the card that is named, in the order they had; a card that is not named is not shown.
   The shape of a real node: beside the driver's folder two more hold `gpus`, with a folder for a card and no
   `information` in it (one sorts before the driver's, one after): the driver's folder is the one with the
   cards' `information`. One folder alone whose `gpus` is empty (a driver without a card) is the driver's too.
2. The machine is asked once a process: one listing of the kernel's folder, whoever asks first (driver_files, the
   fence as the process of node/box.sh calls it, the cards' numbers, the device files) and however often. Nothing
   is written anywhere: what was found is kept in the process alone.
3. No folder holds `gpus`, and no kernel's folder at all: no refusal. driver_files() gives the sentence that says
   what was found, the three stay unknown, and whoever asks does what it did without the driver's folder: no
   number of a card, no device file, an empty fence (the sandbox is left as it is). The check's line about a card
   whose device file is not known carries that sentence.
4. Two folders hold `gpus` with a card's `information` (and three; and two beside one that has none): refused
   (MachineError) with the number, every name and how many hold a card's `information`, and the three stay
   unknown. The fence, the cards' numbers and the device files are refused with the same sentence, at every
   question. It is never the first of them and never the last: each is a whole driver's folder with its cards.
   Two folders that hold `gpus` of which NONE holds a card's `information` are refused too: none is taken.
5. One folder whose name has a character that the name of a device file of a driver does not have (a space, a
   per cent sign, a dot, a colon, a letter outside ASCII): refused with the name and the character. The name is not
   used as it is.
6. The sandbox (node/box.sh on a local site, with a stand-in for bubblewrap that prints its arguments) on the
   machines of 1, 3, 4 and 5. The fence's own process is given the machine of the test by a stand-in `python3`
   that names the two folders before the code of node/box.sh runs, unchanged. With one folder: the new /dev, the
   driver's files, the card. With none: no new /dev. With two, and with a name that is none: the task is not
   started (78), nothing is printed for bubblewrap, and what was found is said beside the sentence of node/box.sh.
7. The check's line about a card whose device file is not known, when verdicts() is the FIRST question a process
   asks about the driver's files (the check's own process): it names the driver's folder where there is one, as
   it does when it is asked again, and carries the sentence of row 3 where there is none.
8. What that line says a task of such a card gets is what the fence gives it. On a machine without the driver's
   folder the fence is empty (the sandbox is left as it is), and the line says that a task is kept to its GPU by
   CUDA_VISIBLE_DEVICES alone. Where the driver's folder is there, the fence is a new /dev with the driver's own
   files and the device files of the cards the folder names: the line says that the task gets its card's device
   file only if the driver names it when the task starts, and otherwise has no GPU and fails, and it does not say
   that CUDA_VISIBLE_DEVICES alone keeps it. Each is asked as the first question of a process and after 17
   others."""
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

tree = Path(sys.argv[1]).resolve()
sys.path.insert(0, str(Path(__file__).resolve().parent))
import _port_PR2 as P  # noqa: E402
sys.path.insert(0, str(tree))
import c2vtree  # noqa: E402,F401
import machine  # noqa: E402

tmp = Path(tempfile.mkdtemp(prefix='port_PR2_driver-')).resolve()
ENDINGS = ('ctl', '-uvm', '-uvm-tools', '-modeset')          # written out here too: the test does not take them from the program
UUID, OTHER, MINOR = P.uuid(0), P.uuid(1), 7

# ---------------------------------------------------------------- 0. what the program asks, before it asks
assert machine.DRIVERS == '/proc/driver' and machine.DEVICES == '/dev', (machine.DRIVERS, machine.DEVICES)
assert tuple(machine.OWN) == ENDINGS, machine.OWN
assert machine.PROC is None and machine.DEV is None and machine.DEV_OWN is None and machine._ASKED == [], \
    'a path of the driver is known before the machine was asked: %r' % ((machine.PROC, machine.DEV, machine.DEV_OWN, machine._ASKED),)
print('0 ok: the program asks %s and %s, the four endings are written out, and no path is known before the machine is asked' % (machine.DRIVERS, machine.DEVICES), flush=True)


def lay(tag, holders=(), plain=('acpi', 'rtc'), filed=None, kernel=True, mates=(), bare=()):
    """A stand-in machine in a folder of its own: (the kernel's folder of drivers, the folder of device files).
    holders: the names of the folders that hold `gpus`; each is a whole driver's folder (one card with UUID and
    MINOR, a second card, the device files of both, two of the driver's own files). plain: folders without
    `gpus`. filed: a folder that holds a FILE called `gpus`. kernel False: the kernel's folder is not there.
    mates: folders that hold `gpus` with a folder for each of two cards, a file `info` in it and no `information`
    (what the part of a real driver that manages memory shows). bare: folders that hold an empty `gpus`."""
    base = tmp / tag
    drivers, devices = base / 'driver', base / 'dev'
    devices.mkdir(parents=True)
    if kernel:
        drivers.mkdir()
        for name in plain:
            (drivers / name / 'info').mkdir(parents=True)
        if filed:
            (drivers / filed).mkdir()
            (drivers / filed / 'gpus').write_text('a file, no folder\n')
    for name in holders:
        for slot, (uuid, minor) in enumerate(((UUID, MINOR), (OTHER, MINOR + 2))):
            card = drivers / name / 'gpus' / ('0000:%02x:00.0' % slot)
            card.mkdir(parents=True)
            (card / 'information').write_text('Model: \t\t Card\nGPU UUID: \t %s\nDevice Minor: \t %d\n' % (uuid, minor))
            (devices / ('%s%d' % (name, minor))).write_text('')
        for end in ENDINGS[:2]:
            (devices / (name + end)).write_text('')
    for name in mates:
        for card in ('0', 'UVM-' + UUID):
            (drivers / name / 'gpus' / card).mkdir(parents=True)
            (drivers / name / 'gpus' / card / 'info').write_text('a card, as another part of the driver shows it\n')
        (devices / name).write_text('')
    for name in bare:
        (drivers / name / 'gpus').mkdir(parents=True)
    return drivers, devices


def listing(folder):
    return sorted((str(p.relative_to(folder)), p.stat().st_mtime_ns, p.stat().st_size) for p in Path(folder).rglob('*'))


CHILD = r'''
import json, os, sys
sys.path.insert(0, sys.argv[2])
import _port_PR2 as P
sys.path.insert(0, sys.argv[1])
import c2vtree, machine
drivers, devices, uuid, order = sys.argv[3:7]
listed, wrote = [], []
WRITES = ('os.mkdir', 'os.rename', 'os.remove', 'os.rmdir', 'os.symlink', 'os.link', 'os.truncate', 'os.chmod', 'os.chown', 'os.utime', 'os.mkfifo',
          'os.mknod', 'shutil.copyfile', 'shutil.move', 'shutil.copytree', 'tempfile.mkstemp', 'tempfile.mkdtemp')


def hook(event, args):
    if event in ('os.listdir', 'os.scandir'):
        listed.append(str(args[0]))
    elif event == 'open':
        mode, flags = args[1], args[2]
        if (isinstance(mode, str) and set(mode) & set('wax+')) or (isinstance(flags, int) and flags & (os.O_WRONLY | os.O_RDWR | os.O_CREAT | os.O_APPEND | os.O_TRUNC)):
            wrote.append([event, str(args[0])])
    elif event in WRITES:
        wrote.append([event, str(args[0]) if args else ''])


sys.addaudithook(hook)
machine.DRIVERS, machine.DEVICES = drivers, devices
facts = P.facts(2)
facts['gpus'][0].update(uuid=uuid, minor=7)


def ask(f):
    try:
        return ['ok', f()]
    except machine.MachineError as exc:
        return ['refused', str(exc)]


def three():
    return [machine.PROC, machine.DEV, None if machine.DEV_OWN is None else list(machine.DEV_OWN)]


unknown = dict(facts, gpus=[dict(facts['gpus'][0], minor=None)], all_gpus=1)
unknown['limits'] = dict(unknown['limits'], renders=1, source=dict(sessions='the test', seats_per_gpu='the test', renders='the test'))


def check():
    return [t for level, t in machine.verdicts(unknown) if level == 'warn' and 'does not say which device file' in t]


calls = dict(driver_files=machine.driver_files, fence=lambda: machine.fence(uuid), minors=machine._minors, device_files=lambda: machine.device_files(facts, [0]),
             verdicts=check)
out = dict(before=three(), asked_before=len(machine._ASKED))
out['first'] = ask(calls[order])
out['three'] = three()
out['listed_after_first'] = listed.count(drivers)
for name in ('driver_files', 'fence', 'minors', 'device_files'):
    out[name] = ask(calls[name])
out['fence_none'] = [ask(lambda: machine.fence(v)) for v in ('-1', '', '0', 'GPU-no-such-card')]
out['again'] = [ask(calls[name]) for name in ('driver_files', 'fence', 'minors', 'device_files') for k in (0, 1)]
out['three_after'] = three()
out['check'] = ask(check)
out['listed'] = listed.count(drivers)
out['listed_all'] = sorted(set(listed))
out['wrote'] = wrote
print('RESULT ' + json.dumps(out, sort_keys=True))
'''


def child(where, order='driver_files', uuid=None):
    """What a new process finds on the stand-in machine `where` when `order` is its first question (CHILD above)."""
    drivers, devices = where
    was = listing(drivers.parent)
    p = subprocess.run([sys.executable, '-B', '-c', CHILD, str(tree), str(Path(__file__).resolve().parent), str(drivers), str(devices), uuid or UUID, order],
                       stdout=subprocess.PIPE, stderr=subprocess.PIPE, universal_newlines=True, timeout=300)
    lines = [l for l in p.stdout.splitlines() if l.startswith('RESULT ')]
    assert p.returncode == 0 and len(lines) == 1, 'the process that asks the stand-in machine %s: rc %d, %s' % (drivers.parent.name, p.returncode, (p.stdout + p.stderr)[-1500:])
    got = json.loads(lines[0][7:])
    assert got['before'] == [None, None, None] and got['asked_before'] == 0, got['before']
    assert listing(drivers.parent) == was, 'the stand-in machine %s is not as it was after the questions' % drivers.parent.name
    return got


def paths(where, name):
    """What the three paths are on the stand-in machine `where` when its driver's folder is called `name`."""
    drivers, devices = where
    return [str(drivers / name / 'gpus'), str(devices / name) + '%d', [str(devices / (name + end)) for end in ENDINGS]]


def fence(where, name, card=True):
    """The arguments of the fence there: a new /dev, the two files of the driver's own that lay() made, the named card."""
    files = [str(where[1] / (name + end)) for end in ENDINGS[:2]] + ([str(where[1] / ('%s%d' % (name, MINOR)))] if card else [])
    return ['--dev', '/dev'] + [x for f in files for x in ('--dev-bind', f, f)]


# ---------------------------------------------------------------- 1. one folder
one = lay('one', holders=('gpudrv',), filed='notit')
got = child(one)
assert got['first'] == ['ok', None], 'one folder holds `gpus` and driver_files() did not answer None: %s' % got['first']
assert got['three'] == paths(one, 'gpudrv') == got['three_after'], \
    'the three paths are not the ones of the one folder that holds `gpus`, by its name: %s (wanted %s)' % (got['three'], paths(one, 'gpudrv'))
assert got['minors'] == ['ok', {UUID: MINOR, OTHER: MINOR + 2}], got['minors']
assert got['fence'] == ['ok', fence(one, 'gpudrv')], 'the fence of the named card on the machine with one folder: %s' % got['fence']
assert got['fence_none'] == [['ok', fence(one, 'gpudrv', card=False)]] * 4, 'a value that names no card here shows the driver\'s own files and no card: %s' % got['fence_none']
assert got['device_files'] == ['ok', [str(one[1] / 'gpudrv7')]], got['device_files']
assert got['check'][0] == 'ok' and len(got['check'][1]) == 1 and '(%s)' % paths(one, 'gpudrv')[0] in got['check'][1][0], got['check']
real = lay('real', holders=('gpudrv',), mates=('aaa-other', 'gpudrv-uvm'))
got = child(real)
assert got['first'] == ['ok', None], ('three folders hold `gpus` and one of them holds the cards\' `information` (the shape of a real node): the driver\'s folder '
                                     'is that one, and the answer was %s' % got['first'])
assert got['three'] == paths(real, 'gpudrv') == got['three_after'], 'the three paths are not the ones of the folder with the cards\' `information`: %s' % got['three']
assert got['minors'] == ['ok', {UUID: MINOR, OTHER: MINOR + 2}] and got['fence'] == ['ok', fence(real, 'gpudrv')], (got['minors'], got['fence'])
empty = lay('empty', bare=('gpudrv',))
got = child(empty)
assert got['first'] == ['ok', None] and got['three'] == paths(empty, 'gpudrv'), 'one folder alone holds `gpus`, without a card: it is the driver\'s: %s %s' % (got['first'], got['three'])
assert got['minors'] == ['ok', {}] and got['fence'] == ['ok', ['--dev', '/dev']] and got['device_files'] == ['ok', [str(empty[1] / 'gpudrv7')]], \
    'a driver\'s folder that names no card: a new /dev without a card, as before: %s' % got['fence']
print('1 ok: one folder holds `gpus` (beside two that do not and one that holds a file of that name): the three paths are that folder\'s by its name, '
      'and the fence is made of them; of three folders that hold `gpus` the one with the cards\' `information` is the driver\'s (a real node\'s shape)', flush=True)

# ---------------------------------------------------------------- 2. once a process, and nothing written
for where, order in [(w, o) for w in (one, real) for o in ('driver_files', 'fence', 'minors', 'device_files')]:
    got = child(where, order)
    assert got['listed_after_first'] == 1, 'the first question (%s) listed the kernel\'s folder %d times' % (order, got['listed_after_first'])
    assert got['listed'] == 1, ('the machine is asked once a process: the kernel\'s folder was listed %d times by one process (first question: %s; 17 '
                               'questions in all)' % (got['listed'], order))
    assert got['wrote'] == [], 'a question about the driver\'s files wrote: %s' % got['wrote'][:6]
    assert str(where[0]) in got['listed_all'] and str(where[0] / 'gpudrv' / 'gpus') in got['listed_all'], 'the count is checked itself: the listings it saw are %s' % got['listed_all']
    assert got['three'] == paths(where, 'gpudrv') == got['three_after']
print('2 ok: one listing of the kernel\'s folder a process, whichever of the four questions comes first and after 17 questions; no call that writes', flush=True)

# ---------------------------------------------------------------- 3. no folder holds `gpus`
for tag, where, word in (('none', lay('none', filed='notit'), 'no folder under'), ('nokernel', lay('nokernel', kernel=False), 'it cannot be listed')):
    for order in ('driver_files', 'fence'):
        got = child(where, order)
        said = got['driver_files']
        assert said[0] == 'ok' and isinstance(said[1], str), 'a machine where no folder holds `gpus` (%s): driver_files() must give the sentence that says so: %s' % (tag, said)
        assert 'no folder under %s holds `gpus`' % where[0] in said[1] and word in said[1], 'the sentence does not say what was found (%s): %s' % (tag, said[1])
        assert got['three'] == [None, None, None] == got['three_after'], 'no folder holds `gpus` (%s) and a path was answered all the same: %s' % (tag, got['three'])
        assert got['minors'] == ['ok', {}] and got['device_files'] == ['ok', None], (got['minors'], got['device_files'])
        assert got['fence'] == ['ok', []] and got['fence_none'] == [['ok', []]] * 4, 'without the driver\'s folder the sandbox is left as it is (%s): %s' % (tag, got['fence'])
        assert got['again'] == [said, said, ['ok', []], ['ok', []], ['ok', {}], ['ok', {}], ['ok', None], ['ok', None]], got['again']
        assert got['check'][0] == 'ok' and len(got['check'][1]) == 1 and '(%s)' % said[1] in got['check'][1][0], 'the check\'s line does not carry the sentence: %s' % got['check']
        assert got['listed'] == 1 and got['wrote'] == [], (got['listed'], got['wrote'])
print('3 ok: where no folder holds `gpus` (and where the kernel\'s folder is not there) the answer is the sentence that says so; no path, no number, '
      'no device file, an empty fence, as before; the check\'s line carries the sentence', flush=True)

# ---------------------------------------------------------------- 4. two folders hold `gpus`
for tag, holders, mates in (('two', ('aaadrv', 'zzzdrv'), ()), ('three', ('aaadrv', 'mmmdrv', 'zzzdrv'), ()), ('two-and-one', ('aaadrv', 'zzzdrv'), ('mmm-other',)),
                            ('none-tells', (), ('aaadrv', 'zzzdrv'))):
    where = lay(tag, holders=holders, mates=mates)
    count, holders = len(holders), tuple(sorted(holders + mates))
    for order in ('driver_files', 'fence', 'minors', 'device_files'):
        got = child(where, order)
        said = got['first']
        assert said[0] == 'refused', ('%d folders hold `gpus` (%s) and the first question (%s) was answered, not refused: %s; the paths %s'
                                     % (len(holders), ' and '.join(holders), order, said, got['three']))
        for w in ('c2v machine:', '%d folders under %s hold `gpus`' % (len(holders), where[0]), 'the file `information` of a card is in %s of them' % (count or 'none'),
                  'None of them is taken') + tuple(repr(h) for h in holders):
            assert w in said[1], 'the refusal does not say %r: %s' % (w, said[1])
        assert got['three'] == [None, None, None] == got['three_after'], '%d folders hold `gpus` and a path was answered all the same: %s' % (len(holders), got['three'])
        assert [got[n] for n in ('driver_files', 'fence', 'minors', 'device_files')] == [said] * 4 and got['again'] == [said] * 8, \
            'every question is refused with the same sentence: %s' % [got[n][0] for n in ('driver_files', 'fence', 'minors', 'device_files')]
        assert got['fence_none'] == [said] * 4, 'also a task without a card is not given a fence that could not be made'
        assert got['check'] == said and got['listed'] == 1 and got['wrote'] == [], (got['check'], got['listed'], got['wrote'])
print('4 ok: two folders that hold `gpus` with a card\'s `information` (and three, and two beside one without), and two of which none holds it, are refused with '
      'the number and every name, at every question, with one listing; none is taken', flush=True)

# ---------------------------------------------------------------- 5. a name that is none
for k, (name, odd) in enumerate((('gpu drv', ' '), ('gpu%ddrv', '%'), ('gpu.drv', '.'), ('gpu:drv', ':'), ('gp\u00fcdrv', '\u00fc'))):
    where = lay('name%d' % k, holders=(name,))
    for order in ('driver_files', 'fence'):
        got = child(where, order)
        said = got['first']
        assert said[0] == 'refused', ('the one folder that holds `gpus` is called %r, a name with a character that the name of a device file does not have, and '
                                     'it was taken as it is: %s; the paths %s' % (name, said, got['three']))
        for w in ('c2v machine:', 'the folder %r under %s holds `gpus`' % (name, where[0]), repr(odd) if ord(odd) < 128 else 'holds `gpus`', 'The name is not used as it is'):
            assert w in said[1], 'the refusal does not say %r: %s' % (w, said[1])
        assert got['three'] == [None, None, None] == got['three_after'], got['three']
        assert [got[n] for n in ('driver_files', 'fence', 'minors', 'device_files')] == [said] * 4 and got['again'] == [said] * 8 and got['fence_none'] == [said] * 4
        assert got['listed'] == 1 and got['wrote'] == [], (got['listed'], got['wrote'])
for k, name in enumerate(('gpudrv', 'GPU_drv-2', 'a')):                 # ... and what a name is made of is taken
    where = lay('fine%d' % k, holders=(name,))
    got = child(where)
    assert got['first'] == ['ok', None] and got['three'] == paths(where, name) and got['fence'] == ['ok', fence(where, name)], (name, got['first'], got['three'])
print('5 ok: a folder whose name has a space, a per cent sign, a dot, a colon or a letter outside ASCII is refused with the name and the character; '
      'letters, digits, `_` and `-` are taken', flush=True)

# ---------------------------------------------------------------- 6. the sandbox on these machines
stub = tmp / 'bwrap'
stub.write_text('#!/bin/bash\nprintf \'%s\\n\' "$@"\n')
stub.chmod(0o755)
for d in ('w', 'h', 'c'):
    (tmp / d).mkdir()
data = json.loads(P.local_site_file(tree, gpus=[0]).read_text())
data['tools'] = dict(data['tools'], bwrap=str(stub))
site = tmp / 'site-box.json'
site.write_text(json.dumps(data))
BOX = (tree / 'node' / 'box.sh').read_text()
assert BOX.count("python3 -B -c 'import sys; sys.path.insert(0, sys.argv[1]); import c2vtree, machine; print(") == 1 and BOX.count('python3 -B -c') == 1, \
    'node/box.sh asks the fence by another call than the one this row gives its machine to'


def box(where, cuda=UUID):
    """node/box.sh on a local site file, on the stand-in machine `where`: (exit code, the arguments it gave bubblewrap, stderr)."""
    py = tmp / ('py-' + where[0].parent.name)
    py.mkdir(exist_ok=True)
    first = 'import sys; sys.path.insert(0, sys.argv[1]); import c2vtree, machine; machine.DRIVERS, machine.DEVICES = %r, %r; del sys.path[0]' % (str(where[0]), str(where[1]))
    (py / 'first.py').write_text(first + '\n')
    # the stand-in `python3`: the fence's call (-c) gets the machine of this test before its own code, which runs unchanged; every other call is passed on
    (py / 'python3').write_text('#!/bin/bash\na=("$@")\nfor i in "${!a[@]}"; do\n  if [ "${a[$i]}" = -c ]; then a[$((i+1))]="$(cat %s)\n${a[$((i+1))]}"; break; fi\ndone\nexec %s "${a[@]}"\n'
                                % (py / 'first.py', sys.executable))
    (py / 'python3').chmod(0o755)
    e = dict(os.environ, C2V_SITE=str(site), PATH='%s:%s' % (py, os.environ['PATH']), CUDA_VISIBLE_DEVICES=cuda)
    e.pop('SITE_BACKEND', None)
    p = subprocess.run(['bash', str(tree / 'node' / 'box.sh'), str(tmp / 'w'), str(tmp / 'h'), str(tmp / 'c'), 'true'], env=e, stdout=subprocess.PIPE,
                       stderr=subprocess.PIPE, universal_newlines=True, timeout=120)
    return p.returncode, p.stdout.split('\n') if p.stdout else [], p.stderr


rc, plain, err = box(lay('box-none'))
assert rc == 0 and '--dev' not in plain and plain, 'a machine without the driver\'s folder: the sandbox is left as it is: rc %d, %s' % (rc, err[-600:])
where = lay('box-one', holders=('gpudrv',), mates=('aaa-other', 'gpudrv-uvm'))
rc, args, err = box(where)
i = next((k for k, (x, y) in enumerate(zip(plain, args)) if x != y), len(plain))
assert rc == 0 and args == plain[:i] + fence(where, 'gpudrv') + plain[i:], \
    'one folder: the sandbox is the one without a driver\'s folder with the fence of the named card added and nothing else: rc %d, %s %s' % (rc, args[i:i + 12], err[-400:])
rc, args, err = box(where, '-1')
assert rc == 0 and [a for a in args if a != '-1'] == [a for a in plain[:i] + fence(where, 'gpudrv', card=False) + plain[i:] if a != UUID], (rc, args[i:i + 12])
for where, words in ((lay('box-two', holders=('aaadrv', 'zzzdrv')), ('2 folders under', "'aaadrv'", "'zzzdrv'")),
                     (lay('box-name', holders=('gpu drv',)), ("the folder 'gpu drv' under", "' '"))):
    for cuda in (UUID, '-1'):
        rc, args, err = box(where, cuda)
        assert rc == 78 and args == [], ('the fence cannot be made on the machine %s and the task was started all the same (CUDA_VISIBLE_DEVICES %s): rc %d, %d '
                                         'arguments for bubblewrap; %s' % (where[0].parent.name, cuda, rc, len(args), err[-600:]))
        for w in words + ('c2v machine:', 'the fence of the GPUs\' device files could not be made', 'the task is not started'):
            assert w in err, 'what node/box.sh says on the machine %s lacks %r: %s' % (where[0].parent.name, w, err[-800:])
print('6 ok: node/box.sh on a local site: one folder gives the fence, none leaves the sandbox as it is, two folders and a name that is none start no '
      'task (78) and say what was found', flush=True)
# ---------------------------------------------------------------- 7. the check's line as the FIRST question of a process
# (a finding of the independent review: verdicts() asked before any other question about the driver's files said "(None)" on a
# machine that has the driver's folder, and named the folder only when asked again. Rows 1 and 3 ask it after 17 other questions.)
for tag, where in (('one', one), ('real', real)):
    got = child(where, 'verdicts')
    assert got['first'][0] == 'ok' and len(got['first'][1]) == 1 and '(%s)' % paths(where, 'gpudrv')[0] in got['first'][1][0], \
        ('verdicts() is the first question of a process about the driver\'s files, on a machine that has the driver\'s folder (%s): its line must name '
         'the folder %s and says: %s' % (tag, paths(where, 'gpudrv')[0], got['first']))
    assert got['check'] == got['first'], 'the check\'s line is not the same when it is asked first and when it is asked again after 17 questions (%s): %s / %s' % (tag, got['first'], got['check'])
    assert got['three'] == paths(where, 'gpudrv') == got['three_after'] and got['listed_after_first'] == 1 and got['listed'] == 1 and got['wrote'] == [], (got['three'], got['listed'])
for tag, where in (('none', lay('none7', filed='notit')), ('nokernel', lay('nokernel7', kernel=False))):
    got = child(where, 'verdicts')
    said = got['driver_files']
    assert said[0] == 'ok' and isinstance(said[1], str) and 'no folder under %s holds `gpus`' % where[0] in said[1], said
    assert got['first'][0] == 'ok' and len(got['first'][1]) == 1 and '(%s)' % said[1] in got['first'][1][0], \
        'verdicts() as the first question on a machine without the driver\'s folder (%s): its line must carry the sentence that says so: %s' % (tag, got['first'])
    assert got['check'] == got['first'] and got['three'] == [None, None, None] == got['three_after'] and got['listed'] == 1 and got['wrote'] == [], (got['check'], got['three'])
print('7 ok: the check\'s line is the same when verdicts() is the first question of a process and when it is asked again: it names the driver\'s folder '
      'where there is one, and carries the sentence where there is none', flush=True)
# ---------------------------------------------------------------- 8. the check's line says what the fence does
# (a finding of a reader: the line said "kept to its GPU by CUDA_VISIBLE_DEVICES alone" on every machine, also where the driver's
# folder is there and does not name the card. There the fence gives the task no card at all.)
ALONE = 'so a task is kept to its GPU by CUDA_VISIBLE_DEVICES alone'
FENCED = ('so a task that is given this GPU gets its device file only if the driver names it when the task starts; otherwise the task has no GPU and fails. '
          'It is never given every GPU')
STRANGER = P.uuid(5)                    # a card that no driver's folder of this test names
wrong = []
for tag, where, uuid, made in (('no folder holds `gpus`', lay('none8', filed='notit'), UUID, []),
                               ('the kernel\'s folder is not there', lay('nokernel8', kernel=False), UUID, []),
                               ('the driver\'s folder does not name the card', one, STRANGER, fence(one, 'gpudrv', card=False)),
                               ('the driver\'s folder, beside two others, does not name the card', real, STRANGER, fence(real, 'gpudrv', card=False)),
                               ('the driver\'s folder names no card', empty, UUID, ['--dev', '/dev']),
                               ('the driver\'s folder names the card and the facts do not', one, UUID, fence(one, 'gpudrv'))):
    for order in ('verdicts', 'driver_files'):
        got = child(where, order, uuid)
        assert got['fence'] == ['ok', made], 'the fence of the card on the machine where %s: %s (this row wants %s)' % (tag, got['fence'], made)
        assert got['check'][0] == 'ok' and len(got['check'][1]) == 1, 'the check has not ONE line about the card (%s): %s' % (tag, got['check'])
        assert order != 'verdicts' or got['first'] == got['check'], (tag, got['first'], got['check'])
        line = got['check'][1][0]
        if not line.endswith(FENCED if made else ALONE) or (ALONE in line) != (not made):
            wrong.append('%s (the line asked %s): the fence is %s, and the line says: %s'
                         % (tag, 'first' if order == 'verdicts' else 'after 17 questions',
                            'a new /dev that shows %d device files' % ((len(made) - 2) // 3) if made else 'not made, the sandbox is left as it is', line))
assert not wrong, 'THE CHECK\'S LINE DOES NOT SAY WHAT THE FENCE DOES (%d of 12):\n  %s' % (len(wrong), '\n  '.join(wrong))
print('8 ok: the check\'s line says what the fence does: kept by CUDA_VISIBLE_DEVICES alone where there is no driver\'s folder; where there is one, the '
      'card\'s device file only if the driver names it when the task starts, else no GPU, and never every GPU', flush=True)
print('port_PR2_driver ok')
