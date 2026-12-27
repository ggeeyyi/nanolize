# Copyright (c) 2026 NVIDIA CORPORATION & AFFILIATES. All rights reserved.
# SPDX-License-Identifier: Apache-2.0

"""The documents of the one-machine path say what the tree and its records say, and nothing they should not.

docs/PERSONAL.md (the path from an empty machine to a film), docs/HARDWARE.md (what was tested, on what, and the
limits), docs/BACKENDS.md (the backends, and the place for further ones) and site/site.local.example.json (the
site file of that path). Files are read; nothing is started.

1. docs/HARDWARE.md: the table of recorded runs is the one pool/precheck.py makes from
   examples/minimal/recorded.json, line for line. In the table "What was tested" a cell says `not verified` or
   `not built`, or it names where its result is from (the recorded run, a file of the tree, or the words
   "measured in this round" with the card and the driver on the page). No page and no record of the path names
   a job of a scheduler by its number: such a number is a detail of the site that measured.
2. docs/PERSONAL.md: the numbers it quotes are the record's. Every command of its blocks is one this tree has:
   the words of tools/launch.sh, the files it names. The blocks of the Codex path name no Slurm command and
   nothing of Claude Code. The folders its install steps make are the ones the site template names.
3. site/site.local.example.json: one placeholder, the home, which the `sed` line of the guide fills; the backend
   `local`, the Codex CLI as the one model tool, no key of Claude Code and no group `slurm`; every key has its
   note and every note its key; every key outside the group `local` is a key of the site reader.
4. No document of the path tells a person to set a key, to turn off the second model with `fable`, or that a
   node stops taking sessions under 1 GB of free home; none speaks of rendering on the CPU without saying
   never; SSH and Kubernetes are marked as not built. What no program can see of an account is said in the one
   sentence of common/needs.py (needs.EXTRA_USAGE), in the guide and on the hardware page. The numbers the
   hardware page gives of the measurement of a machine are the ones of node/machine.py. The guide says that the
   first `check` builds the render kernels, and what to do when the sandbox does not start for want of user
   namespaces.
5. Every link of the three pages leads to a file of the tree, and the README, the cluster quick start, the site
   guide and the limitations name the pages.
6. What was measured on the reference tree and is said as such: that a machine without Slurm must choose the
   backend `local` and what the sign of a missing choice is (the supply's own words, pool/supply.py); the first
   run on a new machine, with the same numbers in the guide and on the hardware page, each said to be of an
   H100; what a person is told when GPU memory is too small. What a join has not shown is said as not shown.
   The real sessions are counted as they were tried (three, two answered), and a sentence that needs a part of
   the tree beyond the checks names that part. The limitations list what is not verified for one machine.
7. The connector switch: the guide says what the setting does (the name a Claude session is started with), who
   has it on, how it is turned off, which line of `check` says it, and how the effect in Claude Code was
   checked, marked by the part of the tree it is true of. Where the tree has the switch
   (siteconf.connectors_new) these sentences are held beside its programs and its two pages of settings; where
   it has not, that comparison is NOT MADE and the last lines say so. The commit id this file looks for in a page is the one the record of the run carries: the internal id of the tree the public v0.1.0 was made from, which does not resolve in this repository."""
import json
import re
import sys
from pathlib import Path

tree = Path(sys.argv[1]).resolve()
sys.path.insert(0, str(tree))
import c2vtree  # noqa: E402,F401
import machine  # noqa: E402
import needs  # noqa: E402
import precheck  # noqa: E402
import siteconf  # noqa: E402

docs = tree / 'docs'
PAGES = ('PERSONAL.md', 'HARDWARE.md', 'BACKENDS.md')
text = {name: (docs / name).read_text() for name in PAGES}
template_path = tree / 'site' / 'site.local.example.json'
runs = precheck.recorded(tree)
assert runs, 'examples/minimal/recorded.json has no run'


def blocks(page):
    """The fenced blocks of a page: [(the number of the section they stand in, or None; their lines)]."""
    out, sec, inside = [], None, None
    for line in page.splitlines():
        m = re.match(r'## (\d+)\. ', line)
        if m and inside is None:
            sec = int(m.group(1))
        elif line.startswith('## ') and inside is None:
            sec = None
        if line.startswith('```'):
            if inside is None:
                inside = []
            else:
                out.append((sec, inside))
                inside = None
        elif inside is not None:
            inside.append(line)
    assert inside is None, 'a block is not closed'
    return out


def rows(page, heading):
    """The rows of the first table after a heading: lists of cells, without the head and the rule."""
    part = page.split(heading, 1)[1]
    got = []
    for line in part.splitlines()[1:]:
        if line.startswith('|'):
            got.append([c.strip() for c in line.strip().strip('|').split('|')])
        elif got:
            break
    return got[2:]


# ---------------------------------------------------------------- 1. the hardware page and the record
hw = text['HARDWARE.md']
assert hw.count('<!-- recorded:begin -->') == 1 and hw.count('<!-- recorded:end -->') == 1
shown = hw.split('<!-- recorded:begin -->\n')[1].split('<!-- recorded:end -->')[0].splitlines()
made = precheck.table(runs)
assert shown == made, ('docs/HARDWARE.md does not show examples/minimal/recorded.json. Between its two marks it must have these lines:\n'
                       + '\n'.join(made))
assert not [x for x in made if 'not recorded' in x] or 'not recorded' in hw, made
tested = rows(hw, '## What was tested')
assert len(tested) >= 5 and all(len(r) == 4 for r in tested), tested
for r in tested:
    for cell in r[1:]:
        named = [tree / 'docs' / m for m in re.findall(r'\]\(([^)#]+)', cell)] + [tree / m for m in re.findall(r'`([\w./-]+/[\w./-]+)`', cell)]
        sourced = 'measured in this round' in cell or 'the recorded run below' in cell or (named and all(p.resolve().exists() for p in named))
        assert cell in ('not verified', 'not built') or sourced, 'docs/HARDWARE.md, "What was tested", row %r: the cell %r is neither `not verified` nor a result with its source' % (r[0], cell)
assert [r for r in tested if 'consumer card' in r[0] and r[1:] == ['not verified'] * 3] or [r for r in tested if 'consumer card' in r[0] and 'measured in this round' in ' '.join(r[1:])], \
    'the row of a consumer card says not verified until one was measured'
assert 'An H100 is not a consumer card' in hw
filled = [r[0] for r in tested if 'One machine' in r[0] and any('measured in this round' in c for c in r[1:])]
for name, page in list(text.items()) + [('LIMITATIONS.md', (docs / 'LIMITATIONS.md').read_text()), ('recorded.json', (tree / 'examples' / 'minimal' / 'recorded.json').read_text()),
                                        ('site.local.example.json', template_path.read_text())]:
    numbered = re.findall(r'\bjobs? \d{6,}', page)
    assert not numbered, '%s names a job of a scheduler by its number (%s): say what was measured, on which card and driver, in which round' % (name, numbered[:3])
assert '**Real sessions.**' in hw and 'tried three times' in hw and 'Two answered' in hw and 'It does not show: a machine without the Codex package' in ' '.join(hw.split()), \
    'docs/HARDWARE.md says how often a real session was tried, how many answered, and what that does not show'
assert 'One real session of each tool' not in hw and 'one session of one word with each tool' not in ' '.join(text['PERSONAL.md'].split()), \
    'the real sessions are counted as they were tried: three, of which two answered'
local = [r for r in runs if r.get('backend') == 'local']
assert ('No run of the one-machine path is recorded yet' in hw) == (not local), 'the sentence about recorded runs of the one-machine path and the record disagree'
print('1 ok: the table of recorded runs is the record (%d run%s); %d of the one-machine rows of "What was tested" hold a measurement of this round, the others say not verified; no page names a job by its number'
      % (len(runs), '' if len(runs) == 1 else 's', len(filled)))

# ---------------------------------------------------------------- 2. the guide
guide = text['PERSONAL.md']
ref = [r for r in runs if (r.get('backend'), r.get('models')) == ('slurm', 'both')][0]
quote = 'It took %.0f minutes and %d model sessions' % (ref['wall_minutes'], ref['sessions']['codex'] + ref['sessions']['claude'])
assert quote in guide, 'docs/PERSONAL.md, section 7, must quote the record: %r' % quote
assert 'with %d H100 cards' % ref['machine']['gpus'] in guide
usage = (tree / 'tools' / 'launch.sh').read_text().split('\nset -eu')[0]
verbs = set(re.findall(r'^#   launch\.sh POOL (\w+)', usage, re.M))
assert len(verbs) == 10, verbs
codex_path = [b for sec, b in blocks(guide) if sec is not None and sec <= 8]
claude_path = [b for sec, b in blocks(guide) if sec == 9]
assert len(codex_path) >= 10 and claude_path, 'the blocks of the guide: %d of the Codex path, %d of the Claude variant' % (len(codex_path), len(claude_path))
used = set()
for block in codex_path + claude_path:
    for line in block:
        cmd = line.split('#')[0].strip()
        assert not re.search(r'\b(sbatch|squeue|scancel|srun|salloc|sacct)\b', cmd), 'a Slurm command in the guide: %s' % line
        assert not re.search(r'\bexport\b.*KEY|\b\w*API_KEY=|\b\w*AUTH_TOKEN=', cmd), 'the guide sets a key: %s' % line
        m = re.search(r'tools/launch\.sh \$P (\w+)', cmd)
        if m:
            assert m.group(1) in verbs, 'no such word of tools/launch.sh: %s' % line
            used.add(m.group(1))
        for name in re.findall(r'(?:\$I/|\$P/install/|^| )((?:site|tools|examples|docs)/[\w./-]+|siteconf\.py)', cmd):
            assert (tree / name).exists(), 'the guide names %s, which this tree does not have: %s' % (name, line)
for block in codex_path:
    for line in block:
        assert not re.search(r'claude', line.split('#')[0], re.I), 'the Codex path needs nothing of Claude Code: %s' % line
assert {'init', 'check', 'scene', 'supply', 'status', 'stop', 'pause', 'go'} <= used, used
flat = '\n'.join(l for b in codex_path for l in b)
supply = [l.split('#')[0].strip() for b in codex_path for l in b if re.search(r'launch\.sh \$P supply\b', l)]
assert supply and all(l.endswith('launch.sh $P supply') for l in supply), 'on one machine `supply` takes no options: %s' % supply
template = json.loads(template_path.read_text())
for line, value in (('mkdir -p $ROOT/exp $ROOT/assets $ROOT/tools $ROOT/state $ROOT/gpu-cache', None),
                    ('mv blender-4.5.17-linux-x64 blender-4.5', template['blender']['dir']),
                    ('cp ffmpeg-*-amd64-static/ffmpeg ffmpeg', template['tools']['ffmpeg']),
                    ('npm install -g --prefix $ROOT/tools/node @openai/codex@0.177.4', template['tools']['codex_package'])):
    assert line in flat, 'the guide no longer has the line: %s' % line
for key, value in (('blender.dir', '~/c2v/tools/blender-4.5'), ('blender.gpu_cache', '~/c2v/gpu-cache'), ('tools.ffmpeg', '~/c2v/tools/ffmpeg'),
                   ('local.state', '~/c2v/state'), ('logins.codex', '~/.codex/auth.json')):
    group, _, k = key.partition('.')
    assert template[group][k] == value, 'the template names %s for `%s`; the guide installs to %s' % (template[group][k], key, value)
for key in ('codex_package', 'bwrap'):
    assert template['tools'][key].startswith('~/c2v/tools/node/lib/node_modules/@openai/codex/'), template['tools'][key]
assert template['tools']['bwrap'].startswith(template['tools']['codex_package'] + '/'), 'the bubblewrap of the Codex path is the one inside the Codex package'
assert 'ROOT=$HOME/c2v' in flat and 'I=$ROOT/exp/c2v' in flat and '@openai/codex@%s' % '0.177.4' in flat and '0.177.4' in hw
print('2 ok: the guide quotes the record, its %d blocks name only what the tree has, the Codex path names no Slurm and no Claude; words of launch.sh used: %s'
      % (len(codex_path) + len(claude_path), ', '.join(sorted(used))))

# ---------------------------------------------------------------- 3. the site template
raw = template_path.read_text()
holes = re.findall(r'"([^"\n]*<[A-Z_]+>[^"\n]*)"', raw.split('"backend": "local",')[1])
assert holes == ['<YOUR_HOME_FOLDER>'] and template['home'] == '<YOUR_HOME_FOLDER>', 'one value is the person\'s to fill in, the home: %s' % holes
sed = [l for b in codex_path for l in b if l.startswith('sed ')]
assert len(sed) == 1 and '<YOUR_HOME_FOLDER>' in sed[0] and 'site/site.local.example.json > site.json' in sed[0], sed
assert template['backend'] == 'local' and template['models']['mode'] == 'codex' and 'slurm' not in template
flat_keys = sorted('%s.%s' % (g, k) if isinstance(v, dict) else g for g, v in template.items() if g != '_doc'
                   for k in (v if isinstance(v, dict) else [None]))
for key in siteconf.TOOL_KEYS['claude']:
    assert key not in flat_keys, 'the template of the Codex path has a key of Claude Code: %s' % key
notes = sorted(k for k in template['_doc'] if k != '_')
assert notes == flat_keys, 'keys without a note, or notes without a key: %s' % sorted(set(notes) ^ set(flat_keys))
known = set(siteconf.KEYS) | set(siteconf.CHOICES) | set(siteconf.OPTIONAL)
for key in flat_keys:
    assert key in known or key.startswith('local.'), 'the template has `%s`, which the site reader does not know' % key
assert [k for k in flat_keys if k.startswith('local.')] == ['local.gpus', 'local.state'] and template['local']['gpus'] == [0]
assert template['box']['hide'] == [] and 'box.hide' in guide and 'second disk' in guide, 'the guide says what an empty `box.hide` leaves readable'
print('3 ok: the site template has %d keys, each with its note, one placeholder, no key of Claude Code and no group slurm' % len(flat_keys))

# ---------------------------------------------------------------- 4. what the pages must not say, and must say
for name, page in list(text.items()) + [('site/site.local.example.json', raw)]:
    low = ' '.join(page.split())
    for wrong in ('stop taking sessions', 'stops taking sessions', 'takes no session', 'take no session'):
        assert wrong not in low, '%s repeats the wrong statement about 1 GB of free home (%r): a worker only writes an alarm' % (name, wrong)
    assert not re.search(r'"?fable"?:\s*false', low), '%s tells a person to use `fable`: false' % name
    assert not re.search(r'\bexport [A-Z_]*(KEY|TOKEN)', low), '%s tells a person to export a key' % name
    for para in re.split(r'\n\s*\n|\n- |\n\| ', page):
        if re.search(r'\b(on|or) the CPU\b', para):
            assert 'never' in para, '%s speaks of rendering on the CPU without saying never:\n%s' % (name, para)
back = text['BACKENDS.md']
for word in ('SSH', 'Kubernetes'):
    assert [l for l in back.splitlines() if l.startswith('| ') and word in l and '**not built.**' in l], 'docs/BACKENDS.md marks %s as not built in its table' % word
assert 'are not built and not tested' in back and 'pool/backend.py' in back and 'pool/local.py' in back
for head in ('### The GPU cache of a new machine', '### Stop, a break, and going on', '### Helper jobs', '### A test pool', '### What of a cluster has no part here',
             '### Limits', '## A further backend'):
    assert '\n%s\n' % head in back, 'docs/BACKENDS.md has the section %r' % head
supply_text = (tree / 'pool' / 'supply.py').read_text()
for option in ('--no-notify', '--notify-quiet', '--poll', '--probe', '--max-claude'):
    assert '`%s`' % option in back and option in supply_text, 'docs/BACKENDS.md names an option the supply keeps on one machine, and the supply has it: %s' % option
assert back.count('NOT VERIFIED') >= 5 and 'means that no run has shown it' in back, 'docs/BACKENDS.md marks what no run has shown'
said = re.search(r'`tools/launch\.sh POOL ([\w |]+)`', back)
assert said and set(said.group(1).split(' | ')) == verbs, 'docs/BACKENDS.md names the words of tools/launch.sh: %s' % (said and said.group(1))
for need in ('1 GB free in your home folder', 'writes an alarm when the home falls below 1 GB', '`examples/minimal/recorded.json`', 'still says that nobody has run this config',
             'refused by name'):
    assert need in ' '.join(guide.split()), 'docs/PERSONAL.md no longer says: %s' % need
for need in ('Do not use an API key', 'paid extra usage', 'without the refresh token', 'is blank', '`judged_by`', 'one model\'s opinion'):
    assert need in guide, 'docs/PERSONAL.md no longer says: %s' % need
for need in ('23.6 %', '2.6 %', 'one model\'s opinion', 'Not verified', 'forced_login_method', 'node/bench.sh'):
    assert need in hw, 'docs/HARDWARE.md no longer says: %s' % need
flatten = lambda page: ' '.join(page.replace('\n  ', '\n').split())
for name in ('PERSONAL.md', 'HARDWARE.md'):
    assert needs.EXTRA_USAGE.lower() in flatten(text[name]).lower(), 'docs/%s says what no program can see of an account in the one sentence of common/needs.py: %s' % (name, needs.EXTRA_USAGE)
agent = (tree / 'node' / 'agent.py').read_text()
assert ('no `SLURM_*` variable of a scheduler is needed' in flatten(back) and 'no `SLURM_*` variable is read or set' not in flatten(back)
        and 'gives each render worker it starts a `SLURM_JOB_ID` (`node/agent.py`: the agent\'s own process id where no scheduler gave it one)' in flatten(back)
        and "JOB = os.environ.get('SLURM_JOB_ID', str(os.getpid()))" in agent and "'--setenv', 'SLURM_JOB_ID', JOB" in agent), \
    'docs/BACKENDS.md says of the SLURM_* variables what node/agent.py does: none of a scheduler is needed, and the agent gives its render workers a SLURM_JOB_ID'
n = '{:,}'.format
for need in ('%.5f s' % machine.REFERENCE['per_sample_s'], 'minus %s MiB) divided by %s MiB, %d at most' % (n(machine.HEADROOM_MB), n(machine.PROCESS_MB), machine.SEATS_MOST),
             'the CPU threads divided by %d and the RAM divided by %s MiB' % (machine.SESSION_THREADS, n(machine.SESSION_RAM_MB)),
             '`local.sessions`', '`local.seats_per_gpu`', '`local.renders`', '`local.frame_seconds`', '"%s"' % machine.FRAME_SECONDS[0], '"%s"' % machine.FRAME_SECONDS[1],
             '`%s`' % machine.FILE, 'starting values, not measurements'):
    assert need in flatten(hw), 'docs/HARDWARE.md, "What `check` measures on the machine", no longer says what node/machine.py does: %s' % need
for need in ('The first `check` on a new machine takes minutes', 'builds the render kernels', '`%s`' % machine.FILE, 'no user namespaces', '`tools.bwrap`',
             'setting up uid map: Permission denied', 'neither tried in this round', 'A system bubblewrap was not tested here'):
    assert need in flatten(guide), 'docs/PERSONAL.md no longer says: %s' % need
assert 'No test here ran with a system bubblewrap' in (docs / 'LIMITATIONS.md').read_text() and 'no test here ran with one' in hw, 'the limits say that a system bubblewrap is not tested'
assert 'Not shown: a session of a run' in flatten(guide) and 'not shown: a session of a run on this backend' in flatten((docs / 'LIMITATIONS.md').read_text()), \
    'the guide and the limitations say what real model sessions have not shown'
for page, where in ((flatten(guide), 'docs/PERSONAL.md'), (flatten(hw), 'docs/HARDWARE.md'), (flatten((docs / 'LIMITATIONS.md').read_text()), 'docs/LIMITATIONS.md')):
    assert '`rg` is not on the PATH of a session' in page and '`tests/ck.sh`) do not start' in page, \
        '%s says what a site with Claude Code alone does not have: `rg` in a session, the tests of the tree' % where
print('4 ok: no page sets a key, uses fable: false, repeats the 1 GB statement or renders on the CPU; SSH and Kubernetes are marked not built; '
      'the sentence about paid extra usage and the numbers of the measurement are the ones of the programs')

# ---------------------------------------------------------------- 5. links, and who names the pages
count = 0
for name, page in text.items():
    for target in re.findall(r'\]\(([^)]+)\)', page):
        if re.match(r'https?://', target):
            continue
        count += 1
        assert (docs / target.split('#')[0]).resolve().exists(), 'docs/%s links to %s, which is not there' % (name, target)
readme = (tree / 'README.md').read_text()
for name in PAGES:
    assert '(docs/%s)' % name in readme, 'README.md does not name docs/%s' % name
assert '(PERSONAL.md)' in (docs / 'QUICKSTART.md').read_text() and 'site.local.example.json' in (docs / 'SITE.md').read_text()
scope = (docs / 'LIMITATIONS.md').read_text().split('## Scope')[1].split('\n## ')[0]
assert '(BACKENDS.md)' in scope and '(HARDWARE.md)' in scope and 'no other back end' not in scope and 'are not built' in scope
print('5 ok: %d links of the three pages lead to files; the README, the quick start, the site guide and the limitations name the pages' % count)

# ---------------------------------------------------------------- 6. measured on the reference, not shown on a join, and what needs which part
g, h, lim = flatten(guide), flatten(hw), flatten((docs / 'LIMITATIONS.md').read_text())
head = g.split('## 1. ')[0]
assert 'the site file must say `"backend": "local"`' in head and 'nothing tells you that there is no Slurm' in head, 'the head of the guide says that a machine without Slurm must choose the backend'
sign = re.search(r"`(supply sbatch failed for (\w+) \((\d+) in a row; not again for (\d+) s\): [^`]+)`", head)
assert sign, 'the head of the guide shows the line of supply.out that is the sign of a missing choice'
assert "self.log('sbatch failed for', kind, '(%d in a row; not again for %d s):' % (n, wait)" in supply_text and 'wait = min(900, 30 * 2 ** n)' in supply_text, \
    'pool/supply.py no longer says a failed order in the words the guide quotes'
assert sign.group(2) in siteconf.KINDS and int(sign.group(4)) == min(900, 30 * 2 ** int(sign.group(3))), 'the quoted line is one the supply can write: %s' % sign.group(1)
assert 'begins `supply sbatch failed for`' in g and 'backend %s, models %s' % ('local', 'codex') in g and "'backend %s, models %s" in (tree / 'pool' / 'precheck.py').read_text()
for need in ('240 to 339 s', '3 to 15 s', '4,298 s', '474 s', '302 s and 314 s'):
    assert need in g and need in h, 'the first run on a new machine: the guide and the hardware page give the same number (%s)' % need
for page, where in ((g, 'docs/PERSONAL.md'), (h, 'docs/HARDWARE.md')):
    for need in ('The first run on a new machine', 'commit 84f8122', 'not shown yet', 'two lead sessions left no usable base.py'):
        assert need in page, '%s no longer says: %s' % (where, need)
assert 'nothing of this is of a consumer card' in g and 'Every number is of an H100. None is of a consumer card.' in h, 'the numbers of a first run are said to be of an H100'
MARK = 'true of the named head of the part that measures the machine and returns a task, and of `join7`'
for page, where in ((g, 'docs/PERSONAL.md'), (h, 'docs/HARDWARE.md')):
    for need in ('took 298 s and left one cache file of 51.1 MB', 'a whole scene after it added no file to the cache', 'against their clocks were not given to this page',
                 'empty cache (%s)' % MARK):
        assert need in page, '%s, the first run on a tree with the backend: %s' % (where, need)
assert 'no session pays for that build' not in g, 'the guide does not promise a warm first run: it says what was measured and what was not'
for need in ('\n## The first run on a new machine\n', '46 to 58 s were left', '39 folders, 1,993 MB', '818 MB in 16 session folders', 'nothing a person reads names memory',
             'This section needs the part of the tree that puts one tool on every seat', 'With the part of the logins', 'with the part of the seats'):
    assert need in hw or need in h, 'docs/HARDWARE.md no longer says: %s' % need.strip()
assert 'This page describes a tree that has all of them' in g
head_of_check = precheck.__doc__
for need in ('with three exceptions', 'It is refused for', 'a forecast from one run of one example', 'the line says so itself', 'the next `check` removes it'):
    assert need in head_of_check, 'the head of pool/precheck.py no longer says: %s' % need
for page, where in ((g, 'docs/PERSONAL.md'), (h, 'docs/HARDWARE.md')):
    assert 'refused for safety' in page and 'a forecast from one run' in page, '%s says which NOT OK lines are not a start known to fail' % where
assert 'A `check` that is killed leaves that folder' in g and 'the next `check` removes it' in g, 'the guide says what a killed check leaves, and that the next one removes it'
# a worker that went: the words of the part that returns a task, and named by the part they need
for page, where in ((g, 'docs/PERSONAL.md'), (flatten(back), 'docs/BACKENDS.md')):
    for need in ('With the part of the tree that returns such a task (`RETURNS` in `node/hold.py`)', 'its whole clock, at most two times',
                 'only the time without a worker', '`RUN/queued.jsonl`', '`again`', 'under `returned`', 'no loss of the film', 'uses its tokens again'):
        assert need in page, '%s no longer says of a worker that went: %s' % (where, need)
assert 'A tree without that part gives the task back with the time it had left' in flatten(back) and 'With real model sessions: NOT VERIFIED.' in flatten(back)
# what a busy card does to the frames, a task lost after its returns, a run that waits: each marked by the head it is true of
for need in ('**The measurement assumes a free card.**', '2.29 times the reference\'s seconds', 'about 9 times slower', '756 to 1,600 of 2,048 samples',
             'Keep the card free of other programs while a run renders', '**What the delivery says of the samples** (%s)' % MARK, 'are a ceiling, on a cluster too',
             'its time limit ends it (`kit/shotcheck.py`)', 'what the reference card gives in those seconds, not the number asked', 'the delivery has the fact `samples_reached`',
             'It is a fact, not a lack', '`lacks.samples`, which the last line of the scene counts',
             'only where the harness measured that frames got less than the reference card gives', 'the frame\'s one more try was cut again', 'or no measurement could be taken',
             'rendered once more, with a longer limit, before it becomes the lack', 'say when the card was not free at the measurement',
             'Such a measurement is not kept: the next start measures again'):
    assert need in h, 'docs/HARDWARE.md no longer says of a busy card and of the samples: %s' % need
busy = lim.split('**A card that is busy.**')[1].split('**A distribution that restricts')[0]
for need in ('assumes a free card', '756 to 1,600 of 2,048', 'the fact `samples_reached`',
             '`lacks.samples` where the harness measured that frames got less than the reference card gives', MARK, 'one benchmark scene stands for every scene',
             'heat, the CPU, a scene that scales otherwise', 'Keep the card free of other programs during a run'):
    assert need in busy, 'docs/LIMITATIONS.md no longer says of a busy card: %s' % need
for page, where in ((h, 'docs/HARDWARE.md'), (lim, 'docs/LIMITATIONS.md')):
    for wrong in ('lack of the film in every mode', 'below the samples asked'):
        assert wrong not in page, '%s takes the samples asked as the measure of a film: %s' % (where, wrong)
shot = (tree / 'kit' / 'shotcheck.py').read_text()
assert 'n = GIVEN or 2048' in shot and 'c.time_limit = max(BUDGET - fixed - 2, 5)' in shot and 'sampling stops at the limit' in shot, \
    'kit/shotcheck.py no longer ends a frame by its time limit below a ceiling of 2,048 samples, as docs/HARDWARE.md says of the reference'
for page, where in ((g, 'docs/PERSONAL.md'), (flatten(back), 'docs/BACKENDS.md')):
    for need in ('lost after its two returns with the whole clock', '`spent`', '`past`', 'the scene\'s log names it once (%s)' % MARK):
        assert need in page, '%s no longer says of a task lost after its returns: %s' % (where, need)
waits = guide.split('**A run that waits for you.**')[1].split('**If the machine went down during a run**')[0]
assert [l.split('#')[0].strip() for l in waits.split('```bash\n')[1].split('```')[0].splitlines()] == ['$I/tools/launch.sh $P resume $P/marble'], \
    'docs/PERSONAL.md, a run that waits: the block holds the resume command and no second command as the normal way'
for need in ('`BLOCKED`', '`$P/alarm.log`', 'the scene goes on by itself', 'starts a worker again at its next look (every 30 s by default)', 'If no supply of the pool is alive',
             'name the one command to give, `$I/tools/launch.sh $P supply`', 'with `$P/stop.flag` there, move the flag aside first',
             'true of the successor of the backend\'s part and of `join7`', 'it was not shown on a node when this page was written'):
    assert need in flatten(waits), 'docs/PERSONAL.md, a run that waits, no longer says: %s' % need
for wrong in ('then run `supply` again', 'no worker was started', 'nobody starts a worker'):
    assert wrong not in flatten(waits), 'docs/PERSONAL.md, a run that waits, says again what was not a fact of the backend `local`: %s' % wrong
assert 'BLOCKED' in (tree / 'gate.py').read_text() and 'resume' in verbs
assert "poll=opt('--poll', 30.0)" in supply_text, 'pool/supply.py no longer looks every 30 s by default, as the guide says'
# a name `scene` refuses on a pool that chose: marked by the head it is true of
refuses = flatten(guide.split('**If `scene` refuses the name.**')[1].split('**The next command spends')[0])
for need in ('chose a backend or one model tool', '`RUN/stamp.json`', 'each in one sentence', 'between writing that record and the run\'s `sched.json`',
             'remove that folder, or choose another name', 'a name that `$P/runs.txt` already holds: choose another name',
             'True of the follow-up of the part with the one-tool mode, and of `join7`'):
    assert need in refuses, 'docs/PERSONAL.md, a name that `scene` refuses, no longer says: %s' % need
assert siteconf.MADE == 'stamp.json' and "(run / 'sched.json').write_text" in (tree / 'pool' / 'mkrun.py').read_text() and "open(pool / 'runs.txt', 'a')" in (tree / 'pool' / 'mkrun.py').read_text()
# the library: which folder, and where its name came from, as the check says it
for need in ('where the name came from', '`BOX_ASSETS` of this shell', 'A session gets the value of the shell that starts `supply`', 'from the same shell'):
    assert need in g, 'docs/PERSONAL.md, section 5, no longer says of the library: %s' % need
assert precheck.BOX_KEPT == 'BOX_ASSETS' and 'a session gets the value of the shell that starts `supply`' in (tree / 'pool' / 'precheck.py').read_text()
for need in ('`~/c2v/assets` lies inside your home', 'a session can read that folder and nothing above it', 'whatever folder it is given as the library',
             'is or holds your home, the folder of a login that `site.json` names (also the folder its file leads into when that file is a link), the pool or a folder of '
             '`box.hide`, or lies inside the pool', 'give an absolute path', 'A login that `site.json` does not name is not looked for',
             'the folder of a Claude Code login is not refused', 'do not point `BOX_ASSETS` at a folder that holds a login, a key or anything else a session must not read',
             'It removes only a folder whose whole name has the shape a `check` gives its folder; any other folder in `$P/log` stays',
             'The shape is `check-MACHINE-NUMBER-NUMBER-xxxxxxxx` (the name of the machine, the number of its PID namespace, the number of the process); '
             '`xxxxxxxx` is eight of the small letters, the digits and `_`',
             'Do not keep a folder of your own under such a name in `$P/log`', 'removes it, after 15 minutes at the latest',
             'An earlier tree named that folder `check-` and eight characters; such a name is not removed, so a pool whose install was replaced by hand '
             'keeps the old folder of a killed earlier `check` (an empty home and at most three files of its questions, no login)',
             'said only when the library shows neither', 'It looks at the folder beside the install in the same way as at one that `BOX_ASSETS` names'):
    assert need in g, 'docs/PERSONAL.md, section 5, no longer says which library the check refuses: %s' % need
# the one shape and the 15 minutes of the page are the program's; the shape of an earlier tree is no check's any more
assert precheck.MADE_HERE.fullmatch('check-machine_1-4026531836-4321-ab_cd123') and not hasattr(precheck, 'MADE_EARLIER')
assert precheck.MADE_HERE.pattern == r'check-([A-Za-z0-9_]+)-(\d+)-(\d+)-[a-z0-9_]{8}' and precheck.MADE_HERE.flags == re.UNICODE, precheck.MADE_HERE
for other in ('check-ab_cd123', 'check-20261225', 'check-notes-of-a-person', 'check-machine_1-4026531836-4321-ab_cd1234', 'check-machine_1-4026531836-4321-AB_CD123',
              'check-machine_1-x-4321-ab_cd123', 'check-machine_1-4321-ab_cd123', 'check-my-notes-1-2-abcdefgh'):
    assert not precheck.MADE_HERE.fullmatch(other), other
assert 1.5 * precheck.BOX_SECONDS == 15 * 60 and precheck.HOST == re.sub(r'[^A-Za-z0-9]+', '_', precheck.HOST)
checks = (tree / 'pool' / 'precheck.py').read_text()
for need in ('a session can read that folder and nothing above it', 'give an absolute path', "bares.append('is ' + what)", "'lies inside the pool %s'",
             'is not said here', 'is or holds the real home, the folder of a login',
             "os.path.realpath(named or os.path.join(str(inst), '..', '..', 'assets'))", 'make the folder beside the install a folder of its own, not a link to one of these',
             'os.path.dirname(os.path.realpath(os.path.expanduser(f)))', 'for h in site.hide]', 'guarded(site, pool) + hidden(site)',
             'm = MADE_HERE.fullmatch(d.name)\n        if not m:\n            continue'):
    assert need in checks, 'pool/precheck.py no longer has what docs/PERSONAL.md says of the library: %s' % need
# which tree the page is true of, in its first lines
first = flatten(guide.split('**On a machine without Slurm')[0])
for need in ('**Which tree this page is true of.**', 'A tree that holds every part of this path', '`join7`', 'does not know the site key `local.gpus` or the site key `local.state`',
             '`python3 siteconf.py` refuses the site file of section 4'):
    assert need in first, 'the first lines of docs/PERSONAL.md no longer say which tree the page is true of: %s' % need
for key in ('gpus', 'state'):
    assert key in template['local'], 'the template of section 4 no longer has the key `local.%s` that the first lines of the guide name' % key
# a machine that went down during a run: the order, what `status` says, what is not verified
down = guide.split('**If the machine went down during a run**')[1].split('\nHold it or stop it')[0].split('\n**The film:**')[0]
order = [l.split('#')[0].strip() for b in [down.split('```bash\n')[1].split('```')[0]] for l in b.splitlines()]
assert order == ['ROOT=$HOME/c2v', 'I=$ROOT/exp/c2v', 'P=$ROOT/exp/c2vruns/first', '$I/tools/launch.sh $P status', '$I/tools/launch.sh $P check',
                 '$I/tools/launch.sh $P supply'], 'the order after a machine went down: %s' % order
for need in ('no flag is moved', '`no local job of P is alive`', 'no line about a break', '`BREAK since MM-DD HH:MM:SS (a worker ended without a word: its last sign of life)',
             'never at the moment it was found', '`$P/holds/break-START-END.json`', '`N tasks were started again after a break`', '`again` in `RUN/queued.jsonl`',
             '0.2 s', '347 s on an H100 with an empty cache', '**Not verified:** these six lines on a machine that was really restarted',
             "an H100's, not a consumer card's", '`join7`'):
    assert need in flatten(down), 'docs/PERSONAL.md, a machine that went down during a run, no longer says: %s' % need
assert 'no local job of POOL is alive' in flatten(back) and 'never at the moment it was found' in flatten(back) and 'first sign of life of the next worker' in flatten(back)
# the copies of the login: what is blank, what stays, by kind, and what a person does about the rest
login = flatten(guide.split('**Where a copy of the login stays, and when it is blank.**')[1].split('- **Only the login of a subscription is used.**')[0])
for need in ('A copy is blank when its file holds `{}`', '`blank_pool` in `node/hold.py`; true of a join that holds it', 'blank from the start',
             'whose worker was killed or lost its power', '`homes/.seed/auth.json`', 'open at the `stop`', 'cut by a kill or a power loss', '97 of 100',
             'The tree has no command for them', 'find $P -name auth.json -size +2c', 'python3 $P/install/node/hold.py $P blank all', 'was not tried'):
    assert need in login, 'docs/PERSONAL.md, the copies of the login, no longer says: %s' % need
assert 'every copy of the login inside the run is blank' not in guide, 'the guide says more than the tree does: not every copy is blank after a stop'
assert ("'blank'" in (tree / 'node' / 'hold.py').read_text()) == ('def blank_pool' in (tree / 'node' / 'hold.py').read_text()), 'the command and the function of the logins come together'
assert 'find $P -name .credentials.json -size +2c' in guide.split('## 9. ')[1]
assert '\n## Not verified for one machine without a scheduler\n' in (docs / 'LIMITATIONS.md').read_text()
for need in ('Consumer cards', 'small in total', 'restricts user namespaces', 'Little RAM, little disk, few cores', 'A real power cut', 'Sleep and wake', 'a network that drops',
             'really used up', 'A run with real sessions', 'tried three times through the sandbox, and two answered'):
    assert need in lim, 'docs/LIMITATIONS.md no longer lists as not verified: %s' % need
print('6 ok: the guide says that a machine without Slurm must choose the backend and quotes the supply\'s own line; the first run on a new machine has the same %d numbers '
      'on both pages, each of an H100; what no join has shown is said as not shown; the limitations list what is not verified' % 5)

# ---------------------------------------------------------------- 7. the connector switch
sw = flatten(guide.split('**The connectors of your claude.ai account.**')[1].split('**The site file.**')[0])
for need in ('A run has a setting `no_connectors`, the connector switch',
             'the worker starts each Claude session of the run with `ENABLE_CLAUDEAI_MCP_SERVERS=false` in the session\'s environment',
             'the command line and the session\'s home stay as they are', 'It is meant to keep the connectors of the claude.ai account your login belongs to out',
             'A run made on the backend `local` or with one model tool has the switch on unless something says otherwise',
             '`"no_connectors": false` in the config of a run turns it off for that run',
             'the same key in the group `models` of `site.json` turns it off for the runs made on that site whose config does not name it',
             'the line begins `note a run made here now`', 'That Claude Code heeds that name was checked once by hand, with version 2.1.358',
             'the tests do not cover a real session',
             'True of a tree that holds the connector switch of the part with the one-tool mode, `connectors` in `siteconf.py`',
             'A tree without it has no such setting, and `check` says no line about it'):
    assert need in sw, 'docs/PERSONAL.md, the connectors of your claude.ai account, no longer says: %s' % need
five = flatten(guide.split('## 5. ')[1].split('## 6. ')[0])
for need in ('on a tree that has the connector switch (section 9, "The connectors of your claude.ai account")', 'The line begins `note a run made here now`',
             'With the Codex CLI alone it says that the switch is on and has nothing to act on'):
    assert need in five, 'docs/PERSONAL.md, section 5, no longer says of the connector switch: %s' % need
assert "'a run made here now, with a config that does not name the key: the connector switch (`no_connectors`) is %s: %s%s (%s)'" in checks \
    and "'. With models %s the switch has nothing to act on'" in checks and "ask = getattr(siteconf, 'connectors_new', None)\n    if ask is None:\n        return []" in checks, \
    'pool/precheck.py no longer says the line about the connector switch as the guide quotes it, or says one in a tree without the switch'
if hasattr(siteconf, 'connectors_new'):
    local_codex, slurm_claude = dict(backend='local', models='codex'), dict(backend='slurm', models='claude')
    assert siteconf.connectors({}, local_codex)[0] is True and siteconf.connectors({}, slurm_claude)[0] is True and siteconf.connectors({}, dict(backend='local', models='both'))[0] is True, \
        'a run made on the backend local or with one model tool has the switch on, as the guide says'
    assert siteconf.connectors({}, {}) == (False, None), 'a run of slurm and both that names nothing: off, and nothing is said'
    assert siteconf.connectors({'no_connectors': False}, local_codex)[0] is False and siteconf.connectors({}, local_codex, False)[0] is False \
        and siteconf.connectors({'no_connectors': True}, local_codex, False)[0] is True, \
        'false in the config of a run turns the switch off for that run; false in the site file, for a run made there whose config does not name it'
    # The worker marks a Claude task of a run whose switch is on, for that session alone, and the sandbox of the session
    # hands it the name with the value false: so the session starts with it, as the guide says.
    assert "task['kind'] == 'claude' and task.get('no_connectors')" in agent and "env['C2V_NO_CONNECTORS'] = str(d / 'home')" in agent \
        and 'args+=(--setenv ENABLE_CLAUDEAI_MCP_SERVERS false)' in (tree / 'node' / 'box.sh').read_text(), \
        'node/agent.py no longer marks a Claude task of a run whose switch is on, or node/box.sh no longer starts that session with the name the guide gives and the value false'
    assert '\n| `no_connectors` | ' in (docs / 'CONFIG.md').read_text() and '\n| `models.no_connectors` | ' in (docs / 'SITE.md').read_text(), \
        'docs/CONFIG.md and docs/SITE.md, which the guide names for the switch, have its two keys'
    print('7 ok: the guide says of the connector switch what siteconf.connectors, node/agent.py with node/box.sh, and pool/precheck.py do, names the two keys the '
          'pages of settings have, and says that the effect in Claude Code is not verified')
else:
    print('7 ok for the page; the comparison with the programs is NOT MADE: the site reader of this tree has no function connectors_new, so this tree has no '
          'connector switch (the guide marks its sentences by the part they are true of, and pool/precheck.py says no line in such a tree)')
print('port_pe_docs ok%s' % ('' if hasattr(siteconf, 'connectors_new') else ' (part 7, the connector switch beside its programs: NOT MADE, this tree has no such switch)'))
