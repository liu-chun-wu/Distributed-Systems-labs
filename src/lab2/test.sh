#!/usr/bin/env bash
#
# ------------------------------------------------------------------------------
# Distributed Systems (TDDD25) - Lab 2
# ------------------------------------------------------------------------------
# Linux-friendly test script for starting multiple peers.
#
# What this script does:
#   - Starts N peers (default: 4)
#   - Each peer prints the list of peers existing at its creation time
#
# Portability improvements:
#   - Auto-detects a terminal emulator (xterm/gnome-terminal/konsole/xfce4-terminal/...)
#   - Auto-detects wrap.sh location (local folder first, then legacy path)
#   - If no GUI terminal is available, runs peers in background and logs output
# ------------------------------------------------------------------------------

set -euo pipefail

# Number of peers (default: 4)
no_peers="${1:-4}"

# Peer entry script (as in lab package)
peer="peer.py"

# Prefer local wrap.sh in the same directory as this script.
# Fallback to legacy lab path if needed.
script_dir="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
wrap_local="${script_dir}/wrap.sh"
wrap_legacy="${script_dir}/../modules/Common/wrap.sh"

if [[ -x "$wrap_local" ]]; then
  wrap="$wrap_local"
elif [[ -x "$wrap_legacy" ]]; then
  wrap="$wrap_legacy"
else
  echo "ERROR: wrap.sh not found or not executable."
  echo "Tried:"
  echo "  - $wrap_local"
  echo "  - $wrap_legacy"
  echo ""
  echo "Fix: make sure wrap.sh exists and run: chmod +x wrap.sh"
  exit 1
fi

# Detect an available terminal emulator.
# We intentionally try common Linux desktop terminals in a reasonable order.
detect_terminal() {
  if command -v xterm >/dev/null 2>&1; then
    echo "xterm"
  elif command -v gnome-terminal >/dev/null 2>&1; then
    echo "gnome-terminal"
  elif command -v konsole >/dev/null 2>&1; then
    echo "konsole"
  elif command -v xfce4-terminal >/dev/null 2>&1; then
    echo "xfce4-terminal"
  elif command -v mate-terminal >/dev/null 2>&1; then
    echo "mate-terminal"
  elif command -v lxterminal >/dev/null 2>&1; then
    echo "lxterminal"
  elif command -v kitty >/dev/null 2>&1; then
    echo "kitty"
  elif command -v alacritty >/dev/null 2>&1; then
    echo "alacritty"
  else
    echo ""
  fi
}

term="$(detect_terminal)"

# Helper: start one peer in the detected terminal
start_peer_in_terminal() {
  local i="$1"
  case "$term" in
    xterm)
      # -T sets the window title; -e runs a command
      xterm -T "Peer $i" -e "$wrap" "$i" "$peer" &
      ;;
    gnome-terminal)
      # --title sets title; -- runs the command
      gnome-terminal --title="Peer $i" -- "$wrap" "$i" "$peer" &
      ;;
    konsole)
      # -p tabtitle sets title; -e runs the command
      konsole -p tabtitle="Peer $i" -e "$wrap" "$i" "$peer" &
      ;;
    xfce4-terminal)
      # --title sets title; -e runs the command string
      xfce4-terminal --title="Peer $i" -e "$wrap $i $peer" &
      ;;
    mate-terminal)
      mate-terminal --title="Peer $i" -- "$wrap" "$i" "$peer" &
      ;;
    lxterminal)
      lxterminal -t "Peer $i" -e "$wrap $i $peer" &
      ;;
    kitty)
      kitty --title "Peer $i" "$wrap" "$i" "$peer" &
      ;;
    alacritty)
      alacritty --title "Peer $i" -e "$wrap" "$i" "$peer" &
      ;;
    *)
      return 1
      ;;
  esac
}

# If no GUI terminal is available, run peers in background and write logs.
start_peer_headless() {
  local i="$1"
  local log_dir="${script_dir}/logs"
  mkdir -p "$log_dir"

  local log_file="${log_dir}/peer_${i}.log"
  echo "[headless] starting Peer $i -> $log_file"
  # Redirect both stdout and stderr to the log.
  # 'exec' is NOT used here; we want to keep this script alive.
  "$wrap" "$i" "$peer" >"$log_file" 2>&1 &
}

echo "Using wrap: $wrap"
if [[ -n "$term" ]]; then
  echo "Detected terminal emulator: $term"
  echo "Starting $no_peers peers in separate terminal windows..."
  for ((i=1; i<=no_peers; i++)); do
    start_peer_in_terminal "$i" || start_peer_headless "$i"
  done
else
  echo "No GUI terminal emulator detected."
  echo "Falling back to headless mode (background + logs/peer_*.log)."
  for ((i=1; i<=no_peers; i++)); do
    start_peer_headless "$i"
  done
  echo ""
  echo "Tip: you can watch logs with:"
  echo "  tail -f logs/peer_1.log"
fi
