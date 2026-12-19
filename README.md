# Spaziometria L0 → L5

Dashboard completa (Analisi, Algoritmica & Convergenze, Frequenza per posizione, Spie, V.S., Verdetto Finale).

L'app è in Python/Gradio e viene eseguita **direttamente nel browser** con Gradio-Lite (Pyodide):
il sito su GitHub Pages non ha server e usa tutte le funzioni.

## Pubblicazione
1. Crea un repository su GitHub e carica tutto il contenuto di questa cartella nel branch `main`.
2. Su GitHub: **Settings → Pages → Build and deployment → Source: GitHub Actions**.
3. Al push parte il workflow *Deploy sito*; l'indirizzo sarà `https://<utente>.github.io/<repo>/`.

## Struttura
- `app.py`, `engine.py`, … : il codice originale (invariato, tranne un blocco di avvio attivo solo nel browser).
- `web/index.html` : pagina che carica Gradio-Lite e i moduli Python.
- `.github/workflows/pages.yml` : pubblica il sito.

## Eseguire in locale
```bash
pip install -r requirements.txt
python app.py
```
Oppure, per provare la versione "browser": `mkdir _site && cp web/index.html *.py _site/ && python -m http.server -d _site`.

## Dati
Gli archivi L0–L5 vengono scaricati a ogni sessione da `raw.githubusercontent.com/Lottopyrhon/L<n>` (circa 3,4 MB ciascuno).
