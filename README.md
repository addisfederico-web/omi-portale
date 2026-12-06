# omi-portale-immobiliare

Quotazioni immobiliari e volumi di compravendita (NTN) dell'Osservatorio del Mercato Immobiliare (OMI) dell'Agenzia delle Entrate, per zona OMI e per comune: quotazioni semestrali dal 2009, NTN annuali dal 2011.

## File

| File | Contenuto |
|---|---|
| `dati/quotazioni/OMI_AAAAS.csv.gz` | Un file per semestre (es. `OMI_20261` = 1° semestre 2026), compresso gzip |
| `dati/ntn/ntn_AAAA.csv` | Volumi di compravendita (numero di transazioni normalizzate) per comune: residenziale totale e per fasce di superficie, uffici, negozi e laboratori, depositi, capannoni (TCO), produttivo, agricolo, box, pertinenze. Con `taglia_mercato` e capoluogo/non capoluogo |
| `dati/zone_omi.csv` | Zone OMI attuali: codice Istat, codice catastale, comune, provincia, zona, fascia, descrizione |
| `dati/perimetri/<SIGLA>.geojson.gz` | Perimetri delle zone OMI per provincia (WGS84, gzip). Proprietà: `codice_catastale`, `zona` (si collegano alle quotazioni). `fornitura.json` indica il semestre della fornitura ufficiale caricata |
| `dati/stato.json` | Semestri completati, ultimo semestre pubblicato, stato dei perimetri |
| `lavoro/` | Avanzamento del semestre in raccolta (sparisce quando il semestre è completo) |

Colonne delle quotazioni: `semestre, codice_istat, codice_catastale, comune, sigla_provincia, zona, link_zona, fascia, descrizione_zona, destinazione, tipologia, stato_conservativo, compravendita_min, compravendita_max, superficie_compravendita, locazione_min, locazione_max, superficie_locazione, codice_tipologia, stato_prevalente, microzona` (le ultime tre solo nei semestri importati dalle forniture ufficiali).
Valori di compravendita in €/m², di locazione in €/m² al mese. Superficie: `L` lorda, `N` netta.

- Tutti i semestri hanno tutte le destinazioni (Residenziale, Commerciale, Produttiva, Terziaria).
- Destinazione ricavata dal codice tipologia; verificata sul servizio di consultazione. I codici 23 (Pensioni e assimilati) e 24 (Fabbricati e locali per esercizi sportivi), rari, sono assegnati a Terziaria senza verifica: il codice originale è nella colonna `codice_tipologia`.
- Fasce: B centrale, C semicentrale, D periferica, E suburbana, R extraurbana.

## Aggiornamento

- **Storico e forniture**: `python importa_forniture.py CARTELLA` converte gli zip delle forniture OMI (quotazioni, zone) e NTN scaricati dall'area riservata dell'Agenzia. Gli zip non vanno caricati nel repository.
- **Semestri nuovi**: il workflow gira ogni 6 ore e controlla se l'Agenzia ha pubblicato un semestre più recente dell'ultimo presente (entro marzo ed entro ottobre). In quel caso lo raccoglie dal servizio pubblico di consultazione, a ritmo prudente (2 richieste in parallelo, 0,7 s di pausa), a blocchi che riprendono da dove si erano fermati. Se poi si importa la fornitura ufficiale dello stesso semestre, il file viene sostituito (contiene anche stato prevalente e microzona).
- I perimetri del semestre della fornitura (`dati/perimetri/fornitura.json`) non vengono richiesti al servizio.

Fonte: Agenzia delle Entrate - OMI, licenza CC-BY 4.0. Le quotazioni OMI sono indicazioni di larga massima e non sostituiscono una stima puntuale.

## Indicatori per l'investimento

Calcolati a ogni aggiornamento da `indicatori_omi.py` a partire dalle quotazioni:

| File | Contenuto |
|---|---|
| `dati/indicatori/rendimenti_zone.csv.gz` | Per semestre, zona, tipologia e stato: prezzo medio €/m², canone medio €/m² al mese, **rendimento lordo annuo %** (canone × 12 / prezzo), variazione % annua di prezzo e canone |
| `dati/indicatori/rendimenti_comuni.csv` | Per semestre e comune (abitazioni in stato normale): mediana, minimo e massimo tra le zone di prezzo e rendimento, canone mediano, numero di zone |

Il rendimento è lordo: non considera imposte, spese condominiali, manutenzione e periodi sfitti. Usa i valori centrali degli intervalli OMI.

## Statistiche catastali

| File | Contenuto |
|---|---|
| `dati/statistiche_catastali/<anno>/*.csv` | Tabelle delle Statistiche catastali (Agenzia delle Entrate - OMI): stock di immobili per categoria catastale (abitazioni, box, negozi, uffici...), numero, consistenza, superficie e rendita, per provincia e regione. Un foglio Excel = un CSV. Dal 2006 |

Aggiornamento mensile (workflow `statistiche_catastali.yml`): ogni nuova edizione annuale viene scaricata e convertita.
