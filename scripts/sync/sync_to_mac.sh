#!/usr/bin/env bash
# Synchronisiert grosse Binaerdateien vom Pi5 zu einem oder mehreren Zielen.
# Erfasst automatisch alle Binaries im gesamten Projektbaum. Aufnahmen aus
# hardware/media/ gehen in die Medienablage amr-fahrzeuglabor/amr-medien/.
#
# Verwendung: ./scripts/sync/sync_to_mac.sh [ZIEL]
#   ZIEL: mac, book (alias mbp), all (Standard: all)
#
# Hosts sind SSH-Aliase aus ~/.ssh/config (Adressen stehen nur dort):
#   mac         = iMac
#   book / mbp  = MacBook
set -euo pipefail

PROJECT_DIR="$(cd "$(dirname "$0")/../.." && pwd)"
# Zielpfad relativ zum Home-Verzeichnis auf dem Mac (rsync host:pfad),
# ueberschreibbar per AMR_SYNC_REMOTE_BASE
REMOTE_BASE="${AMR_SYNC_REMOTE_BASE:-daten/projekts/amr-fahrzeuglabor/amr-autonomy-lab}"
# Medienablage auf dem Mac, ueberschreibbar per AMR_SYNC_MEDIA_BASE
MEDIA_BASE="${AMR_SYNC_MEDIA_BASE:-daten/projekts/amr-fahrzeuglabor/amr-medien}"

sync_to_host() {
    local host="$1"
    echo ""
    echo "=== AMR Medien-Sync: Pi5 -> ${host} ==="

    if ! ssh -o ConnectTimeout=5 "${host}" "echo OK" &>/dev/null; then
        echo "  WARNUNG: ${host} nicht erreichbar, uebersprungen."
        return 1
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
        "${PROJECT_DIR}/" "${host}:${REMOTE_BASE}/" || return 1

    # Aufnahmen: alles in hardware/media/, was nicht in Git liegt. Ein Mac ohne
    # Medienablage erhaelt sie weiter in der Arbeitskopie.
    local media_ziel="${MEDIA_BASE}"
    if ! ssh -o ConnectTimeout=5 "${host}" "test -d '${MEDIA_BASE}'"; then
        media_ziel="${REMOTE_BASE}/hardware/media"
    fi
    echo "--- Aufnahmen -> ${host}:${media_ziel}"
    git -C "${PROJECT_DIR}/hardware/media" ls-files --others -z \
        -- . ':(exclude,glob)**/.DS_Store' |
        rsync -avz --progress --from0 --files-from=- \
            "${PROJECT_DIR}/hardware/media/" "${host}:${media_ziel}/" || return 1

    echo "=== ${host}: Sync abgeschlossen ==="
}

TARGET="${1:-all}"

case "${TARGET}" in
    mac|book)
        sync_to_host "${TARGET}"
        ;;
    mbp)
        # mbp ist derselbe Host wie book; beide Namen stehen in ~/.ssh/config
        sync_to_host "book"
        ;;
    all)
        # Ein nicht erreichbarer Mac darf den anderen nicht aufhalten.
        status=0
        sync_to_host "mac" || status=1
        sync_to_host "book" || status=1
        exit "${status}"
        ;;
    *)
        echo "Unbekanntes Ziel: ${TARGET}"
        echo "Verwendung: $0 [mac|book|mbp|all]"
        exit 1
        ;;
esac
