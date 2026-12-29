"""Erzeugt abgleich.json (Raum München) aus der ZIP-Datei des weg.li-Exports und prüft das Ergebnis.

Aufruf: python3 tools/abgleich.py notices-csv-….zip JJJJ-MM-TT abgleich.json
Format: {"v":1,"stand":"JJJJ-MM-TT","felder":["start","dauer","tbnr","lat","lon"],"m":[[…], …]}
start = Unix-Zeit in Sekunden, dauer = Ende minus Start in Sekunden, nach start sortiert.
Bricht mit Fehler ab, bevor etwas geschrieben wird, wenn die Prüfung nicht besteht.
"""
import csv
import io
import json
import sys
import zipfile
from datetime import datetime

MIN_ZEILEN = 100_000
MAX_UNLESBAR = 0.01
BREITE = (48.0, 48.3)
LAENGE = (11.3, 11.8)
FELDER = ["start", "dauer", "tbnr", "lat", "lon"]
SPALTEN = {"start_date", "end_date", "tbnr", "latitude", "longitude"}


def main(ein, stand, aus):
    datetime.strptime(stand, "%Y-%m-%d")
    zeilen = []
    unlesbar = 0
    with zipfile.ZipFile(ein) as z:
        for name in z.namelist():
            if not name.lower().endswith(".csv"):
                continue
            with z.open(name) as h:
                leser = csv.DictReader(io.TextIOWrapper(h, "utf-8-sig", newline=""))
                if not SPALTEN <= set(leser.fieldnames or []):
                    continue
                for r in leser:
                    try:
                        lat, lon = float(r["latitude"]), float(r["longitude"])
                    except (TypeError, ValueError):
                        continue   # ohne Koordinate nicht zuzuordnen
                    if not (BREITE[0] <= lat <= BREITE[1] and LAENGE[0] <= lon <= LAENGE[1]):
                        continue
                    try:
                        start = int(datetime.fromisoformat(r["start_date"]).timestamp())
                        ende = int(datetime.fromisoformat(r["end_date"]).timestamp())
                        tbnr = int(r["tbnr"])
                    except (TypeError, ValueError):
                        unlesbar += 1
                        continue
                    zeilen.append([start, ende - start, tbnr, round(lat, 5), round(lon, 5)])
            break

    print(f"{len(zeilen)} Meldungen im Raum München, {unlesbar} ohne lesbare Zeit/TBNR weggelassen")
    if len(zeilen) < MIN_ZEILEN:
        sys.exit(f"Prüfung fehlgeschlagen: nur {len(zeilen)} Meldungen (mindestens {MIN_ZEILEN})")
    if unlesbar > len(zeilen) * MAX_UNLESBAR:
        sys.exit(f"Prüfung fehlgeschlagen: {unlesbar} unlesbare Zeilen")

    zeilen.sort()
    with open(aus, "w", encoding="utf-8") as f:
        json.dump({"v": 1, "stand": stand, "felder": FELDER, "m": zeilen}, f, separators=(",", ":"))
    print("Prüfung bestanden")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2], sys.argv[3])
