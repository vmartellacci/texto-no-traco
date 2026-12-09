#!/bin/zsh
# Um clique: abre o Ême. Se não estiver no ar, religa pelo
# LaunchAgent; se o automático ainda não foi instalado, instala.
set -eu
APP="${0:A:h}"
PORTA=8765
URL="http://127.0.0.1:$PORTA/chat-local.html"

if curl -s "http://127.0.0.1:$PORTA/api/status" | grep -q '"versao"'; then
  open "$URL"
  exit 0
fi
if launchctl print "gui/$(id -u)/com.victor.eme-local" >/dev/null 2>&1; then
  launchctl kickstart -k "gui/$(id -u)/com.victor.eme-local" || true
  for i in 1 2 3 4 5 6 7 8 9 10; do
    curl -s "http://127.0.0.1:$PORTA/api/status" | grep -q '"versao"' && { open "$URL"; exit 0; }
    sleep 1
  done
fi
exec zsh "$APP/instalar-eme-automatico.sh"
