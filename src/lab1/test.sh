#!/usr/bin/env bash
set -euo pipefail

# Usage: ./test_direct.sh [NUM_CLIENTS]
NO_CLIENTS="${1:-3}"

SERVER="./server.py"
CLIENT="./client.py"
ADDR_FILE="srv_address.tmp"

SERVER_PID=""

cleanup() {
  echo
  echo "[cleanup] stopping server..."
  if [[ -n "${SERVER_PID}" ]] && kill -0 "${SERVER_PID}" 2>/dev/null; then
    kill "${SERVER_PID}" 2>/dev/null || true
    wait "${SERVER_PID}" 2>/dev/null || true
  fi

  # IMPORTANT: Keep file but clear its contents
  if [[ -f "${ADDR_FILE}" ]]; then
    : > "${ADDR_FILE}"
    echo "[cleanup] cleared contents of ${ADDR_FILE} (file kept)"
  else
    # Ensure it exists even if server failed early
    : > "${ADDR_FILE}"
    echo "[cleanup] created empty ${ADDR_FILE}"
  fi

  echo "[cleanup] kept server.log"
}
trap cleanup EXIT INT TERM

echo "[1/4] Starting server in background..."
rm -f server.log || true
rm -f "${ADDR_FILE}" || true

"${SERVER}" > server.log 2>&1 &
SERVER_PID="$!"

echo "[2/4] Waiting for ${ADDR_FILE}..."
for _ in {1..50}; do
  if [[ -s "${ADDR_FILE}" ]]; then
    break
  fi
  sleep 0.1
done

if [[ ! -s "${ADDR_FILE}" ]]; then
  echo "ERROR: ${ADDR_FILE} was not created. Server log:"
  tail -n 50 server.log || true
  exit 1
fi

ADDR="$(tr -d '\n' < "${ADDR_FILE}")"
echo "Server address: ${ADDR}"
echo

echo "[3/4] Running ${NO_CLIENTS} client(s) (non-interactive smoke tests)..."
for i in $(seq 1 "${NO_CLIENTS}"); do
  msg="hello-from-client-${i}"
  echo "--- Client ${i}: write '${msg}'"
  "${CLIENT}" -w "${msg}" "${ADDR}" || { echo "Client ${i} write failed"; exit 1; }

  echo "--- Client ${i}: read"
  "${CLIENT}" "${ADDR}" || { echo "Client ${i} read failed"; exit 1; }
  echo
done

echo "[4/4] Optional protocol robustness checks with nc (if installed)..."
if command -v nc >/dev/null 2>&1; then
  HOST="${ADDR%%:*}"
  PORT="${ADDR##*:}"

  echo "--- nc: valid read"
  echo '{"method":"read","args":[]}' | nc -w 2 "${HOST}" "${PORT}" || true
  echo

  echo "--- nc: unknown method"
  echo '{"method":"boom","args":[]}' | nc -w 2 "${HOST}" "${PORT}" || true
  echo

  echo "--- nc: malformed json"
  echo '{not-json' | nc -w 2 "${HOST}" "$PORT" || true
  echo
else
  echo "nc not found; skipping nc tests."
fi

echo "All tests finished OK."
echo "Server log saved to: server.log"
