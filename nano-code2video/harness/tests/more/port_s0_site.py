# Copyright (c) 2026 NVIDIA CORPORATION & AFFILIATES. All rights reserved.
# SPDX-License-Identifier: Apache-2.0

"""The two choices of a site (`backend`, `models.mode`), the mode of a run and the stamp a run is made with (siteconf.py).

Every site file here is made up, in a fresh folder. No login is read and nothing is started but siteconf.py.

1. Nothing chosen = as before. For the made-up site file without the two keys `siteconf.py sh` prints the names it
   printed before the keys existed, in their order (NAMES below, written out), and neither SITE_BACKEND nor
   SITE_MODELS; the site answers `slurm` and `both`; the stamp of a pool and of a run without `models` is {}. The
   same file with `"backend": "slurm"` and `"models": {"mode": "both"}` written out prints the same lines but the
   two that name the file and its digest, and has the same empty stamp.
2. The values of the two keys. `models.mode` "codex" or "claude": the old names stay, in their order, and
   SITE_BACKEND and SITE_MODELS say both choices (both lines, also when one choice is the old one). A value that is
   none of the listed ones (another word, a number, a list, an object, the word in capitals) is refused with the one
   message, which names the key and the values it may have. The value "local" is never refused as a value: the file
   is accepted and says `local`, or the message names what a local site still lacks and not the key `backend`. A
   key of the group `local` in a file whose backend is not `local` is no site key.
3. The mode of a run (models_mode, stamp): the `models` of its config, else the mode of its site. A run may use
   less than its site has and never more: on a site with one tool, a run that names `both` or the other tool is
   refused, and so is a word that is no mode.
4. made(run), the stamp a run was made with. No file: {}. A stamp: exactly its two fields. A file that says
   `slurm` and `both`: {}, as no file. Anything else that lies there (a field too many, a field missing, a value
   that is no backend or no mode, a list, text that is no JSON, an empty file, a folder, a link to nothing) is a
   ValueError that says "is not the stamp of a run", never {} and never `both`. No site file is read for any of it:
   the cases run in a copy of siteconf.py alone, with no site file anywhere."""
import json
import os
import shlex
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

tree = Path(sys.argv[1]).resolve()
sys.path.insert(0, str(tree))
import c2vtree  # noqa: E402,F401
sys.path.insert(0, str(tree / 'tests' / 'more'))
import siteconf  # noqa: E402
import _site_made  # noqa: E402

tmp = Path(tempfile.mkdtemp(prefix='port_s0_site-'))
good_path, good = _site_made.write(tmp / 'good', siteconf.KINDS)
MSG = 'c2v site settings:'
ENV = {k: v for k, v in os.environ.items() if k != siteconf.ENV}
# What `siteconf.py sh` printed for every site file before the two keys existed (v0.1.0), in this order.
NAMES = ['SITE_FILE', 'SITE_ACCOUNT', 'SITE_CPU_PARTITIONS', 'SITE_JOB_LOGS', 'SITE_BLENDER', 'SITE_PY', 'SITE_GPU_CACHE', 'SITE_FFMPEG',
         'SITE_CODEX_PKG', 'SITE_BWRAP', 'SITE_CLAUDE', 'SITE_HOME', 'SITE_NOTES', 'SITE_CODEX_LOGIN', 'SITE_CLAUDE_LOGIN', 'SITE_CLOCK',
         'SITE_CODEX_MODEL', 'SITE_CLAUDE_MODEL', 'SITE_DIGEST', 'SITE_HIDE', 'SITE_ALIASES']
NEW = ['SITE_BACKEND', 'SITE_MODELS']
assert siteconf.BACKENDS[0] == 'slurm' and siteconf.MODES[0] == 'both', 'the first value of each choice is the one of a file without the key'
assert siteconf.MADE == 'stamp.json'


def run(cmd, site, cwd=None):
    env = dict(ENV)
    if site is not None:
        env[siteconf.ENV] = str(site)
    return subprocess.run([str(c) for c in cmd], capture_output=True, text=True, env=env, cwd=str(cwd or tmp), timeout=120)


def verb(what, site):
    return run([sys.executable, '-B', tree / 'siteconf.py', what], site)


def refused(p, what, *words):
    said = [l for l in p.stderr.split('\n') if l.startswith(MSG)]
    assert p.returncode != 0, '%s: ended with 0; it said: %s' % (what, (p.stdout + p.stderr)[-400:])
    assert len(said) == 1 and 'Traceback' not in p.stderr, '%s: not the one message that begins "%s": %s' % (what, MSG, p.stderr[-600:])
    for w in words:
        assert w in said[0], '%s: the message does not say %r: %s' % (what, w, said[0][:600])
    return said[0]


def variant(name, **keys):
    """The made-up site file with these keys set: 'backend', 'models.mode', 'local.x' (a group is made for a dotted key)."""
    site = json.loads(good_path.read_text())
    for key, value in keys.items():
        group, _, k = key.partition('.')
        if k:
            site.setdefault(group, {})[k] = value
        else:
            site[group] = value
    p = tmp / ('%s.json' % name)
    p.write_text(json.dumps(site, indent=1))
    return p


def shell(site):
    """The lines of `siteconf.py sh` for a site file that is accepted: (names in order, {name: value})."""
    p = verb('sh', site)
    assert p.returncode == 0 and not p.stderr, 'sh: %s' % (p.stdout + p.stderr)[-600:]
    lines = p.stdout.splitlines()
    names = [l.split('=', 1)[0] for l in lines]
    values = {}
    for l in lines:
        got = shlex.split(l.split('=', 1)[1])
        values[l.split('=', 1)[0]] = got[0] if got else ''
    return names, values, lines


ASK = ('import json, sys; sys.path.insert(0, sys.argv[1]); import siteconf; s = siteconf.site(); cfg = json.loads(sys.argv[2]); '
       'print(json.dumps(dict(backend=s.backend, mode=s.models_mode, run=siteconf.models_mode(cfg), stamp=siteconf.stamp(cfg), pool=siteconf.stamp())))')


def ask(site, cfg=None):
    """What the site and a run with this config answer, in a process of its own (a refusal ends the process)."""
    return run([sys.executable, '-B', '-c', ASK, tree, json.dumps(cfg)], site)


def answer(site, cfg=None):
    p = ask(site, cfg)
    assert p.returncode == 0 and not p.stderr, 'asked with %r: %s' % (cfg, (p.stdout + p.stderr)[-600:])
    return json.loads(p.stdout)


# ---------------------------------------------------------------- 1. nothing chosen = as before
names, values, lines = shell(good_path)
assert names == NAMES, 'a site file without the two keys: `sh` prints other names than before\n%s' % ' '.join(names)
got = answer(good_path)
assert got == dict(backend='slurm', mode='both', run='both', stamp={}, pool={}), got
assert answer(good_path, {}) == got and answer(good_path, dict(frames=24)) == got
p = verb('check', good_path)
assert p.returncode == 0 and p.stdout.startswith('site file ') and ': ok (' in p.stdout and not p.stderr, p.stdout + p.stderr
plain = variant('plain', backend='slurm', **{'models.mode': 'both'})
names2, values2, lines2 = shell(plain)
assert names2 == NAMES, 'slurm and both written out: `sh` prints other names than before\n%s' % ' '.join(names2)
moved = {'SITE_FILE', 'SITE_DIGEST'}                 # another file: its path and its digest, and nothing else
assert [l for l in lines2 if l.split('=', 1)[0] not in moved] == [l for l in lines if l.split('=', 1)[0] not in moved]
assert values2['SITE_DIGEST'] != values['SITE_DIGEST'], 'the digest is of the file as written'
assert answer(plain) == got and answer(plain, dict(models='both')) == got
print('1 ok: without the keys, and with slurm and both written out, `sh` prints the %d names of before and the stamp is empty' % len(NAMES))

# ---------------------------------------------------------------- 2. the values of the two keys
for mode in ('codex', 'claude'):
    site = variant('mode_' + mode, **{'models.mode': mode})
    names, values, _ = shell(site)
    assert [n for n in names if n in NAMES] == NAMES and [n for n in names if n in NEW] == NEW, ' '.join(names)
    assert (values['SITE_BACKEND'], values['SITE_MODELS']) == ('slurm', mode), values
    got = answer(site)
    want = dict(backend='slurm', models=mode)
    assert got == dict(backend='slurm', mode=mode, run=mode, stamp=want, pool=want), got
for name, key, value in (('backend_word', 'backend', 'ssh'), ('backend_caps', 'backend', 'Local'), ('backend_number', 'backend', 1),
                         ('backend_list', 'backend', ['local']), ('backend_empty', 'backend', ''),
                         ('mode_word', 'models.mode', 'gpt'), ('mode_caps', 'models.mode', 'Codex'), ('mode_number', 'models.mode', 2),
                         ('mode_list', 'models.mode', ['codex']), ('mode_object', 'models.mode', {'codex': True}), ('mode_empty', 'models.mode', '')):
    site = variant(name, **{key: value})
    for what in ('check', 'sh'):
        refused(verb(what, site), '%s %s' % (name, what), '`%s` must be one of' % key, *('"%s"' % v for v in siteconf.CHOICES[key]))
    assert not verb('sh', site).stdout, '%s: a refused file prints no value' % name
local = variant('local', backend='local')
p = verb('check', local)
if p.returncode == 0:                               # a local site that needs nothing more: it says so in every answer
    names, values, _ = shell(local)
    assert [n for n in names if n in NEW] == NEW and (values['SITE_BACKEND'], values['SITE_MODELS']) == ('local', 'both'), values
    want = dict(backend='local', models='both')
    got = answer(local)
    assert (got['backend'], got['mode'], got['stamp'], got['pool']) == ('local', 'both', want, want), got
else:                                               # a local site needs keys of its own: the message names them, not the value of `backend`
    said = refused(p, 'backend local')
    assert '`backend` must be one of' not in said and '`backend` is no site key' not in said and '`local.' in said, said
for backend in (None, 'slurm'):
    keys = {'local.made_up_key': 1}
    if backend:
        keys['backend'] = backend
    refused(verb('check', variant('local_key_%s' % backend, **keys)), 'a key of the group local, backend %s' % backend, '`local.made_up_key` is no site key')
print('2 ok: the values of `backend` and `models.mode` are read, said in both lines of `sh`, and any other value is refused by name')

# ---------------------------------------------------------------- 3. the mode of a run
assert answer(good_path, dict(models='both'))['stamp'] == {}
for mode in ('codex', 'claude'):
    got = answer(good_path, dict(models=mode))      # a run may use less than its site has
    assert (got['run'], got['stamp'], got['pool']) == (mode, dict(backend='slurm', models=mode), {}), got
for bad in ('gpt', 'Codex', '', 3, ['codex']):
    refused(ask(good_path, dict(models=bad)), 'a run with models %r' % (bad,), 'the config key `models` must be one of')
for has, other in (('codex', 'claude'), ('claude', 'codex')):
    site = tmp / ('mode_%s.json' % has)
    assert answer(site, dict(models=has))['stamp'] == dict(backend='slurm', models=has)
    for more in ('both', other):
        refused(ask(site, dict(models=more)), 'site %s, run %s' % (has, more), '`models`: "%s"' % more, '`models.mode`: "%s"' % has,
                'a run cannot use a tool its site does not have')
print('3 ok: a run has the mode of its config, else of its site; less than the site has is taken, more is refused')

# ---------------------------------------------------------------- 4. made(run): the stamp of a run, with no site file anywhere
alone = tmp / 'alone'
alone.mkdir()
shutil.copy(tree / 'siteconf.py', alone / 'siteconf.py')
CASES = [                                           # name, what lies at RUN/stamp.json, what made() gives ('error': the ValueError)
    ('none', None, {}),
    ('local_codex', '{"backend": "local", "models": "codex"}', dict(backend='local', models='codex')),
    ('slurm_claude', '{"models": "claude", "backend": "slurm"}', dict(backend='slurm', models='claude')),
    ('local_both', '{"backend": "local", "models": "both"}', dict(backend='local', models='both')),
    ('slurm_both', '{"backend": "slurm", "models": "both"}', {}),
    ('one_more', '{"backend": "local", "models": "codex", "claude_cost_usd": 0}', 'error'),
    ('one_more_plain', '{"backend": "slurm", "models": "both", "commit": "x"}', 'error'),
    ('no_models', '{"backend": "local"}', 'error'),
    ('no_backend', '{"models": "codex"}', 'error'),
    ('empty_object', '{}', 'error'),
    ('no_backend_word', '{"backend": "ssh", "models": "codex"}', 'error'),
    ('no_mode_word', '{"backend": "local", "models": "gpt"}', 'error'),
    ('caps', '{"backend": "Local", "models": "codex"}', 'error'),
    ('number', '{"backend": 1, "models": "codex"}', 'error'),
    ('list_value', '{"backend": ["local"], "models": "codex"}', 'error'),
    ('list', '["local", "codex"]', 'error'),
    ('word', '"codex"', 'error'),
    ('null', 'null', 'error'),
    ('cut_off', '{"backend": "local", "mod', 'error'),
    ('empty', '', 'error'),
    ('folder', 'FOLDER', 'error'),
    ('link_to_nothing', 'LINK', 'error'),
]
runs = tmp / 'runs'
for name, text, _ in CASES:
    d = runs / name
    d.mkdir(parents=True)
    if text == 'FOLDER':
        (d / siteconf.MADE).mkdir()
    elif text == 'LINK':
        os.symlink(d / 'not-there', d / siteconf.MADE)
    elif text is not None:
        (d / siteconf.MADE).write_text(text)
MADE = '''
import json, sys
sys.path.insert(0, sys.argv[1])
import siteconf
out = {}
for name in sys.argv[3:]:
    try:
        out[name] = siteconf.made(sys.argv[2] + '/' + name)
    except ValueError as exc:
        out[name] = ['error', type(exc).__name__, str(exc)]
out['not a folder at all'] = siteconf.made(sys.argv[2] + '/there-is-no-such-run')
out['sites read'] = len(siteconf._site)
print(json.dumps(out))
'''
p = run([sys.executable, '-B', '-c', MADE, alone, runs] + [c[0] for c in CASES], None, cwd=alone)
assert p.returncode == 0 and not p.stderr, 'made() with no site file anywhere: %s' % (p.stdout + p.stderr)[-800:]
got = json.loads(p.stdout)
for name, text, want in CASES:
    if want == 'error':
        assert isinstance(got[name], list) and got[name][:2] == ['error', 'ValueError'] and 'is not the stamp of a run' in got[name][2], \
            '%s (%r): not the one error, but %r' % (name, text, got[name])
        assert str(runs / name / siteconf.MADE) in got[name][2], 'the error names the file: %s' % got[name][2]
    else:
        assert got[name] == want, '%s (%r): %r, not %r' % (name, text, got[name], want)
assert got['not a folder at all'] == {} and got['sites read'] == 0, 'no site file is read for the stamp of a run'
refused(run([sys.executable, '-B', '-c', 'import sys; sys.path.insert(0, sys.argv[1]); import siteconf; siteconf.site()', alone], None, cwd=alone),
        'the copy of siteconf.py alone has no site file', 'there is no site file')
for name, text, want in CASES:                      # what mkrun.py writes for a stamp is read back as that stamp, and nothing is written for {}
    if isinstance(want, dict) and want:
        d = runs / (name + '_written')
        d.mkdir()
        (d / siteconf.MADE).write_text(json.dumps(want, indent=1, sort_keys=True))
        assert siteconf.made(d) == want
print('4 ok: made() gives {} or exactly the two fields of a stamp, an error for everything else that lies there, and reads no site file')
shutil.rmtree(tmp, ignore_errors=True)
