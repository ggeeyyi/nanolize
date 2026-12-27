#!/usr/bin/env python3
# Copyright (c) 2026 NVIDIA CORPORATION & AFFILIATES. All rights reserved.
# SPDX-License-Identifier: Apache-2.0

"""Make or refresh the config folder of one Claude (Fable) session of the harness.

  node/mkchome.py HOME_DIR [--min-minutes 45]

The folder gets a copy of the Claude login (site file: `logins.claude`) with the refresh token blanked, so a
session can never rotate the user's real login, and nothing else of the user's setup (no settings, hooks, skills,
memory or history). Inside the sandbox the folder is mounted at ~/.claude. The access token it keeps is short
lived (hours), so the copy is made when the session starts, not when the run is prepared. Prints nothing secret.
With the option --tokens-only after HOME_DIR (the node gives it for a session of a run with one model tool, the probe
for a site with one: a word of the command line, and no variable of the caller's shell says it) the copy holds the
login of the subscription and no other entry of the file (needs.claude_copy); a file with `claudeAiOauth` that is
no such login is refused (exit code 4).
Exit code 3: the real login's access token expires too soon for a session of that length."""
import argparse
import json
import os
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))  # the install root: c2vtree.py and the folders it answers for
import c2vtree  # noqa: E402,F401
import siteconf  # noqa: E402

p = argparse.ArgumentParser()
p.add_argument('home')
p.add_argument('--min-minutes', type=float, default=45)
p.add_argument('--tokens-only', action='store_true')
a = p.parse_args()
src = Path(siteconf.site().claude_login)
cred = json.loads(src.read_text())
o = cred['claudeAiOauth']
left = (o['expiresAt'] / 1000 - time.time()) / 60
if left < a.min_minutes:
    print('claude login: access token valid for %.0f more minutes, need %.0f' % (left, a.min_minutes))
    sys.exit(3)
o['refreshToken'] = ''
o.pop('refreshTokenExpiresAt', None)
if a.tokens_only:
    import needs  # noqa: E402  (asked for a session of a run with one model tool alone: loaded here, not at the top)
    cred = needs.claude_copy(cred)
    if cred is None:
        print('claude login: the file holds no login of a subscription')
        sys.exit(4)
home = Path(a.home)
home.mkdir(parents=True, exist_ok=True)
os.chmod(home, 0o700)
fd = os.open(home / '.credentials.json', os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
os.write(fd, json.dumps(cred).encode())
os.close(fd)
cfg = home / '.claude.json'
if not cfg.exists():
    cfg.write_text(json.dumps(dict(hasCompletedOnboarding=True, autoUpdates=False)))
print('%s: claude login copied, access token valid for %.0f minutes' % (home, left))
