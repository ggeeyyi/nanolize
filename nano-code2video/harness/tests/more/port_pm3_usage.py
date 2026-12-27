# Copyright (c) 2026 NVIDIA CORPORATION & AFFILIATES. All rights reserved.
# SPDX-License-Identifier: Apache-2.0

"""What a run used, said by its models mode: usage.py, report.py, poolreport.py and trials/estimate.py.

Everything here is made up: the runs are folders with the recorded event files of tests/data/pool, and the stamp
of a run (RUN/stamp.json, siteconf.made) is written by this test as pool/mkrun.py writes it. No site file is
read by any of the four programs, no login, and no session is started.

1. A run without a stamp (made by `slurm` and `both`): nothing of the new lines. usage.py prints what it printed
   and its --out file has the keys it had, in their order; report.json and the run's entry in pool_report.json
   have no new key; poolreport.py prints no MODE line.
2. A run with a stamp. usage.py: the stamp's two fields stand at the end of the --out file, after the keys of
   before, which are as before; the summary begins
   with the mode, with what the dollars mean on the login of a subscription, and with the one sentence about paid
   extra usage; every line after them is the line of a run without a stamp (none is left out or changed). report.py: the two fields in report.json and the same three lines. poolreport.py: the two
   fields in the run's entry, and one MODE line.
3. Runs whose stamps differ, in one summary: each is named with its own. A stamp that cannot be read is said
   (`stamp_error`, "models: not known"), in all three, and no program fails.
4. trials/estimate.py. A config without `models`: the lines of before and nothing else (the bytes are compared
   with v0.1.0's by the job that runs this test, outside the sandbox; here: no line of the new kind). `models`:
   "codex" or "claude": the same lines, and after the Fable line what is MEASURED and what is NOT MEASURED, for
   `codex` the session homes the run takes, and that a subscription is not billed by the token. The numbers the
   function returns are the same in all three.
"""
import json
import subprocess
import sys
import tempfile
from pathlib import Path

tree = Path(sys.argv[1]).resolve()
sys.path.insert(0, str(tree))
import c2vtree  # noqa: E402,F401
import needs  # noqa: E402
import siteconf  # noqa: E402
import usage  # noqa: E402

DATA = tree / 'tests' / 'data' / 'pool'
tmp = tempfile.TemporaryDirectory()
pool = Path(tmp.name) / 'pool'
answer = json.dumps(dict(better='L', reason='The left frame is sharper.'))
CL = (DATA / 'claude_inline.jsonl').read_text().replace('@ANSWER@', answer)
STAMPS = dict(none=None, codex=dict(backend='slurm', models='codex'), claude=dict(backend='slurm', models='claude'), local=dict(backend='local', models='both'),
              bad='{"backend": "slurm", "models": "fable"}')
T0 = 1766000000.0


def make(name, stamp):
    """A run as its nodes left it: one Codex session and one Claude session, both in the film."""
    r = pool / ('r-' + name)
    for sname, kind, text in (('A', 'codex', (DATA / 'codex_ok.jsonl').read_text()), ('H', 'claude', CL)):
        d = r / 's' / sname
        (d / 'log').mkdir(parents=True)
        (d / 'log' / 'events.jsonl').write_text(text)
        if kind == 'codex':
            f = d / 'home/sessions/2026/12/19/rollout-2026-12-19T10-00-00-0000.jsonl'
            f.parent.mkdir(parents=True)
            f.write_text((DATA / 'rollout.jsonl').read_text())
        (r / 'q/done').mkdir(parents=True, exist_ok=True)
        (r / 'q/done' / (sname + '.json')).write_text(json.dumps(dict(name=sname, rc=0, kind=kind, start=T0, end=T0 + 600, node='made-node')))
    (r / 'sched.json').write_text(json.dumps(dict(script='sched.py')))
    (r / 'config.json').write_text('{}')
    if stamp is not None:
        (r / siteconf.MADE).write_text(stamp if isinstance(stamp, str) else json.dumps(stamp))
    return r


RUNS = {name: make(name, s) for name, s in STAMPS.items()}
(pool / 'runs.txt').write_text(''.join('%s\n' % r for r in RUNS.values()))


def prog(name, *args):
    p = subprocess.run([sys.executable, '-B', str(tree / name)] + [str(a) for a in args], capture_output=True, text=True, timeout=300)
    assert p.returncode == 0, (name, args, p.stdout[-800:], p.stderr[-1500:])
    assert 'Traceback' not in p.stderr, p.stderr[-1500:]
    return p.stdout


def body(text, name):
    """The lines of a summary without the run's own name and the time the reading took."""
    return [x.replace(name, 'RUN') for x in text.split('\n') if not x.startswith('read in ')]


DOLLARS = ('the dollars are what an API would charge for these tokens (Fable: as its CLI computed them; Codex: --prices). A run on the '
           'login of a subscription is not billed by them: they say how much of its allowance it used')
NOTE = 'note: ' + needs.EXTRA_USAGE
NEW = ('models', 'backend', 'stamps', 'stamp_error')
assert 'extra usage' in needs.EXTRA_USAGE and 'nothing in this harness sees or stops that' in needs.EXTRA_USAGE

# ---------------------------------------------------------------- 1. a run without a stamp: as before
out = Path(tmp.name) / 'none.json'
plain = prog('usage.py', RUNS['none'], '--out', out)
got = json.loads(out.read_text())
assert list(got) == ['made', 'runs', 'codex_fields', 'claude_fields', 'totals', 'sessions'], 'the --out file of a run without a stamp: %s' % list(got)
assert plain.startswith('1 runs, 2 session folders\n== ') and not [x for x in plain.split('\n') if x.startswith(('models', 'the dollars', 'note:'))], plain
assert usage.stamp([RUNS['none']]) == {} and usage.mode_lines({}) == [] and usage.mode_lines(dict(run='x', sessions=[])) == []
said = prog('report.py', RUNS['none'])
rep = json.loads((RUNS['none'] / 'report.json').read_text())
assert not [k for k in NEW if k in rep] and not [x for x in said.split('\n') if x.startswith(('models', 'the dollars', 'note:'))], (sorted(rep), said)

# ---------------------------------------------------------------- 2. a run with a stamp
for name, first in (('codex', 'models: codex, backend: slurm (every session is a Codex CLI session; the other tool has no line below)'),
                    ('claude', 'models: claude, backend: slurm (every session is a Claude Code session; the other tool has no line below)'),
                    ('local', 'models: both, backend: local')):
    out = Path(tmp.name) / (name + '.json')
    text = prog('usage.py', RUNS[name], '--out', out)
    got = json.loads(out.read_text())
    assert list(got) == ['made', 'runs', 'codex_fields', 'claude_fields', 'totals', 'sessions', 'backend', 'models'], list(got)
    assert not list(Path(tmp.name).glob('*.tmp')), 'the second write of the record left a file behind'
    assert (got['backend'], got['models']) == (STAMPS[name]['backend'], STAMPS[name]['models'])
    lines = text.split('\n')
    assert lines[1:4] == [first, DOLLARS, NOTE], lines[:5]
    assert body('\n'.join(lines[:1] + lines[4:]), 'r-' + name) == body(plain, 'r-none'), 'a line of the summary is not the line of a run without a stamp'
    assert got['totals'] == json.loads(json.dumps(json.loads((Path(tmp.name) / 'none.json').read_text())['totals']).replace('"r-none"', '"r-%s"' % name))
    said = prog('report.py', RUNS[name])
    rep = json.loads((RUNS[name] / 'report.json').read_text())
    assert (rep['backend'], rep['models']) == (STAMPS[name]['backend'], STAMPS[name]['models']) and 'stamp_error' not in rep
    lines = said.split('\n')
    i = lines.index(first)
    assert lines[i:i + 3] == [first, DOLLARS, NOTE] and lines[i - 1].startswith('stages (minutes):') and lines[i + 3].startswith('peak concurrent model sessions:'), lines[i - 1:i + 4]

# ---------------------------------------------------------------- 3. runs whose stamps differ; a stamp that cannot be read
out = Path(tmp.name) / 'two.json'
text = prog('usage.py', RUNS['none'], RUNS['codex'], RUNS['bad'], '--out', out)
got = json.loads(out.read_text())
assert list(got) == ['made', 'runs', 'codex_fields', 'claude_fields', 'totals', 'sessions', 'stamps'] and 'models' not in got, list(got)
assert got['stamps'][str(RUNS['none'])] == {} and got['stamps'][str(RUNS['codex'])] == STAMPS['codex'] and \
    'is not the stamp of a run' in got['stamps'][str(RUNS['bad'])]['stamp_error'], got['stamps']
lines = text.split('\n')
assert lines[1] == 'models: the runs were not made alike' and lines[5:7] == [DOLLARS, NOTE], lines[:8]
assert sorted(lines[2:5]) == sorted(['  r-none: models both, backend slurm', '  r-codex: models codex, backend slurm',
                                     '  r-bad: ' + got['stamps'][str(RUNS['bad'])]['stamp_error']]), lines[2:5]
out = Path(tmp.name) / 'bad.json'
text = prog('usage.py', RUNS['bad'], '--out', out)
got = json.loads(out.read_text())
assert list(got) == ['made', 'runs', 'codex_fields', 'claude_fields', 'totals', 'sessions', 'stamp_error'] and 'is not the stamp of a run' in got['stamp_error'], got
assert text.split('\n')[1] == 'models: not known. ' + got['stamp_error'] and DOLLARS not in text, text.split('\n')[:3]
said = prog('report.py', RUNS['bad'])
rep = json.loads((RUNS['bad'] / 'report.json').read_text())
assert 'is not the stamp of a run' in rep['stamp_error'] and 'models' not in rep and 'models: not known. ' + rep['stamp_error'] in said.split('\n')
# the report of the pool: every run by its stamp
said = prog('poolreport.py', pool)
runs = {r['run'][2:]: r for r in json.loads((pool / 'pool_report.json').read_text())['runs']}
assert not [k for k in NEW if k in runs['none']], sorted(runs['none'])
for name in ('codex', 'claude', 'local'):
    assert (runs[name]['backend'], runs[name]['models']) == (STAMPS[name]['backend'], STAMPS[name]['models']), runs[name]
    assert set(runs[name]) - set(runs['none']) == {'backend', 'models'} and list(runs[name])[-2:] == ['backend', 'models'], set(runs[name]) - set(runs['none'])
assert 'is not the stamp of a run' in runs['bad']['stamp_error'] and 'models' not in runs['bad']
mode = [x for x in said.split('\n') if x.startswith('MODE ')]
assert mode == ['MODE r-codex: models codex, backend slurm', 'MODE r-claude: models claude, backend slurm', 'MODE r-local: models both, backend local',
                'MODE r-bad: not known: ' + runs['bad']['stamp_error']], mode
assert sum(r['codex'] for r in runs.values()) == 5 and sum(r['claude'] for r in runs.values()) == 5, 'a session was left out of a count'

# ---------------------------------------------------------------- 4. the estimate
sys.path.insert(0, str(tree / 'trials'))
import configref  # noqa: E402
import estimate  # noqa: E402

base = json.loads((tree / 'trials' / 'baseline_booth.json').read_text())
found = configref.scan()
cfg = json.loads((tree / 'trials' / 'short_b.json').read_text())
assert 'models' not in cfg
res, text = {}, {}
for m in (None, 'both', 'codex', 'claude'):
    lines = []
    res[m] = estimate.estimate(dict(cfg, **({'models': m} if m else {})), base, found, out=lines.append)
    text[m] = lines
assert res[None] == res['both'] == res['codex'] == res['claude'], 'the numbers of the estimate changed with the mode'
assert text[None] == text['both'] and not [x for x in text[None] if 'models' in x or 'MEASURED' in x or 'subscription' in x], text[None]
i = [k for k, x in enumerate(text[None]) if x.startswith('  Fable: $')]
assert len(i) == 1
i = i[0]
for m in ('codex', 'claude'):
    extra = text[m][i + 1:len(text[m]) - (len(text[None]) - i - 1)]
    assert text[m][:i + 1] == text[None][:i + 1] and text[m][i + 1 + len(extra):] == text[None][i + 1:], 'a line of the estimate of before changed (models: %s)' % m
    assert len(extra) == (3 if m == 'codex' else 2) and extra[0].startswith('  models %s: every session of this run is a %s session. MEASURED: ' % (
        m, 'Codex' if m == 'codex' else 'Fable')) and 'NOT MEASURED: about ' in extra[0], extra
    assert extra[-1] == '  on the login of a subscription nothing of this is billed by the token: the numbers say how much of the allowance a run uses'
homes_line = text['codex'][i + 2]
assert homes_line.startswith('  session homes (every session of this run takes one): about ') and 'pool/morehomes.py' in homes_line and '160 and 1500' in homes_line, homes_line
assert 'it takes no session home' in text['claude'][i + 1]
p = subprocess.run([sys.executable, '-B', str(tree / 'trials' / 'estimate.py'), str(tree / 'trials' / 'short_b.json')], capture_output=True, text=True, timeout=300)
assert p.returncode == 0 and not [x for x in p.stdout.split('\n') if 'models' in x or 'MEASURED' in x or 'subscription' in x], p.stdout + p.stderr
import inspect  # noqa: E402

assert 'siteconf' not in inspect.getsource(estimate), 'the estimate reads a site file'

print('port_pm3_usage ok: a run without a stamp is summed up as before (usage.py, report.py, poolreport.py: no new key, no new line); a run with a '
      'stamp says its mode, what its dollars mean on a subscription and the sentence about paid extra usage, and every other line is as before; '
      'stamps that differ or cannot be read are said; the estimate keeps its lines and its numbers and adds what is measured and what is not')
