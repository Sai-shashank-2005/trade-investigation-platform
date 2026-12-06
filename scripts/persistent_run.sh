#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
LOG_DIR="$ROOT_DIR/.state/logs"
mkdir -p "$LOG_DIR"

usage() {
  echo "Usage:"
  echo "  $0 start <run_id> <task_id> <command>"
  echo "  $0 recover [--resume]"
  echo "  $0 status <run_id>"
}

if [[ $# -lt 1 ]]; then
  usage
  exit 2
fi

ACTION="$1"
shift

case "$ACTION" in
  start)
    if [[ $# -lt 3 ]]; then
      usage
      exit 2
    fi
    RUN_ID="$1"
    TASK_ID="$2"
    CMD="$3"
    SESSION="ts-${RUN_ID}"
    LOG_FILE="$LOG_DIR/${RUN_ID}.log"
    WRAPPER="$LOG_DIR/${RUN_ID}.sh"

    cat > "$WRAPPER" <<EOF
#!/usr/bin/env bash
set -uo pipefail
cd "$ROOT_DIR"
python3 "$ROOT_DIR/scripts/state_manager.py" start-run "$RUN_ID" --task-id "$TASK_ID" --command $(printf '%q' "$CMD") --tmux-session "$SESSION" --log-file "$LOG_FILE" --pid \$\$
bash -c $(printf '%q' "$CMD") >> "$LOG_FILE" 2>&1
RC=\$?
python3 "$ROOT_DIR/scripts/state_manager.py" finish-run "$RUN_ID" --exit-code "\$RC"
exit "\$RC"
EOF
    chmod +x "$WRAPPER"

    if tmux has-session -t "$SESSION" 2>/dev/null; then
      echo "tmux session $SESSION already exists" >&2
      exit 1
    fi

    tmux new-session -d -s "$SESSION" "$WRAPPER"
    echo "Started persistent tmux session: $SESSION (log: $LOG_FILE)"
    ;;

  recover)
    RESUME=false
    if [[ "${1:-}" == "--resume" ]]; then
      RESUME=true
    fi
    JSON_OUT="$(python3 "$ROOT_DIR/scripts/state_manager.py" recover --mark-recovering)"
    echo "$JSON_OUT"
    if [[ "$RESUME" == true ]]; then
      python3 - "$ROOT_DIR" "$JSON_OUT" <<'PY'
import json, subprocess, sys
root, raw = sys.argv[1], sys.argv[2]
data = json.loads(raw)
for run in data.get("interrupted_runs", []):
    run_id = run["run_id"]
    task_id = run["task_id"]
    cmd = run["command"]
    print(f"Resuming interrupted run {run_id} (task {task_id})...")
    subprocess.check_call([f"{root}/scripts/persistent_run.sh", "start", run_id, task_id, cmd])
PY
    fi
    ;;

  status)
    RUN_ID="${1:-}"
    python3 "$ROOT_DIR/scripts/state_manager.py" status
    if [[ -n "$RUN_ID" ]] && tmux has-session -t "ts-${RUN_ID}" 2>/dev/null; then
      echo "tmux session ts-${RUN_ID} is ACTIVE"
    fi
    ;;

  *)
    usage
    exit 2
    ;;
esac
