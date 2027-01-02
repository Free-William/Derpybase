#!/bin/sh
# SPDX-License-Identifier: Apache-2.0
# DERPYBase installer for macOS and Linux. No admin rights, no preinstalled Python needed.
#
#   curl -fsSL https://raw.githubusercontent.com/Free-William/Derpybase/master/installer/install.sh | sh
#
# Options (after `| sh -s --`):
#   --yes                 take the defaults, ask nothing
#   --quick               Grandma Gate quick mode: at most 2 questions, safe defaults
#   --core                standard library only: skip DuckDB, Arrow, openpyxl and dlt
#   --with postgres       add a private local PostgreSQL (pgserver, Apache-2.0; PostgreSQL License inside)
#   --ref REF             a branch or tag of Free-William/Derpybase (default: master)
#   --source DIR          install from a folder you already have (a clone or an unzipped bundle)
#   --no-open             don't open Derpy Home at the end
# Environment: DERPY_HOME (default ~/.derpybase), DERPY_WORK (default ~/DERPYBase), DERPY_BIN (default ~/.local/bin)
#   DERPY_AUTO_UPDATE=1   let it update itself from GitHub (asked at install; default no)
#   DERPY_WAKE=1          let its five-minute check wake your AI helpers' command lines (asked at install; default no)
#
# What it does, six steps (each step says what it checks):
#   1. uv        uses yours, or downloads Astral's uv (MIT/Apache-2.0) into DERPY_HOME
#   2. Python    a private Python 3.12 in DERPY_HOME (yours is left alone)
#   3. Files     DERPYBase itself into DERPY_HOME/app
#   4. Packages  what you picked, each one licence-checked against modules/data-io/connectors.csv
#   5. derpy     a `derpy` command in DERPY_BIN, and your workspace in DERPY_WORK
#   6. Helpers   AI helper house rules and optional timer check
# Uninstall any time with `derpy uninstall`. Your workspace stays unless you add --everything.
set -eu

REPO="Free-William/Derpybase"
REF="${DERPY_REF:-master}"
DHOME="${DERPY_HOME:-$HOME/.derpybase}"
BIN="${DERPY_BIN:-$HOME/.local/bin}"
WORK="${DERPY_WORK:-$HOME/DERPYBase}"
SOURCE="${DERPY_SOURCE:-}"
YES="${DERPY_YES:-}"
QUICK="${DERPY_QUICK:-}"
OPEN=1
CORE=""
WITH="${DERPY_WITH:-}"
NOPG=""
CHOICES_DONE=""

while [ $# -gt 0 ]; do
  case "$1" in
    --yes|-y) YES=1 ;;
    --quick) QUICK=1 ;;
    --core) CORE=1 ;;
    --with) shift; WITH="$WITH $1" ;;
    --with=*) WITH="$WITH ${1#--with=}" ;;
    --postgres) WITH="$WITH postgres" ;;
    --no-postgres) NOPG=1 ;;
    --ref) shift; REF="$1" ;;
    --ref=*) REF="${1#--ref=}" ;;
    --source) shift; SOURCE="$1" ;;
    --source=*) SOURCE="${1#--source=}" ;;
    --no-open) OPEN="" ;;
    -h|--help) sed -n '2,27p' "$0" 2>/dev/null || true; exit 0 ;;
    *) echo "unknown option: $1" >&2; exit 2 ;;
  esac
  shift
done
WITH="$(printf '%s' "$WITH" | tr ',' ' ')"
# A ref is a branch, tag or commit of $REPO, never a path or an option (AG-P0-7a, audit3): codeload normalises ..
# segments, so --ref ../../other/repo/tar.gz/x would download another repository. Checked before anything runs.
case "$REF" in
  ""|-*|.*|/*|*..*|*//*|*/|*.|*./*|*.[Ll][Oo][Cc][Kk]|*.[Ll][Oo][Cc][Kk]/*|*/.*|*/-*|*/_*|_*|*[!A-Za-z0-9._/-]*)
    echo "--ref: a branch, tag or commit of $REPO (letters, digits, . _ - /; no .., no leading - . or /)" >&2; exit 2 ;;
esac
# These folders are written inside double quotes into the derpy launcher, the .desktop file and your shell's rc,
# so a " $ ` \ or a line break in one would run as code each time derpy starts (AG-P1-13a). Refused up front.
NL='
'
for v in DERPY_HOME:"$DHOME" DERPY_BIN:"$BIN" DERPY_WORK:"$WORK"; do
  case "${v#*:}" in *[\"\$\`\\]*|*"$NL"*)
    echo "${v%%:*}: a folder without \" \$ \` \\ or line breaks, please (it goes into the derpy launcher)" >&2; exit 2 ;;
  esac
done

# An AI agent's shell, or anything without a person at a terminal: ask nothing, and start Derpy Home in the
# background at the end instead of holding this shell open (Habitat 1000, the Grandma Gate).
AGENT="${DERPY_AGENT:-}"
for v in CLAUDECODE CODEX_SANDBOX CODEX_SANDBOX_NETWORK_DISABLED GEMINI_CLI ANTIGRAVITY_AGENT CURSOR_AGENT; do
  eval "[ -n \"\${$v:-}\" ]" && AGENT=1
done
if ! [ -r /dev/tty ] || ! (: </dev/tty) 2>/dev/null; then AGENT=1; fi
[ -n "$AGENT" ] && YES=1

if [ -t 1 ] && [ -z "${NO_COLOR:-}" ]; then
  O="$(printf '\033[38;5;208m')"; G="$(printf '\033[32m')"; R="$(printf '\033[31m')"; B="$(printf '\033[1m')"
  D="$(printf '\033[2m')"; P="$(printf '\033[38;5;99m')"; X="$(printf '\033[0m')"
else O=""; G=""; R=""; B=""; D=""; P=""; X=""; fi

say()  { printf '%s\n' "$*"; }
step() { printf '\n%s%s%s %s\n' "$O$B" "$1" "$X" "$2"; }
ok()   { printf '  %s✓%s %s\n' "$G" "$X" "$*"; }
note() { printf '  %s%s%s\n' "$D" "$*" "$X"; }
die()  { printf '\n  %s✗ %s%s\n' "$R" "$*" "$X" >&2; printf '  %sFix what it says and run me again; it picks up where it stopped. `derpy uninstall`, or deleting %s, undoes it.%s\n' "$D" "$DHOME" "$X" >&2; exit 1; }

# A prompt that works under `curl | sh`, where stdin is the script: read from the terminal instead.
ask() {  # ask "question" default(y/n)
  if [ -n "$YES" ] || ! [ -r /dev/tty ] || ! (: </dev/tty) 2>/dev/null; then [ "$2" = y ]; return; fi
  if [ "$2" = y ]; then hint="Y/n"; else hint="y/N"; fi
  printf '  %s?%s %s [%s] ' "$O" "$X" "$1" "$hint"
  read -r reply </dev/tty || reply=""
  reply="$(printf '%s' "$reply" | tr -d ' \t\r' | tr '[:upper:]' '[:lower:]')"
  case "${reply:-$2}" in y|yes) return 0 ;; *) return 1 ;; esac
}

fetch() {  # fetch URL FILE
  if command -v curl >/dev/null 2>&1; then curl -fsSL --retry 3 "$1" -o "$2"
  elif command -v wget >/dev/null 2>&1; then wget -q -O "$2" "$1"
  else die "this installer needs curl or wget"; fi
}

cat <<EOF
$O      /\\_/\\
     ( ${X}o${O}.${X}O${O} )   ${X}${B}DERPYBase installer${X}
$O      > ${P}^${O} <    ${X}${D}every fact is a row (even the derpy ones)${X}
$O     /|||||\\
$X
  This puts DERPYBase in ${B}$DHOME${X}, your files in ${B}$WORK${X},
  and a ${B}derpy${X} command in $BIN. No admin rights. Nothing leaves your computer
  except the downloads listed below.
EOF

case "$(uname -s)" in
  Darwin) OS=macOS ;; Linux) OS=Linux ;;
  MINGW*|MSYS*|CYGWIN*) die "on Windows, use PowerShell: irm https://raw.githubusercontent.com/$REPO/master/installer/install.ps1 | iex" ;;
  *) OS="$(uname -s)" ;;
esac
note "$OS on $(uname -m)"

# ---------------------------------------------------------------------------------- choices
EXTRAS=""
if [ -z "$CORE" ]; then
  if ask "Add the data tools (DuckDB, Arrow/Parquet, Excel, dlt; about 150 MB)?" y; then EXTRAS="everything"; fi
fi
case " $WITH " in *" postgres "*) EXTRAS="$EXTRAS postgres" ;; *)
  if [ -z "$NOPG" ] && [ -z "$QUICK" ] && [ ! -f "$DHOME/config.json" ] && ask "Add a private local PostgreSQL for the Tableau demo (about 60 MB)?" n; then EXTRAS="$EXTRAS postgres"; fi ;;
esac
for w in $WITH; do case "$w" in postgres|everything) ;; *) die "unknown --with $w (choose: everything, postgres)" ;; esac
  case " $EXTRAS " in *" $w "*) ;; *) EXTRAS="$EXTRAS $w" ;; esac; done
EXTRAS="$(echo $EXTRAS)"
# On a fresh install, defaults are always no/no so ask upfront before downloads (no mid-install ambush).
if [ ! -f "$DHOME/config.json" ]; then
  case "$(printf '%s' "${DERPY_AUTO_UPDATE:-}" | tr '[:upper:]' '[:lower:]')" in 1|y|yes|true) UPD=y ;; 0|n|no|false) UPD=n ;; *)
    if [ -z "$QUICK" ] && ask "Keep DERPYBase up to date by itself? (a check every five minutes; it updates from GitHub every six hours)" n; then UPD=y; else UPD=n; fi ;;
  esac
  case "$(printf '%s' "${DERPY_WAKE:-}" | tr '[:upper:]' '[:lower:]')" in 1|y|yes|true) WAKE=y ;; 0|n|no|false) WAKE=n ;; *)
    if [ -z "$QUICK" ] && ask "Let that check wake your AI helpers' command lines (Claude Code, Codex and others) when there's work for them?" n; then WAKE=y; else WAKE=n; fi ;;
  esac
  CHOICES_DONE=1
fi

mkdir -p "$DHOME" "$BIN" || die "can't create $DHOME or $BIN"
echo "DERPYBase home: derpy uninstall may delete this folder" > "$DHOME/.derpybase-home"

# ---------------------------------------------------------------------------------- 1. uv
step "1." "uv, the Python manager (check: it runs)"
UV_PIN="0.13.17"   # also in install.ps1
export UV_CACHE_DIR="$DHOME/cache" UV_PYTHON_INSTALL_DIR="$DHOME/python" UV_NO_CONFIG=1
UV=""
if command -v uv >/dev/null 2>&1; then UV="$(command -v uv)"; ok "using your uv: $("$UV" --version)"
elif [ -x "$DHOME/bin/uv" ]; then UV="$DHOME/bin/uv"; ok "using DERPYBase's uv: $("$UV" --version)"
else
  note "downloading uv from astral.sh (MIT or Apache-2.0)"
  # pinned: uv 0.14.0 (12-17) can't rename into its cache on WSL 1 (os error 13), which stopped every box install
  tmp="$(mktemp)"; fetch "https://astral.sh/uv/$UV_PIN/install.sh" "$tmp" || die "couldn't download uv (are you online?)"
  env UV_INSTALL_DIR="$DHOME/bin" UV_NO_MODIFY_PATH=1 INSTALLER_NO_MODIFY_PATH=1 sh "$tmp" >/dev/null 2>&1 \
    || die "uv's installer failed"
  rm -f "$tmp"; UV="$DHOME/bin/uv"
  [ -x "$UV" ] || die "uv didn't land in $DHOME/bin"
  ok "$("$UV" --version)"
fi

# ---------------------------------------------------------------------------------- 2. Python
step "2." "a private Python 3.12 (check: it imports sqlite3)"
VENV="$DHOME/venv"
if [ ! -x "$VENV/bin/python" ]; then
  "$UV" venv --quiet --python 3.12 --managed-python "$VENV" 2>/dev/null \
    || "$UV" venv --quiet --python 3.12 "$VENV" || die "couldn't set up Python 3.12"
fi
PY="$VENV/bin/python"
"$PY" -c "import sqlite3, sys; assert sys.version_info >= (3, 9)" || die "the Python in $VENV is broken; delete $DHOME and run me again"
ok "Python $("$PY" -c 'import platform; print(platform.python_version())')"

# Nothing runs on its own unless the person says yes. A fresh install defaults to no; a reinstall keeps what this
# computer already does (a copy from before this question had both on). DERPY_AUTO_UPDATE / DERPY_WAKE answer
# for an install with nobody at the keyboard.
if [ -z "${CHOICES_DONE:-}" ]; then
  CUR_UPD=n; CUR_WAKE=n; CUR_PG=n; CUR_WORK=""
  if [ -f "$DHOME/config.json" ]; then
    defaults=$("$PY" - "$DHOME/config.json" <<'EOF'
import json, pathlib, sys
cfg = json.loads(pathlib.Path(sys.argv[1]).read_text("utf-8-sig"))
if not isinstance(cfg, dict):
    sys.exit(1)
def choice(key):
    # Missing keys predate the prompts. Only a boolean true opts an existing key in.
    return "y" if cfg.get(key, True) is True else "n"
extras = cfg.get("extras") if isinstance(cfg.get("extras"), list) else []
pg = "y" if "postgres" in extras else "n"
work = cfg.get("work") if isinstance(cfg.get("work"), str) else ""
print(choice("auto_update") + choice("wake_by_timer") + pg + "|" + work.strip())
EOF
    ) || die "cannot read the existing choices in config.json ($DHOME/config.json); move it aside and run me again"
    flags="${defaults%%|*}"
    CUR_WORK="${defaults#*|}"
    CUR_UPD="$(printf '%s' "$flags" | cut -c1)"
    CUR_WAKE="$(printf '%s' "$flags" | cut -c2)"
    CUR_PG="$(printf '%s' "$flags" | cut -c3)"
    if [ -z "${DERPY_WORK:-}" ] && [ -n "$CUR_WORK" ]; then
      case "$CUR_WORK" in *[\"\$\`\\]*)
        die "DERPY_WORK in config.json ($DHOME/config.json) has unsupported shell characters; move it aside and run me again" ;;
      esac
      WORK="$CUR_WORK"
    fi
    case " ${EXTRAS:-} " in *" postgres "*) ;; *)
      if [ -z "${NOPG:-}" ]; then
        if [ -n "${QUICK:-}" ]; then [ "$CUR_PG" = y ] && EXTRAS="$(echo "${EXTRAS:-} postgres")"
        elif ask "Add a private local PostgreSQL for the Tableau demo (about 60 MB)?" "$CUR_PG"; then EXTRAS="$(echo "${EXTRAS:-} postgres")"; fi
      fi ;;
    esac
  fi
  case "$(printf '%s' "${DERPY_AUTO_UPDATE:-}" | tr '[:upper:]' '[:lower:]')" in 1|y|yes|true) UPD=y ;; 0|n|no|false) UPD=n ;; *)
    if [ -n "${QUICK:-}" ]; then UPD="$CUR_UPD"
    elif ask "Keep DERPYBase up to date by itself? (a check every five minutes; it updates from GitHub every six hours)" "$CUR_UPD"; then UPD=y; else UPD=n; fi ;;
  esac
  case "$(printf '%s' "${DERPY_WAKE:-}" | tr '[:upper:]' '[:lower:]')" in 1|y|yes|true) WAKE=y ;; 0|n|no|false) WAKE=n ;; *)
    if [ -n "${QUICK:-}" ]; then WAKE="$CUR_WAKE"
    elif ask "Let that check wake your AI helpers' command lines (Claude Code, Codex and others) when there's work for them?" "$CUR_WAKE"; then WAKE=y; else WAKE=n; fi ;;
  esac
fi

# ---------------------------------------------------------------------------------- 3. files
step "3." "DERPYBase's files (check: the kernel and the launcher are there)"
NEW="$DHOME/app.new"; rm -rf "$NEW"; mkdir -p "$NEW"
COMMIT=""
if [ -n "$SOURCE" ]; then
  [ -f "$SOURCE/installer/derpy.py" ] || die "--source $SOURCE doesn't look like DERPYBase (no installer/derpy.py)"
  note "copying from $SOURCE"
  (cd "$SOURCE" && tar cf - --exclude=.git .) | (cd "$NEW" && tar xf -) || die "copy failed"
  COMMIT="$(cat "$SOURCE/installer/COMMIT" 2>/dev/null || true)"
  # On a Mac without developer tools, /usr/bin/git is a stub that pops up an install dialog: ask only if real.
  if [ -z "$COMMIT" ] && [ -d "$SOURCE/.git" ] && command -v git >/dev/null 2>&1 \
     && { [ "$OS" != macOS ] || xcode-select -p >/dev/null 2>&1; }; then
    COMMIT="$(git -C "$SOURCE" rev-parse HEAD 2>/dev/null || true)"
  fi
  REF="${DERPY_REF_LABEL:-local copy}"
else
  note "downloading $REPO @ $REF (about 60 MB)"
  tgz="$DHOME/app.tar.gz"
  fetch "https://codeload.github.com/$REPO/tar.gz/$REF" "$tgz" || die "couldn't download $REPO @ $REF"
  tar xzf "$tgz" -C "$NEW" --strip-components=1 || die "the download was damaged; run me again"
  rm -f "$tgz"
  COMMIT="$(curl -fsSL "https://api.github.com/repos/$REPO/commits/$REF" 2>/dev/null | sed -n 's/^  "sha": "\([0-9a-f]*\)".*/\1/p' | head -1 || true)"
fi
[ -f "$NEW/installer/derpy.py" ] && [ -d "$NEW/kernel" ] || die "the files are incomplete"
rm -rf "$DHOME/app.old"; [ -d "$DHOME/app" ] && mv "$DHOME/app" "$DHOME/app.old"
mv "$NEW" "$DHOME/app"; rm -rf "$DHOME/app.old"
ok "DERPYBase ${COMMIT:+@ $(echo "$COMMIT" | cut -c1-7) }in $DHOME/app"

# ---------------------------------------------------------------------------------- 4. packages
step "4." "packages: ${EXTRAS:-none, standard library only} (check: every one is licence-cleared)"
PKGS="$("$PY" "$DHOME/app/installer/extras.py" $EXTRAS)" || die "a package failed the licence check (see above)"
if [ -n "$PKGS" ]; then
  note "installing $PKGS"
  # shellcheck disable=SC2086
  "$UV" pip install --quiet --python "$PY" $PKGS || die "couldn't install $PKGS"
  "$PY" "$DHOME/app/installer/extras.py" --verify $EXTRAS || die "a package installed but doesn't import"
  # The licence rule, on this computer: every installed distribution, dependencies included.
  "$PY" "$DHOME/app/installer/extras.py" --scan >"$DHOME/licences.txt" 2>&1 \
    || { grep -e '^refused' -e '^unknown' "$DHOME/licences.txt" | sed 's/^/    /'; die "an installed package has a licence DERPYBase never installs, or none it states (above)"; }
  note "licence scan: $(tail -1 "$DHOME/licences.txt")"
fi
ok "${EXTRAS:-core} ready"

# ---------------------------------------------------------------------------------- 5. derpy
step "5." "the derpy command and your workspace (check: derpy doctor)"
cat > "$BIN/derpy" <<EOF
#!/bin/sh
# DERPYBase launcher (made by the installer; derpy uninstall removes it)
export DERPY_HOME="$DHOME" DERPY_WORK="$WORK" DERPY_BIN="$BIN"
exec "$PY" "$DHOME/app/installer/derpy.py" "\$@"
EOF
chmod +x "$BIN/derpy"
EXTRAS_JSON="$(printf '%s\n' $EXTRAS | "$PY" -c 'import json,sys; print(json.dumps([l.strip() for l in sys.stdin if l.strip()]))')"
DERPY_HOME="$DHOME" "$PY" - "$REF" "$COMMIT" "$EXTRAS_JSON" "$WORK" "$UPD" "$WAKE" <<'EOF'
import json, os, sys, pathlib
p = pathlib.Path(os.environ["DERPY_HOME"]) / "config.json"
try:
    cfg = json.loads(p.read_text("utf-8-sig")) if p.exists() else {}
except ValueError:
    sys.exit("config.json is unreadable; move it aside and run the installer again")
cfg.update(ref=sys.argv[1], commit=sys.argv[2], extras=json.loads(sys.argv[3]), work=sys.argv[4],
           auto_update=sys.argv[5] == "y", wake_by_timer=sys.argv[6] == "y")
p.write_text(json.dumps(cfg, indent=2, sort_keys=True)); os.chmod(p, 0o600)
EOF
if ! out="$("$BIN/derpy" setup 2>&1)"; then printf '%s\n' "$out" | sed 's/^/    /'; die "derpy setup failed"; fi
ok "workspace in $WORK"

if [ "$OS" = Linux ] && [ -d "$HOME/.local/share" ]; then
  mkdir -p "$HOME/.local/share/applications"
  cat > "$HOME/.local/share/applications/derpybase.desktop" <<EOF
[Desktop Entry]
Type=Application
Name=DERPYBase
Comment=Derpy Home: every fact is a row
Exec="$BIN/derpy" home
Icon=$DHOME/app/installer/home/derpy.png
Path=$WORK
Terminal=true
Categories=Development;Database;
EOF
  note "added DERPYBase to your applications menu"
fi

step "6." "your AI helpers: house rules and their command lines (check: derpy agents --wake)"
if [ "$UPD" = y ] || [ "$WAKE" = y ]; then note "the five-minute check: updates $([ "$UPD" = y ] && echo on || echo off), waking helpers $([ "$WAKE" = y ] && echo on || echo off)"
else note "nothing runs on its own: no five-minute check (derpy agents --wake on or derpy update --auto on turns one on)"; fi
# Nothing to answer; only sign-ins are left, on Derpy Home. A failure here doesn't stop the install, but is said.
if ! "$BIN/derpy" agents --setup; then note "the AI helpers' house rules weren't all written: derpy agents --setup tries again"; fi

if [ "$OS" = macOS ]; then
  mkdir -p "$HOME/Applications"
  cat > "$HOME/Applications/DERPYBase.command" <<EOF
#!/bin/sh
# DERPYBase: double-click to open Derpy Home (made by the installer; derpy uninstall removes it)
exec "$BIN/derpy" home
EOF
  chmod +x "$HOME/Applications/DERPYBase.command"
  note "added DERPYBase to the Applications folder in your home folder"
fi

if "$BIN/derpy" doctor >"$DHOME/doctor.txt" 2>&1; then ok "derpy doctor: all good"
else sed 's/^/    /' "$DHOME/doctor.txt"; die "derpy doctor found a problem"; fi

ONPATH=1
case ":$PATH:" in *":$BIN:"*) ;; *) ONPATH="" ;; esac
if [ -z "$ONPATH" ]; then
  rc=""
  case "${SHELL:-}" in */zsh) rc="$HOME/.zshrc" ;; */bash) rc="$HOME/.bashrc"; [ "$OS" = macOS ] && rc="$HOME/.bash_profile" ;; *) rc="$HOME/.profile" ;; esac
  if ! grep -qs "DERPYBase" "$rc" 2>/dev/null; then
    printf '\n# DERPYBase\nexport PATH="%s:$PATH"\n' "$BIN" >> "$rc"
    note "added $BIN to your PATH in $rc (new terminals pick it up)"
  fi
fi

cat <<EOF

$G$B  All set!$X  ${O}(=^･ω･^)ﾉ$X

  ${B}derpy${X}            open Derpy Home in your browser
  ${B}derpy doctor${X}     check everything
  ${B}derpy help${X}       every command
EOF
[ -z "$ONPATH" ] && note "In this terminal, run it as $BIN/derpy (or open a new terminal first)."

if [ -n "$AGENT" ] && [ -n "$OPEN" ] && [ -z "${CI:-}" ]; then
  say ""
  "$BIN/derpy" start || note "Derpy Home didn't start by itself: derpy start tries again"
  note "Left for a person: sign in once to each AI helper on Derpy Home (a button each). derpy connect links your computers."
  ok "DERPYBase is installed on $(hostname 2>/dev/null || uname -n) (derpy doctor: all good)"
elif [ -n "$OPEN" ] && [ -z "${CI:-}" ]; then
  if ask "Open Derpy Home now?" y; then
    say ""
    say "  ${B}This window will keep Derpy Home running.${X} Leave it open while you use it; close it when you're done."
    if (: </dev/tty) 2>/dev/null; then exec "$BIN/derpy" home </dev/tty; else exec "$BIN/derpy" home; fi
  fi
fi
