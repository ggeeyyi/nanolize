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
# The connector switch. A site file may name `models.no_connectors`, true or false: the default, for the runs MADE on
# this site, of the run key `no_connectors` (mkrun.py writes it into a config that does not name the key). A site file
# without the key, or with null for it, is read exactly as before. connectors() below is the one place that says
# whether the switch is on for a run, and why.
SWITCHES = ('models.no_connectors',)                # site keys that are true or false and may be left out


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
    for key in sorted(set(flat) - set(KEYS) - set(OPTIONAL)):
        bad.append('`%s` is no site key' % key)
    for key, (kind, default) in OPTIONAL.items():
        if key not in flat:
            flat[key] = list(default)
        elif not isinstance(flat[key], kind):
            bad.append('`%s` must be %s' % (key, {str: 'a string', dict: 'an object', list: 'a list'}[kind]))
    for key, (kind, empty) in KEYS.items():
        if key not in flat:
            bad.append('`%s` is missing' % key)
        elif not isinstance(flat[key], kind):
            bad.append('`%s` must be %s' % (key, {str: 'a string', dict: 'an object', list: 'a list'}[kind]))
        elif not flat[key] and not empty:
            bad.append('`%s` is empty' % key)
        elif _placeholder(flat[key]):
            bad.append('`%s` still holds the placeholder %s' % (key, flat[key]))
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


def connectors(cfg, made, site=None):
    """The connector switch of a run: (on, why). On: no Claude session of the run gets the claude.ai connectors of
    the account its login belongs to (the sandbox gives a Claude task ENABLE_CLAUDEAI_MCP_SERVERS=false). This
    is the one place that decides it and the one place its reasons are worded: the line a run says at its start
    and RUN/connectors.json are these words. It reads nothing: the caller gives what it holds.
    cfg: the config of the run. made: not looked at in this version (a caller gives None).
    site: for a run that is not made yet only: what the site file names for `models.no_connectors` (mkrun.py
    writes it into a config that does not name the key, so for a made run it stands in cfg). The order:
    1. The config names `no_connectors` (null names nothing): on, unless the value is false.
       mkrun.py and the site reader refuse a value that is not true or false, so any other value is a config
       changed by hand, and only `false` turns the switch off.
    2. A run that is not made yet, on a site that names the key: the site's value.
    3. Else off, and why is None: nothing chose anything. The run is the one of before the switch, and its
       programs say nothing of it."""
    named = cfg.get('no_connectors') if isinstance(cfg, dict) else None
    if named is not None:
        return named is not False, 'the config of the run says `no_connectors`: %s' % json.dumps(named)
    if site is not None:
        return site is not False, 'the site file says `models.no_connectors`: %s, and a run made here gets that in its config' % json.dumps(site)
    return False, None


def connectors_new(cfg=None):
    """For a run that is made now on this site with the config cfg (pool/mkrun.py): (put, on, why). put:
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
    return (has if cfg.get('no_connectors') is None else None,) + connectors(cfg, None, has)


CONNECTORS = 'connectors.json'      # RUN/connectors.json: {"on", "why"}, what connectors() answered when the run started. Only in a run whose switch is on or whose config names the key (lib.say_connectors)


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
        print('site file %s: ok (%d keys, %d kinds of node, digest %s)' % (s.path, len(KEYS), len(s.kinds), s.digest[:12]))
    else:
        sys.exit(__doc__)
