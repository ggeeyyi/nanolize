#!/bin/bash
# Copyright (c) 2026 NVIDIA CORPORATION & AFFILIATES. All rights reserved.
# SPDX-License-Identifier: Apache-2.0

# Run a command on a compute node inside an isolated view of the machine (one session or one code task):
#   real /dev (GPU) and network (the model API); every real home under /home, the account's real home wherever it
#   is and the shared filesystems of the site file (box.hide) are hidden; the session's home is /home/c2v, with only
#     ~/work    <- WORKDIR (read-write)
#     ~/.codex and ~/.claude <- this session's own home folder SESSION_HOME (read-write): the CODEX_HOME of a Codex
#                  session, the config folder of a Claude session. It is a folder of the pool made for this session;
#                  nothing a session writes can reach the user's real home.
#     ~/blender <- Blender 4.5 LTS (read-only)   ~/codex  <- Codex CLI package (read-only)
#     ~/bin/claude <- Claude Code binary (read-only)   ~/bin/ffmpeg <- static ffmpeg (read-only)
#     ~/kit     <- helper files (read-only)      ~/.cache, ~/.nv <- caches (read-write, in the pool)
#     ~/assets  <- external CC0 / public-domain material (read-only), if the library folder exists
#   The Codex plug-in cache and download cache (33 MB per session, fetched anew by every session) are kept in memory,
#   not on disk: a few thousand judge sessions would otherwise leave 100 GB behind.
#   BOX_RO="SRC:REL [SRC:REL ...]" adds read-only views of other folders at ~/work/REL
#   BOX_KIT=DIR shows DIR as ~/kit in place of the default kit (an arm of an experiment that gets fewer tools)
#   BOX_ASSETS=DIR shows DIR as ~/assets in place of the default library; an empty folder hides the library
#   --tools=codex|claude, given before WORKDIR, shows the one model tool the task's run was made with and nothing of
#   the other (the caller gives it for a task of such a run; a site with one tool shows that one whatever is
#   given). No variable of the caller's shell says which tools are shown.
#   FORCE_PROMPT_CACHING_5M is passed through when the node agent sets it: a Claude session that is one short call
#   writes its prompt cache at the five-minute price (ask.py, short_call)
#   C2V_ASSETS_ALLOWED is passed through when the node agent sets it: the run's config has `assets`, so the scene's
#   code may take from ~/assets (agent.py, leaves)
# usage: box.sh WORKDIR SESSION_HOME CACHE_DIR CMD [ARGS...]     (CUDA_VISIBLE_DEVICES is passed through)
set -euo pipefail
unset SITE_BACKEND          # the backend is the site file's to say (siteconf.py sh, below, prints it only when the site chose one): a variable of the caller is no input
HERE=$(dirname "$(dirname "$(readlink -f "$0")")")      # the install root: this script is in its folder node/
unset SITE_MODELS BOX_TOOLS                             # which model tools are shown: the site file and --tools say it, never the caller's shell
SITE=$(python3 "$HERE/siteconf.py" sh) || exit 78      # this cluster's paths, from the site file (docs/SITE.md)
eval "$SITE"
PKG=$SITE_CODEX_PKG
CL=$(readlink -f "$SITE_CLAUDE" 2>/dev/null || true)
TOOLS=both; case "${1:-}" in --tools=*) TOOLS=${1#--tools=}; shift ;; esac      # (the run of this task was made with one model tool)
W=$(readlink -f "$1"); CH=$(readlink -f "$2"); CA=$(readlink -f "$3"); shift 3
mkdir -p "$CA/cache" "$CA/nv"
B=/home/c2v
args=(--ro-bind / / --dev-bind /dev /dev --proc /proc --tmpfs /tmp --tmpfs /var/tmp
  --tmpfs /home --tmpfs "$B")
for a in ${SITE_ALIASES[@]+"${SITE_ALIASES[@]}"}; do args+=(--symlink "$B" "$a"); done      # box.aliases: earlier names of this home
for h in ${SITE_HIDE[@]+"${SITE_HIDE[@]}"}; do if [ -e "$h" ]; then args+=(--tmpfs "$h"); fi; done      # box.hide of the site file
# The real home (`home` of the site file) is hidden wherever it is: under /home it already is, and so it is below a
# folder hidden just above; anywhere else an empty folder is put in its place. The session never sees the logins.
RH=$(readlink -f "$SITE_HOME" 2>/dev/null || true)
for h in /home ${SITE_HIDE[@]+"${SITE_HIDE[@]}"}; do case "$RH/" in "${h%/}"/*) RH= ;; esac; done
if [ -n "$RH" ] && [ "$RH" != / ] && [ -d "$RH" ]; then args+=(--tmpfs "$RH"); fi
# Which model tools the sandbox shows. Both, as it always did, unless the site has one tool only (`models.mode` of
# the site file) or the caller says that the run of this task was made with one only (--tools=codex|claude).
# With one tool nothing of the other is there: not its program, not the folder of its login, not its variables. A
# site with one tool cannot be widened by --tools. Nothing here is read from the caller's environment.
if [ "${SITE_MODELS:-both}" != both ]; then TOOLS=$SITE_MODELS; fi
case "$TOOLS" in both|codex|claude) ;; *) echo "box: --tools must be both, codex or claude (found $TOOLS)" >&2; exit 78 ;; esac
if [ "$TOOLS" = both ]; then
args+=(--bind "$W" "$B/work" --bind "$CH" "$B/.codex" --bind "$CH" "$B/.claude"
  --tmpfs "$B/.codex/plugins" --tmpfs "$B/.codex/cache"
  --bind "$CA/cache" "$B/.cache" --bind "$CA/nv" "$B/.nv"
  --ro-bind "$SITE_BLENDER" "$B/blender" --ro-bind "$PKG" "$B/codex" --ro-bind "$(readlink -f "${BOX_KIT:-$HERE/kit}")" "$B/kit")
elif [ "$TOOLS" = codex ]; then
  CL=                                               # ... the Claude binary is not shown, also where the machine has one
  args+=(--bind "$W" "$B/work" --bind "$CH" "$B/.codex" --tmpfs "$B/.codex/plugins" --tmpfs "$B/.codex/cache"
    --bind "$CA/cache" "$B/.cache" --bind "$CA/nv" "$B/.nv"
    --ro-bind "$SITE_BLENDER" "$B/blender" --ro-bind "$PKG" "$B/codex" --ro-bind "$(readlink -f "${BOX_KIT:-$HERE/kit}")" "$B/kit")
else                                                # claude: no Codex package, which need not be on the machine at all
  args+=(--bind "$W" "$B/work" --bind "$CH" "$B/.claude"
    --bind "$CA/cache" "$B/.cache" --bind "$CA/nv" "$B/.nv"
    --ro-bind "$SITE_BLENDER" "$B/blender" --ro-bind "$(readlink -f "${BOX_KIT:-$HERE/kit}")" "$B/kit")
fi
FF=$SITE_FFMPEG
args+=(--dir "$B/bin")
# ~/assets <- the library of external CC0 and public-domain material (HDRIs, texture sets, maps), read-only
AS=$(readlink -f "${BOX_ASSETS:-$HERE/../../assets}" 2>/dev/null || true)
if [ -n "$AS" ] && [ -d "$AS" ]; then args+=(--ro-bind "$AS" "$B/assets"); fi
[ -f "$FF" ] && args+=(--ro-bind "$FF" "$B/bin/ffmpeg")
if [ -n "$CL" ] && [ -f "$CL" ]; then args+=(--ro-bind "$CL" "$B/bin/claude"); fi
# A proof task may write only its own queue. Worker heartbeats and the pull code are read-only.
if [ -n "${BOX_PROOF:-}" ]; then
  args+=(--bind "$BOX_PROOF/queue" "$B/proof/queue" --ro-bind "$BOX_PROOF/workers" "$B/proof/workers"
         --ro-bind "$HERE/common/fq.py" "$B/proof/fq.py" --ro-bind "$HERE/common/farmprice.py" "$B/proof/farmprice.py"
         --ro-bind "$HERE/common/farmfit.py" "$B/proof/farmfit.py")      # fq.py asks farmfit.py whether a chunk fits
fi
for pair in ${BOX_RO:-}; do
  src=$(readlink -f "${pair%%:*}"); rel=${pair#*:}
  mkdir -p "$W/$rel"
  args+=(--ro-bind "$src" "$B/work/$rel")
done
args+=(--unshare-pid --unshare-ipc --die-with-parent --chdir "$B/work"
  --clearenv --setenv HOME "$B" --setenv USER c2v --setenv LANG C.UTF-8 --setenv TERM dumb
  --setenv PATH "$B/codex/bin:$B/codex/codex-path:$B/bin:$B/blender:$B/kit:/usr/local/bin:/usr/bin:/bin"
  --setenv CLAUDE_CONFIG_DIR "$B/.claude" --setenv DISABLE_AUTOUPDATER 1
  --setenv CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC 1 --setenv PYTHONDONTWRITEBYTECODE 1)
case "$TOOLS" in           # one tool: the variables and the path of the other are not set
  codex) args+=(--unsetenv CLAUDE_CONFIG_DIR --unsetenv DISABLE_AUTOUPDATER --unsetenv CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC) ;;
  claude) args+=(--setenv PATH "$B/bin:$B/blender:$B/kit:/usr/local/bin:/usr/bin:/bin") ;;
esac
[ -z "${BOX_PROOF:-}" ] || args+=(--setenv BOX_PROOF "$B/proof")
[ -d /run/munge ] && args+=(--tmpfs /run/munge)          # no job submissions from inside
# The backend `local` (the site key `backend`): one machine has no job whose device list fences the cards, so the
# sandbox does. Of the GPUs the task has only the device files of those that CUDA_VISIBLE_DEVICES names by UUID
# (node/agent.py gives a task its cards so on `local`): a new /dev is laid over the one above, with the usual
# devices, the driver's own files and these cards. A value that is no UUID (-1, nothing, an index) names no card
# here, and the task has none. A machine without the driver's folder (a test without GPUs) is left as it is.
# The rule and the driver's paths are node/machine.py's (fence): one more process, on `local` only. When it fails the
# task is not started: a sandbox of `local` never begins with the /dev above, which shows every card.
if [ "${SITE_BACKEND:-}" = local ]; then
  FENCE=$(python3 -B -c 'import sys; sys.path.insert(0, sys.argv[1]); import c2vtree, machine; print("\n".join(machine.fence(sys.argv[2])))' "$HERE" "${CUDA_VISIBLE_DEVICES:-}") || {
    echo "box: the fence of the GPUs' device files could not be made (node/machine.py, fence): the task is not started" >&2; exit 78; }
  if [ -n "$FENCE" ]; then while IFS= read -r a; do args+=("$a"); done <<< "$FENCE"; fi
fi
for v in CUDA_VISIBLE_DEVICES http_proxy https_proxy no_proxy HTTP_PROXY HTTPS_PROXY NO_PROXY PILOT_FAKE PILOT_FAKE_SLEEP FORCE_PROMPT_CACHING_5M C2V_ASSETS_ALLOWED; do
  [ -n "${!v:-}" ] && args+=(--setenv "$v" "${!v}")
done
[ -z "${C2V_NO_CONNECTORS:-}" ] || [ "$(readlink -f -- "$C2V_NO_CONNECTORS" 2>/dev/null || true)" != "$CH" ] || args+=(--setenv ENABLE_CLAUDEAI_MCP_SERVERS false)      # the connector switch: handed in only by the harness's own mark, and the mark names the session it is for: the session home this script was given, resolved here as that argument is resolved above (one resolver for both, so the two cannot differ by a link, a relative path or a slash). The node agent sets the mark for a Claude task of a run whose switch is on (siteconf.connectors). The value handed in is the fixed `false`. A variable named ENABLE_CLAUDEAI_MCP_SERVERS in the environment of whoever started the caller is never read here, and a mark that is not this home (inherited from a shell, or of another session) does nothing
exec "$SITE_BWRAP" "${args[@]}" "$@"
