#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
ENV_FILE="$ROOT_DIR/.env"

if [[ -f "$ENV_FILE" ]]; then
  echo ".env already exists at $ENV_FILE (leaving untouched)"
  exit 0
fi

JWT_KEY="$(python3 -c 'import secrets; print(secrets.token_hex(32))')"
ADMIN_PW="$(python3 -c 'import secrets; print("Adm!" + secrets.token_hex(12))')"
ANALYST_PW="$(python3 -c 'import secrets; print("Ana!" + secrets.token_hex(12))')"
VIEWER_PW="$(python3 -c 'import secrets; print("Vwr!" + secrets.token_hex(12))')"

umask 077
cat > "$ENV_FILE" <<EOF
APP_ENV=production
LOG_LEVEL=INFO
DATABASE_URL=sqlite:////data/sentinel.db
JWT_SECRET_KEY=${JWT_KEY}
CORS_ORIGINS=http://localhost:6680,http://127.0.0.1:6680
SEED_DEFAULT_USERS=true
BOOTSTRAP_ADMIN_PASSWORD=${ADMIN_PW}
BOOTSTRAP_ANALYST_PASSWORD=${ANALYST_PW}
BOOTSTRAP_VIEWER_PASSWORD=${VIEWER_PW}
EOF

echo "Generated secure gitignored .env at $ENV_FILE"
