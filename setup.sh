#!/bin/sh
# Installs Mesen 2.1.1 and a Python venv into $BA_TMP (default /tmp/badapple).
set -e
T=${BA_TMP:-/tmp/badapple}
mkdir -p "$T/mesen" "$T/home/Mesen2" "$T/out"
if [ ! -x "$T/mesen/Mesen" ]; then
  curl -fL -o "$T/mesen.zip" https://github.com/SourMesen/Mesen2/releases/download/2.1.1/Mesen_2.1.1_Linux_x64.zip
  python3 -m zipfile -e "$T/mesen.zip" "$T/mesen" && chmod +x "$T/mesen/Mesen" && rm "$T/mesen.zip"
fi
echo '{"Debug":{"ScriptWindow":{"AllowIoOsAccess":true,"ScriptTimeout":100}}}' > "$T/home/Mesen2/settings.json"
[ -x "$T/venv/bin/python" ] || python3 -m venv "$T/venv"
PIP_CACHE_DIR="$T/pip" "$T/venv/bin/pip" install -q py65 numpy
