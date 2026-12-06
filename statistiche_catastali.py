"""Statistiche catastali dell'Agenzia delle Entrate (OMI): stock di immobili per categoria catastale
(abitazioni A/1...A/11, box, negozi, uffici...), consistenza, superficie e rendita, per provincia e
regione, un'edizione all'anno dal 2006.

Legge le pagine "Statistiche catastali" e "Archivio statistiche catastali", scarica gli zip delle tabelle
(Excel) e converte ogni foglio in CSV:
  dati/statistiche_catastali/<anno>/<file>_<foglio>.csv
Ogni zip viene rielaborato solo se cambia (dati/statistiche_catastali/stato.json).
"""
from __future__ import annotations

import csv
import hashlib
import io
import json
import re
import sys
import time
import zipfile
from datetime import date
from pathlib import Path

import pandas as pd
import requests

PAGINE = ["https://www.agenziaentrate.gov.it/portale/schede/fabbricatiterreni/omi/pubblicazioni/statistiche-catastali",
          "https://www.agenziaentrate.gov.it/portale/web/guest/schede/fabbricatiterreni/omi/pubblicazioni/statistiche-catastali/archivio-statistiche-catastali"]
OUT = Path("dati/statistiche_catastali")
H = {"User-Agent": "Mozilla/5.0 (X11; Linux x86_64) dati-comuni/1.0"}


def get(url: str) -> requests.Response | None:
    for i in range(3):
        try:
            r = requests.get(url, headers=H, timeout=300)
            if r.status_code == 200:
                return r
            print(f"  HTTP {r.status_code} {url[:120]}")
        except requests.RequestException as e:
            print(f"  {e}")
        time.sleep(15 * (i + 1))
    return None


def nome(s: str) -> str:
    return re.sub(r"[^a-z0-9]+", "_", s.lower()).strip("_")[:80]


def zip_tabelle() -> dict[int, str]:
    trovati = {}
    for p in PAGINE:
        r = get(p)
        if r is None:
            continue
        for href, testo in re.findall(r'<a[^>]+href="([^"]+)"[^>]*>(.*?)</a>', r.text, re.S):
            t = re.sub(r"<[^>]+>|\s+", " ", testo)
            m = re.search(r"Tabelle\s*(\d{4})", t)
            if m:
                url = href if href.startswith("http") else "https://www.agenziaentrate.gov.it" + href
                trovati.setdefault(int(m.group(1)), url.replace("&amp;", "&"))
    return trovati


def _ok(b: bytes, enc: str) -> bool:
    try:
        b.decode(enc)
        return True
    except UnicodeDecodeError:
        return False


def file_excel(contenuto: bytes, profondita: int = 0):
    """File Excel contenuti nello zip, anche dentro zip annidati."""
    z = zipfile.ZipFile(io.BytesIO(contenuto))
    for n in z.namelist():
        b = z.read(n)
        if n.lower().endswith((".xls", ".xlsx", ".xlsm", ".csv")):
            yield n, b
        elif n.lower().endswith(".zip") and profondita < 3:
            yield from file_excel(b, profondita + 1)


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    stato_p = OUT / "stato.json"
    stato = json.loads(stato_p.read_text()) if stato_p.exists() else {}
    tabelle = zip_tabelle()
    print(f"edizioni trovate: {sorted(tabelle)}")
    for anno, url in sorted(tabelle.items()):
        r = get(url)
        if r is None or r.content[:2] != b"PK":
            print(f"{anno}: zip non disponibile")
            continue
        imp = hashlib.sha256(r.content).hexdigest()
        if stato.get(str(anno), {}).get("sha256") == imp:
            continue
        cartella = OUT / str(anno)
        cartella.mkdir(parents=True, exist_ok=True)
        scritti = 0
        for n, b in file_excel(r.content):
            if n.lower().endswith(".csv"):  # dal 2025 le tabelle sono già in CSV
                t = next((b.decode(e) for e in ("utf-8-sig", "cp1252") if _ok(b, e)), b.decode("latin-1"))
                (cartella / f"{nome(Path(n).stem)}.csv").write_text(t.replace("\r\n", "\n"), encoding="utf-8")
                scritti += 1
                continue
            try:
                motore = "xlrd" if b[:4] == b"\xd0\xcf\x11\xe0" else "openpyxl"
                fogli = pd.read_excel(io.BytesIO(b), sheet_name=None, header=None, dtype=str, engine=motore)
            except Exception as e:
                print(f"  {n}: non leggibile ({str(e)[:80]})")
                continue
            for titolo, df in fogli.items():
                righe = [[("" if v is None or str(v) == "nan" else str(v).strip()) for v in r_]
                         for r_ in df.values.tolist()]
                righe = [x for x in righe if any(x)]
                if not righe:
                    continue
                f = cartella / f"{nome(Path(n).stem)}{'_' + nome(titolo) if len(fogli) > 1 else ''}.csv"
                with f.open("w", newline="", encoding="utf-8") as fh:
                    csv.writer(fh).writerows(righe)
                scritti += 1
        if not scritti:
            print(f"{anno}: nessuna tabella Excel nello zip ({zipfile.ZipFile(io.BytesIO(r.content)).namelist()[:15]})")
            continue
        stato[str(anno)] = {"url": url, "sha256": imp, "csv": scritti, "aggiornato": str(date.today())}
        print(f"{anno}: {scritti} tabelle")
        stato_p.write_text(json.dumps(stato, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
