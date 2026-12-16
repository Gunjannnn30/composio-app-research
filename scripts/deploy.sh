#!/bin/bash
# Push to GitHub over a temporary deploy key without touching the managed remote.
# Usage: scripts/deploy.sh /path/to/deploy_key
set -euo pipefail
KEY="${1:?deploy key path}"
URL="git@github.com:Gunjannnn30/composio-app-research.git"
cd "$(dirname "$0")/.."
export GIT_SSH_COMMAND="ssh -i $KEY -o IdentitiesOnly=yes -o StrictHostKeyChecking=no"
git branch -M main
git push "$URL" main:main
echo "pushed. then enable Pages: repo Settings -> Pages -> Source: Deploy from a branch -> main / root"
