# omi-portale-immobiliare

Quotazioni immobiliari dell'Osservatorio del Mercato Immobiliare (OMI) dell'Agenzia delle Entrate, per zona OMI di ogni comune italiano, con lo storico semestrale dal 2016.

## File

| File | Contenuto |
|---|---|
| `dati/quotazioni/OMI_AAAAS.csv.gz` | Un file per semestre (es. `OMI_20261` = 1° semestre 2026), compresso gzip |
| `dati/zone_omi.csv` | Zone OMI attuali: codice Istat, codice catastale, comune, provincia, zona, fascia, descrizione |
| `dati/perimetri/<SIGLA>.geojson.gz` | Perimetri delle zone OMI per provincia (WGS84, gzip). Proprietà: `codice_catastale`, `zona` (si collegano alle quotazioni). `fornitura.json` indica il semestre della fornitura ufficiale caricata |
| `dati/stato.json` | Semestri completati, ultimo semestre pubblicato, stato dei perimetri |
| `lavoro/` | Avanzamento del semestre in raccolta (sparisce quando il semestre è completo) |

Colonne delle quotazioni: `semestre, codice_istat, codice_catastale, comune, sigla_provincia, zona, link_zona, fascia, descrizione_zona, destinazione, tipologia, stato_conservativo, compravendita_min, compravendita_max, superficie_compravendita, locazione_min, locazione_max, superficie_locazione`.
Valori di compravendita in €/m², di locazione in €/m² al mese. Superficie: `L` lorda, `N` netta.

- Ultimo semestre pubblicato: tutte le destinazioni (Residenziale, Commerciale, Produttiva, Terziaria).
- Semestri precedenti: solo Residenziale.
- Fasce: B centrale, C semicentrale, D periferica, E suburbana, R extraurbana.

## Aggiornamento

Il workflow gira ogni 6 ore. Lo storico richiede molte richieste al servizio dell'Agenzia, fatte a ritmo prudente (2 in parallelo, 0,7 s di pausa): la raccolta procede a blocchi e riprende da dove si era fermata. Completato lo storico, il workflow si limita a controllare se l'Agenzia ha pubblicato un semestre nuovo (entro marzo ed entro ottobre).

Fonte: Agenzia delle Entrate - OMI, licenza CC-BY 4.0. Le quotazioni OMI sono indicazioni di larga massima e non sostituiscono una stima puntuale.
