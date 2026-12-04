#!/usr/bin/env bash
# Fetch W.G. Vree's abc2xml / xml2abc (LGPL, not vendored) into tools/.
set -euo pipefail
cd "$(dirname "$0")/.."
mkdir -p tools
for f in abc2xml.py xml2abc.py; do
  [ -s "tools/$f" ] || curl -sSL --retry 4 -o "tools/$f" "https://raw.githubusercontent.com/ElectricAlexis/NotaGen/main/data/$f"
done
python3 -c "import pyparsing" 2>/dev/null || echo "note: abc2xml.py needs 'pip install pyparsing'"
command -v abc2midi >/dev/null || echo "note: install abcmidi (apt install abcmidi) for abc2midi"
echo "tools ready: $(ls tools)"
