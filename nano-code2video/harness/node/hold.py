# Copyright (c) 2026 NVIDIA CORPORATION & AFFILIATES. All rights reserved.
# SPDX-License-Identifier: Apache-2.0

"""A pool-wide hold on one kind of session (codex or claude) while its account refuses work.

An account can refuse every new session when it reaches its spending limit. If each refusal counts as a failed
task, stages advance without the work. Pause new sessions for that account and freeze the clocks of waiting
tasks until the account accepts work again.

Files, all in the pool folder:
  hold.<kind>                        the open hold: {"start": t, "why": text, "by": who}
  holds/<kind>-<start>-<end>.json    holds that are over
  holds/probe-*                      the folders and logs of probes

While a hold is open
  - a node agent starts no session of that kind, and puts a session that was refused back into the queue (agent.py);
  - a deadline counts the hold out: shift() is the number of seconds to add to a deadline that was set at `since`,
    and both sides (agent.py when it claims, lib.py when it decides that a task is lost) compute it from the same files;
  - the supply does not order nodes for the waiting tasks of that kind, and submits a small CPU job every few
    minutes that asks the account one word (supply.py -> `hold.py POOL probe KIND`); the first probe that gets an
    answer closes the hold;
  - a GPU node that has had nothing to run for PILOT_HOLD_IDLE_MIN minutes gives its GPUs back (agent.py); the
    supply orders GPUs again when the hold is over and work waits;
  - the owner is told at once (notify.py reads the holds and the alarms).

Who opens a hold. Nobody has to: the node agents do, in three ways (the field `auto` of the hold says which):
  (none)   a session ended with the account's own words for "no" (REFUSED, LOGIN below);
  streak   STREAK different tasks of a kind ended in a row, anywhere in the pool, within STREAK_MIN minutes, without
           the model having done a single step, whatever the service said or did not say (ended(), worked()). The
           probe is sent at once. If the account answers the probe and sessions go on ending like that, the second
           such hold within REPEAT_MIN minutes stays until the owner lifts it: something else is wrong;
  login    the Claude login expires before a session could end (claude_left(), claude_need(): all the time the
           session has left, however long), or its expiry time cannot be read. Sessions that the login still
           covers go on; the others wait and their clocks stand still. No probe: every node and the supply read
           the login's expiry time, and the hold ends when the login has been renewed and lasts as long as the
           session that opened the hold asked for (`need` of the hold). A warning is written once, CLAUDE_WARN
           minutes before the login ends (login_watch).
A hold is never worked around with another account or key.

A person's hold. `hold.py POOL open KIND "why"` (tools/launch.sh POOL pause) opens a hold that says `by: by-hand`.
It is the person's: the supply sends no probe for it, a probe that is run all the same does not lift it whatever the
account answers, and a renewed login does not lift it either. It stays until a person closes it (`close`, launch.sh
POOL go). Opening by hand a hold that was found automatically and is still open makes it the person's (it keeps its
start; what it was is kept in `was`). `close` by hand lifts either kind.

By hand:
  python3 node/hold.py POOL status
  python3 node/hold.py POOL open KIND "why"
  python3 node/hold.py POOL close KIND
  python3 node/hold.py POOL probe KIND        one probe now, in this process (meant for a compute node)
  python3 node/hold.py POOL blank [all]       runs with one model tool: every copy of a login that no session is using
                                              is made `{}` (blank_pool). `all`: every copy, for a pool that was
                                              stopped and has no node left
  python3 node/hold.py POOL logins            for each run, and for the homes of the pool's probes: how many
                                              login-named files lie there and how many are not blank, by place,
                                              told by their size (no file is opened)
"""
import json
import os
import re
import subprocess
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))  # the install root: c2vtree.py and the folders it answers for
import c2vtree  # noqa: E402,F401  (the modules in the group folders of the install are found from here on)
import records  # noqa: E402  (holds are part of every film's record)
import ask as askmod  # noqa: E402  (the price of a short call's cache write; `ask` is a local name in probe())
import gate  # noqa: E402  (the time a run waits for a person stops its clocks like a hold)
import siteconf  # noqa: E402  (this cluster's logins, models and paths, read from the site file)

SITE = siteconf.site()

KINDS = ('codex', 'claude')
# what an account says when it will not work for a long time (a rate limit or an overloaded service is not that:
# those pass in seconds and the agent tries again by itself)
REFUSED = re.compile(r'spend(ing)? cap|usage limit|insufficient[_ ](quota|credits?|balance|funds)|exceeded your current quota|'
                     r'credit balance is too low|out of credits|billing|payment required|account (is|has been) (suspended|deactivated|disabled)|'
                     r'(5-hour|weekly|session|daily|monthly) limit|hit your limit', re.I)
LOGIN = re.compile(r'Failed to load cloud config bundle|not logged in|401 Unauthorized|invalid[_ ](api[_ ]key|token)|'
                   r'token (is |has )?expired|please (log ?in|sign in)', re.I)
_cache = {}


# ---------------------------------------------------------------- one model tool (the modes `codex` and `claude`)
# The mode of a run is a fact of the run: the stamp it was made with (RUN/stamp.json, siteconf.made). A run without
# the file is a run of both tools, whatever the site file says on the day it is looked at; no site file is asked
# for it. The one reader is siteconf.made, which asks the file system once per run folder in a process and keeps
# its answer; nothing here keeps a stamp or a mode of its own.
UNREAD = 'unreadable'          # one_tool() of a run whose stamp cannot be read
_one = {}                      # the folders of the runs this process met that have one tool or a stamp that cannot be read (known(), unread()): {folder: the tool, or what is wrong}


def run_mode(run):
    """The models mode the run in this folder was made with: `both`, `codex` or `claude`. ValueError or OSError for
    a stamp that cannot be read (siteconf.made keeps no error: the file is read again at the next call)."""
    return siteconf.made(run).get('models', siteconf.MODES[0])


def one_tool(run):
    """The one model tool of the run in this folder ('codex' or 'claude'); None for a run of both; UNREAD for a run
    whose stamp cannot be read. Such a run is never a run of both in silence: a node takes no task of it and says so
    once (agent.claim), its copies of a login are blanked as those of a run with one tool, and no time is given
    back to it (rule R). For a run of both nothing asks the file system again after the first look at its folder."""
    try:
        mode = run_mode(run)
    except (ValueError, OSError) as exc:
        _one[str(run)] = str(exc)[:300]
        return UNREAD
    if mode == siteconf.MODES[0]:
        _one.pop(str(run), None)
        return None
    _one[str(run)] = mode
    return mode


def unread(run):
    """The sentence about a run whose stamp cannot be read (one_tool() answered UNREAD)."""
    return 'run %s: %s. No task of it is started and its copies of a login are blanked, until the file is a stamp again' % (
        Path(run).name, _one.get(str(run)) or 'its stamp.json cannot be read')


def known():
    """The runs this process has found to have one tool or a stamp that cannot be read. [] in a process that has
    only seen runs of both: such a process looks at nothing when it ends (agent.left_logins)."""
    return [Path(k) for k in _one]


def site_tools():
    """The model tools this site has: both, or the one its `models.mode` names. No file is read. A site of both
    tools does not load common/needs.py for the answer: a run of both loads no module that v0.1.0 does not."""
    if SITE.models_mode == siteconf.MODES[0]:
        return siteconf.TOOLS
    import needs                                    # (what a run with one model tool asks: loaded where it is asked)
    return needs.tools(SITE.models_mode)


def login_failed(stderr_text):
    """The line with which a session's client says that its login was not accepted, or None. For a session that ended
    before its first event: the account did not take it, the task itself has not been tried (seen 2026-12-19 20:31,
    when the login had been renewed after the runs were made and every prepared copy carried the old access token)."""
    m = LOGIN.search(stderr_text or '')
    if not m:
        return None
    line = [x for x in (stderr_text or '').split('\n') if LOGIN.search(x)][-1]
    return re.sub(r'\s+', ' ', line).strip()[:220]


# The first line of config.toml in the home of a Codex session of a run with one model tool. SHOWN (without a
# session): Codex CLI 0.177.4 reads the key and takes exactly `chatgpt` and `api` for it. NOT SHOWN: that the CLI
# then refuses a key. What keeps a session off a paid key is that it has none: its home holds no API key
# (needs.codex_copy) and its sandbox no variable with one (node/box.sh). login_seen() records what a real probe
# shows of the login it used.
FORCED = 'forced_login_method = "chatgpt"\n'
LOGINS = ('auth.json', '.credentials.json')        # the names a copy of a login has in a home
LEFT = LOGINS + ('.auth.json.new',)                # ... and the name session_login() writes before it puts the copy in place: what a
                                                   # node killed between the two leaves. blank_left(), blank_pool() and logins_left() look at these


class NoLogin(RuntimeError):
    """A session of a run with one model tool cannot be given a login, because the machine has no login of a
    subscription for its tool. Waiting a minute does not heal that: the node opens the pool's hold (no_login)."""

    def __init__(self, kind):
        import needs
        RuntimeError.__init__(self, 'no login of a subscription for %s' % needs.NAME[kind])
        self.kind = kind


def _blank(path):
    """Make `{}` of one copy of a login. 1 if it held more than that: told by its size, the file is never read."""
    try:
        if os.stat(path).st_size > 2:
            Path(path).write_text('{}')
            return 1
    except OSError:
        pass
    return 0


def _claimed(run, name):
    """Does a node hold the task of this name (RUN/q/run/g_NAME.json@NODE or c_NAME.json@NODE)? The folder is listed
    at the moment of the question."""
    try:
        return any('@' in fn and not fn.startswith('.') and fn.partition('@')[0][2:-5] == name for fn in os.listdir(Path(run) / 'q' / 'run'))
    except OSError:
        return False


def blank_left(run, force=False):
    """A run with one model tool: every copy of a login in the run's folder that no session is using is made `{}`.
    Such a run keeps a login only in the home of a session that runs: the node gives it at the start
    (session_login, mkchome.py) and takes it back at the end, on a send-back, on a retry and when it stops
    (agent.py). What is found here was left by a node that was killed. The seed and the homes no session took
    hold `{}` from the start and are looked at all the same.
      force False  the copy of a task that a node holds is left alone. A node takes a task (its file in RUN/q/run)
                   before it gives the session its copy, and the claims are listed after a copy was found: so a
                   session that starts or runs is never touched, and no clock is compared. The copy of a task
                   whose node was killed stays until a node takes the task over, which blanks it (agent.orphans)
      force True   every copy: for a run that has ended and for a pool that is stopped
    A run whose stamp cannot be read is treated as a run with one tool. Returns how many files were blanked; 0, and
    nothing is looked at, for a run of both. A copy is a file with one of the names of LEFT: the two a home holds, and
    the one session_login() writes before it puts the copy in place. No file is opened to be read (_blank)."""
    if not one_tool(run):
        return 0
    run, n = Path(run), 0
    spare = [run / 'homes' / '.seed']
    for pat in ('homes/.seed/made/*', 'homes/*/*'):
        spare += sorted(run.glob(pat))
    for d in spare:
        for name in LEFT:
            n += _blank(d / name)
    try:
        names = sorted(os.listdir(run / 's'))
    except OSError:
        names = []
    for name in names:
        for f in LEFT:
            p = run / 's' / name / 'home' / f
            try:
                full = os.stat(p).st_size > 2
            except OSError:
                full = False
            if full and (force or not _claimed(run, name)):
                n += _blank(p)
    return n


def blank_pool(pool, force=False, runs=None):
    """blank_left() for runs of a pool; and, on a site with one model tool, the homes of probes that a kill left
    (written more than five minutes ago by this machine's clock: a probe takes four at most, and blanks its own
    copy when it ends).
      runs   the runs to look at: a node hands the ones it has read when it starts, and the ones it knows to have
             one tool when it ends (known()). None: every run in POOL/runs.txt (the verb `blank`)
      force  every copy, for a pool that was stopped and has no node left (`hold.py POOL blank all`, after
             tools/launch.sh POOL stop)
    Returns how many files were blanked. Runs of both tools on a site of both: nothing is touched."""
    pool, n = Path(pool), 0
    if runs is None:
        try:
            runs = [pool / x.strip() for x in dict.fromkeys((pool / 'runs.txt').read_text().split('\n')) if x.strip()]
        except OSError:
            runs = []
    for run in runs:
        n += blank_left(run, force)
    if SITE.models_mode != siteconf.MODES[0]:
        now = time.time()
        for d in sorted(pool.glob('holds/probe-*/home')):
            for name in LEFT:
                try:
                    old = force or now - os.stat(d / name).st_mtime > 300
                except OSError:
                    continue
                n += _blank(d / name) if old else 0
    return n


def logins_left(run):
    """For a look at a pool that was stopped: how many login-named files lie in the folder of a run, and how many
    of them are not blank, by where they lie. Told by the size of a file and nothing else (a blank one is `{}`, two
    bytes): no file is opened, so the look is the same on a real run as in a test.
      seed       the seed of the run's homes
      homes      the homes made for sessions to come
      held       the homes of sessions whose task a node holds (RUN/q/run), or held when it was killed
      sessions   the homes of every other session: ended, sent back, stopped
    A login-named file is a copy in a home (LOGINS) or the name a copy has while it is put in place (LEFT).
    -> {place: [files, files that are not blank]}"""
    run, out = Path(run), dict(seed=[0, 0], homes=[0, 0], held=[0, 0], sessions=[0, 0])

    def count(place, p):
        try:
            size = os.stat(p).st_size
        except OSError:
            return
        out[place][0] += 1
        out[place][1] += size > 2

    for name in LEFT:
        count('seed', run / 'homes' / '.seed' / name)
        for pat in ('homes/.seed/made/*', 'homes/*/*'):
            for d in sorted(run.glob(pat)):
                count('homes', d / name)
    try:
        names = sorted(os.listdir(run / 's'))
    except OSError:
        names = []
    for s in names:
        for name in LEFT:
            count('held' if _claimed(run, s) else 'sessions', run / 's' / s / 'home' / name)
    return out


def probes_left(pool):
    """The same count for the homes of the pool's probes (POOL/holds/probe-*/home), which lie in no run: a probe
    gives its session a copy and blanks it when it ends, so what is not blank here was left by a probe that was
    killed (blank_pool blanks it on a site with one model tool). By size alone, no file is opened.
    -> [homes, files, files that are not blank]"""
    homes = sorted(Path(pool).glob('holds/probe-*/home'))
    out = [len(homes), 0, 0]
    for d in homes:
        for name in LEFT:
            try:
                size = os.stat(d / name).st_size
            except OSError:
                continue
            out[1] += 1
            out[2] += size > 2
    return out


def session_login(home, tokens_only=False):
    """Give a Codex session the login as it is now (the copy prepared with the run goes stale when the login is renewed
    afterwards). The refresh token is left out, as in mkrun.py: a session can never renew or change the real login.
    tokens_only (a run with one model tool): the copy holds the tokens of the subscription and nothing else of the
    file (needs.codex_copy), and config.toml of the home begins with FORCED.
    False, and the prepared copy stays as it is, when the login cannot be read."""
    try:
        auth = json.loads(Path(SITE.codex_login).read_text())
        if not auth['tokens']['access_token']:
            return False
        auth['tokens']['refresh_token'] = ''
        home = Path(home)
        if tokens_only:
            import needs
            auth = needs.codex_copy(auth)
            if FORCED not in (home / 'config.toml').read_text():
                (home / 'config.toml').write_text(FORCED + (home / 'config.toml').read_text())
        tmp = home / '.auth.json.new'
        fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
        os.write(fd, json.dumps(auth).encode())
        os.close(fd)
        os.replace(tmp, home / 'auth.json')
        return True
    except Exception:
        return False


def starts_dir(pool):
    """The folder in which session starts take their slots (agent.start_slot, lib.pace: one file per slot, created
    exclusively). What the slots protect is on the account's side: the service refuses starts that come faster than
    it has been seen to take, whichever pool they come from. Every pool that works on the same account therefore
    takes its slots from one folder, named in PILOT_STARTS (tools/launch.sh sets it for a real start; the nodes and
    the schedulers they host inherit it). Without the variable, or when that folder cannot be made, the pool's own
    folder as before: such pools pace alone, and two of them together start twice as fast."""
    d = os.environ.get('PILOT_STARTS')
    if d:
        try:
            Path(d).mkdir(parents=True, exist_ok=True)
            return Path(d)
        except OSError:
            pass
    return Path(pool) / 'starts'


def refused(text):
    """The sentence in which an account refuses work, or None. `text` is what the service said, not what a model wrote."""
    m = REFUSED.search(text or '')
    if not m:
        return None
    a = max(0, text.rfind('"', 0, m.start()) + 1, m.start() - 160)
    return re.sub(r'\s+', ' ', text[a:m.end() + 140]).split('"')[0].strip()[:220]


def refused_in_events(path, tail=30000):
    """Look at the end of a Codex session's event stream: only its error lines count."""
    try:
        with open(path, 'rb') as f:
            f.seek(0, 2)
            n = f.tell()
            f.seek(max(0, n - tail))
            text = f.read().decode('utf-8', 'replace')
    except OSError:
        return None
    for line in reversed(text.split('\n')):
        if '"type":"error"' in line or '"type": "error"' in line or 'turn.failed' in line:
            r = refused(line)
            if r:
                return r
    return None


def _load(pool, fresh=False):
    """[(kind, start, end or None)], read at most every 5 s."""
    pool = Path(pool)
    now = time.time()
    c = _cache.get(str(pool))
    if c and not fresh and now - c[0] < 5:
        return c[1]
    out = []
    for k in KINDS:
        try:
            o = json.loads((pool / ('hold.' + k)).read_text())
            out.append((k, float(o['start']), None))
        except (OSError, ValueError, KeyError, TypeError):
            pass
    try:
        for n in os.listdir(pool / 'holds'):
            m = re.match(r'(%s)-(\d+)-(\d+)\.json$' % '|'.join(KINDS), n)
            if m:
                out.append((m.group(1), float(m.group(2)), float(m.group(3))))
    except OSError:
        pass
    _cache[str(pool)] = (now, out)
    return out


def active(pool, kind, fresh=False):
    """The open hold of this kind as a dict, or None."""
    if not any(k == kind and e is None for k, s, e in _load(pool, fresh)):
        return None
    try:
        return json.loads((Path(pool) / ('hold.' + kind)).read_text())
    except (OSError, ValueError):
        return dict(start=time.time(), why='?')


def held(pool):
    return {k for k, s, e in _load(pool) if e is None}


def _waits(run):
    """The waits of a run (gate.waits), read at most every 5 s."""
    now = time.time()
    c = _cache.get('waits:' + str(run))
    if c and now - c[0] < 5:
        return c[1]
    out = gate.waits(run)
    _cache['waits:' + str(run)] = (now, out)
    return out


BREAK = 'hold.break'         # POOL/hold.break: the break that is open; holds/break-START-END.json: the breaks that are over


_named = set()               # the files of breaks that are over which this process counted by their names (said once each)


def _edges(pool, name, m):
    """(start, end) of a break that is over. The exact moments are inside its file; its name has their whole
    seconds. A file that cannot be read, or that says other seconds than its name, counts by its name: up to one
    second either way. That is said once, in POOL/alarm.log, by each process that meets it."""
    s, e = float(m.group(1)), float(m.group(2))
    try:
        o = json.loads((pool / 'holds' / name).read_text())
        a, b = float(o['start']), float(o['end'])
        if (int(a), int(b)) == (int(s), int(e)):
            return a, b
    except (OSError, ValueError, KeyError, TypeError):
        pass
    if name not in _named and (pool / 'holds' / name).exists():    # (not one that was removed in this moment: a break joined to the next)
        _named.add(name)
        note(pool, 'the break record holds/%s cannot be read or does not say the seconds of its name: this break is counted by '
                   'the whole seconds of its name (up to one second either way)' % name)
    return s, e


def _breaks(pool, fresh=False):
    """(start of the open break or None, [(start, end)] of the breaks that are over), read at most every 5 s: a
    process sees a break that another process opened or ended up to 5 s late, never later."""
    pool = Path(pool)
    now = time.time()
    c = _cache.get('breaks:' + str(pool))
    if c and not fresh and now - c[0] < 5:
        return c[1]
    start, over = None, []
    try:
        start = float(json.loads((pool / BREAK).read_text())['start'])
    except (OSError, ValueError, KeyError, TypeError):
        pass
    try:
        for n in os.listdir(pool / 'holds'):
            m = re.match(r'break-(\d+)-(\d+)\.json$', n)
            if m:
                over.append(_edges(pool, n, m))
    except OSError:
        pass
    _cache['breaks:' + str(pool)] = (now, (start, over))
    return start, over


def breaks(pool, now):
    """Rule B, the breaks of a pool on the backend `local`: [(start, end)], no end later than `now`. A break is the
    time the pool has no worker: from the last sign of life of a worker (stopped by the person, cancelled, at its
    time limit, killed, or its machine went down: all the same) to the first sign of life of the next worker. A
    worker's sign of life is its heartbeat, POOL/nodes/NODE.json, field `t` (node/agent.py). One machine has no
    second node that goes on meanwhile, so in a break no clock of the pool runs: not a session's, not a code
    task's, not one the scheduler keeps. Two breaks that touch are one.
    The files: POOL/hold.break, the break that is open, {"start": t, "why": text, "by": who}; POOL/holds/
    break-START-END.json, the breaks that are over (whole seconds in the name, the exact moments inside: the
    moments inside are what counts, _edges). The supervisor of a local job writes them (pool/local.py, with
    break_open and break_close). A process reads them again at most every 5 s (_breaks): one that lives across
    the opening or the end of a break, as the supply does and a scheduler may, sees it up to 5 s late, never
    later. With the backend `slurm` there is no such file and nothing is read."""
    if SITE.backend == 'slurm':
        return []
    start, over = _breaks(pool)
    out = [(s, min(e, now)) for s, e in over]
    if start is not None:
        out.append((start, now))
    return out


def _joined(pool, o):
    """Two breaks that touch are one. When a break that is over ends in the whole second in which the break `o`
    starts, or later, `o` takes its start and says which file it joins: that file is returned, and the caller
    removes it once `o` is written. Else None."""
    try:
        names = os.listdir(pool / 'holds')
    except OSError:
        return None
    for n in sorted(names):
        m = re.match(r'break-(\d+)-(\d+)\.json$', n)
        if m and int(m.group(1)) <= int(o['start']) <= int(m.group(2)):
            start = float(m.group(1))
            try:
                start = float(json.loads((pool / 'holds' / n).read_text())['start'])
            except (OSError, ValueError, KeyError, TypeError):
                pass
            o.update(start=min(start, o['start']), joined=n)
            return pool / 'holds' / n
    return None


def break_open(pool, start, why, by):
    """The pool has had no worker since `start`, the last sign of life of the worker that is gone. A break that is
    open already keeps its start; a break that ended at `start` is opened again (two breaks that touch are one)."""
    pool = Path(pool)
    if (pool / BREAK).exists():
        return False
    o = dict(start=float(start), why=why, by=by)
    old = _joined(pool, o)
    tmp = pool / ('.%s.%d.tmp' % (BREAK, os.getpid()))
    tmp.write_text(json.dumps(o))
    os.replace(tmp, pool / BREAK)
    if old is not None:                                     # (after the new file: a reader never finds neither)
        old.unlink(missing_ok=True)
    _cache.pop('breaks:' + str(pool), None)
    return True


def break_close(pool, end):
    """A worker of the pool gave its first sign of life at `end`: the break that is open is over. Returns the
    seconds of the break, None when none was open."""
    pool = Path(pool)
    try:
        text = (pool / BREAK).read_text()
    except FileNotFoundError:
        return None
    except OSError:
        text = ''
    try:
        o = json.loads(text)
        o['start'] = float(o['start'])
    except (ValueError, KeyError, TypeError):
        # A file that cannot be read says nothing: not when the break began. (It is written whole, by a rename: this
        # needs a file that something else damaged.) No record can be written, and that is said.
        (pool / BREAK).unlink(missing_ok=True)
        _cache.pop('breaks:' + str(pool), None)
        note(pool, 'the open break of the pool cannot be read (%s is damaged): it is ended without a record, and the time of this '
                   'break is NOT given back to the tasks that waited through it' % BREAK)
        return None
    end = max(float(end), o['start'])
    if end > o['start']:                                # (also one that began and ended inside one whole second)
        (pool / 'holds').mkdir(exist_ok=True)
        dst = pool / 'holds' / ('break-%d-%d.json' % (int(o['start']), int(end)))
        tmp = pool / 'holds' / ('.%s.%d.tmp' % (dst.name, os.getpid()))
        tmp.write_text(json.dumps(dict(o, end=end)))
        os.replace(tmp, dst)
    (pool / BREAK).unlink(missing_ok=True)
    _cache.pop('breaks:' + str(pool), None)
    return end - o['start']


GIVEN = 'given.jsonl'          # RUN/given.jsonl: the time sessions of a run with one model tool ran before their account refused them


def given(run, kind, since, now):
    """Rule R (a run with one model tool). The spans in which a session of this run ran before its account refused
    it, as [(start, end)], for the clock that asks: the refused task's own clock (the span was written for the task
    whose deadline was set at `since`) and the clock of the scene the run is (kind None). No other task's clock
    stands still for them. [] at once for a run of both: no file is looked for. Else read at most every 5 s."""
    if one_tool(run) not in KINDS:
        return []
    c = _cache.get('given:' + str(run))
    if not c or now - c[0] >= 5 or now < c[0]:
        out = []
        try:
            for line in (Path(run) / GIVEN).read_text().split('\n'):
                try:
                    o = json.loads(line)
                    out.append((o['kind'], float(o['born']), float(o['start']), float(o['end'])))
                except (ValueError, KeyError, TypeError):
                    pass
        except OSError:
            pass
        c = _cache['given:' + str(run)] = (now, out)
    return [(s, min(e, now)) for k, b, s, e in c[1] if s < now and (kind is None or (k == kind and abs(b - float(since)) < 1e-3))]


def give(pool, run, task, start, end):
    """Rule R, written: the session of `task` ran from `start` to `end` and its account refused it. In a run with
    one model tool that time is given back to the task's clock: the span goes into RUN/given.jsonl, shift() counts
    it from then on (once: a part that lies in a hold or in a wait of the run is in the clock already), and the
    node, the scheduler's lost rule and the scene's clock in its film all see it there. Returns the seconds this
    span adds to the task's clock; 0 for a run of both, where nothing is written."""
    if one_tool(run) not in KINDS or not end > start:
        return 0.0
    before = shift(pool, task.get('kind'), born(task), run=run)
    try:
        with open(Path(run) / GIVEN, 'a') as f:
            f.write(json.dumps(dict(task=task.get('name'), kind=task.get('kind'), born=born(task), start=start, end=end)) + '\n')
    except OSError:
        return 0.0
    _cache.pop('given:' + str(run), None)
    return max(0.0, shift(pool, task.get('kind'), born(task), run=run) - before)


def shift(pool, kind, since, run=None):
    """Seconds after the moment `since` in which a clock stood still: what to add to a deadline that was set then.
    That is the time of the holds of this kind on the account (kind None: of every kind, for a clock that runs over
    sessions of all kinds, like a scene's in its film) and, with `run`, the time this run stopped to wait for a
    person (gate.py). Time that is both, or a hold of two kinds at once, counts once."""
    now = time.time()
    spans = [(s, now if e is None else e) for k, s, e in _load(pool) if kind is None or k == kind]
    spans += breaks(pool, now)                                  # rule B
    if run is not None:
        spans += [(s, now if e is None else e) for s, e in _waits(run)]
        spans += waited(run, kind, since, now)                  # rule W
        spans += given(run, kind, since, now)                   # rule R
    tot, upto = 0.0, float(since)
    for s, e in sorted(spans):
        s = max(s, upto)
        if e > s:
            tot, upto = tot + e - s, e
    return tot


def born(task):
    """When a task's deadline was set."""
    if task.get('born'):
        return float(task['born'])
    return float(task.get('hard', 0)) - float(task.get('minutes') or 0) * 60 - float(task.get('grace') or 0) - float(task.get('shifted') or 0)


def claim_clock(pool, task, run, now):
    """The task with the deadlines the node that takes it now will hold it to. The node asks this when it claims
    (agent.claim) and the supply when it chooses a node (supply.demand): both go by the same clock."""
    if task.get('hard') and task.get('deadline'):
        # a hold on its account is over, or its run stopped to wait and was released (a task of any kind sat
        # in the queue meanwhile): its time counts on from here
        sh = shift(pool, task.get('kind'), born(task), run=run)
        if sh > float(task.get('shifted') or 0) + 1:
            dt = sh - float(task.get('shifted') or 0)
            task = dict(task, deadline=task['deadline'] + dt, hard=task['hard'] + dt, shifted=sh, restamp=True)
            if run is not None and local_run(run):          # rule W: the part of `shifted` that the queue gave
                task['waited_s'] = round(sh - _unwaited(pool, task.get('kind'), born(task), run), 1)
    if task.get('clock') == 'start' and task.get('minutes'):      # its minutes count from the moment it starts
        task = dict(task, deadline=now + task['minutes'] * 60, hard=now + task['minutes'] * 60 + task.get('grace', 30), restamp=True)
    return task


# Rule W (the backend `local`). On one machine a task waits in the queue for a GPU or for a session slot, and that
# wait is no work: its seconds do not count against the task, and no clock that covers the task runs out by them.
# The waits are spans behind shift(), like the holds: a wait that is over is a line of RUN/queued.jsonl, written by
# the node when it claims the task (claimed()); a wait that still runs is in no file, because the queue is its
# record: every task file in RUN/q/todo waits since its `back` (the moment it went back to the queue), else since
# it was born. So a task that sits in the queue while no worker lives is waiting all the same. Only a run whose
# stamp says `local` has such spans (siteconf.made): for every other run waited() is [] and nothing here is read.
_W_OFF = [False]                                                # shift() without rule W, for the part of it that is W's


# The backend's half of the binding (the keeper of a stamp tells what the file says now; what binds a process is
# here). STARTED: for each run folder, what local_run() answered at this process's FIRST question. That answer
# holds to the end of the process, so no wait and no clock of a living scheduler or worker changes when the stamp
# of its run goes or is written over. Where something of a run would START on the machine the stamp is asked
# again and must still say `local` (says()): the worker of one machine (node/agent.py local_refused) and the farm
# worker it started (node/pworker.py, the word --local); the scheduler's place is the door of lib. A test that
# plays "a new process begins" empties the holder: hold.STARTED.clear().
STARTED = {}


def _local(stamp):
    return stamp.get('backend', siteconf.BACKENDS[0]) != siteconf.BACKENDS[0]


def begin(run, stamp):
    """This process starts `run` with `stamp`, the answer of the keeper that the caller already holds ({} or the two
    fields): local_run() answers from it from now on and asks nobody. It is for the one place that looks at the
    stamp at a start before any rule here asks (lib, on a tree whose lib.init judges the stamp): one look at the
    start, not two. An answer that is held stays. Returns what local_run() says."""
    return STARTED.setdefault(os.path.normpath(str(run)), _local(stamp))


def local_run(run):
    """Whether the run was made by the backend `local`, as this process found it at its FIRST question (STARTED):
    the keeper is asked once for a run folder, every rule here may ask as often as it likes, and a stamp that goes
    or changes afterwards changes no answer. A stamp.json that is no stamp is no answer: the keeper's ValueError,
    and nothing is held. A process bound to no run (`run` is None: a test of another package that makes a session
    by lib alone) has no local run: False, nobody is asked and nothing is held."""
    if run is None:
        return False
    name = os.path.normpath(str(run))               # (the names of one folder by their text; no call to the file system)
    got = STARTED.get(name)
    if got is None:
        got = STARTED.setdefault(name, _local(siteconf.made(run)))
    return got


def says(run):
    """For the one that is about to START something of a run on one local machine: None when the stamp of the run
    says `local` at this moment (the keeper is asked: it holds a kept answer to its file), and that answer is
    held as the process's first if none is; else what RUN/stamp.json does instead, in words for the refusal.
    The keeper answers {} both for no file and for a stamp that says `slurm` and `both`: which of the two it is,
    siteconf.there() says (the one place that names the file to the file system; nothing here looks by itself)."""
    try:
        got = siteconf.made(run)
    except ValueError as exc:
        return 'is no stamp (%s)' % str(exc)[:300]
    if _local(got):
        begin(run, got)                             # what it starts, it starts as `local`: held from this look on
        return None
    if got or siteconf.there(run):
        return 'says the backend "%s"' % got.get('backend', siteconf.BACKENDS[0])
    return 'is not there'


def _queue(run):
    """[(born, start, end or None)] of the waits of a run's tasks in its queue, read at most every 2 s."""
    now = time.time()
    c = _cache.get('queued:' + str(run))
    if c and now - c[0] < 2:
        return c[1]
    run, out = Path(run), []
    try:
        for line in (run / 'queued.jsonl').read_text().splitlines():
            try:
                o = json.loads(line)
                out.append((float(o['born']), float(o['start']), float(o['end'])))
            except (ValueError, KeyError, TypeError):
                pass
    except OSError:
        pass
    try:
        names = os.listdir(run / 'q' / 'todo')
    except OSError:
        names = []
    for n in names:
        if n.endswith('.json') and not n.startswith('.'):
            try:
                t = json.loads((run / 'q' / 'todo' / n).read_text())
                out.append((born(t), float(t.get('back') or born(t)), None))
            except (OSError, ValueError, TypeError, AttributeError):
                pass
    _cache['queued:' + str(run)] = (now, out)
    return out


def waited(run, kind, since, now):
    """Rule W: [(start, end)] in which tasks of this run waited in its queue, end <= now. With a kind: the waits of
    the task whose deadline was set at `since` (a task's own clock). kind None: the waits of every task of the run
    (a clock over the whole run, like a scene's in its film: it stands still while a task of the run waits for a
    slot). [] for a run that was not made by the backend `local`."""
    if _W_OFF[0] or not local_run(run):
        return []
    return [(s, now if e is None else min(e, now)) for b, s, e in _queue(run) if kind is None or abs(b - float(since)) < 0.001]


def still(run, since):
    """Rule W for a clock of the scheduler that was set at `since` and covers more than one task (a wait for
    several answers, a stage): the seconds it stood still. That is shift() over the whole run: a break, a hold of
    any kind, a wait for a person, and every moment in which a task of the run waited in the queue. 0.0 for a run
    that was not made by the backend `local`: its clocks are as they were."""
    return shift(Path(run).parent, None, since, run=run) if local_run(run) else 0.0


def _unwaited(pool, kind, since, run):
    """shift() as it would be without rule W."""
    _W_OFF[0] = True
    try:
        return shift(pool, kind, since, run=run)
    finally:
        _W_OFF[0] = False


def claimed(run, task, now):
    """The node has claimed this task of a `local` run: its wait in the queue is over and is written down."""
    if not local_run(run):
        return
    rec = dict(task=task.get('name'), kind=task.get('kind'), born=born(task), start=float(task.get('back') or born(task)), end=now)
    with open(Path(run) / 'queued.jsonl', 'a') as f:
        f.write(json.dumps(rec) + '\n')
    _cache.pop('queued:' + str(run), None)


# Rule W for a task whose worker went (a stop, a kill, a restart of the machine). Such a task starts over: the node
# gives it a new work folder made from its inputs and a session a new conversation (agent.launch), and nothing of
# the attempt that ended with the worker is used. So the time since that worker claimed it was no work the task
# keeps, and it comes back with its whole clock, RETURNS times at most. After that, and with RETURNS 0, only the
# time since the worker's last sign of life is given back (no worker held the task then), and the rule of every
# backend holds for what is left of its time. Either way the span is one more line of RUN/queued.jsonl, with `why`;
# a return with the whole clock also has `again` (1, 2: the how-manieth of the task), every other one `spent`: the
# seconds the task had worked for its worker, which stay counted against its clock (the line is written also when
# no time was without a worker: its span is empty then). shift() counts the span once, also together with a break
# that covers it (rule B).
RETURNS = 2                                                     # 0: a task never comes back with its whole clock


def _taken(run, task):
    """(when the worker that holds this task claimed it, or None; how many times the task has come back with its
    whole clock), from the lines of RUN/queued.jsonl that are this task's."""
    b, took, n = born(task), None, 0
    came = set()                                                # the claims (their time: `start`) that a line with `again` is of
    try:
        lines = (Path(run) / 'queued.jsonl').read_text().splitlines()
    except OSError:
        lines = []
    for line in lines:
        try:
            o = json.loads(line)
            if o.get('task') != task.get('name') or abs(float(o['born']) - b) >= 0.001:
                continue
            if o.get('again'):
                n += 1
                came.add(o.get('start'))
            elif not o.get('why'):
                took = float(o['end'])
        except (ValueError, KeyError, TypeError):
            pass
    # One going of a worker is one return, however many lines say it. A worker that is killed as it stops, after its
    # line was written and before the task was back in the queue, leaves the claim to the next worker, and that one
    # writes a second line for the same claim (the same `start`, the same `again`). So a claim counts once, and the
    # lines of the claim that is held now are no earlier return: they are this one, said before.
    n = len(came - {took})
    return took, n


def gone(run, task, sign, now, say=None):
    """The worker that held this task of a `local` run went, and the task goes back to the queue: the time that is
    given back to its clock is written down (see RETURNS above). sign: the worker's last sign of life; None when the
    worker itself sends the task back as it stops. say: the caller's log, for one line on what was given back.
    Returns the task. One that comes back with its whole clock carries `returned` (how many times it has) and
    `returned_s` (the seconds those returns gave back)."""
    if not local_run(run):
        return task
    took, n = _taken(run, task)
    whole = n < RETURNS and took is not None and took < now
    start = took if whole else now if sign is None else min(float(sign), now)
    if took is None and start >= now:
        return task                                             # nothing is known of its claim and no time was without a worker
    rec = dict(task=task.get('name'), kind=task.get('kind'), born=born(task), start=float(start), end=now, why='worker gone')
    if whole:
        rec['again'] = n + 1
    elif took is not None:
        rec['spent'] = round(max(0.0, start - took), 1)
    try:
        with open(Path(run) / 'queued.jsonl', 'a') as f:
            f.write(json.dumps(rec) + '\n')
    except OSError:                                             # nothing was written, so nothing is given back: the task goes back as it is
        return task
    _cache.pop('queued:' + str(run), None)
    if whole:
        task = dict(task, returned=n + 1, returned_s=round(float(task.get('returned_s') or 0) + now - took, 1))
    if say:
        if whole:
            say('returned', rec['task'], 'with its whole clock, %d of at most %d times: %.0f s given back' % (n + 1, RETURNS, now - took))
        else:
            say('returned', rec['task'], 'with the time it had left (a task comes back with its whole clock %d times at most): %.0f s without a worker given back%s'
                % (RETURNS, now - start, ', the %.0f s it had worked are not' % rec['spent'] if 'spent' in rec else ''))
    return task


# A task that gone() sent back is not always started again: the worker puts it into the queue only when enough of
# its time is left for a start, and else records it lost (node/agent.py requeue(), the rule of every backend). A
# session whose whole clock is the least a start asks for is such a task. The worker says so here, after the fact, in
# a file of its own: one line of RUN/returned_lost.jsonl with the claim the going was of. Nothing of it is written
# into RUN/queued.jsonl, which the clocks and the count of a task's returns read: they are as they were. returns()
# reads both files, so that a task that was not started again is not counted among those that were.
LOST = 'returned_lost.jsonl'


def lost(run, task, now, why=None):
    """The task of a `local` run that gone() has just sent back was NOT put into the queue again (the caller's
    requeue() recorded it lost). Written down: the task and the claim of the worker that went, by which returns()
    tells that going. A run that was not made by the backend `local`: nothing."""
    if not local_run(run):
        return
    b, claim = born(task), None
    try:
        for line in (Path(run) / 'queued.jsonl').read_text().splitlines():
            try:
                o = json.loads(line)
                if o.get('task') == task.get('name') and abs(float(o['born']) - b) < 0.001 and not o.get('why'):
                    claim = float(o['end'])                     # (a line without `why` is a claim: its `end` is when the worker took the task)
            except (ValueError, KeyError, TypeError, AttributeError):
                pass
        with open(Path(run) / LOST, 'a') as f:
            f.write(json.dumps(dict(task=task.get('name'), kind=task.get('kind'), born=b, claim=claim, end=now, why=why)) + '\n')
    except OSError:                                             # nothing can be read or written: the count stays as the lines of the queue give it
        pass


def returns(run):
    """Of a `local` run: `tasks` that came back with their whole clock after their worker went (`names`), how many
    such `returns` and the `seconds` they gave back; `left`: how many times a task came back with only the time it
    had left, and `past`: those tasks, each with `times`, `given_s` (the time without a worker, given back) and
    `spent_s` (what it had worked, not given back); `most`: RETURNS. And, only when there is one, `lost`: the goings
    after which the task was NOT started again (lost()), each with its `task`, the `clock` it was sent back with
    (`whole`, or `left`) and the `seconds` its line gave back, which no clock used. A going in `lost` whose clock
    was whole is not among `tasks`, `names`, `returns` and `seconds`: that task did not start again."""
    names, n, secs, past = set(), 0, 0.0, {}
    whole = {}                                                  # (task, the claim it came back from: `start`) -> the seconds given back
    took, went = {}, {}                                         # task -> when its worker claimed it; (task, that claim) -> its longer line
    try:
        lines = (Path(run) / 'queued.jsonl').read_text().splitlines()
    except OSError:
        lines = []
    for line in lines:
        try:
            o = json.loads(line)
            if o.get('again'):
                span = float(o['end']) - float(o['start'])
                names.add(str(o.get('task')))
                n, secs = n + 1, secs + span
                whole[str(o.get('task')), o['start']] = max(span, whole.get((str(o.get('task')), o['start']), 0.0))
            elif o.get('why'):
                span = float(o['end']) - float(o['start'])
                p = past.setdefault(str(o.get('task')), dict(task=str(o.get('task')), times=0, given_s=0.0, spent_s=0.0))
                p.update(times=p['times'] + 1, given_s=p['given_s'] + span, spent_s=p['spent_s'] + float(o.get('spent') or 0))
                key = str(o.get('task')), took.get(str(o.get('task')))
                went[key] = max(went.get(key, (span, -float(o.get('spent') or 0))), (span, -float(o.get('spent') or 0)))
            else:
                took[str(o.get('task'))] = float(o['end'])
        except (ValueError, KeyError, TypeError):
            pass
    # A going after which the task was not put into the queue again is no return (lost()): it is named apart.
    marks = {}
    try:
        for line in (Path(run) / LOST).read_text().splitlines():
            try:
                o = json.loads(line)
                marks[str(o.get('task')), o.get('claim')] = o
            except (ValueError, AttributeError):
                pass
    except OSError:
        pass
    gone_lost = []
    for key in sorted(marks, key=lambda k: (k[0], k[1] or 0.0)):
        if key in whole:
            gone_lost.append(dict(task=key[0], clock='whole', seconds=round(whole.pop(key), 1)))
        else:                                                   # (it had only what was left: counted in `left` and `past`, where it stays)
            gone_lost.append(dict(task=key[0], clock='left', seconds=round(went[key][0] if key in went else 0.0, 1)))
    if gone_lost:
        names = {k[0] for k in whole}
    # One going of a worker is one return (see _taken): two lines with `again` for one claim have one `start`, and
    # the later one covers the earlier. Such a going counts once, with the seconds of its longer line.
    n, secs = len(whole), sum(whole.values())
    # The same for a task that is past its returns: the lines with `spent` that follow one claim are one going. It
    # counts once, with the numbers of its longer line: the later line covers the earlier, and the task's clock
    # takes the time the two cover once (shift()).
    for p in past.values():
        mine = [v for k, v in went.items() if k[0] == p['task']]
        p.update(times=len(mine), given_s=sum((v[0] for v in mine), 0.0), spent_s=sum((-v[1] for v in mine), 0.0))
    past = [dict(p, given_s=round(p['given_s'], 1), spent_s=round(p['spent_s'], 1)) for k, p in sorted(past.items())]
    got = dict(tasks=len(names), names=sorted(names), returns=n, seconds=round(secs, 1), left=sum(p['times'] for p in past), past=past, most=RETURNS)
    if gone_lost:
        got['lost'] = gone_lost
    return got


def note(pool, text):
    try:
        with open(Path(pool) / 'alarm.log', 'a') as f:
            f.write('%s %s\n' % (time.strftime('%F %T'), text))
    except OSError:
        pass


HOW = {None: 'the account refuses work (%s). Sessions of this kind wait, their clocks stand still, nothing is written off; '
             'a probe asks again every few minutes',
       'streak': 'sessions end without a step of work (%s). Sessions of this kind wait, their clocks stand still, nothing is '
                 'written off; a probe asks the account now',
       'login': '%s. Sessions that the login still covers go on; the others wait and their clocks stand still, until the login is renewed',
       'hand': 'held by hand (%s). Sessions of this kind wait, their clocks stand still, nothing is written off; no probe '
               'and no renewed login lifts it, only a person does (hold.py POOL close KIND)'}
BY_HAND = 'by-hand'            # the `by` of a hold that a person opened
NOLOGIN = 'nologin'            # the `auto` of a hold opened for a run with one model tool whose tool has no login of a subscription
HOW[NOLOGIN] = ('%s. No session of this kind is started without that login, and nothing is paid by the token in its place. They '
                'wait, their clocks stand still, nothing is written off; a probe lifts the hold when the login is there')


def by_hand(h):
    """Is this hold a person's (opened or taken over by hand)? Such a hold is lifted by a person only."""
    return bool(h) and h.get('by') == BY_HAND


def open_hold(pool, kind, why, by, auto=None, need=None):
    """True when this call opened the hold (somebody else may have been first). auto: how it was found (see above).
    need: a login hold keeps the minutes of login the session that opened it asked for (login_enough)."""
    pool = Path(pool)
    try:
        fd = os.open(pool / ('hold.' + kind), os.O_CREAT | os.O_EXCL | os.O_WRONLY)
    except OSError:
        return False
    rec = dict(start=time.time(), why=str(why)[:300], by=str(by))
    if auto:
        rec['auto'] = auto
    if need:
        rec['need'] = round(float(need), 1)
    os.write(fd, json.dumps(rec).encode())
    os.close(fd)
    _cache.pop(str(pool), None)
    note(pool, '%s HOLD %s: %s' % (by, kind, HOW.get('hand' if by == BY_HAND else auto, HOW[None]) % str(why)[:200]))
    records.pool_event(pool, 'hold', what='open', kind=kind, why=str(why)[:200], by=str(by), auto=auto)
    return True


def has_login(kind):
    """Is a login of a subscription for this tool on the machine (needs.login: the login file alone is read)? Asked
    before a session of a run with one model tool starts, at most every 20 s. Never asked for a run of both."""
    import needs
    now = time.time()
    c = _cache.get('login:' + kind)
    if not c or now - c[0] > 20 or now < c[0]:
        c = _cache['login:' + kind] = (now, bool(needs.login(kind, need=0)['logged_in']))
    return c[1]


def login_error(kind):
    """What a node raises when a session of a run with one model tool could not be given its login: NoLogin when the
    machine has no login of a subscription for the tool, else an error of the session's home (as any failed start)."""
    import needs
    if not needs.login(kind, need=0)['logged_in']:
        return NoLogin(kind)
    return RuntimeError('the login of %s could not be copied into the home of the session' % needs.NAME[kind])


def no_login(pool, kind, by):
    """A run with one model tool, and the machine has no login of a subscription for that tool: the login file the
    site names is not there, cannot be read, or holds an API key and no such login. The pool's hold of that kind
    is opened. No session of the kind starts, the tasks keep their work and their time, and a probe lifts the hold
    when the login is there (probe(): it reads the file and asks no model). The text says which tool, what is
    wrong and what to do; it names no path and nothing of the file. Returns it when this call opened the hold,
    else None. Never called for a run of both."""
    import needs
    l = needs.login(kind, need=0)
    why = 'no login of a subscription for %s: the login file (`%s` of the site file) %s. Log in with `%s`, then: hold.py POOL probe %s' % (
        l['name'], l['key'], 'holds an API key, not such a login' if l['kind'] == 'api key' else 'holds no such login' if l['found']
        else 'is not there or cannot be read', needs.LOG_IN[kind], kind)
    _cache.pop('login:' + kind, None)
    return why if open_hold(pool, kind, why, by, auto=NOLOGIN) else None


def hold_by_hand(pool, kind, why):
    """A person holds this kind of session. Opens the hold; or, when one that was found automatically is open, makes
    it the person's, so that it no longer ends by itself (it keeps its start: the clocks have stood still since then;
    it is a whole hold from now on, also when it was a login hold that let short sessions through).
    -> 'opened', 'taken over', 'held by hand already', or None when the hold could not be written."""
    pool = Path(pool)
    if open_hold(pool, kind, why, BY_HAND):
        return 'opened'
    path = pool / ('hold.' + kind)
    try:
        o = json.loads(path.read_text())
    except (OSError, ValueError):
        return None
    if by_hand(o):
        return 'held by hand already'
    rec = dict({k: v for k, v in o.items() if k != 'auto'}, by=BY_HAND, why=str(why)[:300], taken=time.time(),
               was=dict(by=o.get('by'), auto=o.get('auto'), why=o.get('why')))
    try:
        tmp = path.with_name('.hold.%s.%d.tmp' % (kind, os.getpid()))
        tmp.write_text(json.dumps(rec))
        os.replace(tmp, path)
    except OSError:
        return None
    _cache.pop(str(pool), None)
    note(pool, '%s HOLD %s: %s (it was open since %s: %s)' % (BY_HAND, kind, HOW['hand'] % str(why)[:200],
                                                              time.strftime('%H:%M', time.localtime(float(o.get('start') or 0))), str(o.get('why'))[:120]))
    records.pool_event(pool, 'hold', what='taken over by hand', kind=kind, why=str(why)[:200], by=BY_HAND, was=o.get('auto') or 'refused')
    return 'taken over'


def close_hold(pool, kind, by):
    pool = Path(pool)
    try:
        o = json.loads((pool / ('hold.' + kind)).read_text())
        start = float(o['start'])
    except (OSError, ValueError, KeyError, TypeError):
        return False
    end = time.time()
    try:
        (pool / 'holds').mkdir(exist_ok=True)
        dst = pool / 'holds' / ('%s-%d-%d.json' % (kind, start, end))
        os.rename(pool / ('hold.' + kind), dst)
    except OSError:
        return False
    _cache.pop(str(pool), None)
    try:                                            # who ended it, for the record and for repeated()
        tmp = dst.with_name('.' + dst.name)
        tmp.write_text(json.dumps(dict(o, end=end, closed_by=str(by))))
        os.replace(tmp, dst)
    except OSError:
        pass
    note(pool, '%s HOLD %s is over after %.0f min: sessions start again' % (by, kind, (end - start) / 60))
    records.pool_event(pool, 'hold', what='close', kind=kind, by=str(by), minutes=(end - start) / 60)
    return True


def kind_of(h):
    """Which hold this is, for a status line: who lifts it."""
    if by_hand(h):
        return 'by hand: it stays until it is lifted by hand'
    auto = (h or {}).get('auto')
    if auto == NOLOGIN:
        return 'automatic, no login of a subscription: lifted by a probe when the login is there'
    return 'automatic, %s: %s' % (auto or 'refused', 'lifted when the login is renewed' if auto == 'login' else 'lifted by a probe when the account answers')


def refusing(pool):
    """The kinds held because their account does not work (a hold for a login that ends soon is not one of them)."""
    return {k for k in held(pool) if (active(pool, k) or {}).get('auto') != 'login'}


# ---------------------------------------------------------------- sessions that end without having worked
# The defaults were measured on the archived sessions of two pools (tests/more/_calibrate.py; SCENE.md has the numbers).
STREAK = int(os.environ.get('PILOT_HOLD_STREAK', '6'))             # different tasks in a row ...
STREAK_MIN = float(os.environ.get('PILOT_HOLD_STREAK_MIN', '10'))  # ... within this many minutes
REPEAT_MIN = 30.0


def worked(kind, events, head=65536):
    """True when the event stream of a session shows that its model did something: a finished item or turn of a
    Codex session, a message of the model in a Claude session. It looks at what happened, not at any wording."""
    try:
        with open(events, 'rb') as f:
            text = f.read(head)
            if f.read(1):
                return True                         # more than a refusal ever writes
    except OSError:
        return False
    if kind == 'codex':
        return b'"item.completed"' in text or b'"turn.completed"' in text
    for line in text.split(b'\n'):
        if (b'"type":"assistant"' in line or b'"type": "assistant"' in line) and b'<synthetic>' not in line:
            return True
    return False


def _tail(path, size=6000):
    try:
        with open(path, 'rb') as f:
            f.seek(0, 2)
            n = f.tell()
            f.seek(max(0, n - size))
            lines = f.read().decode('utf-8', 'replace').split('\n')
    except OSError:
        return []
    return [x for x in (lines[1:] if n > size else lines) if x.strip()]


def streak(lines, now, need=None, minutes=None):
    """The tasks of the last unbroken run of sessions that ended without work (newest first), from the lines of the
    pool's log of endings: 'time who Q|W task'. The run is broken by a session that worked and by a gap of `minutes`."""
    need, minutes = need or STREAK, minutes or STREAK_MIN
    names = []
    for line in reversed(lines):
        x = line.split(None, 3)
        if len(x) < 4 or x[2] != 'Q':
            break
        try:
            if now - float(x[0]) > minutes * 60:
                break
        except ValueError:
            break
        if x[3] not in names:
            names.append(x[3])
    return names


def ended(pool, kind, ok, who, name, now=None):
    """Every node tells here how each session of a kind ended: ok (the model did something) or not. Returns a
    sentence when the last STREAK different tasks, over the whole pool, all ended without work: the caller opens a
    hold. The log POOL/holds/ends.KIND.log grows only by the endings without work and the ending that breaks a run."""
    pool = Path(pool)
    p = pool / 'holds' / ('ends.%s.log' % kind)
    now = now or time.time()
    lines = _tail(p)
    if ok and not (lines and lines[-1].split(None, 3)[2:3] == ['Q']):
        return None
    try:
        (pool / 'holds').mkdir(exist_ok=True)
        fd = os.open(p, os.O_WRONLY | os.O_APPEND | os.O_CREAT, 0o644)
        os.write(fd, ('%.1f %s %s %s\n' % (now, who, 'W' if ok else 'Q', name)).encode())
        os.close(fd)
    except OSError:
        return None
    if ok:
        return None
    names = streak(lines + ['%.1f %s Q %s' % (now, who, name)], now)
    if len(names) < STREAK:
        return None
    return '%d %s sessions in a row ended without a step of work within %.0f min (the last: %s)' % (len(names), kind, STREAK_MIN, name)


def repeated(pool, kind):
    """True when the open hold of this kind is a streak hold that follows, within REPEAT_MIN minutes, a streak hold
    that a probe had closed: the account answers, and sessions still end without work."""
    pool = Path(pool)
    h = active(pool, kind, fresh=True) or {}
    if h.get('auto') != 'streak':
        return False
    try:
        names = os.listdir(pool / 'holds')
    except OSError:
        return False
    for n in names:
        m = re.match(r'%s-(\d+)-(\d+)\.json$' % kind, n)
        if m and 0 <= float(h.get('start') or 0) - float(m.group(2)) < REPEAT_MIN * 60:
            try:
                o = json.loads((pool / 'holds' / n).read_text())
            except (OSError, ValueError):
                continue
            if o.get('auto') == 'streak' and o.get('closed_by') == 'probe':
                return True
    return False


# ---------------------------------------------------------------- the Claude login
CLAUDE_LOGIN = Path(os.environ.get('PILOT_CLAUDE_LOGIN') or SITE.claude_login)
CLAUDE_MAX = 45.0          # minutes of login a session of ordinary length asks for: the warning below names the time from which those wait
CLAUDE_FULL = CLAUDE_MAX + 5       # a login hold is lifted when the login lasts this long again, and as long as the session it was opened for needs
CLAUDE_WARN = float(os.environ.get('PILOT_CLAUDE_WARN_MIN', '75'))     # the warning comes this long before the login ends
_login = [0.0, None]


def claude_expiry():
    """When the access token of the Claude login ends (epoch seconds), or None when it cannot be read. Read at most
    every 20 s; nothing secret is kept."""
    now = time.time()
    if 'claude' not in site_tools():                    # a site with the Codex CLI alone: there is no Claude login, and none is looked for
        return None
    if now - _login[0] > 20:
        try:
            _login[1] = float(json.loads(CLAUDE_LOGIN.read_text())['claudeAiOauth']['expiresAt']) / 1000
        except (OSError, ValueError, KeyError, TypeError):
            _login[1] = None
        _login[0] = now
    return _login[1]


def claude_left(now=None):
    """Minutes until the Claude login ends, or None."""
    e = claude_expiry()
    return None if e is None else (e - (now or time.time())) / 60


def claude_need(task, now=None):
    """Minutes of login a Claude session must have when it starts or starts again: the time it has left (to its hard
    end, the grace included) and two more, 5 at least. No upper bound: the copy of the login a session gets cannot
    be renewed, so a session of three hours that starts on a login of one hour is cut off after that hour. A session
    that asks for more than a new login lasts (about eight hours) waits for ever, and the hold says what it asks."""
    left = max(45.0, float(task.get('hard') or 0) - (now or time.time()))
    return max(5.0, left / 60 + 2)


def login_enough(h, left):
    """Is the login long enough again for a login hold to end? It lasts CLAUDE_FULL minutes, and what the session
    that opened the hold asked for (`need` of the hold): else the hold would close and open again at once."""
    try:
        need = float((h or {}).get('need') or 0)
    except (TypeError, ValueError):
        need = 0.0
    return left is not None and left >= max(CLAUDE_FULL, need)


def lets(pool, task, now=None):
    """True when a task may start although a hold of its kind is open: only a Claude session during a login hold,
    when the login still lasts long enough for it."""
    h = active(pool, task.get('kind'))
    if not h:
        return True
    if task.get('kind') != 'claude' or h.get('auto') != 'login':
        return False
    left = claude_left(now)
    return left is not None and left >= claude_need(task, now)


def login_watch(pool, by, live=True):
    """Called every few seconds by every node and by the supply. Lifts a login hold when the login has been renewed,
    and writes one warning per expiry time, CLAUDE_WARN minutes before it (the first caller writes it: the marker
    file is created exclusively)."""
    pool = Path(pool)
    left, e = claude_left(), claude_expiry()
    if left is None:
        return None
    h = active(pool, 'claude')
    if h and h.get('auto') == 'login' and not by_hand(h) and login_enough(h, left):
        close_hold(pool, 'claude', by)
        return 'renewed'
    if live and 0 < left < CLAUDE_WARN:
        try:
            (pool / 'holds').mkdir(exist_ok=True)
            os.close(os.open(pool / 'holds' / ('warn-claude-%d' % (e // 60)), os.O_CREAT | os.O_EXCL | os.O_WRONLY))
        except OSError:
            return None
        note(pool, '%s claude login: it ends at %s, in %.0f min. A Claude session starts only while the login covers all the time it has '
                   'left: longer ones wait already, and from %s on those of %.0f minutes too (their clocks stand still) until the login of '
                   'the Claude account is renewed' % (
                       by, time.strftime('%H:%M', time.localtime(e)), left, time.strftime('%H:%M', time.localtime(e - CLAUDE_MAX * 60)), CLAUDE_MAX))
        return 'warned'
    return None


# ---------------------------------------------------------------- the probe
HERE = Path(__file__).resolve().parent.parent           # the install root
B = siteconf.HOME


def _class(v):
    return ('null' if v is None else 'empty' if v in ('', {}, []) else 'object' if isinstance(v, dict) else 'list' if isinstance(v, list)
            else 'bool' if isinstance(v, bool) else 'number' if isinstance(v, (int, float)) else 'string')


def _name(s):
    """A name as a record of a probe may hold it: at most 32 letters, digits, `_`, `.`, `-` and spaces, beginning with a
    letter. Anything else (a path, an id, a thing shaped like a token) is not written down, only its length."""
    s = str(s)
    return s if re.fullmatch(r'[A-Za-z][A-Za-z0-9_. -]{0,31}', s) else 'other (%d characters)' % len(s)


def which_copy(home, kind):
    """Which copy of a login a home holds, told by the names of its fields and by nothing else: 'tokens' when the
    file has the kept fields alone (needs.codex_copy, needs.claude_copy: no stored API key, no other entry),
    'whole' when it has anything more, 'none' when there is no login in it (`{}`, no file, not JSON)."""
    try:
        o = json.loads((Path(home) / LOGINS[KINDS.index(kind)]).read_text())
        inner = o.get('tokens' if kind == 'codex' else 'claudeAiOauth')
        if not isinstance(inner, dict) or not inner:
            return 'none'
    except (OSError, ValueError, AttributeError):
        return 'none'
    import needs
    if kind == 'codex':
        narrow = set(o) <= {'OPENAI_API_KEY', 'tokens', 'last_refresh'} and not o.get('OPENAI_API_KEY') and set(inner) <= set(needs.CODEX_KEPT) | {'refresh_token'}
    else:
        narrow = set(o) <= {'claudeAiOauth'} and set(inner) <= set(needs.CLAUDE_KEPT) | {'refreshToken'}
    return 'tokens' if narrow else 'whole'


def _found(o, key):
    """Every value that stands under this key anywhere in a JSON value."""
    if isinstance(o, dict):
        for k, v in o.items():
            if k == key:
                yield v
            yield from _found(v, key)
    elif isinstance(o, list):
        for v in o:
            yield from _found(v, key)


def login_seen(d, kind, events, copy=None, size=None):
    """What the session of a probe on a site with one model tool shows of the login it used: names (_name), classes
    and counts, never a value of the login and no path. For the record of the probe (PROBE/log/login_seen.json, and one line in
    POOL/holds/probes.log); read before the copy is blanked.
      copy             what the session was given, told by the names found in its home before it started (which_copy):
                       'tokens' (the tokens of the subscription alone), 'whole' or 'none'
      bytes            the size of that file before the session started
      fields           the fields of the copy after the session, each with the class of its value (null, empty,
                       string, number, object ...): a key the CLI wrote into it would stand here
      token_fields     the same for the fields of the login inside it
      events           how many lines of each type the session printed
      forced           Codex: config.toml of the home still begins with FORCED
      record           Codex: the session's own record in its home (sessions/**/*.jsonl): files, lines, how many
                       lines carry `rate_limits` (the windows of a plan), and the names of the keys inside them
      api_key_source   Claude: the words of `apiKeySource` in the session's events (`none`: no API key was in use)
    Whether this shows that a session stayed on the subscription is read from a real probe by a person."""
    d, seen = Path(d), dict(kind=kind, copy=copy, bytes=size, fields=None, token_fields=None, events={})
    try:
        o = json.loads((d / 'home' / LOGINS[KINDS.index(kind)]).read_text())
        inner = o.get('tokens' if kind == 'codex' else 'claudeAiOauth')
        seen.update(fields={_name(k): _class(v) for k, v in o.items()},
                    token_fields={_name(k): _class(v) for k, v in inner.items()} if isinstance(inner, dict) else None)
    except (OSError, ValueError, AttributeError):
        pass
    source = set()
    for line in events.split('\n'):
        try:
            o = json.loads(line)
        except ValueError:
            continue
        if isinstance(o, dict):
            seen['events'][_name(o.get('type'))] = seen['events'].get(_name(o.get('type')), 0) + 1
            source.update(_name(v) for v in _found(o, 'apiKeySource'))
    if kind == 'claude':
        seen['api_key_source'] = sorted(source)
    else:
        rec = dict(files=0, lines=0, rate_limit_lines=0, rate_limit_keys=set())
        try:
            seen['forced'] = (d / 'home' / 'config.toml').read_text().startswith(FORCED)
            for p in sorted((d / 'home').glob('sessions/**/*.jsonl')):
                rec['files'] += 1
                for line in open(p, errors='replace'):
                    rec['lines'] += 1
                    if '"rate_limits"' in line:
                        try:
                            got = [v for v in _found(json.loads(line), 'rate_limits') if isinstance(v, dict) and v]
                        except ValueError:
                            got = []
                        rec['rate_limit_lines'] += 1 if got else 0
                        rec['rate_limit_keys'].update(_name(k) for v in got for k in v)
        except OSError:
            pass
        seen['record'] = dict(rec, rate_limit_keys=sorted(rec['rate_limit_keys']))
    try:
        (d / 'log' / 'login_seen.json').write_text(json.dumps(seen, indent=1, sort_keys=True))
    except OSError:
        pass
    return seen


def probe(pool, kind, model=None):
    """Ask the account one word, inside the sandbox, with a login copy of its own. Returns 'ok', 'refused: ...' or
    'unclear: ...'. Closes the hold on 'ok', unless a person holds it (by_hand): then the answer is only said. A test
    pool (file fake_refuse present or absent) answers without a model."""
    pool = Path(pool)
    one, seen = site_tools() if len(site_tools()) == 1 else (), None      # a site with one model tool
    if one:
        import needs
    if one and kind not in one:
        # nothing of the other tool is started, copied or read: not asked, and nothing is written (the supply sends
        # no probe for it, and no session of this kind can have opened a hold)
        return 'not asked: this site has no %s sessions (`models.mode`: %s)' % (kind, one[0])
    h = active(pool, kind, fresh=True) or {}
    if kind == 'claude' and h.get('auto') == 'login':     # nothing to ask: the login's expiry time says it
        left = claude_left()
        res = 'ok' if login_enough(h, left) else 'refused: the login lasts %s more minutes' % ('?' if left is None else '%.0f' % left)
    elif h.get('auto') == NOLOGIN:                        # nothing to ask the account: the login file says it, and no model is asked
        import needs
        res = 'ok' if needs.login(kind, need=0)['logged_in'] else 'refused: no login of a subscription for %s on this machine' % needs.NAME[kind]
    elif (pool / 'fake').exists() or os.environ.get('PILOT_FAKE'):
        res = 'refused: stand-in' if (pool / 'fake_refuse').exists() else 'ok'
        if one and res == 'ok' and (pool / ('fake_refuse.' + kind)).exists():      # a site with one tool: the stand-in refusal of that tool (agent.launch)
            res = 'refused: stand-in'
    else:
        if one and not needs.login(kind, need=0)['logged_in']:      # a site with one tool asks no session without the login of a subscription:
            return 'unclear: no login of a subscription for %s on this machine' % needs.NAME[kind]      # nothing is made, copied or started
        d = pool / 'holds' / ('probe-%s-%d' % (kind, time.time()))
        for s in ('work', 'home', 'cache', 'log'):
            (d / s).mkdir(parents=True, exist_ok=True)
        box = [str(c2vtree.find('box.sh')), str(d / 'work'), str(d / 'home'), str(d / 'cache')]
        if one:                                         # the sandbox of the probe shows the one tool alone, as that of a session does
            box.insert(1, '--tools=' + kind)
        ask = 'Reply with the single word OK and nothing else.'
        try:
            if kind == 'codex':
                auth = json.loads(Path(SITE.codex_login).read_text())
                auth['tokens']['refresh_token'] = ''                 # a session can never renew or change the real login
                if one:                                              # ... and with one tool it gets the subscription's tokens alone
                    auth = needs.codex_copy(auth)
                fd = os.open(d / 'home' / 'auth.json', os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
                os.write(fd, json.dumps(auth).encode())
                os.close(fd)
                (d / 'home' / 'config.toml').write_text(
                    (FORCED if one else '') +
                    'model = "%s"\nmodel_reasoning_effort = "low"\napproval_policy = "never"\nsandbox_mode = "danger-full-access"\n\n'
                    '[projects."%s/work"]\ntrust_level = "trusted"\n' % (model or SITE.codex_model, B))
                cmd = box + ['codex', 'exec', '--dangerously-bypass-approvals-and-sandbox', '--skip-git-repo-check', '-C', B + '/work', '--json', '-']
            else:
                py = SITE.blender_py
                p = subprocess.run([py if os.path.exists(py) else sys.executable, str(c2vtree.find('mkchome.py')), str(d / 'home'), '--min-minutes', '5'] + (['--tokens-only'] if one else []),
                                   capture_output=True, text=True)
                if p.returncode:
                    return 'unclear: no login copy (%s)' % (p.stdout + p.stderr).strip()[-120:]
                cmd = box + ['claude', '-p', '--model', SITE.claude_model, '--no-session-persistence', '--dangerously-skip-permissions',
                             '--output-format', 'stream-json', '--verbose', '--tools', 'Read']
            given = (which_copy(d / 'home', kind), os.path.getsize(d / 'home' / LOGINS[KINDS.index(kind)])) if one else ()      # (for the record of this probe: what the session is given)
            env = dict(os.environ)
            env.pop('BOX_KIT', None)
            env.pop('BOX_RO', None)
            # the probe is one short call (four minutes at most, a tool that only reads): its cache write at the lower price
            askmod.cache_env(dict(kind=kind, tools='Read', minutes=4, grace=0, cache_5m=True), env)
            env.pop('C2V_NO_CONNECTORS', None)                  # the connector switch: a mark this process inherited is taken out, as the node agent takes it out (box.sh hands the name in by the mark only)
            if kind == 'claude' and siteconf.connectors({}, siteconf.stamp(), SITE.no_connectors)[0]:      # the probe is a request of the pool, no task of a run: it follows the site in force, by the one function that decides the switch (on where the site names a new mode or names `models.no_connectors` true; nothing on a site of slurm and both that names nothing, or that names the key false). Nothing is read for it: SITE is held since this program started
                env['C2V_NO_CONNECTORS'] = str(d / 'home')      # the mark names the session home this probe hands box.sh (the list `box` above): the request starts without the claude.ai connectors of the account, as a Claude task of a run made here does
            with open(d / 'log' / 'events.jsonl', 'w') as out, open(d / 'log' / 'stderr.txt', 'w') as err:
                p = subprocess.run(['timeout', '-k', '10', '240'] + cmd, input=ask, text=True, stdout=out, stderr=err, env=env)
            text = (d / 'log' / 'events.jsonl').read_text(errors='replace')[-30000:]
            errt = (d / 'log' / 'stderr.txt').read_text(errors='replace')[-5000:]
            if one:                                     # what this session shows of the login it used, before the copy is blanked
                seen = login_seen(d, kind, text, *given)
            bad = None
            for line in text.split('\n'):
                if ('"type":"error"' in line or 'turn.failed' in line or '"is_error":true' in line) and refused(line):
                    bad = refused(line)
            bad = bad or refused(errt)
            if bad:
                res = 'refused: ' + bad
            elif p.returncode == 0 and ('turn.completed' in text or '"is_error":false' in text):
                res = 'ok'
            else:
                res = 'unclear: rc %s %s' % (p.returncode, re.sub(r'\s+', ' ', (errt or text)[-160:]))
        finally:
            for name in ('auth.json', '.credentials.json'):          # the login copy is blanked after use
                q = d / 'home' / name
                try:
                    if q.exists():
                        q.write_text('{}')
                except OSError:
                    pass
    if res == 'ok' and by_hand(active(pool, kind, fresh=True)):       # (read again: it may have been taken over meanwhile)
        res = 'ok, and the hold stays: it was opened by hand and is lifted by hand only (hold.py POOL close %s)' % kind
    elif res == 'ok' and repeated(pool, kind):
        res = 'ok, but sessions keep ending without a step of work: the hold stays until it is closed by hand (hold.py POOL close %s)' % kind
        note(pool, 'probe: the %s account answers, and sessions of that kind still end without a step of work. Their hold is not lifted '
                   'by a probe any more: look at a session log, then `hold.py POOL close %s`' % (kind, kind))
    elif res == 'ok':
        close_hold(pool, kind, 'probe')
    try:
        (pool / 'holds').mkdir(exist_ok=True)
        with open(pool / 'holds' / 'probes.log', 'a') as f:
            f.write('%s %s %s\n' % (time.strftime('%F %T'), kind, res))
            if seen:
                f.write('%s %s login seen: %s\n' % (time.strftime('%F %T'), kind, json.dumps(seen, sort_keys=True)))
    except OSError:
        pass
    return res


def main():
    if len(sys.argv) < 3:
        sys.exit(__doc__)
    pool, what = Path(sys.argv[1]).resolve(), sys.argv[2]
    if what == 'status':
        now = time.time()
        for k, s, e in sorted(_load(pool, True), key=lambda x: x[1]):
            print('%-6s %s -> %s  %.0f min%s' % (k, time.strftime('%m-%d %H:%M:%S', time.localtime(s)),
                                               time.strftime('%H:%M:%S', time.localtime(e)) if e else 'OPEN', ((e or now) - s) / 60,
                                               '' if e else '  (%s) why: %s' % (kind_of(active(pool, k)), (active(pool, k) or {}).get('why'))))
        if not _load(pool):
            print('no holds')
        if 'claude' not in site_tools():            # a site with the Codex CLI alone: no line of a Claude login, and none was said ahead
            return
        left = claude_left()
        print('claude login: %s' % ('cannot be read' if left is None else 'ends in %.0f min' % left))
        import horizon                              # (it reads this module: imported here, not above)
        for line in horizon.status(pool):           # what was said ahead about a login that still ends at that time
            print(line)
    elif what == 'open' and len(sys.argv) >= 4 and sys.argv[3] in KINDS:
        ok = hold_by_hand(pool, sys.argv[3], sys.argv[4] if len(sys.argv) > 4 else 'by hand')
        if ok in ('opened', 'taken over'):
            records.pool_event(pool, 'hand', what='hold on %s sessions %s by hand: %s' % (sys.argv[3], ok, sys.argv[4] if len(sys.argv) > 4 else ''))
        print({'opened': 'opened: it stays until it is closed by hand', 'taken over': 'a hold of this kind was open: it is held by hand now and stays until it is closed by hand',
               'held by hand already': 'a hold of this kind is open already, by hand'}.get(ok, 'the hold could not be written'))
    elif what == 'close' and len(sys.argv) >= 4 and sys.argv[3] in KINDS:
        ok = close_hold(pool, sys.argv[3], 'by-hand')
        if ok:
            records.pool_event(pool, 'hand', what='hold on %s sessions lifted by hand' % sys.argv[3])
        print('closed' if ok else 'no open hold of this kind')
    elif what == 'probe' and len(sys.argv) >= 4 and sys.argv[3] in KINDS:
        print(probe(pool, sys.argv[3]))
    elif what == 'blank' and sys.argv[3:] in ([], ['all']):
        n = blank_pool(pool, force=sys.argv[3:] == ['all'])
        print('%d login cop%s blanked (%s)' % (n, 'y' if n == 1 else 'ies', 'every copy in the runs with one model tool' if sys.argv[3:] == ['all']
                                               else 'those that no session was using, in the runs with one model tool'))
        for run in known():
            if one_tool(run) == UNREAD:
                print(unread(run))
    elif what == 'logins' and not sys.argv[3:]:
        files = full = 0
        try:
            runs = [pool / x.strip() for x in dict.fromkeys((pool / 'runs.txt').read_text().split('\n')) if x.strip()]
        except OSError:
            runs = []
        for run in runs:
            got, tool = logins_left(run), one_tool(run)
            files, full = files + sum(v[0] for v in got.values()), full + sum(v[1] for v in got.values())
            print('run %s (models: %s): %s' % (run.name, 'not known' if tool == UNREAD else tool or siteconf.MODES[0], '; '.join(
                '%s %d, %d not blank' % (words, got[k][0], got[k][1]) for k, words in (
                    ('seed', 'seed'), ('homes', 'homes for sessions to come'), ('held', 'sessions a node holds'), ('sessions', 'other sessions')))))
        homes, more, left = probes_left(pool)             # (the last line keeps its form: others read it. Its numbers hold the probes' files too)
        print('probes (holds/probe-*/home): %d home%s, login-named files %d, %d not blank' % (homes, '' if homes == 1 else 's', more, left))
        print('%d login-named files in %d run%s, %d not blank (told by size: a blank one is 2 bytes; no file was opened; the files of the probes are among them)' % (
            files + more, len(runs), '' if len(runs) == 1 else 's', full + left))
    else:
        sys.exit(__doc__)


if __name__ == '__main__':
    main()
