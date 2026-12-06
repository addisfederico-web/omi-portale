"""Importa le forniture ufficiali OMI e NTN scaricate dall'area riservata dell'Agenzia delle Entrate.

Uso:  python importa_forniture.py CARTELLA
CARTELLA contiene gli zip (o i CSV estratti) delle forniture:
  - quotazioni:  QI_*_<AAAAS>_VALORI.csv + QI_*_<AAAAS>_ZONE.csv   -> dati/quotazioni/OMI_<AAAAS>.csv.gz
  - volumi NTN:  VCN_*_<AAAA>_{LISTA-COM,VALORI-RES,VALORI-COM,VALORI-PER}.csv -> dati/ntn/ntn_<AAAA>.csv
I file di quotazioni hanno lo stesso formato di quelli raccolti in automatico da aggiorna_omi.py,
con in più tutte le destinazioni d'uso anche per i semestri passati.
Gli zip non vanno caricati nel repository (contengono il codice fiscale di chi li ha scaricati nel nome).
"""
from __future__ import annotations

import csv
import gzip
import io
import re
import sys
import zipfile
from collections import defaultdict
from pathlib import Path

from aggiorna_omi import COLONNE

DATI = Path("dati")
# destinazione d'uso per codice tipologia OMI (verificata sul servizio di consultazione;
# 23 e 24 non compaiono nei comuni verificati: assegnate a Terziaria, da confermare)
DESTINAZIONE = {1: "Residenziale", 13: "Residenziale", 14: "Residenziale", 15: "Residenziale", 16: "Residenziale",
                19: "Residenziale", 20: "Residenziale", 21: "Residenziale", 22: "Residenziale",
                5: "Commerciale", 9: "Commerciale", 17: "Commerciale",
                6: "Terziaria", 18: "Terziaria", 23: "Terziaria", 24: "Terziaria",
                7: "Produttiva", 8: "Produttiva", 10: "Produttiva"}


def leggi_csv(nome: str, dati: bytes) -> list[dict]:
    testo = dati.decode("cp1252", errors="replace")
    righe = testo.splitlines()
    inizio = next(i for i, l in enumerate(righe[:5]) if ";" in l and ("Area" in l or "AREA" in l))
    return list(csv.DictReader(righe[inizio:], delimiter=";"))


def raccogli(cartella: Path) -> dict[str, bytes]:
    file = {}
    for p in sorted(cartella.rglob("*")):
        if p.suffix.lower() == ".zip":
            with zipfile.ZipFile(p) as z:
                for n in z.namelist():
                    if n.lower().endswith(".csv"):
                        file[Path(n).name] = z.read(n)
        elif p.suffix.lower() == ".csv":
            file[p.name] = p.read_bytes()
    return file


def numero(v: str) -> str:
    v = (v or "").strip()
    if not v:
        return ""
    try:
        f = float(v.replace(".", "").replace(",", ".")) if "," in v else float(v)
    except ValueError:
        return ""
    return f"{f:.2f}".rstrip("0").rstrip(".")


def istat6(v: str) -> str:
    v = (v or "").strip()
    return v.zfill(7)[-6:] if v.isdigit() else ""


def quotazioni(file: dict[str, bytes], belfiore_istat: dict) -> None:
    per_sem = defaultdict(dict)
    for n, b in file.items():
        m = re.search(r"_(\d{5})_(VALORI|ZONE)\.csv$", n)
        if m:
            per_sem[m.group(1)][m.group(2)] = (n, b)
    for sem, parti in sorted(per_sem.items()):
        if "VALORI" not in parti:
            continue
        zone = {}
        if "ZONE" in parti:
            for z in leggi_csv(*parti["ZONE"]):
                zone[z["LinkZona"].strip()] = (z.get("Zona_Descr", "").strip().strip("'"), z.get("Microzona", "").strip())
        righe = []
        for r in leggi_csv(*parti["VALORI"]):
            if not (r.get("Cod_Tip") or "").strip().isdigit():
                continue
            cod = int(r["Cod_Tip"])
            bel = r["Comune_amm"].strip()
            ist = istat6(r["Comune_ISTAT"])
            belfiore_istat.setdefault(bel, ist)
            descr, micro = zone.get(r["LinkZona"].strip(), ("", ""))
            righe.append([sem, ist, bel, r["Comune_descrizione"].strip(), r["Prov"].strip(), r["Zona"].strip(),
                          r["LinkZona"].strip(), r["Fascia"].strip(), descr, DESTINAZIONE.get(cod, ""),
                          r["Descr_Tipologia"].strip(), r["Stato"].strip().upper(),
                          numero(r["Compr_min"]), numero(r["Compr_max"]), r["Sup_NL_compr"].strip(),
                          numero(r["Loc_min"]), numero(r["Loc_max"]), r["Sup_NL_loc"].strip(),
                          cod, r.get("Stato_prev", "").strip(), micro])
        righe.sort(key=lambda x: (x[1], x[5], x[9], x[10], x[11]))
        out = DATI / "quotazioni" / f"OMI_{sem}.csv.gz"
        out.parent.mkdir(parents=True, exist_ok=True)
        buf = io.StringIO()
        w = csv.writer(buf)
        w.writerow(COLONNE)
        w.writerows(righe)
        with gzip.open(out, "wt", encoding="utf-8", newline="", compresslevel=9) as g:
            g.write(buf.getvalue())
        print(f"quotazioni {sem}: {len(righe)} righe, {len({x[2] for x in righe})} comuni")


COLONNE_NTN = ["anno", "codice_istat", "codice_catastale", "comune", "sigla_provincia", "regione", "taglia_mercato",
               "capoluogo", "ntn_residenziale", "ntn_res_fino_50mq", "ntn_res_50_85mq", "ntn_res_85_115mq",
               "ntn_res_115_145mq", "ntn_res_oltre_145mq", "ntn_uffici", "ntn_negozi_laboratori",
               "ntn_depositi_commerciali_autorimesse", "ntn_tco_b04", "ntn_tco_d02", "ntn_tco_d05", "ntn_tco_d08",
               "ntn_produttivo", "ntn_agricolo", "ntn_box", "ntn_depositi_pertinenze"]


def ntn(file: dict[str, bytes], belfiore_istat: dict) -> None:
    per_anno = defaultdict(dict)
    for n, b in file.items():
        m = re.search(r"_(\d{4})_(LISTA-COM|VALORI-RES|VALORI-COM|VALORI-PER)\.csv$", n)
        if m:
            per_anno[m.group(1)][m.group(2)] = (n, b)
    for anno, parti in sorted(per_anno.items()):
        com = defaultdict(dict)

        def chiave(r):
            k = next(c for c in r if re.search(r"codcom|cod_com|codfitt", c, re.I))
            return r[k].strip()
        for r in leggi_csv(*parti["LISTA-COM"]):
            c = com[chiave(r)]
            low = {k.lower(): v for k, v in r.items() if k}
            c.update({"comune": low.get("comune", "").strip(), "prov": (low.get("prov") or low.get("provincia") or "").strip(),
                      "regione": low.get("regione", "").strip(), "taglia": low.get("taglia mercato", "").strip(),
                      "cap": low.get("cap", "").strip(), "istat": istat6(low.get("cod_istat", ""))})
        for tipo in ("VALORI-RES", "VALORI-COM", "VALORI-PER"):
            if tipo not in parti:
                continue
            for r in leggi_csv(*parti[tipo]):
                c = com[chiave(r)]
                for k, v in r.items():
                    if not k or "ntn" not in k.lower():
                        continue
                    kl = re.sub(r"\s+", " ", k.lower())
                    if "fino a 50" in kl: c["ntn_res_fino_50mq"] = numero(v)
                    elif "50 -| 85" in kl: c["ntn_res_50_85mq"] = numero(v)
                    elif "85 -| 115" in kl: c["ntn_res_85_115mq"] = numero(v)
                    elif "115 -| 145" in kl: c["ntn_res_115_145mq"] = numero(v)
                    elif "oltre 145" in kl: c["ntn_res_oltre_145mq"] = numero(v)
                    elif re.fullmatch(r"ntn[ _]\d{4}", kl.strip()): c["ntn_residenziale"] = numero(v)
                    elif "uffici" in kl: c["ntn_uffici"] = numero(v)
                    elif "negozi" in kl: c["ntn_negozi_laboratori"] = numero(v)
                    elif "depositi_comm" in kl: c["ntn_depositi_commerciali_autorimesse"] = numero(v)
                    elif "tco_" in kl: c["ntn_" + kl.split("_")[-1].lower().join(["tco_", ""])] = numero(v)
                    elif kl.endswith("_pro"): c["ntn_produttivo"] = numero(v)
                    elif kl.endswith("_agr"): c["ntn_agricolo"] = numero(v)
                    elif kl.endswith("_box"): c["ntn_box"] = numero(v)
                    elif "depositi_pert" in kl: c["ntn_depositi_pertinenze"] = numero(v)
        out = DATI / "ntn" / f"ntn_{anno}.csv"
        out.parent.mkdir(parents=True, exist_ok=True)
        with out.open("w", encoding="utf-8", newline="") as f:
            w = csv.writer(f)
            w.writerow(COLONNE_NTN)
            for bel, c in sorted(com.items()):
                if not bel:
                    continue
                w.writerow([anno, c.get("istat") or belfiore_istat.get(bel, ""), bel, c.get("comune", ""), c.get("prov", ""),
                            c.get("regione", ""), c.get("taglia", ""), c.get("cap", "")] + [c.get(k, "") for k in COLONNE_NTN[8:]])
        print(f"ntn {anno}: {len(com)} comuni")


def main() -> int:
    if len(sys.argv) != 2:
        print(__doc__)
        return 2
    file = raccogli(Path(sys.argv[1]))
    belfiore_istat: dict[str, str] = {}
    quotazioni(file, belfiore_istat)
    ntn(file, belfiore_istat)
    return 0


if __name__ == "__main__":
    sys.exit(main())
