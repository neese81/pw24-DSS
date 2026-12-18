# pw24-DSS
Decision Support System (DSS) per il Demand Forecasting e l’ottimizzazione delle scorte nel settore Power Generation

Applicativo sviluppato in Python (Streamlit) per il Project Work del CdS **Informatica per le Aziende Digitali (L-31)**

## Contenuto della repository
* `ansaldo_inventory_dashboard.py` – codice sorgente della mini-dashboard interattiva
* `ansaldo_energia_domanda_storica.csv` – serie storiche mensili (2024–2026) dei 4 SKU (i dati storici utilizzati nell'applicativo non corrispondono a consuntivi reali, ma sono stati ricostruiti tramite una simulazione calibrata su volumi, costi e tempi di approvvigionamento coerenti con le attività svolte in un contesto plausibile anche nella realtà.)
* `requirements.txt` – librerie Python necessarie

Clonare la repository con Git oppure scarica lo ZIP da GitHub (**Code > Download ZIP**) ed estrarlo in una cartella ad esempio:
* **Windows:** `C:\pw24\`
* **macOS / Linux:** `~/pw24/`

## Come eseguire la dashboard in locale
Creare e attivare un ambiente virtuale


* **Su Windows (PowerShell o Prompt dei comandi):**
  ```powershell
  python -m venv C:\pw24\.venv
  C:\pw24\.venv\Scripts\activate
  ```
* **Su macOS / Linux:**
 
  python3 -m venv .venv
  source .venv/bin/activate

 ### Passo 4: Spostati nella cartella del progetto e installa le librerie
Entra nella cartella in cui hai estratto i file (esempio su Windows):

```powershell
cd C:\pw24
```

E installa tutte le dipendenze indicate in `requirements.txt`:

```bash
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
