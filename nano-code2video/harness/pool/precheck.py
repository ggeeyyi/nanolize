# Copyright (c) 2026 NVIDIA CORPORATION & AFFILIATES. All rights reserved.
# SPDX-License-Identifier: Apache-2.0

"""What `tools/launch.sh POOL check` adds when a pool is not the cluster path: one machine without a scheduler
(site key `backend`: "local") or one model tool (site key `models.mode`). docs/PERSONAL.md is the path it belongs to.

    chosen(say, site, pool, inst)   the check's `say` for such a pool. It says first() at once. Of what the check itself
                               says afterwards, the lines about the two logins and the programs of the two model
                               tools are left out (first() has said them, for the tools of the mode), the line
                               about the home says what `check` and a worker really do, and a line that says
                               NOT OK is followed by what to do
    first(site)                the two choices of the pool and what one model tool means for the seats that judge;
                               a variable of the shell that would turn a CLI to an API paid by the token (it is
                               not used: needs.shell_note); then for each tool the mode starts its program and
                               its login (common/needs.py), and what no program can see of the account
                               (needs.EXTRA_USAGE). A tool the mode never starts is not looked at
    switch(site)               the connector switch of a run that is made now on this site: one note, in the words
                               of the function that decides it (siteconf.connectors_new), or no line. chosen()
                               says it after first(); for a site of the cluster path that names the switch the
                               check itself asks for it
    lines(site, pool, inst)    the lines to print after the check's own, one at a time as each is known
    tell(say, rows)            print such lines through the check's `say`
    status(pool)               what `status` says first ('' for a pool of the cluster path whose runs are all of it)
    table(runs)                the recorded runs as the table of docs/HARDWARE.md

Each line is (verdict, text); a verdict is 'ok', 'NOT OK' or 'note'.

With the two choices left out (siteconf.stamp() is {}) there is no line: the check says what it always said, and
this module is not loaded. One exception: a site file that names the connector switch (`models.no_connectors`)
gets the one line of switch(), and every other line as always. With a choice, lines() gives, in this order:

1. for each run of the pool, the checks its profile leaves off, as `scene` and `film` said them when the run was
   made (RUN/preflight.json, profiles.lines);
   then, on the cluster backend, whether the sandbox of a session starts: node/box.sh of the pool's install is
   started once with `true` as its command, an empty home made for this and no login. A program that answers
   `--version` says nothing about the sandbox it will run in: a site file of one model tool, or a kernel that
   gives a normal user no user namespaces, stops every session before its CLI runs, and bubblewrap says why. On
   `local` the same start is the one of part 2;
2. on `local`, what is installed and found on this machine: Linux; then the machine as node/machine.py measures
   it (machine.refresh: the GPUs the site names in `local.gpus`, the driver, the CPU threads, the memory, the
   speed of the cards by a short render, the limits that follow) in the sentences of machine.verdicts. The
   measurement is kept as POOL/machine.json, where the worker of the pool reads it. The first one of a pool
   renders the benchmark picture, and on a new machine that builds the render kernels of the GPU first: minutes,
   once, and a line says so before it begins. Then, seen through the sandbox every session and every render
   gets (node/box.sh, started once), Blender 4.5 with its own Python and numpy, the CUDA devices Cycles finds
   (the kit's cuda_setup.py), ffmpeg, the model CLI of the mode, and that the real home cannot be seen;
3. on `local`, what the machine has against what the machine of a recorded run had: GPU memory, disk, RAM, CPUs;
4. what each run of the pool is expected to use (minutes, sessions, tokens, GPU hours), from the recorded runs of
   the example it was made from (examples/minimal/recorded.json), stated as an estimate with its source. A run
   is an example's when its config is the example's but for the keys pool/mkrun.py writes into a config by itself
   (WRITTEN). A `backend` or `models` that is not what the run's own stamp says is no such key: that run is no
   example's, and nothing is said of its use.

A `NOT OK` ends with what to do. It is something a start is known to fail on, with three exceptions:
  - the real home or the pool can be seen from inside the sandbox, or the library of external material would show
    one of them or a login: a start would not fail on it. It is refused for safety: a session could read what the
    sandbox is there to hide;
  - the disk has less free than the one recorded run wrote into its pool: a forecast from one run of one example,
    not a failure that was seen;
  - on the cluster backend the sandbox is tried on the machine where `check` runs. That may be a login node whose
    kernel gives a normal user no user namespaces while the nodes do; the line says so itself.
Where the machine is only smaller than every machine a run is recorded on, the line is a note that says "not
verified": a run on an 80 GB card proves nothing about a smaller one, and no floor is made up here
(docs/HARDWARE.md has what was measured).
Nothing here starts a model session, reads a login or changes a run. The sandbox works in a folder below POOL/log
(check-*) that is removed again when the start has ended; a `check` that is killed leaves that folder (an empty
home, an empty cache and the files of the questions; no login), and the next `check` removes it (leftovers;
one of another machine or of another PID namespace only when it is older than a start can last). Only a folder
with a name a check makes is ever removed: any other folder check-* in POOL/log stays.
The line about the library of external material says which folder the sandbox shows as ~/assets and where its
name came from: BOX_ASSETS of this shell when it is set, as a `supply` started from this shell hands it to the
sessions, else the folder beside the install (library, shown). node/box.sh shows that folder whatever it is. So
the line is NOT OK when the folder, with every link followed, is or holds the real home, the folder of a login
the site file names (also the folder a login that is a link leads into), the pool or a folder of `box.hide`, or
lies inside the pool: a session would read there what the sandbox hides. A library inside a folder of `box.hide`
is fine. A login the site file does not name is not looked for.
It is NOT OK as well when BOX_ASSETS is a relative path: this check and a session read it from different
folders. A folder inside the home is the person's choice: the line says that a session reads that folder and
nothing above it. The two lines of part 2 that say the home and the pool cannot be seen are said only when the
library is none of these.
POOL/machine.json is the one file that stays. Standard library only."""
import json
import os
import platform
import re
import shutil
import socket
import subprocess
import sys
import tempfile
import time
from pathlib import Path

import machine
import needs
import siteconf

RECORDED = 'examples/minimal/recorded.json'        # the recorded runs of the examples, in the pool's install
EXAMPLES = {'minimal': 'examples/minimal/minimal.json'}      # example -> its config; a run made from it is that example
# The keys pool/mkrun.py itself writes into the config of a run, beside what the config given to it held: the models
# mode and the backend of the run's stamp, and the connector switch of the site. They are facts of the making and no
# part of what an example is, so a run is held against an example without them (expected). This is the ONE list of
# them. A key that mkrun.py writes and that is not here makes every run of an example "not recorded":
# tests/more/port_pe_check.py (part 4) holds the mkrun.py of the tree to this list.
WRITTEN = ('models', 'backend', 'no_connectors')
GUIDE, HARDWARE = 'docs/PERSONAL.md', 'docs/HARDWARE.md'

# What is asked inside the sandbox. Every answer is one line that begins with C2V and a name.
PROBE_SH = r'''
out=$(blender --version 2>&1 | head -n 1); echo "C2V blender $out"
out=$("$HOME/blender/@PY@" -c 'import numpy; print(numpy.__version__)' 2>&1 | tail -n 1); echo "C2V numpy $out"
blender -b --factory-startup -P probe.py 2>&1 | grep '^C2V ' | head -n 2
out=$(ffmpeg -version 2>&1 | head -n 1); echo "C2V ffmpeg $out"
for t in @TOOLS@; do out=$($t --version 2>&1); rc=$?; echo "C2V $t rc=$rc $(printf '%s\n' "$out" | head -n 1)"; done
echo "C2V homes $(ls -A "$(dirname "$HOME")" 2> /dev/null | tr '\n' ' ')"
echo "C2V realhome $(ls -A "$(sed -n 1p probe.paths)" 2> /dev/null | wc -l)"
echo "C2V pool $(ls -A "$(sed -n 2p probe.paths)" 2> /dev/null | wc -l)"
'''
PROBE_PY = '''import os
import sys
import bpy
sys.path.insert(0, os.path.expanduser('~/kit'))
try:
    import cuda_setup
    print('C2V cuda ' + ' | '.join(cuda_setup.enable_cuda(bpy.context.scene)))
except Exception as exc:
    print('C2V nocuda %s: %s' % (type(exc).__name__, exc))
'''


def _run(cmd, timeout=60, env=None):
    """(return code, stdout, stderr) of a command; the code is None when it could not be started or did not end."""
    try:
        p = subprocess.run([str(c) for c in cmd], capture_output=True, text=True, timeout=timeout, env=env)
        return p.returncode, p.stdout, p.stderr
    except (OSError, subprocess.TimeoutExpired) as exc:
        return None, '', '%s: %s' % (type(exc).__name__, exc)


def _last(text):
    """The last line of what a command said, cut to a length that fits one line of the check."""
    rows = [x.strip() for x in text.splitlines() if x.strip()]
    return rows[-1][:240] if rows else 'it said nothing'


def _n(x):
    return '{:,}'.format(int(round(x)))


def box_fix(site):
    """What to do when the sandbox does not start. Bubblewrap's own words stand before it and say which of these it is."""
    return ('`tools.bwrap` of site.json must name a bubblewrap that this user may run (the system package `bubblewrap`%s); the kernel must '
            'give a normal user user namespaces; every folder and program the site file names for the tools of this pool must be there'
            % (', or the one inside the Codex package' if 'codex' in uses(site) else ''))


# What node/box.sh reads of the environment it is started in, beside the site. The start of a session (node/agent.py,
# `launch`) drops BOX_PROOF, BOX_RO and BOX_KIT and sets one again only for a task that has a proof, folders to read
# or a kit of its own, and it drops C2V_ASSETS_ALLOWED and sets it from the run's config. The sandbox this check
# starts is the one of a session that has none of them: these four are never taken from the caller of `check`.
# BOX_ASSETS is different. No program of the tree sets or drops it: a session has its worker's, and that is the
# value of the shell that starts `supply`. So the check keeps the one of its own shell, as `supply` started from
# this shell would hand it on, and the line about the library says which folder that is and where its name came
# from (library).
BOX_NAMES = ('BOX_PROOF', 'BOX_RO', 'BOX_KIT', 'C2V_ASSETS_ALLOWED')
BOX_KEPT = 'BOX_ASSETS'
BOX_SECONDS = 600                                  # the longest the one start of the sandbox may take
HOST = re.sub(r'[^A-Za-z0-9]+', '_', socket.gethostname()) or 'host'


def _namespace():
    """The number of the PID namespace this process is in, '0' when the kernel does not say. A process number means
    a process only inside one such namespace."""
    try:
        return re.sub(r'\D', '', os.readlink('/proc/self/ns/pid')) or '0'
    except OSError:
        return '0'


NS = _namespace()


# The name a check gives its folder below POOL/log: check-HOST-NAMESPACE-PID-xxxxxxxx (boxed); the last eight are the
# characters tempfile.mkdtemp adds. Nothing else is a check's. An earlier tree named its folder check-xxxxxxxx and
# removed none: that shape is not looked at, because a person's own folder may have it (check-20261225).
MADE_HERE = re.compile(r'check-([A-Za-z0-9_]+)-(\d+)-(\d+)-[a-z0-9_]{8}')


def leftovers(logs):
    """Remove what a `check` that was killed left below POOL/log, and nothing a check did not make: only a folder
    whose whole name has the shape a check gives its folder (MADE_HERE) is looked at. Of these:
    a folder of this machine and of this PID namespace whose process is gone, and any that is older than a start
    of the sandbox can last (BOX_SECONDS and half as much again). The folder of a `check` that is running is
    neither: one that runs on another machine, or in another PID namespace of this machine (a container, a
    sandbox), has a process number that says nothing here, so only its age counts. A folder check-* of any other
    name is somebody's own and stays, whatever its age. Gives the names removed."""
    gone = []
    for d in sorted(Path(logs).glob('check-*')):
        m = MADE_HERE.fullmatch(d.name)
        if not m:
            continue                                # not a name a check makes: not ours to remove
        dead = False
        if m.group(1) == HOST and m.group(2) == NS != '0':
            try:
                os.kill(int(m.group(3)), 0)
            except ProcessLookupError:
                dead = True
            except OSError:
                pass                                # it lives, as another user
        try:
            old = time.time() - d.stat().st_mtime > 1.5 * BOX_SECONDS
        except OSError:
            continue                                # another `check` has just removed it
        if d.is_dir() and not d.is_symlink() and (dead or old):
            shutil.rmtree(str(d), ignore_errors=True)
            gone.append(d.name)
    return gone


def boxed(pool, inst, cmd, files=(), cards=None):
    """Start the sandbox of the pool's install once (node/box.sh, for the site and the models mode of that install)
    and run cmd in it: (return code, stdout, stderr). Its work folder, its home and its cache are made for this
    below POOL/log, empty but for `files` [(name, text)] in the work folder, and removed again: no login is in it.
    The folder is named after this machine, its PID namespace and this process (check-HOST-NAMESPACE-PID-...), so
    that the next `check` can tell what a killed one left (leftovers). The environment of the start is the one a
    session's start gives node/box.sh for the names of BOX_NAMES, never the caller's; BOX_ASSETS is the shell's.
    cards: what CUDA_VISIBLE_DEVICES is inside (machine.visible); None or '' for no GPU."""
    logs = Path(pool) / 'log'
    logs.mkdir(parents=True, exist_ok=True)
    leftovers(logs)
    d = Path(tempfile.mkdtemp(prefix='check-%s-%s-%d-' % (HOST, NS, os.getpid()), dir=str(logs)))
    env = dict(os.environ, CUDA_VISIBLE_DEVICES=cards or '-1')
    for name in BOX_NAMES:
        env.pop(name, None)
    try:
        for name in ('work', 'home', 'cache'):
            (d / name).mkdir()
        for name, text in files:
            (d / 'work' / name).write_text(text)
        return _run(['bash', Path(inst) / 'node' / 'box.sh', d / 'work', d / 'home', d / 'cache'] + list(cmd), timeout=BOX_SECONDS, env=env)
    finally:
        shutil.rmtree(str(d), ignore_errors=True)


def starts(site, pool, inst):
    """The line that says whether the sandbox of a session starts, for a pool of the cluster backend: one start with
    `true` as the command. When it does not, bubblewrap's own last words are in the line."""
    rc, out, err = boxed(pool, inst, ['true'])
    if rc == 0:
        return 'ok', ('the sandbox of a session starts on this machine (node/box.sh of the install, bubblewrap %s, models %s); the nodes '
                      'start the same one' % (site.bwrap, site.models_mode))
    return 'NOT OK', ('the sandbox of a session does not start (node/box.sh of the install, bubblewrap %s, models %s): %s. What to do: %s. '
                      'The sessions of a cluster start it on the nodes: if only this machine gives no user namespaces, run `check` in a job '
                      'on a node (%s)' % (site.bwrap, site.models_mode, _last(err or out), box_fix(site), GUIDE))


def sandbox(site, pool, inst, tools, cards):
    """Ask inside the sandbox of the pool's install: {name: answer}, and what went wrong outside it (or '').
    cards: what CUDA_VISIBLE_DEVICES is for a task that has every GPU of the site (machine.visible), None for none."""
    rc, out, err = boxed(pool, inst, ['sh', 'probe.sh'], cards=cards, files=(
        ('probe.py', PROBE_PY), ('probe.sh', PROBE_SH.replace('@PY@', siteconf.BLENDER_PY).replace('@TOOLS@', ' '.join(tools))),
        ('probe.paths', '%s\n%s\n' % (os.path.realpath(site.home), os.path.realpath(str(pool))))))
    got = {}
    for line in out.splitlines():
        m = re.match(r'C2V (\w+) ?(.*)$', line)
        if m:
            got.setdefault(m.group(1), m.group(2).strip())
    return got, '' if got else _last(err or out)


def recorded(inst):
    """The recorded runs of the examples (RECORDED of the install): a list of entries, [] when the file is not there."""
    try:
        return [r for r in json.loads((Path(inst) / RECORDED).read_text()).get('runs', []) if isinstance(r, dict)]
    except (OSError, ValueError, AttributeError):
        return []


def nearest(runs, example, backend, mode):
    """The recorded run of an example to go by, and whether it is one of this backend and mode: the first that
    agrees in both, else in the mode, else in the backend, else the first. (None, False) without any."""
    runs = [r for r in runs if r.get('example') == example]
    for want in ((backend, mode), (None, mode), (backend, None), (None, None)):
        for r in runs:
            if want[0] in (None, r.get('backend')) and want[1] in (None, r.get('models')):
                return r, want == (backend, mode)
    return None, False


def _where(r):
    m = r.get('machine') or {}
    return 'backend %s, models %s, %s x %s, commit %s, %s' % (r.get('backend'), r.get('models'), m.get('gpus'), m.get('gpu'), r.get('commit'), r.get('date'))


def unusable(text):
    """The line for a machine that node/machine.py cannot use as the site file asks (machine.MachineError): its own
    sentence, and what to do."""
    why = text.split('c2v machine: ', 1)[-1].rstrip('.')
    if why.startswith('`local.'):
        todo = ('put the key right in site.json (`nvidia-smi` shows the index and the UUID of each card), then make a new pool: a pool '
                'keeps the site file it was made with')
    elif why.startswith('`nvidia-smi`'):
        todo = ('install the NVIDIA driver until `nvidia-smi` lists the card; every frame is rendered with Cycles on CUDA, and nothing is '
                'rendered without a card')
    elif why.startswith('the benchmark'):
        todo = ('Blender 4.5 must render on that card with CUDA: the lines about Blender and the sandbox below say what is found here; put '
                'it right and run `check` again')
    else:
        todo = 'put right what the sentence names and run `check` again'
    return 'NOT OK', 'machine: %s. What to do: %s (%s)' % (why, todo, GUIDE)


def cache_place(site):
    """The GPU compute cache of the render workers, <blender.gpu_cache>/ComputeCache, of which every session starts
    with a copy: (the folder, None) when it is there or can be made, else (the folder, the line that says why not).
    The benchmark of machine.refresh makes it and fills it; no other program makes it."""
    warm = Path(site.gpu_cache) / 'ComputeCache'
    near = warm
    while not near.exists() and near != near.parent:
        near = near.parent
    if near.is_dir() and (near == warm or os.access(str(near), os.W_OK | os.X_OK)):
        return warm, None
    return warm, ('NOT OK', 'GPU compute cache: %s is not there and cannot be made (%s is %s). What to do: name a folder that you may write '
                            'in `blender.gpu_cache` of site.json (%s)' % (warm, near, 'no folder' if not near.is_dir() else 'not writable for you', GUIDE))


def measured(facts, rec):
    """The measured machine in lines: the sentences of machine.verdicts (a warning of theirs is a note here: nothing
    in them stops a start), and for a card with less memory than the cards of the recorded run rec the note that
    says what is not verified."""
    out = [('ok' if level == 'ok' else 'note', 'machine: ' + text) for level, text in machine.verdicts(facts)]
    peak, had = (rec or {}).get('gpu_memory_peak_mib') or {}, ((rec or {}).get('machine') or {}).get('gpu_memory_mib')
    for g in facts['gpus']:
        if had and g['total_mb'] < had:
            out.append(('note', 'GPU %d, memory: not verified. This card has %s MiB; every recorded run had cards of %s MiB. There the GPU '
                                'that held the sessions peaked at %s MiB, one Blender process held up to %s MiB and a GPU that only '
                                'rendered frames %s MiB (%s). On one card sessions and frames share its memory: %s'
                                % (g['index'], _n(g['total_mb']), _n(had), _n(peak.get('sessions_gpu', 0)), _n(peak.get('one_process', 0)),
                                   _n(peak.get('render_gpu', 0)), _where(rec), HARDWARE)))
    return out


def inside(site, pool, inst, cards):
    """What a session and a render will find: asked once, inside the sandbox of the pool's install. cards: what
    CUDA_VISIBLE_DEVICES is for a task that has every GPU of the site; None when the machine could not be measured."""
    tools = uses(site)
    got, broke = sandbox(site, pool, inst, tools, cards)
    if not got:
        return [('NOT OK', 'the sandbox does not start (bubblewrap %s, node/box.sh): %s. What to do: %s (%s). Blender, ffmpeg and the CLI '
                           'were not looked at' % (site.bwrap, broke, box_fix(site), GUIDE))]
    out = [('ok', 'the sandbox starts (bubblewrap %s)' % site.bwrap)]
    lib, at = shown(site, pool, inst), len(out)
    hidden = got.get('homes', '').split() == [siteconf.USER] and got.get('realhome', '0') == '0'
    out.append(('ok' if hidden else 'NOT OK',
                'inside the sandbox /home holds only the session\'s own home and your home %s is not visible' % site.home if hidden else
                'inside the sandbox more than the session\'s home is visible (under /home: %s; entries of %s: %s). What to do: do not '
                'start a run; say so to whoever keeps this tree' % (got.get('homes'), site.home, got.get('realhome'))))
    seen = got.get('pool', '0') != '0'
    out.append(('NOT OK' if seen else 'ok',
                'the pool %s can be seen from inside the sandbox: a session could read the login copies the other sessions of the '
                'pool work with. What to do: make the pool below your home (the sandbox hides all of /home and the folder `home` of '
                'site.json), or name a folder above it in `box.hide` of site.json; then make a new pool (%s)' % (pool, GUIDE) if seen else
                'the pool cannot be seen from inside the sandbox (a session reaches only its own folder of it)'))
    if lib['relative'] or lib['bares']:             # the two sentences above are about a home and a pool that the library does not show
        out[at:] = [row for row in out[at:] if row[0] != 'ok'] + [('note', (
            'that your home %s and the pool cannot be seen from inside the sandbox is not said here: %s (the line about the library above)'
            % (site.home, '%s of this shell is a relative path, and a session reads it from another folder than this check' % BOX_KEPT
               if lib['relative'] else 'with %s as its library a session could read as ~/assets what the sandbox hides' % lib['folder'])))]
    m = re.match(r'Blender (\d+)\.(\d+)(\S*)(.*)$', got.get('blender', ''))
    if m and (m.group(1), m.group(2)) == ('4', '5'):
        out.append(('ok', 'Blender %s.%s%s%s at %s' % (m.group(1), m.group(2), m.group(3), m.group(4).rstrip(), site.blender)))
    else:
        out.append(('NOT OK', 'Blender 4.5 LTS is not at `blender.dir` (%s): %s. What to do: unpack Blender 4.5 LTS for Linux and name the '
                              'folder that holds the program `blender` and the folder `4.5/` (%s)'
                              % (site.blender, 'found ' + got['blender'] if m else 'the program said "%s"' % got.get('blender', ''), GUIDE)))
    if re.match(r'\d+\.\d+', got.get('numpy', '')):
        out.append(('ok', "Blender's own Python (%s) has numpy %s" % (siteconf.BLENDER_PY, got['numpy'])))
    else:
        out.append(('NOT OK', "Blender's own Python (%s in `blender.dir`) does not run or has no numpy: %s. What to do: use the Blender "
                              "4.5 LTS archive of blender.org as it is unpacked (%s)" % (siteconf.BLENDER_PY, got.get('numpy') or 'no answer', GUIDE)))
    if cards is None:
        out.append(('note', 'Cycles and its CUDA devices were not looked at: no GPU could be handed to the sandbox (the line about the '
                            'machine above)'))
    elif got.get('cuda'):
        out.append(('ok', 'Cycles finds %d CUDA device%s: %s' % (len(got['cuda'].split(' | ')), '' if ' | ' not in got['cuda'] else 's', got['cuda'])))
    else:
        out.append(('NOT OK', 'Cycles finds no CUDA device inside the sandbox (%s). What to do: `nvidia-smi` must list the card for this '
                              'user, and the driver must be one that Blender 4.5 takes for CUDA; nothing is rendered without it (%s)'
                              % (got.get('nocuda') or 'Blender gave no answer', GUIDE)))
    if got.get('ffmpeg', '').startswith('ffmpeg version'):
        out.append(('ok', '%s (%s)' % (' '.join(got['ffmpeg'].split()[:3]), site.ffmpeg)))
    else:
        out.append(('NOT OK', 'ffmpeg does not run inside the sandbox (`tools.ffmpeg`: %s): %s. What to do: name one static ffmpeg '
                              'program in `tools.ffmpeg` of site.json (%s)' % (site.ffmpeg, got.get('ffmpeg') or 'no answer', GUIDE)))
    for t in tools:
        said = got.get(t, '')
        good = said.startswith('rc=0 ') and len(said) > 5
        out.append(('ok' if good else 'NOT OK',
                    'the %s CLI runs inside the sandbox: %s' % (t, said[5:]) if good else
                    'the %s CLI does not run inside the sandbox (%s): %s. What to do: install it and name it in `%s` of site.json (%s)'
                    % (t, needs.program(t, site)['path'], said or 'no answer', needs.program(t, site)['key'], GUIDE)))
    return out


def against(pool, rec, facts, warm):
    """Part 3: what this machine has, against what the recorded run rec wrote and the machine it ran on had.
    facts: the measured machine (None: it could not be measured); warm: the GPU compute cache of the site."""
    out = []
    if warm.is_dir():
        out.append(('ok', 'GPU compute cache: %s is there; every session starts with a copy of it' % warm))
    elif facts is None:
        out.append(('note', 'GPU compute cache: %s is not there yet; the benchmark of `check` makes it and fills it once the machine can be '
                            'measured' % warm))
    free = shutil.disk_usage(str(pool)).free / 1e9
    wrote = (rec or {}).get('disk_gb')
    if wrote and free < wrote:
        out.append(('NOT OK', 'disk: %.1f GB free where the pool is (%s); the recorded run wrote %.1f GB into its pool (%s). What to do: '
                              'free space, or make the pool on a larger disk' % (free, pool, wrote, _where(rec))))
    else:
        out.append(('ok', 'disk: %.1f GB free where the pool is%s' % (free, ' (the recorded run of the minimal example wrote %.1f GB into its pool)' % wrote
                                                                      if wrote else ' (no recorded run says how much a run writes)')))
    had = (rec or {}).get('machine') or {}
    ram, n = ((facts.get('ram_mb') or 0) / 1024.0, facts.get('cpu_threads') or 0) if facts else (0, 0)
    used = (rec or {}).get('ram_peak_gb')
    if ram and used and ram < used:
        out.append(('note', 'RAM: %.0f GB; the recorded run used %.0f GB at its peak: not verified with less (%s)' % (ram, used, HARDWARE)))
    elif ram and not used and had.get('ram_gb') and ram < had['ram_gb']:
        out.append(('note', 'RAM: %.0f GB. Not verified: the machine of the recorded run had %s GB for %s GPUs, and how much of it the run '
                            'used was not recorded (%s)' % (ram, had['ram_gb'], had.get('gpus'), HARDWARE)))
    if n and had.get('cpus') and n < had['cpus']:
        out.append(('note', 'CPUs: %d. Not verified: the machine of the recorded run had %s CPUs for %s GPUs, and its CPU load was not '
                            'recorded (%s)' % (n, had['cpus'], had.get('gpus'), HARDWARE)))
    return out


def this_machine(site, pool, inst, rec):
    """Parts 2 and 3, line by line: this machine, and this machine against the machine of the recorded run rec
    (None: no record)."""
    kind, arch = platform.system(), platform.machine()
    yield ('ok' if kind == 'Linux' else 'NOT OK',
           '%s %s on %s' % (kind, platform.release(), arch) if kind == 'Linux' else
           'this is %s: the sandbox is bubblewrap and the tree runs on Linux only. What to do: use a Linux machine (%s)' % (kind, GUIDE))
    if arch != 'x86_64':
        yield 'note', 'not verified: every recorded run was made on x86_64, this machine is %s (%s)' % (arch, HARDWARE)
    warm, bad = cache_place(site)
    facts = None
    if bad:
        yield bad
        yield 'note', 'machine: not measured: the benchmark keeps the render kernels of the GPU in that folder'
    else:
        try:
            known = machine.read(pool)
        except machine.MachineError:
            known = None
        if known is None:
            yield ('note', 'machine: this pool has no measurement of the machine yet. `check` now renders a benchmark picture on each GPU '
                           'of `local.gpus` and keeps the result as %s/%s. On a new machine Blender builds the render kernels of the GPU '
                           'first: that takes minutes, once (%s)' % (pool, machine.FILE, HARDWARE))
        try:
            facts = machine.refresh(pool, site.flat)
        except machine.MachineError as exc:
            yield unusable(str(exc))
        except OSError as exc:
            yield ('NOT OK', 'machine: it could not be measured (%s: %s). What to do: put right what the sentence names and run `check` '
                             'again (%s)' % (type(exc).__name__, exc, GUIDE))
        else:
            for line in measured(facts, rec):
                yield line
    for line in inside(site, pool, inst, machine.visible(facts, [g['index'] for g in facts['gpus']]) if facts else None):
        yield line
    for line in against(pool, rec, facts, warm):
        yield line


def use(r):
    """One recorded run in words: what it used."""
    s, tok, hours = r.get('sessions') or {}, r.get('codex_tokens') or {}, r.get('gpu_hours') or {}
    parts = ['%.0f minutes' % r['wall_minutes']] if r.get('wall_minutes') else []
    who = ['%d %s sessions' % (s[k], k.capitalize()) for k in ('codex', 'claude') if s.get(k)]
    if who:
        parts.append(' and '.join(who) + (' (%d at once at most)' % s['at_once'] if s.get('at_once') else ''))
    if tok.get('input'):
        parts.append('%.1f M Codex input tokens (%.1f M of them cached), %.2f M output'
                     % (tok['input'] / 1e6, tok.get('cached_input', 0) / 1e6, tok.get('output', 0) / 1e6))
    if r.get('claude_dollars') is not None and s.get('claude'):
        parts.append('%.2f dollars of Claude sessions as their logs state it' % r['claude_dollars'])
    if hours.get('held'):
        parts.append('%.1f GPU hours held, %.2f of them rendering frames' % (hours['held'], hours.get('rendering', 0)))
    return '; '.join(parts)


def table(runs):
    """The recorded runs as the lines of a table for people, one column a run: what docs/HARDWARE.md shows between
    its two marks (tests/more/port_pe_docs.py holds the page to this). A field a run did not record says so."""
    def cell(r, name):
        m, s, tok = r.get('machine') or {}, r.get('sessions') or {}, r.get('codex_tokens') or {}
        hours, peak = r.get('gpu_hours') or {}, r.get('gpu_memory_peak_mib') or {}
        try:
            return {
                'Example': lambda: str(r['example']),
                'Backend, models': lambda: '%s, %s' % (r['backend'], r['models']),
                'Machine': lambda: '%s x %s (%s MiB each), %s CPUs, %s GB RAM' % (m['gpus'], m['gpu'], _n(m['gpu_memory_mib']), m['cpus'], m['ram_gb']),
                'Delivered': lambda: 'yes' if r['delivered'] else 'no',
                'Wall time': lambda: '%.0f minutes' % r['wall_minutes'],
                'Sessions': lambda: '%s; %d at once at most' % (', '.join('%d %s' % (s[k], k.capitalize()) for k in ('codex', 'claude') if s.get(k)), s['at_once']),
                'Codex tokens': lambda: ('%.1f M input, %.1f M of them cached; %.2f M output' % (tok['input'] / 1e6, tok['cached_input'] / 1e6, tok['output'] / 1e6)
                                         if s.get('codex') else 'no Codex session'),
                'Claude sessions': lambda: '%.2f dollars, as their logs state it' % r['claude_dollars'] if s.get('claude') else 'no Claude session',
                'GPU hours': lambda: '%.1f held, %.2f of them rendering frames' % (hours['held'], hours['rendering']),
                'GPU memory, peak': lambda: ('%s MiB on the GPU that held the sessions; %s MiB on a GPU that only rendered; %s MiB in one Blender process'
                                             % (_n(peak['sessions_gpu']), _n(peak['render_gpu']), _n(peak['one_process']))),
                'Disk': lambda: '%.1f GB written into the pool' % r['disk_gb'],
                'Tree': lambda: 'commit %s, %s' % (r['commit'], r['date']),
                'Source': lambda: str(r['source']),
            }[name]()
        except (KeyError, TypeError, ValueError):
            return 'not recorded'
    names = ('Example', 'Backend, models', 'Machine', 'Delivered', 'Wall time', 'Sessions', 'Codex tokens', 'Claude sessions', 'GPU hours',
             'GPU memory, peak', 'Disk', 'Tree', 'Source')
    out = ['| | %s |' % ' | '.join('Run %d' % (i + 1) for i in range(len(runs))), '|---|%s' % ('---|' * len(runs))]
    return out + ['| %s | %s |' % (name, ' | '.join(cell(r, name) for r in runs)) for name in names]


def was(run):
    """(backend, models mode) a run was made as: its own record (RUN/stamp.json, siteconf.made), never the site.
    A run without the record was made by slurm and both."""
    made = siteconf.made(run)
    return made.get('backend', siteconf.BACKENDS[0]), made.get('models', siteconf.MODES[0])


def status(pool):
    """What `tools/launch.sh POOL status` says first: the backend and the models mode of the pool's site when it chose
    one, and each run that was made as something else than the cluster path. '' when there is nothing to say."""
    out = []
    made = siteconf.stamp()
    if made:
        out.append('backend %s, models %s' % (made['backend'], made['models']))
    for name in listed(pool):
        try:
            mine = siteconf.made(name)
        except (OSError, ValueError) as exc:
            out.append('run %s: %s' % (Path(name).name, _last(str(exc))))
            continue
        if mine and mine != made:
            out.append('run %s was made as backend %s, models %s' % (Path(name).name, mine['backend'], mine['models']))
    return ''.join(x + '\n' for x in out)


def listed(pool):
    """The runs of a pool, as the folders POOL/runs.txt names."""
    f = Path(pool) / 'runs.txt'
    return [x for x in f.read_text().split('\n') if x.strip()] if f.exists() else []


def expected(site, pool, inst, runs):
    """Part 4: for each run of the pool, what it is expected to use."""
    out = []
    names = listed(pool)
    if not names:
        out.append(('note', 'no run in this pool yet: `check` says what a run is expected to use once `scene` has made it'))
    for name in names:
        run = Path(name)
        try:
            cfg = json.loads((run / 'config.json').read_text())
            backend, mode = was(run)
        except (OSError, ValueError) as exc:
            out.append(('NOT OK', 'run %s cannot be read: %s. What to do: a run is made by `scene` or `film` and is not changed by hand; '
                                  'make it again under a new name' % (run.name, _last(str(exc)))))
            continue
        for said in needs.refusals(cfg, mode):          # the sentences with which mkrun.py refuses to make such a run
            out.append(('NOT OK', 'run %s: %s. What to do: a run is not changed by hand; make it again under a new name from a config '
                                  'that says one thing' % (run.name, said)))
        out += [('note', 'run %s: %s' % (run.name, said)) for said in needs.effort_notes(cfg, mode, site)]
        # The run is held against the examples without the keys mkrun.py writes into a config by itself (WRITTEN). The
        # two that the stamp also holds are left out only where they say what the run's own stamp says (was), or name
        # nothing (null): that is what mkrun.py writes. A config whose `backend` or `models` is not its stamp's (the
        # stamp is gone, or is another run's) keeps the key, so the run is no example's and nothing is said of its
        # use: no recorded run of another backend or mode is taken for the estimate of it.
        own = dict(backend=backend, models=mode)
        plain = dict((k, v) for k, v in cfg.items() if k not in WRITTEN or (v is not None and v != own.get(k, v)))
        example = None
        for ex, rel in EXAMPLES.items():
            try:
                if json.loads((Path(inst) / rel).read_text().replace('@INSTALL@', str(Path(inst).resolve()))) == plain:
                    example = ex
            except (OSError, ValueError):
                pass
        rec, same = nearest(runs, example, backend, mode) if example else (None, False)
        if rec is None:
            out.append(('note', 'run %s: no run of this config is recorded, so nothing is said of its use here. `python3 %s/trials/estimate.py '
                                '%s/config.json` scales a measured scene of an earlier round to the config: a number to decide a start '
                                'with, not a forecast' % (run.name, inst, run)))
            continue
        out.append(('note', 'run %s is the %s example. Expected use, an estimate from one recorded run of it (%s; %s): %s. No limit is set '
                            'by this: what bounds a run is in examples/README.md, "What bounds the cost"'
                            % (run.name, example, _where(rec), rec.get('source'), use(rec))))
        if not same:
            out.append(('note', 'run %s was made as backend %s, models %s: no run of that kind is recorded yet, so the numbers above are '
                                'of another backend or mode and are not a forecast for this machine (%s lists what was measured)'
                                % (run.name, backend, mode, HARDWARE)))
        for t in needs.tools(mode) if rec.get('wall_minutes') else ():
            if t not in uses(site):
                continue                                # the site has no such tool: the run cannot be started here, and mkrun.py says so
            l = needs.login(t, site)
            if l['logged_in'] and l['enough'] and not needs.login(t, site, need=rec['wall_minutes'])['enough']:
                out.append(('note', 'run %s: the %s login lasts %.0f more minutes; the recorded run of this example took %.0f minutes. Log '
                                    'in again first (`%s`), or the sessions of the run stop behind a hold when the login ends and wait '
                                    'there until it is renewed on this machine (%s)'
                                    % (run.name, l['name'], l['minutes'], rec['wall_minutes'], needs.LOG_IN[t], GUIDE)))
    return out


def waived(run):
    """The checks the profile of a run leaves off, in the lines `scene` and `film` printed when they made it."""
    try:
        record = json.loads((Path(run) / 'preflight.json').read_text())
        import profiles                              # the scheduler's modules: loaded only for a run that has such a record
        return profiles.lines(record)
    except (OSError, ValueError, KeyError, TypeError, AttributeError):
        return []


def uses(site):
    """The model tools the mode of this pool's site starts, as names: 'codex', 'claude' (needs.tools)."""
    return needs.tools(site.models_mode)


def first(site):
    """See the top of this file. The login is looked at by needs.login: what is read of it is whether it is there,
    what kind it is and when it ends, and nothing of it is in a line."""
    made = siteconf.stamp()
    mode = site.models_mode
    out = [('note', 'backend %s, models %s (the site file of this pool: %s; %s)' % (made['backend'], made['models'], site.path, GUIDE))]
    for t in needs.of(mode, site=site)['unused']:
        out.append(('note', 'models %s: no session of %s is started, so its program and its login are not looked at' % (mode, needs.NAME[t])))
    if len(uses(site)) == 1:
        out.append(('note', 'models %s: the seats that judge and review are sessions of the model that writes. The records of a run say so '
                            '(`judged_by`): it is one model\'s opinion, not the agreement of two (%s)' % (mode, HARDWARE)))
    if needs.shell_note():
        out.append(('note', needs.shell_note()))
    for t in uses(site):
        p, l = needs.program(t, site), needs.login(t, site)
        out.append(('ok', '%s: %s' % (p['name'], p['path'])) if p['found'] else
                   ('NOT OK', '%s is not found: %s. What to do: install it and name it in `%s` of site.json (%s)' % (p['name'], p['why'], p['key'], GUIDE)))
        if l['logged_in'] and l['enough']:
            out.append(('ok', '%s login: the login of a subscription%s, valid for %.1f more hours (a start asks for %.0f)'
                              % (l['name'], ' (plan %s)' % l['plan'] if l['plan'] else '', l['minutes'] / 60, needs.LASTS[t] / 60)))
        else:
            out.append(('NOT OK', '%s login (`%s` of site.json): %s. What to do: %s (%s)' % (l['name'], l['key'], l['why'], l['fix'], GUIDE)))
    out.append(('note', 'your account: %s (%s)' % (needs.EXTRA_USAGE, GUIDE)))
    return out


def switch(site):
    """The connector switch (`no_connectors`) of a run that is made now on this site with a config that does not
    name the key: one note, or none. The state and the reason are the answer of the one function that decides
    them for a run not made yet (siteconf.connectors_new, which pool/mkrun.py asks too), in its words; nothing is
    decided here. No line where that function gives no reason: nothing chose the switch (a site of the cluster
    path with both tools that does not name `models.no_connectors`). No line in a tree whose site reader has no
    such function: that tree has no switch. A pool that starts no session of Claude Code is told that the switch
    has nothing to act on there, without the name of that tool: such a pool is asked for nothing of it. What
    Claude Code does with the name a session is started with is not said: no check of this module can see it."""
    ask = getattr(siteconf, 'connectors_new', None)
    if ask is None:
        return []
    _, on, why = ask()
    if why is None:
        return []
    idle = '' if 'claude' in uses(site) else '. With models %s the switch has nothing to act on' % site.models_mode
    return [('note', 'a run made here now, with a config that does not name the key: the connector switch (`no_connectors`) is %s: %s%s (%s)'
                     % ('on' if on else 'off', why, idle, GUIDE))]


# What to do when a line of the check itself says NOT OK: the line's first words -> the advice.
ADVICE = (
    ('install ', "the programs of the pool's install are not the ones frozen at `init`: make a new pool from the committed checkout "
                 "(`tools/launch.sh NEWPOOL init`)"),
    ('site file ', 'a pool keeps the site file it was made with: put the file back as it was, or make a new pool with the changed one'),
    ('home:', 'free space in the folder `home` of site.json: `check` refuses a start under 1 GB'),
    ('library of external material', 'make the folder, it may stay empty: `mkdir -p` with the path this line names'),
    ('Blender:', 'unpack Blender 4.5 LTS for Linux and name its folder (the one that holds the program `blender`) in `blender.dir` of site.json'),
    ('owner notes tool:', 'name a program that exists in `tools.notes` of site.json, or leave the value empty'),
)


# The lines of the check itself that first() answers: the logins and the programs of the two model tools, said
# there for the tools of the pool's mode and for no other. The first words of each.
ANSWERED = ('Codex login', 'Claude login', 'Codex CLI: ', 'Claude Code: ')


def tell(say, rows):
    """Print lines of this module: a note as the check prints its notes, a verdict through the check's `say`. Each
    line is out before the next is worked on: the measurement of a machine can take minutes."""
    for verdict, text in rows:
        if verdict == 'note':
            print('note  ', text)
        else:
            say(verdict == 'ok', text)
        sys.stdout.flush()


def chosen(say, site, pool, inst):
    """`say` of the check, for a pool that made one of the two choices (pool, inst: the pool and its install). See
    the top of this file. The check's own code runs as it always does; what changes is what is said of it. `plain`
    of the answer is the `say` it got."""
    tell(say, first(site))
    tell(say, switch(site))

    def told(good, text):
        if text.startswith(ANSWERED):
            return
        if text.startswith('home: '):
            text = home_text(site, text)
        if text.startswith(LIBRARY):
            good, text = library(good, text, shown(site, pool, inst))
        say(good, text)
        if not good and 'What to do: ' not in text:
            for begins, what in ADVICE:
                if text.startswith(begins):
                    print('note  ', '  What to do: %s (%s)' % (what, GUIDE))
                    break
    told.plain = say
    return told


LIBRARY = 'library of external material as the sandbox will see it: '


def _holds(folder, place):
    """Whether `place` is `folder` or lies below it (two paths with every link followed)."""
    return place == folder or place.startswith(folder.rstrip('/') + '/')


def guarded(site, pool):
    """What no session of this pool may read, each with every link followed: [(words, folder)]. The real home
    (`home` of the site file), the folder of each login the site file names (`logins.codex`, `logins.claude`: the
    folder that holds the name, and, when the file is a link, the folder the real file lies in), and the pool,
    whose folders hold the copies of the login the sessions work with. No login is opened for this: a path is
    followed, nothing is read."""
    out = [('your home', os.path.realpath(site.home))]
    for t in sorted(siteconf.TOOL_KEYS):
        f = site.flat.get('logins.' + t)
        if f:
            out.append(('the folder of the %s login (`logins.%s` of site.json)' % (needs.NAME[t], t), os.path.realpath(os.path.dirname(os.path.expanduser(f)))))
            real = os.path.dirname(os.path.realpath(os.path.expanduser(f)))      # the file may be a link: the folder the real one lies in
            if real != out[-1][1]:
                out.append(('the folder the %s login is a link into (`logins.%s` of site.json)' % (needs.NAME[t], t), real))
    return out + [('the pool', os.path.realpath(str(pool)))]


def hidden(site):
    """The folders the site file tells the sandbox to hide (`box.hide`), each with every link followed: [(words,
    folder)]. A library that is such a folder or holds one would show what the site hides; a library inside one is
    the usual place of a library on a cluster and bares nothing."""
    return [('a hidden folder (`box.hide` of site.json)', os.path.realpath(h)) for h in site.hide]


def shown(site, pool, inst):
    """The library of external material a session of this pool is shown as ~/assets, as node/box.sh takes it:
    BOX_ASSETS of its environment, else the folder beside the install. For this check that is BOX_ASSETS of this
    shell; a session has the value of the shell that started `supply`. dict:
        named     whether BOX_ASSETS of this shell names it; name: that value as it was typed ('' when not set)
        relative  whether that name is a relative path: this check reads it from its own folder, a session from the
                  folder of its worker, so nothing said here of the folder is known of a session
        folder    the folder, with every link followed, as node/box.sh follows them
        bares     what a session could read there and must not, in words: the folder is or holds the real home, the
                  folder of a login or the pool (guarded) or a folder of `box.hide` (hidden), or lies inside the
                  pool. [] when it bares nothing. A place inside one that is named already is not named again
        within    whether the folder lies inside the real home and bares nothing: the person's choice."""
    named = os.environ.get('BOX_ASSETS') or ''          # BOX_KEPT, by its name: docs/CONFIG.md lists who reads it
    folder = os.path.realpath(named or os.path.join(str(inst), '..', '..', 'assets'))
    bares, said = [], []
    for what, place in guarded(site, pool) + hidden(site):
        if any(_holds(p, place) for p in said):
            continue
        if place == folder:
            bares.append('is ' + what)
        elif _holds(folder, place):
            bares.append('holds %s %s' % (what, place))
        elif what == 'the pool' and _holds(place, folder):
            bares.append('lies inside the pool %s' % place)
        else:
            continue
        said.append(place)
    home = os.path.realpath(site.home)
    return dict(named=bool(named), name=named, relative=bool(named) and not os.path.isabs(named), folder=folder, bares=bares,
                within=not bares and folder != home and _holds(home, folder))


def library(good, said, lib):
    """The check's sentence about the library of external material (`said`: the folder beside the install; lib:
    shown()), for a pool that made one of the two choices: the folder the sandbox of this check and of a session
    shows as ~/assets, and where its name came from. NOT OK, each with what to do: a relative BOX_ASSETS; a
    BOX_ASSETS that is no folder; a folder that would show a session the real home, a login or the pool (node/box.sh
    shows whatever folder it is given, so it is refused here, for safety). A folder inside the home is said as
    what it is. (verdict, text)"""
    hands = 'a session gets the value of the shell that starts `supply`'
    unset = 'unset %s to use the folder beside the install' % BOX_KEPT
    if lib['relative']:
        return False, ('%s%s of this shell is the relative path %s: this check reads it as %s, a session reads it from the folder of its '
                       'worker. What to do: give an absolute path, or %s; %s' % (LIBRARY, BOX_KEPT, lib['name'], lib['folder'], unset, hands))
    source = 'from %s of this shell' % BOX_KEPT if lib['named'] else 'the folder beside the install'
    if lib['named'] and not os.path.isdir(lib['folder']):
        return False, ('%s%s, %s, is no folder: the sandbox shows no library. What to do: name a folder, or %s; %s'
                       % (LIBRARY, lib['folder'], source, unset, hands))
    if lib['bares']:
        return False, ('%s%s, %s, %s: every session could read it as ~/assets, and the sandbox is there to hide it. What to do: %s; %s'
                       % (LIBRARY, lib['folder'], source, ' and '.join(lib['bares']),
                          'name a folder that holds the material and nothing else (it may lie inside your home), or ' + unset if lib['named'] else
                          'make the folder beside the install a folder of its own, not a link to one of these', hands))
    inside = '; it lies inside your home: a session can read that folder and nothing above it' if lib['within'] else ''
    if not lib['named']:
        return good, '%s, the folder beside the install (this shell has no %s; %s)%s' % (said, BOX_KEPT, hands, inside)
    return True, '%s%s, from %s of this shell; %s%s' % (LIBRARY, lib['folder'], BOX_KEPT, hands, inside)


def home_text(site, said):
    """The check's sentence about the home's free space (`said`: "home: N GB free (under 1 GB this check says NOT
    OK; a node that runs writes an alarm and goes on)"), for a pool that made one of the two choices: the same
    number, the folder, and what really happens under 1 GB. A node only writes an alarm; it is `check` that refuses."""
    return ('%s in %s (`check` refuses a start under 1 GB; a worker that runs writes an alarm under 1 GB and goes on)'
            % (said.split(' (')[0], site.home))


def lines(site, pool, inst):
    """See the top of this file. The lines come one at a time, each when it is known."""
    if not siteconf.stamp():
        return
    for name in listed(pool):
        said = waived(name)
        for line in [('note', 'run %s: %s' % (Path(name).name, said[0]))] + [('note', '  ' + x) for x in said[1:]] if said else []:
            yield line
    runs = recorded(inst)
    if site.backend == 'local':
        rec, _ = nearest(runs, 'minimal', site.backend, site.models_mode)
        for line in this_machine(site, pool, inst, rec):
            yield line
    else:
        yield starts(site, pool, inst)
    for line in expected(site, pool, inst, runs):
        yield line
