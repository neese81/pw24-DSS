# pw24-DSS
Decision Support System (DSS) per il Demand Forecasting e l’ottimizzazione delle scorte nel settore Power Generation

Applicativo sviluppato in Python (Streamlit) per il Project Work del CdS **Informatica per le Aziende Digitali (L-31)**

## Contenuto della repository
* `ansaldo_inventory_dashboard.py` – codice sorgente della mini-dashboard interattiva
* `ansaldo_energia_domanda_storica.csv` – serie storiche mensili (2024–2026) dei 4 SKU (i dati storici utilizzati nell'applicativo non corrispondono a consuntivi reali, ma sono stati ricostruiti tramite una simulazione calibrata su volumi, costi e tempi di approvvigionamento coerenti con le attività svolte in un contesto plausibile anche nella realtà.)
* `requirements.txt` – librerie Python necessarie

## Come eseguire la dashboard in locale
1. Installare le dipendenze:
   ```bash
   pip install -r requirements.txt
