#!/usr/bin/env python3
# Copyright (c) 2026 NVIDIA CORPORATION & AFFILIATES. All rights reserved.
# SPDX-License-Identifier: Apache-2.0

"""Make one run folder in a pool and register it, so that the pool's nodes start working on it.

    mkrun.py POOL NAME [--config JSON] [--hi 80] [--med 400] [--effort high] [--script sched.py] [--no-auth] [--hold]
                       [--allow-unknown] [--prepared] [--profile base|film]

  POOL/NAME/config.json     the run's configuration (see CFG in sched.py or film.py)
  POOL/NAME/homes/.seed     what the run's session homes are made from (homes.py): one copy of the login, the
                            settings of each pool, and how many homes each pool may make: --hi for production
                            sessions (effort as given: high, xhigh, ...), --med for review sessions (effort medium, or --med-effort)
  POOL/NAME/sched.json      which scheduler program runs it; any node of the pool starts it
  POOL/runs.txt             the run is appended (unless --hold: then append it yourself when it should start)
Each session gets a home of its own (its CODEX_HOME) at the moment it is made: a copy of the Codex login
(site file: `logins.codex`) with the refresh token blanked: a session can never rotate the real login. The node agent blanks
the copy as soon as the session has ended. --no-auth makes empty homes (plumbing tests with stand-in sessions).
--prepared makes every home in advance, as POOL/NAME/homes/hi/NNN and homes/med/NNN (the way of the first
installs: 4,980 small files for 160 + 1,500 homes, minutes on a busy filesystem; without it a run is a dozen
files). Light enough for the login node: it only writes small files.
A config key that no program of this install reads is refused (a misspelt key would do nothing, and nobody would
notice): the keys are listed in docs/CONFIG.md, found by configref.py. --allow-unknown lets such a key through.
Defaults are not copied into config.json: the run is pinned to its programs, so the defaults in them are part
of the pin, and config.json holds only what this run sets differently."""
import argparse
import json
import os
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))  # the install root: c2vtree.py and the folders it answers for
import c2vtree  # noqa: E402,F401  (the modules in the group folders of the install are found from here on)
import configref  # noqa: E402
import homes  # noqa: E402
import profiles  # noqa: E402
import fileio  # noqa: E402
import release  # noqa: E402
import siteconf  # noqa: E402

a = argparse.ArgumentParser()
a.add_argument('pool'); a.add_argument('name'); a.add_argument('--config', default='{}')
# A scene of the default shape (3 shots, 2 candidates, about 13 packages) took 40-43 hi and 82-88 med homes in one pass, and
# a redo from 4-shots takes 21 hi and 82 med again (measured on the scenes of pool p1). The advisory seats add up to about 90
# med per pass of the shot stages (shadow judges, close looks, control twins). The defaults cover one pass and one redo;
# morehomes.py adds homes to a run that needs more, and a run that has none left waits (sched.py), it does not fail.
a.add_argument('--hi', type=int, default=80); a.add_argument('--med', type=int, default=400)
a.add_argument('--ult', type=int, default=0, help='a third pool, homes/ult, with effort ultra')
a.add_argument('--effort', default='high'); a.add_argument('--model', default=siteconf.site().codex_model)
a.add_argument('--med-effort', default='medium', help='effort of the review sessions (homes/med)')
a.add_argument('--script', default='sched.py'); a.add_argument('--no-auth', action='store_true'); a.add_argument('--hold', action='store_true')
a.add_argument('--check-config', action='store_true', help='check the settings and exit before making a run')
a.add_argument('--profile', choices=('base', 'film'), help='use these defaults before the explicit settings (docs/PROFILES.md)')
a.add_argument('--allow-unknown', action='store_true')
a.add_argument('--prepared', action='store_true', help='make every home in advance (homes/POOL/NNN) instead of when a session takes one')
o = a.parse_args()
pool = Path(o.pool).resolve()
run = pool / o.name
if (run / 'sched.json').exists():
    sys.exit('%s exists already' % run)
if os.path.lexists(run / siteconf.MADE):            # a stamp.json this command did not write would be the stamp of the run it makes (a run of both tools writes none over it): refused before anything is made
    sys.exit('%s holds a %s and no sched.json: it is not a run, and mkrun.py leaves no stamp it did not write; remove the folder or choose another name' % (run, siteconf.MADE))
cfg = json.loads(o.config)
if not isinstance(cfg, dict):
    sys.exit('--config must be a JSON object')
try:
    profile, cfg = profiles.expand(cfg, o.script, o.profile)
except (ValueError, OverflowError) as exc:
    sys.exit('invalid config: %s' % exc)
made = siteconf.stamp(cfg)                          # the backend and the models mode this run is made with: facts of the run from here on (siteconf.made). A mode the site does not know ends here, before anything is made
switch = siteconf.connectors_new(cfg)[0]            # the connector switch: what the site file names for the runs made here, None where the config names the key itself or the site names nothing. A value that is not true or false ends here, before anything is made
handed = lambda c: any(isinstance(v, dict) and (v.get('models') is not None or handed(v)) for k, v in c.items() if k.endswith('_cfg'))      # noqa: E731  a config this one hands on (scene_cfg, graphic_cfg, at any depth) names a models mode of its own
if made.get('models', siteconf.MODES[0]) != siteconf.MODES[0] or handed(cfg):      # a run of one tool, or a run that hands on a mode: a config whose keys contradict the mode is refused here, before anything is made (the table is needs.refusals). Every other run of both tools asks nothing and imports nothing
    import needs  # noqa: E402
    refused = needs.refusals(cfg, made.get('models', siteconf.MODES[0]))
    if refused:
        sys.exit('invalid config: %s' % refused[0])
if made:                                            # a run that gets a stamp: a supply that lives may have kept "no stamp" for an earlier run of this name (lib.names_held)
    import lib  # noqa: E402
    if str(run) in lib.names_held(pool):
        sys.exit('%s: %s names this run already, and a run that gets a stamp (%s) does not take the name of an earlier run of its pool; choose another name'
                 % (run, pool / 'runs.txt', json.dumps(made, sort_keys=True)))
known = configref.known()
unknown = sorted(set(cfg) - known) + sorted('%s.%s' % (sub, k) for sub in cfg if sub.endswith('_cfg') and isinstance(cfg[sub], dict)
                                            for k in set(cfg[sub]) - known)      # scene_cfg, graphic_cfg: configs handed on to other runs
if unknown and not o.allow_unknown:
    sys.exit('config keys that no program of this install reads: %s (see docs/CONFIG.md; --allow-unknown lets them through)' % ', '.join(unknown))
import closure
import versions
try:
    versions.number(cfg)
    closure.validate(cfg)
    for key in ('scene_cfg', 'graphic_cfg'):
        if isinstance(cfg.get(key), dict):
            versions.number(cfg[key])
            closure.validate(cfg[key])
except (ValueError, OverflowError) as exc:
    sys.exit('invalid config: %s' % exc)
import qcheck  # noqa: E402
try:                                                # config qc_act and its bounds: a value written wrongly is refused here, not run as "off"
    qcheck.validate(cfg)
    for key in ('scene_cfg', 'graphic_cfg'):
        if isinstance(cfg.get(key), dict):
            qcheck.validate(cfg[key])
except ValueError as exc:
    sys.exit('invalid config: %s' % exc)
if made.get('models', siteconf.MODES[0]) != siteconf.MODES[0] and hasattr(profiles, 'models'):      # a run of one tool: the preflight is told which (profiles.models, with the rules of such a run; a tree without them has nobody to tell). A run of both tools tells nothing
    profiles.models(made['models'])
try:
    check = profiles.preflight(cfg, o.script, profile)
except (ValueError, OverflowError, TypeError) as exc:
    sys.exit('invalid config: %s' % exc)
if check:
    print('\n'.join(profiles.lines(check)))
here = None
if siteconf.site().backend != 'slurm':
    # One local machine (node/machine.py). What it cannot do is said now, and the run is not left waiting for it:
    # no task can have more GPUs at once than the site file names, and frame seconds that are to be stretched need
    # the measured speed. Nothing is measured here (the check of the pool and the local job do that). A pool that
    # was not measured yet can still be given its run: the run takes the pool's facts when its scheduler starts,
    # which is after the local job has measured.
    import machine  # noqa: E402
    named = len(machine.wanted(siteconf.site().flat)['gpus'])
    for where, part in [('', cfg)] + [(key + '.', cfg[key]) for key in ('scene_cfg', 'graphic_cfg') if isinstance(cfg.get(key), dict)]:
        asks = part.get('pilot_probe_gpu', 1)
        if isinstance(asks, int) and asks > named:
            sys.exit('invalid config: `%spilot_probe_gpu` asks for %d GPUs at once for one task, and this machine has %d for the harness '
                     '(`local.gpus` of the site file)' % (where, asks, named))
    here = machine.read(pool)
    if here is not None:
        machine.stretched({}, here)
if o.check_config:
    sys.exit(0)
mode = siteconf.models_mode(cfg)                    # `both` unless the config or the site says less; a run that asks for more than its site has stops here
one = None if o.no_auth or mode == siteconf.MODES[0] else mode
if one:
    # A run with one model tool. Only what it will start is asked for, and what is missing is named before anything
    # is made. Its homes hold no login: the node gives a session the login when it starts and takes it back when it
    # ends (hold.session_login, agent.py). So no login is read here, as with --no-auth: a run of Claude sessions,
    # which takes no home, gets empty ones, and a Codex home is made with its settings and `{}` where the copy
    # would be (below).
    import needs  # noqa: E402  (asked by a run with one model tool alone: loaded here, not at the top)
    if needs.missing(one):
        sys.exit('the run cannot start (models: %s): %s' % (one, '; '.join(needs.missing(one))))
    o.no_auth = True
auth = None
if not o.no_auth:
    auth = homes.login()
if one == 'codex':
    auth = {}
for d in ('q/todo', 'q/run', 'q/done', 'q/agents', 'homes/hi', 'homes/med'):
    (run / d).mkdir(parents=True, exist_ok=True)
if here is not None:                                # a run of one local machine keeps the facts of the machine it was made on
    machine.write(run, here)

login = None if auth is None else json.dumps(auth).encode()
want = dict(hi=(o.hi, o.effort), med=(o.med, o.med_effort), ult=(o.ult, 'ultra'))
if made.get('models') == 'codex':                   # a run of Codex sessions only: the seats named `claude` take homes too, so each pool may make twice the number asked for (homes.for_mode)
    want = {name: (homes.for_mode(n, 'codex'), effort) for name, (n, effort) in want.items()}
    print('models mode codex: every seat takes a home, so the pools may make %d + %d homes (%d + %d were asked for)' % (want['hi'][0], want['med'][0], o.hi, o.med))
if o.prepared:
    for name, (n, effort) in want.items():
        for i in range(1, n + 1):
            homes.write_home(run / 'homes' / name / ('%03d' % i), login, homes.TOML % (o.model, effort))
else:                                               # a home is made when a session takes it (homes.py)
    homes.seed(run, login, {name: homes.TOML % (o.model, effort) for name, (n, effort) in want.items()},
               {name: n for name, (n, effort) in want.items() if n or name != 'ult'})
release.pin(run, cfg, o.script)
if check:
    fileio.write_json_sorted(run / 'preflight.json', check)
if made:                                            # {} for slurm and both: such a run has no stamp.json, as every run before the two choices
    fileio.write_json_sorted(run / siteconf.MADE, made)
if made.get('models', siteconf.MODES[0]) != siteconf.MODES[0] and cfg.get('models') is None:      # a run of one tool whose mode came from the site file (its config does not name one: the key left out, or null, as the reader takes it, siteconf.models_mode): its config names the mode too, as the config of a film's scene and of a second version does. A start holds config and stamp against each other (lib.stamp_checks), so such a run does not start as a run of both when its stamp is gone
    cfg = dict(cfg, models=made['models'])
if made.get('backend', siteconf.BACKENDS[0]) != siteconf.BACKENDS[0] and cfg.get('backend') is None:      # a run made by another backend than slurm: its config names that backend too, the witness of what the stamp says (siteconf.backend_held). A start holds the two against each other (lib.stamp_checks), so such a run does not start as a run of slurm when its stamp is gone or changed
    cfg = dict(cfg, backend=made['backend'])
if switch is not None:                              # the site's `models.no_connectors` becomes a fact of the run: written into its config, so a later change of the site file does not reach it
    cfg = dict(cfg, no_connectors=switch)
(run / 'config.json').write_text(json.dumps(cfg, indent=1))
(run / 'sched.json').write_text(json.dumps(dict(script=o.script)))
if not o.hold:
    with open(pool / 'runs.txt', 'a') as f:
        f.write(str(run) + '\n')
print('run %s: %d + %d homes%s, effort %s, script %s%s' % (run, o.hi, o.med, '' if auth else ' (empty)', o.effort, o.script, ' (not registered yet)' if o.hold else ''))
if one:
    print('run %s: models %s: %s' % (run, one, 'no home holds a login; a session gets the login of the subscription when it starts and loses it when it ends'
                                     if one == 'codex' else 'its sessions take no home; a session gets the login of the subscription when it starts'))
