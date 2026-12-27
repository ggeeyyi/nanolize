# Copyright (c) 2026 NVIDIA CORPORATION & AFFILIATES. All rights reserved.
# SPDX-License-Identifier: Apache-2.0

"""`tools/launch.sh POOL check` and `status` on a pool that is one machine or one model tool (pool/precheck.py), and
that every other pool hears what it always heard.

The machine is a stand-in: a site file of made-up values (_site_made.py), an nvidia-smi that reads its rows from a
file, a bubblewrap that lays the view the box asks for below a folder and runs the command there (and, like the
real one, refuses a view whose source is not there; an option it does not know ends it with an error, so a new
option of node/box.sh cannot pass unseen), programs named blender, ffmpeg, codex and claude that only
say a version, a Blender that answers the benchmark of node/machine.py from a file, and logins that hold no
secret. The pool, its frozen install, the runs, node/box.sh and node/machine.py are the tree's own. No node, no
session, no Blender, no model. tests/more/port_pe_box.py asks the same of a real bubblewrap.

The key `local.gpus`. node/machine.py reads it from the site's keys, and the site reader takes a key of the group
`local` only when it is in siteconf.LOCAL. Where the tree under test does not have it there yet (the branch that
adds it is not in this one), this test adds that one line to the copy of the tree it makes its pools from, and
says so in its last line. On a tree that has it nothing is added. That is done only in a tree without the
backend of one machine (no pool/local.py): a tree that has the backend and lacks the key FAILS here, with the
name of the key, so that this help cannot hide a fault of a join. A key the site reader demands of a local site
(`local.state`) is given when the reader knows it.

1. With no choice in the site file, and with `backend: slurm` and `models.mode: both` written out, `check` prints
   the lines of v0.1.0, in their order, and nothing else, with its exit code; `status` begins as it did and
   starts the processes it started and no other, unless a run of the pool has a record of its own (RUN/stamp.json).
   Neither nvidia-smi nor bubblewrap nor a benchmark is started.
2. `backend: local` with `models.mode: codex`, in a site file that has no key of Claude Code: the first line names
   both choices, the next ones say what one model tool means (no session of the other, and the seats that judge
   are of the model that writes); the program and the login of the Codex CLI are looked at (common/needs.py) and
   nothing of Claude Code; a variable of the shell that names a key or another service is said in the one line
   of needs.shell_note and nothing of its value or its length is printed; what the harness cannot see of the
   account is said in the one sentence of needs.EXTRA_USAGE; the machine is measured by node/machine.py and its
   sentences are printed (the first check of a pool says before it begins that it renders a benchmark and what
   that means on a new machine; the second keeps the benchmark and starts no Blender for it; POOL/machine.json
   holds the facts); the lines about the sandbox, the tools inside it and the disk follow; a NOT OK says what to
   do and makes the exit code 1; the home line does not say that a node stops taking sessions.
3. Each thing a start is known to fail on gives its own NOT OK: no driver, a GPU the site names and the machine
   lacks, a benchmark that does not render, a sandbox that does not start, a home or a pool that a session can
   see, another Blender, no numpy, no CUDA device, no ffmpeg, no CLI, a GPU cache folder that cannot be made, a
   disk smaller than what the recorded run wrote. Only the cards the site names are measured, and the sandbox is
   handed those. A card, a RAM or a CPU count below the recorded machine's is a note that says "not verified",
   never a verdict; a slower card is told its factor. An emptied GPU cache is filled again by the next check.
4. What a run is expected to use: a run made from examples/minimal/minimal.json gets the recorded run of
   examples/minimal/recorded.json with its source; what the run was made as is read from its own record
   (RUN/stamp.json), and when no run of that backend and mode is recorded the line says so; a run of another
   config gets no number; the checks a profile leaves off are repeated as `scene` printed them; a run whose keys
   contradict its mode gets the sentence mkrun.py refuses it with (needs.refusals), and a Codex-only run is told
   what is known of the effort words of its review seats (needs.effort_notes).
   A run is held against the example without the keys that pool/mkrun.py writes into a config by itself, and
   pool/precheck.py has ONE list of them (WRITTEN). For every run this test makes, the keys of its config that
   the config given to `scene` did not hold are all in that list: this is asked before anything is asked of
   `check`, so a key that mkrun.py writes and the list does not know fails there first. The list is held, by
   name, to be exactly `backend`, `models`, `no_connectors` (a pin: a tree whose mkrun.py writes none of them
   cannot say the names itself). With a name more, a run whose config holds that key would pass for the
   example's and be told its recorded use. So every key of a config that docs/CONFIG.md lists and the example
   does not hold is put by hand into a config that is otherwise the example's, and gets no number: ONE check
   over one folder made by hand for each key, and one for the example's own config, the control. A key that
   mkrun.py takes out of the config it is given is in no run it made; the line this part prints names it. The
   keys of the list are written into the config by hand, as a mkrun.py that writes them does (not every tree's
   mkrun.py does): a config that holds `backend` and `models` as the run's own stamp says, or `no_connectors`,
   gets the lines of the run without them, byte for byte. One changed value, one key less or one key more of
   the person's gets no number. A `backend` or a `models` that is not what the run's own stamp says (the stamp
   is gone, or says something else) is no key that mkrun.py wrote: that run is not held to be the example, and
   no recorded run of another backend or mode is told as its estimate. So a run "without a record of what it
   was made as" is made here by taking away its stamp AND the two keys of the stamp that mkrun.py of this tree
   wrote into its config.
5. One model tool on the cluster backend, in a site file without a key of the other tool: no line of the other
   tool, and the machine is not measured (no nvidia-smi, no benchmark; the estimate of a run still names the card
   of the machine it was recorded on). The sandbox of a session is started once, with `true`: the line says ok
   exactly when node/box.sh of the install, started the same way by this test, ends with 0, and else NOT OK with
   bubblewrap's last words and what to do. (Which of the two a Claude-only site gets is a fact of the tree's
   node/box.sh, not of the check: this test holds the check to it and prints which it was.) A bubblewrap that
   may not make user namespaces is said in its own words. A login that lasts as long as a start asks for and
   ends before the recorded run of the example would is a note, not a verdict.
6. Nothing of a login is printed, and the check leaves no folder behind in the pool.
7. The sandbox the check starts is the one a session of the pool gets. With BOX_RO, BOX_KIT, BOX_PROOF or
   C2V_ASSETS_ALLOWED set to a lie by the caller, each alone and all at once, node/box.sh gets the same words as
   without it and the check says the same lines (pool/precheck.py, BOX_NAMES; node/agent.py, launch, drops these
   four before it sets them for a task). The same with the name a Claude session is started with when the
   connector switch of its run is on (ENABLE_CLAUDEAI_MCP_SERVERS) and with the mark by which alone the sandbox
   hands that name in (C2V_NO_CONNECTORS) in the caller's shell: bubblewrap gets the same words. The mark acts
   only when it names the session home the sandbox was given; the home of a check is made at that moment under
   a name no caller knows beforehand, so the home of the check before, named as the mark, changes nothing
   either, and no check has the home of the check before. On a tree whose node/box.sh reads neither name the
   comparison of the words holds nothing more than the rows before it; that the home is a new one each time
   is held on every tree. BOX_ASSETS is handed on, as `supply` started from the same shell hands
   it to the sessions, and it is said: node/box.sh shows that folder as the library, the line about the library
   names it and says that the name is BOX_ASSETS of this shell, and nothing else changes; without it the line
   says that it is the folder beside the install; a name that is no folder is a NOT OK that says so.
   node/box.sh shows whatever folder it is given, so the check refuses a library that would show a session what
   the sandbox hides: a BOX_ASSETS that is the real home, a folder above the home and the pools, the pool, the
   root of the machine, a folder that holds the pool or lies inside it, the folder of the login or one above it,
   or a link to the home, is one NOT OK each that names the folder with every link followed and what it is or
   holds; the two sentences "your home is not visible" and "the pool cannot be seen" are then not said, and a
   note says why; every other line is the same. The same holds for the folder beside the install when it is a
   link to the home. A relative BOX_ASSETS is NOT OK ("give an absolute path"): this check and a session read
   it from different folders. A folder inside the home is ok, and the line says that a session can read that
   folder and nothing above it. A folder of `box.hide`, or one that holds it, is refused as well; a library
   inside a hidden folder is ok. A folder beside the home or beside the pool whose name only begins like theirs
   is ok and is not called inside. On a second pool the site file names its login through a link to a folder,
   the login file there is a link into another folder, and the pool is given through a link: the folder of the
   name (by its own path and by the link), the folder the real file lies in, and the pool by its real path are
   each refused. The function that lists what is guarded, handed that pool by its link, gives every place with
   its links followed (tools/launch.sh follows the links of POOL itself before it asks). A folder of `box.hide`
   that the site file names through a link is the real folder too: the function that lists what is hidden
   follows the link, and a library that is the real folder, the link to it, or a folder that holds it is told
   so (asked of the functions, with an absolute link: over such a name the real bubblewrap starts no sandbox).
   On a third pool the site file names a hidden folder through a relative link above it, a name over which the
   real bubblewrap does start: through `check`, a library that is that folder by its real path or by the site
   file's name, or the folder above it, is one NOT OK each and the two sentences are not said; a library inside
   it is ok.
8. A `check` that is killed (SIGKILL) while its sandbox runs leaves its folder below POOL/log: a work folder with
   the three files of the questions, an empty home, a cache; nothing of a login. The next `check` removes it. It
   also removes a folder check-* that is older than a start of the sandbox can last (of two folders of another
   machine, the one 16 minutes old goes and the one 14 minutes old stays: the guide says 15), and leaves one
   that may be of a `check` that runs: of this machine and this PID namespace with a process that lives, of
   another machine (also one whose PID namespace has this machine's number, as the first PID namespace of
   every Linux machine has, and whose process number names no process here: the name of the machine is what
   keeps it), of another PID namespace of this machine (its process number says nothing here), or young. Where
   the kernel does not say the PID namespace a process number proves nothing: asked of the function, a young
   folder of a process that is gone stays. Only a folder with a name a check makes is removed: a folder check-*
   of any other name, with a file in it and older than that, stays with its file. So does a folder named as an
   earlier tree named its own (check- and eight characters, one of them a date): a person's folder may have
   that name. So does a folder with `-` where a check's name has the machine: that part has letters, digits
   and `_` only.
9. The connector switch (`no_connectors`). Every Python process a `check` starts is counted here: how often it
   called siteconf.connectors_new, and whether it loaded pool/precheck.py. On every tree: the check of a pool
   without a choice loads no pool/precheck.py, and the check of a pool that chose loads it once. The rest needs
   a tree whose site reader decides the switch (siteconf.connectors_new); on a tree without it these rows are
   NOT MADE, and the last lines say so. A pool without a choice whose site file does not name
   `models.no_connectors` (left out, or null): the lines of v0.1.0 and nothing else, and the function is not
   called. A site of the cluster path with both tools that names the key, true or false: one line more, a
   note, the third of the output, that says on or off and why in the words that function gives for that site
   (asked in a process of its own); the function is called once, in the one Python process the check of such a
   pool always starts; every other line is the one of v0.1.0, the exit code is the same, and neither the
   machine nor the sandbox is looked at. A pool that chose says the same line once, straight after its line
   about the account: on where the site file names nothing (one machine; one model tool on the cluster
   backend), off where it says false. A pool that starts no session the switch acts on is told that it has
   nothing to act on; a pool of Claude Code alone is not told that.
   Last, a run is made on seven of these pools with the launcher's `scene` and a config that does not name the
   key, and one process starts on it as a scheduler does (lib.init of the pool's install; no session), so the
   run writes RUN/connectors.json. The note of the `check` before it and that record say the same on or off.
   Where nothing names the key the two give the same reason in the same words. Where the site file names it
   they are two sentences, each true of its moment, and the chain between them is held: the note gives the
   reason of the site file with its value, the config of the run then made holds `no_connectors` with that
   value, and the record gives the reason the deciding function gives for that config.
   And `check` is asked once more, about that run: it was made from the minimal example by pool/mkrun.py, which
   wrote into its config what it writes by itself. On the five pools that chose the run is held to be the
   example's and told the recorded run of it. On two of them the site file names the switch (`models.mode`
   codex with `models.no_connectors` true on one, false on the other): there the key stands in the config of
   the run, written by mkrun.py and by no hand, and ONE run is followed the whole way: the site names the key,
   mkrun.py makes the run, `check` reads that run's config, and its lines about the run are, byte for byte,
   its lines about the same run with that one key taken out of the config by hand (put back after). On the
   two pools without a choice the lines of v0.1.0 say nothing of what a run is expected to use. This needs a
   tree whose pool/mkrun.py writes the key; on a tree without the connector switch it is NOT MADE.
10. The site file of the Quick Start. It is made first, before any pool of this test, so that a key a part
   newly demands of a local site is seen in the page's own file and not first in a file this test makes up.
   The lines a person types are read from docs/PERSONAL.md by their place: the first block of lines to type
   of section 2 (ROOT and the folders), the two blocks of section 4 (the clone, whose address is the copy of
   the tree under test; the one `sed` line that fills the home into site/site.local.example.json;
   `python3 siteconf.py`), and the first block of section 5 as far as its `tools/launch.sh POOL init` line.
   The row says how the line at each place begins. A place where the page has another line or no line, and
   a line more in a block that is typed whole, is a failure in this row's words; no line is taken from
   another part of the page. The installs and the login of sections 2 and 3 are not typed. The lines are
   typed one after the other in ONE shell, as in one terminal, in a made-up home with nothing installed in
   it, and no site file is named by the shell. The site reader of the tree says ok of the file the page
   made, and `init` makes the pool where the page's own `P=` line says and keeps that file as the pool's
   own. Where the page sets ROOT, I or P again (the new terminal of section 6), the line is the Quick
   Start's line. This needs a tree whose site reader knows the two keys of the group `local` that the
   template has (`local.gpus`, `local.state`). On a tree whose reader does not know them the row is NOT
   MADE, and the last line says so. NOT MADE is said only of a tree without the backend of one machine
   (pool/local.py): a tree that has it and whose reader lacks a key of the template fails here. The reason
   is shown there: the tree's own reader, asked with the template filled in, refuses it and says of each
   key it does not know that it is no site key. The reading of the page by its places, and the lines that
   set ROOT, I and P again, are held on every tree. A message of this file that names a commit by its id names the tree its expectation was measured on: the internal id of the tree the public v0.1.0 was made from, which does not resolve in this repository. The line of the recorded run that this file compares carries the same id, as the record does."""
import ast
import base64
import json
import os
import re
import shutil
import signal
import subprocess
import sys
import tempfile
import time
from pathlib import Path

tree = Path(sys.argv[1]).resolve()
tmp = tempfile.TemporaryDirectory()
root = Path(tmp.name).resolve()
sys.path.insert(0, str(tree))
import c2vtree  # noqa: E402,F401
sys.path.insert(0, str(tree / 'tests' / 'more'))
import machine  # noqa: E402
import needs  # noqa: E402
import siteconf  # noqa: E402
import _site_made  # noqa: E402

for d in ('bin', 'tmp', 'facts'):
    (root / d).mkdir()
# the tools call python3: this interpreter, and each start is noted (facts/started) so that a case can say which were made
(root / 'bin' / 'python3').write_text('#!/bin/sh\necho "python3 $*" >> %s/started\nexec %s "$@"\n' % (root / 'facts', sys.executable))
(root / 'bin' / 'python3').chmod(0o755)
env = {k: v for k, v in os.environ.items() if not k.startswith(('PILOT_', 'SUPPLY_', 'BOX_'))}
env.update(PATH='%s:%s' % (root / 'bin', env.get('PATH', '/usr/bin:/bin')), SUPPLY_DRY='1', PYTHONDONTWRITEBYTECODE='1',
           GIT_CONFIG_GLOBAL='/dev/null', GIT_CONFIG_SYSTEM='/dev/null', TMPDIR=str(root / 'tmp'))
env.pop('CUDA_VISIBLE_DEVICES', None)


def run(*cmd, ok=True, more=None, cwd=None):
    p = subprocess.run([str(c) for c in cmd], capture_output=True, text=True, env=dict(env, **(more or {})), timeout=600, cwd=cwd)
    assert ok is None or (p.returncode == 0) == ok, '%s\nrc %s\n%s\n%s' % (' '.join(map(str, cmd)), p.returncode, p.stdout[-4000:], p.stderr[-3000:])
    return p


def script(path, text, mode=0o755):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text)
    path.chmod(mode)


# ---------------------------------------------------------------- the stand-in machine
site_dir = root / 'site'
_, base = _site_made.write(site_dir, siteconf.KINDS)
facts = root / 'facts'                                          # what the stand-ins say; a case changes a file here
UUID = 'GPU-0a1b2c3d-0000-4000-8000-00000000000%d'               # made up: no driver knows it, so no device file is named for it
H100 = '0, %s, NVIDIA H100 80GB HBM3, 81559, 4, 535.216.03' % (UUID % 0)
CARD = 'Made-up Card 12G'                                       # a small card of no maker: the name is only carried, never read
SMALL = '0, %s, %s, 12282, 1300, 550.120' % (UUID % 0, CARD)
# what the benchmark of node/machine.py is answered: the seconds of one sample of the reference card, and a first
# render that built the kernels
BENCH = dict(per_sample_s=machine.REFERENCE['per_sample_s'], fixed_s=0.4, first_s=305.0, rounds=[[3.9, 21.4]], devices=['NVIDIA H100 80GB HBM3'],
             blender='4.5.3 LTS', took_s=82.0, at=round(time.time(), 1))


def fact(name, text):
    (facts / name).write_text(text)


def started(word=None):
    """The programs of the stand-in machine that were started since this was last asked (python3 of the PATH with
    its words, nvidia-smi, bwrap), in their order; with `word`, those whose line holds it."""
    f = facts / 'started'
    rows = f.read_text().splitlines() if f.exists() else []
    f.write_text('')
    return [x for x in rows if word is None or word in x]


def usual():
    fact('smi', H100 + '\n')
    fact('blender', 'Blender 4.5.3 LTS\n')
    fact('cuda', 'C2V cuda NVIDIA H100 80GB HBM3\n')
    fact('numpy', '1.26.4\n')
    fact('ffmpeg', 'ffmpeg version 7.0.2-static Copyright (c) 2000-2024 the FFmpeg developers\n')
    fact('codex', 'codex-cli 0.77.0\n')
    fact('claude', '2.1.0 (Claude Code)\n')
    fact('bench', json.dumps(BENCH))
    for name in ('smi.fail', 'bwrap.fail', 'bench.fail', 'see-all', 'bwrap.hold'):
        if (facts / name).exists():
            (facts / name).unlink()
    for f in (site_dir / 'made-home').iterdir():
        f.unlink()


SAY = '#!/bin/sh\n[ -s %s ] || { echo "%s: not there" >&2; exit 127; }\ncat %s\n'
# nvidia-smi: the cards of facts/smi. Asked what else is on the cards (a tree whose benchmark reads that before and
# after: machine.SMI_LOAD, machine.SMI_APPS), it answers as the driver of a free machine does: each card by its
# UUID with no work in the last second and its memory in use, and no compute program that holds memory.
script(root / 'bin' / 'nvidia-smi', """#!/bin/sh
echo nvidia-smi >> {0}/started
if [ -f {0}/smi.fail ]; then cat {0}/smi.fail >&2; exit 9; fi
case "$*" in
  *--query-compute-apps*) ;;
  *utilization.gpu*) awk -F', ' '{{print $2 ", 0, " $5}}' {0}/smi;;
  *) cat {0}/smi;;
esac
""".format(facts))
# Blender: its version, the answer of the probe inside the sandbox, and the benchmark of node/machine.py (started
# with --python-expr): that one is noted, writes the answer of facts/bench where it is told to, and leaves a file in
# the GPU cache as the real one leaves its kernels; with facts/bench.fail it says that and ends with 1
script(site_dir / 'made-blender' / 'blender', """#!/bin/sh
case "$*" in
  *--python-expr*)
    echo blender-bench >> {0}/started
    if [ -f {0}/bench.fail ]; then cat {0}/bench.fail; exit 1; fi
    out=$(printf '%s\\n' "$*" | sed -n "s/.*machine\\.in_blender('\\([^']*\\)').*/\\1/p")
    [ -z "${{CUDA_CACHE_PATH:-}}" ] || echo kernel > "$CUDA_CACHE_PATH/kernel"
    cat {0}/bench > "$out";;
  --version) cat {0}/blender;;
  *) cat {0}/cuda;;
esac
""".format(facts))
script(site_dir / 'made-blender' / siteconf.BLENDER_PY, SAY % (facts / 'numpy', 'numpy', facts / 'numpy'))
script(site_dir / 'made-tools' / 'ffmpeg', SAY % (facts / 'ffmpeg', 'ffmpeg', facts / 'ffmpeg'))
script(site_dir / 'made-codex' / 'bin' / 'codex', SAY % (facts / 'codex', 'codex', facts / 'codex'))
script(site_dir / 'made-tools' / 'claude', SAY % (facts / 'claude', 'claude', facts / 'claude'))
# bubblewrap: what is bound into the session's home becomes a link below a folder, the variables and the folder to
# start in are taken over with the home's name replaced, and the command runs there with an `ls` in front that
# shows nothing below a folder the box hides (--tmpfs, and --dev, which lays a new /dev over the one that was
# there; not /tmp, where this test lives). With the file
# facts/see-all that `ls` hides nothing: a box that does not hide. An option it does not know ends it with an
# error that names the option: it is never taken for the command. That the real one starts and hides is asked of
# the real one: tests/more/port_pe_box.py, the same lines of `check` with a real bubblewrap.
script(site_dir / 'made-tools' / 'bwrap', """#!%s
import os, subprocess, sys, tempfile
facts, home = %r, %r
with open(facts + '/started', 'a') as f:
    f.write('bwrap\\n')
if os.path.exists(facts + '/bwrap.fail'):
    sys.exit(open(facts + '/bwrap.fail').read().strip())
a = sys.argv[1:]
with open(facts + '/args', 'w') as f:                   # the words node/box.sh gave it, one a line
    f.write('\\n'.join(a) + '\\n')
if os.path.exists(facts + '/bwrap.hold'):               # a sandbox that does not end: the check is killed meanwhile
    import time
    time.sleep(300)
for i in range(len(a) - 2):
    if a[i] in ('--ro-bind', '--bind', '--dev-bind') and not os.path.exists(a[i + 1]):
        sys.exit("bwrap: Can't find source path %%s: No such file or directory" %% a[i + 1])
    if a[i] == '--setenv' and a[i + 1] == 'CUDA_VISIBLE_DEVICES':
        open(facts + '/visible', 'w').write(a[i + 2])
f = tempfile.mkdtemp(prefix='box-')
at = lambda p: f + p if p == home or p.startswith(home + '/') else None
env, cwd, hidden, i = {}, None, [], 0
while i < len(a):
    k = a[i]
    if k in ('--ro-bind', '--bind', '--dev-bind', '--symlink', '--setenv'):
        x, y = a[i + 1], a[i + 2]
        i += 3
        if k == '--setenv':
            env[x] = y.replace(home, f + home)
        elif k in ('--ro-bind', '--bind') and at(y):
            os.makedirs(os.path.dirname(at(y)), exist_ok=True)
            os.symlink(x, at(y))
    elif k in ('--tmpfs', '--dev', '--proc', '--dir', '--chdir', '--unsetenv'):
        x = a[i + 1]
        i += 2
        if k == '--unsetenv':
            env.pop(x, None)
        elif k == '--chdir':
            cwd = at(x)
        elif k != '--proc' and at(x):
            os.makedirs(at(x), exist_ok=True)
        elif k in ('--tmpfs', '--dev') and x not in ('/tmp', '/var/tmp'):
            hidden.append(x.rstrip('/'))                # a new, empty folder lies over what was there
    elif k in ('--unshare-pid', '--unshare-ipc', '--die-with-parent', '--clearenv'):
        i += 1
    elif k.startswith('--'):
        sys.exit('the stand-in bubblewrap of tests/more/port_pe_check.py does not know the option %%s that node/box.sh gave it: '
                 'it must be taught what the real one does with it' %% k)
    else:
        break
os.mkdir(f + '/first')
with open(f + '/first/ls', 'w') as ls:
    ls.write('#!/bin/sh\\n')
    if not os.path.exists(facts + '/see-all'):
        ls.write('for p; do case "$p/" in %%s) exit 0;; esac; done\\n' %% '|'.join('"%%s"/*' %% h for h in hidden))
    ls.write('exec /bin/ls "$@"\\n')
os.chmod(f + '/first/ls', 0o755)
env['PATH'] = f + '/first:' + env['PATH']
sys.exit(subprocess.call(a[i:], env=env, cwd=cwd))
""" % (sys.executable, str(facts), siteconf.HOME))
far = int(time.time()) + 30 * 86400                             # logins that hold no secret: every token is the word stand-in
mid = base64.urlsafe_b64encode(json.dumps(dict(exp=far, stand_in=True)).encode()).decode().rstrip('=')
CODEX_LOGIN = json.dumps(dict(stand_in=True, tokens=dict(id_token='stand-in', access_token='stand-in.%s.stand-in' % mid, refresh_token='stand-in-r')))
CLAUDE_LOGIN = json.dumps(dict(stand_in=True, claudeAiOauth=dict(accessToken='stand-in-a', refreshToken='stand-in-r', expiresAt=far * 1000)))
(site_dir / 'made-logins' / 'codex' / 'auth.json').write_text(CODEX_LOGIN)
(site_dir / 'made-logins' / 'claude' / '.credentials.json').write_text(CLAUDE_LOGIN)
usual()

# ---------------------------------------------------------------- the install, and one pool for each site file
src = root / 'c2v' / 'exp' / 'inst'
shutil.copytree(tree, src, ignore=shutil.ignore_patterns('tests', '__pycache__', '.git', 'site.json', 'forbidden_patterns.txt'))
(root / 'c2v' / 'assets').mkdir()
for name in ('tools/launch.sh', 'node/box.sh', 'node/head.sh', 'pool/mkrun.py', 'pool/supply.py', 'kit/timeleft'):
    os.chmod(src / name, 0o755)
KNOWS = 'local.gpus' in siteconf.LOCAL
if not KNOWS:                                                   # see the top: the one line of the branch that is not in this tree
    # Only a tree without the backend of one machine: there the branch that adds the key cannot be in it. A tree that
    # has the backend and lacks the key is a fault of that tree, and this test must not cover it.
    assert not (tree / 'pool' / 'local.py').exists(), ('this tree has the backend of one machine (pool/local.py), and its site reader does not '
                                                      'know the key `local.gpus`, which node/machine.py demands: the key is missing in siteconf.LOCAL')
    reader = (src / 'siteconf.py').read_text()
    assert reader.count('\nLOCAL = {}\n') == 1
    (src / 'siteconf.py').write_text(reader.replace('\nLOCAL = {}\n', "\nLOCAL = {}\nLOCAL['local.gpus'] = (list, False)\n"))
    siteconf.LOCAL['local.gpus'] = (list, False)                # and for the site reader of this process
LOCAL = {'backend': 'local', 'local.gpus': [0]}                 # a site of one machine, as the site reader of this tree demands it
if 'local.state' in siteconf.LOCAL:
    LOCAL['local.state'] = str(root / 'c2v' / 'state')
run('git', 'init', '-q', src)
for a in (('add', '-A'), ('commit', '-q', '-m', 'the install')):
    run('git', '-C', src, '-c', 'user.name=test', '-c', 'user.email=test@example.invalid', '-c', 'core.fileMode=true', *a)
commit = run('git', '-C', src, 'rev-parse', 'HEAD').stdout.strip()
launch = src / 'tools' / 'launch.sh'
MINIMAL = 'examples/minimal/minimal.json'


def pool_of(name, choice):
    """A pool with a frozen install whose site file is the made-up one plus `choice`; a site of one tool leaves the
    keys of the other tool out. (pool, its install, its site file)"""
    content = json.loads(json.dumps(base))
    for key, value in choice.items():
        group, _, k = key.partition('.')
        if k:
            content.setdefault(group, {})[k] = value
        else:
            content[group] = value
    for key in siteconf.unused_keys(content['models'].get('mode')):
        group, _, k = key.partition('.')
        del content[group][k]
    f = site_dir / (name + '.json')
    f.write_text(json.dumps(content, indent=1))
    pool = root / 'c2v' / 'exp' / 'runs' / name
    run(launch, pool, 'init', more={siteconf.ENV: str(f)})
    inst = (pool / 'install').resolve()
    assert inst == root / 'c2v' / 'exp' / ('inst.' + name) and (inst / 'site.json').read_text() == f.read_text()
    return pool, inst, inst / 'site.json'


def written(sitefile, key):
    """Whether a site file writes the key `group.name` out."""
    group, _, k = key.partition('.')
    return k in json.loads(sitefile.read_text()).get(group, {})


def check(pool, ok=None, more=None, cwd=None):
    p = run(launch, pool, 'check', ok=ok, more=more, cwd=cwd)
    assert 'Traceback' not in p.stdout + p.stderr, p.stdout + p.stderr
    for secret in ('stand-in', 'access_token', 'refresh', mid):
        assert secret not in p.stdout + p.stderr, 'check prints a part of a login: %s' % secret
    assert not list((pool / 'log').glob('check-*')) if (pool / 'log').exists() else True, 'the folder of the probe is still in the pool'
    return p


def lines_of(p, first):
    """The lines of a check's output that begin with `first` (a verdict and the start of its text)."""
    return [x for x in p.stdout.splitlines() if x.startswith(first)]


def one(p, first):
    got = lines_of(p, first)
    assert len(got) == 1, 'wanted one line that begins %r, got %d\n%s' % (first, len(got), p.stdout)
    return got[0]


# ---------------------------------------------------------------- 10. the site file of the Quick Start: the reader and `init` take it (made first)
PAGE = (tree / 'docs' / 'PERSONAL.md').read_text().splitlines()
UNKNOWN = ([] if KNOWS else ['local.gpus']) + ([] if 'local.state' in siteconf.LOCAL else ['local.state'])      # of the tree's own reader, without this test's help
person = root / 'person'                                        # a made-up home: nothing is installed in it, and no login is in it
person.mkdir()
# What the Quick Start has a person type as far as `init`, by its place in the page: (section, which block of lines to
# type of that section, how each line of the block begins, whether the block ends with them).
QUICK = ((2, 0, ('ROOT=', 'mkdir -p $ROOT/exp ', 'cd $ROOT/tools'), True),
         (4, 0, ('cd $ROOT/exp', 'git clone ', 'cd c2v'), True),
         (4, 1, ('sed "s|<YOUR_HOME_FOLDER>|', 'python3 siteconf.py'), True),
         (5, 0, ('I=', 'P=', '$I/tools/launch.sh $P init'), False))
BEGINS = [start for _, _, starts, _ in QUICK for start in starts]


def blocks(number):
    """The blocks of lines to type of section `number` of docs/PERSONAL.md, in the page's order; each is a list of
    (the line's number in the page, the line)."""
    heads = [i for i, x in enumerate(PAGE) if x.startswith('## ')]
    mine = [i for i in heads if PAGE[i].startswith('## %d. ' % number)]
    assert len(mine) == 1, 'docs/PERSONAL.md has %d headings of a section %d' % (len(mine), number)
    out, block = [], None
    for i in range(mine[0] + 1, min([h for h in heads if h > mine[0]] + [len(PAGE)])):
        if block is None and PAGE[i] == '```bash':
            block = []
        elif block is not None and PAGE[i] == '```':
            out.append(block)
            block = None
        elif block is not None:
            block.append((i + 1, PAGE[i]))
    return out


def quick():
    """The lines of the Quick Start, each with its number in the page, in the page's order. Each is the line at its
    place in its section and begins as QUICK says; no line is looked for anywhere else in the page."""
    got = []
    for number, block, starts, whole in QUICK:
        have = blocks(number)
        where = 'docs/PERSONAL.md, section %d, block %d of its lines to type' % (number, block + 1)
        assert len(have) > block, '%s: the section has %d such blocks, and the Quick Start is typed from this one' % (where, len(have))
        lines = have[block]
        for k, start in enumerate(starts):
            assert len(lines) > k and lines[k][1].startswith(start), ('%s: its line %d is the line of the Quick Start that begins %r; the page has there: %s'
                                                                      % (where, k + 1, start, repr(lines[k][1]) if len(lines) > k else 'no line'))
        assert not whole or len(lines) == len(starts), ('%s: the block is typed whole, and after its %d lines the page has more, which this row does not know: %r'
                                                        % (where, len(starts), [x for _, x in lines[len(starts):]]))
        got += lines[:len(starts)]
    assert len(blocks(4)) == 2, 'docs/PERSONAL.md, section 4: it has %d blocks of lines to type, and this row types two' % len(blocks(4))
    return got


def typed(lines):
    """The lines, typed one after the other in ONE shell in the made-up home, as in one terminal. No site file is
    named by the shell. The address of the page's `git clone` is the copy of the tree under test. Before each line
    the shell prints the line's number in the page (`@@ N`, a line of this row), and after the last one `@@ 0` and
    where it stands and what it holds as $I and $P. The first line that fails ends the shell.
    (the shell, [(number of a line begun, what it printed)])"""
    text = ['set -eu']
    for n, line in lines:
        text += ["printf '\\n@@ %d\\n'" % n, re.sub(r'^git clone \S+ ', 'git clone -q "$REPOSITORY_URL" ', line)]
    text += ["printf '\\n@@ 0\\n'", 'printf \'%s\\n%s\\n%s\\n\' "$PWD" "$I" "$P"']
    here = dict({k: v for k, v in env.items() if k != siteconf.ENV}, HOME=str(person), REPOSITORY_URL=str(src))
    p = subprocess.run(['bash', '-c', '\n'.join(text)], capture_output=True, text=True, env=here, cwd=str(person), timeout=600)
    parts = re.split(r'\n@@ (\d+)\n', p.stdout)
    return p, [(int(parts[i]), parts[i + 1]) for i in range(1, len(parts), 2)]


LINES = quick()
if UNKNOWN:
    # NOT MADE is said only of a tree that lacks the parts of one machine. A tree that has the backend of one machine
    # and whose site reader does not know a key of the template is a fault of that tree: this row must not call it
    # NOT MADE and go on. (For `local.gpus` the same is said above, where the key is put into the copy under test.)
    assert not (tree / 'pool' / 'local.py').exists(), ('this tree has the backend of one machine (pool/local.py), and its site reader does not know %s, which the '
                                                      'template of the Quick Start names: missing in siteconf.LOCAL. On such a tree the row of the Quick Start is '
                                                      'not NOT MADE, it fails' % ' and '.join('`%s`' % k for k in UNKNOWN))
    filled = root / 'tmp' / 'page-site.json'
    filled.write_text((tree / 'site' / 'site.local.example.json').read_text().replace('<YOUR_HOME_FOLDER>', str(person)))
    p = run(sys.executable, '-B', tree / 'siteconf.py', ok=False, more={siteconf.ENV: str(filled)})
    for key in UNKNOWN:
        assert '`%s` is no site key' % key in p.stderr + p.stdout, 'the site reader of this tree does not know `%s`, and does not say so of the template: %s' % (key, (p.stderr + p.stdout)[-800:])
    verdict = ('10 NOT MADE: the site reader of this tree does not know %s, and the tree has no backend of one machine (no pool/local.py): asked with the template '
               'of the Quick Start filled in, the reader refuses the file and says of each that it is no site key. The lines of docs/PERSONAL.md cannot be typed '
               'on this tree; that the template passes the reader and `init` is shown only on a tree that has those parts. Read from the page by their places '
               'all the same: the %d lines of the Quick Start as far as `init`' % (' and '.join('`%s`' % k for k in UNKNOWN), len(LINES)))
else:
    p, said = typed(LINES)
    assert p.returncode == 0 and said and said[-1][0] == 0, (
        'the Quick Start of docs/PERSONAL.md, typed line by line in one shell: the shell ended (rc %s) at line %s of the page: %s\n%s\n%s'
        % (p.returncode, said[-1][0] if said else 'none', dict(LINES).get(said[-1][0] if said else None, '(after the last line: what the shell holds as $I and $P, asked by this row)'),
           (said[-1][1] if said else p.stdout)[-1500:], p.stderr[-1500:]))
    said, number = dict(said), {start: n for (n, _), start in zip(LINES, BEGINS)}
    stood, checkout, pool = (Path(x) for x in said[0].splitlines())
    assert stood == checkout and (checkout / 'site.json').is_file() and person in checkout.parents and person in pool.parents, \
        'the `I=` line of the Quick Start names %s; its lines before made the checkout %s and wrote the site file there; the pool is %s' % (checkout, stood, pool)
    template, mine = (json.loads((checkout / name).read_text()) for name in ('site/site.local.example.json', 'site.json'))
    assert mine == dict(template, home=str(person)) and template['home'] != str(person), 'the one `sed` line of the page fills in the home and changes nothing else'
    answer = said[number['python3 siteconf.py']]
    assert answer.startswith('site file %s: ok (' % (checkout / 'site.json')), \
        'the site reader of this tree does not say ok of the site file that docs/PERSONAL.md has a person make: %s' % answer[-1500:]
    keys = re.search(r': ok \((\d+) keys', answer).group(1)
    kept = (pool / 'install').resolve() / 'site.json'
    assert kept.parent == checkout.parent / ('%s.%s' % (checkout.name, pool.name)) and kept.read_text() == (checkout / 'site.json').read_text(), \
        'the pool that the lines of the page make (%s) keeps the page\'s site file as its own: %s' % (pool, kept)
    s = siteconf.Site(kept)
    assert (s.backend, s.models_mode) == ('local', 'codex') and mine['local']['gpus'] == [0], (s.backend, s.models_mode, mine['local'])
    verdict = ('10 ok: the %d lines of the Quick Start, each read at its place in sections 2, 4 and 5 of docs/PERSONAL.md (lines %s of the page) and typed in ONE shell '
               'in a made-up home with nothing installed and no site file named by the shell: the one `sed` line fills the home into the template and changes '
               'nothing else; `python3 siteconf.py` of this tree says ok of that file (%s keys); `tools/launch.sh POOL init` makes the pool where the page\'s own '
               '`P=` line says and keeps the file as the pool\'s own: backend local, models codex, `local.gpus` [0]' % (len(LINES), ', '.join(str(n) for n, _ in LINES), keys))
# Where the page sets ROOT, I or P again (a new terminal), it is the line of the Quick Start: a person who comes back
# works in the checkout and the pool that the Quick Start made.
SETS = {x.split('=')[0]: (n, x) for n, x in LINES if x.split('=')[0] in ('ROOT', 'I', 'P')}
assert sorted(SETS) == ['I', 'P', 'ROOT'], SETS
for n, x in enumerate(PAGE, 1):
    name = x.split('=')[0]
    assert name not in SETS or x == SETS[name][1], ('docs/PERSONAL.md:%d sets %s again, and not as the Quick Start does at line %d of the page: %r there, %r here. '
                                                    'A person who comes back in a new terminal would not work where the Quick Start did' % (n, name, SETS[name][0], SETS[name][1], x))
print(verdict + '; the %d other lines of the page that set ROOT, I or P are the Quick Start\'s' % (sum(x.split('=')[0] in SETS for x in PAGE) - len(SETS)))
started()


# ---------------------------------------------------------------- the keys pool/mkrun.py writes into the config of a run (rows of part 4)
WROTE = {}                                                      # run -> the keys of its config that the config given to `scene` did not hold
TOOK = {}                                                       # run -> the keys of the config given to `scene` that its config does not hold
DOOR = ('backend', 'models', 'no_connectors')                   # a pin by name (known): the keys pool/mkrun.py writes into a config by itself


def given_to(made, given):
    """Noted for `known` and for the last row of part 4: what pool/mkrun.py of this tree wrote into the config of a
    run by itself, and what it took out of the config it was given."""
    has, got = set(json.loads((made / 'config.json').read_text())), set(json.loads(Path(given).read_text()))
    WROTE[made], TOOK[made] = sorted(has - got), sorted(got - has)


def known():
    """pool/precheck.py holds a run against an example without the keys pool/mkrun.py writes by itself, and has ONE
    list of them (precheck.WRITTEN). The list is exactly the keys of DOOR, and every key that mkrun.py of this tree
    wrote into a run of this test is in it. The keys it wrote so far."""
    assert sorted(precheck.WRITTEN) == sorted(DOOR), (
        'precheck.WRITTEN is %s; this test holds it, by name, to be exactly %s. It is a pin by name, because a tree cannot say the names itself where its '
        'pool/mkrun.py writes none of them (a tree without the parts that decide the backend, the models mode and the connector switch). With a name more in '
        'the list, `check` holds a run whose config has that key to be the run of an example and tells it the example\'s recorded use as its own, whatever the '
        'key says; with a name less, a run of a tree whose mkrun.py writes that key is "not recorded". A key that a part newly makes mkrun.py write goes into '
        'the list and into DOOR of this test, with its row in part 4' % (', '.join(precheck.WRITTEN), ', '.join(DOOR)))
    for made, keys in WROTE.items():
        more = [k for k in keys if k not in precheck.WRITTEN]
        assert not more, ('pool/mkrun.py of this tree wrote %s into the config of the run %s, and pool/precheck.py does not know that it does (WRITTEN: %s). '
                          '`check` would hold no such run to be the run of an example and would say "no run of this config is recorded" of each. The key '
                          'belongs in precheck.WRITTEN, with its row in part 4 of this test' % (', '.join('`%s`' % k for k in more), made, ', '.join(precheck.WRITTEN)))
    return sorted({k for keys in WROTE.values() for k in keys})


def no_record(made):
    """A run made into one that has no record of what it was made as: no stamp, and in its config neither of the two
    keys that the stamp also holds, where pool/mkrun.py of this tree wrote them there (a run of slurm and both has
    neither; with one of them and no stamp a run is no example's: the last rows of part 4). Its config as it was."""
    as_made = (made / 'config.json').read_text()
    if (made / 'stamp.json').exists():
        (made / 'stamp.json').unlink()
    bare = dict((k, v) for k, v in json.loads(as_made).items() if not (k in ('backend', 'models') and k in WROTE[made]))
    if len(bare) != len(json.loads(as_made)):
        (made / 'config.json').write_text(json.dumps(bare, indent=1))
    return as_made


# ---------------------------------------------------------------- 1. no choice: the lines of v0.1.0 (the home's sentence in today's words), and nothing else
def reference(inst, sitefile, runs, codex='ok', claude='ok'):
    """The output of `check` at v0.1.0 for this stand-in machine, as one regular expression a line. One sentence
    is not the one of v0.1.0: what the home line says of 1 GB (the old words said a node stops taking sessions;
    a node only writes an alarm, and it is this check that says NOT OK)."""
    digest = siteconf.Site(sitefile).digest
    q = re.escape
    want = [
        q('ok     install %s is the one frozen at init (frozen, commit %s)' % (inst, commit[:12])),
        q('ok     site file %s is the one recorded at init (digest %s)' % (sitefile, digest[:12])),
        r'ok     Codex login: access token valid for \d+\.\d more hours \(mkrun\.py wants 8\)' if codex == 'ok' else q('NOT OK Codex login cannot be read: ' + codex),
        r'ok     Claude login: valid for \d+ more minutes \(sessions that need longer wait behind a hold\)' if claude == 'ok' else q('NOT OK Claude login: cannot be read'),
        r'ok     home: \d+\.\d GB free \(under 1 GB this check says NOT OK; a node that runs writes an alarm and goes on\)',
        q('ok     library of external material as the sandbox will see it: %s' % (root / 'c2v' / 'assets')),
        q('ok     Blender: %s' % (site_dir / 'made-blender' / 'blender')),
        q('ok     Codex CLI: %s' % (site_dir / 'made-codex')),
        q('ok     Claude Code: %s' % (site_dir / 'made-tools' / 'claude')),
        q('note   no owner notes tool (tools.notes of the site file is empty): holds and alarms are written to the pool only'),
        r'note   \d+ supply process\(es\) of this pool on this machine',
        r'note   \d+ supply process\(es\) of other pools on this machine \(each keeps to the shared request clock\)',
    ]
    want += [q('ok     run %s is pinned to this install' % r) for r in runs]
    return want + [r'threads of this user on this machine: \d+ \(keep the login node light\)']


def same_as_reference(p, want, what):
    got = p.stdout.split('\n')
    assert got[-1] == '' and p.stderr == '', '%s: the output does not end with a line end, or something went to stderr\n%s' % (what, p.stderr)
    got = got[:-1]
    for i, (g, w) in enumerate(zip(got, want)):
        assert re.fullmatch(w, g), '%s: line %d is not the one of 84f8122\n got  %s\n want %s' % (what, i + 1, g, w)
    assert len(got) == len(want), '%s: %d lines, 84f8122 prints %d\n%s' % (what, len(got), len(want), p.stdout)


counts = []
for name, choice in (('plain', {}), ('written', {'backend': 'slurm', 'models.mode': 'both'})):
    pool, inst, sitefile = pool_of(name, choice)
    started()
    assert siteconf.Site(sitefile).flat.get('backend', 'slurm') == 'slurm'
    same_as_reference(check(pool, ok=True), reference(inst, sitefile, []), name + ', no run')
    run(launch, pool, 'scene', 'one', inst / MINIMAL, '--no-auth', '--hi', '1', '--med', '1')
    given_to(pool / 'one', inst / MINIMAL)
    same_as_reference(check(pool, ok=True), reference(inst, sitefile, ['one']), name + ', one run')
    os.rename(site_dir / 'made-logins', site_dir / 'made-logins.aside')          # no login: two NOT OK, exit code 1, the same lines
    same_as_reference(check(pool, ok=False), reference(inst, sitefile, ['one'], codex='FileNotFoundError', claude=None), name + ', no login')
    os.rename(site_dir / 'made-logins.aside', site_dir / 'made-logins')
    seen = started()
    assert not [x for x in seen if x in ('nvidia-smi', 'bwrap', 'blender-bench')], 'neither the machine nor the sandbox is looked at for a pool without a choice'
    assert not (pool / machine.FILE).exists()
    said, made = run(launch, pool, 'status', ok=None).stdout, started('python3')
    assert not said.startswith('backend') and 'backend ' not in said.split('\n')[0], 'status of a pool without a choice begins as it did\n' + said[:300]
    assert 'pool/supply.py' in made[0] and [x for x in made if 'node/hold.py' in x] and not [x for x in made if 'precheck' in x], \
        'status of a pool without a choice starts the processes of 84f8122 and no other\n' + '\n'.join(made)
    counts.append(len(made))
    assert not (pool / 'log').exists() or not list((pool / 'log').iterdir()), 'the check of a pool without a choice writes nothing into it'
    (pool / 'one' / 'stamp.json').write_text(json.dumps(dict(backend='local', models='codex')))       # a run that was made as something else
    said, made = run(launch, pool, 'status', ok=None).stdout, started('precheck')
    assert said.split('\n')[0] == 'run one was made as backend local, models codex' and len(made) == 1, said[:300]
    same_as_reference(check(pool, ok=True), reference(inst, sitefile, ['one']), name + ', a run with a record of its own')
    (pool / 'one' / 'stamp.json').unlink()
assert counts[0] == counts[1], 'slurm and both written out: status starts as many processes as with the keys left out (%s)' % counts
print('1 ok: with no choice, and with slurm and both written out, check prints the %d lines of 84f8122 and nothing else' % len(reference(inst, sitefile, ['one'])))

# ---------------------------------------------------------------- 2. one machine, Codex only
RUNS = root / 'c2v' / 'exp' / 'runs'
HIDE = {'box.hide': [str(RUNS)]}                                 # the pools are where no session sees them, as under a home
pool, inst, sitefile = pool_of('home', dict(LOCAL, **dict({'models.mode': 'codex'}, **HIDE)))
bwrap, cache = site_dir / 'made-tools' / 'bwrap', site_dir / 'made-gpu-cache'
started()
assert not (cache / 'ComputeCache').exists()
p = check(pool, ok=True)
out = p.stdout.splitlines()
seen = started()
# the driver is asked once for the cards; a tree whose benchmark reads what else is on the cards asks it twice
# before the benchmark and twice after it (node/machine.py: load, by SMI_LOAD and SMI_APPS)
READS = 4 if hasattr(machine, 'SMI_LOAD') else 0
assert seen.count('nvidia-smi') == 1 + READS and seen.count('bwrap') == 1 and seen.count('blender-bench') == 1, \
    'the driver is asked once for the cards%s, the benchmark is rendered once and the sandbox is started once\n%s' % (
        ' and %d times for what else is on them' % READS if READS else '', '\n'.join(seen))
for theirs in ('access token valid', 'mkrun.py wants 8', 'Claude login', 'cannot be read', 'this check says NOT OK'):
    assert theirs not in p.stdout, 'a sentence of the cluster path about a login or the home: %s\n%s' % (theirs, p.stdout)
assert len(lines_of(p, 'ok     Codex CLI: ')) == 1, 'the program of the Codex CLI is said once\n' + p.stdout
assert out[2] == 'note   backend local, models codex (the site file of this pool: %s; docs/PERSONAL.md)' % sitefile, out[:4]
assert out[3] == 'note   models codex: no session of Claude Code is started, so its program and its login are not looked at', out[:5]
assert written(sitefile, 'tools.bwrap') and not written(sitefile, 'tools.claude') and not written(sitefile, 'logins.claude'), 'the site file of this pool has no key of Claude Code'
assert out[4] == ('note   models codex: the seats that judge and review are sessions of the model that writes. The records of a run say so '
                  "(`judged_by`): it is one model's opinion, not the agreement of two (docs/HARDWARE.md)"), out[:6]
assert out[5] == 'ok     Codex CLI: %s' % (site_dir / 'made-codex'), out[:7]
assert re.fullmatch(r'ok     Codex CLI login: the login of a subscription, valid for 7[12]\d\.\d more hours \(a start asks for 8\)', out[6]), out[:8]
assert 'paid extra usage' in needs.EXTRA_USAGE and out[7] == 'note   your account: %s (docs/PERSONAL.md)' % needs.EXTRA_USAGE, out[:9]
assert not [x for x in out[4:] if 'Claude' in x or 'claude' in x], 'a Codex-only pool is asked for nothing of Claude\n' + p.stdout
home = one(p, 'ok     home: ')
assert 'refuses a start under 1 GB' in home and 'alarm' in home and 'stop taking sessions' not in p.stdout, home
assert str(site_dir / 'made-home') in home
kept_facts = machine.read(pool)                                 # the measurement the check kept for the worker of the pool
assert kept_facts and [g['uuid'] for g in kept_facts['gpus']] == [UUID % 0] and kept_facts['factor'] == 1.0 and kept_facts['gpu_cache'] is True
assert (cache / 'ComputeCache' / 'kernel').is_file(), 'the benchmark made the GPU cache of the site and left its kernels there'
assert (facts / 'visible').read_text() == UUID % 0, 'the sandbox is handed the card the site names, by its UUID'
order = ['ok     Linux ', 'note   machine: this pool has no measurement of the machine yet. `check` now renders a benchmark picture',
         'ok     machine: 1 of the 1 GPUs of this machine are named in `local.gpus`; driver 535.216.03; ',
         'ok     machine: GPU 0: NVIDIA H100 80GB HBM3, 81,559 MiB, %s, one sample of the benchmark picture in 0.0274 s (its first render took 305 s)' % (UUID % 0),
         'note   machine: GPU 0: the driver does not say which device file is its own',
         'ok     machine: limits: ', 'ok     machine: speed: one sample takes 1.00 times as long as on the reference card (NVIDIA H100 80GB HBM3, 0.0274 s). ',
         'ok     the sandbox starts (bubblewrap %s)' % bwrap,
         'ok     inside the sandbox /home holds only the session\'s own home and your home %s is not visible' % (site_dir / 'made-home'),
         'ok     the pool cannot be seen from inside the sandbox',
         'ok     Blender 4.5.3 LTS at %s' % (site_dir / 'made-blender'), "ok     Blender's own Python (%s) has numpy 1.26.4" % siteconf.BLENDER_PY,
         'ok     Cycles finds 1 CUDA device: NVIDIA H100 80GB HBM3', 'ok     ffmpeg version 7.0.2-static (%s)' % (site_dir / 'made-tools' / 'ffmpeg'),
         'ok     the codex CLI runs inside the sandbox: codex-cli 0.77.0',
         'ok     GPU compute cache: %s is there; every session starts with a copy of it' % (cache / 'ComputeCache'),
         'ok     disk: ', 'note   no run in this pool yet', 'threads of this user on this machine: ']
at = -1
for first in order:
    found = [i for i, x in enumerate(out) if x.startswith(first)]
    assert len(found) == 1 and found[0] > at, 'line %r: found at %s, after line %d\n%s' % (first, found, at, p.stdout)
    at = found[0]
assert at == len(out) - 1 and not lines_of(p, 'NOT OK'), p.stdout
assert [x[7:] for x in out if x[7:].startswith('machine: ') and 'no measurement' not in x] == ['machine: ' + s for _, s in machine.verdicts(kept_facts)], \
    'the sentences about the machine are the ones of node/machine.py\n' + p.stdout
rec0 = json.loads((inst / 'examples' / 'minimal' / 'recorded.json').read_text())['runs'][0]['machine']
for word, less in (('RAM: ', (kept_facts['ram_mb'] or 0) / 1024.0 < rec0['ram_gb'] and kept_facts['ram_mb']), ('CPUs: ', kept_facts['cpu_threads'] < rec0['cpus'])):
    got = [x for x in out if x[7:].startswith(word)]            # said only where this machine has less than the recorded one, and then as a note
    assert len(got) == (1 if less else 0) and all(x.startswith('note   ') and 'ot verified' in x for x in got), (word, less, p.stdout)
p = check(pool, ok=True)                                         # a second check keeps the benchmark: no Blender is started for it
seen = started()
assert seen.count('nvidia-smi') == 1 and seen.count('bwrap') == 1 and 'blender-bench' not in seen, '\n'.join(seen)
assert not lines_of(p, 'note   machine: this pool has no measurement') and one(p, 'ok     machine: speed: one sample takes 1.00 times')
said = run(launch, pool, 'status', ok=None).stdout
assert said.split('\n')[0] == 'backend local, models codex', said[:300]
# a variable of the shell that names a key: said in the one line of common/needs.py, as not used; no character of its
# value and nothing of its length is printed (two values of different length give the same bytes)
both = {'OPENAI_API_KEY': 'x', 'ANTHROPIC_API_KEY': 'x'}
assert needs.shell_note(both).startswith('ANTHROPIC_API_KEY, OPENAI_API_KEY are set in this shell and are not used: ') and needs.shell_note({}) == ''
texts = []
for value in ('sk-made-up-key', 'Zq9' * 40):
    p = run(launch, pool, 'check', more=dict(OPENAI_API_KEY=value, ANTHROPIC_API_KEY=value))
    assert p.stdout.splitlines()[5] == 'note   ' + needs.shell_note(both), p.stdout
    assert value not in p.stdout + p.stderr and value[:6] not in p.stdout + p.stderr, p.stdout
    assert len([x for x in p.stdout.splitlines() if 'API_KEY' in x]) == 1, 'the variables are named in this one line only'
    texts.append([x for x in p.stdout.splitlines() if 'API_KEY' in x])
assert texts[0] == texts[1], 'the line does not depend on the value'
p = run(launch, pool, 'check', more=dict(OPENAI_API_KEY='sk-made-up-key'))
assert p.stdout.splitlines()[5].startswith('note   OPENAI_API_KEY is set in this shell and is not used: '), p.stdout
assert not [x for x in check(pool, ok=True).stdout.splitlines() if 'API_KEY' in x or 'set in this shell' in x], 'no such line without the variables'
print('2 ok: a local, Codex-only pool: %d lines, the machine and the sandbox are looked at, nothing of Claude is asked' % len(out))

# ---------------------------------------------------------------- 3. what a start is known to fail on
os.rename(site_dir / 'made-logins' / 'codex' / 'auth.json', site_dir / 'made-logins' / 'codex' / 'auth.aside')
(root / 'c2v' / 'assets').rmdir()
p = check(pool, ok=False)
bad = one(p, 'NOT OK Codex CLI login (`logins.codex` of site.json): there is no file %s' % (site_dir / 'made-logins' / 'codex' / 'auth.json'))
assert 'What to do: log in on this machine with `codex login`' in bad and one(p, 'NOT OK library of external material')
todo = lines_of(p, 'note     What to do: ')
assert len(todo) == 1 and 'mkdir -p' in todo[0], p.stdout
assert p.stdout.splitlines().index(todo[0]) == p.stdout.splitlines().index(one(p, 'NOT OK library')) + 1, 'what to do stands under its line'
(root / 'c2v' / 'assets').mkdir()
auth = site_dir / 'made-logins' / 'codex' / 'auth.json'
soon = base64.urlsafe_b64encode(json.dumps(dict(exp=int(time.time()) + 3 * 3600)).encode()).decode().rstrip('=')
auth.write_text(json.dumps(dict(tokens=dict(access_token='stand-in.%s.stand-in' % soon, refresh_token='stand-in-r'))))
p = check(pool, ok=False)                                        # a login that ends too soon for a start: the tree's own number
bad = one(p, 'NOT OK Codex CLI login (`logins.codex` of site.json): the login lasts 3.0 more hours and a start asks for 8.')
assert 'What to do: renew it' in bad and '`codex login`' in bad and len(lines_of(p, 'NOT OK')) == 1, p.stdout
auth.write_text(json.dumps(dict(OPENAI_API_KEY='sk-made-up-stored-key', tokens=None)))
p = run(launch, pool, 'check', ok=False)                         # a login that is a key: no login here, and nothing of the key is printed
bad = one(p, 'NOT OK Codex CLI login (`logins.codex` of site.json): the login in %s is an API key, not the login of a subscription' % auth)
assert 'sk-made-up' not in p.stdout + p.stderr and '`codex login`' in bad, p.stdout
auth.unlink()
os.rename(site_dir / 'made-logins' / 'codex' / 'auth.aside', auth)
os.rename(site_dir / 'made-codex' / 'bin', site_dir / 'made-codex' / 'bin.aside')
p = check(pool, ok=False)                                        # the package folder without the program
assert 'tools.codex_package' in one(p, 'NOT OK Codex CLI is not found: the folder %s holds no bin/codex' % (site_dir / 'made-codex')), p.stdout
os.rename(site_dir / 'made-codex' / 'bin.aside', site_dir / 'made-codex' / 'bin')


def fails(what, first, *words, setup=None, n=1):
    """After `setup` (or with the facts as they are now) the check says n NOT OK, the first of them begins `first`
    and has every word of `words`, and each says what to do; then the stand-in machine is the usual one again."""
    if setup:
        setup()
    p = check(pool, ok=False)
    bad = lines_of(p, 'NOT OK')
    assert len(bad) == n and bad[0][7:].startswith(first), '%s: wanted %d NOT OK, the first beginning %r\n%s' % (what, n, first, p.stdout)
    assert all('What to do: ' in x for x in bad) and all(w in bad[0] for w in words), '%s: %s' % (what, bad)
    usual()
    return p


fact('smi.fail', "NVIDIA-SMI has failed because it couldn't communicate with the NVIDIA driver.\n")
p = fails('no driver', "machine: `nvidia-smi` did not answer (NVIDIA-SMI has failed because it couldn't communicate with the NVIDIA driver.)",
          'install the NVIDIA driver', 'nothing is rendered without a card')
assert one(p, 'ok     the sandbox starts'), 'without a driver the rest is still looked at'
assert one(p, 'note   Cycles and its CUDA devices were not looked at: no GPU could be handed to the sandbox'), 'one cause, one NOT OK\n' + p.stdout
(cache / 'ComputeCache' / 'kernel').unlink()                    # an emptied GPU cache: the next check renders the benchmark again, and it fails
fact('bench.fail', 'Error: Failed to retain CUDA context\n')
started()
p = fails('a benchmark that does not render', 'machine: the benchmark did not render on GPU 0 (NVIDIA H100 80GB HBM3): exit code 1',
          'Failed to retain CUDA context', 'Blender 4.5 must render on that card with CUDA', 'run `check` again')
assert started().count('blender-bench') == 1 and one(p, 'ok     the sandbox starts')
p = check(pool, ok=True)                                         # and when it renders, the cache is filled again
assert started().count('blender-bench') == 1 and (cache / 'ComputeCache' / 'kernel').is_file() and not lines_of(p, 'note   machine: this pool has no measurement')
fails('no CUDA device', 'Cycles finds no CUDA device inside the sandbox (RuntimeError: no CUDA device found)', 'nothing is rendered without it',
      setup=lambda: fact('cuda', 'C2V nocuda RuntimeError: no CUDA device found\n'))
fact('bwrap.fail', 'bwrap: setting up uid map: Permission denied\n')
p = fails('no sandbox', 'the sandbox does not start', 'bwrap: setting up uid map: Permission denied', 'tools.bwrap', 'user namespaces')
assert 'were not looked at' in one(p, 'NOT OK the sandbox') and not lines_of(p, 'ok     Blender 4.5') and one(p, 'ok     disk: '), 'the machine is still measured'
(site_dir / 'made-home' / 'a-file-of-the-person').write_text('x')
p = check(pool, ok=True)                                         # the box hides the home: what is in it does not matter
assert one(p, 'ok     inside the sandbox /home holds only')
fact('see-all', 'a box that hides nothing\n')
p = fails('a box that does not hide', 'inside the sandbox more than the session\'s home is visible', 'do not start', n=2)
assert 'box.hide' in one(p, 'NOT OK the pool %s can be seen from inside the sandbox' % pool) and 'login copies' in one(p, 'NOT OK the pool ')
fails('another Blender', 'Blender 4.5 LTS is not at `blender.dir`', 'found Blender 4.2.1 LTS', 'unpack Blender 4.5 LTS', setup=lambda: fact('blender', 'Blender 4.2.1 LTS\n'))
fails('no numpy', "Blender's own Python", 'numpy: not there', setup=lambda: fact('numpy', ''))
fails('no ffmpeg', 'ffmpeg does not run inside the sandbox', 'tools.ffmpeg', setup=lambda: fact('ffmpeg', ''))
fails('no CLI', 'the codex CLI does not run inside the sandbox', 'rc=127', 'tools.codex_package', setup=lambda: fact('codex', ''))
os.rename(cache, site_dir / 'cache.aside')
cache.write_text('a file where the folder should be\n')
started()
p = fails('no place for the GPU cache', 'GPU compute cache: %s is not there and cannot be made' % (cache / 'ComputeCache'), 'blender.gpu_cache')
assert one(p, 'note   machine: not measured: ') and not [x for x in started() if x in ('nvidia-smi', 'blender-bench')], 'a machine whose kernels have no place is not measured'
cache.unlink()
os.rename(site_dir / 'cache.aside', cache)
recorded = inst / 'examples' / 'minimal' / 'recorded.json'
kept = recorded.read_text()
big = json.loads(kept)
big['runs'][0]['disk_gb'] = 1e9
# the recorded runs are no program: the pin of the install does not read them, and the check goes by the file as it is
recorded.write_text(json.dumps(big))
fails('a small disk', 'disk: ', 'the recorded run wrote 1000000000.0 GB', 'free space, or make the pool on a larger disk')
recorded.write_text(kept)
seen, _, _ = pool_of('seen', dict(LOCAL, **{'models.mode': 'codex'}))      # a pool that no folder of `box.hide` covers
p = check(seen, ok=False)
assert len(lines_of(p, 'NOT OK')) == 1 and one(p, 'NOT OK the pool %s can be seen from inside the sandbox' % seen), p.stdout
# smaller and slower than the recorded machine: said, with the numbers of the record and of the benchmark, and never a verdict
fact('smi', SMALL + '\n')
fact('cuda', 'C2V cuda %s\n' % CARD)
fact('bench', json.dumps(dict(BENCH, per_sample_s=0.11, devices=[CARD])))
started()
p = check(pool, ok=True)
assert started().count('blender-bench') == 1, 'another card and another driver: the benchmark of the H100 is not kept'
assert one(p, 'ok     machine: GPU 0: %s, 12,282 MiB, %s, one sample of the benchmark picture in 0.1100 s' % (CARD, UUID % 0))
assert one(p, 'note   machine: GPU 0: 1,300 MiB were in use by other programs when it was measured')
assert '2 sessions share one GPU (derived)' in one(p, 'ok     machine: limits: '), p.stdout
slow = one(p, 'ok     machine: speed: one sample takes 4.02 times as long as on the reference card (NVIDIA H100 80GB HBM3, 0.0274 s). ')
assert 'a frame gets 4.02 times its seconds' in slow, slow
small = one(p, 'note   GPU 0, memory: not verified.')
for word in ('12,282 MiB', '81,559 MiB', '12,060 MiB', '5,082 MiB', '4,213 MiB', 'backend slurm, models both', 'docs/HARDWARE.md'):
    assert word in small, (word, small)
assert not lines_of(p, 'NOT OK'), 'a small card is not refused: nothing was measured on one\n' + p.stdout
usual()
# a card the site names and the machine does not have; and of two cards only the named one is measured and handed to the sandbox
other, _, _ = pool_of('other', dict(LOCAL, **dict({'local.gpus': [1], 'models.mode': 'codex'}, **HIDE)))
p = check(other, ok=False)
bad = lines_of(p, 'NOT OK')
assert len(bad) == 1 and bad[0][7:].startswith('machine: `local.gpus` names the GPU 1 and this machine shows no such GPU (it shows: 0 (NVIDIA H100 80GB HBM3, %s))' % (UUID % 0)), p.stdout
assert 'What to do: put the key right in site.json' in bad[0] and 'make a new pool' in bad[0] and not (other / machine.FILE).exists()
fact('smi', H100 + '\n' + H100.replace('0, ', '1, ', 1).replace(UUID % 0, UUID % 1) + '\n')
fact('bench', json.dumps(dict(BENCH)))
p = check(other, ok=True)
assert one(p, 'ok     machine: 1 of the 2 GPUs of this machine are named in `local.gpus`') and one(p, 'ok     machine: GPU 1: NVIDIA H100 80GB HBM3, 81,559 MiB, %s' % (UUID % 1))
assert not lines_of(p, 'ok     machine: GPU 0:') and (facts / 'visible').read_text() == UUID % 1, 'only the named card is measured, and the sandbox is handed that one'
usual()
# the rules of the lines about the machine, asked of the module with a record of a larger and of a smaller machine
os.environ.update(PATH=env['PATH'], TMPDIR=env['TMPDIR'])
os.environ[siteconf.ENV] = str(sitefile)
os.environ.pop('CUDA_VISIBLE_DEVICES', None)
import precheck  # noqa: E402
import configref  # noqa: E402
site = siteconf.site()
assert site.backend == 'local' and site.models_mode == 'codex' and precheck.uses(site) == ('codex',)
compile(precheck.PROBE_PY, 'probe.py', 'exec')
rec = precheck.recorded(inst)[0]
assert precheck.nearest(precheck.recorded(inst), 'minimal', 'local', 'codex') == (rec, False)
now = machine.read(pool)
warm = cache / 'ComputeCache'
huge = json.loads(json.dumps(rec))
huge['machine'].update(cpus=10 ** 6, ram_gb=10 ** 6)
got = dict((x.split(':')[0], (v, x)) for v, x in precheck.against(pool, huge, now, warm))
assert got['RAM'][0] == 'note' and 'Not verified' in got['RAM'][1] and got['CPUs'][0] == 'note' and 'Not verified' in got['CPUs'][1], got
huge['ram_peak_gb'] = 10 ** 6
got = dict((x.split(':')[0], (v, x)) for v, x in precheck.against(pool, huge, now, warm))
assert got['RAM'][0] == 'note' and 'used 1000000 GB at its peak' in got['RAM'][1] and 'not verified with less' in got['RAM'][1], got['RAM']
tiny = json.loads(json.dumps(rec))
tiny['machine'].update(cpus=1, ram_gb=1, gpu_memory_mib=1)
got = [x for v, x in precheck.against(pool, tiny, now, warm)]
assert not [x for x in got if x.startswith(('RAM', 'CPUs'))] and [x for x in got if x.startswith('disk: ')], 'a machine that has what the recorded one had is told nothing of RAM and CPUs'
got = precheck.against(pool, huge, None, site_dir / 'no-such-cache')        # a machine that could not be measured: nothing is said of its RAM and CPUs
assert [x.split(':')[0] for v, x in got] == ['GPU compute cache', 'disk'] and got[0][0] == 'note' and 'once the machine can be measured' in got[0][1], got
assert precheck.measured(now, tiny) == [('ok' if level == 'ok' else 'note', 'machine: ' + s) for level, s in machine.verdicts(now)], 'no card below the recorded one: the sentences of node/machine.py and nothing else'
verdict, said = precheck.unusable('c2v machine: a sentence this module does not know.')
assert verdict == 'NOT OK' and said.startswith('machine: a sentence this module does not know. What to do: put right what the sentence names and run `check` again')
usual()
print('3 ok: each thing a start fails on gives a NOT OK with what to do; a smaller card, RAM or CPU count is a note that says not verified; a slower card is told its factor')

# ---------------------------------------------------------------- 4. what a run is expected to use
run(launch, pool, 'scene', 'one', inst / MINIMAL, '--no-auth', '--hi', '1', '--med', '1')
run(launch, pool, 'scene', 'two', inst / 'trials' / 'short_a.json', '--no-auth', '--hi', '1', '--med', '1')      # another config than the example's
cfg = json.loads((inst / MINIMAL).read_text())
waive = root / 'waive.json'
waive.write_text(json.dumps(dict(cfg, accept_off=[])))           # the example's config, with the checks it leaves off accepted by name
said = run(launch, pool, 'scene', 'three', waive, '--no-auth', '--hi', '1', '--med', '1', ok=None)
off = []
if said.returncode:                                             # refused: the message names the checks that are off
    off = json.loads(re.search(r'"accept_off": (\[.*\])', said.stdout + said.stderr).group(1))
    waive.write_text(json.dumps(dict(cfg, accept_off=off)))
    run(launch, pool, 'scene', 'three', waive, '--no-auth', '--hi', '1', '--med', '1')
assert (pool / 'three' / 'preflight.json').is_file()
for name, given in (('one', inst / MINIMAL), ('two', inst / 'trials' / 'short_a.json'), ('three', waive)):
    given_to(pool / name, given)
wrote = known()                                                 # before anything is asked of `check`: a key mkrun.py writes that pool/precheck.py does not know fails here first
AS_MADE = dict((name, no_record(pool / name)) for name in ('one', 'two', 'three'))      # this part begins with runs that have no record of what they were made as
p = check(pool, ok=True)                                        # (a tree whose mkrun.py writes one: the cases below write it themselves)
est = one(p, 'note   run one is the minimal example. Expected use, an estimate from one recorded run of it')
for word in ('backend slurm, models both, 4 x NVIDIA H100 80GB, commit 84f8122', rec['source'], '73 minutes', '25 Codex sessions and 8 Claude sessions (6 at once at most)',
             '80.1 M Codex input tokens (78.5 M of them cached), 0.26 M output', '3.04 dollars of Claude sessions', '4.9 GPU hours held, 0.24 of them rendering frames',
             'No limit is set by this'):
    assert word in est, (word, est)
assert not lines_of(p, 'note   run one was made as'), 'a run without a record of its own was made by slurm and both, whatever the site says now'
(pool / 'one' / 'stamp.json').write_text(json.dumps(dict(backend='local', models='codex')))      # what mkrun.py writes for a run of such a pool,
(pool / 'one' / 'config.json').write_text(AS_MADE['one'])       # beside the config as mkrun.py of this tree wrote it
p = check(pool, ok=True)
assert one(p, 'note   run one was made as backend local, models codex: no run of that kind is recorded yet') and 'not a forecast for this machine' in p.stdout
told = needs.effort_notes(json.loads((pool / 'one' / 'config.json').read_text()), 'codex', site)
assert len(told) == 1 and 'were read for the model' in told[0] and one(p, 'note   run one: ' + told[0]), 'the made-up site names another Codex model than the table\n' + p.stdout
assert not lines_of(p, 'note   run two: the effort words'), 'a run that was not made as Codex only is told nothing of it'
kept_cfg = (pool / 'one' / 'config.json').read_text()
(pool / 'one' / 'config.json').write_text(json.dumps(dict(json.loads(kept_cfg), no_codex=True)))      # a run whose keys contradict its mode
p = check(pool, ok=False)
refused = needs.refusals(dict(json.loads(kept_cfg), no_codex=True), 'codex')
assert len(refused) == 1 and '`no_codex` is true' in refused[0], refused
bad = one(p, 'NOT OK run one: ' + refused[0])
assert bad.endswith('What to do: a run is not changed by hand; make it again under a new name from a config that says one thing') and len(lines_of(p, 'NOT OK')) == 1, p.stdout
(pool / 'one' / 'config.json').write_text(kept_cfg)
p = check(pool, ok=True)
assert one(p, 'ok     run one is pinned to this install'), 'the record of a run is no part of its pin'
two = one(p, 'note   run two: no run of this config is recorded')
assert 'trials/estimate.py' in two and 'not a forecast' in two and not re.search(r'\d+ minutes|tokens', two), two
assert one(p, 'note   run three is the minimal example.')
i = p.stdout.splitlines().index(one(p, 'note   run three: Profile base. Checks off: %s' % (', '.join(sorted(off)) or 'none')))
assert all(x.startswith('note     ') for x in p.stdout.splitlines()[i + 1:i + 1 + len(off)]), 'each check that is off, with its reason, as `scene` printed it\n' + p.stdout
assert not lines_of(p, 'note   no run in this pool yet') and len(lines_of(p, 'ok     run ')) == 3
both = json.loads(kept)
both['runs'].append(dict(rec, backend='local', models='codex', wall_minutes=111.0, source='a made-up entry of this test'))
recorded.write_text(json.dumps(both))
p = check(pool, ok=True)
est = one(p, 'note   run one is the minimal example.')
assert 'backend local, models codex' in est and '111 minutes' in est and 'a made-up entry of this test' in est and not lines_of(p, 'note   run one was made as'), est
recorded.write_text(kept)
said = run(launch, pool, 'status', ok=None).stdout.split('\n')
assert said[0] == 'backend local, models codex' and not said[1].startswith('run '), 'a run made as its pool is not named again\n' + '\n'.join(said[:4])
(pool / 'two' / 'stamp.json').write_text(json.dumps(dict(backend='local', models='claude')))
said = run(launch, pool, 'status', ok=None).stdout.split('\n')
assert said[:2] == ['backend local, models codex', 'run two was made as backend local, models claude'], said[:4]
(pool / 'two' / 'stamp.json').write_text('{"backend": "local"}')
p = run(launch, pool, 'status', ok=None)
assert 'is not the stamp of a run' in p.stdout.split('\n')[1], 'a record that is no stamp is said, never read as both\n' + p.stdout[:400]
assert one(check(pool, ok=False), 'NOT OK run two cannot be read: ')
(pool / 'two' / 'stamp.json').unlink()
# The keys pool/mkrun.py writes into a config by itself are no part of what an example is; a key of the person's is.
# The cases are made by hand, as mkrun.py of a tree that writes these keys writes them: a tree whose mkrun.py does
# write them is met only where this test runs on such a tree (the last line of this part says what this one wrote).
STAMP = dict(backend='local', models='codex')
KEEP = object()


def about(cfg, stamp=KEEP):
    """The lines of `check` about run one, with this config and this stamp (None: no stamp)."""
    (pool / 'one' / 'config.json').write_text(json.dumps(cfg, indent=1))
    if stamp is None and (pool / 'one' / 'stamp.json').exists():
        (pool / 'one' / 'stamp.json').unlink()
    elif stamp not in (None, KEEP):
        (pool / 'one' / 'stamp.json').write_text(json.dumps(stamp))
    return [x for x in check(pool, ok=None).stdout.splitlines() if re.match(r'(ok|note|NOT OK) +run one\b', x)]


def told(lines, name='one'):
    """(whether the run is told the estimate of the example, whether it is told that no run of its config is recorded)"""
    return (len([x for x in lines if x.startswith('note   run %s is the minimal example. Expected use, an estimate' % name)]),
            len([x for x in lines if x.startswith('note   run %s: no run of this config is recorded, so nothing is said of its use here' % name)]))


bare = dict((k, v) for k, v in json.loads(kept_cfg).items() if k not in precheck.WRITTEN)      # what the person's config held
assert bare == json.loads((inst / MINIMAL).read_text().replace('@INSTALL@', str(inst.resolve()))) and bare['view_s'] == 20, 'run one was made from the example'
without = about(bare, STAMP)                                    # none of the keys, beside the stamp of a local, Codex-only run
assert told(without) == (1, 0) and len([x for x in without if x.startswith('note   run one was made as backend local, models codex: ')]) == 1, without
for more in (dict(backend='local'), dict(models='codex'), dict(no_connectors=True), dict(no_connectors=False), dict(backend='local', models='codex', no_connectors=True),
             dict(backend=None, models=None)):
    got = about(dict(bare, **more))
    assert got == without, ('a run of the minimal example whose config also holds %s, as pool/mkrun.py writes it beside the stamp %s: the lines of `check` about the '
                            'run are not, byte for byte, those of the run without the key\n%s\n-- without:\n%s' % (json.dumps(more), json.dumps(STAMP), '\n'.join(got), '\n'.join(without)))
for what, cfg in (('one changed value of a key of the person\'s', dict(bare, view_s=21)),
                  ('a key of the person\'s taken out', dict((k, v) for k, v in bare.items() if k != 'view_s')),
                  ('a key more that pool/mkrun.py does not write', dict(bare, made_up_by_this_test=1))):
    got = about(dict(cfg, **STAMP))
    assert told(got) == (0, 1) and not [x for x in got if ' was made as ' in x], ('%s: such a run is not the example\'s, and no number is said of it\n%s' % (what, '\n'.join(got)))
for what, cfg, stamp in (('`backend`: "local" in the config and no stamp (the stamp is gone: such a run is read as slurm)', dict(bare, backend='local'), None),
                         ('`backend`: "slurm" in the config beside a stamp that says local', dict(bare, backend='slurm'), STAMP),
                         ('`models`: "codex" in the config and no stamp (the stamp is gone: such a run is read as both)', dict(bare, models='codex'), None),
                         ('`models`: "claude" in the config beside a stamp that says codex', dict(bare, models='claude'), STAMP)):
    got = about(cfg, stamp)
    assert told(got) == (0, 1) and not [x for x in got if ' was made as ' in x], (
        '%s: the key is not what the run\'s own stamp says, so it is no key that pool/mkrun.py wrote; the run is not held to be the example, and no recorded run of '
        'another backend or mode is told as its estimate\n%s' % (what, '\n'.join(got)))
got = about(dict(bare, backend='slurm', models='both'), None)    # what a run without a stamp is: the two keys say it, so they are left out
assert told(got) == (1, 0) and 'backend slurm, models both' in got[[x.startswith('note   run one is the minimal') for x in got].index(True)] and not [x for x in got if ' was made as ' in x], got
assert about(json.loads(kept_cfg), STAMP) == without             # and the run as it was: its config as mkrun.py of this tree wrote it, beside its stamp


def a_value(default):
    """A value for a key, from the default docs/CONFIG.md gives: the default where it is a literal that a config can
    hold, null where the page gives none, else the page's words."""
    if default == '(none)':
        return None
    try:
        v = ast.literal_eval(default)
        json.dumps(v)
        return v
    except (ValueError, SyntaxError, TypeError):
        return default


def by_hand():
    """Every key of a config that docs/CONFIG.md lists and the example does not hold, put by hand into a config that
    is otherwise the example's: such a run is not the example's, and no number is said of it. No key is named here:
    the page says them, read by its own program (configref.rows_of). Each config gets a folder made by hand (the
    config, and the stamp of a local, Codex-only run), named in POOL/runs.txt for ONE `check`. The first folder is
    the control: the config with no key more, which is the example's. The three keys of the list (DOOR) have their
    own rows above; any other name that precheck.WRITTEN holds is tried here like a key of the page, so a name too
    many in the list is seen by what `check` says, and not by the pin of `known` alone.
    (how many keys, those of them that pool/mkrun.py took out of a config it was given)"""
    page = dict((key, row['default']) for (kind, key), row in configref.rows_of(configref.DOC.read_text()).items() if kind == 'config')
    assert set(bare) <= set(page), 'docs/CONFIG.md lists every key of the minimal example (else its rows are not read here); not found: %s' % sorted(set(bare) - set(page))
    wide = sorted(k for k in set(page) | set(precheck.WRITTEN) if k not in bare and k not in DOOR)
    assert wide, 'docs/CONFIG.md lists keys of a config that the minimal example does not hold'
    kept_runs, folders = (pool / 'runs.txt').read_text(), {}     # folder -> the key its config holds beside the example's (None: the control)
    for n, key in enumerate([None] + wide):
        made = pool / ('byhand%03d' % n)
        made.mkdir()
        (made / 'config.json').write_text(json.dumps(bare if key is None else dict(bare, **{key: a_value(page[key]) if key in page else 1}), indent=1))
        (made / 'stamp.json').write_text(json.dumps(STAMP))
        folders[made.name] = key
    (pool / 'runs.txt').write_text(kept_runs + ''.join('%s\n' % (pool / name) for name in folders))
    try:
        lines = check(pool, ok=None).stdout.splitlines()
    finally:
        (pool / 'runs.txt').write_text(kept_runs)
        for name in folders:
            shutil.rmtree(pool / name)
    of = lambda name: [x for x in lines if re.match(r'(ok|note|NOT OK) +run %s\b' % name, x)]      # noqa: E731
    control = [name for name, key in folders.items() if key is None][0]
    assert told(of(control), control) == (1, 0) and len([x for x in of(control) if ' was made as backend local, models codex: ' in x]) == 1, (
        'the control of this row: a config made by hand that is the example\'s, beside the stamp %s, is the example\'s\n%s' % (json.dumps(STAMP), '\n'.join(of(control))))
    wrong = [key for name, key in folders.items() if key is not None and (told(of(name), name) != (0, 1) or [x for x in of(name) if ' was made as ' in x])]
    assert not wrong, ('%d of the %d keys of a config that docs/CONFIG.md lists and the minimal example does not hold (with them, any name of precheck.WRITTEN '
                       'beside %s): a config that is the example\'s but for that key, put there by hand, is held to be the example\'s, or is not told that no run '
                       'of its config is recorded: %s. Such a run is not the example\'s, and no number is said of it'
                       % (len(wrong), len(wide), ', '.join(DOOR), ', '.join('`%s`' % k for k in wrong)))
    return len(wide), sorted(k for k in {k for keys in TOOK.values() for k in keys} if k in wide)


wide, took = by_hand()
print('4 ok: a run of the minimal example is told the recorded run and its source; another config is told no number; waived checks are repeated. The keys that '
      'pool/mkrun.py writes into a config by itself (precheck.WRITTEN: %s, exactly the keys this test names): mkrun.py of this tree wrote %s into the %d runs this '
      'test made so far, and none that is not in the list; a config that holds them as mkrun.py writes them (`backend` and `models` as the run\'s own stamp says, '
      '`no_connectors` true or false; null for either of the first two) gets the lines of the run without them, byte for byte; one changed value, one key less or '
      'one key more of the person\'s: no number; a `backend` or a `models` that is not what the run\'s own stamp says (the stamp gone, or another one): no '
      'number; each of the %d keys of a config that docs/CONFIG.md lists and the example does not hold, put by hand into a config that is otherwise the '
      'example\'s (ONE check over a folder made by hand for each, and one for the example\'s own config): no number. Of these keys pool/mkrun.py took out of '
      'the config it was given, in a run this test made: %s; a run it made does not hold such a key'
      % (', '.join(precheck.WRITTEN), ', '.join('`%s`' % k for k in wrote) or 'no key', len(WROTE), wide, ', '.join('`%s`' % k for k in took) or 'none'))

# ---------------------------------------------------------------- 5. one model tool, on the cluster backend
def direct(inst):
    """node/box.sh of an install, started as the check starts it: with `true`, an empty home and no login.
    (whether it ended with 0, the last line it said)"""
    d = Path(tempfile.mkdtemp(dir=str(root / 'tmp')))
    for name in ('work', 'home', 'cache'):
        (d / name).mkdir()
    q = run('bash', inst / 'node' / 'box.sh', d / 'work', d / 'home', d / 'cache', 'true', ok=None,
            more={siteconf.ENV: str(inst / 'site.json')})          # the site file of the install, as launch.sh names it for `check` (need_install)
    return q.returncode == 0, ([x.strip() for x in (q.stderr or q.stdout).splitlines() if x.strip()] or ['it said nothing'])[-1]


pool, inst, sitefile = pool_of('codexonly', {'models.mode': 'codex'})
assert not written(sitefile, 'tools.claude'), 'the site file of this pool has no key of Claude Code'
got = direct(inst)
assert got == (True, 'it said nothing'), 'the sandbox of a Codex-only site starts: %r' % (got,)
started()
p = check(pool, ok=True)
seen = started()
assert seen.count('bwrap') == 1 and not [x for x in seen if x in ('nvidia-smi', 'blender-bench')] and not (pool / machine.FILE).exists(), '\n'.join(seen)
assert one(p, 'ok     the sandbox of a session starts on this machine (node/box.sh of the install, bubblewrap %s, models codex); the nodes start the same one' % bwrap)
assert not [x for x in p.stdout.splitlines()[4:] if 'Claude' in x or 'claude' in x], 'a Codex-only pool is asked for nothing of Claude\n' + p.stdout
fact('bwrap.fail', 'bwrap: setting up uid map: Permission denied\n')      # a machine that gives a normal user no user namespaces
p = check(pool, ok=False)
bad = one(p, 'NOT OK the sandbox of a session does not start (node/box.sh of the install, bubblewrap %s, models codex): bwrap: setting up uid map: Permission denied. What to do: ' % bwrap)
assert 'user namespaces' in bad and 'the one inside the Codex package' in bad and 'run `check` in a job on a node' in bad and len(lines_of(p, 'NOT OK')) == 1, p.stdout
usual()

pool, inst, sitefile = pool_of('claudeonly', {'models.mode': 'claude'})
run(launch, pool, 'scene', 'one', inst / MINIMAL, '--no-auth', '--hi', '1', '--med', '1')
given_to(pool / 'one', inst / MINIMAL)
known()
as_made = no_record(pool / 'one')                               # as in part 4: first a run without a record of its own
box_ok, words = direct(inst)                                    # what node/box.sh of this tree does with a site file that has no key of the Codex CLI
more = 0 if box_ok else 1                                       # ... and so how many NOT OK the check owes to it
started()
p = check(pool, ok=box_ok)
out = p.stdout.splitlines()
seen = started()
assert out[2].startswith('note   backend slurm, models claude (') and out[3] == 'note   models claude: no session of Codex CLI is started, so its program and its login are not looked at'
assert not written(sitefile, 'tools.codex_package') and not written(sitefile, 'logins.codex'), 'the site file of this pool has no key of the Codex CLI'
assert one(p, 'ok     Claude Code login: the login of a subscription, valid for') and one(p, 'ok     Claude Code: %s' % (site_dir / 'made-tools' / 'claude'))
assert not lines_of(p, 'note   run one: the Claude Code login lasts'), 'a login of thirty days outlasts the recorded run'
assert not [x for x in out[4:] if 'Codex' in x and not x.startswith('note   run ')], 'a Claude-only pool is asked for nothing of Codex\n' + p.stdout
# The sandbox is started once, with `true`, and the line says what that start said. The machine is measured on the
# local backend only. (The words of a line are no measure of that: the estimate below names the card of the machine
# it was recorded on, and the check's own line about the library says "sandbox". Both are right on every backend.)
assert seen.count('bwrap') == 1 and not [x for x in seen if x in ('nvidia-smi', 'blender-bench')], 'one start of the sandbox, and no look at the machine\n' + '\n'.join(seen)
if box_ok:
    assert one(p, 'ok     the sandbox of a session starts on this machine (node/box.sh of the install, bubblewrap %s, models claude); the nodes start the same one' % bwrap)
else:
    bad = one(p, 'NOT OK the sandbox of a session does not start (node/box.sh of the install, bubblewrap %s, models claude): %s. What to do: ' % (bwrap, words))
    assert 'user namespaces' in bad and 'every folder and program the site file names' in bad and words.startswith('bwrap: '), bad
assert len(lines_of(p, 'NOT OK')) == more and len([x for x in out if 'the sandbox of a session' in x]) == 1, p.stdout
assert not [x for x in out if x[7:].startswith(('Linux ', 'machine: ', 'GPU ', 'the sandbox starts', 'inside the sandbox', 'the pool ', 'Cycles ', 'disk:', 'RAM:', 'CPUs:'))], p.stdout
assert '4 x NVIDIA H100 80GB' in one(p, 'note   run one is the minimal example.') and not lines_of(p, 'note   run one was made as')
(pool / 'one' / 'stamp.json').write_text(json.dumps(dict(backend='slurm', models='claude')))      # what mkrun.py writes for a run of such a pool,
(pool / 'one' / 'config.json').write_text(as_made)              # beside the config as mkrun.py of this tree wrote it
p = check(pool, ok=box_ok)
assert one(p, 'note   run one was made as backend slurm, models claude: no run of that kind is recorded yet'), p.stdout
assert run(launch, pool, 'status', ok=None).stdout.split('\n')[0] == 'backend slurm, models claude'
cred = site_dir / 'made-logins' / 'claude' / '.credentials.json'
cred.write_text(json.dumps(dict(claudeAiOauth=dict(accessToken='stand-in-a', refreshToken='stand-in-r', expiresAt=(int(time.time()) + 66 * 60) * 1000))))
p = check(pool, ok=box_ok)                                       # it lasts the hour a start asks for, and ends before the 73 minutes of the recorded run
assert one(p, 'ok     Claude Code login: the login of a subscription, valid for 1.1 more hours (a start asks for 1)')
note = [x for x in p.stdout.splitlines() if re.match(r'note   run one: the Claude Code login lasts 6[56] more minutes; ', x)]
assert len(note) == 1 and 'the recorded run of this example took 73 minutes' in note[0] and '`claude auth login`' in note[0], p.stdout
assert 'stop behind a hold when the login ends' in note[0] and len(lines_of(p, 'NOT OK')) == more, 'said as a note: a start does not fail on it\n' + p.stdout
cred.unlink()
p = check(pool, ok=False)
bad = one(p, 'NOT OK Claude Code login (`logins.claude` of site.json): there is no file %s' % cred)
assert 'What to do: log in on this machine with `claude auth login`' in bad and len(lines_of(p, 'NOT OK')) == 1 + more, p.stdout
print('5 ok: a pool of one model tool on the cluster backend is asked for nothing of the other tool, its machine is not measured, and the sandbox '
      'of a session is started once: %s' % ('it starts for a Codex-only and for a Claude-only site' if box_ok else
                                            'it starts for a Codex-only site; for a Claude-only site node/box.sh of this tree does NOT start (%s) and '
                                            'the check says so with NOT OK' % words))

# ---------------------------------------------------------------- 7. the sandbox of the check is a session's, whatever the caller's shell holds
usual()
pool, inst, sitefile = pool_of('session', dict(LOCAL, **dict({'models.mode': 'codex'}, **HIDE)))
check(pool, ok=True)                                            # the first check of a pool measures the machine; the ones below keep that
# the folder of a check has the number of its process and a made-up end in its name, and a line holds numbers that move
steady = lambda text: re.sub(r'\d+(\.\d+)?', 'N', re.sub(r'check-\w+-\d+-\d+-\w+', 'check-X', text))


def differs(a, b):
    """The first line in which two texts differ, for the sentence of a failure."""
    a, b = steady(a).splitlines(), steady(b).splitlines()
    return next(('%r\nwhere it was\n%r' % (x, y) for x, y in zip(a, b) if x != y), '%d lines where there were %d' % (len(a), len(b)))


p = check(pool, ok=True)
first, first_words = p.stdout, (facts / 'args').read_text()
said, words = steady(first), steady(first_words)
assert precheck.NS.isdigit() and precheck.NS != '0', 'the kernel says which PID namespace this is (/proc/self/ns/pid)'
assert re.search(r'/log/check-%s-%s-\d+-\w+/' % (precheck.HOST, precheck.NS), first_words) and '/log/check-X/' in words, 'the folder of the check is not among the words of the sandbox'
p = check(pool, ok=True)                                         # a second one, nothing changed: the two must read the same, or the comparison below says nothing
assert steady((facts / 'args').read_text()) == words and steady(p.stdout) == said, 'two checks of one pool differ: ' + differs((facts / 'args').read_text() + p.stdout, first_words + first)
assert '--ro-bind\n%s\n' % (inst / 'kit') in (facts / 'args').read_text(), 'the sandbox of a session shows the kit of the install'
assert precheck.BOX_NAMES == ('BOX_PROOF', 'BOX_RO', 'BOX_KIT', 'C2V_ASSETS_ALLOWED') and precheck.BOX_KEPT == 'BOX_ASSETS'
agent = (tree / 'node' / 'agent.py').read_text()
for name in ('BOX_PROOF', 'BOX_RO', 'BOX_KIT', 'C2V_ASSETS_ALLOWED'):
    assert "env.pop('%s', None)" % name in agent, 'node/agent.py no longer drops %s before it starts a session' % name
other = root / 'another-library'
other.mkdir()
(other / 'a-file').write_text('x')
lies = {'BOX_RO': '%s:x' % (root / 'not-there'), 'BOX_KIT': str(root / 'not-there-kit'), 'BOX_PROOF': str(root / 'not-there-proof'), 'C2V_ASSETS_ALLOWED': '1'}
assert sorted(lies) == sorted(precheck.BOX_NAMES)
for name, lie in lies.items():
    p = check(pool, ok=True, more={name: lie})
    got = (facts / 'args').read_text()
    assert name not in got and (len(lie) == 1 or lie.split(':')[0] not in got), 'the caller\'s %s reached the sandbox of the check:\n%s' % (name, got)
    assert steady(got) == words and steady(p.stdout) == said, ('with %s in the caller\'s shell the check starts another sandbox, or says other lines: %s'
                                                               % (name, differs(got + p.stdout, first_words + first)))
p = check(pool, ok=True, more=lies)
assert steady((facts / 'args').read_text()) == words and steady(p.stdout) == said, 'all of them at once: ' + differs((facts / 'args').read_text() + p.stdout, first_words + first)
# The connector switch. A sandbox hands a Claude session ENABLE_CLAUDEAI_MCP_SERVERS=false by the harness's own mark
# alone (C2V_NO_CONNECTORS), and only when the mark names the session home the sandbox was given. `check` hands
# node/box.sh the caller's environment but for BOX_NAMES, so both names reach it as the caller set them. Held here:
# bubblewrap gets the same words as without them. The one way the mark could act is a home the caller can name
# beforehand. The home of a check lies in a folder made at that moment (its process and 8 characters nobody chose
# in the name), so the best a caller has is the home of the check before: that is tried as the mark, first, and
# after every check the home must be another one than the home of the check before.
# On a tree with this part alone node/box.sh reads neither name, so there the comparison of the words holds nothing that the rows
# above do not; it holds something on a tree with the part that decides the connector switch (node/box.sh names the
# mark). That a check's home is never the home of the check before is held on every tree.
NAME, MARK = 'ENABLE_CLAUDEAI_MCP_SERVERS', 'C2V_NO_CONNECTORS'
homes_in = lambda given: sorted({x for x in given.split('\n') if re.fullmatch(r'%s/check-%s-%s-\d+-\w+/home' % (re.escape(str(pool / 'log')), precheck.HOST, precheck.NS), x)})
before = homes_in((facts / 'args').read_text())
assert len(before) == 1, 'the session home node/box.sh gave bubblewrap in the check before: %s' % before
for what, make in (('the mark naming the session home of the check before', lambda home: {MARK: home}),
                   ('the mark naming the session home of the check before, and the name set to true', lambda home: {MARK: home, NAME: 'true'}),
                   ('the name set to true', lambda home: {NAME: 'true'}), ('the name set to false', lambda home: {NAME: 'false'}),
                   ('the mark set to 1', lambda home: {MARK: '1'}), ('the mark naming the log folder of the pool', lambda home: {MARK: str(pool / 'log')})):
    p = check(pool, ok=True, more=make(before[0]))
    got = (facts / 'args').read_text()
    assert NAME not in got and MARK not in got, 'with %s in the caller\'s shell the sandbox of the check is handed the connector name:\n%s' % (what, got)
    assert steady(got) == words and steady(p.stdout) == said, ('with %s in the caller\'s shell the check starts another sandbox, or says other lines: %s'
                                                               % (what, differs(got + p.stdout, first_words + first)))
    now = homes_in(got)
    assert len(now) == 1 and now != before, 'with %s: the session home of this check is the one of the check before, a name a caller can know beforehand: %s' % (what, now)
    before = now
# BOX_ASSETS is the one name a session has from the shell that started `supply`: handed on, and said
HANDS = 'a session gets the value of the shell that starts `supply`'
beside = root / 'c2v' / 'assets'
library = lambda q: [x for x in q.stdout.splitlines() if 'library of external material' in x]      # the one line of a check about the library


def shows(given):
    """The folders node/box.sh gave bubblewrap to show as the library (~/assets of a session): `given`, its words one a line."""
    w = given.split('\n')
    return [w[i + 1] for i in range(len(w) - 2) if w[i] == '--ro-bind' and w[i + 2] == siteconf.HOME + '/assets']


assert library(p) == ['ok     library of external material as the sandbox will see it: %s, the folder beside the install (this shell has no BOX_ASSETS; %s)'
                      % (beside, HANDS)], library(p)
assert shows(first_words) == [str(beside)], 'without BOX_ASSETS node/box.sh shows the folder beside the install as the library: %s' % shows(first_words)
rest = lambda text: steady('\n'.join(x for x in text.splitlines() if 'library of external material' not in x and x not in (str(beside), str(other))))
p = check(pool, ok=True, more={'BOX_ASSETS': str(other)})
got = (facts / 'args').read_text()
assert shows(got) == [str(other)], 'BOX_ASSETS of the caller\'s shell is the library node/box.sh shows, as for a session: %s' % shows(got)
assert library(p) == ['ok     library of external material as the sandbox will see it: %s, from BOX_ASSETS of this shell; %s' % (other, HANDS)], library(p)
assert rest(got) == rest(first_words) and rest(p.stdout) == rest(first), 'BOX_ASSETS changes the library and its line, nothing else: ' + differs(rest(got + p.stdout), rest(first_words + first))
p = check(pool, ok=True, more=dict(lies, BOX_ASSETS=str(other)))
assert shows((facts / 'args').read_text()) == [str(other)] and rest((facts / 'args').read_text()) == rest(first_words) and rest(p.stdout) == rest(first), 'the four and BOX_ASSETS at once'
p = check(pool, ok=True, more={'BOX_ASSETS': ''})               # set and empty is not set, as node/box.sh reads it
assert steady((facts / 'args').read_text()) == words and steady(p.stdout) == said, 'an empty BOX_ASSETS: ' + differs((facts / 'args').read_text() + p.stdout, first_words + first)
p = check(pool, ok=False, more={'BOX_ASSETS': str(root / 'no-library-here')})
bad = lines_of(p, 'NOT OK')
assert bad == ['NOT OK library of external material as the sandbox will see it: %s, from BOX_ASSETS of this shell, is no folder: the sandbox shows no library. '
               'What to do: name a folder, or unset BOX_ASSETS to use the folder beside the install; %s' % (root / 'no-library-here', HANDS)], p.stdout
assert shows((facts / 'args').read_text()) == [], 'a BOX_ASSETS that is no folder: node/box.sh shows no library'
assert 'mkdir -p' not in p.stdout, 'the line says what to do itself: the advice for a folder beside the install that is missing is not added\n' + p.stdout
# a library that would show a session what the sandbox hides: node/box.sh shows whatever folder it is given, so the check refuses it
home_dir, login_dir = site_dir / 'made-home', site_dir / 'made-logins' / 'codex'
assert siteconf.Site(sitefile).home == str(home_dir) and siteconf.Site(sitefile).flat['logins.codex'] == str(login_dir / 'auth.json') \
    and not written(sitefile, 'logins.claude')
SAFE = ("ok     inside the sandbox /home holds only the session's own home and your home %s is not visible" % home_dir,
        'ok     the pool cannot be seen from inside the sandbox (a session reaches only its own folder of it)')
UNSAID = 'note   that your home %s and the pool cannot be seen from inside the sandbox is not said here: ' % home_dir
for line in SAFE:
    assert first.splitlines().count(line) == 1 and UNSAID not in first, 'a check without BOX_ASSETS says that the home and the pool cannot be seen\n' + first
LOGIN = 'the folder of the Codex CLI login (`logins.codex` of site.json)'
EVERY = ': every session could read it as ~/assets, and the sandbox is there to hide it. What to do: '
TODO = 'name a folder that holds the material and nothing else (it may lie inside your home), or unset BOX_ASSETS to use the folder beside the install; ' + HANDS
link = root / 'link-to-home'
link.symlink_to(home_dir)
SHUT = 'a hidden folder (`box.hide` of site.json)'
assert siteconf.Site(sitefile).hide == [str(RUNS)]
all_three = 'holds your home %s and holds %s %s and holds the pool %s and holds %s %s' % (home_dir, LOGIN, login_dir, pool, SHUT, RUNS)
plain = lambda text: steady('\n'.join(x for x in text.splitlines() if 'library of external material' not in x and x not in SAFE and not x.startswith(UNSAID)))
bared = ((home_dir, home_dir, 'is your home'),                  # (BOX_ASSETS, the folder with every link followed, what it is or holds)
         (root, root, all_three),                               # the folder above the home and the pools
         (pool, pool, 'is the pool'),
         ('/', '/', all_three),
         (RUNS, RUNS, 'holds the pool %s and is %s' % (pool, SHUT)),      # the folder of `box.hide` itself
         (pool / 'log', pool / 'log', 'lies inside the pool %s' % pool),
         (login_dir, login_dir, 'is ' + LOGIN),
         (login_dir.parent, login_dir.parent, 'holds %s %s' % (LOGIN, login_dir)),
         (link, home_dir, 'is your home'))                      # a link is followed, as node/box.sh follows it
for value, folder, what in bared:
    p = check(pool, ok=False, more={'BOX_ASSETS': str(value)})
    assert shows((facts / 'args').read_text()) == [str(folder)], 'node/box.sh shows the folder it is given, whatever it is: %s' % shows((facts / 'args').read_text())
    assert lines_of(p, 'NOT OK') == ['NOT OK library of external material as the sandbox will see it: %s, from BOX_ASSETS of this shell, %s%s%s' % (folder, what, EVERY, TODO)], \
        'BOX_ASSETS=%s\n%s' % (value, p.stdout)
    assert not [x for x in p.stdout.splitlines() if x in SAFE] and 'is not visible' not in p.stdout and 'cannot be seen from inside the sandbox (' not in p.stdout, \
        'with a library that shows the home, a login or the pool, the check still says that they cannot be seen (BOX_ASSETS=%s)\n%s' % (value, p.stdout)
    assert lines_of(p, UNSAID) == [UNSAID + 'with %s as its library a session could read as ~/assets what the sandbox hides (the line about the library above)' % folder], p.stdout
    assert 'mkdir -p' not in p.stdout and plain(p.stdout) == plain(first), 'BOX_ASSETS=%s: another line changed: %s' % (value, differs(plain(p.stdout), plain(first)))
link.unlink()
os.rename(beside, root / 'assets.aside')                        # the folder beside the install is a link to the home: the same refusal, said of that folder
beside.symlink_to(home_dir)
p = check(pool, ok=False)
assert lines_of(p, 'NOT OK') == ['NOT OK library of external material as the sandbox will see it: %s, the folder beside the install, is your home%s'
                                 'make the folder beside the install a folder of its own, not a link to one of these; %s' % (home_dir, EVERY, HANDS)], p.stdout
assert not [x for x in p.stdout.splitlines() if x in SAFE] and len(lines_of(p, UNSAID)) == 1 and 'mkdir -p' not in p.stdout and plain(p.stdout) == plain(first), p.stdout
beside.unlink()
os.rename(root / 'assets.aside', beside)
p = check(pool, ok=False, more={'BOX_ASSETS': 'another-library'}, cwd=str(root))       # a relative name: this check reads it from here, a session from its worker's folder
assert lines_of(p, 'NOT OK') == ['NOT OK library of external material as the sandbox will see it: BOX_ASSETS of this shell is the relative path another-library: this check '
                                 'reads it as %s, a session reads it from the folder of its worker. What to do: give an absolute path, or unset BOX_ASSETS to use the '
                                 'folder beside the install; %s' % (other, HANDS)], p.stdout
assert not [x for x in p.stdout.splitlines() if x in SAFE] and plain(p.stdout) == plain(first) and lines_of(p, UNSAID) == [
    UNSAID + 'BOX_ASSETS of this shell is a relative path, and a session reads it from another folder than this check (the line about the library above)'], p.stdout
mine = home_dir / 'library-of-mine'                             # a folder inside the home is the person's choice
mine.mkdir()
(mine / 'a-file').write_text('x')
p = check(pool, ok=True, more={'BOX_ASSETS': str(mine)})
assert shows((facts / 'args').read_text()) == [str(mine)]
assert library(p) == ['ok     library of external material as the sandbox will see it: %s, from BOX_ASSETS of this shell; %s; it lies inside your home: a session can read '
                      'that folder and nothing above it' % (mine, HANDS)], library(p)
assert [x for x in p.stdout.splitlines() if x in SAFE] == list(SAFE) and not lines_of(p, UNSAID) and plain(p.stdout) == plain(first), \
    'a library inside the home: the two sentences about the home and the pool are said, and no other line changes\n' + p.stdout
shutil.rmtree(mine)
# a folder beside the home, and one beside the pool, whose names only begin like theirs: neither is inside
for sibling in (site_dir / 'made-home-2', RUNS / (pool.name + '-2')):
    sibling.mkdir()
    (sibling / 'a-file').write_text('x')
    p = check(pool, ok=True, more={'BOX_ASSETS': str(sibling)})
    assert library(p) == ['ok     library of external material as the sandbox will see it: %s, from BOX_ASSETS of this shell; %s' % (sibling, HANDS)], library(p)
    assert [x for x in p.stdout.splitlines() if x in SAFE] == list(SAFE) and not lines_of(p, UNSAID) and plain(p.stdout) == plain(first), p.stdout
    shutil.rmtree(sibling)
# a second pool: the login is named through a link to a folder, the file there is a link into another folder, a second
# folder is hidden, and the pool is also reached through a link
vault, held, by_link, shut = root / 'vault', root / 'login-held', root / 'login-by-link', root / 'keep' / 'shut'
for d in (vault, held, shut / 'inner-lib'):
    d.mkdir(parents=True)
(vault / 'auth.json').write_text(CODEX_LOGIN)
(held / 'auth.json').symlink_to(vault / 'auth.json')
by_link.symlink_to(held)
for f in (shut / 'a-hidden-file', shut / 'inner-lib' / 'a-file'):
    f.write_text('x')
pool2, inst2, sitefile2 = pool_of('linked', dict(LOCAL, **{'models.mode': 'codex', 'box.hide': [str(RUNS), str(shut)], 'logins.codex': str(by_link / 'auth.json')}))
check(pool2, ok=True)
usual2 = check(pool2, ok=True).stdout
assert [x for x in usual2.splitlines() if x in SAFE] == list(SAFE), usual2
by_pool_link = root / 'pool-by-link'
by_pool_link.symlink_to(pool2)
LINKED = 'the folder the Codex CLI login is a link into (`logins.codex` of site.json)'
second = ((pool2, held, held, 'is ' + LOGIN),                   # (the pool as it is typed, BOX_ASSETS, with every link followed, what it is or holds)
          (pool2, by_link, held, 'is ' + LOGIN),
          (pool2, vault, vault, 'is ' + LINKED),
          (by_pool_link, pool2, pool2, 'is the pool'),
          (pool2, shut, shut, 'is ' + SHUT),
          (pool2, shut.parent, shut.parent, 'holds %s %s' % (SHUT, shut)))
for typed, value, folder, what in second:
    p = check(typed, ok=False, more={'BOX_ASSETS': str(value)})
    assert shows((facts / 'args').read_text()) == [str(folder)], shows((facts / 'args').read_text())
    assert lines_of(p, 'NOT OK') == ['NOT OK library of external material as the sandbox will see it: %s, from BOX_ASSETS of this shell, %s%s%s' % (folder, what, EVERY, TODO)], \
        'pool %s, BOX_ASSETS=%s\n%s' % (typed, value, p.stdout)
    assert not [x for x in p.stdout.splitlines() if x in SAFE] and len(lines_of(p, UNSAID)) == 1 and 'mkdir -p' not in p.stdout, p.stdout
    assert typed != pool2 or plain(p.stdout) == plain(usual2), 'BOX_ASSETS=%s: another line changed: %s' % (value, differs(plain(p.stdout), plain(usual2)))
p = check(pool2, ok=True, more={'BOX_ASSETS': str(shut / 'inner-lib')})          # inside a hidden folder: the usual place of a library on a cluster
assert shows((facts / 'args').read_text()) == [str(shut / 'inner-lib')]
assert library(p) == ['ok     library of external material as the sandbox will see it: %s, from BOX_ASSETS of this shell; %s' % (shut / 'inner-lib', HANDS)], library(p)
assert [x for x in p.stdout.splitlines() if x in SAFE] == list(SAFE) and not lines_of(p, UNSAID) and plain(p.stdout) == plain(usual2), p.stdout
# the same of the function, handed the pool by its link (tools/launch.sh follows the links of POOL before it asks): every place is the real one
kept = precheck.guarded(siteconf.Site(sitefile2), by_pool_link)
assert kept == [('your home', str(home_dir)), (LOGIN, str(held)), (LINKED, str(vault)), ('the pool', str(pool2))], kept
assert precheck.hidden(siteconf.Site(sitefile2)) == [(SHUT, str(RUNS)), (SHUT, str(shut))]
assert not precheck._holds(str(pool2), str(pool2) + '-2') and precheck._holds(str(pool2), str(pool2 / 'log')) and precheck._holds(str(pool2), str(pool2))
by_pool_link.unlink()
# a folder of `box.hide` that the site file names through a LINK: the place is the real one, and a library that is the real folder, or holds it, is
# told so. Asked of the functions, with the site file of the second pool and that one entry changed to an ABSOLUTE link: no row of `check` can hold
# that, because over such a name the real bubblewrap starts no sandbox at all and the check says NOT OK for that (the stand-in here would start)
shut_by_link, site_by_link = root / 'shut-by-link', site_dir / 'hide-by-link.json'
shut_by_link.symlink_to(shut)
through = json.loads(Path(sitefile2).read_text())
through['box']['hide'] = [str(RUNS), str(shut_by_link)]
site_by_link.write_text(json.dumps(through, indent=1))
through = siteconf.Site(site_by_link)
assert through.hide == [str(RUNS), str(shut_by_link)] and os.path.islink(through.hide[1]), through.hide
assert precheck.hidden(through) == [(SHUT, str(RUNS)), (SHUT, str(shut))], precheck.hidden(through)
was = os.environ.get('BOX_ASSETS')
for value, bares in ((shut, ['is ' + SHUT]), (shut_by_link, ['is ' + SHUT]), (shut.parent, ['holds %s %s' % (SHUT, shut)]), (shut / 'inner-lib', [])):
    os.environ['BOX_ASSETS'] = str(value)
    lib = precheck.shown(through, pool2, inst2)
    assert lib['folder'] == os.path.realpath(str(value)) and lib['bares'] == bares, 'box.hide names a link, BOX_ASSETS=%s: %s' % (value, lib)
os.environ.pop('BOX_ASSETS')
if was is not None:
    os.environ['BOX_ASSETS'] = was
shut_by_link.unlink()
site_by_link.unlink()
# and through `check` itself, on a third pool, with a name over which a sandbox does start: the site file names the hidden folder through a RELATIVE
# link above it (the real bubblewrap starts over such a name and hides the folder: tests/more/port_pe_box.py, case 10, asks the same rows of it).
# A library that is the folder by its real path or by the name of the site file, or that holds it, is refused; one inside it is ok
kept_real, kept_by_link = root / 'kept-real', root / 'kept-by-link'
(kept_real / 'inner' / 'inner-lib').mkdir(parents=True)
for f in (kept_real / 'inner' / 'a-hidden-file', kept_real / 'inner' / 'inner-lib' / 'a-file'):
    f.write_text('x')
kept_by_link.symlink_to(kept_real.name)                         # a relative link, beside the folder it leads to
pool3, inst3, sitefile3 = pool_of('hidden-by-link', dict(LOCAL, **{'models.mode': 'codex', 'box.hide': [str(RUNS), str(kept_by_link / 'inner')]}))
assert os.readlink(kept_by_link) == kept_real.name and siteconf.Site(sitefile3).hide == [str(RUNS), str(kept_by_link / 'inner')]
check(pool3, ok=True)
p = check(pool3, ok=True)
usual3, words3 = p.stdout, (facts / 'args').read_text().split('\n')
assert [x for x in usual3.splitlines() if x in SAFE] == list(SAFE) and not lines_of(p, 'NOT OK') and not lines_of(p, UNSAID), usual3
assert [words3[i + 1] for i in range(len(words3) - 1) if words3[i] == '--tmpfs' and 'kept-' in words3[i + 1]] == [str(kept_by_link / 'inner')], \
    'node/box.sh tells bubblewrap to hide the folder by the name the site file gives it'
third = ((kept_real / 'inner', kept_real / 'inner', 'is ' + SHUT),         # (BOX_ASSETS, with every link followed, what it is or holds)
         (kept_by_link / 'inner', kept_real / 'inner', 'is ' + SHUT),
         (kept_real, kept_real, 'holds %s %s' % (SHUT, kept_real / 'inner')),
         (kept_by_link, kept_real, 'holds %s %s' % (SHUT, kept_real / 'inner')))
for value, folder, what in third:
    p = check(pool3, ok=False, more={'BOX_ASSETS': str(value)})
    assert shows((facts / 'args').read_text()) == [str(folder)], shows((facts / 'args').read_text())
    assert lines_of(p, 'NOT OK') == ['NOT OK library of external material as the sandbox will see it: %s, from BOX_ASSETS of this shell, %s%s%s' % (folder, what, EVERY, TODO)], \
        'box.hide names the folder through a relative link, BOX_ASSETS=%s\n%s' % (value, p.stdout)
    assert not [x for x in p.stdout.splitlines() if x in SAFE] and len(lines_of(p, UNSAID)) == 1 and 'mkdir -p' not in p.stdout and plain(p.stdout) == plain(usual3), \
        'BOX_ASSETS=%s: %s' % (value, differs(plain(p.stdout), plain(usual3)))
p = check(pool3, ok=True, more={'BOX_ASSETS': str(kept_real / 'inner' / 'inner-lib')})
assert shows((facts / 'args').read_text()) == [str(kept_real / 'inner' / 'inner-lib')]
assert library(p) == ['ok     library of external material as the sandbox will see it: %s, from BOX_ASSETS of this shell; %s' % (kept_real / 'inner' / 'inner-lib', HANDS)], library(p)
assert [x for x in p.stdout.splitlines() if x in SAFE] == list(SAFE) and not lines_of(p, UNSAID) and plain(p.stdout) == plain(usual3), p.stdout
for secret in ('stand-in', 'access_token', 'refresh', mid):
    assert secret not in usual2, 'the check of a login that is a link prints a part of it'
# the same sentences for the folder beside the install, asked of the function: there the home of a person holds the install
assert precheck.library(True, precheck.LIBRARY + str(beside), dict(named=False, name='', relative=False, folder=str(beside), bares=[], within=True)) == (
    True, 'library of external material as the sandbox will see it: %s, the folder beside the install (this shell has no BOX_ASSETS; %s); it lies inside your home: a session '
          'can read that folder and nothing above it' % (beside, HANDS))
assert check(pool, ok=True).stdout.splitlines().count(SAFE[0]) == 1
print('7 ok: with %s set to a lie in the caller\'s shell, each alone and all at once, node/box.sh gets the same words and the check says the same lines; '
      'the same with the connector name and its mark in the caller\'s shell, also when the mark names the session home of the check before, and no check has '
      'the home of the check before; '
      'BOX_ASSETS is handed on as `supply` hands it to a session: node/box.sh shows that folder as the library, the line names it and says where the name came '
      'from, and nothing else changes; without it the line says it is the folder beside the install; a name that is no folder is NOT OK; %d folders that '
      'would show a session the home, the login or the pool (the home, a folder above it, the pool, /, a folder that holds the pool or lies inside it, the '
      'folder of the login and the one above it, a link to the home) are NOT OK each, with the folder and what it is or holds, and so is the folder beside '
      'the install as a link to the home: the two sentences about the home and the pool are then not said; a relative name is NOT OK; a folder inside the '
      'home is ok and said as that; a folder beside the home or the pool whose name begins like theirs is ok; on a pool whose login is named through a '
      'link and is a link itself, and which is reached through a link, %d more are NOT OK (the folder of the name, the link to it, the folder the real '
      'file lies in, the pool by its real path, a second folder of `box.hide` and the one above it), and a folder inside the hidden one is ok; a folder '
      'of `box.hide` named through a link is the real folder for the function that lists what is hidden and for the library; on a pool whose site '
      'file names a hidden folder through a relative link above it, %d more are NOT OK through `check` (the folder by its real path and by the name of '
      'the site file, the folder above it by both), and a folder inside it is ok'
      % (', '.join(sorted(lies)), len(bared), len(second), len(third)))

# ---------------------------------------------------------------- 8. a killed check, and what the next one removes
logs = pool / 'log'
assert not list(logs.glob('check-*'))
fact('bwrap.hold', 'x')
(facts / 'args').unlink()                                       # the stand-in writes it when node/box.sh has started it
q = subprocess.Popen([str(launch), str(pool), 'check'], env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)
until = time.time() + 120
while time.time() < until and q.poll() is None and not (facts / 'args').exists():
    time.sleep(0.2)
assert q.poll() is None and (facts / 'args').exists(), 'the check did not reach the start of its sandbox'
os.killpg(q.pid, signal.SIGKILL)                                # the check, node/box.sh and the sandbox: all at once, nothing is cleaned up
q.wait()
(facts / 'bwrap.hold').unlink()
left = list(logs.glob('check-*'))
assert len(left) == 1 and re.fullmatch(r'check-%s-%s-\d+-\w+' % (precheck.HOST, precheck.NS), left[0].name), 'a killed check leaves its one folder: %s' % [x.name for x in left]
files = sorted(str(x.relative_to(left[0])) for x in left[0].rglob('*') if not x.is_dir())
assert files == ['work/probe.paths', 'work/probe.py', 'work/probe.sh'] and not list((left[0] / 'home').iterdir()), 'what a killed check leaves: %s' % files
for x in files:
    for secret in ('stand-in', 'access_token', 'refresh', mid):
        assert secret not in (left[0] / x).read_text(), 'a killed check leaves a part of a login in %s' % x
p = check(pool, ok=True)                                         # check() asks that no folder check-* is left
assert steady(p.stdout) == said, p.stdout
old = logs / 'check-another_machine-1-1-old_gone'               # a check's name, of another machine: only its age counts
mine, far = logs / ('check-%s-%s-%d-live_one' % (precheck.HOST, precheck.NS, os.getpid())), logs / 'check-another_machine-1-1-far_away'
ended = subprocess.Popen(['true'])
ended.wait()                                                    # a process number that names no process here
assert not os.path.exists('/proc/%d' % ended.pid)
elsewhere = logs / ('check-%s-1%s-%d-other_ns' % (precheck.HOST, precheck.NS, ended.pid))      # this machine, another PID namespace
gone_here = logs / ('check-%s-%s-%d-ended_01' % (precheck.HOST, precheck.NS, ended.pid))       # this machine, this PID namespace, no such process
# another machine whose PID namespace has the number of this one (the first PID namespace has the same number on every Linux machine) and whose
# process number names no process here: the folder of a check that RUNS there. The name of the machine is the one thing that keeps it
same_ns = logs / ('check-another_machine-%s-%d-far_same' % (precheck.NS, ended.pid))
# of another machine, a minute older and a minute younger than a start of the sandbox can last: 15 minutes, as the guide says
aged, fresh = logs / 'check-another_machine-1-1-aged_16m', logs / 'check-another_machine-1-1-aged_14m'
# not a check's: a person's folder, a name one character longer than an earlier check's, a name like a check's of today with a longer end,
# two names of the shape an earlier tree gave its folder (check- and eight characters), one of them a date, and a name with `-` where a check's
# has the machine (HOST has letters, digits and `_` only)
person, longer, nearly = logs / 'check-notes-of-a-person', logs / 'check-leftovers', logs / ('check-%s-%s-%d-ended_012' % (precheck.HOST, precheck.NS, ended.pid))
earlier, dated, hyphens = logs / 'check-leftover', logs / 'check-20261225', logs / 'check-my-notes-1-2-abcdefgh'
others = (person, longer, nearly, earlier, dated, hyphens)
for d in (old, mine, far, elsewhere, gone_here, same_ns, aged, fresh) + others:
    (d / 'home').mkdir(parents=True)
    assert bool(precheck.MADE_HERE.fullmatch(d.name)) == (d not in others), d.name
assert not hasattr(precheck, 'MADE_EARLIER') and all(re.fullmatch(r'check-[a-z0-9_]{8}', d.name) for d in (earlier, dated))
for d in (person, dated, hyphens):
    (d / 'a-note').write_text('kept')
for d in (old,) + others:
    os.utime(d, (time.time() - 3600,) * 2)
assert precheck.BOX_SECONDS * 1.5 < 3600 and 14 * 60 < precheck.BOX_SECONDS * 1.5 < 16 * 60
os.utime(aged, (time.time() - 16 * 60,) * 2)
os.utime(fresh, (time.time() - 14 * 60,) * 2)
p = run(launch, pool, 'check')
assert steady(p.stdout) == said, p.stdout
assert sorted(x.name for x in logs.glob('check-*')) == sorted(x.name for x in (mine, far, elsewhere, same_ns, fresh) + others), \
    'the next check removes what is older than a start can last and what a process of this PID namespace left that is gone, and leaves what may be of a check that runs, ' \
    'and every folder whose name no check makes: %s' % sorted(x.name for x in logs.glob('check-*'))
for d in (person, dated, hyphens):
    assert (d / 'a-note').read_text() == 'kept' and (d / 'home').is_dir(), 'a folder that is not a check\'s keeps what is in it: %s' % d.name
# where the kernel does not say the PID namespace (NS is '0') a process number proves nothing: a young folder of this machine with that number and
# a process number that names no process stays. Asked of the function: no `check` of this test can be given such a kernel
unknown = logs / ('check-%s-0-%d-ns_zero_' % (precheck.HOST, ended.pid))
(unknown / 'home').mkdir(parents=True)
assert precheck.MADE_HERE.fullmatch(unknown.name), unknown.name
was_ns, precheck.NS = precheck.NS, '0'
try:
    removed = precheck.leftovers(logs)
finally:
    precheck.NS = was_ns
assert removed == [] and unknown.is_dir(), 'with no PID namespace told, the sweep removed %s' % removed
for d in (mine, far, elsewhere, same_ns, fresh, unknown) + others:
    shutil.rmtree(d)                                            # this test's own folders
print('8 ok: a check killed while its sandbox runs leaves its folder (the three files of the questions, an empty home, no login) and the next check '
      'removes it; a folder older than a start can last is removed too (of another machine: 16 minutes old is removed, 14 minutes old stays), and one '
      'of this PID namespace whose process is gone; one of a process that lives, of another machine (also with this machine\'s namespace number and a '
      'process number that names no process here), of another PID namespace of this machine, or young stays; a folder check-* whose name no check '
      'makes (a person\'s, with a file; two names one character longer than a check\'s; two of the shape an earlier tree gave, check- and eight '
      'characters, one a date with a file; one with `-` where a check\'s name has the machine, with a file), an hour old, stays with what is in it; '
      'with no PID namespace told (asked of the function) a young folder of a process that is gone stays')

# ---------------------------------------------------------------- 9. the connector switch
usual()
(site_dir / 'made-logins' / 'claude' / '.credentials.json').write_text(CLAUDE_LOGIN)       # part 5 took it away
# Every Python process that starts with this folder on its path counts the calls of siteconf.connectors_new it makes
# and, when it ends, writes that number and whether it loaded pool/precheck.py as one line of the file PE_TALLY names.
script(root / 'count' / 'sitecustomize.py', """import atexit
import os
import sys

if os.environ.get('PE_TALLY'):
    calls = [0]

    def seen(frame, event, arg):
        if event == 'call' and frame.f_code.co_name == 'connectors_new' and os.path.basename(frame.f_code.co_filename) == 'siteconf.py':
            calls[0] += 1

    def tell():
        with open(os.environ['PE_TALLY'], 'a') as f:
            f.write('%d %d\\n' % (calls[0], 'precheck' in sys.modules))

    sys.setprofile(seen)
    atexit.register(tell)
""", mode=0o644)
TALLY = facts / 'tally'
COUNTED = dict(PYTHONPATH=os.pathsep.join([str(root / 'count')] + ([env['PYTHONPATH']] if env.get('PYTHONPATH') else [])), PE_TALLY=str(TALLY))


def counted(pool, ok=None):
    """`check` of a pool with every Python process it starts counted: the check, how often siteconf.connectors_new
    was called in them, how many of them loaded pool/precheck.py, and the programs of the stand-in machine it started."""
    TALLY.write_text('')
    started()
    p = check(pool, ok=ok, more=COUNTED)
    rows = [x.split() for x in TALLY.read_text().splitlines()]
    assert rows and all(len(r) == 2 for r in rows), 'no Python process of the check was counted: %s' % rows
    return p, sum(int(r[0]) for r in rows), sum(int(r[1]) for r in rows), started()


SWITCH = 'note   a run made here now, with a config that does not name the key: the connector switch (`no_connectors`) is '
IDLE = '. With models codex the switch has nothing to act on'
HAS = hasattr(siteconf, 'connectors_new')


def inst_of(pool):
    return (pool / 'install').resolve()


def asked(pool):
    """What siteconf.connectors_new() of the pool's install answers with the pool's site file in force, as `check`
    has it: [put, on, why] for a run that is made there now. Asked in a process of its own."""
    q = run(sys.executable, '-B', '-c', 'import json, sys\nsys.path.insert(0, sys.argv[1])\nimport siteconf\nprint(json.dumps(siteconf.connectors_new()))',
            inst_of(pool), more={siteconf.ENV: str(inst_of(pool) / 'site.json')})
    return json.loads(q.stdout)


def without(p, line):
    """The output of a check with one line taken out, as same_as_reference reads it."""
    rest = p.stdout.split('\n')
    rest.remove(line)
    return subprocess.CompletedProcess(p.args, p.returncode, '\n'.join(rest), p.stderr)


START = 'import sys\nsys.path.insert(0, sys.argv[1])\nimport c2vtree  # noqa: F401\nimport lib\nlib.init(sys.argv[2])\n'
DECIDE = ('import json, sys\nfrom pathlib import Path\nsys.path.insert(0, sys.argv[1])\nimport siteconf\nr = Path(sys.argv[2])\n'
          'print(json.dumps(siteconf.connectors(json.loads((r / "config.json").read_text()), siteconf.made(r))))\n')


def then_made(pool, name='madenow'):
    """A run made on the pool now from a config that does not name the key (the launcher's `scene`, so pool/mkrun.py
    of the pool's install), and one process started on it as a scheduler starts (lib.init of that install, with the
    site file the launcher names; no session is started). What the run then holds: (its config, RUN/connectors.json
    or None where it wrote none, [on, why] as siteconf.connectors of the install answers for that config and the
    stamp of the run)."""
    inst, r = inst_of(pool), pool / name
    assert 'no_connectors' not in json.loads((inst / MINIMAL).read_text())
    run(launch, pool, 'scene', name, inst / MINIMAL, '--no-auth', '--hi', '1', '--med', '1')
    given_to(r, inst / MINIMAL)
    known()
    here = {siteconf.ENV: str(inst / 'site.json')}
    run(sys.executable, '-B', '-c', START, inst, r, more=here)
    record = r / siteconf.CONNECTORS
    return (json.loads((r / 'config.json').read_text()), json.loads(record.read_text()) if record.exists() else None,
            json.loads(run(sys.executable, '-B', '-c', DECIDE, inst, r, more=here).stdout))


# a pool without a choice: nothing of this module's is loaded, and the lines are those of v0.1.0 (both tools are logged in again)
quiet = {}
for name, runs_of in (('plain', ['one']), ('written', ['one'])):
    pool = RUNS / name
    p, calls, loaded, seen = counted(pool, ok=True)
    same_as_reference(p, reference(inst_of(pool), inst_of(pool) / 'site.json', runs_of), name + ', with every Python process counted')
    assert loaded == 0 and calls == 0, 'the check of a pool without a choice loads pool/precheck.py %d times and asks for the connector switch %d times' % (loaded, calls)
    assert not [x for x in seen if x in ('nvidia-smi', 'bwrap', 'blender-bench')]
    quiet[name] = len([x for x in seen if x.startswith('python3')])
p, calls, loaded, seen = counted(RUNS / 'codexonly', ok=True)
assert loaded == 1, 'the check of a pool that chose loads pool/precheck.py in one process: %d' % loaded
assert calls == (1 if HAS else 0), calls
if not HAS:
    for name in ('plain', 'written', 'codexonly', 'home'):
        assert 'no_connectors' not in check(RUNS / name).stdout, 'a tree without the connector switch says nothing of it: %s' % name
    print('9 NOT MADE: the site reader of this tree has no function connectors_new: this tree has no connector switch, `check` says no line about it, and the '
          'rows of that line (a site that names `models.no_connectors`, a pool that chose, the words of the function, a run then made, its record and what '
          '`check` then says of that run) cannot be made '
          'here. NOT MADE with them: the one run whose `no_connectors` pool/mkrun.py wrote and `check` then read, true and false (no pool/mkrun.py of this '
          'tree writes the key; it is made on a tree that holds the connector switch). Made: the check of '
          'a pool without a choice loads no pool/precheck.py (%d Python process each), the check of a pool that chose loads it once' % quiet['plain'])
else:
    for name in ('plain', 'written'):
        assert asked(RUNS / name) == [None, False, None], 'a site without a choice that names nothing: no reason, so no line'
    # the cluster path with both tools, and the site file names the key: one note, the third line, and everything else as always
    for name, value, state in (('switch-on', True, 'on'), ('switch-off', False, 'off'), ('switch-null', None, None)):
        pool, inst, sitefile = pool_of(name, {'models.no_connectors': value})
        assert json.loads(sitefile.read_text())['models']['no_connectors'] is value and not siteconf.Site(sitefile).flat.get('backend')
        put, on, why = asked(pool)
        p, calls, loaded, seen = counted(pool, ok=True)
        assert not [x for x in seen if x in ('nvidia-smi', 'bwrap', 'blender-bench')] and not (pool / machine.FILE).exists(), '\n'.join(seen)
        assert len([x for x in seen if x.startswith('python3')]) == quiet['plain'], 'the line starts no process: %s' % seen
        assert not (pool / 'log').exists() or not list((pool / 'log').iterdir()), 'the check of a pool without a choice writes nothing into it'
        if state is None:                                           # null names nothing: the file is one without the key
            assert (put, on, why) == (None, False, None) and (calls, loaded) == (0, 0), (put, on, why, calls, loaded)
            same_as_reference(p, reference(inst, sitefile, []), name)
            continue
        assert (put, on) == (value, value) and why, (put, on, why)
        line = SWITCH + '%s: %s (docs/PERSONAL.md)' % (state, why)
        assert p.stdout.splitlines()[2] == line and one(p, SWITCH) == line, 'the third line of the check says the switch, once, in the words of siteconf.connectors_new\n' + p.stdout
        same_as_reference(without(p, line), reference(inst, sitefile, []), name + ', the line about the switch taken out')
        assert (calls, loaded) == (1, 1), 'the function is asked once, in one process: %s' % ((calls, loaded),)
    # a pool that chose: the line stands after the line about the account. One machine and one tool on the cluster backend are on by
    # default; a pool without a session the switch acts on is told so, a pool of Claude Code alone is not. (The first pool is
    # asked for the line only: what else its check says now is the matter of parts 2 to 4.)
    for name, ok, idle in (('home', None, IDLE), ('codexonly', True, IDLE), ('claudeonly', box_ok, '')):
        pool = RUNS / name
        put, on, why = asked(pool)
        assert put is None and on is True and why, (name, put, on, why)
        p, calls, loaded, seen = counted(pool, ok=ok)
        out = p.stdout.splitlines()
        line = SWITCH + 'on: %s%s (docs/PERSONAL.md)' % (why, idle)
        assert one(p, SWITCH) == line and out.index(line) == out.index(one(p, 'note   your account: ')) + 1, '%s: the line about the switch\n%s' % (name, p.stdout)
        assert (calls, loaded) == (1, 1), (name, calls, loaded)
    # a pool that chose and whose site file says false: off, in the words about the site file
    pool, inst, sitefile = pool_of('switch-off-codex', {'models.mode': 'codex', 'models.no_connectors': False})
    put, on, why = asked(pool)
    assert (put, on) == (False, False) and why, (put, on, why)
    p = check(pool, ok=True)
    assert one(p, SWITCH) == SWITCH + 'off: %s%s (docs/PERSONAL.md)' % (why, IDLE), p.stdout
    # and one whose site file says true: on, in the words about the site file (not the words of the default of such a pool)
    pool, inst, sitefile = pool_of('switch-on-codex', {'models.mode': 'codex', 'models.no_connectors': True})
    put, on, why = asked(pool)
    assert (put, on) == (True, True) and why and why != asked(RUNS / 'codexonly')[2], (put, on, why)
    p = check(pool, ok=True)
    assert one(p, SWITCH) == SWITCH + 'on: %s%s (docs/PERSONAL.md)' % (why, IDLE), p.stdout
    # A run then made, and what it records at its start. `check` is asked first: its note is about a run made now.
    made_now = {}                                                   # pool -> the keys pool/mkrun.py wrote by itself into the config of the run made there
    same_lines = {}                                                 # pool -> the value of the key mkrun.py wrote, where the lines of `check` were held against the run without it
    for name, value, idle in (('switch-on', True, ''), ('switch-off', False, ''), ('switch-off-codex', False, IDLE), ('switch-on-codex', True, IDLE),
                              ('home', None, IDLE), ('codexonly', None, IDLE), ('claudeonly', None, '')):
        pool, tail = RUNS / name, idle + ' (docs/PERSONAL.md)'
        state, _, rest = one(check(pool), SWITCH)[len(SWITCH):].partition(': ')
        assert state in ('on', 'off') and rest.endswith(tail), (name, state, rest)
        why = rest[:-len(tail)]
        assert why == asked(pool)[2], name
        cfg, record, decided = then_made(pool)
        if value is None:                                           # nothing names the key: mkrun.py writes none, and the stamp decides
            assert 'no_connectors' not in cfg, '%s: no key names the switch, and the run made there has one in its config: %s' % (name, cfg.get('no_connectors'))
        else:                                                       # the site file names it: the run made there gets that value in its config, as the note says
            assert 'no_connectors' in cfg and cfg['no_connectors'] is value, \
                '%s: the note says "%s"; the config of the run made there %s' % (name, why, 'holds %s' % json.dumps(cfg['no_connectors']) if 'no_connectors' in cfg else 'does not name the key')
        assert record is not None and sorted(record) == ['on', 'why'] and isinstance(record['on'], bool), '%s: RUN/%s of the run made there: %s' % (name, siteconf.CONNECTORS, record)
        assert state == ('on' if record['on'] else 'off'), \
            '%s: `check` said that a run made now gets the switch %s; the run made then records %s' % (name, state, 'on' if record['on'] else 'off')
        assert [record['on'], record['why']] == decided, '%s: the record of the run is what the function answers for its config and its stamp: %s, %s' % (name, record, decided)
        if value is None:
            assert record['why'] == why, '%s: nothing names the key, and the note and the record give two reasons:\n %s\n %s' % (name, why, record['why'])
        else:
            assert json.dumps(value) in why and json.dumps(value) in record['why'], (name, why, record['why'])
        # The run just made is the minimal example's, made by pool/mkrun.py of the pool's install. A pool that chose is told so by `check`,
        # with whatever mkrun.py wrote into the config by itself: where the site file names the switch that is `no_connectors`, written by
        # mkrun.py and by no hand. A pool without a choice gets the lines of v0.1.0, which say nothing of what a run is expected to use.
        made_now[name] = WROTE[pool / 'madenow']
        assert ('no_connectors' in made_now[name]) == (value is not None), '%s: pool/mkrun.py wrote %s into the config of the run made there' % (name, made_now[name])
        about_it = [x for x in check(pool).stdout.splitlines() if re.match(r'(ok|note|NOT OK) +run madenow\b', x)]
        chose = name not in ('switch-on', 'switch-off')
        assert told(about_it, 'madenow') == ((1, 0) if chose else (0, 0)), (
            '%s: the run made there now from the minimal example by pool/mkrun.py, which wrote %s into its config by itself, %s\n%s'
            % (name, ', '.join('`%s`' % k for k in made_now[name]) or 'no key',
               'is the example\'s: `check` tells it the recorded run of the example, once, and does not say that no run of its config is recorded' if chose else
               'is on a pool without a choice: the lines of 84f8122 say nothing of what a run is expected to use', '\n'.join(about_it)))
        if chose and value is not None:
            # ONE run, the whole way: the site file names the key, pool/mkrun.py made the run and wrote the key into its config (no hand did),
            # and `check` has just read that config. Now the same run with that one key taken out of its config by hand (put back after): the
            # lines of `check` about the run are the same, byte for byte.
            conf = pool / 'madenow' / 'config.json'
            as_made = conf.read_bytes()
            assert json.loads(as_made) == cfg and cfg['no_connectors'] is value and 'no_connectors' in made_now[name], (name, cfg.get('no_connectors'), made_now[name])
            try:
                conf.write_text(json.dumps(dict((k, v) for k, v in cfg.items() if k != 'no_connectors')))
                bare_run = [x for x in check(pool).stdout.splitlines() if re.match(r'(ok|note|NOT OK) +run madenow\b', x)]
            finally:
                conf.write_bytes(as_made)
            assert told(bare_run, 'madenow') == (1, 0) and about_it == bare_run, (
                '%s: the run pool/mkrun.py made there holds `no_connectors` %s in its config, written by mkrun.py. The lines of `check` about that run are not, '
                'byte for byte, its lines about the same run with the key taken out of the config by hand.\nas mkrun.py made it:\n%s\nwithout the key:\n%s'
                % (name, json.dumps(value), '\n'.join(about_it), '\n'.join(bare_run)))
            same_lines[name] = value
    assert sorted(same_lines.values()) == [False, True], 'the run whose `no_connectors` pool/mkrun.py wrote is read by `check` for true and for false: %s' % same_lines
    lib = (tree / 'common' / 'lib.py').read_text()
    assert "'the connector switch (`no_connectors`) is %s: %s'" in lib and '(`no_connectors`) is %s: %s%s (%s)' in (tree / 'pool' / 'precheck.py').read_text(), \
        'the line of the check has the words a run says at its start (common/lib.py, say_connectors)'
    print('9 ok: the connector switch: a pool without a choice whose site file names nothing (or null) prints the lines of 84f8122, calls siteconf.connectors_new '
          '0 times and loads no pool/precheck.py (%d Python process); a site of the cluster path that names `models.no_connectors` gets one note more, the third '
          'line, on for true and off for false, in the words of that function, asked once in the same one process; a pool that chose says the line after the '
          'account: on for one machine and for one tool on the cluster backend, off where the site file says false, with "nothing to act on" for a Codex-only '
          'pool and not for a Claude-only one (on, in the words about the site file, where it says true). A run then made on seven of these pools and '
          'started once: its RUN/connectors.json says the on or off the note '
          'said; where nothing names the key, in the same words; where the site file names it, the run has that value in its config and records the reason '
          'the function gives for that config. `check`, asked about that run: on the five pools that chose it is the minimal example\'s and is told the '
          'recorded run of it, with what pool/mkrun.py wrote into its config by itself (%s); on the two without a choice nothing is said of its use. ONE run '
          'the whole way, where the site file of a pool that chose names the key (%s): the site names it, pool/mkrun.py made the run and wrote the key into '
          'its config, `check` read that config, and its lines about the run are, byte for byte, its lines about the same run with the key taken out by hand'
          % (quiet['plain'], '; '.join('%s: %s' % (name, ', '.join('`%s`' % k for k in keys) or 'no key') for name, keys in made_now.items()
                                       if name not in ('switch-on', 'switch-off')),
             '; '.join('%s: %s' % (name, json.dumps(v)) for name, v in same_lines.items())))
print('port_pe_check ok%s%s%s' % ('' if KNOWS else ' (the site reader of this tree has no key `local.gpus`: the one line that adds it was put into the copy under test)',
                                  '' if HAS else ' (part 9, the line about the connector switch: NOT MADE, this tree has no such switch)',
                                  '' if not UNKNOWN else ' (part 10, the site file of the Quick Start through the reader and `init`: NOT MADE, the site reader of this tree does not '
                                  'know the keys of one machine)'))
