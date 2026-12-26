#!/usr/bin/env bash
# Synchronisiert grosse Binaerdateien von einem Ziel zurueck zum Pi5.
# Nur fuer Restore-Faelle oder wenn auf dem Ziel neue Dateien hinzugefuegt wurden.
#
# Verwendung: ./scripts/sync/sync_from_mac.sh [QUELLE]
#   QUELLE: mac, book (alias mbp) (Standard: mac)
#
# Hosts sind SSH-Aliase aus ~/.ssh/config (Adressen stehen nur dort):
#   mac         = iMac
#   book / mbp  = MacBook
set -euo pipefail

PROJECT_DIR="$(cd "$(dirname "$0")/../.." && pwd)"
# Zielpfad relativ zum Home-Verzeichnis auf dem Mac (rsync host:pfad),
# ueberschreibbar per AMR_SYNC_REMOTE_BASE
REMOTE_BASE="${AMR_SYNC_REMOTE_BASE:-daten/projekts/amr-fahrzeuglabor/amr-autonomy-lab}"

SOURCE="${1:-mac}"

case "${SOURCE}" in
    mac|book) ;;
    # mbp ist derselbe Host wie book; beide Namen stehen in ~/.ssh/config
    mbp) SOURCE="book" ;;
    *)
        echo "Unbekannte Quelle: ${SOURCE}"
        echo "Verwendung: $0 [mac|book|mbp]"
        exit 1
        ;;
esac

echo "=== AMR Medien-Sync: ${SOURCE} -> Pi5 ==="

if ! ssh -o ConnectTimeout=5 "${SOURCE}" "echo OK" &>/dev/null; then
    echo "FEHLER: ${SOURCE} nicht erreichbar."
    exit 1
fi

# Regelreihenfolge: rsync wertet von oben nach unten aus,
# erster Treffer entscheidet.
# Die Regeln /hardware/... nehmen Unterlagen aus, die auf dem Mac in
# amr-fahrzeuglabor/ liegen (amr-elektronik, amr-medien, amr-forschung);
# versionierte Dateien aus diesen Ordnern kommen ueber Git.
# planung/vortrag/ gibt es nicht mehr; die Ausnahme haelt alte Bauergebnisse fern,
# falls ein Rechner den Ordner noch hat.
rsync -avz --progress \
    --exclude='.git/' \
    --exclude='node_modules/' \
    --exclude='__pycache__/' \
    --exclude='.pio/' \
    --exclude='.venv/' \
    --exclude='dashboard/dist/' \
    --exclude='site/' \
    --exclude='.DS_Store' \
    --exclude='/hardware/schaltplan/' \
    --exclude='/hardware/datasheet/' \
    --exclude='/hardware/kosten/' \
    --exclude='/hardware/latex/' \
    --exclude='/hardware/media/' \
    --exclude='/hardware/akku/*.HEIC' \
    --exclude='/hardware/can-bus/*.pdf' \
    --exclude='/hardware/can-bus/*.png' \
    --exclude='/hardware/docs/*.pdf' \
    --exclude='/planung/vortrag/' \
    --include='*/' \
    --include='*.pdf' \
    --include='*.PDF' \
    --include='*.png' \
    --include='*.PNG' \
    --include='*.jpg' \
    --include='*.HEIC' \
    --include='*.heic' \
    --include='*.mp4' \
    --include='*.mov' \
    --include='*.MOV' \
    --include='*.avi' \
    --include='*.mp3' \
    --include='*.wav' \
    --include='*.svg' \
    --include='*.hef' \
    --include='*.pem' \
    --exclude='*' \
    "${SOURCE}:${REMOTE_BASE}/" "${PROJECT_DIR}/"

echo ""
echo "=== Sync abgeschlossen ==="
