"""Frequenze dei numeri per posizione ordinata (statistiche d'ordine) per il Lotto: 5 numeri su 90."""
import math
from math import comb
import numpy as np
import plotly.graph_objects as go
from scipy.stats import chi2
from algoritmica import _dati
from engine import RUOTE

COLORI = ["#3b9fff", "#1de98e", "#ff2d4e", "#f5c030", "#8b4cf5"]
TUTTE = "Tutte le ruote"
PERIODI = {"Tutto l'archivio": None, "Ultime 3000": 3000, "Ultime 1000": 1000, "Ultime 300": 300}


def teoria(k, n):
    """Attesi per la posizione k (1..5): P(X_k = v) = C(v-1,k-1)*C(90-v,5-k)/C(90,5)."""
    tot = comb(90, 5)
    return np.array([n * comb(v - 1, k - 1) * comb(90 - v, 5 - k) / tot for v in range(1, 91)])


def conteggi(ruota, periodo):
    P, A, LAST, CS, ids = _dati()
    w = list(range(len(RUOTE))) if ruota == TUTTE else [RUOTE.index(ruota)]
    X = A[:, w, :].reshape(-1, 5) if ruota == TUTTE else A[:, w[0], :]
    lim = PERIODI.get(periodo)
    if lim:
        X = A[-lim:, w, :].reshape(-1, 5) if ruota == TUTTE else A[-lim:, w[0], :]
    X = X[(X > 0).all(axis=1)]
    X = np.sort(X, axis=1)
    n = len(X)
    cnt = np.zeros((5, 90))
    for k in range(5):
        cnt[k] = np.bincount(X[:, k], minlength=91)[1:]
    return cnt, n


def statistiche(cnt, n):
    righe, celle = [], []
    for k in range(5):
        o, e = cnt[k], teoria(k + 1, n)
        ob, eb, a, b = [], [], 0.0, 0.0
        for x, y in zip(o, e):
            a += x; b += y
            if b >= 5:
                ob.append(a); eb.append(b); a = b = 0.0
        if b > 0 and ob:
            ob[-1] += a; eb[-1] += b
        ob, eb = np.array(ob), np.array(eb)
        ch = float(((ob - eb) ** 2 / eb).sum()); df = len(ob) - 1
        righe.append((k + 1, ch, df, float(chi2.sf(ch, df))))
        for v in range(90):
            if e[v] >= 5:
                celle.append((abs((o[v] - e[v]) / math.sqrt(e[v] * (1 - e[v] / n))), k + 1, v + 1, int(o[v]), e[v]))
    celle.sort(reverse=True)
    return righe, celle


def grafico(ruota, periodo, modo, posizioni):
    cnt, n = conteggi(ruota, periodo)
    delta = modo == "Delta (reale − teoria)"
    x = list(range(1, 91))
    fig = go.Figure()
    for k in range(5):
        if (k + 1) not in posizioni:
            continue
        e = teoria(k + 1, n)
        y = cnt[k] - e if delta else cnt[k]
        fig.add_bar(x=x, y=y, name=f"Posizione {k + 1}", marker_color=COLORI[k], opacity=0.75,
                    customdata=np.stack([cnt[k], e], axis=1),
                    hovertemplate="Numero %{x}<br>Reale %{customdata[0]:.0f} · Teoria %{customdata[1]:.1f}<extra>Pos. " + str(k + 1) + "</extra>")
        if not delta:
            fig.add_scatter(x=x, y=e, mode="lines", line=dict(color=COLORI[k], dash="dash", width=2),
                            name=f"Teoria {k + 1}", hoverinfo="skip")
    if delta:
        fig.add_hline(y=0, line_dash="dash", line_color="gray")
    fig.update_layout(barmode="group", height=560, template="plotly_dark",
                      title=f"Frequenze per posizione ordinata · {ruota} · {n} estrazioni" + (" (11 ruote insieme)" if ruota == TUTTE else ""),
                      xaxis_title="Numero", yaxis_title="Scarto dalla teoria" if delta else "Uscite",
                      legend=dict(orientation="h", y=-0.2), margin=dict(l=40, r=10, t=50, b=40))
    return fig


def report(ruota, periodo):
    cnt, n = conteggi(ruota, periodo)
    righe, celle = statistiche(cnt, n)
    ncell = len(celle)
    ps = [r[3] for r in righe]
    out = [f"### Test sulle frequenze per posizione · {ruota} · {n} estrazioni",
           "Ogni estrazione di 5 numeri viene ordinata dal più piccolo al più grande. La teoria è la distribuzione esatta delle statistiche d'ordine per 5 numeri su 90.",
           "\n| Posizione | Chi-quadro | Gradi di libertà | Prob. di scarto simile per caso |\n|---|---|---|---|"]
    out += [f"| {k} | {ch:.1f} | {df} | {p:.2f} |" for k, ch, df, p in righe]
    sopra2 = sum(c[0] > 2 for c in celle)
    out.append(f"\nSu {ncell} celle con attesa ≥ 5: scarti oltre 2 deviazioni standard **{sopra2}** (per caso ne attendiamo circa {ncell * 0.0455:.1f}); oltre 3: **{sum(c[0] > 3 for c in celle)}** (attese circa {ncell * 0.0027:.1f}).")
    out.append("\n**Scarti maggiori:** " + "; ".join(f"pos. {c[1]} numero {c[2]}: reale {c[3]} vs teoria {c[4]:.1f}" for c in celle[:4]))
    forti = [p for p in ps if p < 0.01]
    if forti:
        out.append(f"\n**Esito:** {len(forti)} posizioni con scarto molto improbabile per caso: da verificare su un altro periodo (potrebbe dipendere dai dati o dal periodo scelto).")
    else:
        out.append("\n**Esito:** nessuna posizione mostra uno scarto che il caso non spieghi. Le barre alte o basse non indicano numeri da giocare.")
    out.append("\nAttenzione: usando molte ruote e periodi, qualche scarto sembrerà significativo comunque. Va confermato su dati non usati per scegliere il periodo.")
    return "\n".join(out)
