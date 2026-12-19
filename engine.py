# engine.py — Motore Spaziometria L0→L5 · versione completa + Cicli + Analisi Avanzata + Motore Energetico
import numpy as np
import re
import requests
import os
import tempfile
import html as _html
import pandas as pd
import random
import traceback
import time
from datetime import datetime
from itertools import combinations
from dataclasses import dataclass
from collections import Counter  # Per pattern_ramco

UTENTE_GH = "Lottopyrhon"
RAW = {l: f"https://raw.githubusercontent.com/{UTENTE_GH}/L{l}/refs/heads/main/L{l}" for l in range(6)}
RUOTE = ["BA", "CA", "FI", "GE", "MI", "NA", "PA", "RO", "TO", "VE", "NZ"]

RE_SEP = re.compile(r"^-{10,}\s*$")
RE_HEADER = re.compile(r"^\s*(\d+)\s*\|\s*(\d+)\s*\|\s*(\d{2})/(\d{2})/(\d{4})\s*$")
RE_RUOTA = re.compile(r"^\s*([A-Z]{2}):\s+(\d{2})\s+(\d{2})\s+(\d{2})\s+(\d{2})\s+(\d{2})\s*$")

# ===================== CICLOMETRICHE RAMCO =====================
_VP = [(1, 10), (2, 20), (3, 30), (4, 40), (5, 50), (6, 60), (7, 70), (8, 80), (9, 90), (11, 19),(12, 21),
       (13, 31), (14, 41), (15, 51), (16, 61), (17, 71), (18, 81), (22, 29), (23, 32), (24, 42), (25, 52),
       (26, 62), (27, 72), (28, 82), (33, 39), (34, 43), (35, 53), (36, 63), (37, 73), (38, 83), (44, 49),
       (45, 54), (46, 64), (47, 74), (48, 84), (55, 59), (56, 65), (57, 75), (58, 85), (66, 69), (67, 76),
       (68, 86), (77, 79), (78, 87), (88, 89)]
VERT = {a: b for a, b in _VP}
VERT.update({b: a for a, b in _VP})

def vertibile(n): return VERT.get(n, n) if 1 <= n <= 90 else 0
def figura(n): return n % 10 if 1 <= n <= 90 else 0
def cadenza(n): return n % 10 if 1 <= n <= 90 else 0
def decina(n): return (n - 1) // 10 if 1 <= n <= 90 else 0
def decina_cab(n): return ((n + 8) // 9) % 10 if 1 <= n <= 90 else 0
def radicale(n): return (n - 1) // 4 + 1 if 1 <= n <= 90 else 0
def diametrale(n):
    if not 1 <= n <= 90: return 0
    r = n + 45
    return r - 90 if r > 90 else r
def complementare(n):
    return 91 - n if 1 <= n <= 90 else 0
def specchio(n):
    if not 1 <= n <= 90: return 0
    r = 90 - n
    return 90 if r == 0 else r
def gemello(n): return 1 <= n <= 90 and n // 10 == n % 10
def primo(n):
    if n < 2: return False
    i = 2
    while i * i <= n:
        if n % i == 0: return False
        i += 1
    return True
def trend_sym(t): return "+" if t == 1 else "-" if t == -1 else "="

CICLO_TEORICO = 18.0

# Da inserire dopo la sezione CICLOMETRICHE RAMCO
def somma_teosofica(n):
    """Riduce il numero a una sola cifra (1-9)"""
    if not 1 <= n <= 90: return 0
    while n > 9:
        n = sum(int(d) for d in str(n))
    return n

def complementare_91(n):
    """Complementare a 91 (specchio cabalistico)"""
    return 91 - n if 1 <= n <= 90 else 0

def specchio_90(n):
    """Specchio a 90 (diverso dal diametrale)"""
    return 90 - n if 1 <= n <= 90 else 0

def triangolo_numerico(n):
    """Posizione nel triangolo numerico RAMCO (1-30)"""
    if not 1 <= n <= 90: return 0
    return ((n - 1) % 30) + 1
	
def analizza_multi_livello_parallelo(ruota, id_e, num_L0):
    """
    Genera e analizza tutti i livelli paralleli per un numero di L0.
    Ritorna dizionario con L0, L1, L2, L3, L4, L5 e i loro ritardi.
    """
    livelli = {
        "L0": num_L0,
        "L1": vertibile(num_L0),
        "L2": diametrale(num_L0),
        "L3": figura(num_L0) if figura(num_L0) > 0 else 90,  # Mappa 0→90
        "L4": (decina(num_L0) + 1) * 10,  # Primo numero della decina
        "L5": (decina_cab(num_L0) + 1) * 9 if decina_cab(num_L0) > 0 else 90
    }
    
    risultati = {}
    for liv, num in livelli.items():
        if 1 <= num <= 90:
            liv_idx = int(liv[1])  # 0,1,2,3,4,5
            risultati[liv] = {
                "numero": num,
                "ritardo": ritardo(num, ruota, liv_idx, id_e),
                "frequenza": frequenza(num, ruota, liv_idx, id_e),
                "ft": ((ritardo(num, ruota, liv_idx, id_e) - CICLO_TEORICO) / CICLO_TEORICO * 100)
            }
    return risultati
	
def coerenza_inter_livello(ruota, id_e):
    """
    Verifica la coerenza tra L0 e L1-L5 per tutti i numeri estratti.
    Ritorna lista di dizionari con semaforo di coerenza.
    """
    nums0, _, _ = get_liv(0)
    estratti_L0 = [nums0.get((id_e, ruota, p), 0) for p in range(1, 6)]
    
    risultati = []
    for pos, num_L0 in enumerate(estratti_L0, 1):
        if num_L0 == 0: continue
        
        analisi = analizza_multi_livello_parallelo(ruota, id_e, num_L0)
        
        # Calcola score di coerenza (ritardi simili = coerente)
        ritardi = [analisi[l]["ritardo"] for l in analisi if "ritardo" in analisi[l]]
        if len(ritardi) >= 2:
            deviazione = max(ritardi) - min(ritardi)
            if deviazione <= 5:
                semaforo = "🟢 ALTA"
            elif deviazione <= 15:
                semaforo = "🟡 MEDIA"
            else:
                semaforo = "🔴 BASSA"
        else:
            semaforo = "⚪ N/D"
            deviazione = 0
        
        risultati.append({
            "Posizione": pos,
            "L0": num_L0,
            "L1": analisi.get("L1", {}).get("numero", "-"),
            "L2": analisi.get("L2", {}).get("numero", "-"),
            "L3": analisi.get("L3", {}).get("numero", "-"),
            "L4": analisi.get("L4", {}).get("numero", "-"),
            "L5": analisi.get("L5", {}).get("numero", "-"),
            "Deviazione": deviazione,
            "Coerenza": semaforo
        })
    
    return risultati

def pattern_ramco(ruota, id_e, finestra=18):
    """
    Individua pattern di ripetizione tra livelli nelle ultime N estrazioni.
    Ritorna dizionario con pattern trovati.
    """
    nums0, _, ids = get_liv(0)
    id_start = max(id_e - finestra + 1, min(ids))
    
    pattern = {
        "ripetizioni_L0_L1": [],
        "ripetizioni_L0_L2": [],
        "cicli_completi": [],
        "numeri_caldi": Counter()
    }
    
    for id_curr in range(id_start, id_e + 1):
        estratti = [nums0.get((id_curr, ruota, p), 0) for p in range(1, 6)]
        for num in estratti:
            if num == 0: continue
            
            # Verifica se il vertibile/diametrale è uscito nelle 3 estrazioni successive
            for offset in range(1, 4):
                id_next = id_curr + offset
                if id_next > id_e: break
                
                estratti_next = [nums0.get((id_next, ruota, p), 0) for p in range(1, 6)]
                
                if vertibile(num) in estratti_next:
                    pattern["ripetizioni_L0_L1"].append({
                        "data_origine": id_curr,
                        "numero": num,
                        "vertibile": vertibile(num),
                        "colpi": offset
                    })
                
                if diametrale(num) in estratti_next:
                    pattern["ripetizioni_L0_L2"].append({
                        "data_origine": id_curr,
                        "numero": num,
                        "diametrale": diametrale(num),
                        "colpi": offset
                    })
            
            pattern["numeri_caldi"][num] += 1
    
    return pattern

# ===================== ARCHIVIO (cache testo + parse) =====================
_cache_txt, _cache_par = {}, {}

TTL_ARCHIVIO = 900  # secondi: poi ricontrolla se ci sono nuove estrazioni
_ora_txt = {}
HOOK_AGGIORNAMENTO = []  # funzioni che svuotano le cache di altri moduli

def scarica(liv):
    if liv in _cache_txt and time.time() - _ora_txt[liv] < TTL_ARCHIVIO:
        return _cache_txt[liv]
    try:
        r = requests.get(RAW[liv], timeout=30)
        r.raise_for_status()
    except requests.RequestException:
        if liv not in _cache_txt:
            raise
        _ora_txt[liv] = time.time()  # rete giù: tengo i dati precedenti
        return _cache_txt[liv]
    _ora_txt[liv] = time.time()
    if _cache_txt.get(liv) != r.text:
        _cache_txt[liv] = r.text
        _cache_par.pop(liv, None)
        _cache_class.clear()
        _cache_rg.clear()
        for f in HOOK_AGGIORNAMENTO:
            f()
    return _cache_txt[liv]

def parse_livello(testo):
    numeri, date, ids, cur = {}, {}, [], None
    for riga in testo.splitlines():
        if RE_SEP.match(riga): continue
        m = RE_HEADER.match(riga)
        if m:
            cur = int(m.group(1))
            ids.append(cur)
            date[cur] = f"{m.group(5)}-{m.group(4)}-{m.group(3)}"
            continue
        m = RE_RUOTA.match(riga)
        if m and cur is not None:
            for pos in range(5):
                numeri[(cur, m.group(1), pos + 1)] = int(m.group(2 + pos))
    return numeri, date, ids

def get_liv(liv):
    testo = scarica(liv)
    if liv not in _cache_par:
        _cache_par[liv] = parse_livello(testo)
    return _cache_par[liv]

def estratto(id_e, ruota, pos, liv):
    return get_liv(liv)[0].get((id_e, ruota, pos), 0)

def data_iso(id_e):
    return get_liv(0)[1].get(id_e, "")

# ===================== CLASSIFICA RITARDI (cache) =====================
_cache_class = {}

def classifica(id_e, ruota, liv):
    key = (id_e, ruota, liv)
    if key in _cache_class: return _cache_class[key]
    nums, _, ids = get_liv(liv)
    ult = {}
    for i in ids[::-1]:
        if i > id_e: continue
        usciti = {nums.get((i, ruota, p)) for p in range(1, 6)} - {0, None}
        for n in usciti:
            if n not in ult: ult[n] = i
    _cache_class[key] = (ult, ids[0] if ids else 1)
    return _cache_class[key]

def ultima_sortita(num, ruota, liv, id_e):
    ult, _ = classifica(id_e, ruota, liv)
    return ult.get(num)

def ritardo(num, ruota, liv, id_e):
    ult, first = classifica(id_e, ruota, liv)
    u = ult.get(num)
    return (id_e - u) if u is not None else (id_e - first)

def pos_numero_rit(id_e, ruota, num, liv):
    ult, first = classifica(id_e, ruota, liv)
    def rit(n):
        u = ult.get(n)
        return (id_e - u) if u is not None else (id_e - first)
    ordine = sorted(range(1, 91), key=lambda n: rit(n))
    return ordine.index(num) + 1

def frequenza(num, ruota, liv, id_e):
    nums, _, ids = get_liv(liv)
    return sum(1 for i in ids if i <= id_e and any(nums.get((i, ruota, p)) == num for p in range(1, 6)))

def rit_storico(num, ruota, liv, id_e):
    nums, _, ids = get_liv(liv)
    mx, cur = 0, 0
    for i in ids:
        if i > id_e: break
        if any(nums.get((i, ruota, p)) == num for p in range(1, 6)):
            mx = max(mx, cur)
            cur = 0
        else:
            cur += 1
    return max(mx, cur)

# ===================== ANALISI AVANZATA: DIAMETRALI / VERTIBILI / GEMELLE =====================
RUOTA_DIAM = {"BA": "NA", "NA": "BA", "CA": "PA", "PA": "CA", "FI": "RO", "RO": "FI",
              "GE": "TO", "TO": "GE", "MI": "VE", "VE": "MI", "NZ": "NZ"}
RUOTA_GEM = {"BA": "VE", "VE": "BA", "CA": "TO", "TO": "CA", "FI": "RO", "RO": "FI",
             "GE": "PA", "PA": "GE", "MI": "NA", "NA": "MI", "NZ": "NZ"}

def rit_diametrale(num, ruota, id_e):
    return ritardo(diametrale(num), RUOTA_DIAM.get(ruota, ruota), 0, id_e)

def rit_corr(num, ruota, id_e):
    return ritardo(num, RUOTA_GEM.get(ruota, ruota), 0, id_e)

def rit_vertibile(num, ruota, id_e):
    return ritardo(vertibile(num), ruota, 0, id_e)

# ===================== VERIFICA EMPIRICA ARCHIVI PARALLELI =====================
def verifica_coerenza_livelli(ruota, id_e, n_estrazioni=50):
    """Rileva EMPIRICAMENTE quale trasformazione genera ciascun archivio L1-L5."""
    _, _, ids = get_liv(0)
    ids_utili = [i for i in ids if i <= id_e][-int(n_estrazioni):]
    candidati = {
        "IDENTITA'": lambda n: n,
        "VERTIBILE": vertibile,
        "DIAMETRALE": diametrale,
        "COMPLEMENTARE 91-n": complementare,
        "SPECCHIO 90-n": specchio,
    }
    report = []
    for liv in range(1, 6):
        conteggi = {nome: 0 for nome in candidati}
        tot = 0
        for i in ids_utili:
            for pos in range(1, 6):
                n0 = estratto(i, ruota, pos, 0)
                nl = estratto(i, ruota, pos, liv)
                if n0 < 1 or nl < 1: continue
                tot += 1
                for nome, fn in candidati.items():
                    if fn(n0) == nl:
                        conteggi[nome] += 1
        best = max(conteggi, key=conteggi.get)
        pct = round(conteggi[best] / tot * 100, 1) if tot else 0
        report.append({"Livello": f"L{liv}",
                       "Trasformazione rilevata": best,
                       "Corrispondenza": f"{pct}%",
                       "Campioni": tot})
    return report

# ===================== DATACLASS =====================
@dataclass
class DatoML:
    ruota: str
    pos: int
    num: list
    rit: list
    rit_stor: list
    fre: list
    ft: list
    trend: list
    forza: list
    pos_class: list
    scompenso: int
    liv_piu_rit: int
    diam_l0: int

@dataclass
class Suggerimento:
    ruota: str
    num_l0: int
    num_gioco: int
    livello: str
    ft: float
    ritardo: int
    scompenso: int
    forza: float
    confidenza: str
    colpi: int
    priorita: int
    diametrale: int

# ===================== FASE 3 =====================
def calcola_confidenza(ft, s, f):
    p = 40 if ft >= 300 else 30 if ft >= 200 else 20 if ft >= 150 else 10 if ft >= 100 else 0
    p += 30 if s >= 50 else 20 if s >= 30 else 10 if s >= 15 else 0
    p += 30 if f >= 700 else 20 if f >= 500 else 10 if f >= 300 else 0
    return "ALTA" if p >= 70 else "MEDIA" if p >= 40 else "BASSA"

def calcola_colpi(ft, rit):
    c = 10 if ft >= 300 else 8 if ft >= 200 else 6 if ft >= 150 else 5 if ft >= 100 else 3
    c += 2 if rit >= 50 else 1 if rit >= 30 else 0
    return min(c, 12)

def calcola_priorita(ft, s):
    p = 50 if ft >= 300 else 30 if ft >= 200 else 15 if ft >= 150 else 5 if ft >= 100 else 0
    p += 30 if s >= 50 else 15 if s >= 30 else 5 if s >= 15 else 0
    return p

def forza_livello(ft, rit, fre, rit_stor):
    bonus = 20 if (rit_stor > 0 and rit >= rit_stor * 0.9) else 0
    return ft + rit * 2 + fre * 0.5 + bonus

# ===================== ANALISI MULTI-LIVELLO =====================
def analizza_multi_livello(numL0, numL1, numL2, numL3, numL4, numL5, ruota, pos, id_e):
    nums_l = [numL1, numL2, numL3, numL4, numL5]
    rit = [ritardo(n, ruota, 0, id_e) for n in nums_l]
    rit_p = [ritardo(n, ruota, 0, id_e - 1) for n in nums_l]
    rit_s = [rit_storico(n, ruota, 0, id_e) for n in nums_l]
    fre = [frequenza(n, ruota, 0, id_e) for n in nums_l]
    ft = [((r - CICLO_TEORICO) / CICLO_TEORICO * 100) if CICLO_TEORICO > 0 else -999 for r in rit]
    trend = [1 if rit[l] > rit_p[l] else (-1 if rit[l] < rit_p[l] else 0) for l in range(5)]
    forza = [forza_livello(ft[l], rit[l], fre[l], rit_s[l]) for l in range(5)]
    pos_cl = [pos_numero_rit(id_e, ruota, n, 0) for n in nums_l]
    scomp = max(rit) - min(rit)
    liv_max = max(range(5), key=lambda l: rit[l]) + 1
    return DatoML(ruota, pos, [numL0] + nums_l, rit, rit_s, fre, ft, trend, forza, pos_cl, scomp, liv_max, diametrale(numL0))

def analizza_e_suggerisci(d):
    i = max(range(5), key=lambda l: d.ft[l])
    ft, rz, fz = d.ft[i], d.rit[i], d.forza[i]
    pri = calcola_priorita(ft, d.scompenso)
    if pri <= 0: return None
    return Suggerimento(d.ruota, d.num[0], d.num[i + 1], f"L{i + 1}", ft, rz, d.scompenso, fz,
                        calcola_confidenza(ft, d.scompenso, fz), calcola_colpi(ft, rz), pri, diametrale(d.num[i + 1]))

def analizza_ruota(ruota, id_e):
    dati_ml, sugg = [], []
    for pos in range(1, 6):
        n = [estratto(id_e, ruota, pos, l) for l in range(6)]
        if n[0] == 0: continue
        d = analizza_multi_livello(*n, ruota, pos, id_e)
        dati_ml.append(d)
        s = analizza_e_suggerisci(d)
        if s: sugg.append(s)
    sugg.sort(key=lambda s: -s.priorita)
    return dati_ml, sugg

def run_analisi(ruote_sel, id_e_req=None):
    _, _, ids0 = get_liv(0)
    id_e = min(int(id_e_req), max(ids0)) if id_e_req else max(ids0)
    ruote = RUOTE if not ruote_sel else [r.strip().upper() for r in ruote_sel.split(",") if r.strip().upper() in RUOTE]
    dati_ml, sugg = [], []
    for ruota in ruote:
        d, s = analizza_ruota(ruota, id_e)
        dati_ml += d
        sugg += s
    sugg.sort(key=lambda s: -s.priorita)
    return id_e, dati_ml, sugg

# ===================== CONVERGENZE =====================
def convergenze_multi_ruota(id_e):
    conv = {}
    for ruota in RUOTE:
        for pos in range(1, 6):
            n5 = estratto(id_e, ruota, pos, 5)
            if n5 < 1: continue
            rit = ritardo(n5, ruota, 0, id_e)
            ft = (rit - CICLO_TEORICO) / CICLO_TEORICO * 100
            fre = frequenza(n5, ruota, 0, id_e)
            fz = forza_livello(ft, rit, fre, rit_storico(n5, ruota, 0, id_e))
            c = conv.setdefault(n5, {"num": n5, "ruote": [], "n": 0, "somma_rit": 0, "somma_forza": 0, "max_rit": 0})
            c["ruote"].append(ruota)
            c["n"] += 1
            c["somma_rit"] += rit
            c["somma_forza"] += fz
            c["max_rit"] = max(c["max_rit"], rit)
    out = []
    for c in conv.values():
        nr = len(set(c["ruote"]))
        if nr < 2: continue
        c["n_ruote"] = nr
        c["ruote_str"] = ",".join(sorted(set(c["ruote"])))
        c["rit_medio"] = round(c["somma_rit"] / c["n"], 1)
        c["forza_media"] = round(c["somma_forza"] / c["n"], 0)
        c["segnale"] = "⭐⭐⭐ FORTE" if nr >= 4 else "⭐⭐ MEDIO-FORTE" if nr >= 3 else "⭐ MEDIO"
        out.append(c)
    return sorted(out, key=lambda x: -x["n_ruote"])

# ===================== PIRAMIDE RITARDI =====================
def piramide_ritardi(ruote_input, id_e, top_n_per_ruota=10):
    nums, _, ids = get_liv(0)
    if isinstance(ruote_input, str):
        if ruote_input.strip().upper() in RUOTE:
            ruote = [ruote_input.strip().upper()]
        else:
            ruote = RUOTE
    elif isinstance(ruote_input, list):
        ruote = [r.strip().upper() for r in ruote_input if r.strip().upper() in RUOTE]
        if not ruote: ruote = RUOTE
    else:
        ruote = RUOTE
    
    out_totale = []
    for ruota in ruote:
        ultima, freq = {}, {}
        for i in ids[::-1]:
            if i > id_e: continue
            usc = [nums.get((i, ruota, p), 0) for p in range(1, 6)]
            usc = sorted(n for n in usc if n)
            m = len(usc)
            for a in range(m):
                for b in range(a + 1, m):
                    p = (usc[a], usc[b])
                    freq[p] = freq.get(p, 0) + 1
                    if p not in ultima: ultima[p] = i
        out_ruota = [{"ruota": ruota, "num1": p[0], "num2": p[1], "rit": id_e - u, "freq": freq[p], "ultima": u} for p, u in ultima.items()]
        out_ruota.sort(key=lambda x: -x["rit"])
        out_totale.extend(out_ruota[:top_n_per_ruota])
    out_totale.sort(key=lambda x: -x["rit"])
    return out_totale

# ===================== PROGRESSIONE / PIANI / BACKTEST =====================
FIB = [1, 2, 3, 5, 8, 13, 21, 34, 55, 89]

def progressione_fibonacci(colpi=10): return FIB[:colpi]
def somma_prog(colpi): return sum(FIB[:colpi])

def piano_da_sugg(sugg, solo_alta=True):
    alta = [s for s in sugg if s.confidenza == "ALTA"]
    if solo_alta and not alta: return None
    if len(alta) >= 2 and alta[0].num_gioco != alta[1].num_gioco:
        return {"tipo": "Ambo", "numeri": [alta[0].num_gioco, alta[1].num_gioco], "colpi": max(alta[0].colpi, alta[1].colpi), "ruota": alta[0].ruota}
    top = alta[0] if alta else sugg[0]
    return {"tipo": "Estratto", "numeri": [top.num_gioco], "colpi": top.colpi, "ruota": top.ruota}

def verifica_piano(id_p, ruota, numeri, tipo, max_colpi):
    nums0, _, ids0 = get_liv(0)
    ids = set(ids0)
    for off in range(1, max_colpi + 1):
        id_c = id_p + off
        if id_c not in ids: break
        estr = {nums0.get((id_c, ruota, p), 0) for p in range(1, 6)}
        hit = len(set(numeri) & estr)
        if tipo == "Ambo" and hit >= 2: return "USCITO", off
        if tipo == "Estratto" and hit >= 1: return "USCITO", off
    return "NON USCITO", None

def _riga_backtest(id_p, p, esito, colpo):
    spesi = somma_prog(colpo if esito == "USCITO" else p["colpi"])
    if esito == "USCITO" and colpo:
        idx = min(colpo - 1, len(FIB) - 1)
        vinc = round(FIB[idx] * (250 if p["tipo"] == "Ambo" else 11.23), 1)
    else:
        vinc = 0
    return {"id": id_p, "data": data_iso(id_p), "gioco": p["tipo"], "numeri": "-".join(f"{n:02d}" for n in p["numeri"]),
            "colpi_prev": p["colpi"], "esito": esito, "colpo_uscita": colpo if colpo else "-", "spesa": spesi, "vincita": vinc}

def backtest(ruota, n_draws=20, solo_alta=True, controllo_random=True, seed=42):
    rng = random.Random(seed)
    _, _, ids0 = get_liv(0)
    finestra = sorted(ids0)[-(n_draws + 1):-1]
    ris = []
    for id_p in finestra:
        _, sugg = analizza_ruota(ruota, id_p)
        if not sugg: continue
        p = piano_da_sugg(sugg, solo_alta)
        if p is None: continue
        if id_p + p["colpi"] > max(ids0): continue  # piano non ancora concluso
        esito, colpo = verifica_piano(id_p, ruota, p["numeri"], p["tipo"], p["colpi"])
        ris.append(_riga_backtest(id_p, p, esito, colpo))
        if controllo_random:
            if p["tipo"] == "Ambo":
                nr = rng.sample(range(1, 91), 2)
                tr = "Ambo-RND"
            else:
                nr = [rng.randint(1, 90)]
                tr = "Estratto-RND"
            er, cr = verifica_piano(id_p, ruota, nr, p["tipo"], p["colpi"])
            riga = _riga_backtest(id_p, p | {"numeri": nr}, er, cr)
            riga["gioco"] = tr
            ris.append(riga)
    return ris

def statistiche_backtest(ris):
    tot = len([r for r in ris if not r["gioco"].endswith("-RND")])
    usc = sum(1 for r in ris if r["esito"] == "USCITO" and not r["gioco"].endswith("-RND"))
    spesa = sum(r["spesa"] for r in ris)
    vinc = sum(r["vincita"] for r in ris)
    roi = ((vinc - spesa) / spesa * 100) if spesa else 0
    righe = []
    for t in ("Ambo", "Estratto", "Ambo-RND", "Estratto-RND"):
        sub = [r for r in ris if r["gioco"] == t]
        if not sub: continue
        u = sum(1 for r in sub if r["esito"] == "USCITO")
        sp = sum(r["spesa"] for r in sub)
        vi = sum(r["vincita"] for r in sub)
        ro = ((vi - sp) / sp * 100) if sp else 0
        righe.append(f"   {t}: {u}/{len(sub)} usciti · spesa €{sp} · vincita €{vi:.0f} · ROI {ro:+.1f}%")
    return tot, usc, spesa, vinc, roi, righe

# ===================== REPORT =====================
def genera_report(sugg):
    if not sugg: return "Nessun suggerimento generato."
    alta = [s for s in sugg if s.confidenza == "ALTA"]
    top = sugg[0]
    out = ["🎲 PIANO DI GIOCO CONSIGLIATO", ""]
    if len(alta) >= 2:
        out += ["🥇 GIOCO PRINCIPALE (Confidenza: ALTA)", f"Ruota: {alta[0].ruota}",
                f"Numeri: {alta[0].num_gioco:02d} - {alta[1].num_gioco:02d}", "Tipo: Ambo",
                f"Colpi: {max(alta[0].colpi, alta[1].colpi)}", "Motivazione:",
                f"- {alta[0].num_gioco:02d}: FT {alta[0].ft:.1f}% + {alta[0].livello} + Forza {alta[0].forza:.0f} + Scompenso {alta[0].scompenso}",
                f"- {alta[1].num_gioco:02d}: FT {alta[1].ft:.1f}% + {alta[1].livello} + Forza {alta[1].forza:.0f} + Scompenso {alta[1].scompenso}", ""]
    else:
        out += ["🥇 GIOCO PRINCIPALE (Confidenza: " + top.confidenza + ")", f"Ruota: {top.ruota}",
                f"Numeri: {top.num_gioco:02d}", "Tipo: Estratto", f"Colpi: {top.colpi}", "Motivazione:",
                f"- FT {top.ft:.1f}% segnale più forte ({top.livello})", ""]
    sec = alta[0] if alta else top
    out += ["🥈 GIOCO SECONDARIO (Confidenza: MEDIA-ALTA)", f"Ruota: {sec.ruota}",
            f"Numeri: {sec.num_gioco:02d} - {sec.diametrale:02d} (diametrale)", "Tipo: Ambo", f"Colpi: {sec.colpi + 2}",
            "Motivazione:", f"- {sec.num_gioco:02d}: numero principale · {sec.diametrale:02d} suo diametrale", ""]
    out += ["🥉 GIOCO TERZIARIO (Confidenza: MEDIA)", f"Ruota: {top.ruota}",
            f"Numeri: {top.num_gioco:02d} (estratto semplice)", "Tipo: Estratto", f"Colpi: {top.colpi}",
            "Motivazione:", f"- FT {top.ft:.1f}% è il segnale più forte dell'analisi", "", "🎯 CONCLUSIONE OPERATIVA",
            f"Il numero più forte: {top.num_gioco:02d} su {top.ruota} {top.livello} - FT {top.ft:.1f}%, Forza {top.forza:.0f}, Scompenso {top.scompenso}",
            "Gioco consigliato:",
            (f"AMBO {alta[0].num_gioco:02d}-{alta[1].num_gioco:02d} su {alta[0].ruota}" if len(alta) >= 2 else f"ESTRATTO {top.num_gioco:02d} su {top.ruota}"),
            "Progressione: 1-2-3-5-8-13-21-34", "", "⚠️ Gioco aleatorio: nessuna statistica garantisce l'uscita. Punta solo cifre che sei disposto a perdere."]
    return "\n".join(out)

# ===================== DEBUG CALIBRAZIONE =====================
def debug_calibrazione():
    _, _, ids0 = get_liv(0)
    id_e = max(ids0)
    out = [f"id_e = {id_e}  (statistiche su archivio REALE L0, concorso corrente incluso)"]
    for num, atteso in [(89, 49), (53, 51), (60, 40), (55, 16), (77, 55), (90, 13)]:
        u = ultima_sortita(num, "NA", 0, id_e)
        rit = (id_e - u) if u else "MAI"
        ok = "✔" if rit == atteso else "✘"
        out.append(f"{ok} NA num {num:02d}: ultima={u} -> rit={rit} (VBA: {atteso})")
    return "\n".join(out)

# =========================================================================
# LOGICA RAMCO + LABORATORIO v2
# =========================================================================
_cache_rg = {}

def ritardi_gruppi(ruota, id_e):
    key = (ruota, id_e)
    if key in _cache_rg: return _cache_rg[key]
    nums, _, ids = get_liv(0)
    rf, rc, rd, rk = {}, {}, {}, {}
    for i in ids[::-1]:
        if i > id_e: continue
        if len(rf) == 10 and len(rc) == 10 and len(rd) == 9 and len(rk) == 10: break
        for p in range(1, 6):
            n = nums.get((i, ruota, p), 0)
            if not n: continue
            rf.setdefault(figura(n), id_e - i)
            rc.setdefault(cadenza(n), id_e - i)
            rd.setdefault(decina(n), id_e - i)
            rk.setdefault(decina_cab(n), id_e - i)
    res = (rf, rc, rd, rk)
    _cache_rg[key] = res
    return res

def numero_piu_ritardatario_con(ruota, id_e, pred):
    ult, first = classifica(id_e, ruota, 0)
    def rit(n):
        u = ult.get(n)
        return (id_e - u) if u is not None else (id_e - first)
    cand = [n for n in range(1, 91) if pred(n)]
    return max(cand, key=rit) if cand else None

def ft_di(n, ruota, id_e):
    r = ritardo(n, ruota, 0, id_e)
    return ((r - CICLO_TEORICO) / CICLO_TEORICO * 100) if CICLO_TEORICO > 0 else -999

def regola_top_ritardatario(ruota, id_e): return [numero_piu_ritardatario_con(ruota, id_e, lambda n: True)]
def regola_figura_forte(ruota, id_e):
    rf = ritardi_gruppi(ruota, id_e)[0]
    f = max(range(10), key=lambda v: rf.get(v, 9999))
    n = numero_piu_ritardatario_con(ruota, id_e, lambda x: figura(x) == f)
    return [n] if n else []
def regola_cadenza_forte(ruota, id_e):
    rc = ritardi_gruppi(ruota, id_e)[1]
    c = max(range(10), key=lambda v: rc.get(v, 9999))
    n = numero_piu_ritardatario_con(ruota, id_e, lambda x: cadenza(x) == c)
    return [n] if n else []
def regola_decina_forte(ruota, id_e):
    rd = ritardi_gruppi(ruota, id_e)[2]
    d = max(range(9), key=lambda v: rd.get(v, 9999))
    n = numero_piu_ritardatario_con(ruota, id_e, lambda x: decina(x) == d)
    return [n] if n else []
def regola_cab_forte(ruota, id_e):
    rk = ritardi_gruppi(ruota, id_e)[3]
    k = max(range(10), key=lambda v: rk.get(v, 9999))
    n = numero_piu_ritardatario_con(ruota, id_e, lambda x: decina_cab(x) == k)
    return [n] if n else []
def regola_ft250(ruota, id_e):
    n = numero_piu_ritardatario_con(ruota, id_e, lambda x: ft_di(x, ruota, id_e) >= 250)
    return [n] if n else []
def regola_primi_ft(ruota, id_e):
    n = numero_piu_ritardatario_con(ruota, id_e, lambda x: primo(x) and ft_di(x, ruota, id_e) >= 150)
    return [n] if n else []
def regola_gemelli_ft(ruota, id_e):
    n = numero_piu_ritardatario_con(ruota, id_e, lambda x: gemello(x) and ft_di(x, ruota, id_e) >= 150)
    return [n] if n else []
def regola_primi_figura(ruota, id_e):
    rf = ritardi_gruppi(ruota, id_e)[0]
    f = max(range(10), key=lambda v: rf.get(v, 9999))
    n = numero_piu_ritardatario_con(ruota, id_e, lambda x: primo(x) and figura(x) == f and ft_di(x, ruota, id_e) >= 150)
    return [n] if n else []
def regola_primi_cab(ruota, id_e):
    rk = ritardi_gruppi(ruota, id_e)[3]
    k = max(range(10), key=lambda v: rk.get(v, 9999))
    n = numero_piu_ritardatario_con(ruota, id_e, lambda x: primo(x) and decina_cab(x) == k and ft_di(x, ruota, id_e) >= 150)
    return [n] if n else []
def regola_convergenza_figura(ruota, id_e):
    conv = [f for f in range(10) if sum(1 for r in RUOTE if ritardi_gruppi(r, id_e)[0].get(f, 9999) >= 15) >= 2]
    if not conv: return []
    f = max(conv, key=lambda v: ritardi_gruppi(ruota, id_e)[0].get(v, 0))
    n = numero_piu_ritardatario_con(ruota, id_e, lambda x: figura(x) == f)
    return [n] if n else []

REGOLE_LAB = {
    "Top Ritardatario": regola_top_ritardatario, "Figura Forte": regola_figura_forte,
    "Cadenza Forte": regola_cadenza_forte, "Decina Forte": regola_decina_forte,
    "Decina Cab. Forte": regola_cab_forte, "FT>=250": regola_ft250,
    "Primi FT>=150": regola_primi_ft, "Gemelli FT>=150": regola_gemelli_ft,
    "PRIMI+FIGURA": regola_primi_figura, "PRIMI+CAB": regola_primi_cab,
    "Convergenza Figura": regola_convergenza_figura,
}

def laboratorio_regole(ruote_sel, n_draws=50, colpi=10, seed=42):
    rng = random.Random(seed)
    _, _, ids0 = get_liv(0)
    ruote = ([r.strip().upper() for r in ruote_sel.split(",") if r.strip().upper() in RUOTE] if ruote_sel else RUOTE)
    finestra = sorted(ids0)[-(n_draws + colpi):-colpi]  # solo piani conclusi
    acc = {nome: {"tot": 0, "usc": 0, "spesa": 0.0, "vinc": 0.0, "tot_r": 0, "usc_r": 0, "spesa_r": 0.0, "vinc_r": 0.0} for nome in REGOLE_LAB}
    for ruota in ruote:
        for id_p in finestra:
            nr = [rng.randint(1, 90)]
            for nome, fn in REGOLE_LAB.items():
                a = acc[nome]
                nums = fn(ruota, id_p)
                er, cr = verifica_piano(id_p, ruota, nr, "Estratto", colpi)
                a["tot_r"] += 1
                a["spesa_r"] += somma_prog(cr if er == "USCITO" else colpi)
                if er == "USCITO":
                    a["usc_r"] += 1
                    a["vinc_r"] += round(FIB[min(cr - 1, len(FIB) - 1)] * 11.23, 1)
                if not nums: continue
                e, c = verifica_piano(id_p, ruota, nums, "Estratto", colpi)
                a["tot"] += 1
                a["spesa"] += somma_prog(c if e == "USCITO" else colpi)
                if e == "USCITO":
                    a["usc"] += 1
                    a["vinc"] += round(FIB[min(c - 1, len(FIB) - 1)] * 11.23, 1)
    out = []
    for nome, a in acc.items():
        roi = ((a["vinc"] - a["spesa"]) / a["spesa"] * 100) if a["spesa"] else 0
        roi_r = ((a["vinc_r"] - a["spesa_r"]) / a["spesa_r"] * 100) if a["spesa_r"] else 0
        out.append({"Regola": nome, "Piani": a["tot"], "Usciti": a["usc"], "Hit%": round(a["usc"] / a["tot"] * 100, 1) if a["tot"] else 0,
                    "ROI": f"{roi:+.1f}%", "Hit% RND": round(a["usc_r"] / a["tot_r"] * 100, 1) if a["tot_r"] else 0,
                    "ROI RND": f"{roi_r:+.1f}%", "Edge": "✅" if roi > roi_r else "❌"})
    return out

# =========================================================================
# CICLI CONFIGURABILI
# =========================================================================
LUNG_CICLO = 18
TREND_CICLI = 5
SOGLIA_HOT = 1
SOGLIA_GAP = 3
SOGLIA_COPERTI = 16
MAPPA_CICLI = 4
NUM_SCANS_CG = 10
RUOTE_CG = RUOTE[:10]

def _finestra_cicli(ncicli, id_e=None):
    _, _, ids0 = get_liv(0)
    fin = max(ids0) if id_e is None else min(int(id_e), max(ids0))
    ncmax = (fin - min(ids0) + 1) // LUNG_CICLO
    nc = max(3, min(int(ncicli), ncmax))
    return fin - nc * LUNG_CICLO + 1, fin, nc

def matrice_cicli(ruota, Ini, fin, nc):
    nums = get_liv(0)[0]
    pres = [[0] * 91 for _ in range(nc + 1)]
    for c in range(1, nc + 1):
        a = Ini + (c - 1) * LUNG_CICLO
        for i in range(a, a + LUNG_CICLO):
            for p in range(1, 6):
                n = nums.get((i, ruota, p), 0)
                if n: pres[c][n] = 1
    return pres

def stat_finestra(ruota, num, Ini, fin):
    nums = get_liv(0)[0]
    ult, first = classifica(fin, ruota, 0)
    u = ult.get(num)
    rit = (fin - u) if u is not None else (fin - first)
    fre, prev, ritmax = 0, None, 0
    for i in range(Ini, fin + 1):
        if any(nums.get((i, ruota, p), 0) == num for p in range(1, 6)):
            fre += 1
            if prev is not None: ritmax = max(ritmax, i - prev)
            prev = i
    ritmax = max(ritmax, fin - prev) if prev is not None else (fin - Ini + 1)
    return rit, ritmax, fre

def analisi_cicli(ruota, ncicli=18, id_e=None):
    Ini, fin, nc = _finestra_cicli(ncicli, id_e)
    pres = matrice_cicli(ruota, Ini, fin, nc)
    neciclo = fin - Ini
    numeri = []
    for n in range(1, 91):
        rit, ritmax, fre = stat_finestra(ruota, n, Ini, fin)
        media = (neciclo + 1) // fre if fre > 0 else neciclo + 1
        gap = max(ritmax - rit, 0)
        coperti = sum(pres[c][n] for c in range(1, nc + 1))
        trend = sum(pres[c][n] for c in range(nc - TREND_CICLI + 1, nc + 1))
        mappa = "".join("O" if pres[c][n] else "." for c in range(nc - MAPPA_CICLI + 1, nc + 1))
        dmax = cur = 0
        for c in range(1, nc + 1):
            if pres[c][n] == 0:
                cur += 1
                dmax = max(dmax, cur)
            else:
                cur = 0
        att = 0
        for c in range(nc, 0, -1):
            if pres[c][n] == 0: att += 1
            else: break
        score = 0
        if rit == ritmax: score += 1
        if 0 < gap <= SOGLIA_GAP: score += 1
        if (fre - nc) > 0: score += 1
        if media > 0 and rit >= 2 * media: score += 1
        if trend <= SOGLIA_HOT: score += 1
        if coperti >= SOGLIA_COPERTI: score += 1
        if dmax > 0 and att >= dmax - 1: score += 1
        urg = 0
        if dmax > 0 and att >= dmax - 1: urg += 1
        if 0 < gap <= SOGLIA_GAP: urg += 1
        if trend >= 2: urg += 1
        note = []
        if rit == ritmax: note.append("RitMax")
        if media > 0 and rit >= 2 * media: note.append("FuoriRit")
        if trend <= SOGLIA_HOT: note.append("Pausa")
        if 0 < gap <= SOGLIA_GAP: note.append("Vic.Rec")
        if dmax >= 6: note.append("Dig.Crit")
        if dmax > 0 and att >= dmax - 1: note.append("Compenso")
        if urg == 3: note.append("URG.MAX")
        numeri.append({"Num": n, "Rit": rit, "RitMax": ritmax, "Freq": fre, "SComp": fre - nc, "Coperti": coperti, "Media": media,
                       "FuoriRit": "SI" if (media > 0 and rit >= 2 * media) else "-", "Trend": f"{trend}/{TREND_CICLI}", "Gap": gap,
                       "Score": score, "DMax": dmax, "DAtt": att, "Urg": f"{urg}/3", "Mappa": mappa, "Note": " ".join(note)})
    numeri.sort(key=lambda x: (-x["Score"], -int(x["Urg"].split("/")[0]), -x["Rit"]))
    
    evC = hC = evT = hT = base = 0
    for n in range(1, 91):
        ass = db = 0
        for c in range(1, nc - 2):
            if pres[c][n] == 0:
                ass += 1
                db = max(db, ass)
            else:
                ass = 0
            hit3 = pres[c + 1][n] or pres[c + 2][n] or pres[c + 3][n]
            if hit3: base += 1
            if db > 0 and ass >= (db - 1):
                evC += 1
                if hit3: hC += 1
            tw = sum(pres[w][n] for w in range(max(1, c - TREND_CICLI + 1), c + 1))
            if tw <= SOGLIA_HOT:
                evT += 1
                if hit3: hT += 1
    totEv = 90 * (nc - 3)
    pBase = round(base * 100 / totEv, 1) if totEv else 0
    pComp = round(hC * 100 / evC, 1) if evC else 0
    pTrend = round(hT * 100 / evT, 1) if evT else 0
    
    dec = {}
    for d in range(9):
        grp = [x for x in numeri if (x["Num"] - 1) // 10 == d]
        dec[d] = (sum(x["Score"] for x in grp), sum(1 for x in grp if x["Score"] >= 4))
    decine = []
    for pos, d in enumerate(sorted(range(9), key=lambda v: -dec[v][0]), 1):
        lo, hi = d * 10 + 1, d * 10 + 10
        note = "<<< DECINA PIU' MATURA" if pos == 1 else ("più candidati forti" if dec[d][1] >= 2 else "-")
        decine.append({"Pos": pos, "Range": f"{lo:02d}-{hi:02d}", "ScoreTot": dec[d][0], "Cand": dec[d][1], "Note": note})
    
    header = (f"🌀 ANALISI CICLICA su {ruota} · {nc} cicli da 18 estr. · concorsi {Ini}→{fin}\n"
              f"BACKTEST 3 CICLI · base uscita entro 3 cicli = {pBase}%\n"
              f"• COMPENSO CICLICO: {evC} eventi · centri {hC} · affid. {pComp}% {'✅' if pComp > pBase else '❌'}\n"
              f"• TREND BASSO: {evT} eventi · centri {hT} · affid. {pTrend}% {'✅' if pTrend > pBase else '❌'}")
    cg = analisi_capogioco(Ini, fin)
    corr = correlazione_ruote(ruota, Ini, fin, nc, numeri)
    t = numeri[:3]
    alt = next((x["Num"] for x in numeri if x["Urg"] == "3/3"), 0)
    footer = (f"🎯 SUGGERITORE UNIFICATO ({ruota})\n"
              f"AMBATA: {t[0]['Num']:02d} (Score {t[0]['Score']}/7 {t[0]['Note']})\n"
              f"AMBO: {t[0]['Num']:02d}-{t[1]['Num']:02d} · TERNO: {t[0]['Num']:02d}-{t[1]['Num']:02d}-{t[2]['Num']:02d}\n"
              + (f"ALTERNATIVA URGENZA MAX: {alt:02d}\n" if alt and alt != t[0]["Num"] else "")
              + f"👑 CAPOGIOCO: {cg['best']:02d} (Score CG {cg['score_best']} · Persistenza {cg['ind_best']} · {cg['note_best']})\n"
              f"SOLIDI ({cg['livello']}/{NUM_SCANS_CG} Top15): " + ", ".join(f"{s:02d}" for s in cg['solidi'][:6]) + "\n"
              + f"🔗 RUOTA GEMELLA: {corr['gemella']} (divergenza {corr['dist']}) · top3: {', '.join(corr['top3'])}\n"
              + f"NUMERI D'ORO: {', '.join(f'{g:02d}' for g in corr['oro']) or 'nessuno'}\n"
              "ℹ️ Indicatore estremo: usalo come filtro finale sul Consiglio Statistico.")
    return {"numeri": numeri, "top10": numeri[:10], "decine": decine, "header": header, "footer": footer}

def _scan_cg(Ini, fineScan):
    nums = get_liv(0)[0]
    visti = {cg: set() for cg in range(1, 91)}
    da = {cg: Ini for cg in range(1, 91)}
    maxciclo = {cg: 0 for cg in range(1, 91)}
    for draw in range(Ini + 1, fineScan + 1):
        for w in RUOTE_CG:
            cq = [nums.get((draw, w, e), 0) for e in range(1, 6)]
            for cg in cq:
                if 1 <= cg <= 90:
                    s = visti[cg]
                    for kk in cq:
                        if kk: s.add(kk)
                    if len(s) == 90:
                        dur = draw - da[cg]
                        if dur > maxciclo[cg]: maxciclo[cg] = dur
                        da[cg] = draw + 1
                        s.clear()
    score, cmO, durO, maxO, zona, pres36 = {}, {}, {}, {}, {}, {}
    for cg in range(1, 91):
        app = 1 if cg in visti[cg] else 0
        cm = 89 - (len(visti[cg]) - app)
        pts = 12 if cm <= 5 else 9 if cm <= 10 else 6 if cm <= 20 else 3 if cm <= 30 else 0
        durata = fineScan - da[cg]
        zona[cg] = "NO"
        if maxciclo[cg] > 0 and durata >= maxciclo[cg] * 0.9:
            pts += 15
            zona[cg] = "SI"
        w36 = sum(1 for w in RUOTE_CG if any(nums.get((i, w, p), 0) == cg for i in range(max(1, fineScan - 36), fineScan + 1) for p in range(1, 6)))
        pts += 12 if w36 >= 4 else 8 if w36 >= 2 else 4 if w36 == 1 else 0
        rit = ritardo(cg, "NZ", 0, fineScan)
        pts += 6 if rit >= 25 else 4 if rit >= 15 else 2 if rit >= 8 else 0
        if maxciclo[cg] > 0:
            r = durata / maxciclo[cg]
            if 0.6 <= r <= 0.85: pts += 10
        score[cg] = pts
        cmO[cg] = cm
        durO[cg] = durata
        maxO[cg] = maxciclo[cg]
        pres36[cg] = w36
    return score, cmO, durO, maxO, zona

def analisi_capogioco(Ini, fin):
    persist = {n: 0 for n in range(1, 91)}
    indp = {n: 0 for n in range(1, 91)}
    base = None
    rank0 = {}
    for k in range(NUM_SCANS_CG):
        fineScan = fin - k
        score, cmO, durO, maxO, zona = _scan_cg(Ini, fineScan)[:5]
        top15 = sorted(range(1, 91), key=lambda x: -score[x])[:15]
        for j, n in enumerate(top15, 1):
            persist[n] += 1
            indp[n] += (16 - j) * (NUM_SCANS_CG - k)
        if k == 0:
            base = (score, cmO, durO, maxO, zona)
            rank0 = {n: j for j, n in enumerate(top15, 1)}
    livello, solidi = 0, []
    for liv in range(NUM_SCANS_CG, 3, -1):
        solidi = [n for n in range(1, 91) if persist[n] >= liv]
        if solidi:
            livello = liv
            break
    solidi.sort(key=lambda n: -indp[n])
    best = solidi[0] if solidi else 0
    score, cmO, durO, maxO, zona = base
    note = ""
    if best:
        if zona[best] == "SI": note += "ZONA RECORD "
        if maxO[best] > 0 and 0.6 <= durO[best] / maxO[best] <= 0.85: note += "FASCIA ORO "
    return {"best": best, "score_best": score.get(best, 0), "ind_best": indp.get(best, 0), "note_best": note.strip() or "-", "solidi": solidi, "livello": livello}

def correlazione_ruote(ruota_princ, Ini, fin, nc, numeri):
    dati = {}
    for r in RUOTE_CG:
        pres = matrice_cicli(r, Ini, fin, nc)
        vs = {}
        vp = {}
        for n in range(1, 91):
            rit, ritmax, fre = stat_finestra(r, n, Ini, fin)
            s = 1 if rit == ritmax else 0
            media = (fin - Ini + 1) // fre if fre > 0 else (fin - Ini + 1)
            if media > 0 and rit >= 2 * media: s += 1
            if rit > 50: s += 1
            if rit > 100: s += 1
            vs[n] = s
            vp[n] = sum(pres[c][n] for c in range(nc - 2, nc + 1))
        dati[r] = (vs, vp)
    vp0, vs0 = dati[ruota_princ] if ruota_princ in dati else dati["NA"]
    dists = {}
    for r in RUOTE_CG:
        if r == ruota_princ: continue
        vs, vp = dati[r]
        dists[r] = sum(abs(vs0[n] - vs[n]) + 2 * abs(vp0[n] - vp[n]) for n in range(1, 91))
    ord_r = sorted(dists, key=lambda r: dists[r])
    gemella = ord_r[0]
    top10 = [x["Num"] for x in numeri[:10]]
    oro = [n for n in top10 if dati[gemella][0][n] >= 2]
    return {"gemella": gemella, "dist": dists[gemella], "top3": [f"{r}({dists[r]})" for r in ord_r[:3]], "oro": oro}

# =========================================================================
# CONSIGLIO STATISTICO
# =========================================================================
PESI_LAB = {"ft": 1.0, "figura": 1.25, "cab": 1.1, "decina": 0.9, "convL5": 1.2, "convFig": 1.0, "prop": 0.3, "cicli": 1.25, "diam": 0.8, "vert": 0.6}

def _rank01(d):
    items = sorted(d.items(), key=lambda kv: kv[1])
    n = len(items)
    if n <= 1: return {k: 0.5 for k, _ in items}
    return {k: i / (n - 1) for i, (k, _) in enumerate(items)}

def consiglio_statistico(ruota, id_e):
    ult, first = classifica(id_e, ruota, 0)
    def rit(n):
        u = ult.get(n)
        return (id_e - u) if u is not None else (id_e - first)
    rf, rc, rd, rk = ritardi_gruppi(ruota, id_e)
    convL5, convFig = {}, {}
    for r in RUOTE:
        rrf = ritardi_gruppi(r, id_e)[0]
        for p in range(1, 6):
            n5 = estratto(id_e, r, p, 5)
            if n5: convL5[n5] = convL5.get(n5, 0) + 1
        late = [f for f in range(10) if rrf.get(f, 0) >= 15]
        for n in range(1, 91):
            if figura(n) in late: convFig[n] = convFig.get(n, 0) + 1
    cic = {x["Num"]: x["Score"] / 7.0 for x in analisi_cicli(ruota, 18, id_e)["numeri"]}
    NUM = range(1, 91)
    r_ft = _rank01({n: rit(n) for n in NUM})
    r_fig = _rank01({n: rf.get(figura(n), 0) for n in NUM})
    r_cab = _rank01({n: rk.get(decina_cab(n), 0) for n in NUM})
    r_dec = _rank01({n: rd.get(decina(n), 0) for n in NUM})
    r_diam = _rank01({n: rit_diametrale(n, ruota, id_e) for n in NUM})
    r_vert = _rank01({n: rit_vertibile(n, ruota, id_e) for n in NUM})
    out = []
    for n in NUM:
        comp = {"ft": r_ft[n], "figura": r_fig[n], "cab": r_cab[n], "decina": r_dec[n],
                "convL5": min(convL5.get(n, 0), 4) / 4.0, "convFig": min(convFig.get(n, 0), 6) / 6.0,
                "prop": (0.5 if primo(n) else 0) + (0.5 if gemello(n) else 0), "cicli": cic.get(n, 0),
                "diam": r_diam[n], "vert": r_vert[n]}
        score = sum(PESI_LAB[k] * v for k, v in comp.items()) / sum(PESI_LAB.values())
        n_sig = sum(1 for k in ("ft", "figura", "cab", "convL5", "convFig", "cicli", "diam", "vert") if comp[k] >= 0.7)
        out.append({"num": n, "score": round(score * 100, 1), "rit": rit(n), "ft": round((rit(n) - CICLO_TEORICO) / CICLO_TEORICO * 100, 1),
                    "fig_rit": rf.get(figura(n), 0), "cab_rit": rk.get(decina_cab(n), 0), "convL5": convL5.get(n, 0), "convFig": convFig.get(n, 0),
                    "rit_diam": rit_diametrale(n, ruota, id_e), "rit_vert": rit_vertibile(n, ruota, id_e), "segnali": n_sig})
    out.sort(key=lambda x: (-x["segnali"], -x["score"]))
    return out

# =========================================================================
# CORRELAZIONI INTER-RUOTA
# =========================================================================
def correlazioni_inter_ruota(id_e):
    profili = {}
    for ruota in RUOTE:
        ult, first = classifica(id_e, ruota, 0)
        def rit(n):
            u = ult.get(n)
            return (id_e - u) if u is not None else (id_e - first)
        vec = np.array([rit(n) for n in range(1, 91)], dtype=float)
        if vec.std() > 0:
            vec = (vec - vec.mean()) / vec.std()
        profili[ruota] = vec
    n_r = len(RUOTE)
    mat = np.zeros((n_r, n_r))
    for i, r1 in enumerate(RUOTE):
        for j, r2 in enumerate(RUOTE):
            if r1 in profili and r2 in profili:
                mat[i, j] = float(np.corrcoef(profili[r1], profili[r2])[0, 1])
            else:
                mat[i, j] = 0.0
    cooc = np.zeros((n_r, n_r), dtype=int)
    for i, r1 in enumerate(RUOTE):
        for j, r2 in enumerate(RUOTE):
            if r1 in profili and r2 in profili:
                v1, v2 = profili[r1], profili[r2]
                cooc[i, j] = int(((v1 > 1.0) & (v2 > 1.0)).sum())
    coppie = []
    for i in range(n_r):
        for j in range(i + 1, n_r):
            coppie.append((RUOTE[i], RUOTE[j], float(mat[i, j]), int(cooc[i, j])))
    gemelle = sorted(coppie, key=lambda x: -x[2])[:10]
    controfase = sorted(coppie, key=lambda x: x[2])[:10]
    return {"ruote": RUOTE, "matrice": mat.tolist(), "cooccorrenze": cooc.tolist(),
            "gemelle": [{"a": a, "b": b, "corr": round(c, 3), "cooc": o} for a, b, c, o in gemelle],
            "controfase": [{"a": a, "b": b, "corr": round(c, 3), "cooc": o} for a, b, c, o in controfase if c < 0]}

# =========================================================================
# PESI E VALUTAZIONE STATISTICA
# =========================================================================
def pesi_valutazione_statistica(ruota, id_e, terna=None):
    nums0, _, ids = get_liv(0)
    if terna is None:
        ult, first = classifica(id_e, ruota, 0)
        def rit(n):
            u = ult.get(n)
            return (id_e - u) if u is not None else (id_e - first)
        top = sorted(range(1, 91), key=lambda n: -rit(n))[:3]
        terna = tuple(sorted(top))
    BLOCCO = 18
    N_BLOCCHI = 10
    peso_fis = {}
    for num in terna:
        peso = 0
        idx_att = len(ids) - 1
        for b in range(N_BLOCCHI):
            trovato = False
            for k in range(idx_att, max(-1, idx_att - BLOCCO), -1):
                if k < 0: break
                if k >= len(ids): continue
                id_k = ids[k]
                cinquina = [nums0.get((id_k, ruota, p), 0) for p in range(1, 6)]
                if num in cinquina:
                    peso += (idx_att - k)
                    trovato = True
                    idx_att = k - 1
                    break
            if not trovato:
                peso += BLOCCO
                idx_att -= BLOCCO
        peso_fis[num] = peso
    peso_sing_reale = sum(peso_fis.values())
    peso_gruppo = 0
    for b in range(N_BLOCCHI):
        idx_start = len(ids) - 1 - b * BLOCCO
        idx_end = max(-1, len(ids) - 1 - (b + 1) * BLOCCO)
        trovato = False
        rit_min = BLOCCO
        for k in range(idx_start, idx_end, -1):
            if k < 0: break
            if k >= len(ids): continue
            id_k = ids[k]
            cinquina = [nums0.get((id_k, ruota, p), 0) for p in range(1, 6)]
            for num in terna:
                if num in cinquina:
                    trovato = True
                    rit_min = min(rit_min, idx_start - k)
                    break
            if trovato: break
        peso_gruppo += rit_min if trovato else BLOCCO
    eventi_18 = 0
    for num in terna:
        uscite = []
        for k in range(len(ids) - 1, -1, -1):
            if k >= len(ids): continue
            id_k = ids[k]
            cinquina = [nums0.get((id_k, ruota, p), 0) for p in range(1, 6)]
            if num in cinquina: uscite.append(k)
        for i in range(len(uscite) - 1):
            prec = uscite[i + 1]
            for kc in range(prec + 1, min(prec + 19, len(ids))):
                id_kc = ids[kc]
                cinquina = [nums0.get((id_kc, ruota, p), 0) for p in range(1, 6)]
                if num in cinquina:
                    eventi_18 += 1
                    break
    TEORICO = {"pesi_sing": 800, "pesi_uni": 100, "eventi_18": 400}
    scarto_sing = abs(peso_sing_reale - TEORICO["pesi_sing"])
    scarto_uni = abs(peso_gruppo - TEORICO["pesi_uni"])
    scarto_ev18 = abs(eventi_18 - TEORICO["eventi_18"])
    scompenso = scarto_sing + scarto_uni + scarto_ev18
    MASSA_TEO = 1624
    interv_spaz = (terna[2] - terna[0]) + (terna[1] - terna[0]) + (terna[2] - terna[1])
    interv_temp = sum([peso_fis[n] for n in terna]) // 3
    vs_lineare = int(-peso_sing_reale + interv_spaz + eventi_18)
    vs_caos = int(-peso_sing_reale + interv_spaz + eventi_18 + abs(peso_sing_reale) * 0.01)
    massa_reale = sum(p * BLOCCO for p in peso_fis.values()) // 3
    vs_fisica = int((MASSA_TEO - massa_reale) - massa_reale / 6)
    vs_min = min(vs_lineare, vs_caos, vs_fisica)
    grado = 1 if vs_min < 3000 else 2 if vs_min < 6000 else 3 if vs_min < 10000 else 4
    return {"ruota": ruota, "terna": terna, "peso_fis": peso_fis, "peso_sing_reale": peso_sing_reale, "peso_gruppo": peso_gruppo,
            "eventi_18": eventi_18, "scarto_sing": scarto_sing, "scarto_uni": scarto_uni, "scarto_ev18": scarto_ev18, "scompenso": scompenso,
            "interv_spaz": interv_spaz, "interv_temp": interv_temp, "vs_lineare": vs_lineare, "vs_caos": vs_caos, "vs_fisica": vs_fisica,
            "grado": grado, "massa_reale": massa_reale}

# =========================================================================
# 🆕 FILTRO ENERGETICO (Livello 7) - PE, Tesla, Massa d'Inerzia
# =========================================================================
def valuta_energia(numeri: list, freq_storiche: dict, ritardi_dict: dict) -> float:
    """
    Calcola un punteggio energetico basato su:
    1. Risonanza Tesla (numeri o somma cifre = 3, 6, 9)
    2. Punto Energetico (PE) - vicinanza al baricentro (45.5) o centri chiave
    3. Massa d'Inerzia (Ms) - bonus per frequenze storiche coerenti
    """
    score_energia = 0.0
    for n in numeri:
        # 1. Risonanza Tesla (3-6-9)
        somma_cifre = sum(int(d) for d in str(n))
        if n in [3, 6, 9] or somma_cifre in [3, 6, 9]:
            score_energia += 15.0
        
        # 2. Punto Energetico (PE) - vicinanza al baricentro teorico (45.5)
        if abs(n - 45.5) <= 10:
            score_energia += 10.0
            
        # 3. Massa d'Inerzia (Ms) - penalizza estremi, premia la stabilità
        freq = freq_storiche.get(n, 0)
        if 15 <= freq <= 35:  # Fascia di frequenza "normale/attiva"
            score_energia += 5.0
            
    return score_energia

# =========================================================================
# FUNZIONI HELPER PER IL CAOS COLlasso QUANTICO AVANZATO
# =========================================================================
def _filtro_convergenze(terna, convergenze):
    if not convergenze: return True
    numeri_conv_forti = set()
    for c in convergenze:
        if c.get("n_ruote", 0) >= 3:
            numeri_conv_forti.add(c["num"])
    overlap = len(set(terna) & numeri_conv_forti)
    return overlap >= 1

def _filtro_consiglio(terna, consiglio_top50):
    if not consiglio_top50: return True
    numeri_consiglio = set(c.get("num") for c in consiglio_top50 if "num" in c)
    overlap = len(set(terna) & numeri_consiglio)
    return overlap >= 1

def _filtro_cicli(terna, cicli_data):
    if not cicli_data or "numeri" not in cicli_data: return True
    numeri_cicli_forti = set()
    for n_data in cicli_data["numeri"]:
        if n_data.get("Score", 0) >= 3:
            numeri_cicli_forti.add(n_data.get("Num"))
    overlap = len(set(terna) & numeri_cicli_forti)
    return overlap >= 1

def _filtro_ft(terna, ritardi):
    if not ritardi: return True
    for n in terna:
        if n in ritardi:
            ft = ritardi[n].get("ft", 0)
            if ft >= 150: return True
    return False

def _calcola_score_avanzato(terna, ritardi_dict, nums0, id_e, ruota):
    rit_vals = []
    for n in terna:
        if n in ritardi_dict:
            rit_vals.append(ritardi_dict[n].get("rit", 0))
        else:
            rit_vals.append(0)
    if not rit_vals or len(rit_vals) != 3: return 0
    rit_array = np.array(rit_vals, dtype=float)
    rit_medio = float(np.mean(rit_array))
    if rit_array.std() < 1e-6:
        coerenza = 0.0
    else:
        coerenza = float(abs(rit_array.sum()) / (np.sqrt(3) * np.sqrt((rit_array ** 2).sum()) + 1e-10))
    cv = float(rit_array.std() / (rit_array.mean() + 1e-6))
    score_cv = max(0, 30 - abs(cv - 1.0) * 30)
    deviazione_ciclo = abs(rit_medio - 18)
    score_ciclo = max(0, 20 - deviazione_ciclo * 1.5)
    ft_max = max(ritardi_dict.get(n, {}).get("ft", 0) for n in terna)
    score_ft = min(20, ft_max / 20) if ft_max > 0 else 0
    score_coer = coerenza * 40
    
    # 🆕 INTEGRAZIONE LIVELLO 7: Punteggio Energetico
    freq_storiche = {}
    for n in terna:
        freq_storiche[n] = max(1, 50 - ritardi_dict.get(n, {}).get("rit", 50))
    score_energia = valuta_energia(list(terna), freq_storiche, ritardi_dict)
    
    score_totale = score_cv + score_ciclo + score_ft + score_coer + (score_energia * 0.5)
    return round(score_totale, 2)

# =========================================================================
# CAOS COLlasso QUANTICO AVANZATO
# =========================================================================
def caos_collasso_quantico(ruota, id_e, n_campioni=2000, seed=42):
    rng = random.Random(seed)
    np.random.seed(seed)
    nums0, _, ids = get_liv(0)
    def rit(n):
        count = 0
        for id_draw in sorted(ids, reverse=True):
            if id_draw > id_e: continue
            estratti = [nums0.get((id_draw, ruota, p), 0) for p in range(1, 6)]
            if n in estratti: break
            count += 1
        return count
    ritardi_dict = {}
    for n in range(1, 91):
        r = rit(n)
        ft = ((r + 1) / 18.0) * 100 if r > 0 else 0
        ritardi_dict[n] = {"rit": r, "ft": ft}
    convergenze, consiglio_top50, cicli_data = [], [], {}
    try: convergenze = convergenze_multi_ruota(id_e)
    except Exception: pass
    try: consiglio_top50 = consiglio_statistico(ruota, id_e)[:50]
    except Exception: pass
    try: cicli_data = analisi_cicli(ruota, 18, id_e)
    except Exception: pass
    
    N_TOTALE = len(list(combinations(range(1, 91), 3)))
    livelli = [{"livello": 0, "nome": "🌌 SPAZIO DELLE FASI", "n_terne": N_TOTALE, "pct": 100.0}]
    tutte_terne = list(combinations(range(1, 91), 3))
    terne_attive = rng.sample(tutte_terne, min(n_campioni, len(tutte_terne)))
    
    terne_liv1 = []
    for t in terne_attive:
        r_t = np.array([ritardi_dict[n]["rit"] for n in t], dtype=float)
        if r_t.std() < 1e-6: coerenza = 0.0
        else: coerenza = float(abs(r_t.sum()) / (np.sqrt(3) * np.sqrt((r_t ** 2).sum()) + 1e-10))
        cv = float(r_t.std() / (r_t.mean() + 1e-6))
        if 0.4 <= coerenza <= 0.85 and 0.4 <= cv <= 1.5:
            terne_liv1.append({"terna": t, "coerenza": coerenza, "cv": cv, "rit_medio": float(r_t.mean())})
    pct_liv1 = round(len(terne_liv1) / len(terne_attive) * 100, 1) if terne_attive else 0
    livelli.append({"livello": 1, "nome": "🔬 ENTROPIA SHANNON", "n_terne": len(terne_liv1), "pct": pct_liv1})
    
    terne_liv2 = [t for t in terne_liv1 if _filtro_convergenze(t["terna"], convergenze)]
    pct_liv2 = round(len(terne_liv2) / len(terne_liv1) * 100, 1) if terne_liv1 else 0
    livelli.append({"livello": 2, "nome": "🔄 CONVERGENZE L5", "n_terne": len(terne_liv2), "pct": pct_liv2})
    
    terne_liv3 = [t for t in terne_liv2 if _filtro_consiglio(t["terna"], consiglio_top50)]
    pct_liv3 = round(len(terne_liv3) / len(terne_liv2) * 100, 1) if terne_liv2 else 0
    livelli.append({"livello": 3, "nome": "🎯 CONSIGLIO STATISTICO", "n_terne": len(terne_liv3), "pct": pct_liv3})
    
    terne_liv4 = [t for t in terne_liv3 if _filtro_cicli(t["terna"], cicli_data)]
    pct_liv4 = round(len(terne_liv4) / len(terne_liv3) * 100, 1) if terne_liv3 else 0
    livelli.append({"livello": 4, "nome": "🌀 CICLI", "n_terne": len(terne_liv4), "pct": pct_liv4})
    
    terne_liv5 = [t for t in terne_liv4 if _filtro_ft(t["terna"], ritardi_dict)]
    pct_liv5 = round(len(terne_liv5) / len(terne_liv4) * 100, 1) if terne_liv4 else 0
    livelli.append({"livello": 5, "nome": "📈 FREQUENZA TEORICA", "n_terne": len(terne_liv5), "pct": pct_liv5})
    
    terne_liv6 = []
    for t in terne_liv5:
        r_t = np.array([ritardi_dict[n]["rit"] for n in t["terna"]], dtype=float)
        if r_t.std() < 1e-6: coerenza_q = 0.0
        else: coerenza_q = float(abs(r_t.sum()) / (np.sqrt(3) * np.sqrt((r_t ** 2).sum()) + 1e-10))
        if coerenza_q >= 0.6:
            t["coerenza_q"] = coerenza_q
            terne_liv6.append(t)
    pct_liv6 = round(len(terne_liv6) / len(terne_liv5) * 100, 1) if terne_liv5 else 0
    livelli.append({"livello": 6, "nome": "⚛️ COERENZA QUANTICA", "n_terne": len(terne_liv6), "pct": pct_liv6})
    
    if terne_liv6:
        for t_data in terne_liv6:
            t_data["score"] = _calcola_score_avanzato(t_data["terna"], ritardi_dict, nums0, id_e, ruota)
        terne_liv6.sort(key=lambda x: -x["score"])
        terna_finale = list(terne_liv6[0]["terna"])
        score_finale = terne_liv6[0]["score"]
        top10 = [{"terna": "-".join(f"{n:02d}" for n in t["terna"]), "numeri": list(t["terna"]), "coerenza": round(t.get("coerenza", 0), 3),
                  "cv": round(t.get("cv", 0), 3), "frattale": round(1.0 + t.get("cv", 0) * 0.5, 3), "rit_medio": round(t.get("rit_medio", 0), 1),
                  "score": round(t["score"], 1)} for t in terne_liv6[:10]]
    else:
        top = sorted(range(1, 91), key=lambda n: -ritardi_dict[n]["rit"])[:3]
        terna_finale = sorted(top)
        score_finale = 0
        top10 = []
    pct_finale = round(1 / N_TOTALE * 100, 6)
    livelli.append({"livello": 7, "nome": "🎯 COLLASSO FINALE", "n_terne": 1, "pct": pct_finale})
    
    entropia = 0.0
    if terna_finale:
        r_finale = np.array([ritardi_dict[n]["rit"] for n in terna_finale], dtype=float)
        if r_finale.std() > 1e-6:
            prob = r_finale / r_finale.sum()
            entropia = float(-sum(p * np.log2(p) for p in prob if p > 0))
    return {"ruota": ruota, "livelli": livelli, "terna_finale": terna_finale, "score_finale": round(score_finale, 2),
            "top10": top10, "entropia": round(entropia, 3), "n_campioni": n_campioni, "n_passati": len(ids)}

# =========================================================================
# SINTESI GLOBALE
# =========================================================================
def scansione_globale(id_e):
    try: corr = correlazioni_inter_ruota(id_e)
    except Exception: corr = {"gemelle": [], "controfase": [], "matrice": [], "ruote": RUOTE}
    vs_tutte = []
    for ruota in RUOTE:
        try:
            res = pesi_valutazione_statistica(ruota, id_e)
            vs_tutte.append({"ruota": ruota, "terna": res["terna"], "grado": res["grado"],
                             "vs_min": min(res["vs_lineare"], res["vs_caos"], res["vs_fisica"]),
                             "vs_lineare": res["vs_lineare"], "vs_caos": res["vs_caos"], "vs_fisica": res["vs_fisica"],
                             "scompenso": res["scompenso"], "massa_reale": res["massa_reale"]})
        except Exception: continue
    vs_tutte.sort(key=lambda x: (x["grado"], x["vs_min"]))
    caos_tutte = []
    for ruota in RUOTE:
        try:
            res = caos_collasso_quantico(ruota, id_e, n_campioni=2000, seed=42)
            caos_tutte.append({"ruota": ruota, "terna_finale": res["terna_finale"], "score_finale": res["score_finale"],
                               "entropia": res["entropia"], "n_passati": res["n_passati"]})
        except Exception: continue
    caos_tutte.sort(key=lambda x: -x["score_finale"])
    try: conv = convergenze_multi_ruota(id_e)
    except Exception: conv = []
    cicli_tutte = []
    for ruota in RUOTE:
        try:
            res = analisi_cicli(ruota, 18, id_e)
            top3 = res["top10"][:3]
            if top3:
                cicli_tutte.append({"ruota": ruota, "top1": top3[0]["Num"], "score1": top3[0]["Score"], "note1": top3[0]["Note"],
                                    "ambata": f"{top3[0]['Num']:02d}",
                                    "ambo": f"{top3[0]['Num']:02d}-{top3[1]['Num']:02d}" if len(top3) > 1 else "",
                                    "terno": f"{top3[0]['Num']:02d}-{top3[1]['Num']:02d}-{top3[2]['Num']:02d}" if len(top3) > 2 else ""})
        except Exception: continue
    cicli_tutte.sort(key=lambda x: -x["score1"])
    consiglio_tutte = []
    for ruota in RUOTE:
        try:
            top = consiglio_statistico(ruota, id_e)[:3]
            if top:
                consiglio_tutte.append({"ruota": ruota, "top3": [t["num"] for t in top], "score_max": top[0]["score"], "segnali_max": top[0]["segnali"]})
        except Exception: continue
    consiglio_tutte.sort(key=lambda x: -x["score_max"])
    return {"correlazioni": corr, "vs_tutte": vs_tutte, "caos_tutte": caos_tutte, "convergenze": conv, "cicli_tutte": cicli_tutte, "consiglio_tutte": consiglio_tutte}

def genera_verdetto_3_opzioni(dati_sintesi):
    score_ruote = {r: {"vs": 0, "caos": 0, "cicli": 0, "consiglio": 0, "conv": 0, "gemelle": 0, "totale": 0,
                       "terna_vs": None, "terna_caos": None, "num_cicli": None, "num_cons": None, "grado_vs": 4} for r in RUOTE}
    for i, v in enumerate(dati_sintesi["vs_tutte"]):
        r = v["ruota"]
        if r in score_ruote:
            pts_vs = {1: 100, 2: 70, 3: 40, 4: 10}.get(v["grado"], 0)
            score_ruote[r]["vs"] = pts_vs
            score_ruote[r]["terna_vs"] = v["terna"]
            score_ruote[r]["grado_vs"] = v["grado"]
    for i, c in enumerate(dati_sintesi["caos_tutte"]):
        r = c["ruota"]
        if r in score_ruote:
            score_ruote[r]["caos"] = min(100, c["score_finale"] / 2)
            score_ruote[r]["terna_caos"] = c["terna_finale"]
    for i, c in enumerate(dati_sintesi["cicli_tutte"]):
        r = c["ruota"]
        if r in score_ruote:
            score_ruote[r]["cicli"] = min(100, c["score1"] * 15)
            score_ruote[r]["num_cicli"] = c["top1"]
    for i, c in enumerate(dati_sintesi["consiglio_tutte"]):
        r = c["ruota"]
        if r in score_ruote:
            score_ruote[r]["consiglio"] = min(100, c["score_max"])
            score_ruote[r]["num_cons"] = c["top3"][0] if c["top3"] else None
    for c in dati_sintesi["convergenze"]:
        for ruota_str in c["ruote_str"].split(","):
            ruota_str = ruota_str.strip()
            if ruota_str in score_ruote:
                score_ruote[ruota_str]["conv"] += 20 * (c["n_ruote"] - 1)
    gemelle = dati_sintesi["correlazioni"].get("gemelle", [])
    if gemelle:
        top_gem = gemelle[0]
        for r in [top_gem["a"], top_gem["b"]]:
            if r in score_ruote: score_ruote[r]["gemelle"] = 30
    for r in score_ruote:
        s = score_ruote[r]
        s["totale"] = s["vs"] + s["caos"] + s["cicli"] + s["consiglio"] + s["conv"] + s["gemelle"]
    ranking = sorted(score_ruote.items(), key=lambda x: -x[1]["totale"])
    
    best_ruota, best_score = ranking[0]
    best_data = score_ruote[best_ruota]
    metodi_score = {"V.S.": best_data["vs"], "Caos Quantico": best_data["caos"], "Cicli": best_data["cicli"], "Consiglio": best_data["consiglio"]}
    metodo_principale = max(metodi_score, key=metodi_score.get)
    if metodo_principale == "V.S." and best_data["terna_vs"]:
        numeri_opz1, tipo_gioco1 = best_data["terna_vs"], "Terno"
    elif metodo_principale == "Caos Quantico" and best_data["terna_caos"]:
        numeri_opz1, tipo_gioco1 = best_data["terna_caos"], "Terno"
    elif best_data["num_cicli"]:
        numeri_opz1, tipo_gioco1 = [best_data["num_cicli"]], "Ambata"
    elif best_data["num_cons"]:
        numeri_opz1, tipo_gioco1 = [best_data["num_cons"]], "Ambata"
    else:
        numeri_opz1, tipo_gioco1 = [89, 53, 77], "Terno"
    opzione1 = {"tipo": "🥇 GIOCO PRINCIPALE", "ruota": best_ruota, "numeri": numeri_opz1, "tipo_gioco": tipo_gioco1, "metodo": metodo_principale,
                "score_totale": best_score["totale"], "grado_vs": best_data["grado_vs"],
                "motivazione": f"Massimo consenso multi-metodo su {best_ruota}. Metodo dominante: {metodo_principale} (score {metodi_score[metodo_principale]:.0f}/100). Score composito: {best_score['totale']:.0f}/500.",
                "colpi_consigliati": 9 if best_data["grado_vs"] <= 2 else 6}
    
    ruota_gemella = None
    for g in gemelle:
        if best_ruota in [g["a"], g["b"]]:
            ruota_gemella = g["b"] if g["a"] == best_ruota else g["a"]
            break
    if ruota_gemella and ruota_gemella in score_ruote:
        alt_ruota, motivo_alt = ruota_gemella, f"Ruota gemella di {best_ruota} (correlazione {gemelle[0]['corr']:+.3f})"
    else:
        alt_ruota, motivo_alt = ranking[1][0] if len(ranking) > 1 else ranking[0][0], "Seconda ruota in classifica globale"
    alt_data = score_ruote[alt_ruota]
    if alt_data["terna_vs"]:
        numeri_opz2, tipo_gioco2 = alt_data["terna_vs"], "Terno"
    elif alt_data["num_cicli"]:
        numeri_opz2, tipo_gioco2 = [alt_data["num_cicli"]], "Ambata"
    else:
        numeri_opz2, tipo_gioco2 = [alt_data["num_cons"]] if alt_data["num_cons"] else [45], "Ambata"
    opzione2 = {"tipo": "🥈 GIOCO ALTERNATIVO", "ruota": alt_ruota, "numeri": numeri_opz2, "tipo_gioco": tipo_gioco2,
                "score_totale": alt_data["totale"], "grado_vs": alt_data["grado_vs"],
                "motivazione": f"{motivo_alt}. Score composito: {alt_data['totale']:.0f}/500. Strategia di copertura per diversificare il rischio.", "colpi_consigliati": 6}
    
    controfase = dati_sintesi["correlazioni"].get("controfase", [])
    ruota_cf, motivo_cf = None, ""
    for c in controfase:
        if best_ruota in [c["a"], c["b"]]:
            ruota_cf = c["b"] if c["a"] == best_ruota else c["a"]
            motivo_cf = f"Controfase di {best_ruota} (correlazione {c['corr']:+.3f})"
            break
    if not ruota_cf:
        conv_ruote = {}
        for c in dati_sintesi["convergenze"]:
            for rs in c["ruote_str"].split(","):
                rs = rs.strip()
                conv_ruote[rs] = conv_ruote.get(rs, 0) + 1
        if conv_ruote:
            ruota_cf = max(conv_ruote, key=conv_ruote.get)
            motivo_cf = f"Ruota con più convergenze ({conv_ruote[ruota_cf]} segnali)"
        else:
            ruota_cf = ranking[-1][0]
            motivo_cf = "Ruota meno giocata (contrarian)"
    cf_data = score_ruote.get(ruota_cf, score_ruote[RUOTE[0]])
    conv_numeri = [c["num"] for c in dati_sintesi["convergenze"][:3] if ruota_cf in c["ruote_str"]]
    if conv_numeri:
        numeri_opz3, tipo_gioco3 = conv_numeri[:2], "Ambo"
    elif cf_data.get("num_cicli"):
        numeri_opz3, tipo_gioco3 = [cf_data["num_cicli"]], "Ambata"
    else:
        numeri_opz3, tipo_gioco3 = [cf_data["num_cons"]] if cf_data.get("num_cons") else [90], "Ambata"
    opzione3 = {"tipo": "🥉 GIOCO DIVERSIFICATO", "ruota": ruota_cf, "numeri": numeri_opz3, "tipo_gioco": tipo_gioco3,
                "score_totale": cf_data.get("totale", 0),
                "motivazione": f"{motivo_cf}. Gioco speculativo/contrarian per coprire scenari alternativi. Puntata ridotta consigliata.", "colpi_consigliati": 4}
    return {"opzione1": opzione1, "opzione2": opzione2, "opzione3": opzione3, "ranking": ranking[:11], "score_ruote": score_ruote}

def formatta_verdetto_testo(verdetto, id_e):
    out = ["=" * 65, f"🏆  VERDETTO FINALE — Estrazione {id_e}", "    Scansione globale: Correlazioni + V.S. + Caos +", "    Cicli + Consiglio + Convergenze", "=" * 65, ""]
    o1 = verdetto["opzione1"]
    nums1 = "-".join(f"{n:02d}" for n in o1["numeri"])
    out += [f"{o1['tipo']}", "-" * 65, f"  📍 Ruota:        {o1['ruota']}", f"  🎯 Numeri:       {nums1}", f"  🎲 Tipo:         {o1['tipo_gioco']}",
            f"  📊 Metodo:       {o1['metodo']}", f"  🏅 Grado V.S.:   {o1['grado_vs']}°", f"  ⚡ Score:        {o1['score_totale']:.0f}/500",
            f"  📅 Colpi:        {o1['colpi_consigliati']}", f"  💡 Motivazione:  {o1['motivazione']}", ""]
    o2 = verdetto["opzione2"]
    nums2 = "-".join(f"{n:02d}" for n in o2["numeri"])
    out += [f"{o2['tipo']}", "-" * 65, f"  📍 Ruota:        {o2['ruota']}", f"  🎯 Numeri:       {nums2}", f"  🎲 Tipo:         {o2['tipo_gioco']}",
            f"  🏅 Grado V.S.:   {o2['grado_vs']}°", f"  ⚡ Score:        {o2['score_totale']:.0f}/500", f"  📅 Colpi:        {o2['colpi_consigliati']}",
            f"  💡 Motivazione:  {o2['motivazione']}", ""]
    o3 = verdetto["opzione3"]
    nums3 = "-".join(f"{n:02d}" for n in o3["numeri"])
    out += [f"{o3['tipo']}", "-" * 65, f"  📍 Ruota:        {o3['ruota']}", f"  🎯 Numeri:       {nums3}", f"  🎲 Tipo:         {o3['tipo_gioco']}",
            f"  ⚡ Score:        {o3['score_totale']:.0f}/500", f"  📅 Colpi:        {o3['colpi_consigliati']}", f"  💡 Motivazione:  {o3['motivazione']}", ""]
    out += ["=" * 65, "📊  CLASSIFICA GLOBALE RUOTE (score composito /500)", "=" * 65]
    medal = ["🥇", "🥈", "🥉", " 4.", " 5.", " 6.", " 7.", " 8.", " 9.", "10.", "11."]
    for i, (ruota, s) in enumerate(verdetto["ranking"]):
        out.append(f"  {medal[i]} {ruota}  Tot={s['totale']:6.0f}  (V.S.={s['vs']:.0f} Caos={s['caos']:.0f} Cicli={s['cicli']:.0f} Cons={s['consiglio']:.0f} Conv={s['conv']:.0f})")
    out += ["", "=" * 65, "⚠️  AVVERTENZE", "=" * 65, "  • Il Lotto è gioco aleatorio: NESSUNA statistica garantisce vincite.",
            "  • Gioca solo cifre che sei disposto a perdere.", "  • L'Opzione 1 ha il consenso più alto → puntata standard.",
            "  • L'Opzione 2 è copertura → puntata ridotta (50% della 1).", "  • L'Opzione 3 è speculativa → puntata minima (25% della 1).",
            "  • Progressione Fibonacci: 1-2-3-5-8-13-21-34-55"]
    return "\n".join(out)

# =========================================================================
# EXPORT HTML COMPLETO
# =========================================================================
def esporta_html_completo(ruote_sel, id_in):
    try:
        import plotly.graph_objects as go
        _, _, ids0 = get_liv(0)
        id_e = min(int(id_in), max(ids0)) if id_in else max(ids0)
        _, dates, _ = get_liv(0)
        data_estrazione = dates.get(id_e, "N/D")
        rw_list = [r.strip().upper() for r in (ruote_sel or "").split(",") if r.strip().upper() in RUOTE]
        rw_display = ", ".join(rw_list) if rw_list else "TUTTE"
        rw = rw_list[0] if rw_list else "NA"
        now = datetime.now().strftime("%d/%m/%Y %H:%M")
        S = []
        id_e, dati_ml, sugg = run_analisi(ruote_sel, id_e)
        
        def html_table(df, style_fn=None, ruota_col="Ruota"):
            cols = list(df.columns)
            h = ["<div style='max-height:80vh;overflow-y:auto;border:1px solid #333;'>"]
            h.append("<table style='width:100%;border-collapse:collapse;font-size:13px'>")
            h.append("<thead><tr>" + "".join(f"<th style='border:1px solid #555;padding:4px;background:#222;position:sticky;top:0;z-index:10;font-weight:bold;color:#fff;'>{_html.escape(str(c))}</th>" for c in cols) + "</tr></thead><tbody>")
            for _, r in df.iterrows():
                cells = []
                ruota_corrente = r.get(ruota_col, "") if ruota_col in cols else ""
                for c in cols:
                    v = r[c]
                    st = style_fn(c, v, r, ruota_corrente) if style_fn else ""
                    cells.append(f"<td style='border:1px solid #333;padding:3px;{st or ''}'>{_html.escape(str(v))}</td>")
                h.append("<tr>" + "".join(cells) + "</tr>")
            h.append("</tbody></table></div>")
            return "".join(h)

        def stile_ml_top(c, v, r, ruota=""):
            try:
                poscl_cols = [f"PosCl L{l+1}" for l in range(5)]
                forza_cols = [f"Forza L{l+1}" for l in range(5)]
                ft_cols = [f"FT% L{l+1}" for l in range(5)]
                l_cols = [f"L{l+1}" for l in range(5)]
                is_top = False
                for l in range(5):
                    pc = int(r[poscl_cols[l]])
                    fz = float(r[forza_cols[l]])
                    if 88 <= pc <= 90 and fz >= 200: is_top = True; break
                if is_top: return "background-color: #064e3b !important; color: #34d399 !important; font-weight: 900; border-top: 2px solid #34d399; border-bottom: 2px solid #34d399;"
                if c.startswith("FT% L"):
                    try:
                        if -33 <= float(v) <= 0: return "border: 3px solid #00ff00 !important; background-color: #052e16 !important; color: #00ff00 !important; font-weight: 900; box-shadow: 0 0 8px #00ff00;"
                    except: pass
                if c in l_cols:
                    idx = l_cols.index(c)
                    try:
                        if -33 <= float(r[ft_cols[idx]]) <= 0: return "border: 3px solid #00ff00 !important; background-color: #052e16 !important; color: #00ff00 !important; font-weight: 900; box-shadow: 0 0 8px #00ff00;"
                    except: pass
                if c in forza_cols:
                    idx = forza_cols.index(c)
                    try:
                        if -33 <= float(r[ft_cols[idx]]) <= 0: return "border: 3px solid #00ff00 !important; background-color: #052e16 !important; color: #00ff00 !important; font-weight: 900; box-shadow: 0 0 8px #00ff00;"
                    except: pass
                if c in poscl_cols:
                    idx = poscl_cols.index(c)
                    try:
                        if -33 <= float(r[ft_cols[idx]]) <= 0: return "border: 3px solid #00ff00 !important; background-color: #052e16 !important; color: #00ff00 !important; font-weight: 900; box-shadow: 0 0 8px #00ff00;"
                    except: pass
            except Exception: pass
            return ""

        def _sec(titolo, corpo): return f"<section><h2>{titolo}</h2>{corpo}</section>"

        righe = []
        for d in dati_ml:
            righe.append([d.ruota, d.pos, d.num[0]] + [d.num[l + 1] for l in range(5)] + [d.rit[l] for l in range(5)] +
                         [f"{d.ft[l]:.1f}" for l in range(5)] + [trend_sym(d.trend[l]) for l in range(5)] +
                         [f"{d.forza[l]:.0f}" for l in range(5)] + [d.pos_class[l] for l in range(5)] + [d.scompenso, f"L{d.liv_piu_rit}"])
        cols_ml = (["Ruota", "Pos", "L0"] + [f"L{l + 1}" for l in range(5)] + [f"Rit L{l + 1}" for l in range(5)] +
                   [f"FT% L{l + 1}" for l in range(5)] + [f"Tr L{l + 1}" for l in range(5)] + [f"Forza L{l + 1}" for l in range(5)] +
                   [f"PosCl L{l + 1}" for l in range(5)] + ["Scomp.Fase", "Liv.Più Rit."])
        S.append(_sec("🧬 1 · Multi‑Livello L1‑L5", html_table(pd.DataFrame(righe, columns=cols_ml), stile_ml_top)))
        
        righe_s = [[s.priorita, s.ruota, f"{s.num_l0:02d}", f"{s.num_gioco:02d}", s.livello, f"{s.ft:.1f}", s.ritardo, s.scompenso,
                    f"{s.forza:.0f}", s.confidenza, s.colpi, f"{s.num_gioco:02d}-{s.diametrale:02d}"] for s in sugg]
        cols_s = ["Priorità", "Ruota", "Num L0", "Num Gioco", "Livello", "FT%", "Ritardo", "Scompenso", "Forza", "Confidenza", "Colpi", "Abbinamento"]
        S.append(_sec("🎯 2 · Fase 3 ‑ Suggerimenti", html_table(pd.DataFrame(righe_s, columns=cols_s))))
        
        df_conv = pd.DataFrame([{"Num L5": c["num"], "Ruote": c["ruote_str"], "Rit.Medio": c["rit_medio"], "Forza Media": c["forza_media"], "N.Ruote": c["n_ruote"], "Segnale": c["segnale"]} for c in convergenze_multi_ruota(id_e)])
        S.append(_sec("🔄 3 · Convergenze", html_table(df_conv)))
        
        righe_pir = []
        for rwx in (rw_list or RUOTE):
            for p in piramide_ritardi(rwx, id_e, 10):
                righe_pir.append({"Ruota": rwx, "Ambo": f"{p['num1']:02d}-{p['num2']:02d}", "Ritardo": p["rit"], "Freq": p["freq"], "Ultima sortita": p["ultima"]})
        df_pir = pd.DataFrame(righe_pir).sort_values("Ritardo", ascending=False)
        prog = "Progressione: " + " · ".join(f"{i + 1}=€{p}" for i, p in enumerate(progressione_fibonacci(10)))
        S.append(_sec("📈 4 · Piramide Ritardi", html_table(df_pir) + f"<p style='color:#94a3b8'>{prog}</p>"))
        S.append(_sec("📋 5 · Report", f"<pre>{_html.escape(genera_report(sugg))}</pre>"))
        
        res_cy = analisi_cicli(rw, 18, id_e)
        corpo_cy = (f"<pre>{_html.escape(res_cy['header'])}</pre>" + html_table(pd.DataFrame(res_cy["numeri"])) + "<h3>Top 10</h3>" +
                    html_table(pd.DataFrame(res_cy["top10"])) + "<h3>Decine calde</h3>" + html_table(pd.DataFrame(res_cy["decine"])) + f"<pre>{_html.escape(res_cy['footer'])}</pre>")
        S.append(_sec("🌀 6 · Cicli", corpo_cy))
        
        ris = backtest(rw, 20, True)
        tot, usc, spesa, vinc, roi, righe_bt = statistiche_backtest(ris)
        stats = (f"📊 Backtest {tot} piani su {rw} (solo ALTA: SÌ):\n• Usciti: {usc}/{tot} ({usc / tot * 100:.1f}%)\n• Spesa: €{spesa} · Vincite: €{vinc:.0f} · ROI: {roi:+.1f}%\n• Dettaglio:\n" + "\n".join(righe_bt))
        S.append(_sec("📊 7 · Backtest", f"<pre>{_html.escape(stats)}</pre>" + html_table(pd.DataFrame(ris))))
        
        lab = laboratorio_regole("", 20)
        S.append(_sec("🧪 8 · Laboratorio", html_table(pd.DataFrame(lab))))
        
        cons = consiglio_statistico(rw, id_e)[:10]
        S.append(_sec("🎯 9 · Consiglio", html_table(pd.DataFrame(cons))))
        
        corr = correlazioni_inter_ruota(id_e)
        S.append(_sec("🔗 10 · Correlazioni", "<h3>Top Coppie Gemelle</h3>" + html_table(pd.DataFrame(corr["gemelle"])) + "<h3>Top Coppie Controfase</h3>" + html_table(pd.DataFrame(corr["controfase"]))))
        
        pesi = pesi_valutazione_statistica(rw, id_e)
        df_pes = pd.DataFrame([{"Ruota": rw, "Terna": "-".join(f"{n:02d}" for n in pesi["terna"]), "Grado": f"{pesi['grado']}°", "V.S. min": min(pesi["vs_lineare"], pesi["vs_caos"], pesi["vs_fisica"]), "Lineare": pesi["vs_lineare"], "Caos": pesi["vs_caos"], "Fisica": pesi["vs_fisica"], "Scompenso": pesi["scompenso"]}])
        S.append(_sec("⚖️ 11 · Pesi V.S.", html_table(df_pes)))
        
        cx = caos_collasso_quantico(rw, id_e, 1000)
        S.append(_sec("⚛️ 12 · Caos Quantico", html_table(pd.DataFrame(cx["livelli"])) + "<h3>Top 10 Terne</h3>" + html_table(pd.DataFrame(cx["top10"])) + f"<p style='color:#94a3b8'>🎯 Terna finale: {'-'.join(f'{n:02d}' for n in cx['terna_finale'])} · score {cx['score_finale']}</p>"))
        
        try:
            vd = genera_verdetto_3_opzioni(scansione_globale(id_e))
            testo_vd = formatta_verdetto_testo(vd, id_e)
            S.append(_sec("🏆 13 · Sintesi Globale", f"<pre>{_html.escape(testo_vd)}</pre>"))
        except Exception: pass
        
        html_grafici = "<h2>📊 14 · Grafici Analitici Interattivi</h2>\n"
        try:
            fig_heat = go.Figure(data=go.Heatmap(z=corr["matrice"], x=corr["ruote"], y=corr["ruote"], colorscale="RdBu", zmid=0, zmin=-1, zmax=1, text=[[f"{v:+.2f}" for v in row] for row in corr["matrice"]], texttemplate="%{text}", textfont={"size": 10}))
            fig_heat.update_layout(title="Matrice di Correlazione tra Ruote", height=500, margin=dict(l=50, r=20, t=50, b=50))
            html_grafici += "<h3>🔗 Matrice di Correlazione</h3>\n" + fig_heat.to_html(full_html=False, include_plotlyjs='cdn') + "\n"
        except Exception: pass
        try:
            fig_vs = go.Figure()
            fig_vs.add_trace(go.Bar(x=["Lineare", "Caos", "Fisica"], y=[pesi["vs_lineare"], pesi["vs_caos"], pesi["vs_fisica"]], marker_color=["#3B82F6", "#F59E0B", "#DC2626"], text=[pesi["vs_lineare"], pesi["vs_caos"], pesi["vs_fisica"]], textposition="auto"))
            fig_vs.update_layout(title=f"V.S. nelle 3 Modalità ({rw})", height=400)
            html_grafici += "<h3>⚖️ Valutazione Statistica (V.S.)</h3>\n" + fig_vs.to_html(full_html=False, include_plotlyjs='cdn') + "\n"
        except Exception: pass
        try:
            fft_res = analisi_fft_numeri(rw, id_e, top_n=10)
            if fft_res:
                fig_fft = go.Figure()
                fig_fft.add_trace(go.Bar(x=[f"N°{r['Numero']}" for r in fft_res], y=[r['Potenza'] for r in fft_res], marker_color='steelblue', text=[f"{r['Potenza']}" for r in fft_res], textposition="auto"))
                fig_fft.update_layout(title=f"Top 10 Numeri per Potenza FFT ({rw})", height=400)
                html_grafici += "<h3>🔬 Analisi Armonica (FFT)</h3>\n" + fig_fft.to_html(full_html=False, include_plotlyjs='cdn') + "\n"
        except Exception: pass
        S.append(_sec("📊 Grafici Interattivi", html_grafici))
        
        nums0 = get_liv(0)[0]
        l0_str = ".".join(f"{nums0.get((id_e, rw, p), 0):02d}" for p in range(1, 6)) if rw != "NA" else "N/D"
        alta = sum(1 for s in sugg if s.confidenza == "ALTA")
        kpi_header = (f"Estrazione {id_e} ({data_estrazione}) · Ruote: <b>{rw_display}</b> · L0: {l0_str} · Numeri: {len(dati_ml)} · Suggerimenti: {len(sugg)} · ALTA: {alta} · MEDIA: {len(sugg) - alta}")
        html = ("<!DOCTYPE html><html lang='it'><head><meta charset='utf-8'><title>Report Spaziometria {id_e}</title>"
                "<script src='https://cdn.plot.ly/plotly-2.27.0.min.js'></script><style>"
                "body{background:#0b1220;color:#e5e7eb;font-family:'Segoe UI',Arial,sans-serif;margin:0}"
                ".container{max-width:1400px;margin:auto;padding:24px}h1{color:#60a5fa;text-align:center}"
                "h2{color:#93c5fd;border-bottom:2px solid #1f2937;padding-bottom:6px;margin-top:34px}h3{color:#cbd5e1;margin-top:16px}"
                "pre{background:#0f172a;border:1px solid #334155;border-radius:8px;padding:12px;white-space:pre-wrap;font-size:12px}"
                ".meta{color:#94a3b8;text-align:center;margin-bottom:10px}"
                ".kpi{background:#1e293b;border:2px solid #3b82f6;border-radius:10px;padding:14px;text-align:center;font-size:15px;font-weight:bold;color:#e2e8f0;margin-bottom:20px}"
                "table{width:100%;border-collapse:collapse;font-size:13px}th{border:1px solid #555;padding:4px;background:#222;color:#fff}td{border:1px solid #333;padding:3px}section{margin-bottom:30px}"
                "</style></head><body><div class='container'><h1>🎡 Spaziometria L0 → L5 · Report Completo</h1>"
                f"<div class='meta'>Generato il {now}</div><div class='kpi'>📊 {kpi_header}</div>" + "".join(S) +
                "<p class='meta'>⚠️ Report statistico‑educativo: il Lotto resta un gioco aleatorio.</p></div></body></html>")
        path = os.path.join(tempfile.gettempdir(), f"Report_Spaziometria_{id_e}.html")
        with open(path, "w", encoding="utf-8") as f:
            f.write(html)
        return (f"✅ Report HTML COMPLETO generato ({len(S)} sezioni, con grafici interattivi).\nFile: {path}\nScaricalo dal riquadro 📥 qui sotto."), path
    except Exception as e:
        msg = f"❌ Errore export HTML: {e}\n{traceback.format_exc()[-1500:]}"
        return msg, None

# =========================================================================
# ANALISI ARMONICA E STOCASTICA
# =========================================================================
def analisi_fft_numeri(ruota, id_e, top_n=15):
    nums0, _, ids = get_liv(0)
    serie_ritardi = {n: [] for n in range(1, 91)}
    for id_draw in sorted(ids):
        if id_draw > id_e: break
        estratti = [nums0.get((id_draw, ruota, p), 0) for p in range(1, 6)]
        for n in range(1, 91):
            if n in estratti: serie_ritardi[n].append(0)
            else:
                ultimo = serie_ritardi[n][-1] if serie_ritardi[n] else 0
                serie_ritardi[n].append(ultimo + 1)
    risultati = []
    for n in range(1, 91):
        serie = np.array(serie_ritardi[n], dtype=float)
        if len(serie) < 50: continue
        serie_detrend = serie - np.mean(serie)
        window = np.hanning(len(serie_detrend))
        serie_windowed = serie_detrend * window
        N = len(serie_windowed)
        yf = np.fft.fft(serie_windowed)
        xf = np.fft.fftfreq(N, 1)[:N // 2]
        amplitude = 2.0 / N * np.abs(yf[0:N // 2])
        xf_pos = xf[1:]
        amp_pos = amplitude[1:]
        mask = (xf_pos >= 1 / 100) & (xf_pos <= 1 / 3)
        xf_filtrate = xf_pos[mask]
        amp_filtrate = amp_pos[mask]
        if len(amp_filtrate) > 0:
            top_idx = np.argsort(amp_filtrate)[-3:][::-1]
            periodi = [round(1 / xf_filtrate[i], 1) for i in top_idx]
            potenza = [round(float(amp_filtrate[i]), 2) for i in top_idx]
            risultati.append({"Numero": n, "Ritardo Attuale": int(serie[-1]), "Periodo Dom": periodi[0], "Potenza": potenza[0], "Media": round(float(np.mean(serie)), 1)})
    risultati.sort(key=lambda x: -x["Potenza"])
    return risultati[:top_n]

def modello_oscillatore(ruota, id_e, num, cicli=15):
    nums0, _, ids = get_liv(0)
    serie = []
    for id_draw in sorted(ids):
        if id_draw > id_e: break
        estratti = [nums0.get((id_draw, ruota, p), 0) for p in range(1, 6)]
        if num in estratti: serie.append(0)
        else: serie.append((serie[-1] if serie else 0) + 1)
    if len(serie) < 30: return None
    uscite = [i for i, v in enumerate(serie) if v == 0]
    if len(uscite) >= 2:
        ritardi_tra_uscite = [uscite[i + 1] - uscite[i] for i in range(len(uscite) - 1)]
        media_reale = float(np.mean(ritardi_tra_uscite))
    else:
        media_reale = 18.0
    media_reale = min(media_reale, 100.0)
    dev = serie[-1] - media_reale
    b, k = 0.3, 0.1
    t_sim = np.linspace(0, cicli, 100)
    omega = np.sqrt(max(k - (b / 2) ** 2, 0.01))
    if dev > 0:
        theta = np.arctan2(b, 2 * omega)
        A = dev / np.cos(theta)
        prev = A * np.exp(-b / 2 * t_sim) * np.cos(omega * t_sim + theta) + media_reale
    else:
        prev = media_reale + dev * np.exp(-b * t_sim)
    return {"num": num, "attuale": serie[-1], "media": media_reale, "tempo": t_sim, "prev": prev}

def simulazione_browniana(ruota, id_e, num, passi=30, sims=100):
    nums0, _, ids = get_liv(0)
    serie = []
    for id_draw in sorted(ids):
        if id_draw > id_e: break
        estratti = [nums0.get((id_draw, ruota, p), 0) for p in range(1, 6)]
        if num in estratti: serie.append(0)
        else: serie.append((serie[-1] if serie else 0) + 1)
    if len(serie) < 50: return None
    incrementi_positivi = []
    for i in range(1, len(serie)):
        diff = serie[i] - serie[i - 1]
        if diff >= 0: incrementi_positivi.append(diff)
    if incrementi_positivi:
        mu = float(np.mean(incrementi_positivi))
        sigma = float(np.std(incrementi_positivi))
    else:
        mu, sigma = 1.0, 0.1
    sigma = min(sigma, 0.5)
    res = []
    for _ in range(sims):
        p = [serie[-1]]
        for _ in range(passi):
            prob_uscita = 1.0 / max(mu, 1.0)
            if np.random.random() < prob_uscita: p.append(0)
            else: p.append(p[-1] + 1)
        res.append(p)
    res = np.array(res)
    return {"num": num, "attuale": serie[-1], "media": np.mean(res, axis=0), "q25": np.percentile(res, 25, axis=0), "q75": np.percentile(res, 75, axis=0), "passi": np.arange(passi + 1), "drift": mu, "vol": sigma}

# =========================================================================
# ANALISI FINALE COSTRUTTIVA
# =========================================================================
def analisi_finale_costruttiva(id_e, ruote_sel=None):
    # Seleziona ruote da analizzare (rimosso import circolare)
    if ruote_sel:
        ruote = [r.strip().upper() for r in str(ruote_sel).split(",") if r.strip().upper() in RUOTE]
    else:
        ruote = RUOTE
    
    risultati = {"ambata": None, "ambo": None, "terno": None, "condizioni": {}, "affidabilita": {}, "dettagli": {}}
    segnali_ruote = {}
    
    for ruota in ruote:
        segnali_ruote[ruota] = {"consiglio": [], "vs": None, "caos": None, "cicli": [], "convergenze": []}
        try:
            cons = consiglio_statistico(ruota, id_e)[:5]
            segnali_ruote[ruota]["consiglio"] = [{"num": c["num"], "score": c["score"], "segnali": c["segnali"]} for c in cons]
        except Exception: pass
        try:
            vs = pesi_valutazione_statistica(ruota, id_e)
            segnali_ruote[ruota]["vs"] = {"terna": vs["terna"], "grado": vs["grado"], "scompenso": vs["scompenso"]}
        except Exception: pass
        try:
            caos = caos_collasso_quantico(ruota, id_e, n_campioni=1000)
            segnali_ruote[ruota]["caos"] = {"terna": caos["terna_finale"], "score": caos["score_finale"]}
        except Exception: pass
        try:
            cicli = analisi_cicli(ruota, 18, id_e)
            segnali_ruote[ruota]["cicli"] = [{"num": c["Num"], "score": c["Score"], "urg": c["Urg"]} for c in cicli["top10"][:3]]
        except Exception: pass
        try:
            conv = convergenze_multi_ruota(id_e)
            segnali_ruote[ruota]["convergenze"] = [c["num"] for c in conv if ruota in c["ruote_str"]]
        except Exception: pass

    convergenze_globali = []
    try:
        conv = convergenze_multi_ruota(id_e)
        convergenze_globali = [{"num": c["num"], "ruote": c["ruote_str"], "n_ruote": c["n_ruote"]} for c in conv if c["n_ruote"] >= 3]
    except Exception: pass

    candidati_ambata = []
    for ruota in ruote:
        for c in segnali_ruote[ruota]["consiglio"]:
            if c["score"] >= 45 and c["segnali"] >= 3:
                conv_count = sum(1 for conv in convergenze_globali if conv["num"] == c["num"])
                candidati_ambata.append({"ruota": ruota, "num": c["num"], "score": c["score"], "segnali": c["segnali"], "convergenze": conv_count})
    candidati_ambata.sort(key=lambda x: -(x["score"] + x["convergenze"] * 10))
    
    if candidati_ambata:
        best = candidati_ambata[0]
        risultati["ambata"] = {"ruota": best["ruota"], "num": best["num"], "score": best["score"], "condizioni": f"Score {best['score']} + {best['segnali']} segnali + {best['convergenze']} convergenze"}
        risultati["affidabilita"]["ambata"] = min(100, best["score"] + best["convergenze"] * 5)

    for ruota in ruote:
        vs = segnali_ruote[ruota]["vs"]
        if vs and vs["grado"] == 1:
            terna = vs["terna"]
            top5_nums = [c["num"] for c in segnali_ruote[ruota]["consiglio"][:5]]
            overlap = len(set(terna) & set(top5_nums))
            if overlap >= 2:
                nums_ambi = [n for n in terna if n in top5_nums][:2]
                risultati["ambo"] = {"ruota": ruota, "numeri": nums_ambi, "terna_vs": terna, "grado": vs["grado"], "condizioni": f"V.S. Grado {vs['grado']} + {overlap} numeri in Top 5 Consiglio"}
                risultati["affidabilita"]["ambo"] = 70 + overlap * 10
                break

    for ruota in ruote:
        caos = segnali_ruote[ruota]["caos"]
        if caos and caos["score"] >= 80:
            terna = caos["terna"]
            conv_count = sum(1 for n in terna if n in segnali_ruote[ruota]["convergenze"])
            if conv_count >= 1:
                risultati["terno"] = {"tipo": "ruota_singola", "ruota": ruota, "numeri": terna, "score_caos": caos["score"], "convergenze": conv_count, "condizioni": f"Caos score {caos['score']} + {conv_count} convergenze"}
                risultati["affidabilita"]["terno"] = 60 + conv_count * 15
                break

    if not risultati["terno"] and len(convergenze_globali) >= 3:
        convergenze_globali.sort(key=lambda x: -x["n_ruote"])
        terna_multi = [c["num"] for c in convergenze_globali[:3]]
        ruote_terno = [c["ruote"] for c in convergenze_globali[:3]]
        risultati["terno"] = {"tipo": "multi_ruota", "ruote": ruote_terno, "numeri": terna_multi, "convergenze": [c["n_ruote"] for c in convergenze_globali[:3]], "condizioni": f"3 numeri da convergenze forti ({','.join(str(c['n_ruote']) for c in convergenze_globali[:3])} ruote)"}
        risultati["affidabilita"]["terno"] = 50 + sum(c["n_ruote"] for c in convergenze_globali[:3]) * 5

    verdetto_finale = {"id_estrazione": id_e, "ruote_analizzate": len(ruote), "ambata": risultati["ambata"], "ambo": risultati["ambo"], "terno": risultati["terno"],
                       "affidabilita": risultati["affidabilita"], "condizioni": {"ambata": "Score Consiglio >= 45 + >= 3 segnali + convergenze", "ambo": "V.S. Grado 1° + >= 2 numeri in Top 5 Consiglio", "terno": "Caos score >= 80 + >= 1 convergenza OPPURE 3 convergenze globali"}, "sintesi": ""}
    
    sintesi = [f"🎯 ANALISI FINALE - Estrazione {id_e}", f"Ruote analizzate: {len(ruote)}", ""]
    if risultati["ambata"]:
        a = risultati["ambata"]
        aff = risultati["affidabilita"].get("ambata", 0)
        sintesi += [f"🥇 AMBATA: {a['num']:02d} su {a['ruota']}", f"   Condizioni: {a['condizioni']}", f"   Affidabilità: {aff}%", ""]
    if risultati["ambo"]:
        ab = risultati["ambo"]
        aff = risultati["affidabilita"].get("ambo", 0)
        sintesi += [f"🥈 AMBO: {'-'.join(f'{n:02d}' for n in ab['numeri'])} su {ab['ruota']}", f"   Condizioni: {ab['condizioni']}", f"   Affidabilità: {aff}%", ""]
    if risultati["terno"]:
        t = risultati["terno"]
        aff = risultati["affidabilita"].get("terno", 0)
        if t["tipo"] == "ruota_singola":
            sintesi.append(f"🥉 TERNO: {'-'.join(f'{n:02d}' for n in t['numeri'])} su {t['ruota']}")
        else:
            sintesi += [f"🥉 TERNO (multi-ruota): {'-'.join(f'{n:02d}' for n in t['numeri'])}", f"   Ruote: {', '.join(t['ruote'])}"]
        sintesi += [f"   Condizioni: {t['condizioni']}", f"   Affidabilità: {aff}%", ""]
    if not any([risultati["ambata"], risultati["ambo"], risultati["terno"]]):
        sintesi += ["⚠️ Nessuna giocata soddisfa le condizioni minime.", "Consiglio: attendere prossima estrazione."]
    
    verdetto_finale["sintesi"] = "\n".join(sintesi)
    return verdetto_finale, risultati