"""Indicatori per chi investe, calcolati dalle quotazioni OMI già raccolte (dati/quotazioni):

  dati/indicatori/rendimenti_zone.csv.gz
      per semestre, zona OMI, tipologia e stato conservativo: prezzo medio €/m², canone medio
      €/m² al mese, rendimento lordo annuo % (canone x 12 / prezzo), variazione % del prezzo e
      del canone rispetto allo stesso semestre dell'anno precedente
  dati/indicatori/rendimenti_comuni.csv
      per semestre e comune, abitazioni (civili, economiche, signorili, ville) in stato normale:
      mediana tra le zone di prezzo, canone e rendimento, minimo e massimo tra le zone, numero zone

Il rendimento è lordo (non considera tasse, spese, sfitto) e usa i valori centrali degli
intervalli OMI; superfici lorde o nette come indicato da OMI (colonne superficie_*).
"""
from __future__ import annotations

import csv
import gzip
import io
from collections import defaultdict
from pathlib import Path
from statistics import median

DATI = Path("dati")
OUT = DATI / "indicatori"
ABITAZIONI = {"Abitazioni civili", "Abitazioni di tipo economico", "Abitazioni signorili", "Ville e Villini",
              "Abitazioni tipiche dei luoghi"}


def f(v: str):
    try:
        return float(v)
    except (TypeError, ValueError):
        return None


def medio(a, b):
    a, b = f(a), f(b)
    if a is None or b is None or a <= 0 or b <= 0:
        return None
    return (a + b) / 2


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    def var(nuovo, vecchio):
        return f"{(nuovo / vecchio - 1) * 100:.2f}" if nuovo and vecchio else ""
    def fmt(x, d=2):
        return f"{x:.{d}f}" if x is not None else ""
    colonne = ["semestre", "codice_istat", "codice_catastale", "comune", "sigla_provincia", "zona", "link_zona",
               "fascia", "destinazione", "tipologia", "stato_conservativo", "prezzo_medio_mq", "canone_medio_mq_mese",
               "rendimento_lordo_annuo_pct", "var_prezzo_annua_pct", "var_canone_annua_pct",
               "superficie_compravendita", "superficie_locazione"]
    precedenti: dict[str, dict] = {}  # semestre -> {(zona, tipologia, stato): (prezzo, canone)}
    istat_da_catastale: dict[str, str] = {}
    n_zone = 0
    # gzip con data fissa: se i dati non cambiano il file resta identico e non genera commit
    fz_raw = (OUT / "rendimenti_zone.csv.gz").open("wb")
    fz = io.TextIOWrapper(gzip.GzipFile(fileobj=fz_raw, mode="wb", mtime=0, filename=""), newline="", encoding="utf-8")
    fc = (OUT / "rendimenti_comuni.csv").open("w", newline="", encoding="utf-8")
    wz, wc = csv.writer(fz), csv.writer(fc)
    wz.writerow(colonne)
    wc.writerow(["semestre", "codice_istat", "comune", "sigla_provincia", "zone", "prezzo_mediano_mq",
                 "prezzo_min_mq", "prezzo_max_mq", "canone_mediano_mq_mese", "rendimento_lordo_mediano_pct",
                 "rendimento_lordo_min_pct", "rendimento_lordo_max_pct"])
    for p in sorted((DATI / "quotazioni").glob("OMI_*.csv.gz")):
        sem = p.name[4:9]
        corrente, comuni = {}, defaultdict(lambda: {"p": [], "c": [], "y": [], "zone": set()})
        prima = precedenti.get(str(int(sem) - 10), {})
        with gzip.open(p, "rt", encoding="utf-8") as fh:
            for r in csv.DictReader(fh):
                if r["codice_istat"]:
                    istat_da_catastale[r["codice_catastale"]] = r["codice_istat"]
                ist = r["codice_istat"] or istat_da_catastale.get(r["codice_catastale"], "")
                prezzo = medio(r["compravendita_min"], r["compravendita_max"])
                canone = medio(r["locazione_min"], r["locazione_max"])
                rend = canone * 12 / prezzo * 100 if prezzo and canone else None
                zona = r["link_zona"] or f'{r["codice_catastale"]}-{r["zona"]}'
                k = (zona, r["tipologia"], r["stato_conservativo"])
                corrente[k] = (prezzo, canone)
                pp, pc = prima.get(k, (None, None))
                wz.writerow([sem, ist, r["codice_catastale"], r["comune"], r["sigla_provincia"], r["zona"], r["link_zona"],
                             r["fascia"], r["destinazione"], r["tipologia"], r["stato_conservativo"], fmt(prezzo, 0),
                             fmt(canone), fmt(rend), var(prezzo, pp), var(canone, pc),
                             r["superficie_compravendita"], r["superficie_locazione"]])
                n_zone += 1
                if r["tipologia"] in ABITAZIONI and r["stato_conservativo"].upper() == "NORMALE":
                    c = comuni[(ist or r["codice_catastale"], r["comune"], r["sigla_provincia"])]
                    if prezzo:
                        c["p"].append(prezzo)
                    if canone:
                        c["c"].append(canone)
                    if rend:
                        c["y"].append(rend)
                    c["zone"].add(zona)
        for (ist, nome, prov), c in sorted(comuni.items()):
            wc.writerow([sem, ist, nome, prov, len(c["zone"]),
                         fmt(median(c["p"]), 0) if c["p"] else "", fmt(min(c["p"]), 0) if c["p"] else "",
                         fmt(max(c["p"]), 0) if c["p"] else "", fmt(median(c["c"])) if c["c"] else "",
                         fmt(median(c["y"])) if c["y"] else "", fmt(min(c["y"])) if c["y"] else "",
                         fmt(max(c["y"])) if c["y"] else ""])
        precedenti[sem] = corrente
        precedenti.pop(str(int(sem) - 20), None)
        precedenti.pop(str(int(sem) - 19), None)
    fz.close()
    fz_raw.close()
    fc.close()
    print(f"indicatori: {n_zone} righe zona")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
