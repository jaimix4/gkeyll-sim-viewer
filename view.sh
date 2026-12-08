#!/usr/bin/env bash
# Start a local web server for the movie viewer and open it in the browser.
#   ./view.sh            -> http://127.0.0.1:8765/viewer/  (next free port if 8765 is busy)
#   ./view.sh 9000       -> start searching at port 9000
# Stop with Ctrl-C (NOT Ctrl-Z: that only suspends the server, which then blocks the port).
# The viewer needs a server because browsers block reading local binary files.
cd "$(dirname "$0")"
START="${1:-8765}"

port_free() { python3 -c "import socket,sys; s=socket.socket(); s.bind(('127.0.0.1', int(sys.argv[1])))" "$1" 2>/dev/null; }

PORT="$START"
while ! port_free "$PORT"; do
  holder=$(lsof -ti tcp:"$PORT" -sTCP:LISTEN 2>/dev/null | head -1)
  if [ -n "$holder" ] && ps -o stat= -p "$holder" | grep -q T; then
    echo "Port $PORT is held by a suspended server (pid $holder; probably an earlier Ctrl-Z)."
    echo "  free it with:  kill -9 $holder"
  fi
  PORT=$((PORT + 1))
  if [ "$PORT" -gt $((START + 20)) ]; then echo "No free port in $START..$PORT"; exit 1; fi
done

URL="http://127.0.0.1:${PORT}/viewer/"
echo "Gkeyll movie viewer: ${URL}   (stop with Ctrl-C)"
( sleep 1; open "${URL}" 2>/dev/null || xdg-open "${URL}" 2>/dev/null ) &
exec python3 -m http.server "${PORT}" --bind 127.0.0.1
