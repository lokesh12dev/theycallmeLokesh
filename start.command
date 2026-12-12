#!/bin/zsh
# Double-click to run the site. Safe to click any number of times:
# if the server is already up, this just opens the browser.
cd "$(dirname "$0")" || exit 1

# Already running? Just open the browser.
if curl -s --max-time 2 http://localhost:8000/ 2>/dev/null | grep -q "They Call Me Lokesh"; then
  open "http://localhost:8000/"
  exit 0
fi

# Clear a stale instance of THIS server holding port 8000 (leave other apps alone).
for pid in $(lsof -ti tcp:8000 2>/dev/null); do
  if ps -p "$pid" -o command= 2>/dev/null | grep -q "serve.py"; then
    kill "$pid" 2>/dev/null
  fi
done
sleep 1

echo "Starting They Call Me Lokesh... (close this window or press Ctrl+C to stop)"
exec python3 serve.py
