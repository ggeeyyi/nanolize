# Copyright (c) 2026 NVIDIA CORPORATION & AFFILIATES. All rights reserved.
# SPDX-License-Identifier: Apache-2.0

"""The allowance of the one model tool is used up: the hold, the probe and the way on, in each models mode.

Everything here is made up: the site file (tests/more/_site_made.py), the login of Claude Code (an expiry time
and a made-up word), bubblewrap (a stand-in that says one line and starts nothing) and the sessions (the recorded
event files of tests/data/pool and the tree's stand-in sessions). No real login is read and no model session is
started.

The mode of a run is the one of its stamp (RUN/stamp.json, siteconf.made) and of nothing else. pool/mkrun.py
writes that file where this branch is joined with the lines that do so; here the test writes it, as mkrun.py
will. A process reads the stamp of a run folder once and keeps it: this test plays several runs in the one folder
of its fixture, which no program does, and says forget() where a new process would begin. Which tools a POOL
asks (its probes, the line about the Claude login) is the site's `models.mode`, not the runs': on a site of both
everything of the pool is as on v0.1.0, whatever its runs are.

1. Measured first, a run with both tools (as on v0.1.0). A session that ran fifteen minutes and is then refused
   by its account goes back into the queue with the deadline it had: the fifteen minutes are gone from its clock.
   One that is refused ten seconds before its deadline is reported lost. Nothing is written to RUN/given.jsonl.
2. Rule R, a run with one tool. The same refusals: the time the session ran is given back to that task's clock
   (RUN/given.jsonl, `given_s`), and to no other task's. The node's deadline, the scheduler's lost rule and the
   clock of the scene agree. The task that was refused ten seconds before its deadline is not lost. A second
   refusal adds its own time, once; time that is also a hold counts once; no more is given than the time since
   the deadline was set; a run with both tools is given nothing.
3. A hold of the one tool is a hold of the whole run: no node starts a session, nothing is written off. The
   probe asks that tool. On a site with one tool the probe says "not asked" for the other tool and writes
   nothing, `hold.py POOL status` has no line about the login of the other tool, that login is not read, and the
   supply sends no probe for a hold of the other tool that lies in the pool. On a site of both, both accounts
   are asked as on v0.1.0, whatever the runs of the pool are.
4. After a stop. A node of a later start takes nothing while the account is held; when the probe finds the
   account working it takes the session, with the time it had when its first session started; a scheduler that
   was started again does not report it lost.
5. The same in a run of Claude sessions (the recorded refusal of Claude Code).
6. Real node agents with the stand-in refusals (POOL/fake_refuse for the Codex account, POOL/fake_refuse.claude
   for the Claude account), in a run of each mode on a site of that one tool: the account refuses, the run
   holds, the node is stopped, a node that is started later waits, the probe says "refused", then "ok", and the
   session runs to its result.
7. A finding, measured with the rule's own function and not changed here: an account that stops working WITHOUT
   saying so is found by counting (six different tasks in a row within ten minutes, hold.ended). With six or
   more sessions at a time the hold opens at once and nothing is written off. With fewer, tasks have had their
   three tries and are reported failed before the sixth different task ends; with one session at a time and the
   longer waits between tries the hold never opens. An account that says so in words is held at the first
   session, whatever the number (parts 1 to 6).
A message of this file that names a commit by its id names the tree its expectation was measured on: the internal id of the tree the public v0.1.0 was made from, which does not resolve in this repository."""
import base64
import json
import os
import shutil
import signal
import subprocess
import sys
import tempfile
import time
from pathlib import Path

for k in list(os.environ):
    if k.startswith('PILOT_') or k in ('BOX_TOOLS', 'BOX_KIT', 'BOX_RO'):
        del os.environ[k]
os.environ['SUPPLY_DRY'] = '1'                      # the supply talks to its stand-in cluster
os.environ['PILOT_NODE_NAME'] = 'nodeA-101'
tree = Path(sys.argv[1]).resolve()
sys.path.insert(0, str(tree))
sys.path.insert(0, str(tree / 'tests' / 'more'))
import siteconf  # noqa: E402
import _site_made  # noqa: E402

made = Path(tempfile.mkdtemp(prefix='port_pm3_hold-')).resolve()
M = made / 'site'
site_p, site = _site_made.write(M, siteconf.KINDS)
(M / 'made-tools' / 'bwrap').write_text('#!/bin/sh\n# stand-in: it starts nothing and says one line\necho \'{"type":"stand-in"}\'\n')
py = M / 'made-blender' / '4.5' / 'python' / 'bin'      # the nodes' Python of this made-up site: the one that runs this test
py.mkdir(parents=True)
(py / 'python3.11').write_text('#!/bin/sh\nexec "%s" "$@"\n' % sys.executable)
os.chmod(py / 'python3.11', 0o755)
os.environ[siteconf.ENV] = str(site_p)
os.environ['PATH'] = '%s:%s' % (M / 'bin', os.environ['PATH'])      # the shell programs call `python3`
sys.path.insert(0, str(tree / 'tests' / 'core'))
from fixture import *  # noqa: E402,F401,F403
import c2vtree  # noqa: E402,F401
import hold  # noqa: E402
import homes  # noqa: E402
import notify  # noqa: E402
import records  # noqa: E402
import supply  # noqa: E402

lib.pace = lambda: None
DATA = tree / 'tests' / 'data' / 'pool'
STAMP = lambda m: dict(backend='slurm', models=m)    # noqa: E731
near = lambda a, b, tol=3.0: abs(a - b) < tol        # noqa: E731
todo = lambda: sorted(os.listdir(run / 'q/todo'))    # noqa: E731
ONE_SITE, ONE = {}, {}
for m in siteconf.TOOLS:                               # the same made-up site with one model tool
    ONE_SITE[m] = {siteconf.ENV: str(M / ('site.%s.json' % m))}
    (M / ('site.%s.json' % m)).write_text(json.dumps(dict(site, models=dict(site['models'], mode=m)), indent=1))
    ONE[m] = siteconf.Site(M / ('site.%s.json' % m))
BOTH = hold.SITE
assert BOTH.models_mode == 'both' and ONE['codex'].models_mode == 'codex' and ONE['claude'].models_mode == 'claude'
NOT_ASKED = 'not asked: this site has no %s sessions (`models.mode`: %s)'
cred = Path(hold.SITE.claude_login)
assert str(cred).startswith(str(made)), 'the login this test would read is not the made-up one: %s' % cred
write(cred, dict(claudeAiOauth=dict(accessToken='MADE-UP-CLAUDE-ACCESS', expiresAt=int((time.time() + 8 * 3600) * 1000))))
hold.CLAUDE_LOGIN, hold._login[0] = cred, 0
(root / 'runs.txt').write_text(str(run) + '\n')
# The run has homes to give, as every run that pool/mkrun.py makes has (empty ones, as for stand-in sessions). The
# sessions of this test are made without a pool. On this branch alone such a session takes no home, and these are
# never touched. Where this branch is joined with the seam, a session of a run of Codex sessions takes a home of
# the run's pool whatever it was made with, and a run without homes would stop there (lib.NoHome).
homes.seed(run, b'{}', dict(hi=homes.TOML % ('made-codex-model', 'high'), med=homes.TOML % ('made-codex-model', 'medium')), dict(hi=40, med=40))
CODEX_SAYS, CLAUDE_SAYS = 'You hit your spend cap', "You've hit your usage limit"


def agent_head(me):
    """The node agent's functions without its main loop (as tests/more/pool_hold.py loads it), for a node of this name."""
    old, os.environ['PILOT_NODE_NAME'] = sys.argv, me
    sys.argv = ['agent.py', str(root), '10']
    src = c2vtree.find('agent.py', tree)
    ns = {'__file__': str(src), '__name__': 'agent_head'}
    exec(compile(src.read_text().split('signal.signal(signal.SIGTERM')[0], str(src), 'exec'), ns)
    sys.argv = old
    ns['T_END'], ns['GPUS'] = time.time() + 7200, []
    assert ns['HPOOL'] == root and ns['ME'] == me and not ns['FAKE']
    return ns


def task(name, kind='codex', age=930.0, minutes=60):
    """A session of this run whose deadline was set `age` seconds ago, with `minutes` in all: in the queue, and in
    the scheduler's journal."""
    d = lib.new_session(name, 'Build it', 'author', pool=None, warm=False, agents=False)
    lib.submit(name, d, kind=kind, ngpu=0, minutes=minutes)
    t = lib.read_json(run / 'tasks' / (name + '.json'))
    b = time.time() - age
    t = dict(t, born=b, deadline=b + minutes * 60, hard=b + minutes * 60 + t['grace'])
    for p in (run / 'tasks' / (name + '.json'), run / 'q/todo' / ('c_%s.json' % name)):
        write(p, t)
    lib.C.SUB[name] = t
    return t


class Ended:
    pid = 0

    def __init__(self, rc):
        self.rc = rc

    def poll(self):
        return self.rc


def ended(ag, name, events, age, rc=1):
    """The session of this task on this node ran `age` seconds and has just ended with these events."""
    fn = 'c_%s.json' % name
    dst = run / 'q/run' / ('%s@%s' % (fn, ag['ME']))
    if not dst.exists():
        os.rename(run / 'q/todo' / fn, dst)
    t = lib.read_json(dst)
    d = Path(t['dir'])
    shutil.copyfile(DATA / events, d / 'log/events.jsonl')
    now = time.time()
    key = (str(run), name)
    ag['running'][key] = dict(proc=Ended(rc), task=t, gpus=[], start=now - age, first=now - age, file=dst.name, fh=[], claim_stat=dst.stat(),
                              run=run, work=d / 'inputs', previous=None, tries=0, retry_at=None, suffix='', topups=0, passes=[])
    return key


def tool(name, *args, env=None):
    return subprocess.run([sys.executable, '-B', str(c2vtree.find(name, tree))] + [str(a) for a in args], capture_output=True, text=True,
                          env=dict(os.environ, **(env or {})))


def given_lines(name=None):
    try:
        out = [json.loads(x) for x in (run / hold.GIVEN).read_text().splitlines()]
    except OSError:
        return []
    return [o for o in out if name is None or o['task'] == name]


def fresh():
    hold._cache.clear()


def forget():
    """A new process begins: what this one kept of the stamps is dropped (hold's stand-in memory, or the tree's
    memories where this branch is joined with them)."""
    hold._one.clear()
    for mod, name in (('siteconf', '_made'), ('onemodel', '_made'), ('lib', '_MADE')):
        getattr(sys.modules.get(mod), name, {}).clear()
    fresh()


only = lambda t: hold.shift(root, t['kind'], t['born'])      # noqa: E731  (what the holds alone add to this task's clock)
assert hold.refused('Claude usage limit reached. Your limit will reset at 3am.') and hold.refused(CODEX_SAYS + ' set by the owner of your workspace.')

# ---------------------------------------------------------------- 1. measured first: a run with both tools, as on v0.1.0
ag = agent_head('nodeA-101')
assert hold.one_tool(run) is None and hold.run_mode(run) == 'both' and hold.site_tools() == hold.KINDS
hold.SITE = ONE['codex']                             # a run without a stamp is a run of both, whatever the site says
forget()
assert hold.one_tool(run) is None and hold.run_mode(run) == 'both' and hold.site_tools() == ('codex',)
hold.SITE = BOTH
b0 = task('b0')                                      # one hour in all; its deadline was set 930 s ago ...
key = ended(ag, 'b0', 'codex_refused.jsonl', age=900)       # ... its session started 900 s ago, and now the account refuses
ag['reap']()
assert hold.held(root) == {'codex'} and key not in ag['running'] and (hold.active(root, 'codex', fresh=True) or {}).get('why', '').startswith(CODEX_SAYS)
back = lib.read_json(run / 'q/todo/c_b0.json')
assert back and near(back['hard'], b0['hard'], 1) and near(back['deadline'], b0['deadline'], 1), 'both tools: a refusal changed the deadline: %s' % back
assert 'given_s' not in back and not (run / hold.GIVEN).exists(), 'both tools: something was given back'
lost_s = 3600 - (back['deadline'] - time.time())
assert near(lost_s, 930, 5), 'both tools: the session has %d s less than its hour (15 minutes of them went to the refused session)' % lost_s
b1 = task('b1', age=3590)                            # ten seconds before its deadline ...
ended(ag, 'b1', 'codex_refused.jsonl', age=3500)     # ... the account refuses the session that ran since
ag['reap']()
lost = lib.read_json(run / 'q/done/b1.json')
assert lost and lost.get('lost') and lost['rc'] == -15 and 'too little time left to restart' in lost['error'] and 'c_b1.json' not in todo(), \
    'both tools: a session refused at the end of its time is reported lost: %s' % lost
time.sleep(1.1)
assert hold.close_hold(root, 'codex', 'by-hand')
os.unlink(run / 'q/todo/c_b0.json')

# ---------------------------------------------------------------- 2. rule R: a run with one tool
write(run / siteconf.MADE, STAMP('codex'))
# (a machine that makes a run of Codex sessions has the login of a subscription for it: without one a real node
# starts no session of such a run, tests/more/port_pm3_nologin.py. Up to here, a run of both, none was needed.)
b64 = lambda o: base64.urlsafe_b64encode(json.dumps(o).encode()).decode().rstrip('=')      # noqa: E731
assert str(hold.SITE.codex_login).startswith(str(made)) and not Path(hold.SITE.codex_login).exists()
write(Path(hold.SITE.codex_login), dict(OPENAI_API_KEY=None, last_refresh='2026-01-01T00:00:00Z', tokens=dict(
    id_token='%s.%s.MADE-UP-ID' % (b64(dict(alg='none')), b64(dict(sub='made-up-subject'))),
    access_token='%s.%s.MADE-UP-ACCESS' % (b64(dict(alg='none')), b64(dict(exp=time.time() + 24 * 3600))), refresh_token='MADE-UP-REFRESH', account_id='made-account-id')))
fresh()
assert hold.one_tool(run) is None, 'the stamp of a run folder is read once in a process and kept'
forget()
assert hold.one_tool(run) == 'codex' and hold.run_mode(run) == 'codex' and hold.site_tools() == hold.KINDS
c0, c1 = task('c0'), task('c1')                      # two sessions of the run, each an hour, deadlines set 930 s ago
assert abs(c0['born'] - c1['born']) > 1e-4
h0 = only(c0)                                        # the hold of part 1: it lies inside the 900 s this session ran, so it counts once below
assert 1 <= h0 <= 3
ended(ag, 'c0', 'codex_refused.jsonl', age=900)
ag['reap']()
back = lib.read_json(run / 'q/todo/c_c0.json')
got = given_lines()
assert len(got) == 1 and (got[0]['task'], got[0]['kind'], got[0]['born']) == ('c0', 'codex', c0['born']) and near(got[0]['end'] - got[0]['start'], 900, 1), got
assert hold.held(root) == {'codex'} and back and back['attempt'] == 1, back
assert near(back['given_s'], 900 - h0, 0.5), 'the 900 s, less the %d s of them that were a hold and were on the clock already: %s' % (h0, back)
assert near(back['hard'] - c0['hard'], 900, 1) and near(back['deadline'] - c0['deadline'], 900, 1) and near(back['shifted'], 900, 1), \
    'one tool: the time of the refused session is not back on its clock: %s' % back
assert near(back['deadline'] - time.time(), 3600 - 30, 8), 'one tool: the session has %.0f s, not the 3570 s it had at its first start' % (back['deadline'] - time.time())
fresh()
assert near(lib._hard('c0'), back['hard']), 'the scheduler (%.0f) and the node (%.0f) hold the task to different times' % (lib._hard('c0'), back['hard'])
assert near(lib._hard('c1'), c1['hard'] + only(c1), 1) and lib._hard('c1') - c1['hard'] < 60, 'another task of the run got the time of this one'
since = c0['born'] - 5                               # the clock of the scene this run is, in its film (kind None)
assert near(hold.shift(root, None, since, run=run) - hold.shift(root, None, since), 900 - h0, 0.5), 'the clock of the scene does not see the time'
assert hold.shift(root, 'claude', c0['born'], run=run) == 0, 'a clock of the other kind got the time'
c2 = task('c2', age=3590)                            # the case that part 1 lost
ended(ag, 'c2', 'codex_refused.jsonl', age=3500)
ag['reap']()
back2 = lib.read_json(run / 'q/todo/c_c2.json')
assert back2 and not (run / 'q/done/c2.json').exists() and near(back2['deadline'] - time.time(), 3510, 8), 'one tool: refused at the end of its time and not put back: %s' % back2
# a second refusal of the same task, after the hold: its own time, once
time.sleep(1.1)
assert hold.close_hold(root, 'codex', 'by-hand')
time.sleep(1.3)
fresh()
ended(ag, 'c0', 'codex_refused.jsonl', age=1.0)
ag['reap']()
again = lib.read_json(run / 'q/todo/c_c0.json')
assert len(given_lines('c0')) == 2 and near(again['given_s'], 901 - h0, 0.5) and near(again['hard'] - c0['hard'], again['shifted'], 0.01) and again['attempt'] == 1, again
fresh()
assert near(lib._hard('c0'), again['hard'])
# time that is a hold and a given span counts once; no more than the time since the deadline was set
fresh()
_, s0, e0 = min((x for x in hold._load(root, fresh=True) if x[0] == 'codex' and x[2] is not None), key=lambda x: x[1])      # the first hold of this pool
assert e0 > s0
g0 = task('g0', age=5000)
added = hold.give(root, run, g0, s0 - 100, s0 + (e0 - s0) / 2)
assert near(added, 100, 0.05), 'a span of %.1f s, of which %.1f s lie in a hold, added %.2f s' % (100 + (e0 - s0) / 2, (e0 - s0) / 2, added)
g1 = task('g1', age=500)
now = time.time()
added = hold.give(root, run, g1, now - 900, now)
assert 400 < added <= 500.01, 'a span of 900 s gave %.1f s to a task whose deadline was set 500 s ago' % added
rb = root / 'rb'
rb.mkdir()
assert hold.give(root, rb, g0, now - 100, now) == 0.0 and not (rb / hold.GIVEN).exists(), 'a run with both tools was given time'
(rb / hold.GIVEN).write_text(json.dumps(dict(task='g0', kind='codex', born=hold.born(g0), start=now - 100, end=now)) + '\n')
fresh()
assert hold.given(rb, None, 0, now) == [] and near(hold.shift(root, 'codex', hold.born(g0), run=rb), hold.shift(root, 'codex', hold.born(g0)), 0.5), \
    'a run with both tools: a file of given time that lies in its folder is not read'
ru = root / 'ru'                                     # a run whose stamp cannot be read is given nothing
ru.mkdir()
(ru / siteconf.MADE).write_text('{"models": "codex"}')
assert hold.one_tool(ru) == hold.UNREAD and hold.give(root, ru, g0, now - 100, now) == 0.0 and not (ru / hold.GIVEN).exists()

# ---------------------------------------------------------------- 3. a hold of the one tool is a hold of the whole run
taken = []
ag['launch'] = lambda key, t, fn, mine, r, **kw: taken.append(t['name'])
fresh()
assert hold.held(root) == {'codex'} and len(todo()) == 5
ag['claim']()
assert not taken and not os.listdir(run / 'q/run') and sorted(os.listdir(run / 'q/done')) == ['b1.json'], 'a held run started %s, or wrote something off' % taken
(root / 'fake').write_text('')                       # a test pool: the probe answers without a model
(root / 'fake_refuse').write_text('')
assert hold.probe(root, 'codex') == 'refused: stand-in' and hold.held(root) == {'codex'}
before = sorted(os.listdir(root / 'holds'))
assert hold.probe(root, 'claude') == 'refused: stand-in' and hold.held(root) == {'codex'}, \
    'a site of both: the other account is asked too (here the stand-in answers), as on 84f8122'
hold.SITE = ONE['codex']                             # the same pool on a site with the Codex CLI alone
assert hold.probe(root, 'claude') == NOT_ASKED % ('claude', 'codex') and hold.held(root) == {'codex'}
assert hold.probe(root, 'codex') == 'refused: stand-in'


class Never:
    def read_text(self):
        raise AssertionError('the login of Claude Code was read on a site that has no Claude sessions')


real_login, hold.CLAUDE_LOGIN, hold._login[0] = hold.CLAUDE_LOGIN, Never(), 0
assert hold.claude_expiry() is None and hold.claude_left() is None and hold.login_watch(root, 'nodeA-101') is None
hold.CLAUDE_LOGIN, hold._login[0], hold.SITE = real_login, 0, BOTH
assert hold.claude_expiry() is not None
p = tool('hold.py', root, 'probe', 'claude', env=ONE_SITE['codex'])
assert p.returncode == 0 and p.stdout.strip() == NOT_ASKED % ('claude', 'codex'), p.stdout + p.stderr
p = tool('hold.py', root, 'status', env=ONE_SITE['codex'])
assert p.returncode == 0 and 'claude login' not in p.stdout and 'codex' in p.stdout, p.stdout + p.stderr
p = tool('hold.py', root, 'status')
assert p.returncode == 0 and 'claude login: ends in' in p.stdout and 'codex' in p.stdout, 'a site of both: the status of 84f8122: ' + p.stdout + p.stderr
# the supply. A site of both: a probe for each held account, as on v0.1.0, whatever the runs are. A site with one
# tool: none for a hold of the other tool that lies in the pool
supply.nap = lambda s: None
pool = supply.Pool(root)
a = supply.options(['--no-cpu', '--no-notify', '--poll', '0', '--max-sess', '9'])
st = dict(notifier=notify.Notifier(root, say=lambda text: True))
jobs = lambda name: sum(1 for j in supply.SIM.jobs.values() if j['name'] == name)      # noqa: E731
real_now = supply.now
assert hold.open_hold(root, 'claude', CLAUDE_SAYS + ' (a hold of the other tool, left in the pool)', 'nodeA-101')
fresh()
assert hold.held(root) == {'codex', 'claude'} and hold.one_tool(run) == 'codex'
supply.now = lambda: time.time() + 601
supply.step(pool, a, st)
assert jobs('c2v-probe') == 2 and 'probe-codex' in st and 'probe-claude' in st, (jobs('c2v-probe'), sorted(k for k in st if k.startswith('probe')))
asked = st['probe-claude']
hold.SITE = ONE['codex']
supply.now = lambda: time.time() + 1300
supply.step(pool, a, st)
assert jobs('c2v-probe') == 3 and st['probe-claude'] == asked and st['probe-codex'] > asked, (jobs('c2v-probe'), st['probe-codex'], st['probe-claude'], asked)
hold.SITE = BOTH
supply.now = real_now
st['notifier'].close()
time.sleep(1.1)
assert hold.close_hold(root, 'claude', 'by-hand')
fresh()
assert sorted(x for x in os.listdir(root / 'holds') if x.startswith('probe-')) == sorted(x for x in before if x.startswith('probe-')), 'a stand-in probe made a home'

# ---------------------------------------------------------------- 4. after a stop: a later start waits, then goes on
(root / 'fake_refuse').unlink()
for fn in todo():
    if fn != 'c_c0.json':
        os.unlink(run / 'q/todo' / fn)
lib.C.SUB['c0'] = lib.read_json(run / 'tasks/c0.json')      # a scheduler that was started again: the task as its journal holds it
ag2, taken2 = agent_head('nodeB-202'), []            # a node of a later start: nothing of the first is in its memory
ag2['launch'] = lambda key, t, fn, mine, r, **kw: taken2.append(t)
fresh()
ag2['claim']()
assert not taken2 and todo() == ['c_c0.json'], 'a node of a later start took a session of a held account'
assert hold.probe(root, 'codex') == 'ok' and not hold.held(root)
for i in range(8):                                   # (a start takes a slot of the pool: the next moment if this one is taken)
    fresh()
    ag2['claim']()
    if taken2:
        break
    time.sleep(0.7)
assert [t['name'] for t in taken2] == ['c0'], 'the account works again and no node took the session: %s' % todo()
t = taken2[0]
fresh()
assert near(t['hard'], lib._hard('c0'), 2), 'the scheduler would report it lost at %.0f, the node holds it to %.0f' % (lib._hard('c0'), t['hard'])
assert near(t['hard'] - time.time(), 3600 + 75 - 30, 25), 'it starts with %.0f s; at its first start it had 3645 s' % (t['hard'] - time.time())
assert near(lib.read_json(run / 'q/run/c_c0.json@nodeB-202')['hard'], t['hard'], 0.01) and near(t['given_s'], 901 - h0, 0.5)
for p in (run / 'q/run').iterdir():
    p.unlink()

# ---------------------------------------------------------------- 5. a run of Claude sessions
write(run / siteconf.MADE, STAMP('claude'))
forget()
assert hold.one_tool(run) == 'claude'
k0, k1 = task('k0', kind='claude'), task('k1', kind='claude')
hk = only(k0)                                        # the hold of the other tool that part 3 left: inside the 900 s, counted once
assert 1 <= hk <= 3
ended(ag, 'k0', 'claude_refused.jsonl', age=900)
ag['reap']()
back = lib.read_json(run / 'q/todo/c_k0.json')
h = hold.active(root, 'claude', fresh=True) or {}
assert hold.held(root) == {'claude'} and not h.get('auto') and h.get('why', '').startswith(CLAUDE_SAYS), h
got = given_lines('k0')
assert len(got) == 1 and got[0]['kind'] == 'claude' and near(got[0]['end'] - got[0]['start'], 900, 1), got
assert back and near(back['given_s'], 900 - hk, 0.5) and near(back['hard'] - k0['hard'], 900, 1) and near(back['deadline'] - time.time(), 3570, 8), back
fresh()
assert near(lib._hard('k0'), back['hard']) and lib._hard('k1') - k1['hard'] < 60
taken.clear()
ag['claim']()
assert not taken and sorted(todo()) == ['c_k0.json', 'c_k1.json'], 'a held run of Claude sessions started %s' % taken
hold.SITE = ONE['claude']                            # a site with Claude Code alone: the other tool is not asked, and the stand-in
assert hold.probe(root, 'codex') == NOT_ASKED % ('codex', 'claude') and hold.held(root) == {'claude'}      # refusal of its one tool is its own flag
(root / 'fake_refuse.claude').write_text('')
assert hold.probe(root, 'claude') == 'refused: stand-in' and hold.held(root) == {'claude'}
hold.SITE = BOTH
p = tool('hold.py', root, 'status')
assert p.returncode == 0 and 'claude login: ends in' in p.stdout, p.stdout + p.stderr
(root / 'fake_refuse.claude').unlink()
os.unlink(run / 'q/todo/c_k1.json')
ag3, taken3 = agent_head('nodeC-303'), []
ag3['launch'] = lambda key, t, fn, mine, r, **kw: taken3.append(t)
fresh()
ag3['claim']()
assert not taken3
time.sleep(1.1)
assert hold.probe(root, 'claude') == 'ok' and not hold.held(root)
for i in range(8):
    fresh()
    ag3['claim']()
    if taken3:
        break
    time.sleep(0.7)
assert [t['name'] for t in taken3] == ['k0'] and near(taken3[0]['hard'] - time.time(), 3645, 25), (todo(), taken3)
for p in (run / 'q/run').iterdir():
    p.unlink()

# ---------------------------------------------------------------- 6. real node agents with the stand-in refusals
ENV = dict(os.environ, PILOT_FAKE='1', PILOT_TEST_GPUS='0', PILOT_NO_HOST='1')


def node(name, mode):
    return subprocess.Popen([sys.executable, '-B', str(c2vtree.find('agent.py', tree)), str(root), '60'], env=dict(ENV, PILOT_NODE_NAME=name, **ONE_SITE[mode]),
                            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def until(what, cond, limit=90):
    end = time.time() + limit
    while time.time() < end:
        if cond():
            return
        time.sleep(0.3)
    logs = ''.join('\n--- %s\n%s' % (p.name, p.read_text(errors='replace')[-1200:]) for p in sorted(root.glob('log/*')) if p.is_file())
    raise AssertionError('not within %d s: %s%s' % (limit, what, logs))


def allowance(mode, flag, says, name):
    """A run with the tool `mode` alone, on a site with that tool alone, from the refusal to the result."""
    other = [k for k in hold.KINDS if k != mode][0]
    write(run / siteconf.MADE, STAMP(mode))
    forget()                                        # (this process, which makes the session, plays a scheduler started after the stamp was written)
    for sub in ('q/todo', 'q/run'):
        for p in (run / sub).iterdir():
            p.unlink()
    (root / flag).write_text('')
    d = lib.new_session(name, 'Build it', 'author', pool=None, warm=False, agents=False)
    lib.submit(name, d, kind=mode, ngpu=0, minutes=30)
    fn, done = 'c_%s.json' % name, run / 'q/done' / (name + '.json')
    first = node('nodeE-%s-1' % mode, mode)
    until('the hold of the %s sessions' % mode, lambda: hold.active(root, mode, fresh=True))
    until('the refused session back in the queue', lambda: todo() == [fn] and not os.listdir(run / 'q/run'))
    h = hold.active(root, mode, fresh=True)
    assert not h.get('auto') and says in h['why'], h
    back = lib.read_json(run / 'q/todo' / fn)
    assert not done.exists() and len(given_lines(name)) == 1 and given_lines(name)[0]['kind'] == mode and 'given_s' in back, (given_lines(name), back)
    first.send_signal(signal.SIGTERM)                # the pool is stopped while the account is held ...
    first.wait(timeout=60)
    second = node('nodeE-%s-2' % mode, mode)         # ... and started again later
    time.sleep(8)
    assert todo() == [fn] and not done.exists() and second.poll() is None, 'the node of a later start did not wait while the account is held'
    assert tool('hold.py', root, 'probe', mode, env=ONE_SITE[mode]).stdout.strip() == 'refused: stand-in' and hold.active(root, mode, fresh=True)
    assert tool('hold.py', root, 'probe', other, env=ONE_SITE[mode]).stdout.strip() == NOT_ASKED % (other, mode)
    (root / flag).unlink()
    assert tool('hold.py', root, 'probe', mode, env=ONE_SITE[mode]).stdout.strip() == 'ok' and not hold.active(root, mode, fresh=True)
    until('the result of the session', done.exists, 120)
    res = lib.read_json(done)
    second.send_signal(signal.SIGTERM)
    second.wait(timeout=60)
    assert res['rc'] == 0 and not res.get('lost') and res['node'] == 'nodeE-%s-2' % mode, res
    evs = [e['ev'] for e in records.read(run) if e.get('task') == name]
    assert evs.count('refused') == 1 and evs.count('requeue') == 1 and evs.count('end') == 1, evs
    return h['why']


why_codex = allowance('codex', 'fake_refuse', 'spend cap', 'e1')
time.sleep(1.1)
why_claude = allowance('claude', 'fake_refuse.claude', 'usage limit', 'e2')


# ---------------------------------------------------------------- 7. a finding: an account that stops working without a word
def silent(c, w1, w2, n=14, run_s=1.0):
    """c sessions at a time; every session ends `run_s` seconds after its start without a step of work and without
    a word of the account. The node tries a task three times (agent.reap: a wait of 15 to 45 s, then of 60 to 150
    s; here w1 and w2) and then reports it failed. Every ending is told to hold.ended, as the node does.
    Returns (the seconds from the first ending to the hold, or None when it never opens; the tasks that were
    reported failed before it)."""
    p = made / ('silent-%d-%d-%d-%d' % (c, w1, w2, run_s))
    p.mkdir()
    t0, ends, free = time.time() - 30000, [], [0.0] * c
    for i in range(n):
        s = min(range(c), key=lambda j: free[j])
        t = free[s]
        for j, w in enumerate((0, w1, w2)):
            t += w + run_s
            ends.append((t, 't%02d' % i, j == 2))
        free[s] = t
    ends.sort()
    failed = 0
    for t, name, last in ends:
        if hold.ended(p, 'codex', False, 'n1', 'run/' + name, now=t0 + t):
            return round(t - ends[0][0]), failed
        failed += last
    return None, failed


assert (hold.STREAK, hold.STREAK_MIN) == (6, 10.0)
found = {c: silent(c, 30, 105) for c in (8, 6, 5, 3, 2, 1)}       # the middle of the node's two waits
assert found == {8: (0, 0), 6: (0, 0), 5: (138, 5), 3: (138, 3), 2: (276, 4), 1: (690, 5)}, found
slow = silent(1, 45, 150)                            # one session at a time and the longest waits
late = silent(1, 30, 105, run_s=60.0)                # one session at a time, each a minute long before it ends
assert slow == (None, 14) and late == (None, 14), (slow, late)

shutil.rmtree(made, ignore_errors=True)
print('port_pm3_hold ok: both tools, a refusal after 900 s leaves the clock as it was (%d s gone) and one at the end of the time is lost; one tool, '
      'the 900 s are given back to that task alone and the node, the scheduler and the scene agree; a hold of the one tool holds the run; on a '
      'site with one tool the other is not asked, on a site of both it is, as before; after a stop a later node waits and goes on; real agents: '
      'codex "%s", claude "%s", each to its result. FINDING '
      '(not changed): an account that fails without a word, sessions at a time -> (seconds to the hold, tasks reported failed first): %s; '
      'one at a time with the longest waits or with sessions of a minute: never held' % (lost_s, why_codex[:40], why_claude[:40], found))
