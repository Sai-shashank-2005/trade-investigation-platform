#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT_DIR"

if [[ $# -lt 2 ]]; then
  echo "Usage: $0 <milestone_id> <commit_message>" >&2
  exit 2
fi

MILESTONE="$1"
MESSAGE="$2"

git add -A

# Guard against accidentally staging state, logs, secrets, or sqlite DBs
STAGED=$(git diff --cached --name-only)
if echo "$STAGED" | grep -qE '(^|/)\.state/|(^|/)\.env$|\.sqlite3?$|\.db$'; then
  echo "ERROR: Forbidden runtime/secret/db file staged:" >&2
  echo "$STAGED" | grep -E '(^|/)\.state/|(^|/)\.env$|\.sqlite3?$|\.db$' >&2
  git reset
  exit 1
fi

if [[ -z "$STAGED" ]]; then
  echo "Nothing to commit for $MILESTONE."
  exit 0
fi

git commit -m "$MILESTONE: $MESSAGE"
SHA="$(git rev-parse --short HEAD)"
python3 "$ROOT_DIR/scripts/state_manager.py" checkpoint --milestone "$MILESTONE" --commit "$SHA" --message "$MESSAGE"
echo "Checkpoint committed: $SHA ($MILESTONE: $MESSAGE)"
