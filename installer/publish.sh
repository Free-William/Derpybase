#!/bin/sh
# derpy publish, for a sandbox with no derpy in it (Codex in Docker): run it inside your git clone.
#   sh /work/.derpy/publish.sh --from codex NAME [--title "PR title"] [--base master] [--body-file notes.md]
# It only writes a request into the workspace (publish-outbox/NAME/: request.csv, changes.bundle, changes.patch,
# body.md). The five-minute check, outside any sandbox, pushes it to this agent's own branch (push-rules.csv)
# and updates its open PR or opens a draft pull request, never to master. No rule or no GitHub sign-in: the patch goes to
# Process/handoffs with a "needs a pusher" line on the bus.
set -e
# a clone made by another user (a sandbox) is "dubious ownership" to git: trust this one, for this run only
export GIT_CONFIG_COUNT=1 GIT_CONFIG_KEY_0=safe.directory GIT_CONFIG_VALUE_0="*"
from=""; name=""; title=""; base="master"; bodyf=""
while [ $# -gt 0 ]; do
  case "$1" in
    --from) from="$2"; shift 2 ;;
    --title|--pr) title="$2"; shift 2 ;;
    --base) base="$2"; shift 2 ;;
    --body-file) bodyf="$2"; shift 2 ;;
    *) name="$1"; shift ;;
  esac
done
if [ -z "$from" ] || [ -z "$name" ]; then
  echo "usage: publish.sh --from AGENT NAME [--title T] [--base master] [--body-file F]" >&2; exit 2
fi
case "$name$from$base" in *[!A-Za-z0-9._/-]*) echo "NAME, AGENT and --base: letters, digits, . _ - / only" >&2; exit 2 ;; esac
case "$name" in */*|.*) echo "NAME: one word, no / and no leading dot" >&2; exit 2 ;; esac
# Canonical L1 git ref check (CG-01): matches installer/mirror.py:ref_ok() across every segment
for v in "$name" "$from" "$base"; do
  case "$v" in
    ""|-*|.*|_*|/*|*..*|*//*|*/|*.|*./*|*/.*|*/-*|*/_*|*.[Ll][Oo][Cc][Kk]|*.[Ll][Oo][Cc][Kk]/*)
      echo "NAME, AGENT and --base: invalid ref/name (CG-01)" >&2; exit 2 ;;
  esac
done
[ -n "$title" ] || title="$name"
here="$(cd "$(dirname "$0")" && pwd)"
outbox="$(cd "$here/.." && pwd)/publish-outbox"
mirror="$here/repo-mirror.git"
tmp="$outbox/.$name.tmp"
rm -rf "$tmp"; mkdir -p "$tmp"
if [ -d "$mirror" ]; then
  git fetch -q --no-tags "$mirror" "+refs/heads/$base:refs/remotes/origin/$base" 2>/dev/null \
    || { [ -f "$here/mirror.py" ] && (python3 "$here/mirror.py" fetch "$base" --remote origin >/dev/null 2>&1 || python "$here/mirror.py" fetch "$base" --remote origin >/dev/null 2>&1); } \
    || git fetch -q origin "$base" 2>/dev/null || true
else
  git fetch -q origin "$base" 2>/dev/null || true
fi
shallow="$(git rev-parse --is-shallow-repository 2>/dev/null || echo false)"
# A shallow clone with no base at all (the mirror and origin couldn't supply it) would otherwise fall back to a root
# patch of its cut-off tip, which re-adds every file the base already has (PR 997 review, codex on derpy): queue
# nothing, keep the commits, and say how to recover.
if [ "$shallow" = "true" ] && ! git rev-parse -q --verify "origin/$base" >/dev/null; then
  rm -rf "$tmp"
  echo "not queued: this is a shallow clone and $base couldn't be fetched, so its patch would re-add the base's files." >&2
  echo "Your commits are safe here. Run: python3 $here/mirror.py fetch $base --remote origin, then git fetch --unshallow, and publish again." >&2
  exit 3
fi
if git rev-parse -q --verify "origin/$base" >/dev/null; then range="origin/$base..HEAD"; else range="HEAD"; fi
# A shallow clone (mirror.py clone --depth 1, disk-caps.csv clone_each) has a cut-off root: until the branch and the
# base share history, the patch would add every file of that root again and `git am` on the base fails (PR 997
# review). Deepen from the mirror (or origin) until they meet; if they never do, keep the work here and say so.
if [ "$range" != "HEAD" ] && [ "$shallow" = "true" ]; then
  if [ -d "$mirror" ]; then src="$mirror"; else src="origin"; fi
  n=0
  while ! git merge-base "origin/$base" HEAD >/dev/null 2>&1; do
    n=$((n + 1))
    if [ "$n" -le 6 ]; then git fetch -q --no-tags --deepen=64 "$src" "+refs/heads/$base:refs/remotes/origin/$base" 2>/dev/null || n=7
    elif [ "$n" -eq 7 ] || [ "$n" -eq 8 ]; then git fetch -q --no-tags --unshallow "$src" "+refs/heads/$base:refs/remotes/origin/$base" 2>/dev/null || true; n=8
    else
      rm -rf "$tmp"
      echo "not queued: this shallow clone shares no history with $base, so its patch would re-add the base's files." >&2
      echo "Your commits are safe here. Run: git fetch --unshallow (from the mirror) and publish again." >&2
      exit 3
    fi
  done
fi
git bundle create -q "$tmp/changes.bundle" "$range" HEAD 2>/dev/null || git bundle create "$tmp/changes.bundle" "$range"
if [ "$range" = "HEAD" ]; then git format-patch -q --stdout --root HEAD > "$tmp/changes.patch"
else git format-patch -q --stdout "$range" > "$tmp/changes.patch"; fi
[ -s "$tmp/changes.patch" ] || { echo "format-patch produced no patch" >&2; exit 1; }
if [ -n "$bodyf" ]; then cp "$bodyf" "$tmp/body.md"; else git log --format='- %s' "$range" > "$tmp/body.md"; fi
q() { printf '"%s"' "$(printf '%s' "$1" | sed 's/"/""/g')"; }
{
  echo "key,value"
  echo "agent,$from"; echo "name,$name"; echo "base,$base"; echo "sha,$(git rev-parse HEAD)"
  echo "title,$(q "$title")"; echo "made_at,$(date -u +%Y-%m-%dT%H:%M:%SZ)"
} > "$tmp/request.csv"
rm -rf "${outbox:?}/$name"; mv "$tmp" "$outbox/$name"
echo "queued $name: the five-minute check pushes it and updates its open PR or opens a draft pull request, then says so on the link"
