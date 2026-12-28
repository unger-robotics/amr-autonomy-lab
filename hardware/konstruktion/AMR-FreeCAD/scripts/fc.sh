#!/bin/sh
# Startet ein FreeCAD-Skript mit Oberflaeche (noetig fuer Farben und TechDraw-Ausgabe).
# Aufruf: sh fc.sh skript.py      macOS: FreeCAD.app, Linux ohne Bildschirm: xvfb-run
# Endet mit dem Rueckgabewert des Skripts, damit ein Fehler nicht unbemerkt bleibt.
FILTER="^[A-Za-z_][A-Za-z_0-9]*=|defusedxml|Look into|Stylesheet|IconsLoc|^$|contributors|licensed|Migrating|locale|Qt depends|more information"
W="$(mktemp)"
{
  case "$(uname)" in
    Darwin) "${FREECAD:-/Applications/FreeCAD.app/Contents/MacOS/FreeCAD}" "$1" 2>&1 ;;
    *)      xvfb-run -a -s "-screen 0 1600x1200x24" "${FREECAD:-freecad}" "$1" 2>&1 ;;
  esac
  echo $? > "$W"
} | grep --line-buffered -a -v -E "$FILTER"
R="$(cat "$W")"
rm -f "$W"
exit "${R:-1}"
