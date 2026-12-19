"""Algoritmica & convergenza: segnali normalizzati, un voto per famiglia (decorrelati),
pesi adattivi (Hedge) e validazione walk-forward contro la probabilità teorica (5/90)."""
import math
import numpy as np
import pandas as pd
from engine import get_liv, RUOTE, vertibile, consiglio_statistico

P0 = 5 / 90          # probabilità che un numero fissato esca su una ruota
K = 120              # estrazioni di addestramento e di test
FIN = 180            # finestra mobile frequenza
THETA = 0.80         # soglia di voto di una famiglia
ETA = 0.02           # passo Hedge
RHO = 0.70           # sopra questa correlazione due segnali contano come un voto
NOMI = ["Ritardo", "Frequenza", "Iperfrequenza", "Attesa relativa", "Ciclotecnica", "Cross-ruote"]
FINESTRE_IF = (18, 36, 54, 90)
SOGLIA_IF = 2.0
_C = {}


def _pct(x, azzera=False):
    s = pd.Series(x).rank(method="average", pct=True).to_numpy().copy()
    if azzera:
        s[np.asarray(x) == 0] = 0.0
    return s


def _dati():
    nums, _, ids = get_liv(0)
    chiave = (len(ids), ids[-1])
    if _C.get("dati_key") == chiave:
        return _C["dati"]
    idx = {i: k for k, i in enumerate(ids)}
    wi = {r: j for j, r in enumerate(RUOTE)}
    T = len(ids)
    A = np.zeros((T, len(RUOTE), 5), dtype=np.int16)
    for (i, r, p), n in nums.items():
        if i in idx and r in wi and 1 <= p <= 5 and 1 <= n <= 90:
            A[idx[i], wi[r], p - 1] = n
    P = np.zeros((T, len(RUOTE), 91), dtype=bool)
    tt, ww, pp = np.nonzero(A > 0)
    P[tt, ww, A[tt, ww, pp]] = True
    ar = np.arange(T, dtype=np.int32)[:, None, None]
    LAST = np.maximum.accumulate(np.where(P, ar, -1), axis=0)
    CS = np.cumsum(P, axis=0, dtype=np.int32)
    _C["dati_key"], _C["dati"] = chiave, (P, A, LAST, CS, ids)
    _C.pop("modello", None)
    return _C["dati"]


def indice_if(CS, t, w):
    """IF = (k - N*p) / sqrt(N*p*(1-p)), p = 1/18, sulle finestre 18/36/54/90: massimo tra le finestre."""
    p = 1 / 18
    z = []
    for N in FINESTRE_IF:
        k = CS[t, w, 1:] - (CS[t - N, w, 1:] if t >= N else 0)
        z.append((k - N * p) / math.sqrt(N * p * (1 - p)))
    return np.max(z, axis=0)


def _segnali(P, A, LAST, CS, t, w):
    """Matrice (5, 90) di segnali in [0,1] usando solo dati fino a t."""
    delay = t - LAST[t, w, 1:]
    ritardo = _pct(delay)
    freq = CS[t, w, 1:] - (CS[t - FIN, w, 1:] if t >= FIN else 0)
    frequenza = _pct(freq)
    iper = _pct(indice_if(CS, t, w))
    atteso = (t + 1) / np.maximum(CS[t, w, 1:], 1)
    attesa_rel = _pct(delay / atteso)
    der = np.zeros(91)
    e = [int(x) for x in A[t, w] if x > 0]
    for a in e:
        der[vertibile(a) or a] += 1
        der[(a + 44) % 90 + 1] += 1
        der[90 if a == 90 else 90 - a] += 1
    for i in range(len(e)):
        for j in range(i + 1, len(e)):
            der[(e[i] + e[j] - 1) % 90 + 1] += 1
            der[abs(e[i] - e[j]) or 90] += 1
    cicl = _pct(der[1:], azzera=True)
    altre = [k for k in range(len(RUOTE)) if k != w]
    cr = P[t, altre, 1:].sum(axis=0) + (0.5 * P[t - 1, altre, 1:].sum(axis=0) if t > 0 else 0)
    cross = _pct(cr, azzera=True)
    return np.vstack([ritardo, frequenza, iper, attesa_rel, cicl, cross])


def _famiglie(S):
    """Raggruppa i segnali con correlazione > RHO (un voto per famiglia)."""
    X = S.transpose(2, 0, 1, 3).reshape(S.shape[2], -1)
    C = np.corrcoef(X)
    fam = []
    for k in range(len(NOMI)):
        for f in fam:
            if any(abs(C[k, j]) > RHO for j in f):
                f.append(k)
                break
        else:
            fam.append([k])
    return fam, C


def _modello(tt=None):
    """Modello calcolato usando solo le estrazioni fino all'indice tt (default: l'ultima)."""
    P, A, LAST, CS, ids = _dati()
    T = (P.shape[0] if tt is None else tt + 1)
    cache = _C.setdefault("modelli", {})
    if _C.get("modelli_dati") != P.shape[0]:
        cache.clear()
        _C["modelli_dati"] = P.shape[0]
    if T in cache:
        return cache[T]
    k = min(K, (T - 2) // 3)
    t0 = T - 1 - 2 * k
    S = np.zeros((2 * k + 1, len(RUOTE), len(NOMI), 90), dtype=np.float32)
    for j, t in enumerate(range(t0, T)):
        for w in range(len(RUOTE)):
            S[j, w] = _segnali(P, A, LAST, CS, t, w)
    fam, C = _famiglie(S[:-1])
    F = np.stack([S[:, :, f, :].mean(axis=2) for f in fam], axis=2)  # (t, w, fam, 90)
    pesi = np.full(len(fam), 1 / len(fam))
    for j in range(k):  # addestramento: solo passato
        t = t0 + j
        for w in range(len(RUOTE)):
            y = P[t + 1, w, 1:]
            for q in range(len(fam)):
                top = np.argsort(-F[j, w, q])[:10]
                pesi[q] *= math.exp(ETA * (y[top].sum() - 10 * P0))
        pesi /= pesi.sum()
    pesi = 0.8 * pesi + 0.2 / len(fam)  # evita che una sola famiglia prenda tutto
    m = max(2, len(fam) - 1)
    voti = (F >= THETA).sum(axis=2)
    score = np.tensordot(F, pesi, axes=([2], [0]))  # (t, w, 90)
    # test: ultimi k passi con esito noto
    ntr = hit = nf = hf = 0
    for j in range(k, 2 * k):
        t = t0 + j
        for w in range(len(RUOTE)):
            y = P[t + 1, w, 1:]
            top = np.argsort(-score[j, w])[:3]
            ntr += 3
            hit += int(y[top].sum())
            sel = np.nonzero((voti[j, w] >= m) & (score[j, w] >= 0.6))[0]
            nf += len(sel)
            hf += int(y[sel].sum())
    mod = dict(fam=fam, C=C, pesi=pesi, voti=voti[-1], score=score[-1], F=F[-1], m=m, k=k,
               ntr=ntr, hit=hit, nf=nf, hf=hf, ultimo=ids[T - 1], idx=T - 1)
    if len(cache) > 6:
        cache.pop(next(iter(cache)))
    cache[T] = mod
    return mod


def test_iperfrequenza(passi=9, estr=3000):
    """Numeri con IF >= soglia: escono entro 'passi' estrazioni più del caso? Campioni a distanza 'passi' (poco sovrapposti)."""
    if "if_key" in _C and _C["if_key"] == _dati()[0].shape[0]:
        return _C["if"]
    P, A, LAST, CS, ids = _dati()
    T = P.shape[0]
    n = h1 = h9 = 0
    for t in range(T - 1 - passi - estr, T - 1 - passi + 1, passi):
        for w in range(len(RUOTE)):
            sel = np.nonzero(indice_if(CS, t, w) >= SOGLIA_IF)[0] + 1
            n += len(sel)
            h1 += int(P[t + 1, w, sel].sum())
            h9 += int(P[t + 1:t + 1 + passi, w, sel].any(axis=0).sum())
    out = dict(n=n, h1=h1, h9=h9, passi=passi)
    _C["if_key"], _C["if"] = T, out
    return out


def _pval_p(hit, n, p):
    if n == 0:
        return 1.0
    mu, sd = n * p, math.sqrt(n * p * (1 - p))
    return 0.5 * math.erfc((hit - 0.5 - mu) / (sd * math.sqrt(2)))


def _pval(hit, n):
    """Probabilità di ottenere almeno 'hit' successi per puro caso (approssimazione normale)."""
    if n == 0:
        return 1.0
    mu, sd = n * P0, math.sqrt(n * P0 * (1 - P0))
    return 0.5 * math.erfc((hit - 0.5 - mu) / (sd * math.sqrt(2)))


def nome_famiglia(f):
    return " + ".join(NOMI[i] for i in f)


def tabella(ruota):
    """Prime 15 candidate di una ruota: voti, score e segnali per famiglia."""
    m = _modello()
    P, A, LAST, CS, ids = _dati()
    T = P.shape[0]
    w = RUOTE.index(ruota)
    ordine = np.argsort(-m["score"][w])[:15]
    righe = []
    for i in ordine:
        r = {"Numero": int(i + 1), "IF": round(float(indice_if(CS, T - 1, w)[i]), 2), "Voti": f"{int(m['voti'][w, i])}/{len(m['fam'])}",
             "Score": round(float(m["score"][w, i]) * 100, 1)}
        for q, f in enumerate(m["fam"]):
            r[nome_famiglia(f)] = round(float(m["F"][w, q, i]), 2)
        righe.append(r)
    return pd.DataFrame(righe)


def report():
    m = _modello()
    p1, p2 = _pval(m["hit"], m["ntr"]), _pval(m["hf"], m["nf"])
    r1 = 100 * m["hit"] / max(m["ntr"], 1)
    r2 = 100 * m["hf"] / max(m["nf"], 1)
    righe = ["### Famiglie di segnali (un voto ciascuna) e pesi adattivi"]
    for f, p in zip(m["fam"], m["pesi"]):
        righe.append(f"- **{nome_famiglia(f)}** · peso {p:.2f}")
    righe.append(f"\nUn segnale conta come voto se è nel 20% superiore. Convergenza forte: almeno {m['m']} voti su {len(m['fam'])} e score ≥ 60.")
    righe.append(f"\n### Validazione walk-forward ({m['k']} estrazioni mai viste dai pesi, 11 ruote, esito alla successiva)")
    righe.append("| Selezione | Casi | Usciti | Frequenza | Attesa per caso | Prob. di farlo per caso |\n|---|---|---|---|---|---|")
    righe.append(f"| Primi 3 per ruota | {m['ntr']} | {m['hit']} | {r1:.2f}% | {100 * P0:.2f}% | {p1:.2f} |")
    righe.append(f"| Convergenza forte | {m['nf']} | {m['hf']} | {r2:.2f}% | {100 * P0:.2f}% | {p2:.2f} |")
    t = test_iperfrequenza()
    q9 = 1 - (1 - P0) ** t["passi"]
    righe.append("\n### Iperfrequenza da sola (IF ≥ 2 su finestre 18/36/54/90, ultime 3.000 estrazioni)")
    righe.append("| Esito | Casi | Usciti | Frequenza | Attesa per caso | Prob. di farlo per caso |\n|---|---|---|---|---|---|")
    righe.append(f"| Alla successiva | {t['n']} | {t['h1']} | {100 * t['h1'] / max(t['n'], 1):.2f}% | {100 * P0:.2f}% | {_pval_p(t['h1'], t['n'], P0):.2f} |")
    righe.append(f"| Entro {t['passi']} estrazioni | {t['n']} | {t['h9']} | {100 * t['h9'] / max(t['n'], 1):.2f}% | {100 * q9:.2f}% | {_pval_p(t['h9'], t['n'], q9):.2f} |")
    if min(p1, p2) < 0.01:
        righe.append("\n**Esito:** il filtro supera il caso in questo test. Va ripetuto su un altro periodo prima di fidarsene.")
    else:
        righe.append("\n**Esito:** in questo test il filtro **non si distingue dal caso**: serve a ordinare i numeri, non a prevederli.")
    return "\n".join(righe)


def verifica(idx, n1, n2, w1, w2, colpi=9):
    """Cosa è uscito dopo l'estrazione idx per i due numeri sulle due ruote."""
    P, A, LAST, CS, ids = _dati()
    dates = get_liv(0)[1]
    T = P.shape[0]
    nn = (n1 + 1, n2 + 1)
    ws = (w1, w2)
    righe = [f"### Verifica sulle estrazioni successive all'ID {ids[idx]}",
             f"Giocata: ambata {nn[0]} e {nn[1]} su {RUOTE[w1]} e {RUOTE[w2]} (ambo {nn[0]}-{nn[1]} sulle stesse ruote)."]
    disp = min(colpi, T - 1 - idx)
    if disp <= 0:
        righe.append("\nNessuna estrazione successiva: la giocata è ancora in corso, non si può verificare.")
        return "\n".join(righe)
    righe.append("\n| Colpo | ID | Data | " + " | ".join(RUOTE[w] for w in ws) + " |\n|---|---|---|" + "---|" * len(ws))
    amb, ambo = {}, {}
    for j in range(1, disp + 1):
        t = idx + j
        try:
            d = pd.to_datetime(dates[ids[t]]).strftime("%d/%m/%Y")
        except Exception:
            d = str(dates.get(ids[t], ""))
        celle = []
        for w in ws:
            usc = [n for n in nn if P[t, w, n]]
            for n in usc:
                amb.setdefault((n, w), j)
            if len(usc) == 2:
                ambo.setdefault(w, j)
            celle.append(" ".join(f"**{n}**" for n in usc) if usc else "—")
        righe.append(f"| {j} | {ids[t]} | {d} | " + " | ".join(celle) + " |")
    righe.append(f"\nColpi verificati: {disp} su {colpi}" + (" (gli altri non sono ancora stati estratti)." if disp < colpi else "."))
    tot = len(nn) * len(ws)
    righe.append(f"\n**Ambate uscite:** {len(amb)} su {tot} combinazioni numero/ruota"
                 + (": " + ", ".join(f"{n} su {RUOTE[w]} (colpo {j})" for (n, w), j in amb.items()) if amb else "")
                 + f" · **Ambo:** {'uscito su ' + ', '.join(RUOTE[w] + ' (colpo ' + str(j) + ')' for w, j in ambo.items()) if ambo else 'non uscito'}.")
    atteso = tot * (1 - (1 - P0) ** disp)
    righe.append(f"Per puro caso, in {disp} colpi, mi aspetto circa **{atteso:.2f}** ambate su {tot} combinazioni.")
    return "\n".join(righe)


def verdetto(id_in=None):
    """Combina convergenza algoritmica e Consiglio Statistico: due numeri e due ruote.
    Con id_in usa solo i dati fino a quell'estrazione e mostra cosa è uscito dopo."""
    ids = _dati()[4]
    tt = None
    if id_in not in (None, ""):
        try:
            tt = ids.index(int(float(str(id_in).strip())))
        except (ValueError, TypeError):
            raise ValueError(f"ID {id_in} non valido: scegli un numero tra {ids[min(len(ids) - 1, 300)]} e {ids[-1]}")
        if tt < 300:
            raise ValueError("Servono almeno 300 estrazioni precedenti: scegli un ID più recente.")
    m = _modello(tt)
    ult = m["ultimo"]
    alg = np.vstack([_pct(m["score"][w]) for w in range(len(RUOTE))])
    cons = np.zeros_like(alg)
    for w, r in enumerate(RUOTE):
        sc = np.zeros(90)
        for d in consiglio_statistico(r, ult):
            sc[d["num"] - 1] = d["score"]
        cons[w] = _pct(sc)
    desc = {}
    try:
        import spie
        sp, desc = spie.punteggi_verdetto(m["idx"])
        spp = np.vstack([_pct(sp[w], azzera=True) for w in range(len(RUOTE))])
        Fin = 0.4 * alg + 0.4 * cons + 0.2 * spp
    except Exception:
        Fin = 0.5 * alg + 0.5 * cons
    n_forti = (Fin >= 0.9).sum(axis=0)
    per_num = Fin.max(axis=0) + 0.05 * n_forti
    n1, n2 = (int(x) for x in np.argsort(-per_num)[:2])
    somma = Fin[:, n1] + Fin[:, n2]
    w1, w2 = (int(x) for x in np.argsort(-somma)[:2])
    top = []
    for n in np.argsort(-per_num)[:10]:
        w = int(np.argmax(Fin[:, n]))
        top.append({"Numero": int(n + 1), "Miglior ruota": RUOTE[w], "Indice": round(float(per_num[n]) * 100, 1),
                    "Ruote forti": int(n_forti[n]), "Voti algoritmica": int(m["voti"][w, n]),
                    "Spia attiva": desc.get((w, int(n)), "—")})
    p1 = _pval(m["hit"], m["ntr"])
    stato = ("supera il caso nel test" if p1 < 0.01 else "nel test passato non si distingue dal caso")
    html = (f"<div style='border:3px solid #b00020;border-radius:12px;padding:16px;text-align:center'>"
            f"<div style='font-size:15px'>Dati fino all'ID {ult}</div>"
            f"<div style='font-size:34px;font-weight:900;margin:6px'>Numeri: {n1 + 1} · {n2 + 1}</div>"
            f"<div style='font-size:26px;font-weight:800'>Ruote: {RUOTE[w1]} · {RUOTE[w2]}</div>"
            f"<div style='margin-top:8px'>Ambata su ciascun numero, sulle due ruote insieme. Logiche usate: convergenza, Consiglio Statistico e spie.</div>"
            f"<div style='margin-top:8px;font-size:13px;opacity:.85'>È una classifica dei numeri che più criteri indicano, "
            f"non una previsione: il metodo {stato}. Le estrazioni sono indipendenti e il gioco ha vincite medie inferiori alla spesa.</div></div>")
    return html, pd.DataFrame(top), verifica(m["idx"], n1, n2, w1, w2)
