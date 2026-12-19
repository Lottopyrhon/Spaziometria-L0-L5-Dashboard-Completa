"""Spie: quando esce il numero A (spia), quale numero B esce più spesso subito dopo?
Si misura quante volte B segue A rispetto al caso, con prova su dati mai usati per sceglierla."""
import math
import numpy as np
import pandas as pd
from algoritmica import _dati, P0
from engine import RUOTE, get_liv

NW = len(RUOTE)
MINOCC = 30
ZSEL = 3.5


def _nome(i):
    return f"{i % 91} ({RUOTE[i // 91]})"


def _flat(P):
    return P.reshape(P.shape[0], NW * 91)


def _futuro(F, L):
    cs = np.cumsum(F, axis=0, dtype=np.int32)
    fut = np.zeros(F.shape, dtype=bool)
    fut[:F.shape[0] - L] = (cs[L:] - cs[:F.shape[0] - L]) > 0
    return fut


def _conta(F, fut, r0, r1):
    """Conteggi per le righe r0..r1 incluse: C[a,b] = volte in cui b segue a."""
    A = F[r0:r1 + 1].astype(np.float32)
    B = fut[r0:r1 + 1].astype(np.float32)
    return A.T @ B, A.sum(axis=0)


def _z(C, Os, pb, minocc):
    """z di ogni coppia rispetto alla frequenza propria del numero che segue (pb, per colonna)."""
    pb = np.clip(pb, 1e-4, 1 - 1e-4)[None, :]
    sd = np.sqrt(np.maximum(Os, 1)[:, None] * pb * (1 - pb))
    z = (C - Os[:, None] * pb) / sd
    z[Os < minocc, :] = 0
    return z


def _maschera(stessa):
    m = np.ones((NW * 91, NW * 91), dtype=bool)
    if stessa:
        w = np.arange(NW * 91) // 91
        m = w[:, None] == w[None, :]
    num = np.arange(NW * 91) % 91
    return m & (num[None, :] > 0) & (num[:, None] > 0)


PERIODI = ["Dal 2005 (tutte le 11 ruote)", "Tutto l'archivio (10 ruote, senza Nazionale)",
           "Ultime 3000", "Ultime 1000"]


def _inizio(A, ws=None):
    """Prima estrazione da cui le ruote scelte hanno dati (la Nazionale parte dopo le altre)."""
    att = (A > 0).any(axis=2)
    return int(max(np.argmax(att[:, w]) for w in (range(NW) if ws is None else ws)))


def analisi(tt=None, stessa=True, L=1, minocc=MINOCC, zsel=ZSEL, periodo=PERIODI[0]):
    P, A, LAST, CS, ids = _dati()
    tt = P.shape[0] - 1 if tt is None else tt
    senza_nz = periodo.startswith("Tutto")
    ok = np.array([not (senza_nz and RUOTE[w] == "NZ") for w in range(NW)])
    t0 = _inizio(A, [w for w in range(NW) if ok[w]])
    if periodo.startswith("Ultime"):
        t0 = max(t0, tt - int(periodo.split()[1]))
    if tt - t0 < 300:
        raise ValueError("Servono almeno 300 estrazioni con tutte le ruote: scegli un ID più recente.")
    F = _flat(P)[t0:tt + 1]
    n = tt - t0                      # indice dell'ultima estrazione dentro F
    fut = _futuro(F, L)
    p = 1 - (1 - P0) ** L
    mask = _maschera(stessa)
    okf = np.repeat(ok, 91)
    mask = mask & okf[:, None] & okf[None, :]
    # --- pesi su tutti i dati fino a tt
    C, Os = _conta(F, fut, 0, n - L)
    pb = fut[:n - L + 1].mean(axis=0)
    z = _z(C, Os, pb, minocc)
    z = np.where(mask, z, 0)
    n_val = int(((Os >= minocc)[:, None] & mask).sum())
    attese = n_val * 0.5 * math.erfc(zsel / math.sqrt(2))
    sopra = int((z >= zsel).sum())
    # --- stabilità: la coppia deve reggere in entrambe le metà del periodo
    mid = (n - L + 1) // 2
    C1, O1 = _conta(F, fut, 0, mid - 1)
    C2, O2 = _conta(F, fut, mid, n - L)
    z1 = _z(C1, O1, fut[:mid].mean(axis=0), minocc // 2)
    z2 = _z(C2, O2, fut[mid:n - L + 1].mean(axis=0), minocc // 2)
    # --- spie attive nell'estrazione tt
    attive = np.nonzero(F[n])[0]
    zatt = z[[a for a in attive if a % 91 != 0]]
    righe = []
    for a in attive:
        if a % 91 == 0 or Os[a] < minocc:
            continue
        zz = np.where(mask[a], z[a], -9)
        for b in np.argsort(-zz)[:2]:
            righe.append(dict(a=int(a), b=int(b), occ=int(Os[a]), vol=int(C[a, b]), z=float(z[a, b]),
                              stab=bool(z1[a, b] >= 1.5 and z2[a, b] >= 1.5), conc=int((zatt[:, b] >= 2).sum())))
    # --- validazione walk-forward: scelta sul primo 75%, prova sul resto
    cut = int(0.75 * (n + 1))
    Ct, Ot = _conta(F, fut, 0, cut - L)
    pbt = np.clip(fut[:cut - L + 1].mean(axis=0), 1e-4, 1 - 1e-4)
    zt = np.where(mask, _z(Ct, Ot, pbt, minocc), 0)
    sel = zt >= zsel
    Cv, Ov = _conta(F, fut, cut, n - L)
    W = sel * Ov[:, None]
    trials = float(W.sum())
    hits = float((sel * Cv).sum())
    atteso = float((W * pbt[None, :]).sum())
    var = float((W * pbt[None, :] * (1 - pbt[None, :])).sum())
    val = dict(n_sel=int(sel.sum()), trials=trials, hits=hits, p=p, cut=t0 + cut, tt=tt, L=L, n=n + 1, atteso=atteso, var=var)
    return dict(pb=pb, t0=t0, ids=ids, tt=tt, righe=righe, z=z, C=C, Os=Os, n_val=n_val, attese=attese, sopra=sopra,
                val=val, fut=fut, p=p, zsel=zsel, minocc=minocc, mask=mask)


def _pval(h, mu, var):
    if var <= 0:
        return 1.0
    return 0.5 * math.erfc((h - 0.5 - mu) / (math.sqrt(var) * math.sqrt(2)))


def tabella_e_report(tt=None, stessa=True, L=1, minocc=MINOCC, zsel=ZSEL, periodo=PERIODI[0]):
    r = analisi(tt, stessa, L, minocc, zsel, periodo)
    ids = r["ids"]
    dates = get_liv(0)[1]
    P = _dati()[0]
    T = P.shape[0]
    righe = []
    for x in r["righe"]:
        usc = ""
        t = r["tt"]
        if t + 1 < T:
            fin = min(T - 1, t + L)
            w, n = divmod(x["b"], 91)
            usc = "sì" if P[t + 1:fin + 1, w, n].any() else "no"
        righe.append({"Spia": _nome(x["a"]), "Uscita volte": x["occ"], "Segue": _nome(x["b"]),
                      "Dopo la spia": x["vol"], "% storica": round(100 * x["vol"] / x["occ"], 1),
                      "% per caso": round(100 * float(r["pb"][x["b"]]), 1), "z": round(x["z"], 1),
                      "Stabile": "sì" if x["stab"] else "no", "Spie concordi": x["conc"],
                      "Valutazione": "⭐ Determinante" if x["z"] >= zsel else "",
                      **({"Uscito dopo?": usc} if usc else {})})
    df = pd.DataFrame(righe).sort_values("z", ascending=False).head(25).reset_index(drop=True) if righe else pd.DataFrame()
    if len(df):
        cand = df[(df["z"] >= zsel) & (df["Stabile"] == "sì")]
        if len(cand):
            df.loc[cand.index[0], "Valutazione"] = "🏆 MIGLIORE"
    migliori = df[df["Valutazione"] != ""] if len(df) else df
    v = r["val"]
    pv = _pval(v["hits"], v["atteso"], v["var"])
    pr = 100 * v["hits"] / max(v["trials"], 1)
    pa = 100 * v["atteso"] / max(v["trials"], 1)
    nval = f"{r['n_val']:,}".replace(",", ".")
    try:
        d = pd.to_datetime(dates[ids[r["tt"]]]).strftime("%d/%m/%Y")
    except Exception:
        d = ""
    try:
        d0 = pd.to_datetime(dates[ids[r["t0"]]]).strftime("%d/%m/%Y")
    except Exception:
        d0 = ""
    if len(migliori):
        top = migliori.iloc[0]
        best = (f"**Spia migliore:** {top['Spia']} → {top['Segue']}: dopo la spia il numero è uscito {top['Dopo la spia']} volte su {top['Uscita volte']} "
                f"({top['% storica']}% contro {top['% per caso']}% per caso; stabile nelle due metà del periodo: {top['Stabile']}; spie concordi: {top['Spie concordi']}). Spie evidenziate: {len(migliori)}.")
    else:
        best = "**Nessuna spia di questa estrazione supera la soglia di \"determinante\".**"
    if len(migliori) and not (migliori["Valutazione"].str.startswith("🏆")).any():
        best += " Nessuna è anche stabile nelle due metà del periodo, quindi non c'è una spia \"migliore\"."
    md = [best, f"\nPeriodo analizzato: {v['n']} estrazioni" + (f" dal {d0}" if d0 else "") + f" ({periodo}).",
          f"### Spie dell'estrazione ID {ids[r['tt']]} {('del ' + d) if d else ''}",
          f"Coppie spia → numero successivo (entro {v['L']} {'colpo' if v['L'] == 1 else 'colpi'}) valutate su {v['n']} estrazioni; per caso un numero segue una spia con una probabilità pari alla sua frequenza (circa {100 * r['p']:.1f}%).",
          f"\n**Quanto sono credibili.** Con {nval} coppie possibili, per puro caso ne supererebbero la soglia (z ≥ {r['zsel']}) circa **{r['attese']:.0f}**. Ne ho trovate **{r['sopra']}**.",
          f"\n### Prova su dati nuovi (scelta fino all'ID {ids[v['cut'] - 1]}, verifica sulle estrazioni successive)",
          f"Coppie scelte: {v['n_sel']}. Su {v['trials']:.0f} occasioni, il numero successivo è uscito **{v['hits']:.0f}** volte = **{pr:.2f}%**, contro **{pa:.2f}%** attesi per caso, tenendo conto di quanto escono di solito quei numeri (probabilità di farlo per caso: {pv:.2f})."]
    if v["n_sel"] == 0:
        md.append("\nNessuna coppia ha superato la soglia nel periodo di scelta.")
    elif pv < 0.01 and pr > pa:
        md.append("\n**Esito:** le spie scelte sul passato hanno battuto il caso anche su dati nuovi. È un buon segno, da ripetere su altri periodi.")
    else:
        md.append("\n**Esito:** le spie scelte sul passato **non hanno battuto il caso** su dati nuovi: quelle che sembravano determinanti erano in gran parte coincidenze.")
    return df, "\n".join(md)


def punteggi_verdetto(tt, L=1):
    """Per la scheda Verdetto: punteggio (ruota, numero) dalle spie attive e spia principale."""
    r = analisi(tt, stessa=False, L=L)
    S = np.zeros((NW, 90))
    desc = {}
    z = r["z"]
    for a in np.nonzero(_flat(_dati()[0])[:tt + 1][tt])[0]:
        if a % 91 == 0:
            continue
        za = z[a]
        for b in np.nonzero(za >= 2.0)[0]:
            w, n = divmod(int(b), 91)
            if za[b] > S[w, n - 1]:
                S[w, n - 1] = za[b]
                desc[(w, n - 1)] = f"{_nome(int(a))} → {n} ({100 * r['C'][a, b] / r['Os'][a]:.0f}%, z {za[b]:.1f})"
    return S, desc


_BT = {}


def backtest_scorrimento(stessa=True, L=1, periodo=PERIODI[1], passo=100, top=3, zsel=ZSEL, minocc=MINOCC):
    """Ogni 'passo' estrazioni rifà la scelta usando solo il passato e gioca, per ogni estrazione, le prime 'top'
    spie determinanti: conta quante volte il numero indicato è uscito, rispetto a quanto atteso per caso."""
    P, A, LAST, CS, ids = _dati()
    chiave = (P.shape[0], stessa, L, periodo, passo, top, zsel, minocc)
    if chiave in _BT:
        return _BT[chiave]
    senza_nz = periodo.startswith("Tutto")
    ok = np.array([not (senza_nz and RUOTE[w] == "NZ") for w in range(NW)])
    t0 = _inizio(A, [w for w in range(NW) if ok[w]])
    if periodo.startswith("Ultime"):
        t0 = max(t0, P.shape[0] - 1 - int(periodo.split()[1]))
    F = _flat(P)[t0:]
    n = F.shape[0] - 1
    fut = _futuro(F, L)
    mask = _maschera(stessa)
    okf = np.repeat(ok, 91)
    mask = mask & okf[:, None] & okf[None, :]
    inizio = max(int(0.4 * n), 300)
    pick = hit = ex = var = 0.0
    dr_con = dr_tot = 0
    for cut in range(inizio, n - L, passo):
        C, Os = _conta(F, fut, 0, cut - L)
        pb = np.clip(fut[:cut - L + 1].mean(axis=0), 1e-4, 1 - 1e-4)
        z = np.where(mask, _z(C, Os, pb, minocc), 0)
        for r in range(cut, min(cut + passo, n - L + 1)):
            act = np.nonzero(F[r])[0]
            act = act[act % 91 != 0]
            best = z[act].max(axis=0)
            cand = np.nonzero(best >= zsel)[0]
            dr_tot += 1
            if len(cand) == 0:
                continue
            cand = cand[np.argsort(-best[cand])[:top]]
            dr_con += 1
            pick += len(cand)
            hit += float(fut[r, cand].sum())
            ex += float(pb[cand].sum())
            var += float((pb[cand] * (1 - pb[cand])).sum())
    pv = _pval(hit, ex, var)
    d0 = get_liv(0)[1]
    out = dict(pick=pick, hit=hit, ex=ex, pv=pv, dr_con=dr_con, dr_tot=dr_tot, L=L, periodo=periodo, top=top, cuts=len(range(inizio, n - L, passo)), n=n + 1)
    _BT[chiave] = out
    return out


def report_scorrimento(stessa=True, L=1, periodo=PERIODI[1], top=3):
    o = backtest_scorrimento(stessa, L, periodo, top=top)
    if o["pick"] == 0:
        return "Nessuna giocata: con questa soglia nessuna spia è risultata determinante nel periodo."
    r = 100 * o["hit"] / o["pick"]
    a = 100 * o["ex"] / o["pick"]
    esito = ("**Esito:** a scorrimento le spie hanno battuto il caso. È un risultato da confermare su altri periodi." if o["pv"] < 0.01 and r > a
             else "**Esito:** a scorrimento le spie **non hanno battuto il caso**: la differenza è compatibile con le oscillazioni casuali.")
    return (f"### Verifica a scorrimento ({o['periodo']}, {o['n']} estrazioni)\n"
            f"Ogni 100 estrazioni la scelta delle spie viene rifatta usando **solo il passato**; per ogni estrazione si giocano al massimo {o['top']} numeri indicati dalle spie determinanti "
            f"(entro {o['L']} {'colpo' if o['L'] == 1 else 'colpi'}).\n\n"
            f"| Estrazioni con almeno una giocata | Numeri giocati | Usciti | Frequenza | Attesa per caso | Prob. di farlo per caso |\n|---|---|---|---|---|---|\n"
            f"| {o['dr_con']} su {o['dr_tot']} | {o['pick']:.0f} | {o['hit']:.0f} | {r:.2f}% | {a:.2f}% | {o['pv']:.2f} |\n\n" + esito)
