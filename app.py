# app.py — Spaziometria L0→L5 · Dashboard Completa + Radar Radiale Energetico
# --- Avvio nel browser (GitHub Pages / Pyodide): abilita requests via fetch ---
import sys as _sys
if _sys.platform == "emscripten":
    try:
        import pyodide_http
        pyodide_http.patch_all()
    except Exception as _e:
        print("pyodide_http non disponibile:", _e)
    # Gradio-Lite aggiunge la cartella dell'app a sys.path solo mentre lo script gira:
    # i moduli importati piu' tardi dentro le funzioni non si troverebbero. Li carichiamo subito.
    for _m in ("algoritmica", "posizioni", "spie", "vs"):
        try:
            __import__(_m)
        except Exception as _e:
            print("import anticipato fallito:", _m, _e)
		
import html as _html
import os
import traceback
from datetime import datetime
from collections import Counter

import gradio as gr
import numpy as np
import pandas as pd
import plotly.graph_objects as go
# =========================================================================
# IMPORT PREDITTORE COMBINATORIO
# =========================================================================
try:
    from predittore import Config, analisi_oggi, run_completo
    HAS_PREDITTOR = True
except Exception:
    HAS_PREDITTOR = False

from engine import (
    run_analisi, genera_report, trend_sym, RUOTE, get_liv,
    debug_calibrazione, convergenze_multi_ruota, piramide_ritardi,
    progressione_fibonacci, backtest, statistiche_backtest,
    laboratorio_regole, consiglio_statistico, analisi_cicli,
    correlazioni_inter_ruota, pesi_valutazione_statistica,
    caos_collasso_quantico, analisi_finale_costruttiva, ritardo,
    esporta_html_completo, verifica_coerenza_livelli
)

try:
    from engine import scansione_globale, genera_verdetto_3_opzioni, formatta_verdetto_testo
    HAS_SINTESI = True
except Exception:
    HAS_SINTESI = False

try:
    import spaces
except Exception:
    spaces = None

# =========================================================================
# IMPORT PREDITTORE RAMCO (Ciclometria Geometrica Pura)
# =========================================================================
try:
    from PredittoreRAMCO import (
        analisi_geometrica_ramco,
        analisi_spie_da_estrazione,
        SpieRamco,
        TrasformazioniRamco
    )
    HAS_RAMCO = True
except Exception as e:
    print(f"⚠️ PredittoreRAMCO.py non disponibile: {e}")
    HAS_RAMCO = False

# =========================================================================
# COSTANTI DI STILE
# =========================================================================
RED = "background:#b00020;color:#fff;font-weight:700;"
YEL = "background:#ffd54f;color:#000;font-weight:700;"
GRN = "background:#1b5e20;color:#fff;font-weight:700;"
HIT_STYLE = "color:#b00020;background:#ffd54f;font-weight:900;padding:2px 4px;border-radius:3px;"

_numeri_usciti_global = {}
_sugg_global = []
_numero_verifica_ambi = None
SEARCH_STYLE = "background:#ffee00;color:#d00000;font-weight:900;padding:2px 4px;border-radius:3px;box-shadow:0 0 8px #ffee00;"
_numeri_ricerca_global = set()

def parse_numeri_ricerca(testo):
    global _numeri_ricerca_global
    if not testo or not str(testo).strip():
        _numeri_ricerca_global = set()
        return set()
    import re as _re2
    vals = [int(x) for x in _re2.findall(r"\d+", str(testo))]
    out = set(v for v in vals if 1 <= v <= 90)
    _numeri_ricerca_global = out
    return out

def aggiorna_data_id(id_e):
    """Restituisce la data corrispondente all'ID estrazione."""
    try:
        _, dates, ids = get_liv(0)
        if not id_e or str(id_e).strip() == "":
            id_max = max(ids)
            return f"📅 Ultima estrazione: {dates.get(id_max, 'N/D')} (ID {id_max})"
        id_val = int(id_e)
        if id_val in ids:
            return f" Data: {dates.get(id_val, 'N/D')} (ID {id_val})"
        else:
            ids_sorted = sorted(ids)
            lo, hi = 0, len(ids_sorted) - 1
            while lo < hi:
                mid = (lo + hi + 1) // 2
                if ids_sorted[mid] <= id_val:
                    lo = mid
                else:
                    hi = mid - 1
            id_closest = ids_sorted[lo]
            return f"️ ID {id_val} non trovato. Più vicino: ID {id_closest} ({dates.get(id_closest, 'N/D')})"
    except Exception as e:
        return f" Errore: {e}"

# =========================================================================
# HELPER GLOBALI E TABELLE HTML
# =========================================================================
def parse_numeri_usciti(ver_draws):
    global _numeri_usciti_global
    if not ver_draws or not str(ver_draws).strip():
        _numeri_usciti_global = {}
        return {}
    draws = {}
    for line in str(ver_draws).splitlines():
        parts = line.replace(";", " ").replace(",", " ").split()
        if len(parts) < 6:
            continue
        rw = parts[0].upper()
        try:
            nums = [int(x) for x in parts[1:6]]
        except Exception:
            continue
        if rw in RUOTE and all(1 <= n <= 90 for n in nums):
            draws[rw] = set(nums)
    _numeri_usciti_global = draws
    return draws


def is_numero_uscito(num, ruota):
    global _numeri_usciti_global
    if ruota in _numeri_usciti_global:
        return num in _numeri_usciti_global[ruota]
    return False


def html_table(df, style_fn=None, ruota_col="Ruota"):
    cols = list(df.columns)
    n = len(cols)
    fs = "10px" if n > 24 else "11px" if n > 12 else "13px"
    pad = "2px 2px" if n > 24 else "3px 4px"
    h = ["<div style='max-height:80vh;overflow-y:auto;border:1px solid #333;'>"]
    h.append(f"<table style='width:100%;border-collapse:collapse;font-size:{fs};table-layout:fixed;'>")
    h.append("<thead><tr>" + "".join(
        f"<th style='border:1px solid #555;padding:{pad};background:#222;"
        f"position:sticky;top:0;z-index:10;font-weight:bold;color:#fff;"
        f"overflow:hidden;word-wrap:break-word;'>"
        f"{_html.escape(str(c))}</th>"
        for c in cols) + "</tr></thead><tbody>")
    for _, r in df.iterrows():
        cells = []
        ruota_corrente = r.get(ruota_col, "") if ruota_col in cols else ""
        for c in cols:
            v = r[c]
            st = style_fn(c, v, r, ruota_corrente) if style_fn else ""
            cells.append(
                f"<td style='border:1px solid #333;padding:{pad};"
                f"overflow:hidden;word-wrap:break-word;{st or ''}'>"
                f"{_html.escape(str(v))}</td>")
        h.append("<tr>" + "".join(cells) + "</tr>")
    h.append("</tbody></table></div>")
    return "".join(h)


# =========================================================================
# FUNZIONI DI STILE
# =========================================================================
def stile_ml(c, v, r, ruota=""):
    if c in ("L0", "L1", "L2", "L3", "L4", "L5"):
        try:
            if int(v) in _numeri_ricerca_global:
                return SEARCH_STYLE
        except Exception:
            pass
    try:
        x = float(v)
        if c.startswith("FT%") and x > 100:
            return RED
        if c == "Scomp.Fase":
            if x >= 15:
                return RED
            if x >= 10:
                return YEL
    except Exception:
        pass
    return ""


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
            if 88 <= pc <= 90 and fz >= 200:
                is_top = True
                break
        if is_top:
            return ("background-color: #064e3b !important; color: #34d399 !important; "
                    "font-weight: 900; border-top: 2px solid #34d399; "
                    "border-bottom: 2px solid #34d399;")
        if c.startswith("FT% L"):
            try:
                ft_val = float(v)
                if -33 <= ft_val <= 0:
                    return ("border: 3px solid #00ff00 !important; "
                            "background-color: #052e16 !important; "
                            "color: #00ff00 !important; font-weight: 900; "
                            "box-shadow: 0 0 8px #00ff00;")
            except Exception:
                pass
        if c in l_cols:
            idx = l_cols.index(c)
            try:
                ft_val = float(r[ft_cols[idx]])
                if -33 <= ft_val <= 0:
                    return ("border: 3px solid #00ff00 !important; "
                            "background-color: #052e16 !important; "
                            "color: #00ff00 !important; font-weight: 900; "
                            "box-shadow: 0 0 8px #00ff00;")
            except Exception:
                pass
        if c in forza_cols:
            idx = forza_cols.index(c)
            try:
                ft_val = float(r[ft_cols[idx]])
                if -33 <= ft_val <= 0:
                    return ("border: 3px solid #00ff00 !important; "
                            "background-color: #052e16 !important; "
                            "color: #00ff00 !important; font-weight: 900; "
                            "box-shadow: 0 0 8px #00ff00;")
            except Exception:
                pass
        if c in poscl_cols:
            idx = poscl_cols.index(c)
            try:
                ft_val = float(r[ft_cols[idx]])
                if -33 <= ft_val <= 0:
                    return ("border: 3px solid #00ff00 !important; "
                            "background-color: #052e16 !important; "
                            "color: #00ff00 !important; font-weight: 900; "
                            "box-shadow: 0 0 8px #00ff00;")
            except Exception:
                pass
    except Exception:
        pass
    return stile_ml(c, v, r, ruota)


def stile_sugg(c, v, r, ruota=""):
    if c == "Confidenza":
        if v == "ALTA":
            return RED
        if v == "MEDIA":
            return YEL
    if c == "FT%":
        try:
            if float(v) >= 200:
                return RED
        except Exception:
            pass
    if c == "Num Gioco":
        try:
            num = int(v)
            rw = r.get("Ruota", "")
            if is_numero_uscito(num, rw):
                return HIT_STYLE
        except Exception:
            pass
    if c == "Abbinamento":
        try:
            parts = str(v).split("-")
            if len(parts) == 2:
                n1, n2 = int(parts[0]), int(parts[1])
                rw = r.get("Ruota", "")
                if is_numero_uscito(n1, rw) and is_numero_uscito(n2, rw):
                    return HIT_STYLE
        except Exception:
            pass
    return ""


def stile_sugg_ambi_ripetuti(c, v, r, ruota=""):
    global _sugg_global, _numero_verifica_ambi
    if c == "Confidenza":
        if v == "ALTA":
            return RED
        if v == "MEDIA":
            return YEL
    if c == "FT%":
        try:
            if float(v) >= 200:
                return RED
        except Exception:
            pass
    if c == "Num Gioco":
        try:
            num = int(v)
            rw = r.get("Ruota", "")
            if is_numero_uscito(num, rw):
                return HIT_STYLE
        except Exception:
            pass
    if c == "Abbinamento":
        try:
            parts = str(v).split("-")
            if len(parts) == 2:
                n1, n2 = int(parts[0]), int(parts[1])
                rw = r.get("Ruota", "")
                if _numero_verifica_ambi is not None:
                    if n1 == _numero_verifica_ambi or n2 == _numero_verifica_ambi:
                        return ("background:#059669;color:#fff;font-weight:900;"
                                "border:3px solid #059669;box-shadow:0 0 10px #059669;")
                if is_numero_uscito(n1, rw) and is_numero_uscito(n2, rw):
                    return HIT_STYLE
                if _sugg_global:
                    count = 0
                    for s in _sugg_global:
                        if hasattr(s, 'num_gioco') and hasattr(s, 'diametrale'):
                            if {s.num_gioco, s.diametrale} == {n1, n2}:
                                count += 1
                    if count >= 4:
                        return ("background:#dc2626;color:#fff;font-weight:900;"
                                "border:2px solid #dc2626;")
                    elif count >= 3:
                        return ("background:#ea580c;color:#fff;font-weight:900;"
                                "border:2px solid #ea580c;")
                    elif count >= 2:
                        return ("background:#f97316;color:#fff;font-weight:700;"
                                "border:1px solid #f97316;")
        except Exception:
            pass
    return ""


def stile_cicli(c, v, r, ruota=""):
    if c == "Score":
        try:
            if int(v) >= 4:
                return RED
        except Exception:
            pass
    if c == "Urg" and str(v).startswith("3/"):
        return RED
    if c == "FuoriRit" and v == "SI":
        return RED
    if c == "Rit":
        try:
            if int(v) == int(r["RitMax"]) and int(v) > 0:
                return RED
        except Exception:
            pass
    if c == "DMax":
        try:
            if int(v) >= 6:
                return RED
        except Exception:
            pass
    if c == "Num":
        try:
            num = int(v)
            if is_numero_uscito(num, ruota):
                return HIT_STYLE
        except Exception:
            pass
    return ""


def stile_cons(c, v, r, ruota=""):
    if c == "segnali":
        try:
            if int(v) >= 3:
                return GRN
        except Exception:
            pass
    if c == "score":
        try:
            if float(v) >= 60:
                return GRN
        except Exception:
            pass
    if c == "num":
        try:
            num = int(v)
            if is_numero_uscito(num, ruota):
                return HIT_STYLE
        except Exception:
            pass
    return ""


def stile_conv(c, v, r, ruota=""):
    if c == "Segnale":
        if "FORTE" in str(v):
            return GRN
        if "MEDIO" in str(v):
            return YEL
    if c == "Num L5":
        try:
            num = int(v)
            ruote_str = r.get("Ruote", "")
            for rw in ruote_str.split(","):
                rw = rw.strip()
                if is_numero_uscito(num, rw):
                    return HIT_STYLE
        except Exception:
            pass
    return ""


def stile_pir(c, v, r, ruota=""):
    if c == "Ritardo":
        try:
            x = int(v)
            if x >= 100:
                return RED
            if x >= 50:
                return YEL
        except Exception:
            pass
    if c == "Ambo":
        try:
            parts = str(v).split("-")
            if len(parts) == 2:
                n1, n2 = int(parts[0]), int(parts[1])
                rw = r.get("Ruota", "")
                if is_numero_uscito(n1, rw) and is_numero_uscito(n2, rw):
                    return HIT_STYLE
        except Exception:
            pass
    return ""


def stile_bt(c, v, r, ruota=""):
    if c == "esito":
        return GRN if v == "USCITO" else RED
    return ""


def stile_lab(c, v, r, ruota=""):
    if c == "Edge":
        return GRN if v == "✅" else RED
    return ""


def stile_corr(c, v, r, ruota=""):
    if c == "corr":
        try:
            x = float(v)
            if x >= 0.3:
                return GRN
            if x <= -0.3:
                return RED
        except Exception:
            pass
    return ""


def stile_cx(c, v, r, ruota=""):
    if c == "score":
        try:
            if float(v) >= 60:
                return GRN
        except Exception:
            pass
    if c == "terna":
        try:
            parts = str(v).split("-")
            nums = [int(p) for p in parts]
            rw = r.get("ruota", "")
            hit_count = sum(1 for n in nums if is_numero_uscito(n, rw))
            if hit_count >= 2:
                return HIT_STYLE
        except Exception:
            pass
    return ""


def stile_vs(c, v, r, ruota=""):
    if c == "Grado":
        if str(v).startswith("1"):
            return GRN
        if str(v).startswith("2"):
            return YEL
        if str(v).startswith(("3", "4")):
            return RED
    if c == "Terna":
        try:
            parts = str(v).split("-")
            nums = [int(p) for p in parts]
            rw = r.get("Ruota", "")
            hit_count = sum(1 for n in nums if is_numero_uscito(n, rw))
            if hit_count >= 2:
                return HIT_STYLE
        except Exception:
            pass
    return ""


def _sec(titolo, corpo):
    return f"<section><h2>{titolo}</h2>{corpo}</section>"


# =========================================================================
# RADAR RADIALE ENERGETICO (Specifiche Esatte)
# =========================================================================
def genera_radar_radiale_verdetto(verdetto, id_e):
    numeri = []
    ritardi = []
    is_imm = []
    if verdetto.get("ambata"):
        n = verdetto["ambata"]["num"]
        rw = verdetto["ambata"]["ruota"]
        rit = ritardo(n, rw, 0, id_e)
        numeri.append(n)
        ritardi.append(rit)
        is_imm.append(rit <= 25)
    if verdetto.get("ambo"):
        for n in verdetto["ambo"]["numeri"]:
            if n not in numeri:
                rw = verdetto["ambo"]["ruota"]
                rit = ritardo(n, rw, 0, id_e)
                numeri.append(n)
                ritardi.append(rit)
                is_imm.append(rit <= 25)
    if verdetto.get("terno"):
        for n in verdetto["terno"]["numeri"]:
            if n not in numeri:
                rw = verdetto["terno"].get("ruota", RUOTE[0])
                rit = ritardo(n, rw, 0, id_e)
                numeri.append(n)
                ritardi.append(rit)
                is_imm.append(rit <= 25)
    if not numeri:
        fig = go.Figure()
        fig.update_layout(
            title="Nessun dato sufficiente per il Radar",
            paper_bgcolor="#0b1220",
            font=dict(color="white"))
        return fig
    fig = go.Figure()
    fig.add_trace(go.Scatterpolar(
        r=ritardi,
        theta=[str(n) for n in numeri],
        mode='lines',
        line=dict(color='red', width=2.5),
        name="Filo d'Arianna (Percorso Energetico)",
        hoverinfo='skip'))
    colors = ['white' if (imm and r <= 25) else '#3b82f6'
              for imm, r in zip(is_imm, ritardi)]
    sizes = [14 if (imm and r <= 25) else 10
             for imm, r in zip(is_imm, ritardi)]
    fig.add_trace(go.Scatterpolar(
        r=ritardi,
        theta=[str(n) for n in numeri],
        mode='markers',
        marker=dict(
            color=colors,
            size=sizes,
            line=dict(color='green', width=2.5)),
        name='Numeri Analizzati'))
    fig.update_layout(
        title="🎯 Radar Pendenze Energetico",
        polar=dict(
            radialaxis=dict(
                visible=True,
                tickvals=[25, 45, 65, 85],
                range=[0, 90],
                tickfont=dict(size=12, color="white")),
            angularaxis=dict(
                tickfont=dict(size=12, color="white"))),
        paper_bgcolor="#0b1220",
        plot_bgcolor="#0b1220",
        font=dict(color="white"),
        margin=dict(l=40, r=40, t=50, b=40))
    return fig


# =========================================================================
# HANDLER PRINCIPALI
# =========================================================================
def aggiorna(ruote_sel, id_in):
    try:
        global _sugg_global
        id_e, dati_ml, sugg = run_analisi(ruote_sel, id_in or None)
        _sugg_global = sugg
        righe = []
        for d in dati_ml:
            righe.append(
                [d.ruota, d.pos, d.num[0]] +
                [d.num[l + 1] for l in range(5)] +
                [d.rit[l] for l in range(5)] +
                [f"{d.ft[l]:.1f}" for l in range(5)] +
                [trend_sym(d.trend[l]) for l in range(5)] +
                [f"{d.forza[l]:.0f}" for l in range(5)] +
                [d.pos_class[l] for l in range(5)] +
                [d.scompenso, f"L{d.liv_piu_rit}"])
        cols_ml = (["Ruota", "Pos", "L0"] +
                   [f"L{l + 1}" for l in range(5)] +
                   [f"Rit L{l + 1}" for l in range(5)] +
                   [f"FT% L{l + 1}" for l in range(5)] +
                   [f"Tr L{l + 1}" for l in range(5)] +
                   [f"Forza L{l + 1}" for l in range(5)] +
                   [f"PosCl L{l + 1}" for l in range(5)] +
                   ["Scomp.Fase", "Liv.Più Rit."])
        html_ml = html_table(pd.DataFrame(righe, columns=cols_ml), stile_ml)
        righe_s = []
        for s in sugg:
            righe_s.append([
                s.priorita, s.ruota, f"{s.num_l0:02d}", f"{s.num_gioco:02d}",
                s.livello, f"{s.ft:.1f}", s.ritardo, s.scompenso,
                f"{s.forza:.0f}", s.confidenza, s.colpi,
                f"{s.num_gioco:02d}-{s.diametrale:02d}"])
        cols_s = ["Priorità", "Ruota", "Num L0", "Num Gioco", "Livello",
                  "FT%", "Ritardo", "Scompenso", "Forza", "Confidenza",
                  "Colpi", "Abbinamento"]
        html_s = html_table(pd.DataFrame(righe_s, columns=cols_s), stile_sugg)
        conv_data = convergenze_multi_ruota(id_e)
        df_conv = pd.DataFrame([{
            "Num L5": c["num"], "Ruote": c["ruote_str"],
            "Rit.Medio": c["rit_medio"], "Forza Media": c["forza_media"],
            "N.Ruote": c["n_ruote"], "Segnale": c["segnale"]
        } for c in conv_data])
        _, dates, _ = get_liv(0)
        ruote_lst = [r.strip().upper() for r in (ruote_sel or "").split(",")
                     if r.strip().upper() in RUOTE]
        if not ruote_lst:
            rw_display = "TUTTE"
            nums0 = get_liv(0)[0]
            l0_str = ".".join(
                f"{nums0.get((id_e, 'NA', p), 0):02d}" for p in range(1, 6))
        else:
            rw_display = ",".join(ruote_lst)
            nums0 = get_liv(0)[0]
            rw = ruote_lst[0]
            l0_str = ".".join(
                f"{nums0.get((id_e, rw, p), 0):02d}" for p in range(1, 6))
        data_estrazione = dates.get(id_e, "N/D")
        alta = sum(1 for s in sugg if s.confidenza == "ALTA")
        kpi = (f"Estrazione {id_e} ({data_estrazione}) · Ruote: {rw_display} · "
               f"L0: {l0_str} · Numeri: {len(dati_ml)} · Suggerimenti: {len(sugg)}")
        stato = f"✅ Analisi OK · ALTA: {alta} · MEDIA: {len(sugg) - alta}"
        prog_str = "Progressione: " + " · ".join(
            f"{i + 1}=€{p}" for i, p in enumerate(progressione_fibonacci(10)))
        return (kpi, html_ml, html_s, df_conv, prog_str, stato,
                genera_report(sugg))
    except Exception as e:
        msg = f"❌ ERRORE: {e}\n{traceback.format_exc()[-1500:]}"
        return msg, "", "", pd.DataFrame(), "", "", ""


def evidenzia_top_ml(ruote_sel, id_in):
    try:
        global _sugg_global
        id_e, dati_ml, sugg = run_analisi(ruote_sel, id_in or None)
        _sugg_global = sugg
        righe = []
        for d in dati_ml:
            righe.append(
                [d.ruota, d.pos, d.num[0]] +
                [d.num[l + 1] for l in range(5)] +
                [d.rit[l] for l in range(5)] +
                [f"{d.ft[l]:.1f}" for l in range(5)] +
                [trend_sym(d.trend[l]) for l in range(5)] +
                [f"{d.forza[l]:.0f}" for l in range(5)] +
                [d.pos_class[l] for l in range(5)] +
                [d.scompenso, f"L{d.liv_piu_rit}"])
        cols_ml = (["Ruota", "Pos", "L0"] +
                   [f"L{l + 1}" for l in range(5)] +
                   [f"Rit L{l + 1}" for l in range(5)] +
                   [f"FT% L{l + 1}" for l in range(5)] +
                   [f"Tr L{l + 1}" for l in range(5)] +
                   [f"Forza L{l + 1}" for l in range(5)] +
                   [f"PosCl L{l + 1}" for l in range(5)] +
                   ["Scomp.Fase", "Liv.Più Rit."])
        return html_table(pd.DataFrame(righe, columns=cols_ml), stile_ml_top)
    except Exception as e:
        return f"❌ Errore: {e}"
		
def cerca_nei_livelli(ruote_sel, id_in, numeri_txt):
    try:
        parse_numeri_ricerca(numeri_txt)
        id_e, dati_ml, sugg = run_analisi(ruote_sel, id_in or None)
        righe = []
        for d in dati_ml:
            righe.append(
                [d.ruota, d.pos, d.num[0]] +
                [d.num[l + 1] for l in range(5)] +
                [d.rit[l] for l in range(5)] +
                [f"{d.ft[l]:.1f}" for l in range(5)] +
                [trend_sym(d.trend[l]) for l in range(5)] +
                [f"{d.forza[l]:.0f}" for l in range(5)] +
                [d.pos_class[l] for l in range(5)] +
                [d.scompenso, f"L{d.liv_piu_rit}"])
        cols_ml = (["Ruota", "Pos", "L0"] +
                   [f"L{l + 1}" for l in range(5)] +
                   [f"Rit L{l + 1}" for l in range(5)] +
                   [f"FT% L{l + 1}" for l in range(5)] +
                   [f"Tr L{l + 1}" for l in range(5)] +
                   [f"Forza L{l + 1}" for l in range(5)] +
                   [f"PosCl L{l + 1}" for l in range(5)] +
                   ["Scomp.Fase", "Liv.Più Rit."])
        return html_table(pd.DataFrame(righe, columns=cols_ml), stile_ml)
    except Exception as e:
        return f"❌ Errore: {e}"
		
def backtest_sentinelle(num, rw, id_e, finestra=60):
    from engine import vertibile, diametrale, get_liv, RUOTA_DIAM, RUOTA_GEM
    nums0, dates, ids0 = get_liv(0)
    ids_sorted = sorted(ids0)
    fam = [num, vertibile(num), diametrale(num)]
    eventi = 0
    hit = 0
    dettagli = []
    start = max(0, len(ids_sorted) - finestra)
    for idx in range(start, len(ids_sorted)):
        idc = ids_sorted[idx]
        if idc > id_e:
            break
        ruota_evento = None
        for rwc in RUOTE:
            estr = [nums0.get((idc, rwc, p), 0) for p in range(1, 6)]
            if num in estr:
                ruota_evento = rwc
                break
        if not ruota_evento:
            continue
        eventi += 1
        trovati = {}
        for off in (1, 2):
            j = idx + off
            if j >= len(ids_sorted):
                break
            idn = ids_sorted[j]
            for rwc in RUOTE:
                estrn = set(nums0.get((idn, rwc, p), 0) for p in range(1, 6))
                for f in fam:
                    if f in estrn:
                        trovati.setdefault(f, []).append(rwc)
        chiuso = None
        for X in RUOTE:
            trittico = {X, RUOTA_DIAM.get(X, X), RUOTA_GEM.get(X, X)}
            membri = set()
            for f, ruote_f in trovati.items():
                if any(r in trittico for r in ruote_f):
                    membri.add(f)
            if len(membri) >= 2:
                chiuso = (X, sorted(membri))
                break
        if chiuso:
            hit += 1
            dettagli.append(f"✅ {idc} ({ruota_evento}): DIAMANTE su {chiuso[0]} "
                            f"con {chiuso[1]} entro 2 colpi")
        else:
            dettagli.append(f"❌ {idc} ({ruota_evento}): solo "
                            f"{sorted(trovati.keys()) if trovati else '[]'}")
    return eventi, hit, dettagli

def avvia_sentinelle(se_ruota, se_numero, se_id, se_fin):
    try:
        from engine import (vertibile, diametrale, complementare, ritardo,
                            RUOTA_DIAM, RUOTA_GEM, get_liv, run_analisi,
                            pattern_ramco, CICLO_TEORICO, decina as fn_dec,
                            ritardi_gruppi)
        _, _, ids0 = get_liv(0)
        id_e = min(int(se_id), max(ids0)) if se_id else max(ids0)
        rw = (se_ruota or "CA").strip().upper()
        num = int(se_numero)
        famiglia = [("N originale", num), ("Vertibile", vertibile(num)),
                    ("Diametrale", diametrale(num)),
                    ("Complementare", complementare(num))]
        _, dati_ml, _ = run_analisi("", id_e)
        accensioni = {}
        dove = {}
        for nome, v in famiglia:
            accensioni[v] = 0
            dove[v] = []
        for d in dati_ml:
            for lvl, nval in enumerate(d.num):
                for nome, v in famiglia:
                    if nval == v:
                        accensioni[v] += 1
                        dove[v].append(f"{d.ruota}L{lvl}")
        dec_map = {}
        for v in (num, vertibile(num), diametrale(num)):
            dec_map.setdefault(fn_dec(v), []).append(v)
        dec_condivisa = None
        for dv, members in dec_map.items():
            if len(members) >= 2:
                dec_condivisa = (dv, sorted(members))
        dec_attiva = dec_condivisa[0] if dec_condivisa else fn_dec(num)
        decina_nums = [n for n in range(1, 91) if fn_dec(n) == dec_attiva]
        acc_dec = 0
        for d in dati_ml:
            for nval in d.num:
                if nval in decina_nums:
                    acc_dec += 1
        rit_dec = ritardi_gruppi(rw, id_e)[2].get(dec_attiva, 0)
        decina_calda = (rit_dec >= 15 or acc_dec >= 5)
        righe = []
        for nome, v in famiglia:
            for rwc in [rw, RUOTA_GEM.get(rw, rw), RUOTA_DIAM.get(rw, rw)]:
                rit = ritardo(v, rwc, 0, id_e)
                ft = round((rit - CICLO_TEORICO) / CICLO_TEORICO * 100, 1)
                score = (accensioni[v] * 8 +
                         (40 if ft >= 100 else 20 if ft >= 50 else 0) +
                         (25 if rit <= 9 else 12 if rit <= 18 else 0))
                in_dec = v in decina_nums
                if in_dec and decina_calda:
                    score += 15
                righe.append({"Sentinella": nome, "Num": f"{v:02d}",
                              "Ruota": rwc, "Rit": rit, "FT%": ft,
                              "Accensioni ML": accensioni[v],
                              "Decina": "SÌ" if in_dec else "-",
                              "Score": score})
        righe.sort(key=lambda x: -x["Score"])
        pr = pattern_ramco(rw, id_e, 36)
        rep_v = [p for p in pr["ripetizioni_L0_L1"] if p["numero"] == num]
        rep_d = [p for p in pr["ripetizioni_L0_L2"] if p["numero"] == num]
        ev, hit, dettagli = backtest_sentinelle(num, rw, id_e, int(se_fin or 60))
        pct = round(hit / ev * 100, 1) if ev else 0.0
        top = righe[:4]
        html_out = (
            "<div style='background:#1e293b;padding:15px;border-radius:10px;"
            "border:2px solid #8b5cf6;'>"
            f"<h3 style='color:#a78bfa;margin:0 0 10px 0;'>🛰️ SENTINELLE di "
            f"{num:02d} su {rw} · Estrazione {id_e}</h3>"
            "<div style='display:flex;flex-wrap:wrap;gap:8px;"
            "margin-bottom:10px;'>")
        for nome, v in famiglia:
            html_out += (
                "<div style='background:#0f172a;padding:8px 12px;"
                "border-radius:6px;border-left:4px solid #fbbf24;'>"
                f"<span style='color:#94a3b8;'>{nome}: </span>"
                f"<b style='color:#fff;font-size:1.2em;'>{v:02d}</b> "
                f"<span style='color:#fbbf24;'>⚡{accensioni[v]}</span>"
                f"<br><span style='color:#64748b;font-size:0.8em;'>"
                f"{', '.join(dove[v][:6]) or '-'}</span></div>")
        html_out += "</div>"
        if dec_condivisa:
            dv, members = dec_condivisa
            html_out += (
                "<div style='background:#0f172a;padding:10px;"
                "border-radius:6px;margin-bottom:8px;"
                "border-left:4px solid #22d3ee;'>"
                f"<b style='color:#22d3ee;'>📦 DECINA CONDIVISA "
                f"{decina_nums[0]:02d}-{decina_nums[-1]:02d}:</b> "
                f"<span style='color:#fff;font-weight:bold;'>"
                f"{members[0]:02d}-{members[1]:02d}</span> "
                f"<span style='color:#94a3b8;'>· rit. gruppo {rit_dec} · "
                f"⚡{acc_dec} accensioni → AMBO DI SUPPORTO "
                f"{members[0]:02d}-{members[1]:02d} su {rw}</span></div>")
        else:
            html_out += (
                "<div style='background:#0f172a;padding:10px;"
                "border-radius:6px;margin-bottom:8px;"
                "border-left:4px solid #22d3ee;'>"
                f"<b style='color:#22d3ee;'>📦 DECINA "
                f"{decina_nums[0]:02d}-{decina_nums[-1]:02d}:</b> "
                f"<span style='color:#94a3b8;'>rit. gruppo {rit_dec} · "
                f"⚡{acc_dec} accensioni ML "
                f"{'(CALDA)' if decina_calda else ''}</span></div>")
        html_out += (
            "<div style='background:#0f172a;padding:10px;border-radius:6px;"
            "margin-bottom:8px;'>"
            f"<b style='color:#34d399;'>🔁 Storico L0→L1 (vertibile entro "
            f"3 colpi su {rw}): {len(rep_v)}</b> · "
            f"<b style='color:#60a5fa;'>L0→L2 (diametrale): "
            f"{len(rep_d)}</b></div>")
        colore = ("#10b981" if pct >= 50
                  else "#f59e0b" if pct >= 30 else "#ef4444")
        html_out += (
            "<div style='background:#0f172a;padding:10px;border-radius:6px;"
            "margin-bottom:8px;'>"
            f"<b style='color:{colore};'>📈 BACKTEST: {hit}/{ev} eventi "
            f"({pct}%) con ≥2 membri della famiglia entro 2 colpi sulle "
            f"ruote correlate</b></div>")
        html_out += (
            "<div style='background:#0f172a;padding:10px;border-radius:6px;'>"
            "<b style='color:#e2e8f0;'>🎯 GIOCHI CONSIGLIATI:</b><br>")
        for r in top:
            html_out += (
                f"<span style='color:#fbbf24;font-weight:bold;'>"
                f"{r['Num']} su {r['Ruota']}</span> "
                f"<span style='color:#94a3b8;'>(Score {r['Score']} · "
                f"Rit {r['Rit']} · FT {r['FT%']}%)</span><br>")
        if dec_condivisa:
            html_out += (
                f"<span style='color:#22d3ee;font-weight:bold;'>"
                f"📦 AMBO DECINA: {dec_condivisa[1][0]:02d}-"
                f"{dec_condivisa[1][1]:02d} su {rw}</span> "
                f"<span style='color:#94a3b8;'>(supporto decina "
                f"{decina_nums[0]:02d}-{decina_nums[-1]:02d})</span>")
        html_out += "</div></div>"
        bt_txt = "\n".join(dettagli) if dettagli else "Nessun evento in finestra."
        stato = (f"✅ Sentinelle {num:02d} su {rw} · Backtest {pct}% · "
                 f"Top: {top[0]['Num']} su {top[0]['Ruota']}"
                 + (f" · 📦 Decina {decina_nums[0]:02d}-{decina_nums[-1]:02d}"
                    if dec_condivisa else ""))
        return stato, html_out, pd.DataFrame(righe), bt_txt
    except Exception as e:
        return f"❌ Errore: {e}", "", pd.DataFrame(), ""

def evidenzia_ambi_ripetuti(ruote_sel, id_in, num_verifica=None):
    try:
        global _sugg_global, _numero_verifica_ambi
        if num_verifica is not None and str(num_verifica).strip():
            try:
                _numero_verifica_ambi = int(num_verifica)
            except Exception:
                _numero_verifica_ambi = None
        else:
            _numero_verifica_ambi = None
        id_e, dati_ml, sugg = run_analisi(ruote_sel, id_in or None)
        _sugg_global = sugg
        ambi_counter = Counter()
        for s in sugg:
            if hasattr(s, 'num_gioco') and hasattr(s, 'diametrale'):
                ambo = tuple(sorted([s.num_gioco, s.diametrale]))
                ambi_counter[ambo] += 1
        top_ambi = {ambo: count for ambo, count in ambi_counter.items()
                    if count >= 2}
        ambi_con_numero = []
        if _numero_verifica_ambi is not None:
            for ambo in top_ambi:
                if _numero_verifica_ambi in ambo:
                    ambi_con_numero.append(ambo)
        msg = ("<div style='background:#1e293b;padding:15px;border-radius:8px;"
               "margin-bottom:15px;border:2px solid #f97316;'>")
        msg += ("<h3 style='color:#f97316;margin:0 0 12px 0;'>"
                "🔥 TOP AMBI RIPETUTI (Convergenze Statistiche)</h3>")
        if _numero_verifica_ambi is not None:
            if ambi_con_numero:
                msg += (f"<div style='background:#059669;color:#fff;padding:10px;"
                        f"border-radius:6px;margin-bottom:10px;font-weight:bold;'>"
                        f"✅ Numero <b>{_numero_verifica_ambi:02d}</b> trovato in "
                        f"{len(ambi_con_numero)} ambi ripetuti!</div>")
            else:
                msg += (f"<div style='background:#dc2626;color:#fff;padding:10px;"
                        f"border-radius:6px;margin-bottom:10px;'>"
                        f"⚠️ Numero <b>{_numero_verifica_ambi:02d}</b> NON presente "
                        f"negli ambi ripetuti</div>")
        msg += ("<div style='color:#94a3b8;margin-bottom:10px;font-size:0.9em;'>"
                "Ambi suggeriti da più metodi contemporaneamente:</div>")
        msg += "<div style='display:flex;flex-wrap:wrap;gap:10px;'>"
        for ambo, count in sorted(top_ambi.items(), key=lambda x: -x[1]):
            if count >= 4:
                colore = "#dc2626"
                label = "MAX"
            elif count >= 3:
                colore = "#ea580c"
                label = "FORTE"
            else:
                colore = "#f97316"
                label = "MEDIO"
            if (_numero_verifica_ambi is not None and
                    _numero_verifica_ambi in ambo):
                colore = "#059669"
                label += " ✓"
            msg += (f"<div style='background:{colore};color:#fff;padding:8px 12px;"
                    f"border-radius:6px;font-weight:bold;font-size:1.05em;'>"
                    f"{ambo[0]:02d}-{ambo[1]:02d} ×{count} "
                    f"<span style='font-size:0.85em;opacity:0.9;'>({label})</span></div>")
        msg += "</div>"
        msg += ("<div style='color:#94a3b8;margin-top:12px;font-size:0.85em;"
                "border-top:1px solid #334155;padding-top:8px;'>"
                "💡 <b>Legenda colori:</b> 🟢 VERDE (numero verificato) | "
                "🔴 ROSSO (4+) | 🟠 ARANCIONE SCURO (3) | 🟠 ARANCIONE (2)"
                "</div></div>")
        if not top_ambi:
            msg = ("<div style='color:#94a3b8;padding:15px;background:#1e293b;"
                   "border-radius:8px;border:1px solid #334155;'>"
                   "⚠️ Nessun ambo ripetuto rilevato nei suggerimenti attuali.</div>")
        righe_s = []
        for s in sugg:
            righe_s.append([
                s.priorita, s.ruota, f"{s.num_l0:02d}", f"{s.num_gioco:02d}",
                s.livello, f"{s.ft:.1f}", s.ritardo, s.scompenso,
                f"{s.forza:.0f}", s.confidenza, s.colpi,
                f"{s.num_gioco:02d}-{s.diametrale:02d}"])
        cols_s = ["Priorità", "Ruota", "Num L0", "Num Gioco", "Livello",
                  "FT%", "Ritardo", "Scompenso", "Forza", "Confidenza",
                  "Colpi", "Abbinamento"]
        return msg + html_table(
            pd.DataFrame(righe_s, columns=cols_s), stile_sugg_ambi_ripetuti)
    except Exception as e:
        return f"❌ Errore: {e}\n{traceback.format_exc()[-1200:]}"


def avvia_piramide(pir_ruota, id_in):
    try:
        _, _, ids0 = get_liv(0)
        id_e = min(int(id_in), max(ids0)) if id_in else max(ids0)
        sel = (pir_ruota or "TUTTE").strip().upper()
        if sel in ("", "TUTTE", "TUTTE LE RUOTE"):
            ruote = list(RUOTE)
        elif sel in RUOTE:
            ruote = [sel]
        else:
            ruote = list(RUOTE)
        righe = []
        for rw in ruote:
            pir = piramide_ritardi(rw, id_e, 10)
            for p in pir:
                righe.append({
                    "Ruota": rw,
                    "Ambo": f"{p['num1']:02d}-{p['num2']:02d}",
                    "Ritardo": p["rit"],
                    "Freq": p["freq"],
                    "Ultima sortita": p["ultima"],
                })
        if not righe:
            return "⚠️ Nessun ambi calcolabile.", pd.DataFrame()
        df = pd.DataFrame(righe).sort_values(
            "Ritardo", ascending=False).reset_index(drop=True)
        stato = (f"✅ Piramide su {len(ruote)} ruota/e · {len(df)} ambi · "
                 f"Ritardo max: {df['Ritardo'].max()}")
        return stato, df
    except Exception as e:
        return f"❌ Errore: {e}", pd.DataFrame()


def avvia_backtest(bt_ruota, bt_n, bt_solo):
    try:
        ris = backtest(bt_ruota.strip().upper() or "NA",
                       int(bt_n or 20), bool(bt_solo))
        if not ris:
            return "Nessun piano giocabile.", pd.DataFrame(), ""
        tot, usc, spesa, vinc, roi, righe = statistiche_backtest(ris)
        df = pd.DataFrame(ris)
        stats = (f"📊 Backtest {tot} piani su {bt_ruota or 'NA'} "
                 f"(solo ALTA: {'SÌ' if bt_solo else 'NO'}):\n"
                 f"• Usciti: {usc}/{tot} ({usc / tot * 100:.1f}%)\n"
                 f"• Spesa: €{spesa} · Vincite: €{vinc:.0f} · ROI: {roi:+.1f}%\n"
                 f"• Dettaglio:\n" + "\n".join(righe))
        return f"✅ Backtest completato ({tot} piani)", df, stats
    except Exception as e:
        return f"❌ Errore: {e}", pd.DataFrame(), ""


def avvia_laboratorio(lb_ruota, lb_n):
    try:
        ris = laboratorio_regole(lb_ruota.strip().upper(), int(lb_n or 50))
        return f"✅ Laboratorio completato su {len(ris)} regole", pd.DataFrame(ris)
    except Exception as e:
        return f"❌ Errore: {e}", pd.DataFrame()


def avvia_consiglio(cs_ruota, cs_id):
    try:
        _, _, ids0 = get_liv(0)
        id_e = min(int(cs_id), max(ids0)) if cs_id else max(ids0)
        rw = cs_ruota.strip().upper() or "NA"
        top = consiglio_statistico(rw, id_e)[:10]
        html_cs = html_table(pd.DataFrame(top), stile_cons, ruota_col=None)
        t = top[0]
        testo = (f"🎯 CONSENSO SU {rw} (estrazione {id_e}):\n"
                 f"• Top 3: " +
                 ", ".join(f"{x['num']:02d}" for x in top[:3]) + "\n"
                 f"• Migliore: {t['num']:02d} → score {t['score']}, "
                 f"{t['segnali']} segnali\n"
                 "ℹ️ Advisory: gioco solo simbolico.")
        return f"✅ Consiglio su {rw}", html_cs, testo
    except Exception as e:
        return f"❌ Errore: {e}", "", ""


def avvia_cicli(cy_ruota, cy_ncicli):
    try:
        rw = cy_ruota.strip().upper() or "NA"
        res = analisi_cicli(rw, int(cy_ncicli or 18))
        html_cy = html_table(
            pd.DataFrame(res["numeri"]), stile_cicli, ruota_col=None)
        return (res["header"], html_cy,
                pd.DataFrame(res["top10"]), pd.DataFrame(res["decine"]),
                res["footer"])
    except Exception as e:
        msg = f"❌ Errore cicli: {e}\n{traceback.format_exc()[-1500:]}"
        return msg, "", pd.DataFrame(), pd.DataFrame(), ""


def avvia_correlazioni(id_in):
    try:
        _, _, ids0 = get_liv(0)
        id_e = min(int(id_in), max(ids0)) if id_in else max(ids0)
        res = correlazioni_inter_ruota(id_e)
        fig_heat = go.Figure(data=go.Heatmap(
            z=res["matrice"], x=res["ruote"], y=res["ruote"],
            colorscale="RdBu", zmid=0, zmin=-1, zmax=1,
            text=[[f"{v:+.2f}" for v in row] for row in res["matrice"]],
            texttemplate="%{text}", textfont={"size": 11}))
        fig_heat.update_layout(
            title="Matrice di Correlazione tra Ruote",
            height=520, margin=dict(l=40, r=20, t=50, b=40),
            coloraxis_colorbar=dict(title="ρ Pearson"))
        df_gem = pd.DataFrame(res["gemelle"])
        df_cf = (pd.DataFrame(res["controfase"])
                 if res["controfase"] else pd.DataFrame())
        testo = (f"🔗 ANALISI INTER-RUOTA (estrazione {id_e})\n"
                 f"• Coppie GEMELLE: {len(res['gemelle'])}\n"
                 f"• Coppie CONTROFASE: {len(res['controfase'])}\n"
                 f"• Top gemella: {res['gemelle'][0]['a']}-"
                 f"{res['gemelle'][0]['b']} "
                 f"(ρ={res['gemelle'][0]['corr']:+.3f})")
        return (f"✅ Correlazioni calcolate", fig_heat,
                df_gem, df_cf, testo)
    except Exception as e:
        return (f"❌ Errore: {e}", go.Figure(),
                pd.DataFrame(), pd.DataFrame(), "")


def avvia_pesi(pv_ruota, pv_id):
    try:
        _, _, ids0 = get_liv(0)
        id_e = min(int(pv_id), max(ids0)) if pv_id else max(ids0)
        rw = pv_ruota.strip().upper() or "NA"
        res = pesi_valutazione_statistica(rw, id_e)
        fig_vs = go.Figure()
        fig_vs.add_trace(go.Bar(
            x=["Lineare", "Caos", "Fisica"],
            y=[res["vs_lineare"], res["vs_caos"], res["vs_fisica"]],
            marker_color=["#3B82F6", "#F59E0B", "#DC2626"],
            text=[res["vs_lineare"], res["vs_caos"], res["vs_fisica"]],
            textposition="auto"))
        for lvl, val, col in [(1, 3000, "#059669"), (2, 6000, "#D97706"),
                              (3, 10000, "#DC2626")]:
            fig_vs.add_hline(y=val, line_dash="dash",
                             annotation_text=f"Grado {lvl}°",
                             annotation_position="top right",
                             line=dict(color=col, width=1))
        fig_vs.update_layout(
            title="V.S. nelle 3 Modalità (minore = migliore)",
            yaxis_title="Valutazione Statistica",
            height=400, margin=dict(l=40, r=20, t=50, b=40))
        fig_sc = go.Figure(data=[go.Bar(
            x=["Pesi Singoli", "Pesi Uniti", "Eventi 18"],
            y=[res["scarto_sing"], res["scarto_uni"], res["scarto_ev18"]],
            marker_color=["#0369A1", "#0891B2", "#EA580C"],
            text=[res["scarto_sing"], res["scarto_uni"], res["scarto_ev18"]],
            textposition="auto")])
        fig_sc.update_layout(
            title=f"Scompenso Residuo Totale: {res['scompenso']}",
            height=320, margin=dict(l=40, r=20, t=50, b=40))
        testo = (f"⚖️ PESI E VALUTAZIONE su {rw} (id {id_e})\n"
                 f"• Terna: {'-'.join(f'{n:02d}' for n in res['terna'])}\n"
                 f"• Grado: {res['grado']}° · "
                 f"V.S. migliore: "
                 f"{min(res['vs_lineare'], res['vs_caos'], res['vs_fisica'])}")
        return (f"✅ Pesi calcolati su {rw}", fig_vs, fig_sc,
                f"{res['terna'][0]:02d}-{res['terna'][1]:02d}-"
                f"{res['terna'][2]:02d}",
                res["grado"], res["scompenso"], testo)
    except Exception as e:
        return (f"❌ Errore: {e}", go.Figure(), go.Figure(),
                "", 0, 0, "")


def avvia_caos(cx_ruota, cx_id, cx_camp):
    try:
        _, _, ids0 = get_liv(0)
        id_e = min(int(cx_id), max(ids0)) if cx_id else max(ids0)
        rw = cx_ruota.strip().upper() or "NA"
        res = caos_collasso_quantico(rw, id_e, int(cx_camp or 2000))
        colori = ["#9CA3AF", "#3B82F6", "#8B5CF6", "#EC4899",
                  "#F59E0B", "#10B981", "#06B6D4", "#22C55E"]
        nomi = [lv["nome"] for lv in res["livelli"]]
        valori = [lv["n_terne"] for lv in res["livelli"]]
        fig_imb = go.Figure()
        fig_imb.add_trace(go.Bar(
            x=nomi, y=valori,
            marker_color=[colori[lv["livello"]] for lv in res["livelli"]],
            text=[f"{lv['n_terne']:,}" if lv["n_terne"] > 100
                  else f"{lv['n_terne']}"
                  for lv in res["livelli"]],
            textposition="auto"))
        fig_imb.update_layout(
            title=(f"Imbuto Quantico: da "
                   f"{res['livelli'][0]['n_terne']:,} a 1 terna"),
            yaxis_type="log", yaxis_title="N° Terne (scala log)",
            height=450, margin=dict(l=40, r=20, t=50, b=100),
            xaxis_tickangle=-30)
        df_top = pd.DataFrame(res["top10"])
        df_pct = pd.DataFrame([
            {"Livello": lv["nome"],
             "% sopravvissute": round(lv["pct"], 3)}
            for lv in res["livelli"]])
        terna_str = "-".join(f"{n:02d}" for n in res["terna_finale"])
        testo = (f"⚛️ COLLASSO QUANTICO su {rw} (id {id_e})\n"
                 f"• Entropia: {res['entropia']:.3f} · "
                 f"Campioni: {res['n_campioni']} · "
                 f"Passati: {res['n_passati']}\n"
                 f"• 🎯 TERNA FINALE: {terna_str} "
                 f"(score {res['score_finale']})")
        return (f"✅ Caos quantico su {rw}", fig_imb,
                df_top, df_pct, testo)
    except Exception as e:
        return (f"❌ Errore: {e}", go.Figure(),
                pd.DataFrame(), pd.DataFrame(), "")


def avvia_sintesi_globale(id_in):
    if not HAS_SINTESI:
        return ("⚠️ Funzioni Sintesi non presenti in engine.py.",
                "", pd.DataFrame(), pd.DataFrame(),
                go.Figure(), go.Figure())
    try:
        _, _, ids0 = get_liv(0)
        id_e = min(int(id_in), max(ids0)) if id_in else max(ids0)
        dati = scansione_globale(id_e)
        verdetto = genera_verdetto_3_opzioni(dati)
        testo_verdetto = formatta_verdetto_testo(verdetto, id_e)
        opzioni_rows = []
        for key, label in [("opzione1", "🥇 PRINCIPALE"),
                           ("opzione2", "🥈 ALTERNATIVO"),
                           ("opzione3", "🥉 DIVERSIFICATO")]:
            o = verdetto[key]
            opzioni_rows.append({
                "Opzione": label, "Ruota": o["ruota"],
                "Numeri": "-".join(f"{n:02d}" for n in o["numeri"]),
                "Tipo": o["tipo_gioco"],
                "Score": round(o["score_totale"], 0),
                "Colpi": o["colpi_consigliati"]})
        df_opzioni = pd.DataFrame(opzioni_rows)
        ranking_rows = []
        medal = ["🥇", "🥈", "🥉"] + [f"{i+1}°" for i in range(3, 11)]
        for i, (ruota, s) in enumerate(verdetto["ranking"][:11]):
            ranking_rows.append({
                "#": medal[i] if i < 3 else f"{i+1}°",
                "Ruota": ruota,
                "Score Tot": round(s["totale"], 0),
                "V.S.": round(s["vs"], 0),
                "Caos": round(s["caos"], 0),
                "Cicli": round(s["cicli"], 0),
                "Consiglio": round(s["consiglio"], 0),
                "Conv": round(s["conv"], 0)})
        df_ranking = pd.DataFrame(ranking_rows)
        fig_radar = go.Figure()
        cats = ["V.S.", "Caos", "Cicli", "Consiglio", "Convergenze"]
        for o, col in [(verdetto["opzione1"], "#DC2626"),
                       (verdetto["opzione2"], "#F59E0B"),
                       (verdetto["opzione3"], "#3B82F6")]:
            s = verdetto["score_ruote"].get(o["ruota"], {})
            fig_radar.add_trace(go.Scatterpolar(
                r=[s.get("vs", 0), s.get("caos", 0), s.get("cicli", 0),
                   s.get("consiglio", 0), s.get("conv", 0), s.get("vs", 0)],
                theta=cats + [cats[0]], fill="toself",
                name=f"{o['ruota']}", line_color=col))
        fig_radar.update_layout(
            polar=dict(radialaxis=dict(visible=True, range=[0, 120])),
            title="Confronto Radar: Profilo Multi-Metodo delle 3 Opzioni",
            height=480, showlegend=True)
        fig_rank = go.Figure(go.Bar(
            x=[r[0] for r in verdetto["ranking"][:11]],
            y=[r[1]["totale"] for r in verdetto["ranking"][:11]],
            marker_color=[
                "#DC2626" if i == 0 else "#F59E0B" if i == 1
                else "#3B82F6" if i == 2 else "#6B7280"
                for i in range(min(11, len(verdetto["ranking"])))],
            text=[f"{r[1]['totale']:.0f}"
                  for r in verdetto["ranking"][:11]],
            textposition="auto"))
        fig_rank.update_layout(
            title="Classifica Globale Ruote (Score Composito /500)",
            yaxis_title="Score Totale", height=400)
        best = verdetto["opzione1"]["ruota"]
        stato = (f"✅ Sintesi completata · Estrazione {id_e} · "
                 f"Ruota del giorno: {best}")
        return (stato, testo_verdetto, df_opzioni,
                df_ranking, fig_radar, fig_rank)
    except Exception as e:
        msg = f"❌ Errore sintesi: {e}\n{traceback.format_exc()[-1500:]}"
        return (msg, "", pd.DataFrame(), pd.DataFrame(),
                go.Figure(), go.Figure())


def aggiorna_numeri_usciti(ver_draws):
    draws = parse_numeri_usciti(ver_draws)
    if not draws:
        return ("<div style='color:#94a3b8'>⚠️ Nessun numero inserito. "
                "Le TAB non mostreranno evidenziazioni.</div>")
    riepilogo = []
    for rw in sorted(draws.keys()):
        nums = sorted(draws[rw])
        riepilogo.append(
            f"<div style='padding:4px 8px;border-bottom:1px solid #334155'>"
            f"<span style='color:#93c5fd;font-weight:bold'>{rw}:</span> "
            f"<span style='{HIT_STYLE}'>"
            f"{' '.join(f'{n:02d}' for n in nums)}</span></div>")
    html_out = (
        f"<div style='border:2px solid #3b82f6;border-radius:8px;"
        f"background:#1e293b;padding:10px'>"
        f"<div style='color:#60a5fa;font-weight:bold;margin-bottom:8px'>"
        f"✅ Numeri usciti caricati ({len(draws)} ruote)</div>"
        f"<div style='max-height:300px;overflow-y:auto'>"
        f"{''.join(riepilogo)}</div>"
        f"<div style='color:#94a3b8;margin-top:8px;font-size:0.9em'>"
        f"💡 Clicca i bottoni delle TAB per vedere i numeri evidenziati in "
        f"<span style='{HIT_STYLE}'>rosso/giallo</span></div></div>")
    return html_out


# =========================================================================
# HANDLER ANALISI FINALE CON RADAR RADIALE
# =========================================================================
def avvia_analisi_finale(af_ruote, af_id):
    try:
        _, _, ids0 = get_liv(0)
        id_e = min(int(af_id), max(ids0)) if af_id else max(ids0)
        verdetto, dettagli = analisi_finale_costruttiva(id_e, af_ruote)
        html_output = (
            "<div style='background:#1e293b; padding:20px; "
            "border-radius:10px; border:2px solid #3b82f6;'>"
            "<h2 style='color:#60a5fa; margin-bottom:20px;'>"
            "🎯 ANALISI FINALE COSTRUTTIVA</h2>"
            "<div style='color:#94a3b8; margin-bottom:15px;'>"
            f"Estrazione: <b style='color:#e2e8f0;'>"
            f"{verdetto['id_estrazione']}</b> · "
            f"Ruote analizzate: <b style='color:#e2e8f0;'>"
            f"{verdetto['ruote_analizzate']}</b></div>")
        if verdetto["ambata"]:
            a = verdetto["ambata"]
            aff = verdetto["affidabilita"].get("ambata", 0)
            colore = ("#059669" if aff >= 70
                      else "#d97706" if aff >= 50 else "#dc2626")
            html_output += (
                f"<div style='background:#0f172a; padding:15px; "
                f"border-radius:8px; margin-bottom:15px; "
                f"border-left:4px solid {colore};'>"
                f"<div style='color:{colore}; font-size:1.3em; "
                f"font-weight:bold; margin-bottom:10px;'>"
                f"🥇 AMBATA: {a['num']:02d} su {a['ruota']}</div>"
                f"<div style='color:#cbd5e1; font-size:0.95em;'>"
                f"<div>📊 Score: <b>{a['score']}</b></div>"
                f"<div>🔍 Condizioni: {a['condizioni']}</div>"
                f"<div>✅ Affidabilità: "
                f"<b style='color:{colore};'>{aff}%</b></div>"
                f"</div></div>")
        if verdetto["ambo"]:
            ab = verdetto["ambo"]
            aff = verdetto["affidabilita"].get("ambo", 0)
            colore = ("#059669" if aff >= 70
                      else "#d97706" if aff >= 50 else "#dc2626")
            nums_str = "-".join(f"{n:02d}" for n in ab["numeri"])
            html_output += (
                f"<div style='background:#0f172a; padding:15px; "
                f"border-radius:8px; margin-bottom:15px; "
                f"border-left:4px solid {colore};'>"
                f"<div style='color:{colore}; font-size:1.3em; "
                f"font-weight:bold; margin-bottom:10px;'>"
                f"🥈 AMBO: {nums_str} su {ab['ruota']}</div>"
                f"<div style='color:#cbd5e1; font-size:0.95em;'>"
                f"<div>📊 Grado V.S.: <b>{ab['grado']}°</b></div>"
                f"<div>🔍 Condizioni: {ab['condizioni']}</div>"
                f"<div>✅ Affidabilità: "
                f"<b style='color:{colore};'>{aff}%</b></div>"
                f"</div></div>")
        if verdetto["terno"]:
            t = verdetto["terno"]
            aff = verdetto["affidabilita"].get("terno", 0)
            colore = ("#059669" if aff >= 70
                      else "#d97706" if aff >= 50 else "#dc2626")
            nums_str = "-".join(f"{n:02d}" for n in t["numeri"])
            if t["tipo"] == "ruota_singola":
                html_output += (
                    f"<div style='background:#0f172a; padding:15px; "
                    f"border-radius:8px; margin-bottom:15px; "
                    f"border-left:4px solid {colore};'>"
                    f"<div style='color:{colore}; font-size:1.3em; "
                    f"font-weight:bold; margin-bottom:10px;'>"
                    f"🥉 TERNO: {nums_str} su {t['ruota']}</div>")
            else:
                html_output += (
                    f"<div style='background:#0f172a; padding:15px; "
                    f"border-radius:8px; margin-bottom:15px; "
                    f"border-left:4px solid {colore};'>"
                    f"<div style='color:{colore}; font-size:1.3em; "
                    f"font-weight:bold; margin-bottom:10px;'>"
                    f"🥉 TERNO (Multi-Ruota): {nums_str}</div>"
                    f"<div style='color:#cbd5e1; font-size:0.9em; "
                    f"margin-bottom:10px;'>"
                    f"Ruote: {', '.join(t['ruote'])}</div>")
            html_output += (
                f"<div style='color:#cbd5e1; font-size:0.95em;'>"
                f"<div>🔍 Condizioni: {t['condizioni']}</div>"
                f"<div>✅ Affidabilità: "
                f"<b style='color:{colore};'>{aff}%</b></div>"
                f"</div></div>")
        if not any([verdetto["ambata"], verdetto["ambo"],
                    verdetto["terno"]]):
            html_output += (
                "<div style='background:#7f1d1d; padding:15px; "
                "border-radius:8px; border-left:4px solid #dc2626;'>"
                "<div style='color:#fca5a5; font-size:1.1em; "
                "font-weight:bold;'>"
                "⚠️ NESSUNA GIOCATA CONSIGLIATA</div>"
                "<div style='color:#fecaca; margin-top:10px;'>"
                "Le condizioni minime non sono soddisfatte. "
                "Consiglio: attendere prossima estrazione.</div></div>")
        html_output += "</div>"
        radar_fig = genera_radar_radiale_verdetto(verdetto, id_e)
        return verdetto["sintesi"], html_output, radar_fig
    except Exception as e:
        msg = f"❌ Errore analisi finale: {e}\n{traceback.format_exc()[-1200:]}"
        return msg, f"<div style='color:#dc2626'>{msg}</div>", go.Figure()


# =========================================================================
# HANDLER TAB 15: ANALISI ARMONICA E STOCASTICA (6 GRAFICI)
# =========================================================================
def analisi_fft_numeri(ruota, id_e, top_n=15):
    nums0, _, ids = get_liv(0)
    serie_ritardi = {n: [] for n in range(1, 91)}
    for id_draw in sorted(ids):
        if id_draw > id_e:
            break
        estratti = [nums0.get((id_draw, ruota, p), 0) for p in range(1, 6)]
        for n in range(1, 91):
            if n in estratti:
                serie_ritardi[n].append(0)
            else:
                ultimo = serie_ritardi[n][-1] if serie_ritardi[n] else 0
                serie_ritardi[n].append(ultimo + 1)
    risultati = []
    for n in range(1, 91):
        serie = np.array(serie_ritardi[n], dtype=float)
        if len(serie) < 50:
            continue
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
            risultati.append({
                "Numero": n,
                "Ritardo Attuale": int(serie[-1]),
                "Periodo Dom": periodi[0],
                "Potenza": potenza[0],
                "Media": round(float(np.mean(serie)), 1)})
    risultati.sort(key=lambda x: -x["Potenza"])
    return risultati[:top_n]


def modello_oscillatore(ruota, id_e, num, cicli=15):
    nums0, _, ids = get_liv(0)
    serie = []
    for id_draw in sorted(ids):
        if id_draw > id_e:
            break
        estratti = [nums0.get((id_draw, ruota, p), 0) for p in range(1, 6)]
        if num in estratti:
            serie.append(0)
        else:
            serie.append((serie[-1] if serie else 0) + 1)
    if len(serie) < 30:
        return None
    uscite = [i for i, v in enumerate(serie) if v == 0]
    if len(uscite) >= 2:
        ritardi_tra_uscite = [
            uscite[i + 1] - uscite[i] for i in range(len(uscite) - 1)]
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
        prev = (A * np.exp(-b / 2 * t_sim) *
                np.cos(omega * t_sim + theta) + media_reale)
    else:
        prev = media_reale + dev * np.exp(-b * t_sim)
    return {"num": num, "attuale": serie[-1], "media": media_reale,
            "tempo": t_sim, "prev": prev}


def simulazione_browniana(ruota, id_e, num, passi=30, sims=100):
    nums0, _, ids = get_liv(0)
    serie = []
    for id_draw in sorted(ids):
        if id_draw > id_e:
            break
        estratti = [nums0.get((id_draw, ruota, p), 0) for p in range(1, 6)]
        if num in estratti:
            serie.append(0)
        else:
            serie.append((serie[-1] if serie else 0) + 1)
    if len(serie) < 50:
        return None
    incrementi_positivi = []
    for i in range(1, len(serie)):
        diff = serie[i] - serie[i - 1]
        if diff >= 0:
            incrementi_positivi.append(diff)
    if incrementi_positivi:
        mu = float(np.mean(incrementi_positivi))
        sigma = float(np.std(incrementi_positivi))
    else:
        mu, sigma = 1.0, 0.1
    sigma = min(sigma, 0.5)
    prob_uscita = 5.0 / 90.0
    res = []
    for _ in range(sims):
        p = [serie[-1]]
        for _ in range(passi):
            if np.random.random() < prob_uscita:
                p.append(0)
            else:
                p.append(p[-1] + 1)
        res.append(p)
    res = np.array(res)
    return {
        "num": num, "attuale": serie[-1],
        "media": np.mean(res, axis=0),
        "q25": np.percentile(res, 25, axis=0),
        "q75": np.percentile(res, 75, axis=0),
        "passi": np.arange(passi + 1),
        "drift": mu, "vol": sigma}


def avvia_analisi_armonica(ah_ruota, ah_id, ah_numero):
    try:
        _, _, ids0 = get_liv(0)
        id_e = min(int(ah_id), max(ids0)) if ah_id else max(ids0)
        ruota = ah_ruota.strip().upper() or "NA"
        num = int(ah_numero)
        nums0, _, ids = get_liv(0)
        serie_ritardi = []
        tempi = []
        for idx, id_draw in enumerate(sorted(ids)):
            if id_draw > id_e:
                break
            estratti = [nums0.get((id_draw, ruota, p), 0)
                        for p in range(1, 6)]
            if num in estratti:
                serie_ritardi.append(0)
            else:
                serie_ritardi.append(
                    (serie_ritardi[-1] if serie_ritardi else 0) + 1)
            tempi.append(idx)
        fft_results = analisi_fft_numeri(ruota, id_e, top_n=15)
        df_fft = pd.DataFrame(fft_results)
        if len(serie_ritardi) >= 50:
            segnale = np.array(serie_ritardi[-200:])
            segnale_detrend = segnale - np.mean(segnale)
            window = np.hanning(len(segnale_detrend))
            segnale_windowed = segnale_detrend * window
            N = len(segnale_windowed)
            yf = np.fft.fft(segnale_windowed)
            xf = np.fft.fftfreq(N, 1)[:N // 2]
            amplitude = 2.0 / N * np.abs(yf[0:N // 2])
        else:
            xf, amplitude = np.array([0]), np.array([0])
        osc_result = modello_oscillatore(ruota, id_e, num, cicli=15)
        if osc_result:
            omega_arr = np.gradient(osc_result["prev"], osc_result["tempo"])
        else:
            omega_arr = np.array([])
        brown_result = simulazione_browniana(
            ruota, id_e, num, passi=30, sims=100)
        fig_segnale = go.Figure()
        if serie_ritardi:
            fig_segnale.add_trace(go.Scatter(
                x=tempi, y=serie_ritardi, mode='lines',
                line=dict(color='steelblue', width=1), name='Ritardo'))
        fig_segnale.update_layout(
            title="📈 Segnale nel Tempo (Serie Storica Ritardi)",
            xaxis_title="Estrazioni", yaxis_title="Ritardo",
            height=300, margin=dict(l=40, r=20, t=40, b=40))
        fig_spettro = go.Figure()
        if len(xf) > 1:
            limite = min(100, len(xf))
            fig_spettro.add_trace(go.Scatter(
                x=xf[1:limite], y=amplitude[1:limite], mode='lines',
                line=dict(color='crimson', width=2), name='Ampiezza'))
        fig_spettro.update_layout(
            title="🔍 Spettro di Ampiezza (FFT)",
            xaxis_title="Frequenza (cicli/estrazione)",
            yaxis_title="Ampiezza",
            height=300, margin=dict(l=40, r=20, t=40, b=40))
        fig_angolo = go.Figure()
        if osc_result:
            fig_angolo.add_trace(go.Scatter(
                x=osc_result["tempo"], y=osc_result["prev"],
                mode='lines', line=dict(color='green', width=3),
                name='θ(t)'))
            fig_angolo.add_hline(
                y=osc_result["media"], line_dash="dash",
                line_color="orange", annotation_text="Media")
        fig_angolo.update_layout(
            title="📐 Angolo del Pendolo Smorzato",
            xaxis_title="Estrazioni future",
            yaxis_title="Ritardo previsto",
            height=300, margin=dict(l=40, r=20, t=40, b=40))
        fig_velocita = go.Figure()
        if osc_result and len(omega_arr) > 0:
            fig_velocita.add_trace(go.Scatter(
                x=osc_result["tempo"], y=omega_arr,
                mode='lines', line=dict(color='purple', width=3),
                name='ω(t)'))
        fig_velocita.update_layout(
            title="🌀 Velocità Angolare del Pendolo",
            xaxis_title="Estrazioni future",
            yaxis_title="Velocità [rad/estrazione]",
            height=300, margin=dict(l=40, r=20, t=40, b=40))
        fig_browniano = go.Figure()
        if brown_result:
            rng = np.random.RandomState(42)
            for i in range(10):
                y_sim = (brown_result["media"] +
                         rng.randn(len(brown_result["passi"])) *
                         (brown_result["q75"] - brown_result["q25"]) / 2)
                fig_browniano.add_trace(go.Scatter(
                    x=brown_result["passi"], y=y_sim,
                    mode='lines', line=dict(color='orange', width=1),
                    opacity=0.3, showlegend=False))
            fig_browniano.add_trace(go.Scatter(
                x=brown_result["passi"], y=brown_result["q75"],
                mode='lines', line=dict(color='rgba(0,255,255,0)'),
                name='75° perc.'))
            fig_browniano.add_trace(go.Scatter(
                x=brown_result["passi"], y=brown_result["q25"],
                mode='lines', line=dict(color='rgba(0,255,255,0)'),
                name='25° perc.', fill='tonexty',
                fillcolor='rgba(0,255,255,0.3)'))
            fig_browniano.add_trace(go.Scatter(
                x=brown_result["passi"], y=brown_result["media"],
                mode='lines', name='Media simulata',
                line=dict(color='darkorange', width=3)))
        fig_browniano.update_layout(
            title="🎲 Processo Stocastico (Browniano con drift)",
            xaxis_title="Estrazioni future",
            yaxis_title="Ritardo simulato",
            height=300, margin=dict(l=40, r=20, t=40, b=40))
        fig_istogramma = go.Figure()
        if brown_result:
            rng = np.random.RandomState(42)
            valori_finali = (brown_result["media"][-1] +
                             rng.randn(200) *
                             (brown_result["q75"][-1] -
                              brown_result["q25"][-1]) / 2)
            fig_istogramma.add_trace(go.Histogram(
                x=valori_finali, nbinsx=20,
                marker_color='teal', opacity=0.7))
        fig_istogramma.update_layout(
            title="📊 Istogramma Ultimi Valori",
            xaxis_title="Valore", yaxis_title="Frequenza",
            height=300, margin=dict(l=40, r=20, t=40, b=40))
        info_text = (f"📊 ANALISI ARMONICA E STOCASTICA - "
                     f"Ruota {ruota} · Estrazione {id_e}\n")
        info_text += "🔍 FFT (Top 5 numeri con cicli):\n"
        for _, row in df_fft.head(5).iterrows():
            info_text += (f"• N° {int(row['Numero']):02d}: "
                          f"Periodo={row['Periodo Dom']:.1f} estr. · "
                          f"Potenza={row['Potenza']:.2f}\n")
        if osc_result:
            info_text += f"\n📡 OSCILLATORE (N° {num}):\n"
            info_text += (f"• Attuale: {int(osc_result['attuale'])} · "
                          f"Media: {osc_result['media']:.1f}\n")
            info_text += (f"• Previsione a 15 estr.: "
                          f"{osc_result['prev'][-1]:.1f}\n")
        if brown_result:
            info_text += f"\n🎲 BROWNIANO (N° {num}):\n"
            info_text += (f"• Drift: {brown_result['drift']:+.3f} · "
                          f"Volatilità: {brown_result['vol']:.3f}\n")
            info_text += (f"• Intervallo 25-75%: "
                          f"[{brown_result['q25'][-1]:.1f}, "
                          f"{brown_result['q75'][-1]:.1f}]")
        return (f"✅ Analisi completata", df_fft,
                fig_segnale, fig_spettro, fig_angolo, fig_velocita,
                fig_browniano, fig_istogramma, info_text)
    except Exception as e:
        return (f"❌ Errore: {e}", pd.DataFrame(),
                go.Figure(), go.Figure(), go.Figure(), go.Figure(),
                go.Figure(), go.Figure(), "")
        
def avvia_verifica_coerenza(vc_ruota, vc_id, vc_n):
    try:
        _, _, ids0 = get_liv(0)
        id_e = min(int(vc_id), max(ids0)) if vc_id else max(ids0)
        rw = vc_ruota.strip().upper() or "NA"
        rep = verifica_coerenza_livelli(rw, id_e, vc_n or 50)
        return f"✅ Verifica struttura archivi su {rw}", pd.DataFrame(rep)
    except Exception as e:
        return f"❌ Errore: {e}", pd.DataFrame()

def test_gpu():
    return "✅ Servizio ZeroGPU attivo"


if spaces is not None:
    test_gpu = spaces.GPU(test_gpu)

# =========================================================================
# TAB 16: TRASFORMAZIONI CICLOMETRICHE RAMCO
# =========================================================================
def avvia_trasformazioni_ciclometriche(tc_numero):
    try:
        from engine import (vertibile, figura, cadenza, decina,
                            decina_cab, radicale, diametrale,
                            gemello, primo)
        num = int(tc_numero)
        if not 1 <= num <= 90:
            return "❌ Numero deve essere tra 1 e 90", pd.DataFrame()
        
        trasformazioni = [
            {"Trasformazione": "Originale (L0)", "Funzione": "f(n) = n",
             "Risultato": num, "Tipo": "Identità"},
            {"Trasformazione": "Vertibile (L1)",
             "Funzione": "Tavola RAMCO: ab→ba; eccezioni 1‑9↔decine e gemelli↔x9",
             "Risultato": vertibile(num), "Tipo": "Biunivoca"},
            {"Trasformazione": "Diametrale (L2)", "Funzione": "f(n) = n+45 mod 90",
             "Risultato": diametrale(num), "Tipo": "Biunivoca"},
            {"Trasformazione": "Figura (L3)", "Funzione": "f(n) = n mod 10",
             "Risultato": figura(num), "Tipo": "Compressiva"},
            {"Trasformazione": "Cadenza", "Funzione": "f(n) = n mod 10",
             "Risultato": cadenza(num), "Tipo": "Compressiva"},
            {"Trasformazione": "Decina (L4)", "Funzione": "f(n) = ⌊(n-1)/10⌋",
             "Risultato": decina(num), "Tipo": "Compressiva"},
            {"Trasformazione": "Decina Cab. (L5)", "Funzione": "f(n) = ⌊(n+8)/9⌋ mod 10",
             "Risultato": decina_cab(num), "Tipo": "Compressiva"},
            {"Trasformazione": "Radicale", "Funzione": "f(n) = ⌊(n-1)/4⌋ + 1",
             "Risultato": radicale(num), "Tipo": "Compressiva"},
            {"Trasformazione": "Gemello?", "Funzione": "Cifre uguali (11,22,33...)",
             "Risultato": "SÌ" if gemello(num) else "NO", "Tipo": "Booleana"},
            {"Trasformazione": "Primo?", "Funzione": "Test primalità",
             "Risultato": "SÌ" if primo(num) else "NO", "Tipo": "Booleana"},
        ]
        
        df = pd.DataFrame(trasformazioni)
        return f"✅ Trasformazioni di {num:02d} calcolate", df
    except Exception as e:
        return f"❌ Errore: {e}", pd.DataFrame()

def avvia_verifica_coerenza(vc_ruota, vc_id, vc_n):
    try:
        from engine import verifica_coerenza_livelli, get_liv
        _, _, ids0 = get_liv(0)
        id_e = min(int(vc_id), max(ids0)) if vc_id else max(ids0)
        rw = vc_ruota.strip().upper() or "NA"
        rep = verifica_coerenza_livelli(rw, id_e, vc_n or 50)
        return f"✅ Verifica struttura archivi su {rw}", pd.DataFrame(rep)
    except Exception as e:
        return f"❌ Errore: {e}", pd.DataFrame()        


# =========================================================================
# TAB 17: RUOTE DIAMETRALI E GEMELLE (Ritardi Incrociati)
# =========================================================================
def avvia_ruote_incrociate(ri_ruota, ri_numero, ri_id):
    try:
        from engine import (rit_diametrale, rit_corr, rit_vertibile,
                            diametrale, vertibile, RUOTA_DIAM, RUOTA_GEM,
                            ritardo, get_liv, RUOTE)
        
        _, _, ids0 = get_liv(0)
        id_e = min(int(ri_id), max(ids0)) if ri_id else max(ids0)
        
        num = int(ri_numero)
        rw = ri_ruota.strip().upper() if ri_ruota else "NA"
        
        if not 1 <= num <= 90:
            return "❌ Numero deve essere tra 1 e 90", pd.DataFrame(), ""
        if rw not in RUOTE:
            return f"❌ Ruota {rw} non valida", pd.DataFrame(), ""
        
        # Calcola tutti i ritardi incrociati
        rit_originale = ritardo(num, rw, 0, id_e)
        rit_diam = rit_diametrale(num, rw, id_e)
        rit_gemella = rit_corr(num, rw, id_e)
        rit_vert = rit_vertibile(num, rw, id_e)
        
        ruota_diam = RUOTA_DIAM.get(rw, rw)
        ruota_gem = RUOTA_GEM.get(rw, rw)
        num_diam = diametrale(num)
        num_vert = vertibile(num)
        
        righe = [
            {"Analisi": "Originale", "Numero": f"{num:02d}",
             "Ruota": rw, "Ritardo": rit_originale,
             "Nota": "Numero reale su ruota reale"},
            {"Analisi": "Diametrale", "Numero": f"{num_diam:02d}",
             "Ruota": ruota_diam, "Ritardo": rit_diam,
             "Nota": f"Diametrale di {num:02d} su ruota diametrale {ruota_diam}"},
            {"Analisi": "Gemella", "Numero": f"{num:02d}",
             "Ruota": ruota_gem, "Ritardo": rit_gemella,
             "Nota": f"Stesso numero su ruota gemella {ruota_gem}"},
            {"Analisi": "Vertibile", "Numero": f"{num_vert:02d}",
             "Ruota": rw, "Ritardo": rit_vert,
             "Nota": f"Vertibile di {num:02d} su stessa ruota {rw}"},
        ]
        
        df = pd.DataFrame(righe)
        
        # Trova il segnale più forte
        min_rit = min(r["Ritardo"] for r in righe)
        best = [r for r in righe if r["Ritardo"] == min_rit][0]
        
        testo = (f"🔗 ANALISI INCROCIATA per {num:02d} su {rw} (id {id_e})\n"
                 f"• Originale: rit={rit_originale}\n"
                 f"• Diametrale ({num_diam:02d} su {ruota_diam}): rit={rit_diam}\n"
                 f"• Gemella ({num:02d} su {ruota_gem}): rit={rit_gemella}\n"
                 f"• Vertibile ({num_vert:02d} su {rw}): rit={rit_vert}\n\n"
                 f"🎯 SEGNALE PIÙ FORTE: {best['Analisi']} → "
                 f"{best['Numero']} su {best['Ruota']} (rit={best['Ritardo']})")
        
        return f"✅ Ritardi incrociati calcolati", df, testo
    except Exception as e:
        return f"❌ Errore: {e}", pd.DataFrame(), ""

# =========================================================================
# TAB 20: GEOMETRIA RAMCO PURA (Intersezioni Corde + Baricentri + Figure)
# =========================================================================
def avvia_geometria_ramco_pura(r1, a1_txt, r2, a2_txt):
    if not HAS_RAMCO:
        return "⚠️ PredittoreRAMCO.py non presente.", pd.DataFrame(), ""
    try:
        stato, righe, testo = analisi_geometrica_ramco(r1, a1_txt, r2, a2_txt)
        df = pd.DataFrame(righe) if righe else pd.DataFrame()
        return stato, df, testo
    except Exception as e:
        import traceback
        return f"❌ Errore: {e}\n{traceback.format_exc()[-500:]}", pd.DataFrame(), ""


def avvia_spie_da_cinquina(ruota, cinquina_txt, ritardatari_txt=""):
    if not HAS_RAMCO:
        return "⚠️ PredittoreRAMCO.py non presente.", pd.DataFrame(), ""
    try:
        import re
        nums = [int(x) for x in re.findall(r'\d+', cinquina_txt)]
        if len(nums) < 5:
            return "❌ Servono 5 numeri.", pd.DataFrame(), ""
        estrazione = nums[:5]
        
        # Parsing ritardatari (opzionale)
        rit_list = []
        if ritardatari_txt and ritardatari_txt.strip():
            rit_list = [int(x) for x in re.findall(r'\d+', ritardatari_txt) if 1 <= int(x) <= 90][:10]
        
        stato, righe, testo = analisi_spie_da_estrazione(ruota, estrazione, rit_list or None)
        df = pd.DataFrame(righe) if righe else pd.DataFrame()
        return stato, df, testo
    except Exception as e:
        import traceback
        return f"❌ Errore: {e}\n{traceback.format_exc()[-500:]}", pd.DataFrame(), ""

# =========================================================================
# TAB 21: SUPER BACKTEST COMPARATIVO
# =========================================================================
def avvia_super_backtest(sb_ruota, sb_n_estrazioni, sb_colpi_max, sb_metodo):
    try:
        import pandas as pd
        rw = (sb_ruota or "NA").strip().upper()
        n_est = int(sb_n_estrazioni or 50)
        c_max = int(sb_colpi_max or 3)
        
        risultati = []
        testo_sintesi = f"🚀 SUPER BACKTEST su {rw} | {n_est} estrazioni | Max {c_max} colpi\n" + "="*60 + "\n"
        
        if sb_metodo in ["RAMCO", "CONFRONTO"]:
            try:
                from PredittoreRAMCO import super_backtest_ramco
                res_ramco = super_backtest_ramco(rw, n_est, c_max)
                if "errore" not in res_ramco:
                    risultati.append({
                        "Metodo": "📐 RAMCO (Geometria Pura)",
                        "Previsioni": res_ramco["estrazioni_testate"],
                        "Hit 1°": res_ramco["hit_1"],
                        "Hit 2°": res_ramco["hit_2"],
                        "Hit 3°": res_ramco["hit_3"],
                        "Hit >3": res_ramco["hit_oltre_3"],
                        "Miss": res_ramco["miss"],
                        "Hit Rate %": f"{res_ramco['pct_hit_totale']}%",
                        "ROI %": f"{res_ramco['roi_pct']:+.2f}%",
                        "Baseline Random %": f"{(res_ramco['baseline_hit_totale']/res_ramco['estrazioni_testate']*100):.2f}%"
                    })
                    testo_sintesi += (
                        f"📐 RAMCO PURO:\n"
                        f"  • Previsioni: {res_ramco['estrazioni_testate']} | Hit Rate: {res_ramco['pct_hit_totale']}%\n"
                        f"  • ROI Teorico: {res_ramco['roi_pct']:+.2f}% (Costo: €{res_ramco['costo_totale']:.2f} | Vincita: €{res_ramco['vincita_totale']:.2f})\n"
                        f"  • Baseline Random: {(res_ramco['baseline_hit_totale']/res_ramco['estrazioni_testate']*100):.2f}%\n"
                        f"  • EDGE (Differenza vs Random): {res_ramco['pct_hit_totale'] - (res_ramco['baseline_hit_totale']/res_ramco['estrazioni_testate']*100):+.2f}%\n\n"
                    )
            except Exception as e:
                testo_sintesi += f"❌ Errore RAMCO: {e}\n\n"

        if sb_metodo in ["COMBINATORIO", "CONFRONTO"]:
            try:
                from predittore import rolling_backtest, Config
                Config.RANGE_BACKTEST = n_est
                Config.COMB_BT = 500  # Ridotto per velocità nel backtest massivo
                Config.COMB_TARGET_TEST = 1000
                registro, colpo_max, stats = rolling_backtest(rw, n_est, None)
                
                # Calcolo semplificato hit rate per i primi 3 colpi dal registro
                h1 = sum(1 for v in registro.values() if v['colpo_sfald'] == 1)
                h2 = sum(1 for v in registro.values() if v['colpo_sfald'] == 2)
                h3 = sum(1 for v in registro.values() if v['colpo_sfald'] == 3)
                h_oltre = sum(1 for v in registro.values() if 3 < v['colpo_sfald'] <= c_max)
                miss = stats['totale'] - (h1 + h2 + h3 + h_oltre)
                tot = stats['totale']
                
                if tot > 0:
                    hit_rate = ((h1+h2+h3+h_oltre)/tot)*100
                    risultati.append({
                        "Metodo": "🧬 Combinatorio (C66→C22)",
                        "Previsioni": tot,
                        "Hit 1°": h1,
                        "Hit 2°": h2,
                        "Hit 3°": h3,
                        "Hit >3": h_oltre,
                        "Miss": miss,
                        "Hit Rate %": f"{hit_rate:.2f}%",
                        "ROI %": "N/D*", # Il combinatorio ha logiche di spesa diverse
                        "Baseline Random %": "N/D*"
                    })
                    testo_sintesi += (
                        f"🧬 COMBINATORIO (C66→C22):\n"
                        f"  • Previsioni: {tot} | Copertura: {stats['copertura']}/{tot}\n"
                        f"  • Hit Rate (entro {c_max} colpi): {hit_rate:.2f}%\n"
                        f"  • Colpo Medio: {stats['media_colpi']}\n\n"
                    )
            except Exception as e:
                testo_sintesi += f"❌ Errore Combinatorio: {e}\n\n"

        df_risultati = pd.DataFrame(risultati) if risultati else pd.DataFrame()
        
        # Prepara tabella dettagliata (solo per RAMCO per non appesantire, o prendi gli ultimi 20)
        df_dettagli = pd.DataFrame()
        if sb_metodo == "RAMCO" and 'res_ramco' in locals() and "errore" not in res_ramco:
            df_dettagli = pd.DataFrame(res_ramco["dettagli"][-50:]) # Ultime 50 righe
            
        return f"✅ Super Backtest completato", testo_sintesi, df_risultati, df_dettagli
        
    except Exception as e:
        import traceback
        return f"❌ Errore critico: {e}", "", pd.DataFrame(), pd.DataFrame()

# =========================================================================
# HANDLER PREDITTORE COMBINATORIO
# =========================================================================
def avvia_cascata(pred_ruota, pred_id):
    try:
        from math import comb
        import predittore
        rw = (pred_ruota or "FI").strip().upper()
        id_e = int(float(str(pred_id).strip())) if str(pred_id or "").strip() else None
        liv, idn = predittore.cascata(rw, id_e)

        def p_amb(K, n=5, N=90):
            return sum(comb(K, k) * comb(N - K, n - k) for k in range(2, n + 1)) / comb(N, n)
        righe = [f"### 🔽 Riduzione a scalare · {rw} · estrazione ID {idn}",
                 "| Livello | Numeri | Ritardo attuale | Ritardo massimo | Diff | Ambo per puro caso: a ogni estrazione / in 9 colpi |\n|---|---|---|---|---|---|"]
        for l in liv:
            p = p_amb(l["k"])
            righe.append(f"| C{l['k']} | {' '.join(f'{n:02d}' for n in l['numeri'])} | {l['ra']} | {l['rs']} | {l['diff']} | {100 * p:.1f}% / {100 * (1 - (1 - p) ** 9):.1f}% |")
        ult = liv[-1]
        righe.append(f"\n### 🎯 I 5 numeri finali: **{' · '.join(f'{n:02d}' for n in ult['numeri'])}**")
        righe.append("Ogni gradino sceglie, dentro il gruppo precedente, la formazione il cui ritardo coincide col massimo storico. "
                     "L'ultima colonna è la probabilità che hanno **tutti** i gruppi di quella grandezza, scelti a caso: la selezione non la cambia in modo dimostrato. "
                     "Nelle mie prove su estrazioni passate (scelta con i soli dati precedenti) i gruppi così costruiti non hanno battuto gli insiemi casuali.")
        return "\n".join(righe)
    except Exception as e:
        return _errore(e)


def avvia_predittore_full(pred_ruota, pred_id, pred_range, pred_target, pred_bt, pred_tgt):
    if not HAS_PREDITTOR:
        return ("⚠️ predittore.py non presente nello Space.", "", "", "", "", pd.DataFrame())

    try:
        rw = (pred_ruota or "FI").strip().upper()
        Config.CLASSE_TARGET = int(pred_target or 22)
        res = run_completo(rw, int(pred_range or 20), pred_id, pred_bt, pred_tgt)
        st = res['stats']
        oggi = res['oggi']
        m = st['mappatura']
        tv = m['tot_v'] or 1
        log_txt = "\n".join(st['log'])

        # --- TABELLA SFALDAMENTO (testo + DataFrame) ---
        colpi = st['colpi_target']
        tot_colpi = len(colpi)
        righe_sfald = []
        cum = 0
        sfald_txt = ""
        if tot_colpi > 0:
            sfald_txt = (
                f"\n{'='*70}\n"
                f"TABELLA SFALDAMENTO PROGRESSIVO C{Config.CLASSE_TARGET} DIFF 0 ({tot_colpi} casi)\n"
                f"{'='*70}\n"
                f"{'Colpo':<10} | {'Esiti':<8} | {'% Parziale':<12} | {'% Cumulativa':<14}\n"
                f"{'-'*70}\n")
            for c in range(1, res['colpo_max'] + 1):
                n_c = colpi.count(c)
                cum += n_c
                pct_p = round(n_c / tot_colpi * 100, 1)
                pct_c = round(cum / tot_colpi * 100, 1)
                sfald_txt += (
                    f"Al {c:2d}° colpo | {n_c:4d}     | {pct_p:6.1f}%      | {pct_c:6.1f}%\n")
                righe_sfald.append({
                    "Colpo": f"Al {c}° colpo",
                    "Esiti Vincenti": n_c,
                    "% Parziale": f"{pct_p}%",
                    "% Cumulativa": f"{pct_c}%"})
            sfald_txt += (
                f"{'-'*70}\n"
                f"TOTALE CHIUSI CON AMBO: {cum}/{tot_colpi} ({round(cum / tot_colpi * 100, 1)}%)\n"
                f"Media Colpi Effettiva: {st['media_colpi']}\n"
                f">>> COLPO MAX RILEVATO: {res['colpo_max']}° COLPO <<<\n"
                f"{'='*70}")
            righe_sfald.append({
                "Colpo": "TOTALE",
                "Esiti Vincenti": cum,
                "% Parziale": "---",
                "% Cumulativa": f"{round(cum / tot_colpi * 100, 1)}%"})

        # --- STATISTICHE + MAPPATURA + SFALDAMENTO ---
        stats_txt = (
            f"{'='*70}\n"
            f"📊 BACKTEST {rw} - {st['totale']} estrazioni - COPERTURA {st['copertura']}/{st['totale']} - Diff=0: {st['n_diff0']}/{st['totale']}\n"
            f"{'='*70}\n"
            f"• ColpoMax: {res['colpo_max']}° - Media colpi: {st['media_colpi']} - Tempo: {st['tempo_s']}s\n"
            f"\n🧬 MAPPATURA ESTRATTI:\n"
            f"  RA Medio = {m['ra_medio']} | RS Medio = {m['rs_medio']} | Freq Media = {m['freq_media']}\n"
            f"\n🔥 FASCE:\n"
            f"  Warm = {m['warm']} ({round(m['warm'] / tv * 100, 1)}%) | Med = {m['med']} ({round(m['med'] / tv * 100, 1)}%) | Cold = {m['cold']} | Ice = {m['ice']}"
            f"\n{sfald_txt}")

        # --- CARD OGGI (con RA individuale e Top 3 maturi) ---
        html_oggi = ""
        if oggi:
            from engine import ritardo as fn_rit
            target_nums = oggi['c_target']
            target_con_rit = []
            for n in target_nums:
                r = fn_rit(n, rw, 0, oggi['id'])
                target_con_rit.append((n, r))
            target_con_rit.sort(key=lambda x: -x[1])
            top3_maturi = [n for n, _ in target_con_rit[:3]]
            ct_ordinata = ".".join(f"{n:02d}" for n, _ in target_con_rit)
            top3_str = ".".join(f"{n:02d}" for n in top3_maturi)
            sf = ".".join(f"{n:02d}" for n in oggi['super_favoriti'])
            c66 = ".".join(f"{n:02d}" for n in oggi['c66'])

            html_oggi = (
                "<div style='background:#7f1d1d;padding:10px;"
                "border-radius:6px;margin:6px 0;"
                "border-left:4px solid #ef4444;'>"
                "<b style='color:#fca5a5;'>🔥 TOP 3 MATURI (giocabili):</b> "
                f"<span style='color:#fff;font-size:1.3em;font-weight:bold;letter-spacing:2px;'>{top3_str}</span><br>"
                "<span style='color:#fca5a5;font-size:0.85em;'>")

            # Nuova logica per mostrare RA e RS e spiegare il sincronismo
            sincro_text = []
            for num in top3_maturi:
                if 'ra_per_num' in oggi:
                    ra = oggi['ra_per_num'].get(num, 0)
                else:
                    from engine import ritardo
                    ra = ritardo(num, rw, 0, oggi['id'])
                rs = oggi['rs_per_num'].get(num, 0) if 'rs_per_num' in oggi else 0
                if abs(ra - rs) <= 1:
                    sincro_text.append(f"{num:02d} (RA={ra}, RS={rs})")
                else:
                    sincro_text.append(f"{num:02d} (RA={ra}, RS={rs})")

            if sincro_text:
                sincro_list = ", ".join(sincro_text)
                html_oggi += (
                    f"Questi 3 numeri sono i candidati principali per l'ambo</span><br>"
                    f"<span style='color:#fbbf24;font-size:0.85em;'>✅ Sincronismo RA-RS per: {sincro_list}</span></div>")
            else:
                html_oggi += (
                    f"Questi 3 numeri sono i candidati principali per l'ambo</span><br>"
                    f"<span style='color:#94a3b8;font-size:0.85em;'>⚠️ Nessun sincronismo RA-RS rilevato</span></div>")

            html_oggi += (
                "<span style='color:#94a3b8;font-size:0.85em;'>"
                "💡 Gioca l'ambo tra i 2 numeri più a sinistra della riga TOP 3 MATURI</span></div></div>")
        else:
            html_oggi = "<div>❌ Nessuna analisi oggi.</div>"

        # --- RADAR PENDENZE ---
        html_radar = (
            "<div style='background:#1e293b;padding:15px;"
            "border-radius:10px;border:2px solid #f59e0b;'>"
            "<h3 style='color:#fbbf24;margin:0 0 10px 0;'>"
            f"📡 RADAR (ultime {res['colpo_max']} estr.) - ATTIVE: {len(res['pendenti'])} - CHIUSE: {len(res['chiuse'])}</h3>")

        for p in res['pendenti']:
            nums_p = ".".join(f"{n:02d}" for n in p['target'])
            html_radar += (
                "<div style='background:#7f1d1d;padding:8px;"
                "margin:5px 0;border-radius:6px;"
                "border-left:4px solid #fbbf24;'>"
                f"<b>Estr. {p['id']}</b> ({p['data']}): {p['colpi_trascorsi']} a vuoto - "
                f"<b>{p['colpi_rimanenti']} rimanenti</b> - Conv. oggi: <b>{p['convergenze']}</b> numeri<br>"
                "<span style='font-family:monospace;color:#fff;'>"
                f"{nums_p}</span></div>")

        for c in res['chiuse']:
            html_radar += (
                "<div style='background:#064e3b;padding:6px;"
                "margin:4px 0;border-radius:6px;opacity:0.85;'>"
                f"✅ Estr. {c['id']}: {c['stato']} - Conv. oggi: {c['convergenze']}</div>")

        if not res['pendenti']:
            html_radar += (
                "<p style='color:#10b981;'>✅ Nessuna formazione pendente.</p>")

        html_radar += "</div>"

        stato = (f"✅ {rw} - ID {oggi['id'] if oggi else '-'} - {st['copertura']}/{st['totale']}")
        return (stato, html_oggi, log_txt, stats_txt, html_radar, pd.DataFrame(righe_sfald))

    except Exception as e:
        import traceback
        return (f"❌ {e}\n{traceback.format_exc()[-500:]}", "", "", "", "", pd.DataFrame())

def avvia_predittore_oggi(pred_ruota, pred_id, pred_target):
    if not HAS_PREDITTOR:
        return ("⚠️ predittore.py non presente nello Space.",
                "", pd.DataFrame())
    try:
        rw = (pred_ruota or "FI").strip().upper()
        Config.CLASSE_TARGET = int(pred_target or 22)
        oggi = analisi_oggi(rw, pred_id)
        if not oggi:
            return "❌ Nessuna predizione generata.", "", pd.DataFrame()
        sf = ".".join(f"{n:02d}" for n in oggi['super_favoriti'])
        ct = ".".join(f"{n:02d}" for n in oggi['c_target'])
        c66 = ".".join(f"{n:02d}" for n in oggi['c66'])
        html_oggi = (
            "<div style='background:#1e293b;padding:15px;"
            "border-radius:10px;border:2px solid #3b82f6;'>"
            "<h3 style='color:#60a5fa;margin:0 0 8px 0;'>"
            f"🎯 PREVISIONE - Estrazione {oggi['id']} "
            f"({oggi['data']}) - {rw}</h3>"
            "<div style='background:#0f172a;padding:10px;"
            "border-radius:6px;margin:6px 0;"
            "border-left:4px solid #34d399;'>"
            "<b style='color:#34d399;'>C66 Rank#1:</b> "
            f"<span style='color:#fff;font-size:0.85em;'>{c66}</span>"
            "</div>"
            "<div style='background:#0f172a;padding:10px;"
            "border-radius:6px;margin:6px 0;"
            "border-left:4px solid #fbbf24;'>"
            f"<b style='color:#fbbf24;'>C{oggi['classe']} Target "
            f"(Diff={oggi['diff']}):</b> "
            "<span style='color:#fff;font-size:1.2em;"
            f"font-weight:bold;'>{ct}</span><br>"
            "<span style='color:#94a3b8;'>RA: " + str(oggi['ra']) +
            " · RS: " + str(oggi['rs']) +
            " · Freq: " + str(oggi['freq']) +
            " · Soluzioni Diff0: " +
            str(oggi['n_soluzioni_diff0']) + "</span></div>"
            "<div style='background:#0f172a;padding:10px;"
            "border-radius:6px;margin:6px 0;"
            "border-left:4px solid #f472b6;'>"
            "<b style='color:#f472b6;'>🔥 Super Favoriti "
            f"(RA≤9):</b> <span style='color:#fff;'>"
            f"{sf if sf else 'Nessuno'}</span></div></div>")
        righe = []
        for c in oggi['top_c66']:
            righe.append({
                "Rank": f"#{c['rank']}",
                "C66": ".".join(f"{n:02d}" for n in c['numeri']),
                "Diff": c['diff'], "RA": c['ra'], "RS": c['rs']})
        return (f"✅ Predizione {rw} - ID {oggi['id']}",
                html_oggi, pd.DataFrame(righe))
    except Exception as e:
        return f"❌ {e}", "", pd.DataFrame()

def avvia_predittore_backtest(pred_ruota, pred_range, pred_target):
    if not HAS_PREDITTOR:
        return "⚠️ Modulo predittore non disponibile.", "", "", pd.DataFrame()
    try:
        rw = pred_ruota.strip().upper() or "FI"
        Config.CLASSE_TARGET = int(pred_target or 22)
        Config.RANGE_BACKTEST = int(pred_range or 50)
        
        from predittore import rolling_backtest, radar_pendenze
        registro, colpo_max, stats = rolling_backtest(rw, Config.RANGE_BACKTEST)
        pendenti, chiuse = radar_pendenze(registro, colpo_max)
        
        # Formatta Radar Pendenze
        html_radar = f"""
        <div style='background:#1e293b; padding:20px; border-radius:10px; border:2px solid #f59e0b;'>
        <h2 style='color:#fbbf24;'>📡 RADAR PENDENZE ({rw})</h2>
        <p style='color:#94a3b8;'>Colpo Max rilevato: <b style='color:#fff; font-size:1.2em;'>{colpo_max}</b> | 
        Media: <b>{stats['media_colpi']}</b> colpi | Formazioni attive: <b>{len(pendenti)}</b></p>
        """
        
        if pendenti:
            html_radar += f"<h3 style='color:#ef4444; margin-top:15px;'>⚡ Formazioni ATTIVE (Iper-Mature)</h3>"
            for p in pendenti:
                colore = "#7f1d1d" if p['colpi_rimanenti'] <= 3 else "#78350f"
                html_radar += f"""
                <div style='background:{colore}; padding:12px; margin:8px 0; border-radius:6px; border-left:4px solid #fbbf24;'>
                    <b style='color:#fbbf24;'>ID {p['id']}</b> ({p['data']}): 
                    <span style='color:#fff;'>{p['colpi_trascorsi']} colpi a vuoto</span>, 
                    <b style='color:#ef4444;'>{p['colpi_rimanenti']} rimanenti</b><br>
                    <span style='color:#e2e8f0; font-family:monospace; font-size:1.1em; letter-spacing:1px;'>
                    {'.'.join(f'{n:02d}' for n in p['numeri'])}</span>
                </div>
                """
        else:
            html_radar += """
            <div style='background:#065f46; padding:15px; border-radius:6px; margin-top:15px;'>
            <p style='color:#10b981; margin:0;'>✅ Nessuna formazione pendente (tutte già sfaldate)</p>
            </div>"""
        
        html_radar += "</div>"
        
        # Statistiche
        stats_txt = f"""📊 BACKTEST COMPLETATO ({rw})
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
• Estrazioni analizzate: {stats['totale']}
• Copertura reale: {stats['copertura']}/{stats['totale']}
• Colpo Max rilevato: {colpo_max}° colpo
• Media colpi sfaldamento: {stats['media_colpi']}
• Tempo esecuzione: {stats['tempo_s']}s
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"""
        
        # Tabella sfaldamento
        colpi_list = [v['colpo_sfald'] for v in registro.values() if v['colpo_sfald'] > 0]
        righe_sfald = []
        cum = 0
        for c in range(1, colpo_max + 1):
            n_c = colpi_list.count(c)
            cum += n_c
            pct = round(cum / len(colpi_list) * 100, 1) if colpi_list else 0
            righe_sfald.append({
                "Colpo": f"{c}°",
                "Casi Chiusi": n_c,
                "% Cumulativa": f"{pct}%"
            })
        df_sfald = pd.DataFrame(righe_sfald)
        
        return f"✅ Backtest {rw}: {stats['copertura']}/{stats['totale']}", stats_txt, html_radar, df_sfald
    except Exception as e:
        import traceback
        return f"❌ Errore: {e}\n{traceback.format_exc()[-500:]}", "", "", pd.DataFrame()

def avvia_predittore_incrocio(pred_ruota, pred_id, pred_c22):
    if not HAS_PREDITTOR:
        return "⚠️ predittore.py non presente.", "", pd.DataFrame()
    try:
        from predittore import incrocio_ramco, parse_lista_numeri
        rw = (pred_ruota or "FI").strip().upper()
        manual = parse_lista_numeri(pred_c22)
        res = incrocio_ramco(rw, pred_id, manual or None)
        if not res:
            return "❌ Nessun target disponibile.", "", pd.DataFrame()
        html_out = (
            "<div style='background:#1e293b;padding:15px;"
            "border-radius:10px;border:2px solid #8b5cf6;'>"
            "<h3 style='color:#a78bfa;margin:0 0 10px 0;'>"
            f"🔀 INCROCIO RAMCO × COMBINATORIO - {res['ruota']} · "
            f"Estr. {res['id']} ({res['data']}) · "
            f"Target: {len(res['target'])} numeri "
            f"({res['origine']})</h3>")
        for txt, ok in res['checks']:
            icona = "✅" if ok else "❌"
            colore = "#10b981" if ok else "#64748b"
            html_out += (
                f"<div style='color:{colore};padding:3px 0;'>"
                f"{icona} {txt}</div>")
        html_out += (
            "<div style='margin-top:10px;padding:10px;"
            "border-radius:6px;background:#0f172a;"
            "font-weight:bold;color:#e2e8f0;'>"
            f"PUNTEGGIO CONVERGENZA: {res['punti']}/4 · "
            f"{res['verdetto']}</div></div>")
        return (f"✅ Incrocio {rw}: {res['punti']}/4",
                html_out, pd.DataFrame(res['righe']))
    except Exception as e:
        return f"❌ {e}", "", pd.DataFrame()
        
# =========================================================================
# INTERFACCIA GRADIO
# =========================================================================
def riquadro_ultimo_id():
    """Riquadro in alto: ultima estrazione presente nell'archivio."""
    try:
        _, date, ids = get_liv(0)
        ultimo = max(ids)
        data = datetime.strptime(date[ultimo], "%Y-%m-%d")
        giorni = (datetime.now() - data).days
        colore, nota = ("#166534", "✅ Archivio recente") if giorni <= 3 else (
            "#b45309", f"⚠️ Ultimo dato di {giorni} giorni fa: controlla se mancano estrazioni")
        return (f"<div style='background:{colore};color:#fff;border-radius:10px;padding:14px;text-align:center'>"
                f"<div style='font-size:28px;font-weight:900'>ULTIMO ID UTILE: {ultimo}</div>"
                f"<div style='font-size:18px'>Estrazione del {data:%d/%m/%Y}</div><div>{nota}</div></div>")
    except Exception as e:
        return f"<div style='background:#b00020;color:#fff;padding:14px'>Archivio non disponibile: {_html.escape(str(e))}</div>"


GUIDA = """<style>.principale h2{background:#ffd54f;color:#000!important;border-left:10px solid #b00020;border-radius:6px;padding:10px 14px}
.principale h2 *{color:#000!important}</style>
<div style='border:2px solid #ffd54f;border-radius:8px;padding:10px'><b>Percorso consigliato</b> (schede in giallo):
nella scheda Analisi premi 🔄 AVVIA ANALISI, poi guarda ⭐1 Multi-Livello, ⭐2 Suggerimenti, ⭐3 Consiglio Statistico e ⭐4 la sintesi. In fondo, le schede <b>Algoritmica &amp; Convergenze</b> e <b>Verdetto Finale</b>.</div>"""


def _errore(e):
    """Testo dell'errore con la riga che l'ha causato, così si capisce cosa non va."""
    import traceback
    riga = traceback.format_exc().strip().splitlines()
    return f"❌ {type(e).__name__}: {e}\n\n```\n" + "\n".join(riga[-6:]) + "\n```"


def avvia_algoritmica(ruota):
    try:
        import algoritmica
        return algoritmica.tabella(ruota), algoritmica.report()
    except Exception as e:
        return None, _errore(e)


def avvia_posizioni(ruota, periodo, modo, pos):
    try:
        import posizioni
        pos = [int(p) for p in pos] or [1, 2, 3, 4, 5]
        return posizioni.grafico(ruota, periodo, modo, pos), posizioni.report(ruota, periodo)
    except Exception as e:
        return None, _errore(e)


def avvia_spie(id_in, modo, colpi, periodo):
    try:
        import spie
        from algoritmica import _dati
        ids = _dati()[4]
        tt = None
        if str(id_in or "").strip():
            tt = ids.index(int(float(str(id_in).strip())))
        df, md = spie.tabella_e_report(tt, modo == "Stessa ruota", int(colpi), periodo=periodo)
        if df is None or len(df) == 0:
            return pd.DataFrame({"Info": ["Nessuna spia con occorrenze sufficienti in questa estrazione"]}), md

        def colora(riga):
            v = str(riga.get("Valutazione", ""))
            if v.startswith("🏆"):
                stile = "background-color:#ffd54f;color:#000;font-weight:bold"
            elif v.startswith("⭐"):
                stile = "background-color:#fff3c4;color:#000"
            else:
                stile = ""
            return [stile] * len(riga)
        try:
            return df.style.apply(colora, axis=1), md
        except Exception:
            return df, md
    except Exception as e:
        return pd.DataFrame({"Errore": [str(e)]}), _errore(e)


def avvia_spie_scorrimento(modo, colpi, periodo):
    try:
        import spie
        return spie.report_scorrimento(modo == "Stessa ruota", int(colpi), periodo)
    except Exception as e:
        return _errore(e)


def avvia_vs(ruota, terna_txt, id_in):
    try:
        import vs
        from algoritmica import _dati
        ids = _dati()[4]
        tt = ids.index(int(float(str(id_in).strip()))) if str(id_in or "").strip() else None
        return vs.report(ruota, terna_txt or "", tt)
    except Exception as e:
        return _errore(e)


def avvia_vs_valida():
    try:
        import vs
        return vs.validazione()
    except Exception as e:
        return _errore(e)


def avvia_verdetto_finale(id_in):
    try:
        import algoritmica
        return algoritmica.verdetto(id_in)
    except Exception as e:
        return f"<div style='background:#b00020;color:#fff;padding:14px'>❌ {_html.escape(type(e).__name__ + ': ' + str(e))}</div>", None, _errore(e)


RUOTE_ALG = ["BA", "CA", "FI", "GE", "MI", "NA", "PA", "RO", "TO", "VE", "NZ"]


with gr.Blocks(title="Spaziometria L0-L5 · Dashboard") as demo:
    gr.Markdown("# 🎡 Spaziometria L0 → L5 · Dashboard Completa")
    gr.Markdown("🔴 critico/forte · 🟡 attenzione · 🟢 migliore · "
                "Tutte le sezioni visibili: scorri la pagina.")
    gr.HTML(value=riquadro_ultimo_id)  # ricalcolato a ogni apertura della pagina
    gr.HTML(GUIDA)
    with gr.Tabs():
        with gr.Tab("🧭 Analisi (tutte le sezioni)"):
            with gr.Row():
                ruote_in = gr.Textbox(
                    label="Ruote (es. NA o NA,BA — vuoto=tutte)",
                    placeholder="", scale=2)
                id_in = gr.Textbox(
                    label="ID estrazione (vuoto=ultima)",
                    placeholder="", scale=1)
                id_data_display = gr.Textbox(
                    label="📅 Data di riferimento",
                    interactive=False, scale=2)
                btn = gr.Button("🔄 AVVIA ANALISI", variant="primary", scale=1)
            kpi_txt = gr.Textbox(label="Riepilogo", interactive=False)
            stato_txt = gr.Textbox(label="Stato", interactive=False)

            gr.Markdown("---")
            gr.Markdown("## 🎯 NUMERI USCITI (per evidenziazione nelle TAB)")
            gr.Markdown(
                "Inserisci i numeri realmente usciti nell'estrazione successiva. "
                "I numeri verranno evidenziati in **rosso con sfondo giallo** "
                "nelle varie TAB.")
            with gr.Row():
                ver_draws = gr.Textbox(
                    lines=4,
                    label="Numeri usciti (formato: NA 5 12 23 45 78)",
                    placeholder="NA 5 12 23 45 78\nBA 3 17 41 62 78", scale=3)
                btn_ver = gr.Button(
                    "✅ CARICA NUMERI USCITI", variant="primary", scale=1)
            ver_stato = gr.HTML()

            gr.Markdown("---")
            gr.Markdown("## ⭐1 · 🧬 Multi‑Livello L1‑L5", elem_classes="principale")
            with gr.Row():
                search_nums = gr.Textbox(label="🔍 Numeri da cercare ()", placeholder="", scale=2)
                btn_cerca = gr.Button("🔍 EVIDENZIA NEI LIVELLI L0-L5", variant="primary", scale=1)
            with gr.Row():
                btn_evidenzia_ml = gr.Button("🔍 EVIDENZIA TOP RITARDATARI (PosCl 88-90 + Forza)", variant="primary")
            tab_ml = gr.HTML()
            btn_cerca.click(fn=cerca_nei_livelli, inputs=[ruote_in, id_in, search_nums],outputs=[tab_ml])

            gr.Markdown("## ⭐2 · 🎯 Fase 3 ‑ Suggerimenti", elem_classes="principale")
            with gr.Row():
                btn_ambi_ripetuti = gr.Button(
                    "🔥 TOP AMBI RIPETUTI (convergenze)",
                    variant="secondary", scale=2)
                ver_num_ambi = gr.Number(
                    label="Verifica numero (opzionale)",
                    value=None, precision=0, scale=1,
                    info="Inserisci un numero per evidenziare in VERDE "
                         "gli ambi che lo contengono")
            tab_s = gr.HTML()

            gr.Markdown("---")
            gr.Markdown("## 🧮 3 · Trasformazioni Ciclometriche RAMCO")
            gr.Markdown("Inserisci un numero e visualizza tutte le sue trasformazioni: "
                        "Vertibile, Diametrale, Figura, Cadenza, Decina, Dec.Cab, "
                        "Radicale, Gemello, Primo.")
            with gr.Row():
                tc_numero = gr.Number(label="Numero (1-90)", value=23,
                                      precision=0, scale=1)
                btn_tc = gr.Button("🧮 CALCOLA TRASFORMAZIONI",
                                   variant="primary", scale=1)
            tc_stato = gr.Textbox(label="Stato", interactive=False)
            tab_tc = gr.Dataframe(wrap=True)

            gr.Markdown("---")
            gr.Markdown("## 🛰️ 4 · Sentinelle Post-Estrazione (Famiglia Ciclometrica)")
            gr.Markdown("Quando un numero esce, la sua famiglia (vertibile, diametrale, complementare) entra in ALLARME: la TAB mostra dove si accende nei livelli L0-L5, su quali ruote correlate giocarla e quanto ha reso storicamente.")
            with gr.Row():
                se_ruota = gr.Textbox(label="Ruota origine", value="CA", scale=1)
                se_numero = gr.Number(label="Numero uscito (1-90)", value=15, precision=0, scale=1)
                se_id = gr.Textbox(label="ID estrazione (vuoto=ultima)", placeholder="", scale=1)
                se_fin = gr.Number(label="Finestra backtest", value=60, precision=0, scale=1)
            btn_se = gr.Button("🛰️ AVVIA SENTINELLE", variant="primary")
            se_stato = gr.Textbox(label="Stato", interactive=False)
            se_html = gr.HTML()
            se_df = gr.Dataframe(label="🎯 Schedina Sentinelle (score per ruota)", wrap=True)
            se_bt = gr.Textbox(label="📈 Dettaglio backtest sentinelle", lines=10, interactive=False)
            btn_se.click(fn=avvia_sentinelle, inputs=[se_ruota, se_numero, se_id, se_fin], outputs=[se_stato, se_html, se_df, se_bt])

            gr.Markdown("---")
            gr.Markdown("## 🧭 5 · Verifica Struttura Archivi Paralleli (RAMCO)")
            gr.Markdown("Rileva empiricamente QUALE trasformazione genera L1‑L5 "
                        "(100% = archivio figlio puro; valore basso = archivio 'a completamento').")
            with gr.Row():
                vc_ruota = gr.Textbox(label="Ruota", value="NA", scale=1)
                vc_id = gr.Textbox(label="ID estrazione (vuoto=ultima)", placeholder="", scale=1)
                vc_n = gr.Number(label="Estrazioni da analizzare", value=50, precision=0, scale=1)
                btn_vc = gr.Button("🧭 VERIFICA ARCHIVI", variant="primary", scale=1)
            vc_stato = gr.Textbox(label="Stato", interactive=False)
            tab_vc = gr.Dataframe(wrap=True)

            btn_vc.click(fn=avvia_verifica_coerenza,
                         inputs=[vc_ruota, vc_id, vc_n],
                         outputs=[vc_stato, tab_vc])

            gr.Markdown("---")
            gr.Markdown("## 🔗 6 · Ruote Diametrali e Gemelle (Ritardi Incrociati)")
            gr.Markdown("Calcola il ritardo del numero originale, del suo diametrale "
                        "sulla ruota diametrale, dello stesso numero sulla ruota gemella, "
                        "e del vertibile sulla stessa ruota.")
            with gr.Row():
                ri_ruota = gr.Textbox(label="Ruota", value="NA", scale=1)
                ri_numero = gr.Number(label="Numero (1-90)", value=23,
                                      precision=0, scale=1)
                ri_id = gr.Textbox(label="ID estrazione (vuoto=ultima)",
                                   placeholder="", scale=1)
                btn_ri = gr.Button("🔗 CALCOLA RITARDI INCROCIATI",
                                   variant="primary", scale=1)
            ri_stato = gr.Textbox(label="Stato", interactive=False)
            tab_ri = gr.Dataframe(wrap=True)
            ri_out = gr.Textbox(label="Sintesi", lines=8, interactive=False)

            gr.Markdown("## 🔄 7 · Convergenze (tutte le ruote)")
            tab_conv = gr.Dataframe(wrap=True)

            gr.Markdown("## 📈 8 · Piramide Ritardi Multi‑Ruota + Progressione")
            with gr.Row():
                pir_ruota = gr.Dropdown(
                    choices=["TUTTE"] + RUOTE, value="TUTTE",
                    label="Ruota piramide (TUTTE = multi-ruota)")
                pir_id = gr.Textbox(
                    label="ID estrazione (vuoto=ultima)", placeholder="")
                btn_pir = gr.Button("📈 CALCOLA PIRAMIDE", variant="primary")
            pir_stato = gr.Textbox(label="Stato piramide", interactive=False)
            tab_pir = gr.Dataframe(wrap=True)
            prog_txt = gr.Textbox(
                label="Progressione Fibonacci", interactive=False)

            gr.Markdown("## 📋 9 · Report 🥇")
            report_out = gr.Textbox(
                label="Piano di gioco", lines=22, interactive=False)

            gr.Markdown("## 🌀 10 · Cicli Configurabili")
            with gr.Row():
                cy_ruota = gr.Textbox(label="Ruota cicli", value="NA", scale=1)
                cy_ncicli = gr.Number(
                    label="Cicli (1 ciclo=18 estr.)", value=18,
                    precision=0, scale=1)
                btn_cy = gr.Button(
                    "🌀 AVVIA ANALISI CICLI", variant="primary", scale=1)
            cy_head = gr.Textbox(
                label="Pannello cicli + backtest 3 cicli", lines=5,
                interactive=False)
            tab_cy = gr.HTML()
            with gr.Row():
                tab_cy10 = gr.Dataframe(label="Top 10", wrap=True)
                tab_cyd = gr.Dataframe(label="Decine calde", wrap=True)
            cy_foot = gr.Textbox(
                label="Suggeritore + Capogioco + Correlazione",
                lines=9, interactive=False)

            gr.Markdown("## 📊 11 · Backtest Esiti")
            with gr.Row():
                bt_ruota = gr.Textbox(label="Ruota backtest", value="NA", scale=1)
                bt_n = gr.Number(
                    label="Concorsi da testare", value=20, precision=0, scale=1)
                bt_solo = gr.Checkbox(
                    label="Gioca solo confidenza ALTA", value=True, scale=1)
                btn_bt = gr.Button("📊 AVVIA BACKTEST", variant="primary", scale=1)
            bt_txt = gr.Textbox(label="Stato", interactive=False)
            tab_bt = gr.Dataframe(wrap=True)
            bt_stats = gr.Textbox(
                label="Statistiche Performance", lines=7, interactive=False)

            gr.Markdown("## 🧪 12 · Laboratorio Regole (vs random)")
            with gr.Row():
                lb_ruota = gr.Textbox(
                    label="Ruote laboratorio (vuoto=TUTTE)", value="", scale=1)
                lb_n = gr.Number(
                    label="Concorsi da testare", value=50, precision=0, scale=1)
                btn_lb = gr.Button(
                    "🧪 TESTA REGOLE vs RANDOM", variant="primary", scale=1)
            lb_txt = gr.Textbox(label="Stato", interactive=False)
            tab_lb = gr.Dataframe(wrap=True)

            gr.Markdown("## ⭐3 · 🎯 Consiglio Statistico (consenso pesato)", elem_classes="principale")
            with gr.Row():
                cs_ruota = gr.Textbox(label="Ruota consiglio", value="NA", scale=1)
                cs_id = gr.Textbox(
                    label="ID estrazione (vuoto=ultima)", placeholder="", scale=1)
                btn_cs = gr.Button(
                    "🎯 CALCOLA CONSENSO", variant="primary", scale=1)
            cs_txt = gr.Textbox(label="Stato", interactive=False)
            tab_cs = gr.HTML()
            cs_out = gr.Textbox(
                label="Consiglio statistico", lines=6, interactive=False)

            gr.Markdown("---")
            gr.Markdown("## 🔗 13 · Correlazioni Inter‑Ruota")
            with gr.Row():
                cx_id_corr = gr.Textbox(
                    label="ID estrazione (vuoto=ultima)", placeholder="", scale=1)
                btn_corr = gr.Button(
                    "🔗 CALCOLA CORRELAZIONI", variant="primary", scale=1)
            corr_txt = gr.Textbox(label="Stato", interactive=False)
            plot_corr = gr.Plot(label="Heatmap Correlazioni")
            corr_out = gr.Textbox(label="Sintesi", lines=5, interactive=False)
            with gr.Row():
                tab_gem = gr.Dataframe(label="Top Coppie Gemelle", wrap=True)
                tab_cf = gr.Dataframe(label="Top Coppie Controfase", wrap=True)

            gr.Markdown("---")
            gr.Markdown("## ⚖️ 14 · Pesi e Valutazione Statistica")
            with gr.Row():
                pv_ruota = gr.Textbox(label="Ruota", value="NA", scale=1)
                pv_id = gr.Textbox(
                    label="ID estrazione (vuoto=ultima)", placeholder="", scale=1)
                btn_pv = gr.Button("⚖️ CALCOLA V.S.", variant="primary", scale=1)
            pv_txt = gr.Textbox(label="Stato", interactive=False)
            with gr.Row():
                pv_terna = gr.Textbox(
                    label="Terna analizzata", interactive=False)
                pv_grado = gr.Number(
                    label="Grado", precision=0, interactive=False)
                pv_scomp = gr.Number(
                    label="Scompenso", precision=0, interactive=False)
            plot_vs = gr.Plot(label="V.S. nelle 3 modalità")
            plot_sc = gr.Plot(label="Scompenso Residuo")
            pv_out = gr.Textbox(label="Sintesi", lines=5, interactive=False)

            gr.Markdown("---")
            gr.Markdown("## ⚛️ 15 · Caos Motore Collasso Quantico (7 Livelli)")
            with gr.Row():
                cx_ruota = gr.Textbox(label="Ruota", value="NA", scale=1)
                cx_id = gr.Textbox(
                    label="ID estrazione (vuoto=ultima)", placeholder="", scale=1)
                cx_camp = gr.Number(
                    label="Campioni (2000 default)", value=2000,
                    precision=0, scale=1)
                btn_cx = gr.Button(
                    "⚛️ AVVIA COLLASSO", variant="primary", scale=1)
            cx_txt = gr.Textbox(label="Stato", interactive=False)
            plot_imb = gr.Plot(label="Imbuto Quantico (scala log)")
            tab_top_cx = gr.Dataframe(
                label="Top 10 Terne Candidate", wrap=True)
            tab_pct = gr.Dataframe(
                label="Percentuali per Livello", wrap=True)
            cx_out = gr.Textbox(label="Sintesi", lines=6, interactive=False)

            gr.Markdown("---")
            gr.Markdown(
                "## ⭐4 · 🏆 Sintesi Globale — Verdetto Finale 3 Opzioni", elem_classes="principale")
            with gr.Row():
                syn_id = gr.Textbox(
                    label="ID estrazione (vuoto=ultima)", placeholder="", scale=2)
                btn_syn = gr.Button(
                    "🏆 AVVIA SINTESI GLOBALE", variant="primary", scale=1)
            syn_stato = gr.Textbox(label="Stato", interactive=False)
            gr.Markdown("### 📋 Le 3 Opzioni di Gioco")
            tab_opzioni = gr.Dataframe(wrap=True)
            gr.Markdown("### 📡 Confronto Radar Multi-Metodo")
            plot_radar = gr.Plot()
            gr.Markdown("### 📜 Verdetto Completo")
            verdetto_txt = gr.Textbox(
                label="Report dettagliato", lines=45, interactive=False)
            gr.Markdown("### 📊 Classifica Globale Ruote")
            plot_rank = gr.Plot()
            tab_ranking = gr.Dataframe(wrap=True)

            gr.Markdown("---")
            gr.Markdown(
                "## 🎯 17 · Analisi Finale Costruttiva + Radar Radiale Energetico")
            gr.Markdown(
                "📌 **Analisi automatica** di tutte le TAB con condizioni "
                "analitiche per Ambata, Ambo, Terno, **più il nuovo Radar "
                "Radiale con Filo d'Arianna Rosso e specificità cromatiche**.")
            with gr.Row():
                af_ruote = gr.Textbox(
                    label="Ruote da analizzare (vuoto=TUTTE)",
                    value="TUTTE", scale=2)
                af_id = gr.Textbox(
                    label="ID estrazione (vuoto=ultima)", placeholder="", scale=1)
                btn_af = gr.Button(
                    "🎯 AVVIA ANALISI FINALE + RADAR", variant="primary", scale=1)
            af_sintesi = gr.Textbox(
                label="Sintesi testuale", lines=15, interactive=False)
            af_html = gr.HTML(label="Verdetto visuale")
            af_radar_plot = gr.Plot(
                label="🎯 Radar Pendenze Energetico "
                      "(r=25,45,65,85 | Bordo Verde | Imminenti Bianchi)")

            gr.Markdown("---")
            gr.Markdown(
                "## 🔬 18 · Analisi Armonica e Stocastica (6 Grafici)")
            gr.Markdown("FFT + Oscillatore + Browniano · Griglia 3×2")
            with gr.Row():
                ah_ruota = gr.Textbox(label="Ruota", value="NA", scale=1)
                ah_id = gr.Textbox(
                    label="ID estrazione (vuoto=ultima)", placeholder="", scale=1)
                ah_numero = gr.Number(
                    label="Numero da analizzare (1-90)", value=90,
                    precision=0, scale=1)
                btn_ah = gr.Button(
                    "🔬 AVVIA ANALISI AVANZATA", variant="primary", scale=1)
            ah_stato = gr.Textbox(label="Stato", interactive=False)
            tab_fft = gr.Dataframe(
                label="Top Numeri con Cicli Dominanti (FFT)", wrap=True)
            gr.Markdown("### 📊 Visualizzazioni Grafiche (6 pannelli)")
            with gr.Row():
                plot_segnale = gr.Plot(label="1. Segnale nel Tempo")
                plot_spettro = gr.Plot(label="2. Spettro di Ampiezza (FFT)")
            with gr.Row():
                plot_angolo = gr.Plot(label="3. Angolo del Pendolo")
                plot_velocita = gr.Plot(label="4. Velocità Angolare")
            with gr.Row():
                plot_browniano = gr.Plot(label="5. Processo Browniano")
                plot_istogramma = gr.Plot(label="6. Istogramma")
            ah_info = gr.Textbox(
                label="📋 Sintesi Analisi", lines=12, interactive=False)

                 
            gr.Markdown("---")
            gr.Markdown("## 🎰 19 · Predittore Combinatorio (C66→C22 Diff=0)")
            gr.Markdown("**ID estrazione**: lascia VUOTO per l'ultima, oppure inserisci un ID storico (es. 10911) per la VERIFICA: l'analisi userà solo dati fino a quell'ID, replicando lo script standalone.")
            with gr.Row():
                pred_ruota = gr.Textbox(label="Ruota", value="", scale=1)
                pred_id = gr.Textbox(label="ID estrazione (vuoto=ultima)", placeholder="es. ", scale=1)
                pred_data_display = gr.Textbox(label="📅 Data di riferimento", interactive=False, scale=2)
                pred_target = gr.Number(label="Classe Target", value=22, precision=0, scale=1)
            with gr.Row():
                pred_range = gr.Number(label="Estrazioni backtest", value=20, precision=0, scale=1)
                pred_bt = gr.Number(label="Campioni C66 (300 web / 2000 locale)", value=300, precision=0, scale=1)
                pred_tgt = gr.Number(label="Campioni C22 (600 web / 4000 locale)", value=600, precision=0, scale=1)
            with gr.Row():
                btn_pred_oggi = gr.Button("🎯 PREVISIONE OGGI (veloce)", variant="primary", scale=1)
                btn_pred_full = gr.Button("📊 BACKTEST + RADAR PENDENZE", variant="primary", scale=2)
            gr.Markdown("### 🔀 Incrocio RAMCO × Combinatorio")
            gr.Markdown("Verifica automatica: quanti numeri della C22 sono confermati da FT%, Suggerimenti, Convergenze L5 e Consiglio Statistico.")
            with gr.Row():
                pred_c22 = gr.Textbox(label="C22 manuale (vuoto = usa C22 auto)", placeholder="es. 02.10.14.15.16.18...", scale=3)
                btn_pred_x = gr.Button("🔀 AVVIA INCROCIO RAMCO", variant="primary", scale=1)
            pred_x_stato = gr.Textbox(label="Stato incrocio", interactive=False)
            pred_x_html = gr.HTML()
            pred_x_df = gr.Dataframe(label="🔬 Dettaglio numeri C22 × RAMCO", wrap=True)
            btn_pred_s = gr.Button("🔽 RIDUZIONE A SCALARE (C22 → 18 → 15 → 10 → 6 → 5 numeri)", variant="primary")
            pred_s_md = gr.Markdown()
            btn_pred_s.click(fn=avvia_cascata, inputs=[pred_ruota, pred_id], outputs=[pred_s_md])
            pred_stato = gr.Textbox(label="Stato", interactive=False)
            pred_html = gr.HTML()
            pred_df_c66 = gr.Dataframe(label="Top 5 C66 Candidate Oggi", wrap=True)
            pred_log = gr.Textbox(label="📜 Log Backtest riga-per-riga", lines=14, interactive=False)
            pred_stats = gr.Textbox(label="📊 Statistiche + Mappatura Estratti", lines=6, interactive=False)
            pred_radar_html = gr.HTML()
            pred_df_sfald = gr.Dataframe(label="📈 Sfaldamento Progressivo", wrap=True)
            btn_pred_x.click(fn=avvia_predittore_incrocio, inputs=[pred_ruota, pred_id, pred_c22], outputs=[pred_x_stato, pred_x_html, pred_x_df])
            pred_id.change(fn=aggiorna_data_id, inputs=[pred_id], outputs=[pred_data_display])
            btn_pred_oggi.click(fn=avvia_predittore_oggi, inputs=[pred_ruota, pred_id, pred_target], outputs=[pred_stato, pred_html, pred_df_c66])
            btn_pred_full.click(fn=avvia_predittore_full, inputs=[pred_ruota, pred_id, pred_range, pred_target, pred_bt, pred_tgt], outputs=[pred_stato, pred_html, pred_log, pred_stats, pred_radar_html, pred_df_sfald])

            gr.Markdown("---")
            gr.Markdown("## 📐 20 · Geometria Ciclotometrica RAMCO PURA")
            gr.Markdown(
                "Motore geometrico dedicato al 100% agli studi di **Raimondo C. (RAMCO)**. "
                "**NON cabala, NON statistica**: solo geometria euclidea del cerchio di 90 numeri. "
                "Calcola **Punto di Fuga** (intersezione delle corde), **Baricentri**, **Diametrali**, "
                "**Triangoli/Enneagoni ruotati** — le vere SPIE ciclometriche."
            )
    
            with gr.Tab("🎯 Punto di Fuga (2 ambi)"):
                gr.Markdown(
                    "Inserisci due ambi di ruote diverse (o stessa ruota). "
                    "Il motore traccia le corde sul cerchio e trova il **punto esatto di intersezione** "
                    "(il Punto di Fuga di Ramco), che è la spia principale."
                )
                with gr.Row():
                    geo_r1 = gr.Textbox(label="Ruota Ambo 1", value="RO", scale=1)
                    geo_a1 = gr.Textbox(label="Ambo 1 (es. 12 45)", value="12 45", scale=2)
                    geo_r2 = gr.Textbox(label="Ruota Ambo 2", value="BA", scale=1)
                    geo_a2 = gr.Textbox(label="Ambo 2 (es. 23 78)", value="23 78", scale=2)
                    btn_geo = gr.Button("📐 CALCOLA PUNTO DI FUGA", variant="primary", scale=1)
        
                geo_stato = gr.Textbox(label="Stato", interactive=False)
                tab_geo = gr.Dataframe(label="🎯 Spie Ciclotometriche", wrap=True)
                geo_out = gr.Textbox(label="Sintesi e Consiglio di Gioco", lines=10, interactive=False)
        
                btn_geo.click(
                    fn=avvia_geometria_ramco_pura,
                    inputs=[geo_r1, geo_a1, geo_r2, geo_a2],
                    outputs=[geo_stato, tab_geo, geo_out]
                )
    
            with gr.Tab("🔮 Spie da Cinquina (5 numeri)"):
                gr.Markdown(
                    "Inserisci i 5 numeri di un'estrazione. Il motore genera **tutte le spie** "
                    "(diametrali, triangoli ruotati, punto di fuga tra 1°-2° e 4°-5°, baricentri). "
                    "Opzionale: aggiungi i Top 10 ritardatari per verificare la **coerenza geometrica**."
                )
                with gr.Row():
                    spi_r = gr.Textbox(label="Ruota", value="NA", scale=1)
                    spi_cinq = gr.Textbox(
                        label="Cinquina (es. 5 12 23 45 78)", 
                        value="5 12 23 45 78", scale=3
                    )
                    spi_rit = gr.Textbox(
                        label="Top 10 Ritardatari (opzionale, es. 89 53 60...)", 
                        placeholder="89 53 60 55 77 90 49 51 40 16",
                        scale=3
                    )
                    btn_spi = gr.Button("🔮 GENERA SPIE", variant="primary", scale=1)
        
                spi_stato = gr.Textbox(label="Stato", interactive=False)
                tab_spi = gr.Dataframe(label="🔮 Spie Ciclotometriche Complete", wrap=True)
                spi_out = gr.Textbox(label="Sintesi e Verdetto", lines=10, interactive=False)
        
                btn_spi.click(
                    fn=avvia_spie_da_cinquina,
                    inputs=[spi_r, spi_cinq, spi_rit],
                    outputs=[spi_stato, tab_spi, spi_out]
                )
            gr.Markdown("---")
            gr.Markdown("## 🚀 21 · SUPER BACKTEST COMPARATIVO")
            gr.Markdown(
                "Il banco di prova definitivo. Confronta l'Hit Rate e il ROI teorico della **Geometria RAMCO** "
                "contro il **Combinatorio C66→C22**, includendo sempre una **Baseline Random** per verificare "
                "se il metodo possiede un vero 'edge' statistico o se è solo rumore. "
                "*Nota: Il ROI è calcolato ipotizzando la giocata dei Top 5 numeri puri come Estratto singolo (payout 11.23x).*"
            )
    
            with gr.Row():
                sb_ruota = gr.Dropdown(choices=RUOTE, value="NA", label="Ruota da testare", scale=1)
                sb_n_estrazioni = gr.Number(label="N° Estrazioni Storiche", value=100, precision=0, scale=1)
                sb_colpi_max = gr.Number(label="Max Colpi per previsione", value=3, precision=0, scale=1)
                sb_metodo = gr.Dropdown(
                    choices=["RAMCO", "COMBINATORIO", "CONFRONTO"], 
                    value="CONFRONTO", 
                    label="Motore di Test", 
                    scale=1
                )
                btn_sb = gr.Button("🚀 AVVIA SUPER BACKTEST", variant="primary", scale=1)
    
            sb_stato = gr.Textbox(label="Stato", interactive=False)
            sb_sintesi = gr.Textbox(label="📊 Sintesi Analitica (ROI, Hit Rate, Edge vs Random)", lines=12, interactive=False)
    
            with gr.Row():
                sb_tab_ris = gr.Dataframe(label="🏆 Tabella Comparativa Prestazioni", wrap=True)
                sb_tab_det = gr.Dataframe(label="📜 Log Dettagliato (Ultime 50 previsioni)", wrap=True)
    
            btn_sb.click(
                fn=avvia_super_backtest,
                inputs=[sb_ruota, sb_n_estrazioni, sb_colpi_max, sb_metodo],
                outputs=[sb_stato, sb_sintesi, sb_tab_ris, sb_tab_det]
            )

            # ================= WIRING =================
            btn.click(
                fn=aggiorna,
                inputs=[ruote_in, id_in],
                outputs=[kpi_txt, tab_ml, tab_s, tab_conv,
                         prog_txt, stato_txt, report_out])
            id_in.change(
                fn=aggiorna_data_id,
                inputs=[id_in],
                outputs=[id_data_display])
            btn_evidenzia_ml.click(
                fn=evidenzia_top_ml,
                inputs=[ruote_in, id_in],
                outputs=[tab_ml])
            btn_ambi_ripetuti.click(
                fn=evidenzia_ambi_ripetuti,
                inputs=[ruote_in, id_in, ver_num_ambi],
                outputs=[tab_s])
            btn_ver.click(
                fn=aggiorna_numeri_usciti,
                inputs=[ver_draws],
                outputs=[ver_stato])
            btn_pir.click(
                fn=avvia_piramide,
                inputs=[pir_ruota, pir_id],
                outputs=[pir_stato, tab_pir])
            btn_cy.click(
                fn=avvia_cicli,
                inputs=[cy_ruota, cy_ncicli],
                outputs=[cy_head, tab_cy, tab_cy10, tab_cyd, cy_foot])
            btn_bt.click(
                fn=avvia_backtest,
                inputs=[bt_ruota, bt_n, bt_solo],
                outputs=[bt_txt, tab_bt, bt_stats])
            btn_lb.click(
                fn=avvia_laboratorio,
                inputs=[lb_ruota, lb_n],
                outputs=[lb_txt, tab_lb])
            btn_cs.click(
                fn=avvia_consiglio,
                inputs=[cs_ruota, cs_id],
                outputs=[cs_txt, tab_cs, cs_out])
            btn_corr.click(
                fn=avvia_correlazioni,
                inputs=[cx_id_corr],
                outputs=[corr_txt, plot_corr, tab_gem, tab_cf, corr_out])
            btn_pv.click(
                fn=avvia_pesi,
                inputs=[pv_ruota, pv_id],
                outputs=[pv_txt, plot_vs, plot_sc, pv_terna,
                         pv_grado, pv_scomp, pv_out])
            btn_cx.click(
                fn=avvia_caos,
                inputs=[cx_ruota, cx_id, cx_camp],
                outputs=[cx_txt, plot_imb, tab_top_cx, tab_pct, cx_out])
            btn_syn.click(
                fn=avvia_sintesi_globale,
                inputs=[syn_id],
                outputs=[syn_stato, verdetto_txt, tab_opzioni,
                         tab_ranking, plot_radar, plot_rank])
            btn_af.click(
                fn=avvia_analisi_finale,
                inputs=[af_ruote, af_id],
                outputs=[af_sintesi, af_html, af_radar_plot])
            btn_ah.click(
                fn=avvia_analisi_armonica,
                inputs=[ah_ruota, ah_id, ah_numero],
                outputs=[ah_stato, tab_fft, plot_segnale, plot_spettro,
                         plot_angolo, plot_velocita,
                         plot_browniano, plot_istogramma, ah_info])
            btn_tc.click(fn=avvia_trasformazioni_ciclometriche,
                         inputs=[tc_numero],
                         outputs=[tc_stato, tab_tc])
            btn_ri.click(fn=avvia_ruote_incrociate,
                         inputs=[ri_ruota, ri_numero, ri_id],
                         outputs=[ri_stato, tab_ri, ri_out])

            with gr.Accordion("🖥️ Servizio GPU (ZeroGPU)", open=False):
                gr.Button("🧪 Test GPU").click(
                    fn=test_gpu, inputs=[],
                    outputs=[gr.Textbox(interactive=False)])
            with gr.Accordion("🧪 Debug calibrazione", open=False):
                gr.Button("🔧 Genera debug").click(
                    fn=debug_calibrazione, inputs=[],
                    outputs=[gr.Textbox(lines=14, interactive=False)])


        with gr.Tab("🔬 Algoritmica & Convergenze"):
            gr.Markdown("""## 🔬 Progetto Algoritmica & Convergenze
**Idea:** più metodi "votano" insieme. Ogni metodo dà a ogni numero un punteggio da 0 a 1; un numero ha **convergenza** quando più famiglie indipendenti lo mettono nel 20% superiore.

- **Famiglie:** ritardo, frequenza, attesa relativa, ciclotecnica (somme, differenze, vertibili, diametrali), cross-ruote.
- **Un voto per famiglia:** i segnali molto correlati (oltre 0,7) vengono uniti, altrimenti si conterebbe due volte la stessa informazione.
- **Pesi adattivi:** si aggiornano in base ai risultati passati, mai usando il futuro.
- **Validazione walk-forward:** i risultati sono confrontati con la probabilità teorica di un'ambata su ruota fissa (5/90 = 5,56%).""")
            with gr.Row():
                alg_ruota = gr.Dropdown(choices=RUOTE_ALG, value="BA", label="Ruota")
                alg_btn = gr.Button("🔬 CALCOLA CONVERGENZA", variant="primary")
            alg_tab = gr.Dataframe(label="Primi 15 numeri della ruota", interactive=False)
            alg_rep = gr.Markdown()
            alg_btn.click(fn=avvia_algoritmica, inputs=[alg_ruota], outputs=[alg_tab, alg_rep])
        with gr.Tab("📊 Frequenza per posizione"):
            gr.Markdown("""## 📊 Frequenza per posizione ordinata
Ogni estrazione di una ruota (5 numeri su 90) viene ordinata dal più piccolo al più grande. Il grafico conta quante volte ogni numero compare come 1º, 2º... 5º e lo confronta con la teoria (linee tratteggiate). In modalità **Delta** vedi lo scarto reale − teoria. Sotto il grafico, il test statistico dice se gli scarti superano il caso.""")
            with gr.Row():
                po_ruota = gr.Dropdown(choices=["Tutte le ruote"] + RUOTE_ALG, value="Tutte le ruote", label="Ruota")
                po_per = gr.Dropdown(choices=["Tutto l'archivio", "Ultime 3000", "Ultime 1000", "Ultime 300"], value="Ultime 3000", label="Periodo")
                po_modo = gr.Radio(choices=["Assoluto", "Delta (reale − teoria)"], value="Assoluto", label="Modalità")
            po_pos = gr.CheckboxGroup(choices=["1", "2", "3", "4", "5"], value=["1", "2", "3", "4", "5"], label="Posizioni mostrate")
            po_btn = gr.Button("📊 MOSTRA GRAFICO E TEST", variant="primary")
            po_fig = gr.Plot()
            po_rep = gr.Markdown()
            po_btn.click(fn=avvia_posizioni, inputs=[po_ruota, po_per, po_modo, po_pos], outputs=[po_fig, po_rep])
        with gr.Tab("🔭 Spie (numero → numero successivo)"):
            gr.Markdown("""## 🔭 Spie: quale numero esce dopo quale
Quando un numero (**spia**) esce su una ruota, si guarda quale numero lo segue più spesso nelle estrazioni successive e se lo scarto dal caso è reale. Le coppie sono confrontate con la frequenza **propria** del numero che segue. Le spie migliori sono evidenziate in giallo (🏆 la migliore, ⭐ le altre determinanti). Il test finale sceglie le spie sul 75% più vecchio dei dati e le prova sul resto, mai usato per sceglierle.""")
            with gr.Row():
                sp_id = gr.Textbox(label="ID estrazione (vuoto = ultima)", placeholder="es. 10950", scale=2)
                sp_modo = gr.Radio(choices=["Stessa ruota", "Qualsiasi ruota"], value="Stessa ruota", label="Il numero successivo può uscire su")
                sp_colpi = gr.Dropdown(choices=["1", "2", "3"], value="1", label="Entro quanti colpi")
                sp_per = gr.Dropdown(choices=["Dal 2005 (tutte le 11 ruote)", "Tutto l'archivio (10 ruote, senza Nazionale)", "Ultime 3000", "Ultime 1000"],
                                     value="Tutto l'archivio (10 ruote, senza Nazionale)", label="Periodo analizzato")
            sp_btn = gr.Button("🔭 CALCOLA SPIE", variant="primary")
            sp_bt = gr.Button("🧪 VERIFICA A SCORRIMENTO (la scelta rifatta sul solo passato, per molte estrazioni)")
            sp_bt_rep = gr.Markdown()
            sp_bt.click(fn=avvia_spie_scorrimento, inputs=[sp_modo, sp_colpi, sp_per], outputs=[sp_bt_rep])
            sp_rep = gr.Markdown()
            sp_tab = gr.Dataframe(label="Spie uscite nell'estrazione scelta e numeri che le seguono più spesso", interactive=False)
            sp_btn.click(fn=avvia_spie, inputs=[sp_id, sp_modo, sp_colpi, sp_per], outputs=[sp_tab, sp_rep])
        with gr.Tab("⚖️ V.S. (Pesi e Valutazione)"):
            gr.Markdown("""## ⚖️ V.S. - Valutazione Statistica (modalità lineare)
Dal programma ICQ Predittore: **V.S. = −(pesi singoli + peso gruppo) + (intervalli spaziali + temporali) + ripetizioni eventi**, con aggiustamento per i blocchi coperti dal terzo numero. Inserisci una terna (es. 16 32 63) oppure lascia vuoto per vedere le 5 con V.S. più basso. L'ID permette di calcolare solo con i dati fino a quell'estrazione.""")
            with gr.Row():
                vs_ruota = gr.Dropdown(choices=RUOTE_ALG[:-1], value="BA", label="Ruota")
                vs_terna = gr.Textbox(label="Terna (3 numeri, opzionale)", placeholder="es. 16 32 63")
                vs_id = gr.Textbox(label="ID estrazione (vuoto = ultima)")
            with gr.Row():
                vs_b1 = gr.Button("⚖️ CALCOLA V.S.", variant="primary")
                vs_b2 = gr.Button("🧪 VERIFICA SUL PASSATO")
            vs_out = gr.Markdown()
            vs_b1.click(fn=avvia_vs, inputs=[vs_ruota, vs_terna, vs_id], outputs=[vs_out])
            vs_b2.click(fn=avvia_vs_valida, inputs=[], outputs=[vs_out])
        with gr.Tab("🏆 Verdetto Finale"):
            gr.Markdown("## 🏆 Verdetto finale\nUnisce la convergenza algoritmica e il Consiglio Statistico su tutte le ruote: indica due numeri e le due ruote in cui insieme risultano più forti. Il calcolo richiede alcuni secondi.")
            with gr.Row():
                fin_id = gr.Textbox(label="ID estrazione in corso (vuoto = ultima)", placeholder="es. 10950", scale=2)
                fin_btn = gr.Button("🏆 CALCOLA VERDETTO FINALE", variant="primary", scale=3)
            gr.Markdown("Con un ID passato il calcolo usa **solo i dati fino a quell'estrazione** e, sotto, mostra cosa è uscito nei colpi successivi: serve per verificare.")
            fin_html = gr.HTML()
            fin_tab = gr.Dataframe(label="Primi 10 numeri in assoluto", interactive=False)
            fin_ver = gr.Markdown()
            fin_btn.click(fn=avvia_verdetto_finale, inputs=[fin_id], outputs=[fin_html, fin_tab, fin_ver])


if __name__ == "__main__":
    demo.launch()
