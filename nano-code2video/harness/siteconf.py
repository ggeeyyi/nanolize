#!/usr/bin/env python3
# Copyright (c) 2026 NVIDIA CORPORATION & AFFILIATES. All rights reserved.
# SPDX-License-Identifier: Apache-2.0

"""The site settings: everything that belongs to one cluster and one account, read from one JSON file.

    python3 siteconf.py              check the site file and say which one it is
    python3 siteconf.py sh           the values as shell assignments (the shell programs of the install eval this)
    python3 siteconf.py digest       the digest of the site file (launch.sh records it in a pool's install.json)
    python3 siteconf.py path         the path of the site file

Which file: the path in the environment variable C2V_SITE, else `site.json` at the root of the checkout (the folder
of this program; the file is not tracked by git). There is no built-in value for any key: without the file, or with
a key missing, every program that needs a site value stops with one message that says what to create.
`site/site.example.json` is the template, docs/SITE.md says what every key is.

A pool carries its site: `tools/launch.sh POOL init` copies the site file in force into the pool's install and
writes its digest into POOL/install.json; the pool's programs then read that copy (launch.sh points C2V_SITE at
it, and so do the nodes the supply orders), and a node or a supply that finds another file in force than the one
recorded refuses the pool (pinned()).

Standard library only, and old Pythons can read it (the shell programs call whatever `python3` a node has)."""
import _thread
import hashlib
import json
import os
import shlex
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
ENV = 'C2V_SITE'
HOME = '/home/c2v'           # the home a session sees inside the sandbox (box.sh): a constant, not a setting
USER = 'c2v'                 # ... and its user name
# The kinds of node the supply orders (supply.py KINDS has their GPUs and what they may take). The site file gives
# each its request to Slurm (partitions, GPUs, CPUs, memory) and the minutes it may ask for at most.
KINDS = ('gpu8i', 'gpu8', 'gpu4', 'gpu8L', 'gpu4L', 'gpu4i', 'farm8', 'farm4', 'farm2', 'farmL8', 'farmA8', 'farmA4', 'farmA2',
         'farmL4', 'farmL2', 'farmL1', 'cpu')
# key: (type, may be empty). Paths may begin with ~ (the home of whoever runs the program).
KEYS = {
    'slurm.account': (str, False),
    'slurm.cpu_partitions': (str, False),
    'slurm.clock': (str, False),
    'slurm.job_logs': (str, False),
    'slurm.kinds': (dict, False),
    'blender.dir': (str, False),
    'blender.gpu_cache': (str, False),
    'tools.ffmpeg': (str, False),
    'tools.codex_package': (str, False),
    'tools.bwrap': (str, False),
    'tools.claude': (str, False),
    'tools.notes': (str, True),
    'logins.codex': (str, False),
    'logins.claude': (str, False),
    'home': (str, False),
    'box.hide': (list, True),
    'models.codex': (str, False),
    'models.claude': (str, False),
}
# keys a site file may leave out: (type, the value then)
OPTIONAL = {
    'box.aliases': (list, []),
}
BLENDER_PY = '4.5/python/bin/python3.11'      # Blender's own Python inside its folder (the one that has numpy)
# The two choices of a site. Both keys may be left out, and a site file without them is read exactly as before.
#   backend       where a pool's workers come from: `slurm` (also when the key is left out) or `local`, this machine
#   models.mode   which model tools the site has, installed and logged in: `both` (also when left out), `codex`, `claude`
# A run says which tools it uses with the key `models` of its config.json (models_mode() below).
BACKENDS = ('slurm', 'local')
MODES = ('both', 'codex', 'claude')
CHOICES = {'backend': BACKENDS, 'models.mode': MODES}      # key: the values it may have; the first is the one of a file without the key
# The connector switch. A site file may name `models.no_connectors`, true or false: the default, for the runs MADE on
# this site, of the run key `no_connectors` (mkrun.py writes it into a config that does not name the key). A site file
# without the key, or with null for it, is read exactly as before. connectors() below is the one place that says
# whether the switch is on for a run, and why.
SWITCHES = ('models.no_connectors',)                # site keys that are true or false and may be left out
# The keys of the group `local`, read with the backend `local` only: key -> (type, may be empty).
LOCAL = {}
# The site keys of each model tool. A site with one tool only (`models.mode`: `codex` or `claude`) may leave out the keys
# of the other tool. They are then never read: whatever the file says of them, the site answers '' (unused_keys()
# below; common/needs.py says what a run needs of a tool).
TOOLS = ('codex', 'claude')
TOOL_KEYS = {'codex': ('tools.codex_package', 'logins.codex', 'models.codex'),
             'claude': ('tools.claude', 'logins.claude', 'models.claude')}
# The backend `local` asks no scheduler. The group `slurm` may be left out there, and is not read when it is there.
SLURM_KEYS = ('slurm.account', 'slurm.cpu_partitions', 'slurm.clock', 'slurm.job_logs', 'slurm.kinds')
# local.state: a folder on this machine for what the pools of the site share: the start slots of sessions (.starts),
# the logs of helper jobs (job-logs) and their records (jobs). It stands where slurm.clock and slurm.job_logs stand
# on a cluster, and the site answers from it: clock <local.state>/.last_request (no request waits on it; the start
# slots are beside it, as beside slurm.clock), job_logs <local.state>/job-logs; account and cpu_partitions ''; and
# every kind of node with an empty request and LOCAL_MINUTES, because a worker of this machine has no end. (What a
# kind has of the machine's GPUs is the supply's table, supply.KINDS.) A key of the group that another part adds
# to LOCAL is checked for its type when the file has it; only the keys of LOCAL_NEEDED are demanded.
LOCAL['local.state'] = (str, False)
LOCAL_NEEDED = ('local.state',)                # the keys of LOCAL that a site file with the backend `local` must have
LOCAL_MINUTES = 5256000                       # ten years, in minutes
# ... the GPUs of the machine and its limits (node/machine.py checks their shape and says what they mean)
LOCAL['local.gpus'] = (list, False)
LOCAL['local.sessions'] = (int, True)
LOCAL['local.seats_per_gpu'] = (int, True)
LOCAL['local.renders'] = (int, True)
LOCAL['local.frame_seconds'] = (str, True)


class SiteError(SystemExit):
    """No site file, or one that cannot be used. The message says what to do."""


def path():
    """The site file in force. It need not exist: load() says so."""
    named = os.environ.get('C2V_SITE')
    return Path(named).expanduser() if named else ROOT / 'site.json'


def _stop(text):
    raise SiteError('c2v site settings: ' + text)


def _placeholder(v):
    return isinstance(v, str) and '<' in v and '>' in v


def unused_keys(mode):
    """The site keys a site with this `models.mode` may leave out and never reads: those of the model tool it does
    not have. None for `both` and for a site file without the key."""
    return tuple(k for tool in TOOLS if mode in TOOLS and tool != mode for k in TOOL_KEYS[tool])


def read(p):
    """The checked content of site file p, as written (paths not expanded)."""
    p = Path(p)
    how = ('copy %s to %s (or name another file in the environment variable %s) and put in the values of this '
           'cluster; docs/SITE.md says what every key is' % (ROOT / 'site' / 'site.example.json', ROOT / 'site.json', ENV))
    if not p.is_file():
        _stop('there is no site file %s: %s' % (p, how))
    try:
        data = json.loads(p.read_text())
    except ValueError as exc:
        _stop('%s is not JSON (%s)' % (p, exc))
    if not isinstance(data, dict):
        _stop('%s must hold one JSON object' % p)
    flat, bad = {}, []
    for group, value in data.items():
        if group.startswith('_'):
            continue                                # notes for people: "_doc" and the like
        if isinstance(value, dict) and group != 'home':
            for k, v in value.items():
                if not k.startswith('_'):
                    flat['%s.%s' % (group, k)] = v
        else:
            flat[group] = value
    switches = {k: flat.pop(k) for k in SWITCHES if k in flat}      # taken out here and put back at the end: the lines between look the keys up as they always did
    switches = {k: v for k, v in switches.items() if v is not None}      # null names nothing, here as in a config: the file is read as one without the key
    for key in sorted(switches):
        if not isinstance(switches[key], bool):
            bad.append('`%s` must be true or false (found %r)' % (key, switches[key]))
    for key, values in CHOICES.items():
        if key in flat and (not isinstance(flat[key], str) or flat[key] not in values):
            bad.append('`%s` must be one of %s (found %r)' % (key, ', '.join('"%s"' % v for v in values), flat[key]))
    local = LOCAL if flat.get('backend') == 'local' else {}
    for key in sorted(set(flat) - set(KEYS) - set(OPTIONAL) - set(CHOICES) - set(local)):
        bad.append('`%s` is no site key' % key)
    for key, (kind, default) in OPTIONAL.items():
        if key not in flat:
            flat[key] = list(default)
        elif not isinstance(flat[key], kind):
            bad.append('`%s` must be %s' % (key, {str: 'a string', dict: 'an object', list: 'a list'}[kind]))
    unused = unused_keys(flat.get('models.mode'))
    unused += SLURM_KEYS if flat.get('backend') == 'local' else ()
    for key in unused:                              # the tool this site does not have: not asked for, and what the file says is not read
        flat[key] = ''
    for key, (kind, empty) in KEYS.items():
        if key in unused:
            continue
        if key not in flat:
            bad.append('`%s` is missing' % key)
        elif not isinstance(flat[key], kind):
            bad.append('`%s` must be %s' % (key, {str: 'a string', dict: 'an object', list: 'a list'}[kind]))
        elif not flat[key] and not empty:
            bad.append('`%s` is empty' % key)
        elif _placeholder(flat[key]):
            bad.append('`%s` still holds the placeholder %s' % (key, flat[key]))
    for key, (kind, empty) in sorted(local.items()):     # the group `local`: checked as the keys of KEYS are
        if key not in flat:
            if key in LOCAL_NEEDED:
                bad.append('`%s` is missing (the backend is `local`)' % key)
        elif isinstance(flat[key], bool) or not isinstance(flat[key], kind):
            bad.append('`%s` must be %s' % (key, {str: 'a string', dict: 'an object', list: 'a list', int: 'a whole number'}.get(kind, kind.__name__)))
        elif not flat[key] and not empty:
            bad.append('`%s` is empty' % key)
        elif _placeholder(flat[key]):
            bad.append('`%s` still holds the placeholder %s' % (key, flat[key]))
    state = flat.get('local.state')
    if local and isinstance(state, str) and state and not _placeholder(state) and not state.startswith(('/', '~')):
        bad.append('`local.state` must name a folder by its full path, or from ~ (found %r)' % (state,))
    hide = flat.get('box.hide')
    if isinstance(hide, list):
        for h in hide:
            if not isinstance(h, str) or not h.startswith('/') or _placeholder(h):
                bad.append('`box.hide` must list absolute paths (found %r)' % (h,))
    aliases = flat.get('box.aliases')
    if isinstance(aliases, list):
        # The sandbox can make a name only where it has put an empty folder: below /home. The session's home itself
        # is taken, and a name inside another alias would be made inside the session's home.
        for a in aliases:
            if (not isinstance(a, str) or _placeholder(a) or os.path.normpath(a) != a or not a.startswith('/home/')
                    or (a + '/').startswith(HOME + '/')):
                bad.append('`box.aliases` must list folders below /home other than %s, written without `..` or a closing slash '
                           '(found %r)' % (HOME, a))
            elif any(b != a and isinstance(b, str) and (a + '/').startswith(b + '/') for b in aliases) or aliases.count(a) > 1:
                bad.append('`box.aliases` names %s twice, or inside another of its entries' % a)
        bad = list(dict.fromkeys(bad))
    kinds = flat.get('slurm.kinds')
    if isinstance(kinds, dict):
        kinds = {k: v for k, v in kinds.items() if not k.startswith('_')}
        flat['slurm.kinds'] = kinds
        for k in sorted(set(kinds) - set(KINDS)):
            bad.append('`slurm.kinds.%s` is no kind of node (the kinds: %s)' % (k, ', '.join(KINDS)))
        for k in KINDS:
            v = kinds.get(k)
            if v is None:
                bad.append('`slurm.kinds.%s` is missing' % k)
            elif (not isinstance(v, dict) or set(v) - {'request', 'minutes'} or not isinstance(v.get('request'), str) or not v['request'].strip()
                  or isinstance(v.get('minutes'), bool) or not isinstance(v.get('minutes'), int) or v['minutes'] <= 0):
                bad.append('`slurm.kinds.%s` must be {"request": "sbatch options", "minutes": whole minutes above 0}' % k)
            elif _placeholder(v['request']):
                bad.append('`slurm.kinds.%s.request` still holds a placeholder: %s' % (k, v['request']))
    if bad:
        _stop('%s cannot be used: %s. docs/SITE.md says what every key is; %s shows the shape'
              % (p, '; '.join(bad), ROOT / 'site' / 'site.example.json'))
    if flat.get('backend') == 'local':              # what the site answers where a cluster's file has the group `slurm`
        state = flat['local.state'].rstrip('/') or '/'
        flat.update({'slurm.clock': os.path.join(state, '.last_request'), 'slurm.job_logs': os.path.join(state, 'job-logs'),
                     'slurm.kinds': {k: dict(request='', minutes=LOCAL_MINUTES) for k in KINDS}})
    flat.update(switches)
    return flat


def _path(key):
    """A path of the site file, with ~ read when it is used (so it is the home of whoever runs the program then)."""
    return property(lambda self: os.path.expanduser(self.flat[key]) if self.flat[key] else '')


class Site:
    """The values of one site file. Paths have their ~ expanded; the ones made from others are here too."""

    def __init__(self, p):
        self.path = Path(p)
        self.flat = flat = read(self.path)
        self.digest = hashlib.sha256(self.path.read_bytes()).hexdigest()
        self.account = flat['slurm.account']
        self.cpu_partitions = flat['slurm.cpu_partitions']
        self.kinds = {k: (v['request'].strip(), v['minutes']) for k, v in flat['slurm.kinds'].items()}
        self.hide = list(flat['box.hide'])
        self.aliases = list(flat['box.aliases'])    # earlier names of the session's home that the sandbox keeps alive
        self.codex_model = flat['models.codex']
        self.claude_model = flat['models.claude']
        self.backend = flat.get('backend', BACKENDS[0])
        self.models_mode = flat.get('models.mode', MODES[0])
        self.no_connectors = flat.get('models.no_connectors')      # the connector switch for the runs made here: True, False, or None when the file does not name it

    clock = _path('slurm.clock')                    # the file every supply of the account paces its requests on
    job_logs = _path('slurm.job_logs')              # where tools/job.sh sends the output of test and dry-start jobs
    blender = _path('blender.dir')                  # the folder that holds `blender` and its 4.5/
    gpu_cache = _path('blender.gpu_cache')
    ffmpeg = _path('tools.ffmpeg')
    codex_package = _path('tools.codex_package')
    bwrap = _path('tools.bwrap')
    claude = _path('tools.claude')
    notes = _path('tools.notes')                    # '' when the site has no notes tool
    codex_login = _path('logins.codex')
    claude_login = _path('logins.claude')
    home = _path('home')                            # the real home: hidden by the sandbox, its free space watched

    @property
    def blender_py(self):
        """The Python of a compute node: Blender's own."""
        return self.blender + '/' + BLENDER_PY

    def shell(self):
        """What the shell programs need, as assignments for eval."""
        one = dict(SITE_FILE=str(self.path), SITE_ACCOUNT=self.account, SITE_CPU_PARTITIONS=self.cpu_partitions, SITE_JOB_LOGS=self.job_logs,
                   SITE_BLENDER=self.blender, SITE_PY=self.blender_py, SITE_GPU_CACHE=self.gpu_cache, SITE_FFMPEG=self.ffmpeg,
                   SITE_CODEX_PKG=self.codex_package, SITE_BWRAP=self.bwrap, SITE_CLAUDE=self.claude, SITE_HOME=self.home,
                   SITE_NOTES=self.notes, SITE_CODEX_LOGIN=self.codex_login, SITE_CLAUDE_LOGIN=self.claude_login, SITE_CLOCK=self.clock,
                   SITE_CODEX_MODEL=self.codex_model, SITE_CLAUDE_MODEL=self.claude_model, SITE_DIGEST=self.digest)
        if (self.backend, self.models_mode) != (BACKENDS[0], MODES[0]):     # only a site that chose: the other lines stay as they were
            one.update(SITE_BACKEND=self.backend, SITE_MODELS=self.models_mode)
        lines = ['%s=%s' % (k, shlex.quote(v)) for k, v in one.items()]
        lines.append('SITE_HIDE=(%s)' % ' '.join(shlex.quote(h) for h in self.hide))
        lines.append('SITE_ALIASES=(%s)' % ' '.join(shlex.quote(a) for a in self.aliases))
        return '\n'.join(lines)


_site = {}


def site():
    """The site in force, read once per process."""
    p = path()
    if p not in _site:
        _site[p] = Site(p)
    return _site[p]


def models_mode(cfg=None):
    """The models mode of a run whose config is cfg: its key `models`, else the site's `models.mode`, else `both`.
    `codex`: every session of the run is a Codex session; `claude`: every one a Claude session; `both`: the seats
    are sat as the other keys of the config say, as before the key existed. A run may use less than its site has,
    never more: on a site with one tool a run that names `both` or the other tool is refused."""
    has = site().models_mode
    named = cfg.get('models') if isinstance(cfg, dict) else None
    mode = has if named is None else named
    if mode not in MODES:
        _stop('the config key `models` must be one of %s (found %r)' % (', '.join('"%s"' % m for m in MODES), mode))
    if has != MODES[0] and mode != has:
        _stop('the run asks for `models`: "%s" and the site has `models.mode`: "%s" (%s): a run cannot use a tool its site '
              'does not have' % (mode, has, site().path))
    return mode


def stamp(cfg=None):
    """What a record of a pool (cfg None) or of a run says about the two choices. {} for `slurm` and `both`: the
    record is then as it always was, and a record without these fields was made by `slurm` and `both`. Else both
    fields, `backend` and `models`."""
    made = (site().backend, models_mode(cfg))
    backend_named(cfg, made[0])                     # the config key `backend` is a witness, not a choice: a config that names another backend than its site's ends here, before anything is made
    return {} if made == (BACKENDS[0], MODES[0]) else dict(backend=made[0], models=made[1])


def backend_named(cfg, has):
    """At the making of a run on a site whose backend is `has`: the config key `backend` is the witness of the backend
    the run is made by (backend_held), written by the door that makes the run; nobody chooses a backend with it. A
    config that names another backend than `has`, or a value that is no backend, in itself or in a config it hands
    on (scene_cfg, graphic_cfg, at any depth), ends here in one line, before anything is made. null names nothing,
    as for `models`."""
    def held(c, where):
        named = c.get('backend')
        if named is not None and named != has:
            _stop('the run asks for `%sbackend`: %s and the site has `backend`: "%s" (%s): a run is made by the backend of its site'
                  % (where, json.dumps(named), has, site().path))
        for k, sub in c.items():
            if k.endswith('_cfg') and isinstance(sub, dict):
                held(sub, '%s%s.' % (where, k))

    if isinstance(cfg, dict):
        held(cfg, '')


def backend_held(cfg, made, bound=False):
    """The witness of the backend a run was made by: None when the config of the run and its stamp agree, else the
    reason, the second half of one sentence about the run. This is the one place that holds the two against each
    other for the backend, and the one place the reasons are worded. It reads nothing: the caller gives what it
    holds. cfg: the config of the run. made: its stamp ({} for a run without one: slurm and both).
    Every door that makes a run on a backend other than slurm writes that backend into the run's config as
    `backend`, beside the stamp (pool/mkrun.py, a film for each of its scenes, drivers/variant.py; a second version
    and a continued scene are made by mkrun.py). So:
    - a config that names a backend its stamp does not have: the stamp is gone, or is another one. Such a run is
      never taken for a run of slurm;
    - a stamp of another backend than slurm beside a config that names none: no door makes such a run, so the
      stamp was put there later, and a run of slurm is not turned into a local run by a file laid into its folder.
    A run of slurm whose config names no backend (every run of before the key) agrees: None, with two lookups in
    what the caller holds. made is {} both for a run without the file and for a file that says slurm and both
    (made()): the words of the first reason are true of both.
    bound: asked for a program that binds a run by hand (lib.stamp_bound). Not every such program checks the
    install first (checks/pilots.py and checks/realcheck.py read no pin), so there a stamp beside a config that
    names no backend may also be a run made by a tree of before the key: the second reason is worded so that it
    is true of both. The same runs are refused; a start's sentence is not changed."""
    named = cfg.get('backend') if isinstance(cfg, dict) else None
    place = made.get('backend', BACKENDS[0]) if isinstance(made, dict) else BACKENDS[0]
    if named is not None and named != place:
        return ('its config says `backend`: %s and %s; a run starts only with the stamp it was made with, by the backend its config names'
                % (json.dumps(named), 'its stamp says backend "%s"' % place if made else 'no stamp.json says so (the file is gone, or it says slurm and both)'))
    if named is None and place != BACKENDS[0] and bound:
        return ('its stamp says backend "%s" and its config names no `backend`; a local run is made with both, so either this stamp was put there later or the '
                'run was made by a tree of before the key `backend`, and this command works on a run only as a start would take it' % place)
    if named is None and place != BACKENDS[0]:
        return ('its stamp says backend "%s" and its config names no `backend`; a local run is made with both, so this stamp was put there later, and a run '
                'starts only as it was made' % place)
    return None


def connectors(cfg, made, site=None):
    """The connector switch of a run: (on, why). On: no Claude session of the run gets the claude.ai connectors of
    the account its login belongs to (the sandbox gives a Claude task ENABLE_CLAUDEAI_MCP_SERVERS=false). This
    is the one place that decides it and the one place its reasons are worded: the line a run says at its start,
    RUN/connectors.json and the line of `check` are these words. It reads nothing: the caller gives what it holds.
    cfg: the config of the run. made: the stamp of the run (made(run); for a run that is not made yet, stamp(cfg)).
    site: for a run that is not made yet only: what the site file names for `models.no_connectors` (mkrun.py
    writes it into a config that does not name the key, so for a made run it stands in cfg). The order:
    1. The config names `no_connectors` (null names nothing, as for `models`): on, unless the value is false.
       mkrun.py and the site reader refuse a value that is not true or false, so any other value is a config
       changed by hand, and only `false` turns the switch off.
    2. A run that is not made yet, on a site that names the key: the site's value.
    3. A stamp of a new mode (a backend other than slurm, or one model tool): on.
    4. Else (no stamp, or one that says slurm and both) off, and why is None: nothing chose anything. The run is
       the one of before the switch, and its programs say nothing of it."""
    named = cfg.get('no_connectors') if isinstance(cfg, dict) else None
    if named is not None:
        return named is not False, 'the config of the run says `no_connectors`: %s' % json.dumps(named)
    if site is not None:
        return site is not False, 'the site file says `models.no_connectors`: %s, and a run made here gets that in its config' % json.dumps(site)
    mode = (made.get('backend', BACKENDS[0]), made.get('models', MODES[0])) if isinstance(made, dict) else (BACKENDS[0], MODES[0])
    if mode != (BACKENDS[0], MODES[0]):
        return True, 'the run is made as backend "%s", models "%s" and no key names `no_connectors`: it is on by default in such a run' % mode
    return False, None


def connectors_new(cfg=None):
    """For a run that is made now on this site with the config cfg (pool/mkrun.py, `check`): (put, on, why). put:
    the value mkrun.py writes into the config as `no_connectors`, None when it writes nothing (the config names
    the key, or the site names none). on, why: connectors() for the run that will be made. A `no_connectors` that
    is not true or false, in cfg or in a config it hands on (scene_cfg, graphic_cfg, at any depth), ends here in
    one line, before anything is made."""
    def held(c, where):
        v = c.get('no_connectors')
        if v is not None and not isinstance(v, bool):
            _stop('the config key `%sno_connectors` must be true or false (found %r)' % (where, v))
        for k, sub in c.items():
            if k.endswith('_cfg') and isinstance(sub, dict):
                held(sub, '%s%s.' % (where, k))

    cfg = cfg if isinstance(cfg, dict) else {}
    held(cfg, '')
    has = site().no_connectors
    return (has if cfg.get('no_connectors') is None else None,) + connectors(cfg, stamp(cfg), has)


CONNECTORS = 'connectors.json'      # RUN/connectors.json: {"on", "why"}, what connectors() answered when the run started. Only in a run whose switch is on or whose config names the key (lib.say_connectors)
MADE = 'stamp.json'          # RUN/stamp.json: the stamp a run was made with
_made = {}                   # what made() keeps for the life of the process: {a name of the run folder: [(its stamp, the file it was read from)]}
#                              (`_made.clear()` is the whole of it: after it nothing is kept, as in a new process. Tests say it so.)
_made_lock = _thread.allocate_lock()        # (a built-in module: no file is read to have it)


def _made_fork():
    """A child made by fork() while another thread is inside made() would wait for that thread's lock for ever: the
    child gets a lock of its own."""
    global _made_lock
    _made_lock = _thread.allocate_lock()


os.register_at_fork(after_in_child=_made_fork)


def made(run, fresh=False):
    """The stamp a run was made with: the two fields of RUN/stamp.json, {} for a run without the file (it was made
    by `slurm` and `both`). mkrun.py writes the file once, from stamp(), and writes none for {}; a film hands its
    own to each of its scenes. No site file is read here: a program that looks at a run after it was made (the
    scheduler, the checks, the reports) asks this, never the site. What comes back is {} or exactly `backend` and
    `models`, so a record that takes it gets these two fields and no other. A file that says `slurm` and `both`
    says what no file says: {}. A file that is there and is anything else (not readable, not JSON, a field
    missing, a field too many, a value that is no backend or no mode) is an error, never `both`: ValueError.
    The answer is kept here, for each run folder, for the life of the process: the stamp of a run is written when
    the run is made and never changes, so the file system is asked once per folder (2 calls), whoever asks and
    however often, and a stamp that appears later changes nothing in a process that has asked. This is the one
    place that keeps it: a caller keeps no answer of its own. fresh=True asks the file again and keeps the new
    answer; it is for the one that has just written a stamp in this process (a film that hands its stamp to a
    scene) and for tests, and for nobody else.
    A kept "no stamp" is never asked again. A kept answer that names a backend or a mode is held to the file it
    was read from: one stat at each question, and when the file is gone or is another one (its device and inode,
    its time, its size) it is read again. So a folder that was removed and made again under the same name is not
    answered with the stamp of the run that was there before, and only a run that has a stamp pays for it. (The
    file is not read at each question: a stamp written again in place, with the same size and inside one tick of
    the clock a file's time is taken from, is not seen. The one that writes says fresh=True. That tick is not the
    unit a time is stored in. A file system that stores nanoseconds still takes the time from the kernel's clock
    tick: measured on Linux 5.15, on tmpfs and on xfs, 4 ms, and of 400 stamps of one size written again in
    place at once, 200 were answered with the stamp of before; 20 ms apart, none of 100; put there by a rename,
    none of 400. On a file system that keeps whole seconds, as some shared file systems do, the tick is a second.
    So no comparison of file, time and size closes this on any file system. A writer of a stamp therefore never
    writes in place: it puts a new file there by a rename, as fileio.write_json does, and another file is seen
    whatever the times say.)
    The names of one folder that are the same by their text are that folder: a str or a Path, a slash at the end,
    `//` or `/./` in it, relative. A name with `..` in it and a name that goes through a link are names of their
    own: what they name only the file system knows, so each is asked by itself (one look more, and never the
    stamp of another folder). No program of the tree builds such a name for a run. A name from the root never
    asks for the working directory. A relative name asks for it at every question, with or without a stamp (it
    is another folder after a chdir, so it is not kept as a name): no scheduler hands one (lib.init resolves
    its run folder); a tool that hands on a relative run folder pays one getcwd a question. An error is not an
    answer and is not kept: the next call reads again. What comes back is the caller's own dict."""
    name = str(run)
    kept = _made.get(name)
    got = None if kept is None or fresh else kept[0]
    if got is not None and got[0] and got[1] != _made_file(os.path.join(name, MADE)):
        got = None                                  # the file this was read from is gone, or another stands there
    if got is None:
        with _made_lock:
            if kept is None:
                kept = _made.setdefault(_made_name(name), [None])
                if name.startswith('/'):            # (a relative name is another folder after a chdir: not kept as a name)
                    _made[name] = kept
            got = None if fresh else kept[0]        # (another thread may have asked in between)
            if got is None or (got[0] and got[1] != _made_file(os.path.join(name, MADE))):
                kept[0] = None                      # an error below leaves nothing kept
                got = kept[0] = _made_read(Path(run) / MADE)
    return dict(got[0])


def _made_name(name):
    """One spelling for the names of a folder that are the same by text alone: from the root, no `//`, no `/./`, no
    slash at the end. `..` stays as it is written."""
    if not name.startswith('/'):
        name = os.getcwd() + '/' + name
    return '/' + '/'.join(x for x in name.split('/') if x not in ('', '.'))


def _made_file(p):
    """Which file stands at p at this moment: its device and inode, its time, its size. None when none can be asked."""
    try:
        at = os.stat(p)
    except OSError:
        return None
    return at.st_dev, at.st_ino, at.st_mtime_ns, at.st_size


def _made_now(p):
    """made() without its memory: what the file p says at this moment."""
    return _made_read(p)[0]


def _made_read(p):
    """(What the file p says at this moment, which file that is). A file that names no backend and no mode is not
    held to anything: (the stamp {}, None)."""
    if not (p.exists() or p.is_symlink()):
        return {}, None
    try:
        with p.open() as f:
            at = os.fstat(f.fileno())               # the file that is read, not the one that stands there a moment later
            got = json.loads(f.read())
    except (OSError, ValueError) as exc:
        raise ValueError('%s is not the stamp of a run: it cannot be read (%s)' % (p, type(exc).__name__)) from None
    if not (isinstance(got, dict) and sorted(got) == ['backend', 'models']
            and isinstance(got['backend'], str) and got['backend'] in BACKENDS
            and isinstance(got['models'], str) and got['models'] in MODES):
        raise ValueError('%s is not the stamp of a run: %r' % (p, got))
    if (got['backend'], got['models']) == (BACKENDS[0], MODES[0]):
        return {}, None
    return got, (at.st_dev, at.st_ino, at.st_mtime_ns, at.st_size)


def there(run):
    """Does a name `stamp.json` stand in this run folder at this moment? True for whatever stands under that name:
    a file (a stamp or not), a folder, a link, a link to nothing, a link in a loop. False when no such name is
    there, also when the run folder itself is not there or is no folder. It is the question made() puts before
    it reads, in the same words (one stat, and one lstat when the stat finds nothing), so the two cannot
    disagree but by time: where this says False, made() has nothing to read and answers {} ("not there");
    where it says True, made() answers the stamp, or {} for a file that says `slurm` and `both`, or raises
    ValueError ("there, but not the stamp of a run"). made() answers {} both for no file and for a file that
    says the defaults, on purpose: a default written out is the key left out. The one that must SAY which of
    the two it is, in the words of a refusal, asks here.
    Nothing is kept and nothing is read: each question asks the file system and tells the present moment. A kept
    answer of made() may be older (a kept "no stamp" is never asked again), so a caller that words a refusal
    with both says what the folder holds NOW. True is not "a stamp of a run stands there": a caller must not take
    it for that (the name may be a folder, a link to nothing, a file that is no stamp; only made() says what it
    is). made() and its readers never ask this, and nothing asks it about a run of the defaults that goes its
    way: it is for a run that has, or had, a stamp, where something is about to be refused. With the keeper's
    reader this is the one place that names the file to the file system."""
    p = Path(run) / MADE
    return p.exists() or p.is_symlink()


def pinned(pool):
    """Refuse a pool whose install record names another site file than the one in force (tools/launch.sh init
    writes the digest; a folder without that record, a single run or a test pool, is not looked at)."""
    try:
        want = json.loads((Path(pool) / 'install.json').read_text()).get('site')
    except (OSError, ValueError, AttributeError):
        return
    s = site()
    if want and want != s.digest:
        _stop('the pool %s was made with another site file (digest %s...) than the one in force, %s (%s...): a pool keeps '
              'the site it was made with. Use the copy in its install (POOL/install/site.json), or make a new pool'
              % (pool, want[:12], s.path, s.digest[:12]))


if __name__ == '__main__':
    what = sys.argv[1] if len(sys.argv) > 1 else 'check'
    s = site()
    if what == 'sh':
        print(s.shell())
    elif what == 'digest':
        print(s.digest)
    elif what == 'path':
        print(s.path)
    elif what == 'check':
        # One machine must name its GPUs: with `backend: local` the key `local.gpus` is required (LOCAL above), and the
        # check of the file says so; it is not left to the first program that needs the GPUs. Only that the key is
        # there, as a list that is not empty, is looked at. The sentence is node/machine.py's own, asked of wanted()
        # at this moment: that module is loaded for this refusal and for nothing else. What the list and the limits
        # of the group may hold is not looked at here (docs/SITE.md says which program does). A site without
        # `backend: local` does not come to these lines.
        if s.backend == 'local' and not (isinstance(s.flat.get('local.gpus'), list) and s.flat['local.gpus']):
            import c2vtree  # noqa: F401  (node/machine.py is found from here on)
            import machine
            try:
                machine.wanted(s.flat)
            except machine.MachineError as exc:
                _stop('%s cannot be used: %s%s. docs/SITE.md says what every key is; %s shows the shape'
                      % (s.path, '' if 'local.gpus' in s.flat else '`local.gpus` is missing (the backend is `local`): ',
                         str(exc).split('c2v machine: ', 1)[-1], ROOT / 'site' / 'site.example.json'))
        print('site file %s: ok (%d keys, %d kinds of node, digest %s)' % (s.path, len(KEYS), len(s.kinds), s.digest[:12]))
    else:
        sys.exit(__doc__)
