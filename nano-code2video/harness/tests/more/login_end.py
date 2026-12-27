# Copyright (c) 2026 NVIDIA CORPORATION & AFFILIATES. All rights reserved.
# SPDX-License-Identifier: Apache-2.0

"""A login whose end is no number, or too large for one, is no login, and saying so never ends a program
(common/needs.py, login()).

The access token of a Codex login says when it ends (`exp`). A file whose `exp` is a word or a list is not the
login of a subscription. needs.login() says so with the sentence it has for a file without such a login, as it
does for a Claude login whose `expiresAt` is no number; it raises nothing. The same for an end written as a whole
number too large for a number of the machine. The programs that ask it are the check
of a pool whose site chose a backend or a models mode (pool/precheck.py, first) and the making of a run with one
model tool (needs.missing: pool/mkrun.py, pool/morehomes.py).

Every site file and every login file here is made up, in a fresh folder: no real login is read and no model
session is started. The rows:
  Ew  Codex, `exp` is a word, a list, an object: no error; the file is found, it is no login, and the sentence is
      the one of a file without a login of a subscription; nothing of the token is in the answer
  Ec  Claude, `expiresAt` is a word, a list, an object: the same sentence, word for word but for the path
  Ek  Codex, the same three files with a stored API key beside the token: the answer is the one of a file that
      holds an API key and no token with an end
  El  an end too large for a number of the machine (a whole number of 400 digits): Codex `exp`, Claude
      `expiresAt`, and Codex `exp` with a stored API key beside the token: no error; the answers of Ew, Ec and Ek;
      needs.missing('codex') gives its sentence and no error
  En  numbers as before: `exp` as a whole number, a number with a fraction and a number written as text is the end
      of a login (the minutes are right); 0, nothing and no `exp` at all are no end; an end in the past is said
  Ep  the two ways a program reaches the line: the first lines of the check on a site of `models.mode` codex hold
      one NOT OK line for the Codex login with that sentence; needs.missing('codex') gives sentences and no error
  Ex  PLANT, in a copy of the program's text that this test loads as a module of its own: the Codex side no longer
      catches a wrong `exp`. Row Ew on that copy ends with the error for the word and for the list, and the large
      number of row El with its own
  Eo  PLANTS, one for each side, in copies of the same kind: the side catches what it caught before this row and
      not a number that is too large. The large end then ends the call with the error; the word, the list and the
      object are answered as before"""
import base64
import json
import os
import shutil
import sys
import tempfile
import time
import types
from pathlib import Path

tree = Path(sys.argv[1]).resolve()
sys.path.insert(0, str(tree))
import c2vtree  # noqa: E402,F401
sys.path.insert(0, str(tree / 'tests' / 'more'))
import siteconf  # noqa: E402
import needs  # noqa: E402
import _site_made  # noqa: E402

tmp = Path(tempfile.mkdtemp(prefix='login_end-'))
NOW = time.time()
SECRETS = ['MADE-UP-ACCESS', 'MADE-UP-REFRESH', 'sk-made-up-key', 'MADE-UP-CLAUDE-ACCESS']
NO_LOGIN = 'the file %s holds no login of a subscription (no access token with an end)'
WRONG = dict(word='soon', list=[1], object=dict(at=1))
LARGE = 10 ** 399                                   # a whole number that JSON carries and no number of the machine holds


def jwt(claims):
    """A made-up token of the shape header.claims.signature."""
    b = lambda o: base64.urlsafe_b64encode(json.dumps(o).encode()).decode().rstrip('=')
    return '%s.%s.%s' % (b(dict(alg='none')), b(claims), 'MADE-UP-ACCESS')


def codex(key=None, **claims):
    return dict(OPENAI_API_KEY=key, tokens=dict(access_token=jwt(dict({'https://api.openai.com/auth': dict(chatgpt_plan_type='made-plan')}, **claims)),
                                                refresh_token='MADE-UP-REFRESH', account_id='made-account-id'))


def claude(end):
    return dict(claudeAiOauth=dict(accessToken='MADE-UP-CLAUDE-ACCESS', expiresAt=end, subscriptionType='made-max'))


p, site = _site_made.write(tmp / 'site', siteconf.KINDS)
site['models']['mode'] = 'codex'
p.write_text(json.dumps(site, indent=1))
os.environ[siteconf.ENV] = str(p)
SITE = siteconf.site()
CODEX, CLAUDE = Path(SITE.codex_login), Path(site['logins']['claude'])


def asked(tool, content, module=needs):
    """needs.login() for a made-up login file with this content: (the answer, '') or (None, the error's kind)."""
    f = CODEX if tool == 'codex' else CLAUDE
    f.write_text(json.dumps(content))
    try:
        if tool == 'codex':
            return module.login('codex', SITE, now=NOW), ''
        return module.login('claude', types.SimpleNamespace(codex_login=str(CODEX), claude_login=str(CLAUDE)), now=NOW), ''
    except Exception as e:
        return None, type(e).__name__


def row_w(module=needs):
    """Row Ew: {kind of wrong end: what was wrong with the answer, '' when it is as it must be}."""
    out = {}
    for name, value in WRONG.items():
        got, err = asked('codex', codex(exp=value), module)
        out[name] = err or ('' if got['found'] and not got['logged_in'] and got['kind'] is None and got['why'] == NO_LOGIN % CODEX
                            and not any(s in json.dumps(got) for s in SECRETS) else 'the answer is %s' % {k: got[k] for k in ('found', 'logged_in', 'kind', 'why')})
    return out


def case(name, ok, what):
    n[0] += 1
    if not ok:
        bad.append(name)
    print('  %-3s %s  %s' % (name, 'ok    ' if ok else 'FAILED', what.replace(str(tmp), 'TMP')[:800]))


bad, n = [], [0]
w = row_w()
case('Ew', not any(w.values()), 'a Codex login whose `exp` is %s: for each no error, the file is found and is no login, and the sentence is %r; not so: %s' % (
    ', '.join('a%s %s' % ('n' if k == 'object' else '', k) for k in WRONG), NO_LOGIN % 'PATH', '; '.join('%s: %s' % kv for kv in w.items() if kv[1]) or 'none'))

c = {name: asked('claude', claude(value)) for name, value in WRONG.items()}
same = [name for name, (got, err) in c.items() if not err and got['why'] == NO_LOGIN % CLAUDE and not got['logged_in'] and got['found']]
case('Ec', sorted(same) == sorted(WRONG), 'a Claude login whose `expiresAt` is the same three: the same sentence, word for word but for the path, for %d of %d (%s)' % (
    len(same), len(WRONG), '; '.join('%s: %s' % (k, err or got['why']) for k, (got, err) in c.items() if k not in same) or 'all'))

k = {name: asked('codex', codex(key='sk-made-up-key', exp=value)) for name, value in WRONG.items()}
none = asked('codex', dict(codex(key='sk-made-up-key'), tokens=dict(access_token=jwt(dict(sub='made-up')))))[0]
keyed = [name for name, (got, err) in k.items() if not err and (got['kind'], got['logged_in'], got['stored_key'], got['why']) == ('api key', False, False, none['why'])
         and not any(s in json.dumps(got) for s in SECRETS)]
case('Ek', none['kind'] == 'api key' and 'is an API key' in none['why'] and sorted(keyed) == sorted(WRONG),
     'the same three Codex files with a stored API key beside the token: the answer of a file that holds an API key and no token with an end (%r...), for %d of %d (%s)' % (
         none['why'].replace(str(CODEX), 'PATH')[:46], len(keyed), len(WRONG), '; '.join('%s: %s' % (name, err or got['why']) for name, (got, err) in k.items() if name not in keyed) or 'all'))

big = dict(codex=asked('codex', codex(exp=LARGE)), claude=asked('claude', claude(LARGE)), keyed=asked('codex', codex(key='sk-made-up-key', exp=LARGE)))
CODEX.write_text(json.dumps(codex(exp=LARGE)))
try:
    big_missing, err = needs.missing('codex', site=SITE), ''
except Exception as e:
    big_missing, err = [], type(e).__name__
plain = {side: not e and g['found'] and not g['logged_in'] and g['kind'] is None and g['why'] == NO_LOGIN % f and not any(s in json.dumps(g) for s in SECRETS)
         for side, f, (g, e) in (('codex', CODEX, big['codex']), ('claude', CLAUDE, big['claude']))}
g, e = big['keyed']
plain['keyed'] = not e and (g['kind'], g['logged_in'], g['stored_key'], g['why']) == ('api key', False, False, none['why']) and not any(s in json.dumps(g) for s in SECRETS)
case('El', all(plain.values()) and not err and any(NO_LOGIN % CODEX in s for s in big_missing),
     'an end that is a whole number of %d digits: a Codex `exp`, a Claude `expiresAt` and a Codex `exp` beside a stored API key are answered as a word is (rows Ew, Ec, Ek) '
     'and nothing is raised; not so: %s. needs.missing(\'codex\') gives %d sentence(s), one with the sentence: %s%s' % (
         len(str(LARGE)), '; '.join('%s: %s' % (side, big[side][1] or {k: big[side][0][k] for k in ('found', 'logged_in', 'kind', 'why')}) for side, ok in plain.items() if not ok) or 'none',
         len(big_missing), any(NO_LOGIN % CODEX in s for s in big_missing), '; ' + err if err else ''))

good = {name: asked('codex', codex(exp=value))[0] for name, value in (('whole', int(NOW) + 7200), ('fraction', NOW + 7200.5), ('text', str(int(NOW) + 7200)))}
no_end = {name: asked('codex', content)[0] for name, content in (('zero', codex(exp=0)), ('nothing', codex(exp=None)), ('absent', codex()))}
past = asked('codex', codex(exp=int(NOW) - 600))[0]
case('En', all(g and g['logged_in'] and g['kind'] == 'subscription' and abs(g['minutes'] - 120) < 1 and g['plan'] == 'made-plan' for g in good.values())
     and all(g and not g['logged_in'] and g['why'] == NO_LOGIN % CODEX for g in no_end.values())
     and past['logged_in'] and not past['enough'] and past['why'] == 'the login ended 10 minutes ago',
     'numbers as before: an `exp` two hours ahead as a whole number, with a fraction and as text gives a login of %s minutes; 0, nothing and no `exp` give %s; '
     'an `exp` ten minutes back gives %r' % (sorted({round(g['minutes']) for g in good.values() if g and g['minutes'] is not None}),
                                            sorted({(g['why'] if g else 'NO ANSWER').replace(str(CODEX), 'PATH') for g in no_end.values()}), past['why']))

CODEX.write_text(json.dumps(codex(exp='soon')))
try:
    import precheck  # noqa: E402
    lines = [text for verdict, text in precheck.first(SITE) if verdict == 'NOT OK' and text.startswith(needs.NAME['codex'] + ' login')]
    missing = needs.missing('codex', site=SITE)
    err = ''
except Exception as e:
    lines, missing, err = [], [], '%s: %s' % (type(e).__name__, str(e)[:200])
case('Ep', not err and len(lines) == 1 and NO_LOGIN % CODEX in lines[0] and any(NO_LOGIN % CODEX in s for s in missing),
     'on a site of `models.mode` codex with a Codex login whose `exp` is a word: the first lines of the check hold %d NOT OK line for the Codex login, with the '
     'sentence: %s; needs.missing(\'codex\') gives %d sentence(s), one with it: %s%s' % (
         len(lines), bool(lines) and NO_LOGIN % CODEX in lines[0], len(missing), any(NO_LOGIN % CODEX in s for s in missing), '; ' + err if err else ''))

text = (tree / 'common' / 'needs.py').read_text()
i = text.index("    if tool == 'codex':\n        tok = got.get('tokens')")
k = text.index("got.get('claudeAiOauth')", i)
CLAUSE = dict(codex=('except (TypeError, ValueError, OverflowError):', i, k), claude=('except (KeyError, TypeError, ValueError, OverflowError):', k, len(text)))


def planted(side, clause):
    """common/needs.py as a module of its own in which the handler of this side reads `clause`; None when the
    handler does not stand once in that side of login()."""
    was, a, b = CLAUSE[side]
    j = text.find(was, a, b)
    if j < 0 or text.find(was, j + 1, b) >= 0:
        return None
    m = types.ModuleType('needs_planted')
    m.__file__ = str(tree / 'common' / 'needs.py')
    exec(compile(text[:j] + clause + text[j + len(was):], m.__file__, 'exec'), m.__dict__)
    return m


m = planted('codex', 'except ZeroDivisionError:')
seen = dict(row_w(m), large=asked('codex', codex(exp=LARGE), m)[1]) if m else {}
case('Ex', seen == dict(word='ValueError', list='TypeError', object='TypeError', large='OverflowError'),
     'a plant in a copy of the program\'s text (the Codex side does not catch a wrong `exp`): row Ew on it, and the large number of row El, end with %s' % (
         ', '.join('%s: %s' % kv for kv in seen.items()) if m else 'NOT MADE: the place of the plant is not in the Codex side of login()'))

mc, ml = planted('codex', 'except (TypeError, ValueError):'), planted('claude', 'except (KeyError, TypeError, ValueError):')
oc = dict(row_w(mc), large=asked('codex', codex(exp=LARGE), mc)[1]) if mc else {}
ol = dict({name: asked('claude', claude(value), ml)[1] for name, value in WRONG.items()}, large=asked('claude', claude(LARGE), ml)[1]) if ml else {}
case('Eo', oc == dict(word='', list='', object='', large='OverflowError') and ol == dict(word='', list='', object='', large='OverflowError'),
     'two plants in copies of the program\'s text (a side catches what it caught before and not a number that is too large): on the Codex side the large `exp` ends with %s '
     'and the three others are answered (%s); on the Claude side the large `expiresAt` ends with %s and the three others are answered (%s)' % (
         oc.get('large', 'NOT MADE') or 'no error', not any(oc.get(q, 'x') for q in WRONG), ol.get('large', 'NOT MADE') or 'no error', not any(ol.get(q, 'x') for q in WRONG)))
shutil.rmtree(tmp, ignore_errors=True)
assert not bad, 'login_end: %d of %d rows FAILED: %s' % (len(bad), n[0], ' '.join(bad))
print('login_end ok: %d rows; a login whose end is no number, or too large for one, is no login, on both sides, and no program ends for it' % n[0])
