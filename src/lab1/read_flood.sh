#!/usr/bin/env bash
set -euo pipefail

ADDR_FILE="srv_address.tmp"
WORKERS="${1:-10}"   # 幾個並行讀者
DELAY="${2:-0.00}"   # 每次 read 後 sleep 秒數（0 表示狂刷）

if [[ ! -s "$ADDR_FILE" ]]; then
  echo "ERROR: $ADDR_FILE not found or empty. Start server first."
  exit 1
fi

ADDR="$(tr -d '\n' < "$ADDR_FILE")"
HOST="${ADDR%%:*}"
PORT="${ADDR##*:}"

echo "Read flood to $HOST:$PORT"
echo "Workers=$WORKERS  Delay=$DELAY"
echo "Press Ctrl-C to stop."
echo

payload='{"method":"read","args":[]}'

worker() {
  local id="$1"
  local count=0
  while true; do
    # -w 2 避免卡死
    resp="$(printf "%s\n" "$payload" | nc -w 2 "$HOST" "$PORT" || true)"
    count=$((count+1))
    # 每 50 次印一次簡短狀態，避免洗版
    if (( count % 50 == 0 )); then
      echo "[worker $id] sent=$count last=${resp:0:60}"
    fi
    # 控制讀壓力
    if [[ "$DELAY" != "0" && "$DELAY" != "0.0" && "$DELAY" != "0.00" ]]; then
      sleep "$DELAY"
    fi
  done
}

pids=()
for i in $(seq 1 "$WORKERS"); do
  worker "$i" &
  pids+=("$!")
done

cleanup() {
  echo
  echo "Stopping read flood..."
  for p in "${pids[@]}"; do
    kill "$p" 2>/dev/null || true
  done
  wait 2>/dev/null || true
}
trap cleanup INT TERM EXIT

wait
