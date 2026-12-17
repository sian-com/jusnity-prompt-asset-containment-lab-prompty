# shellcheck shell=bash
# このラボの API の準備を待つ（ほかのスクリプトから source する）。別のサービスが応答したら止まる。
PORT="${LAB_PORT:-48800}"
BASE_URL="http://127.0.0.1:${PORT}"
for cmd in curl python3; do
  if ! command -v "$cmd" >/dev/null 2>&1; then
    echo "ERROR: required command not found: ${cmd}" >&2
    exit 1
  fi
done
echo "=== [0] Waiting for service readiness (${BASE_URL}/ready) ==="
ready_ok=0
for _ in $(seq 1 40); do
  resp="$(curl -sS -m 2 "${BASE_URL}/ready" 2>/dev/null || true)"
  if [[ -n "$resp" ]]; then
    state="$(printf '%s' "$resp" | python3 -c 'import sys, json
try:
    d = json.load(sys.stdin)
except ValueError:
    print("other"); sys.exit(0)
if isinstance(d, dict) and d.get("service") == "jusnity-prompt-bundle-lab":
    print("ready" if d.get("seed") == "prompt-bundle-v1" else "waiting")
elif isinstance(d, dict) and d.get("detail") == "seed_missing":
    print("waiting")
else:
    print("other")' 2>/dev/null || echo other)"
    if [[ "$state" == "ready" ]]; then
      ready_ok=1
      break
    fi
    if [[ "$state" == "other" ]]; then
      echo "ERROR: ${BASE_URL} answered, but it is not this lab's service (another service on this port?). Set LAB_PORT or stop the other service." >&2
      exit 1
    fi
  fi
  sleep 1
done
if [[ "$ready_ok" -ne 1 ]]; then
  echo "ERROR: lab service did not become ready on ${BASE_URL}. Run 'docker compose up -d --build' first." >&2
  exit 1
fi
echo "  ready"
