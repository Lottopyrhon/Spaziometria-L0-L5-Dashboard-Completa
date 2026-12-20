"""Corregge @gradio/lite 5.45.0 (non più mantenuto) per farlo avviare nel browser.

Problema: micropip non torna indietro nella risoluzione delle dipendenze. Da quando PyPI ha
pubblicato nuove versioni major (huggingface-hub 1.x/2.x, anyio, fastapi...), l'installazione di
Gradio fallisce a caso con "Can't find a pure Python 3 wheel for huggingface-hub<1.0,>=0.33.5".
Soluzione: prima di installare Gradio, installa in sequenza le versioni compatibili (PINS).
Uso: python3 scripts/patch_lite.py <cartella assets di lite>
"""
import glob, json, sys

PINS = ["typing-extensions==4.16.0", "filelock==4.7.0", "tenacity==9.1.2", "plotly==5.24.1", "typing-inspection==0.4.5", "annotated-doc==0.0.7", "anyio==4.16.0", "starlette==0.52.1", "fastapi==0.163.2", "huggingface_hub==0.36.2", "pydub==0.25.1", "groovy==0.1.2", "aiofiles==24.1.0", "tomlkit==0.13.3", "safehttpx==0.1.9", "semantic-version==2.10.0", "python-multipart==0.0.37", "websockets==15.0.1"]

d = sys.argv[1]
files = glob.glob(d + "/webworker-*.js")
assert len(files) == 1, "webworker non trovato"
s = open(files[0], encoding="utf-8").read()
old = "try{return t.install.callKwargs(s,{keep_going:!0})}"
new = ("try{for(const p of " + json.dumps(PINS) +
       ")await t.install.callKwargs([p],{});return await t.install.callKwargs(s,{keep_going:!0})}")
assert s.count(old) == 1, "punto di installazione non trovato: versione di Lite diversa?"
open(files[0], "w", encoding="utf-8").write(s.replace(old, new))
print("patch applicata a", files[0])
