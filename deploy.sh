#!/usr/bin/env bash
# deploy.sh - build and publish the site in one command.
#
#   ./deploy.sh            build, upload, deploy
#   ./deploy.sh --check    show current project + DNS state
#   ./deploy.sh --verify   run the live verification suite
#
# Requires CLOUDFLARE_PAGES_TOKEN in the Hermes .env file.
set -euo pipefail
cd "$(dirname "$0")"

case "${1:-}" in
  --check)
    python3 cf_step.py status
    exit 0
    ;;
  --verify)
    python3 live_check2.py
    exit 0
    ;;
esac

echo "==> building"
python3 build.py
python3 validate.py | tail -3

echo
echo "==> uploading assets"
python3 cf_step.py upload

echo
echo "==> creating deployment"
python3 cf_step.py deploy

echo
echo "==> verifying"
sleep 20
python3 live_check2.py
