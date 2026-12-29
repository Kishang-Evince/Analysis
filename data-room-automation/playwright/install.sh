#!/usr/bin/env bash
# One-time setup of the Ideals data room sync on a fresh Linux machine (Ubuntu or Debian).
# Run it from the playwright folder:  bash install.sh
#
# Options:
#   --no-system-deps   skip the apt packages Chromium needs (use when they are already installed, or no sudo)
#   --yes              use the defaults, no questions (the .env values must then be set by hand)
#
# It is safe to run again. Each step checks first. It never reads or prints the .env values,
# never asks for the Ideals password, and never starts a download.
set -euo pipefail

SYSTEM_DEPS=1
ASSUME_YES=0
for arg in "$@"; do
  case "$arg" in
    --no-system-deps) SYSTEM_DEPS=0 ;;
    --yes) ASSUME_YES=1 ;;
    -h|--help) sed -n '2,10p' "$0"; exit 0 ;;
    *) echo "Unknown option: $arg" >&2; exit 2 ;;
  esac
done

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$HERE"

step() { printf '\n== %s\n' "$1"; }
ok() { printf '   %s\n' "$1"; }
die() { printf '\nERROR: %s\n' "$1" >&2; exit 1; }

# 1. Operating system.
step 'Checking the operating system'
[ "$(uname -s)" = "Linux" ] || die "This script is for Linux. On Windows use windows/install.cmd."
if [ -r /etc/os-release ]; then . /etc/os-release; fi
ok "${PRETTY_NAME:-Linux} ($(uname -m))"
HAS_APT=0
command -v apt-get >/dev/null 2>&1 && HAS_APT=1

# 2. Node.js 22 or newer. The scripts read .env with a built-in Node feature that older versions lack.
step 'Checking Node.js'
command -v node >/dev/null 2>&1 || die "Node.js is not installed. Install Node.js 22 or newer (https://nodejs.org/en/download), open a new terminal, and run this again."
NODE_MAJOR="$(node -p 'process.versions.node.split(".")[0]')"
[ "$NODE_MAJOR" -ge 22 ] || die "Node.js $(node --version) is too old. Install version 22 or newer, open a new terminal, and run this again."
command -v npm >/dev/null 2>&1 || die "npm is missing. It normally comes with Node.js. Reinstall Node.js 22 or newer."
ok "Node.js $(node --version), npm $(npm --version)"

# 3. Project dependencies from package-lock.json, exactly as locked.
step 'Installing dependencies'
[ -f package-lock.json ] || die "package-lock.json is missing. Copy the whole playwright folder, not only some files."
npm ci --no-audit --no-fund
ok 'Dependencies installed'

# 4. Chromium, and the system libraries it needs on Ubuntu or Debian.
step 'Installing the browser (Chromium)'
if [ "$SYSTEM_DEPS" -eq 1 ] && [ "$HAS_APT" -eq 1 ]; then
  ok 'Installing system libraries for Chromium (asks for your sudo password)'
  npx playwright-core install-deps chromium
elif [ "$SYSTEM_DEPS" -eq 1 ]; then
  ok 'No apt-get here, so system libraries are not installed. Chromium may fail to start on this distribution.'
else
  ok 'Skipped system libraries (--no-system-deps)'
fi
npx playwright-core install chromium
ok 'Chromium installed'

# 5. Check that Chromium starts. A missing library shows up here, not during a run.
step 'Checking that Chromium starts'
CHECK="const { chromium } = require('playwright-core'); (async () => { const b = await chromium.launch({ headless: true }); console.log('   Chromium ' + b.version()); await b.close(); })().catch(e => { console.error(e.message); process.exit(1); })"
node -e "$CHECK" || die "Chromium did not start. Read the message above. On Ubuntu or Debian run this script again without --no-system-deps."

# 6. .env with the settings that are not secret. The password is left for you to add by hand.
step 'Writing .env'
if [ -f .env ]; then
  ok '.env already exists, left as it is'
else
  DEFAULT_SYNC="$HOME/ideals-sync"
  DEFAULT_ROOM='https://app.idealsvdr.com/project/4/Project_Prosper_z8f3n/documents/all'
  if [ "$ASSUME_YES" -eq 1 ]; then
    EMAIL=''
    ROOM="$DEFAULT_ROOM"
    SYNC="$DEFAULT_SYNC"
  else
    read -r -p 'Ideals sign-in email: ' EMAIL
    read -r -p "Room documents URL [$DEFAULT_ROOM]: " ROOM
    ROOM="${ROOM:-$DEFAULT_ROOM}"
    read -r -p "Folder for the synced library [$DEFAULT_SYNC]: " SYNC
    SYNC="${SYNC:-$DEFAULT_SYNC}"
  fi
  umask 077
  {
    echo '# Written by install.sh. Settings that are not secret. Keep this file private.'
    echo "IDEALS_USER=$EMAIL"
    echo 'IDEALS_PASSWORD='
    echo "IDEALS_ROOM_URL=$ROOM"
    echo "IDEALS_SYNC_DIR=$SYNC"
    echo 'IDEALS_LIBRARY_URL='
    echo '# Email alerts, see .env.example. Empty SMTP_HOST means no email.'
    printf '%s\n' SMTP_HOST= SMTP_PORT=587 SMTP_USER= SMTP_FROM= SMTP_FROM_NAME= ALERT_TO= SMTP_PASSWORD=
  } > .env
  chmod 600 .env
  ok "Written to $HERE/.env (permissions 600)"
  ok 'Add the Ideals password yourself: open .env in an editor and set IDEALS_PASSWORD. Do not paste it into chat or commit it.'
fi

# 7. The sync folder. Created now, so the first run has somewhere to write.
step 'Checking the sync folder'
SYNC_NOW="$(node -e "process.loadEnvFile('.env'); process.stdout.write(process.env.IDEALS_SYNC_DIR || '')" 2>/dev/null || true)"
if [ -n "$SYNC_NOW" ]; then
  mkdir -p "$SYNC_NOW"
  ok "$SYNC_NOW"
else
  ok 'IDEALS_SYNC_DIR is empty in .env. The scripts will use sync-folder next to them. Set it to a real folder before using the sync.'
fi

step 'Setup finished. Do these next, in order'
cat <<'EOF'
  1. Edit .env: set IDEALS_PASSWORD. Check IDEALS_USER and IDEALS_SYNC_DIR.
  2. First test, folder 1 only, with a visible browser:
       npm run sync:first
     Answer y at the prompt. It saves a ZIP and copies the files into IDEALS_SYNC_DIR.
  3. Watch for a CAPTCHA or 2FA page at sign-in. If one appears, stop and tell the team.
  4. Check the run log in IDEALS_SYNC_DIR/_sync-logs/sync-log.md.
EOF
