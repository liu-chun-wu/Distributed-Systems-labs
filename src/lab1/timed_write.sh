#!/usr/bin/env bash
set -euo pipefail

ADDR_FILE="srv_address.tmp"
MSG="${1:-TEST-WRITE-$(date +%s)}"

if [[ ! -s "$ADDR_FILE" ]]; then
  echo "ERROR: $ADDR_FILE not found or empty. Start server first."
  exit 1
fi

ADDR="$(tr -d '\n' < "$ADDR_FILE")"
HOST="${ADDR%%:*}"
PORT="${ADDR##*:}"

payload=$(printf '{"method":"write","args":["%s"]}' "$MSG")

start_ns="$(date +%s%N)"
resp="$(printf "%s\n" "$payload" | nc -w 10 "$HOST" "$PORT" || true)"
end_ns="$(date +%s%N)"

elapsed_ms=$(( (end_ns - start_ns) / 1000000 ))

echo "Write message: $MSG"
echo "Response: ${resp}"
echo "Elapsed: ${elapsed_ms} ms"
