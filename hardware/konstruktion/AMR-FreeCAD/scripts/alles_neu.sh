#!/bin/sh
# TESTKOPIE. Keine FEM mit den nicht passenden Lastflächen der alten Version.
# Nach der Bearbeitung von Parameter das Makro verwenden, speichern und das Modell schließen.
set -e
S="$(cd "$(dirname "$0")" && pwd)"
export MODELL="${MODELL:-AMR.FCStd}"
A="${AUS:-ableitung}"
P="${PYTHON:-python3}"
case "$(uname)" in Darwin) BL="${BLENDER:-/Applications/Blender.app/Contents/MacOS/Blender}" ;; *) BL="${BLENDER:-blender}" ;; esac
[ $# -gt 0 ] || set -- zeichnung export film simulation
for t in "$@"; do
  echo "== $t"
  case "$t" in
    zeichnung)
      AUS="$A/zeichnung" SICHERN=1 sh "$S/fc.sh" "$S/20_zeichnung.py"
      "$P" "$S/svg_pruefen.py" "$A"/zeichnung/AMR_Blatt*.svg
      PP="${PDF_PYTHON:-$P}"
      if "$PP" -c 'import pypdf' 2>/dev/null; then
        "$PP" "$S/pdf_pfade.py" "$A/zeichnung/AMR_Blatt1_Zusammenbau.pdf" "$A/zeichnung/AMR_Blatt2_Grundplatte.pdf" "$A/zeichnung/AMR_Blatt3_Zuschnitt.pdf"
      fi
      if command -v pdfunite >/dev/null; then
        pdfunite "$A/zeichnung/AMR_Blatt1_Zusammenbau.pdf" "$A/zeichnung/AMR_Blatt2_Grundplatte.pdf" "$A/zeichnung/AMR_Blatt3_Zuschnitt.pdf" "$A/zeichnung/AMR_Zeichnung_A3.pdf"
        if "$PP" -c 'import pypdf' 2>/dev/null; then "$PP" "$S/pdf_pfade.py" "$A/zeichnung/AMR_Zeichnung_A3.pdf"; fi
      fi ;;
    fem|spannungsbild)
      echo "FEM ausgesetzt. Befestigungsflächen der Kaufplatte müssen neu zugeordnet werden." >&2; exit 1 ;;
    export) mkdir -p "$A"; AUS="$A/geometrie.json" sh "$S/fc.sh" "$S/40_export.py" ;;
    film)       # braucht export; rendert 240 Bilder, je Modellstand ein eigener Bilderordner
      ST=$("$P" -c "import json,sys; print(json.load(open(sys.argv[1]))['stand'])" "$A/geometrie.json")
      mkdir -p "$A/blender/bilder_$ST"
      "$BL" -b --python-exit-code 1 -P "$S/50_blender.py" -- "$A/geometrie.json" "$A/blender/AMR_Animation.blend" "$A/blender/bilder_$ST" 1 240
      "$P" -c 'import pathlib,sys; p=pathlib.Path(sys.argv[1]); assert all((p/("f%04d.jpg"%i)).stat().st_size>0 for i in range(1,241)), "Film unvollständig"' "$A/blender/bilder_$ST"
      ffmpeg -y -loglevel error -framerate 24 -i "$A/blender/bilder_$ST/f%04d.jpg" -c:v libx264 -crf 18 -pix_fmt yuv420p -movflags +faststart "$A/blender/AMR_Film.mp4" ;;
    simulation) # braucht export
      if [ "$A" = ableitung ]; then Z=simulation; else Z="$A/simulation"; mkdir -p "$Z"; cp simulation/index.html "$Z/"; fi
      "$P" "$S/55_offline.py" "$Z" "$A/geometrie.json" ;;
    *) echo "unbekannter Schritt: $t"; exit 1 ;;
  esac
done
