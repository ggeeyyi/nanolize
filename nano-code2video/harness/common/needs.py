# Copyright (c) 2026 NVIDIA CORPORATION & AFFILIATES. All rights reserved.
# SPDX-License-Identifier: Apache-2.0

"""What a run needs of the model tools, and what a session is given of a login.

The model tools are the Codex CLI and Claude Code (siteconf.TOOLS). Which of them a run uses is its models mode
(siteconf.models_mode: the key `models` of the run's config, else `models.mode` of the site file, else `both`):

  both     what every run needed before the modes existed: both programs and both logins, whatever the other keys
           of its config say (a run with `no_codex` reads the Codex login and has the Codex package in its sandbox
           all the same). Nothing here changes that: the programs go their old way and do not ask this module.
  codex    every session the run starts is a Codex session: on every seat of every scene of a film, for the
           authors, the judges, a fix, a revision, the homes a run gets later and the probe of a hold. Nothing of
           Claude Code is needed, looked for or shown to a session: no program, no login file, no site key.
  claude   the mirror: nothing of the Codex CLI.

of() says it as data, program() and login() look at one tool on this machine, missing() names what a start
would fail on and what to do about it, effort_notes() and shell_note() are lines for the check. The check before a start (tools/launch.sh POOL check), the program that
makes a run (pool/mkrun.py), the node agent and the hold of an account ask here, so that a tool the run does not
use is asked for nowhere. refusals() names the older keys of a config that say something else about the tools
than its mode does (`no_codex`, `authors`, a seat named for the other tool where that is not the seat's default,
a config handed on with another mode): such a run is not made. no_effect() names the keys that are allowed and
do nothing in the mode, notes() what a person should know about a mode on this site, hidden() whether a session
can see a path of this machine.

The login. It is the file the official CLI wrote when the person logged in to a subscription (`codex login`;
`claude auth login`): the site file names it (`logins.codex`, `logins.claude`), there is no other key and no API
key anywhere. login() reads of it only what says whether it is there, what kind it is and how long it lasts;
it returns no token and no part of one. codex_copy() and claude_copy() are what a session of a run with one tool
gets of it: the named fields of the subscription's tokens (CODEX_KEPT, CLAUDE_KEPT) with the refresh token
blanked, so a session can use the login and can never renew or change it, and nothing else that the file may
hold (a stored API key, the logins of other services, a field a vendor adds later). A login that is an API key is no login here: a run on it would be paid by the token, and the modes
exist for a person who has a subscription and nothing else. The kind of a login is read from the login file, never
asked of the CLI in the person's shell: there a variable like ANTHROPIC_API_KEY can stand before the login, and
the CLI then answers for the variable. No session of a run sees such a variable (the sandbox clears its
environment, node/box.sh); shell_keys() names the ones that are set, for the check to say that they are not used.

Standard library and siteconf only: the check and the node's programs import it before anything else works."""
import base64
import json
import os
import time

import siteconf

TOOLS = siteconf.TOOLS
NAME = {'codex': 'Codex CLI', 'claude': 'Claude Code'}
LOG_IN = {'codex': 'codex login', 'claude': 'claude auth login'}       # what a person types to log in to a subscription
# Minutes a login must still last when a run is made or a pool is checked: what pool/mkrun.py asks of the Codex
# login (homes.login: eight hours) and tools/launch.sh POOL check of the Claude login (one hour) today. The two
# numbers are those programs' own (node/homes.py `if left < 8:`, tools/launch.sh `left >= 8` and `left >= 60`);
# tests/more/port_pm3_needs.py reads them there and fails when one of the places moves without the other.
LASTS = {'codex': 480.0, 'claude': 60.0}
# The words a Codex session may have as `model_reasoning_effort`. In a run with `models`: "codex" the seats that
# judge and review get `review_effort` there, a key whose words were Claude's until now; a word the model does not
# take would make every such seat fail at its start, so it is refused before the run is made (refusals()).
# The list belongs to the model, not to the CLI. It was read from the program's own catalog (`codex debug models`,
# "supported_reasoning_levels") and is kept here as a table: the catalog is a megabyte of JSON that changes with
# the CLI, and no program reads it while a run is made.
#   cli, model   the CLI version and the model the words were read for
#   words        accepted for `review_effort` (the catalog's `persistent` is no effort of a seat: refused, as every other word)
#   started      the words real sessions were started with where the table was read; for the others effort_notes() says so
CODEX_EFFORTS = dict(cli='0.177.4', model='gpt-6.3-astra', words=('low', 'medium', 'high', 'xhigh', 'max', 'ultra'),
                     started=('low', 'medium', 'high', 'ultra'))
# Variables with which a shell turns a CLI away from the login of a subscription, to an API that is paid by the
# token or to another service. No program of the tree reads them. No session sees them, and that is so because
# the sandbox clears the environment and hands on a short list of names (node/box.sh), not because of this list:
# the list is not complete and only feeds a notice (shell_note). ELSEWHERE: the variables with which a shell's CLI
# keeps its login in another folder; a run reads the login file the site names, wherever the shell points.
PAID = {'codex': ('OPENAI_API_KEY', 'CODEX_API_KEY', 'OPENAI_BASE_URL'),
        'claude': ('ANTHROPIC_API_KEY', 'ANTHROPIC_AUTH_TOKEN', 'ANTHROPIC_BASE_URL', 'CLAUDE_CODE_USE_BEDROCK', 'CLAUDE_CODE_USE_VERTEX',
                   'CLAUDE_CODE_OAUTH_TOKEN', 'CLAUDE_CODE_USE_FOUNDRY', 'AWS_BEARER_TOKEN_BEDROCK')}
ELSEWHERE = {'codex': ('CODEX_HOME',), 'claude': ('CLAUDE_CONFIG_DIR',)}
# What a copy of a login keeps (codex_copy, claude_copy): these fields and no other. A field a vendor adds to its
# login file is not copied until it is named here.
CODEX_KEPT = ('id_token', 'access_token', 'account_id')        # of `tokens` in auth.json; `refresh_token` is written as ''
CLAUDE_KEPT = ('accessToken', 'expiresAt', 'scopes', 'subscriptionType', 'rateLimitTier')      # of `claudeAiOauth`; `refreshToken` is written as ''
# What no program here can see or stop: said in this one sentence wherever the limits of a run on a subscription are told.
EXTRA_USAGE = ('if paid extra usage or credits are switched on for the account at the vendor, a subscription that would refuse work goes '
               'on and is billed there: nothing in this harness sees or stops that; look at the settings of the account')

# Config keys whose VALUE is the name of a seat, `codex` or `claude` (docs/CONFIG.md): (the default of the key as
# the program that reads it has it; None: the program takes `claude` in a run with `fable`, else `codex`), and
# whether the name `claude` counts only in a run with `fable`. In a run with one tool a seat keeps its name and is
# sat by the tool of the run; a config that NAMES the other tool where that is not the default asks for something
# the run cannot give, and is refused (refusals). The ninth such key, `authors`, has its own rule there.
#   show_model, editor_model   drivers/film.py, its defaults         revise_model   filmwork/revfilm.py
#   hero_second                sched.py, its defaults; versions.py   gfx_model, archive_model   lanework/lanerun.py
#   closure_seat               checks/closure.py                     plan_readers (a list)      checks/animatic.py readers()
# The table of lib.SEAT_KEYS. tests/more/port_pm3_needs.py takes the names from the table of docs/CONFIG.md,
# reads each default where the tree defines it, and holds this table equal to lib's in a tree that has both.
SEAT_KEYS = dict(show_model=('codex', True), editor_model=('claude', True), revise_model=('codex', True),
                 hero_second=('claude', True), gfx_model=('codex', False), archive_model=('codex', False),
                 closure_seat=(None, True), plan_readers=(None, True))
# Config keys that act on the sessions of one tool only: in a run of the other tool they are allowed and do
# nothing (no_effect). For `claude` also what pool/mkrun.py was told about the Codex homes (MKRUN_NO_EFFECT).
# lib.CLAUDE_KEYS and lib.CODEX_KEYS (traced in the code by the part of the seats); not traced here.
NO_EFFECT = {'codex': ('claude_effort', 'claude_topup', 'claude_cache_5m', 'judge_inline', 'judge_max_px'),
             'claude': ('topup', 'pool', 'home_reserve')}
MKRUN_NO_EFFECT = {'codex': (), 'claude': ('--hi', '--med', '--ult', '--effort', '--med-effort', '--model')}
STORED_KEY = ('the login file also holds a stored API key (`OPENAI_API_KEY`): a session of a run with one model tool is not given it; '
              'a session of a run of both tools gets the whole file, as always, and which of the two the CLI then uses is the CLI\'s choice')


def tools(mode):
    """The tools a run with this models mode starts sessions of: both for `both`, the one it names otherwise."""
    if mode not in siteconf.MODES:
        raise ValueError('no models mode: %r' % (mode,))
    return TOOLS if mode == siteconf.MODES[0] else (mode,)


def of(mode=None, cfg=None, site=None):
    """What a run needs of the model tools. mode: its models mode; None: the one of the run whose config is cfg
    (cfg None: of the site). Answers a dict:
      mode      the models mode
      tools     the tools whose sessions the run starts (the probe of a hold and the copies of a login included)
      unused    the tools of which nothing is needed, read or shown to a session
      keys      the site keys of the tools it uses
      programs  {tool: the path the site names for its program}
      logins    {tool: the login file the site names}
      models    {tool: the model the site names}
      lasts     {tool: minutes the login must still last at a start}
    For `both` it lists both tools, as every run needed them before the modes existed."""
    site = site or siteconf.site()
    mode = siteconf.models_mode(cfg) if mode is None else mode
    used = tools(mode)
    return dict(mode=mode, tools=used, unused=tuple(t for t in TOOLS if t not in used),
                keys=tuple(k for t in used for k in siteconf.TOOL_KEYS[t]),
                programs={t: {'codex': site.codex_package, 'claude': site.claude}[t] for t in used},
                logins={t: {'codex': site.codex_login, 'claude': site.claude_login}[t] for t in used},
                models={t: {'codex': site.codex_model, 'claude': site.claude_model}[t] for t in used},
                lasts={t: LASTS[t] for t in used})


def _handed(cfg, path='', fable=True):
    """A config and every config it hands on (a key that ends in `_cfg` and holds a dict), at any depth:
    (the path of the config with a dot at its end, '' for the config itself; the dict; whether `fable` is on there).
    `fable` is the one the run that GETS the config has, as the programs put a scene's config together
    (drivers/film.py: the scene run's own config, then the film's `scene_cfg`, then for a graphic scene the film's
    `graphic_cfg`; a film never hands its own `fable` on, lib.models_cfg): the `fable` the config itself names;
    for a `graphic_cfg` that names none, the one of the `scene_cfg` beside it; else on, as in a run that says
    nothing (sched.py). Never the `fable` of the config above. (A scene run's own config.json is not in the
    config asked about here: a `fable` written there is not seen.)"""
    yield path, cfg, bool(cfg.get('fable', fable))
    for k, v in cfg.items():
        if k.endswith('_cfg') and isinstance(v, dict):
            beside = cfg.get('scene_cfg') if k == 'graphic_cfg' else None
            yield from _handed(v, path + k + '.', beside.get('fable', True) if isinstance(beside, dict) else True)


def refusals(cfg, mode=None):
    """The sentences that refuse a config whose models mode and whose other keys about the tools contradict each
    other; [] when they agree. mode: the models mode of the run; None: siteconf.models_mode(cfg), which itself
    refuses a run that asks for a tool its site does not have.
      claude + `no_codex`: false     refused (true says the same thing twice and is accepted)
      codex + `no_codex`: true       refused
      codex + `authors`: "claude"    refused (with claude it is implied and accepted)
      codex + `review_effort`: a word that is not one of CODEX_EFFORTS['words']    refused
      a key of SEAT_KEYS that names the other tool where that is not the key's default    refused (each entry of
                                     the list `plan_readers` by the same rule). The default written out is the
                                     name of a seat and is accepted: `hero_second`: "claude" in `codex`
      a config the run hands on (a key that ends in `_cfg`: `scene_cfg`, `graphic_cfg`), at any depth: it is held
                                     to the same rules, and a `models` there that names another mode than the
                                     run's is refused: one run, one mode. The default of `closure_seat` and of
                                     `plan_readers` there goes by the `fable` of the scene that gets the config
                                     (_handed), not by the film's
    `fable`: false keeps its meaning in every mode. In a run of `both` the other keys mean what they always
    meant, and one thing is refused: a config handed on that names a mode of its own. Every key is said with
    its whole path (`scene_cfg.graphic_cfg.models`)."""
    cfg = cfg if isinstance(cfg, dict) else {}
    mode = siteconf.models_mode(cfg) if mode is None else mode
    both = mode == siteconf.MODES[0]
    other = None if both else [x for x in TOOLS if x != mode][0]
    said = ('`models` is "%s"' % mode if cfg.get('models') is not None else
            'the run uses both model tools' if both else 'the site has `models.mode`: "%s"' % mode)
    out = []
    for sub, c, fable in _handed(cfg):
        key = lambda k: '`%s%s`' % (sub, k)      # noqa: E731
        if sub and c.get('models') is not None and c['models'] != mode:
            out.append('%s and %s is %s: a run hands its own mode on; leave %s out' % (said, key('models'), json.dumps(c['models']), key('models')))
        if both:
            continue
        if mode == 'claude' and 'no_codex' in c and not c['no_codex']:
            out.append('%s and %s is false: a run without Codex sessions cannot say that; leave %s out, or make the run with '
                       '`models`: "both"' % (said, key('no_codex'), key('no_codex')))
        if mode == 'codex' and c.get('no_codex'):
            out.append('%s and %s is true: the two contradict each other, every session of this run is a Codex session; leave %s '
                       'out, or make the run with `models`: "claude"' % (said, key('no_codex'), key('no_codex')))
        if mode == 'codex' and c.get('authors') == 'claude':
            out.append('%s and %s is "claude": no Claude session may write in this mode; leave %s out, or make the run with '
                       '`models`: "both"' % (said, key('authors'), key('authors')))
        if mode == 'codex' and c.get('review_effort') and c['review_effort'] not in CODEX_EFFORTS['words']:
            out.append('%s and %s is %s: in this mode the seats that judge and review are Codex sessions and get that word as their '
                       'effort, and a Codex session takes %s; write one of them, or leave %s out (those seats then run at "high")'
                       % (said, key('review_effort'), json.dumps(c['review_effort']),
                          ', '.join('"%s"' % w for w in CODEX_EFFORTS['words']), key('review_effort')))
        for k, (default, _) in SEAT_KEYS.items():
            default = default or ('claude' if fable else 'codex')
            named = c.get(k) if isinstance(c.get(k), list) else [c.get(k)]
            if other in named and other != default:
                out.append('%s and %s names "%s": the default of that seat is "%s", and no %s session is started in this run; leave %s '
                           'out (the seat keeps its default name and is sat by %s), or make the run with `models`: "both"'
                           % (said, key(k), other, default, NAME[other], key(k), NAME[mode]))
    return out


def no_effect(cfg, mode=None):
    """The keys of a config, and of every config it hands on, that are allowed and do nothing in this mode
    (NO_EFFECT), each with its whole path, in the order found; [] for `both`. For a line of a check or a log."""
    cfg = cfg if isinstance(cfg, dict) else {}
    mode = siteconf.models_mode(cfg) if mode is None else mode
    if mode == siteconf.MODES[0]:
        return []
    return [sub + k for sub, c, _ in _handed(cfg) for k in NO_EFFECT[mode] if c.get(k) is not None]


def effort_notes(cfg, mode=None, site=None):
    """Lines for the check about the effort of the review seats in a run with `models`: "codex" ([] in every other
    mode, and when there is nothing to say). One line when `review_effort` (of the config, or of a config it hands
    on) is a word of the catalog that no real session was started with here; one line when the site names another
    Codex model than the one the words were read for."""
    cfg = cfg if isinstance(cfg, dict) else {}
    mode = siteconf.models_mode(cfg) if mode is None else mode
    if mode != 'codex':
        return []
    site = site or siteconf.site()
    t, out = CODEX_EFFORTS, []
    for sub, c, _ in _handed(cfg):
        word = c.get('review_effort')
        if word in t['words'] and word not in t['started']:
            out.append('`%sreview_effort` is "%s": the word is in the catalog of Codex CLI %s for the model %s; no session was started with '
                       'it here' % (sub, word, t['cli'], t['model']))
    if site.codex_model and site.codex_model != t['model']:
        out.append('the effort words of a Codex session (%s) were read for the model %s (Codex CLI %s); the site names %s (`models.codex`), '
                   'which may take fewer' % (', '.join(t['words']), t['model'], t['cli'], site.codex_model))
    return out


def program(tool, site=None):
    """Whether the program of a tool is where the site file says. A dict: tool, name, key (the site key), path,
    found, why (a sentence when it is not found, else '')."""
    site = site or siteconf.site()
    if tool == 'codex':
        key, path = 'tools.codex_package', site.codex_package
        found = bool(path) and any(os.path.isfile(os.path.join(path, d, 'codex')) for d in ('bin', 'codex-path'))
        why = '' if found else ('`%s` of the site file is empty' % key if not path else
                                'there is no folder %s' % path if not os.path.isdir(path) else
                                'the folder %s holds no bin/codex: the key names the platform folder inside the npm package '
                                '(docs/SITE.md)' % path)
    elif tool == 'claude':
        key, path = 'tools.claude', (os.path.realpath(site.claude) if site.claude else '')
        found = bool(path) and os.path.isfile(path)
        why = '' if found else ('`%s` of the site file is empty' % key if not path else 'there is no file %s' % path)
    else:
        raise ValueError('no model tool: %r' % (tool,))
    return dict(tool=tool, name=NAME[tool], key=key, path=path, found=found, why=why)


def _claims(token):
    """The claims of a JWT (the middle part, not the signature), or {} when it is none."""
    try:
        part = token.split('.')[1]
        got = json.loads(base64.urlsafe_b64decode(part + '=' * (-len(part) % 4)))
        return got if isinstance(got, dict) else {}
    except (AttributeError, IndexError, ValueError, TypeError):
        return {}


def _read(path):
    """(the content of a login file, '') or (None, why it cannot be used). Nothing of the content is in the reason."""
    if not path:
        return None, 'the site file names no login file'
    try:
        with open(path) as f:
            got = json.load(f)
    except OSError as e:
        return None, ('there is no file %s' % path) if isinstance(e, FileNotFoundError) else 'the file %s cannot be read (%s)' % (path, type(e).__name__)
    except ValueError:
        return None, 'the file %s is not JSON' % path
    if not isinstance(got, dict):
        return None, 'the file %s does not hold one JSON object' % path
    return got, ''


def login(tool, site=None, now=None, need=None):
    """The state of the login of a tool on this machine, with nothing secret in it. need: the minutes it must still
    last to be `enough` (None: what a start asks for, LASTS; a caller that knows how long its run takes asks with
    that, as in login('claude', need=300)). The file alone is read: no CLI is asked and no variable of the shell
    counts. A dict:
      tool, name, key (the site key), path (the login file)
      found      the file is there and is JSON
      logged_in  it holds the login of a subscription (an access token with an end)
      kind       'subscription', 'api key' (a login that is paid by the token: not used here) or None
      plan       what the login calls its plan, when it says so (a word like `pro`), else None
      minutes    how long the access token still lasts (None when there is none); hours = minutes / 60
      enough     it lasts as long as was asked for (need)
      why        '' when all is well, else one sentence that says what is wrong
      fix        '' or what to do about it
      stored_key the file of a subscription's login also holds a stored API key (Codex; told by the name of the
                 field, STORED_KEY is the sentence about it)
    Only the two fields that say when the token ends and what the plan is are read from inside a token."""
    site = site or siteconf.site()
    now = time.time() if now is None else now
    if tool not in TOOLS:
        raise ValueError('no model tool: %r' % (tool,))
    need = LASTS[tool] if need is None else float(need)
    key = 'logins.' + tool
    path = site.codex_login if tool == 'codex' else site.claude_login
    out = dict(tool=tool, name=NAME[tool], key=key, path=path, found=False, logged_in=False, kind=None, plan=None, minutes=None, enough=False,
               stored_key=False, why='', fix='log in on this machine with `%s` (the login of a subscription), then start again' % LOG_IN[tool])
    got, why = _read(path)
    if got is None:
        out['why'] = why
        if tool == 'codex' and path and not os.path.exists(path):
            out['fix'] += '. If the CLI is logged in and the file is not there, it keeps the login in the keyring of the desktop: '\
                          'a session cannot be given that; let it keep the login in a file'
        return out
    out['found'] = True
    end = None
    if tool == 'codex':
        tok = got.get('tokens') if isinstance(got.get('tokens'), dict) else {}
        claims = _claims(tok.get('access_token'))
        try:
            end = float(claims['exp']) if claims.get('exp') else None
        except (TypeError, ValueError, OverflowError):  # an end that is no number, or too large for one, is no end, as for a Claude login below
            end = None
        if end is not None:
            auth = claims.get('https://api.openai.com/auth')
            plan = auth.get('chatgpt_plan_type') if isinstance(auth, dict) else None
            out['plan'] = plan if isinstance(plan, str) else None
            out['stored_key'] = bool(got.get('OPENAI_API_KEY'))
        elif got.get('OPENAI_API_KEY'):
            out.update(kind='api key', why='the login in %s is an API key, not the login of a subscription: a run on it would be paid '
                                           'by the token, and no run uses it' % path)
            return out
    else:
        o = got.get('claudeAiOauth') if isinstance(got.get('claudeAiOauth'), dict) else {}
        try:
            end = float(o['expiresAt']) / 1000 if o.get('accessToken') else None
        except (KeyError, TypeError, ValueError, OverflowError):
            end = None
        out['plan'] = o.get('subscriptionType') if isinstance(o.get('subscriptionType'), str) else None
    if end is None:
        out['why'] = 'the file %s holds no login of a subscription (no access token with an end)' % path
        return out
    out.update(logged_in=True, kind='subscription', minutes=(end - now) / 60)
    out['enough'] = out['minutes'] >= need
    if out['enough']:
        out['fix'] = ''
    else:
        out['why'] = ('the login ended %.0f minutes ago' % -out['minutes'] if out['minutes'] <= 0 else
                      'the login lasts %.1f more hours and a start asks for %g' % (out['minutes'] / 60, round(need / 60, 1)))
        out['fix'] = 'renew it: start the CLI once on this machine (`%s`; it renews its own login), or log in again with `%s`' % (tool, LOG_IN[tool])
    return out


def missing(mode=None, cfg=None, site=None, now=None, need=None):
    """What a run with this models mode needs and this machine does not have, one sentence each, with what to do;
    [] when nothing is missing. Only the tools of the mode are looked at (of()). need: the minutes every login of
    the mode must still last (None: LASTS)."""
    site = site or siteconf.site()
    out = []
    for tool in of(mode, cfg, site)['tools']:
        p, l = program(tool, site), login(tool, site, now, need)
        if not p['found']:
            out.append('%s is not found: %s. Install it and name it in `%s` of the site file %s' % (p['name'], p['why'], p['key'], site.path))
        if not (l['logged_in'] and l['enough']):
            out.append('the login of %s (`%s` of the site file) cannot be used: %s. To do: %s' % (l['name'], l['key'], l['why'], l['fix']))
    return out


def shell_keys(env=None):
    """The names, never the values, of the variables of PAID that are set in this shell (env: another environment
    to look at), sorted. They are not used: the kind of a login is read from its file (login()), and the sandbox of
    a session clears its environment, so no session of any run sees them."""
    env = os.environ if env is None else env
    return sorted(v for names in PAID.values() for v in names if env.get(v))


def shell_note(env=None):
    """One line for the check before a start when such a variable is set, '' when none is."""
    names = shell_keys(env)
    if not names:
        return ''
    return ('%s %s set in this shell and %s not used: a run uses the login of a subscription that the site file names, and no session '
            'sees a variable of this shell (the sandbox clears its environment)'
            % (', '.join(names), 'is' if len(names) == 1 else 'are', 'is' if len(names) == 1 else 'are'))


def codex_copy(auth):
    """What a Codex session of a run with one tool gets of the Codex login (the content of auth.json): the tokens of
    the subscription (CODEX_KEPT) with the refresh token blanked, and when they were last renewed. A stored API
    key and every other field, of the file and of `tokens`, are left out, so a session cannot turn to a paid key:
    there is none in its home. None when the file holds no tokens (an API key login, or none)."""
    tok = auth.get('tokens') if isinstance(auth, dict) else None
    if not isinstance(tok, dict) or not tok.get('access_token'):
        return None
    out = dict(OPENAI_API_KEY=None, tokens=dict({k: tok[k] for k in CODEX_KEPT if k in tok}, refresh_token=''))
    if 'last_refresh' in auth:
        out['last_refresh'] = auth['last_refresh']
    return out


def claude_copy(cred):
    """What a Claude session of a run with one tool gets of the Claude login (the content of .credentials.json):
    the login of the subscription (CLAUDE_KEPT) with the refresh token blanked, no other field of it (the end of
    the refresh token among them) and no other entry of the file (it may hold the logins of other services). None
    when the file holds no such login."""
    o = cred.get('claudeAiOauth') if isinstance(cred, dict) else None
    if not isinstance(o, dict) or not o.get('accessToken'):
        return None
    return dict(claudeAiOauth=dict({k: o[k] for k in CLAUDE_KEPT if k in o}, refreshToken=''))



def notes(mode=None, cfg=None, site=None):
    """What a person should know about a run with one model tool on this site, one line each; [] for `both` and
    when there is nothing to say. Facts, no refusals: the sandbox starts all the same.
      claude   the sandbox program (`tools.bwrap`) is a file of the Codex package here: a machine without the
               Codex CLI names the bubblewrap of the system there
      claude   `rg` is on a session's PATH only where the system has one: on a site of both it is the Codex
               package's"""
    site = site or siteconf.site()
    mode = siteconf.models_mode(cfg) if mode is None else mode
    out = []
    if mode == 'claude':
        if '/codex' in site.bwrap.replace(os.sep, '/').lower():
            out.append('`tools.bwrap` of the site file names a file of the Codex package (%s): the sandbox of a Claude session is started '
                       'with it. On a machine without the Codex CLI name the bubblewrap of the system there (`command -v bwrap`)' % site.bwrap)
        out.append('a session of this mode has `rg` only where the system has one (/usr/local/bin, /usr/bin, /bin): the one of a site with '
                   'both tools is a file of the Codex package, which a Claude session is not shown')
    return out


def hidden_roots(site=None):
    """The folders of this machine that no session sees: the sandbox puts an empty folder in the place of each
    (node/box.sh: /tmp, /var/tmp, /home, every `box.hide` of the site file that is there, the real home, and
    /run/munge where a machine has it). Resolved, without doubles, in that order."""
    site = site or siteconf.site()
    roots = ['/tmp', '/var/tmp', '/home'] + [h for h in site.hide if os.path.exists(h)] + ([site.home] if site.home and os.path.isdir(site.home) else [])
    roots += ['/run/munge'] if os.path.isdir('/run/munge') else []
    return list(dict.fromkeys(os.path.realpath(r) for r in roots))


def hidden(path, site=None):
    """Whether a session cannot see the file or folder at this path of the machine: it lies in or below a folder
    the sandbox hides (hidden_roots). The path is resolved first, so a link into a hidden place is hidden and a
    link out of one is not. What a session is shown of a hidden place (its own home, the CLI, Blender) it is shown
    under /home/c2v, at another path. Read from the site file; the proof is a look from inside the sandbox."""
    real = os.path.realpath(os.path.expanduser(str(path)))
    return any(real == r or real.startswith(r.rstrip('/') + '/') for r in hidden_roots(site))
