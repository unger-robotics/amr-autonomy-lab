#!/bin/sh
# Nur nach bewusster Auswahl. Die Basisinstallation ruft dieses Skript nie auf.
set -eu
if [ "$#" -ne 1 ] || [ "$1" != "--cc-by-nc-sa-4.0" ]; then
    echo "Vorher README.md lesen. openWakeWord-Modelle unter CC BY-NC-SA 4.0." >&2
    exit 2
fi
cd "$(dirname "$0")"
ziel=${AMR_WAKEWORD_DIR:-./wakeword}
mkdir -p "$ziel"
tmp=$(mktemp -d "$ziel/.download.XXXXXXXX")
trap 'rm -f "$tmp"/*.onnx && rmdir "$tmp"' EXIT
quelle=https://github.com/dscripka/openWakeWord/releases/download/v0.5.1
for datei in hey_jarvis_v0.1.onnx melspectrogram.onnx embedding_model.onnx; do
    curl -fsSL --proto '=https' --proto-redir '=https' "$quelle/$datei" -o "$tmp/$datei"
    test -s "$tmp/$datei"
done
mv "$tmp"/*.onnx "$ziel/"
