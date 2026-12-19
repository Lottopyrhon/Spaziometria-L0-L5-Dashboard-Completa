"""V.S. (Valutazione Statistica) - modalità LINEARE del programma ICQ Predittore (scheda Pesi e Valutazione).
V.S. = -(pesi singoli + peso gruppo) + (intervalli spaziali + temporali) + (ripetizioni eventi),
poi moltiplicato per il fattore dei blocchi coperti dal terzo numero."""
import math
import numpy as np
from algoritmica import _dati, P0
from engine import RUOTE

DIM, NB = 18, 10
EV_RIP, EV_QQ, EV_QS = 13, 25, 91
FIN = 1500
_OCC = {}


def _occ(P, w, n):
    k = (P.shape[0], w, n)
    if k not in _OCC:
        _OCC[k] = np.nonzero(P[:, w, n])[0]
    return _OCC[k]


def per_numero(P, LAST, t, w):
    """Pesi singoli, ripetizioni su se stesso e ritardo per tutti i 90 numeri (solo dati fino a t)."""
    nums = np.arange(1, 91)
    s = np.full(90, t)
    peso = np.zeros(90)
    for _ in range(NB):
        p = np.where(s >= 0, LAST[np.clip(s, 0, None), w, nums], -1)
        trov = (s >= 0) & (p >= 0) & (s - p <= DIM - 1)
        peso += np.where(trov, s - p, DIM)
        s = np.where(trov, p - 1, s - DIM)
    rip = np.zeros(90)
    for n in nums:
        occ = _occ(P, w, n)
        k = np.searchsorted(occ, t, side="right")
        ult = occ[max(0, k - EV_RIP - 1):k]
        if len(ult) > 1:
            rip[n - 1] = (np.diff(ult) <= DIM).sum()
    ritardo = t - LAST[t, w, 1:]
    return peso, rip, ritardo


def terna(P, LAST, t, w, tr, pn, rp, rd):
    a, b, c = sorted(tr)
    peso_g = min(DIM, t - max(LAST[t, w, a], LAST[t, w, b], LAST[t, w, c])) + (NB - 1) * DIM
    pesi = pn[a - 1] + pn[b - 1] + pn[c - 1] + peso_g
    r1, r2, r3 = sorted([rd[a - 1], rd[b - 1], rd[c - 1]])
    spaz = (b - a) + (c - b) + (c - a) + (90 - c + a) + (90 - (c - a))      # = 180 sempre
    temp = (r2 - r1) + (r3 - r2) + (r3 - r1) + (r1 + r2) + (r2 + r3)
    lo = max(0, t - FIN + 1)
    seg = P[lo:t + 1, w][:, [a, b, c]]
    pos = (np.nonzero(seg.any(axis=1))[0] + lo)[::-1]
    gaps = pos[:-1] - pos[1:]
    qq = int((gaps[:EV_QQ] <= DIM).sum())
    qs = 0
    if len(pos) > 1:
        idx = pos[1:EV_QS + 1]
        s2 = seg[idx - lo]
        primo = np.where(s2[:, 0], a, np.where(s2[:, 1], b, c))
        J = idx[:, None] + np.arange(1, DIM + 1)[None, :]
        v = P[np.minimum(J, t), w, primo[:, None]] & (J <= t)
        qs = int(v.any(axis=1).sum())
    eventi = rp[a - 1] + rp[b - 1] + rp[c - 1] + qq + qs
    vs = -pesi + spaz + temp + eventi
    return vs, dict(pesi=float(pesi), intervalli=float(spaz + temp), eventi=float(eventi), spaz=spaz, temp=float(temp))


def fattore(P, t, w, tr):
    """Aggiustamento 'blocchi coperti': meno blocchi nuovi porta il terzo numero, più alto il V.S."""
    a, b, c = sorted(tr)
    bl = lambda n: set((_occ(P, w, n)[:np.searchsorted(_occ(P, w, n), t, side="right")] // DIM).tolist())
    nuovo = len(bl(c) - (bl(a) | bl(b)))
    tot = max(1, (t + 1) // DIM)
    return 1.5 - 0.5 * nuovo / tot


def calcola(ruota, tr, tt=None):
    P, A, LAST, CS, ids = _dati()
    t = P.shape[0] - 1 if tt is None else tt
    w = RUOTE.index(ruota)
    pn, rp, rd = per_numero(P, LAST, t, w)
    vs, comp = terna(P, LAST, t, w, tr, pn, rp, rd)
    f = fattore(P, t, w, tr)
    comp["fattore"] = f
    comp["vs_aggiustato"] = vs * f
    return vs, comp, (pn, rp, rd)


def _pct(P, LAST, t, w, v, n=300, seed=5):
    rng = np.random.default_rng(seed)
    pn, rp, rd = per_numero(P, LAST, t, w)
    vals = []
    for _ in range(n):
        tr = tuple(sorted(rng.choice(np.arange(1, 91), 3, replace=False).tolist()))
        vals.append((terna(P, LAST, t, w, tr, pn, rp, rd)[0], tr))
    vals.sort()
    return float(np.mean([x[0] <= v for x in vals]) * 100), vals


def report(ruota, testo="", tt=None):
    P, A, LAST, CS, ids = _dati()
    t = P.shape[0] - 1 if tt is None else tt
    if t < 400:
        raise ValueError("Servono almeno 400 estrazioni precedenti.")
    w = RUOTE.index(ruota)
    nums = [int(x) for x in testo.replace("-", " ").replace(",", " ").split()]
    righe = [f"### V.S. lineare · {ruota} · dati fino all'ID {ids[t]}"]
    if len(nums) == 3 and len(set(nums)) == 3 and all(1 <= x <= 90 for x in nums):
        tr = tuple(sorted(nums))
        v, comp, _ = calcola(ruota, tr, t)
        pc, _ = _pct(P, LAST, t, w, v)
        righe += [f"**Terna {'-'.join(map(str, tr))}**: V.S. = **{v:.0f}** (aggiustato per blocchi coperti: {comp['vs_aggiustato']:.0f}).",
                  f"\n| Componente | Valore |\n|---|---|\n| Pesi (singoli + gruppo), con segno meno | −{comp['pesi']:.0f} |",
                  f"| Intervalli (spaziali = 180 sempre, temporali {comp['temp']:.0f}) | +{comp['intervalli']:.0f} |",
                  f"| Ripetizioni eventi | +{comp['eventi']:.0f} |",
                  f"\nPosizione tra 300 terne casuali: più basso del **{100 - pc:.0f}%** di esse (V.S. basso = più \"segnalata\")."]
    else:
        pc, vals = _pct(P, LAST, t, w, -1e9)
        righe.append("Le 5 terne con V.S. più basso in un campione di 300 terne casuali:")
        righe.append("\n| Terna | V.S. |\n|---|---|")
        righe += [f"| {'-'.join(map(str, tr))} | {v:.0f} |" for v, tr in vals[:5]]
    righe.append("\nNota: il V.S. è un punteggio ricavato dal passato; sul passato non risulta legato alle uscite successive (vedi *Verifica sul passato*).")
    return "\n".join(righe)


def validazione():
    P, A, LAST, CS, ids = _dati()
    T = P.shape[0]
    H = 9
    rng = np.random.default_rng(11)
    ws = [RUOTE.index(x) for x in ("BA", "FI", "MI", "NA", "RO", "TO")]
    rows = []
    for w in ws:
        for t in range(T - 1 - H - 1200, T - 1 - H, 20):
            pn, rp, rd = per_numero(P, LAST, t, w)
            S = []
            for _ in range(100):
                tr = tuple(sorted(rng.choice(np.arange(1, 91), 3, replace=False).tolist()))
                v = terna(P, LAST, t, w, tr, pn, rp, rd)[0]
                fut = P[t + 1:t + 1 + H, w][:, list(tr)]
                S.append((v, int(fut.any(axis=0).any()), int((fut.sum(axis=1) >= 2).any())))
            rows.append(S)
    R = np.array(rows, float)
    n = len(R)
    out = [f"### Verifica sul passato del V.S. ({n} prove · 6 ruote · ultime 1.200 estrazioni · esito entro {H} colpi)",
           "Per ogni prova si calcola il V.S. di 100 terne casuali con i soli dati precedenti e si confronta il 10% con V.S. più basso con tutto il campione.",
           "\n| Esito | Differenza (punti %) | z |\n|---|---|---|"]
    for col, nm in ((1, "ambata (almeno 1 numero)"), (2, "ambo (almeno 2 numeri)")):
        d = np.array([r[np.argsort(r[:, 0])[:10], col].mean() - r[:, col].mean() for r in R])
        out.append(f"| {nm} | {100 * d.mean():+.2f} | {d.mean() / (d.std() / math.sqrt(n) + 1e-12):+.2f} |")
    out.append("\nUn |z| sotto 2 indica una differenza compatibile col caso.")
    return "\n".join(out)
