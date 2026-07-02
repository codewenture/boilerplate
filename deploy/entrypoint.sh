#!/bin/bash
set -e

# Skip migrations entirely when database is not used
if [[ "${DB_ENABLED:-true}" != "true" ]]; then
    echo ">>> DB_ENABLED=false — skipping migrations."
else

echo ">>> Running Alembic migrations..."
alembic upgrade head 2>&1 | tee /tmp/alembic_out.txt
ALEMBIC_EXIT=${PIPESTATUS[0]}

if [ $ALEMBIC_EXIT -ne 0 ]; then
    OUTPUT=$(cat /tmp/alembic_out.txt)

    if echo "$OUTPUT" | grep -qE "already exists|1050|1146|doesn't exist"; then
        echo ">>> Schema/version mismatch — applying migrations incrementally..."
        alembic stamp base 2>/dev/null || true

        python3 - <<'PYEOF'
import subprocess, sys
from alembic.config import Config
from alembic.script import ScriptDirectory

cfg = Config("alembic.ini")
revisions = list(reversed(list(ScriptDirectory.from_config(cfg).walk_revisions())))

for rev in revisions:
    rid = rev.revision
    r = subprocess.run(["alembic", "upgrade", rid], capture_output=True, text=True)
    combined = r.stdout + r.stderr
    if r.returncode == 0:
        print(f"  applied  {rid}")
    elif any(k in combined for k in ("already exists", "Duplicate column", "1050", "1060")):
        subprocess.run(["alembic", "stamp", rid], check=True, capture_output=True)
        print(f"  stamped  {rid}  (already present)")
    else:
        print(combined)
        sys.exit(1)
PYEOF

    elif echo "$OUTPUT" | grep -qE "Can't locate revision|No such revision"; then
        echo ">>> DB is ahead of current branch — skipping migrations, starting server as-is."

    else
        echo ">>> Alembic migration failed:"
        cat /tmp/alembic_out.txt
        exit 1
    fi
fi

echo ">>> Migrations complete."

fi  # end DB_ENABLED block

echo ">>> Starting API server on port ${PORT:-8000}..."
exec python -m uvicorn main:app --host 0.0.0.0 --port "${PORT:-8000}"
