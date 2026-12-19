# ==========================================================================================
#   PREDITTORE COMBINATORIO v13.2 - MASTER ARCHITECT WEB (TUTTI I FIX INTEGRATI)
#   Fix Ghost Gap (RS reale) | Sfaldamento Illimitato | Tolleranza Diff<=3
#   33 Fissi Inviolabili | Swap Optimizer | Radar Pendenze | Incrocio RAMCO
# ==========================================================================================
import numpy as np
import random
import zlib
import time

try:
    from engine import get_liv, RUOTE
    HAS_ENGINE = True
except Exception:
    HAS_ENGINE = False
    RUOTE = ["BA", "CA", "FI", "GE", "MI", "NA", "PA", "RO", "TO", "VE", "NZ"]


# ------------------------------------------------------------------------------------------
# 1. CONFIGURAZIONE (tutte le manopole del v13.0)
# ------------------------------------------------------------------------------------------
def _fissa_seme(chiave):
    """Stessi dati e parametri = stesso risultato."""
    s = zlib.crc32(chiave.encode())
    random.seed(s)
    np.random.seed(s)


class Config:
    CLASSE_TARGET    = 22      # Classe finale (22, 18, 15, 10, 6)
    RANGE_BACKTEST   = 20      # Default web (locale puoi mettere 100)
    COMB_BT          = 300     # Campioni C66 per estrazione (web); locale: 2000
    COMB_TARGET_TEST = 600     # Tentativi C_target (web); locale: 4000
    COMB_OGGI        = 3000    # C66 per analisi odierna; locale: 15000
    COMB_OGGI_TARGET = 6000    # C_target per analisi odierna; locale: 30000
    SORTE            = 2       # 2 = Ambo
    FISSI_BASE1 = [1, 4, 9, 11, 13, 16, 17, 23, 24, 25, 26, 30, 36, 38, 40, 42, 49, 55,
                   58, 59, 61, 67, 68, 73, 77, 81, 83, 85, 86, 87, 88, 89, 90]
    assert len(FISSI_BASE1) == 33, "La base fissi deve contenere 33 numeri!"

# Tolleranza: se Diff=0 puro non esiste (ruote giovani), accetta quasi-sincronia
DIFF_TOLLERANZA = 3


# ------------------------------------------------------------------------------------------
# 2. ARCHIVIO NUMPY + RISOLUZIONE ID
# ------------------------------------------------------------------------------------------
_cache_arch = {}


try:
    import engine as _engine
    _engine.HOOK_AGGIORNAMENTO.append(lambda: _cache_arch.clear())
except Exception:
    pass


def get_archivio_numpy(ruota="FI"):
    if HAS_ENGINE:
        get_liv(0)  # se l'archivio è cambiato, svuota _cache_arch
    if ruota in _cache_arch:
        return _cache_arch[ruota]
    if not HAS_ENGINE:
        raise RuntimeError("engine.py non disponibile: impossibile caricare l'archivio.")
    nums, dates, ids = get_liv(0)
    ids_sorted = sorted(ids)
    N = len(ids_sorted)
    archivio = np.zeros((N, 90), dtype=np.uint8)
    id_to_idx = {}
    for idx, id_e in enumerate(ids_sorted):
        id_to_idx[id_e] = idx
        for p in range(1, 6):
            n = nums.get((id_e, ruota, p), 0)
            if 1 <= n <= 90:
                archivio[idx, n - 1] = 1
    out = (archivio, ids_sorted, id_to_idx, dates)
    _cache_arch[ruota] = out
    return out


def resolve_t(ids_sorted, id_to_idx, id_e):
    """ID vuoto/None = ultima estrazione. ID inesistente = clamp alla più vicina precedente."""
    N = len(ids_sorted)
    if id_e is None or str(id_e).strip() == "":
        return N - 1
    try:
        v = int(id_e)
    except Exception:
        return N - 1
    if v in id_to_idx:
        return id_to_idx[v]
    if v < ids_sorted[0]:
        return 0
    lo, hi = 0, N - 1
    while lo < hi:
        mid = (lo + hi + 1) // 2
        if ids_sorted[mid] <= v:
            lo = mid
        else:
            hi = mid - 1
    return lo


# ------------------------------------------------------------------------------------------
# 3. STATISTICHE (RA, RS, Diff, Freq) - FIX GHOST GAP
#    RS = solo gap tra uscite REALI, mai dall'inizio archivio.
# ------------------------------------------------------------------------------------------
def stat_formazione(combo_0, sub_arch, t_fine, sorte=2):
    ind = np.zeros(90, dtype=np.uint8)
    ind[list(combo_0)] = 1
    counts = sub_arch.dot(ind)
    win = np.where(counts >= sorte)[0]
    if len(win) == 0:
        return t_fine, t_fine, 0, 0
    ra = int((t_fine - 1) - win[-1])
    if len(win) >= 2:
        rs = int(np.max(np.diff(win) - 1))
    else:
        rs = 0
    rs = max(rs, ra)
    return ra, rs, rs - ra, len(win)


def stat_singolo(num_0, sub_arch, t_fine, debug_group=None):
    """
    Calcola RA, RS (massimo), RS medio, FT% e frequenza.
    Restituisce 5 valori: (ra, rs_max, rs_medio, ft, freq)
    """
    CICLO_TEORICO = 18  # Estrazioni medie tra un'uscita attesa

    col = sub_arch[:, num_0]
    idx = np.where(col == 1)[0]

    if len(idx) == 0:
        # Mai uscito
        ra = t_fine
        rs_max = t_fine
        rs_medio = t_fine
        ft = 0.0
    else:
        # Ritardo assoluto (dall'ultima uscita)
        ra = int((t_fine - 1) - idx[-1])

        # Ritardo massimo tra due uscite (RS massimo)
        if len(idx) >= 2:
            intervalli = np.diff(idx) - 1
            rs_max = int(np.max(intervalli))
        else:
            # Se uscito una sola volta, il ritardo storico è quello dall'inizio archivio
            rs_max = int(idx[0])

        # Ritardo medio tra uscite
        if len(idx) >= 2:
            intervalli = np.diff(idx) - 1
            rs_medio = float(np.mean(intervalli))
        else:
            rs_medio = 0.0

        # FT% (Fattore di Tensione) = RA / ciclo teorico * 100
        ft = round((ra / CICLO_TEORICO) * 100, 1) if ra > 0 else 0.0

    # Forza RS ad essere almeno quanto RA (per sincronismo reale)
    rs_max = max(rs_max, ra)

    # ✅ Aggiunge il debug solo se il numero è nel gruppo di interesse
    if debug_group is not None and num_0 in debug_group:
        print(f"DEBUG - Num: {num_0+1:02d}, RA: {ra}, RS Max: {rs_max}, "
              f"RS Medio: {rs_medio:.1f}, FT%: {ft}, Uscite: {len(idx)}")

    return ra, rs_max, rs_medio, ft, len(idx)


# ------------------------------------------------------------------------------------------
# 4. MOTORE C66 (33 FISSI + 33 DINAMICI, Swap Optimizer)
# ------------------------------------------------------------------------------------------
def genera_c66_strict_fissi(sub_arch, t_fine, n_trials=None):
    n_trials = n_trials or Config.COMB_BT
    fissi_0 = [n - 1 for n in Config.FISSI_BASE1]
    pool_din = [n for n in range(90) if n not in fissi_0]
    bari_66 = 66 * 44.5
    valide = []
    best_fb = None
    best_fb_sc = (999999, -1, -1, 999999, 999999)

    for _ in range(n_trials):
        din = np.random.choice(pool_din, 33, replace=False)
        combo = sorted(fissi_0 + list(din))
        ra, rs, diff, freq = stat_formazione(combo, sub_arch, t_fine, Config.SORTE)
        dev = abs(sum(combo) - bari_66)
        sc = (diff, -ra, -freq, rs, dev)
        if diff == 0:
            valide.append((sc, combo, ra, rs, freq))
        elif sc < best_fb_sc:
            best_fb_sc = sc
            best_fb = (sc, combo, ra, rs, freq)

    if not valide and best_fb is not None:
        curr = set(n for n in best_fb[1] if n not in fissi_0)
        disp = [n for n in pool_din if n not in curr]
        curr_diff = best_fb_sc[0]
        for _ in range(1500):
            out_d = random.choice(list(curr))
            in_d = random.choice(disp)
            cand = (curr - {out_d}) | {in_d}
            combo = sorted(fissi_0 + list(cand))
            ra, rs, diff, freq = stat_formazione(combo, sub_arch, t_fine, Config.SORTE)
            if diff == 0:
                sc = (0, -ra, -freq, rs, abs(sum(combo) - bari_66))
                valide.append((sc, combo, ra, rs, freq))
                break
            if diff <= curr_diff or random.random() < 0.10:
                curr = cand
                disp = [n for n in pool_din if n not in cand]
                curr_diff = diff

    valide.sort(key=lambda x: x[0])
    return valide if valide else [best_fb]


# ------------------------------------------------------------------------------------------
# 5. RIDUZIONE C_TARGET - DIFF 0 PURO o TOLLERATO (<=3)
# ------------------------------------------------------------------------------------------
DIFF_TOLLERANZA = 3  # quasi-sincronismo accettato se Diff=0 impossibile

def trova_target_diff0(c66_pools, sub_arch, t_fine, k=None, n_trials=None):
    k = k or Config.CLASSE_TARGET
    n_trials = n_trials or Config.COMB_TARGET_TEST
    bari = k * 44.5

    if c66_pools and not isinstance(c66_pools[0], (list, np.ndarray)):
        pools = [c66_pools]
    else:
        pools = c66_pools[:5]

    cand0 = []
    cand_tol = []

    def _accetta(curr_list, ra, rs, diff, freq, ra_sing):
        warm = sum(1 for n in curr_list if ra_sing[int(n)] <= 9)
        voce = ((diff, -ra, -freq, rs, abs(sum(curr_list) - bari), -warm),
                sorted(int(x) for x in curr_list), ra, rs, freq)
        if diff == 0:
            cand0.append(voce)
        elif diff <= DIFF_TOLLERANZA:
            cand_tol.append(voce)

    for c_madre in pools:
        cm = np.array(c_madre, dtype=np.int32)
        # stat_singolo restituisce (ra, rs_max, rs_medio, ft, freq) -> prendiamo solo ra [0]
        ra_sing = {n: stat_singolo(int(n), sub_arch, t_fine)[0] for n in c_madre}

        # 1) COLD START: top-k numeri più ritardatari + 7 partenze casuali
        freddi = sorted(c_madre, key=lambda n: -ra_sing[n])[:k]
        partenze = [set(freddi)]
        for _ in range(7):
            partenze.append(set(np.random.choice(cm, k, replace=False)))

        for start in partenze:
            curr = set(start)
            ra, rs, diff, freq = stat_formazione(
                list(curr), sub_arch, t_fine, Config.SORTE)
            for _ in range(400):
                if diff <= DIFF_TOLLERANZA:
                    _accetta(list(curr), ra, rs, diff, freq, ra_sing)
                    if diff == 0:
                        break
                out_n = random.choice(list(curr))
                restanti = [n for n in c_madre if n not in curr]
                if not restanti:
                    break
                in_n = random.choice(restanti)
                trial = (curr - {out_n}) | {in_n}
                t_ra, t_rs, t_diff, t_freq = stat_formazione(
                    list(trial), sub_arch, t_fine, Config.SORTE)
                if t_diff <= diff or random.random() < 0.12:
                    curr = trial
                    diff, ra, rs, freq = t_diff, t_ra, t_rs, t_freq

        # 2) Campionamento casuale classico
        for _ in range(max(50, n_trials // len(pools))):
            scelti = np.random.choice(cm, k, replace=False)
            ra, rs, diff, freq = stat_formazione(
                scelti, sub_arch, t_fine, Config.SORTE)
            if diff <= DIFF_TOLLERANZA:
                _accetta(scelti.tolist(), ra, rs, diff, freq, ra_sing)

    if cand0:
        cand0.sort(key=lambda x: x[0])
        b = cand0[0]
        return b[1], b[2], b[3], 0, b[4], len(cand0)
    if cand_tol:
        cand_tol.sort(key=lambda x: x[0])
        b = cand_tol[0]
        return b[1], b[2], b[3], b[0][0], b[4], len(cand_tol)

    scelti = sorted(np.random.choice(pools[0], k, replace=False).tolist())
    ra, rs, diff, freq = stat_formazione(scelti, sub_arch, t_fine, Config.SORTE)
    return scelti, ra, rs, diff, freq, 0


# ------------------------------------------------------------------------------------------
# 6. ROLLING BACKTEST - SFALDAMENTO ILLIMITATO + LOG + MAPPATURA ESTRATTI
# ------------------------------------------------------------------------------------------
def rolling_backtest(ruota="FI", range_bt=None, id_e=None):
    _fissa_seme(f"bt-{ruota}-{range_bt}-{id_e}")
    archivio, ids_sorted, id_to_idx, dates = get_archivio_numpy(ruota)
    N = len(ids_sorted)
    t_end = resolve_t(ids_sorted, id_to_idx, id_e)
    range_bt = int(range_bt or Config.RANGE_BACKTEST)
    t_start = max(1, t_end - range_bt + 1)

    registro = {}
    log_lines = []
    colpi_target = []
    colpi_c66 = []
    fasce = [0, 0, 0, 0]
    tot_v = 0
    s_ra = s_rs = s_fr = 0
    t0 = time.time()

    for t in range(t_start, t_end + 1):
        sub_arch = archivio[:t]
        if len(sub_arch) < 30:
            continue

        c66v = genera_c66_strict_fissi(sub_arch, t, Config.COMB_BT)
        best_c66 = c66v[0][1]

        # Sfaldamento C66 (ILLIMITATO fino a fine archivio)
        cc = 0
        for clp in range(1, N - t + 1):
            ix = t + clp - 1
            if ix >= N:
                break
            if archivio[ix][best_c66].sum() >= Config.SORTE:
                cc = clp
                break
        if cc:
            colpi_c66.append(cc)
        if cc == 1:
            usciti_t = set(np.where(archivio[t] == 1)[0])
            for nv in set(best_c66) & usciti_t:
                # ✅ FIX: stat_singolo ora restituisce 5 valori (ra, rs_max, rs_medio, ft, freq)
                ra_s, rs_s, rs_medio_s, ft_s, fq_s = stat_singolo(int(nv), sub_arch, t)
                tot_v += 1
                s_ra += ra_s
                s_rs += rs_s
                s_fr += fq_s
                if ra_s <= 9:
                    fasce[0] += 1
                elif ra_s <= 18:
                    fasce[1] += 1
                elif ra_s <= 36:
                    fasce[2] += 1
                else:
                    fasce[3] += 1

        # Riduzione C_target (Diff 0 puro o tollerato)
        pools = [it[1] for it in c66v[:4]]
        tgt, ra_t, rs_t, diff_t, fr_t, _ = trova_target_diff0(
            pools, sub_arch, t, Config.CLASSE_TARGET, Config.COMB_TARGET_TEST)

        # Sfaldamento C_target (ILLIMITATO fino a fine archivio)
        ct = 0
        for clp in range(1, N - t + 1):
            ix = t + clp - 1
            if ix >= N:
                break
            if archivio[ix][tgt].sum() >= Config.SORTE:
                ct = clp
                break
        if ct:
            colpi_target.append(ct)

        registro[t] = {
            'target': [n + 1 for n in tgt],
            'ra': ra_t, 'rs': rs_t, 'diff': diff_t, 'freq': fr_t,
            'colpo_sfald': ct,
            'id': ids_sorted[t],
            'data': dates.get(ids_sorted[t], "N/D")
        }

        esito_c66 = f"Ambo al {cc}° colpo" if cc else "Nessun ambo in finestra"
        esito_tgt = f"Ambo al {ct}° colpo" if ct else "In corso (fine archivio)"
        log_lines.append(
            f"Estr. {ids_sorted[t]} | C66: {esito_c66} | "
            f"C{Config.CLASSE_TARGET} (Diff:{diff_t}, RA:{ra_t}): {esito_tgt}")

    colpo_max = max(colpi_target) if colpi_target else 13
    stats = {
        'totale': len(registro),
        'copertura': len(colpi_target),
        'n_diff0': sum(1 for v in registro.values() if v['diff'] == 0),
        'n_diff_tol': sum(1 for v in registro.values()
                          if 0 < v['diff'] <= DIFF_TOLLERANZA),
        'colpo_max': colpo_max,
        'media_colpi': round(float(np.mean(colpi_target)), 2) if colpi_target else 0,
        'tempo_s': round(time.time() - t0, 2),
        'mappatura': {
            'ra_medio': round(s_ra / tot_v, 1) if tot_v else 0,
            'rs_medio': round(s_rs / tot_v, 1) if tot_v else 0,
            'freq_media': round(s_fr / tot_v, 1) if tot_v else 0,
            'warm': fasce[0], 'med': fasce[1],
            'cold': fasce[2], 'ice': fasce[3], 'tot_v': tot_v
        },
        'log': log_lines,
        'colpi_target': colpi_target,
        't_end': t_end
    }
    return registro, colpo_max, stats


# ------------------------------------------------------------------------------------------
# 7. RADAR PENDENZE CON CONVERGENZE
# ------------------------------------------------------------------------------------------
def radar_pendenze(registro, colpo_max, target_oggi=None):
    pendenti = []
    chiuse = []
    keys = sorted(registro.keys())
    if not keys:
        return pendenti, chiuse
    t_end = keys[-1]
    tgt_oggi = set(target_oggi or [])
    finestra = keys[-colpo_max:] if len(keys) >= colpo_max else keys

    for t_past in finestra:
        info = registro[t_past]
        conv = len(set(info['target']) & tgt_oggi) if tgt_oggi else 0
        if info['colpo_sfald'] > 0:
            chiuse.append({**info, 'convergenze': conv,
                           'stato': f"CHIUSA al {info['colpo_sfald']}° colpo"})
        else:
            trasc = (t_end + 1) - t_past
            rim = colpo_max - trasc
            if rim > 0:
                pendenti.append({**info, 'colpi_trascorsi': trasc,
                                 'colpi_rimanenti': rim, 'convergenze': conv,
                                 'stato': '>>> ATTIVA <<<'})
    return pendenti, chiuse


# ------------------------------------------------------------------------------------------
# 8. ANALISI "OGGI" (a ID specifico o ultima)
# ------------------------------------------------------------------------------------------
def analisi_oggi(ruota="FI", id_e=None):
    _fissa_seme(f"oggi-{ruota}-{id_e}")
    archivio, ids_sorted, id_to_idx, dates = get_archivio_numpy(ruota)
    t = resolve_t(ids_sorted, id_to_idx, id_e)
    sub_arch = archivio[:t + 1]
    t_fine = t + 1

    c66v = genera_c66_strict_fissi(sub_arch, t_fine, Config.COMB_OGGI)
    if not c66v:
        return None
    c66_eletta = c66v[0][1]

    top_pools = [it[1] for it in c66v[:5]]
    tgt, ra, rs, diff, freq, n_sol = trova_target_diff0(
        top_pools, sub_arch, t_fine, Config.CLASSE_TARGET, Config.COMB_OGGI_TARGET)

    # ✅ stat_singolo[0] = RA
    super_fav = sorted(n + 1 for n in c66_eletta
                       if stat_singolo(int(n), sub_arch, t_fine)[0] <= 9)

    return {
        'id': ids_sorted[t],
        'data': dates.get(ids_sorted[t], "N/D"),
        'c66': [n + 1 for n in c66_eletta],
        'c_target': [n + 1 for n in tgt],
        'classe': Config.CLASSE_TARGET,
        'ra': ra, 'rs': rs, 'diff': diff, 'freq': freq,
        'n_soluzioni_diff0': n_sol,
        'super_favoriti': super_fav,
        'top_c66': [{'rank': i + 1, 'numeri': [n + 1 for n in it[1]],
                     'diff': it[0][0], 'ra': it[2], 'rs': it[3]}
                    for i, it in enumerate(c66v[:5])]
    }


# ------------------------------------------------------------------------------------------
# 9. RUN COMPLETO (Backtest + Oggi + Radar)
# ------------------------------------------------------------------------------------------
def run_completo(ruota="FI", range_bt=None, id_e=None, comb_bt=None, comb_tgt=None):
    if comb_bt:
        Config.COMB_BT = int(comb_bt)
    if comb_tgt:
        Config.COMB_TARGET_TEST = int(comb_tgt)
    registro, colpo_max, stats = rolling_backtest(ruota, range_bt, id_e)
    oggi = analisi_oggi(ruota, id_e)
    pendenti, chiuse = radar_pendenze(registro, colpo_max,
                                      oggi['c_target'] if oggi else None)
    return {'stats': stats, 'colpo_max': colpo_max, 'registro': registro,
            'oggi': oggi, 'pendenti': pendenti, 'chiuse': chiuse}


# ------------------------------------------------------------------------------------------
# 10. REPORT TESTUALE COMPLETO (come standalone v13.0)
# ------------------------------------------------------------------------------------------
def stampa_report_completo(res, ruota):
    st = res['stats']
    m = st['mappatura']
    tv = m['tot_v'] or 1
    colpi = st['colpi_target']

    print("=" * 90)
    print(f"  ANALIZZATORE v13.2 - Ruota {ruota} | "
          f"C{Config.CLASSE_TARGET} DIFF 0 (tol <= {DIFF_TOLLERANZA}) | 33 FISSI PURI")
    print("=" * 90)
    print("FASE 1: ROLLING BACKTEST (SFALDAMENTO ILLIMITATO)")
    print("-" * 90)
    for line in st['log']:
        print(line)
    print("-" * 90)
    print(f"Backtest in {st['tempo_s']}s | "
          f"COPERTURA: {st['copertura']}/{st['totale']} | "
          f"Diff0: {st['n_diff0']}/{st['totale']} | "
          f"Diff<=tol: {st['n_diff_tol']}/{st['totale']}")
    print(f"Mappatura Estratti: RA Medio={m['ra_medio']} | "
          f"RS Medio={m['rs_medio']} | Freq Media={m['freq_media']}")
    print(f"Fasce: Warm={m['warm']} ({round(m['warm'] / tv * 100, 1)}%) | "
          f"Med={m['med']} ({round(m['med'] / tv * 100, 1)}%) | "
          f"Cold={m['cold']} | Ice={m['ice']}")

    print("=" * 80)
    print(f"TABELLA DI SFALDAMENTO PROGRESSIVO C{Config.CLASSE_TARGET}:")
    print(f"{'Colpo':<10} | {'Esiti':<6} | {'% Parz':<8} | {'% Cum':<8}")
    print("-" * 80)
    cum = 0
    for c in range(1, res['colpo_max'] + 1):
        n_c = colpi.count(c)
        cum += n_c
        pp = round(n_c / len(colpi) * 100, 1) if colpi else 0
        pc = round(cum / len(colpi) * 100, 1) if colpi else 0
        print(f"Al {c:<2d}°     | {n_c:<6} | {pp:>6.1f}% | {pc:>6.1f}%")
    print(f"Media Colpi: {st['media_colpi']} | COLPO MAX: {res['colpo_max']}")

    oggi = res['oggi']
    if oggi:
        print("=" * 90)
        print(f"FASE 2-4: ANALISI ESTR. {oggi['id']} ({oggi['data']})")
        print("-" * 90)
        for c in oggi['top_c66']:
            print(f"#{c['rank']} | Diff:{c['diff']} RA:{c['ra']} RS:{c['rs']} | "
                  f"{'.'.join(map(str, c['numeri']))}")
        print(f"C66 ELETTA: {'.'.join(map(str, oggi['c66']))}")
        sf = '.'.join(f"{n:02d}" for n in oggi['super_favoriti']) or 'Nessuno'
        print(f"Super Favoriti (RA<=9): {sf}")
        print(f"C{oggi['classe']} TARGET: "
              f"{'.'.join(f'{n:02d}' for n in oggi['c_target'])}")
        print(f"Parametri: RA={oggi['ra']} RS={oggi['rs']} "
              f"Diff={oggi['diff']} Freq={oggi['freq']}")
        print(f"Piano di Gioco: 1° colpo su {res['colpo_max']} max")

    print("=" * 90)
    print(f"FASE 5: RADAR MONITOR (ultime {res['colpo_max']} estrazioni)")
    print("-" * 90)
    for c in res['chiuse']:
        print(f"Estr. {c['id']} | {c['stato']} | Conv. oggi: {c['convergenze']} numeri")
    for p in res['pendenti']:
        print(f"Estr. {p['id']} | {p['stato']} | "
              f"{p['colpi_trascorsi']} a vuoto | {p['colpi_rimanenti']} residui | "
              f"Conv: {p['convergenze']}")
        print(f"   Numeri: {'.'.join(f'{n:02d}' for n in p['target'])}")
    if not res['pendenti']:
        print("Tutte le formazioni recenti hanno già sfaldato.")
    print("=" * 90)


# ------------------------------------------------------------------------------------------
# 11. INCROCIO RAMCO (C22 Combinatorio × Spaziometria L0-L5)
# ------------------------------------------------------------------------------------------
def parse_lista_numeri(testo, max_n=90):
    import re as _re
    if not testo or not str(testo).strip():
        return []
    vals = [int(x) for x in _re.findall(r"\d+", str(testo))]
    out = []
    for v in vals:
        if 1 <= v <= 90 and v not in out:
            out.append(v)
        if len(out) >= max_n:
            break
    return out


def incrocio_ramco(ruota="FI", id_e=None, target_manual=None):
    from engine import (ritardo, CICLO_TEORICO, run_analisi,
                        convergenze_multi_ruota, consiglio_statistico,
                        analisi_cicli, get_liv)
    nums0, dates, ids0 = get_liv(0)
    if id_e:
        id_e = min(int(id_e), max(ids0))
    else:
        id_e = max(ids0)

    target = target_manual or []
    origine = "manuale" if target else "auto"
    if not target:
        oggi = analisi_oggi(ruota, id_e)
        target = oggi['c_target'] if oggi else []
    if not target:
        return None

    _, _, sugg = run_analisi(ruota, id_e)
    sugg_nums = set(s.num_gioco for s in sugg)
    alta_nums = set(s.num_gioco for s in sugg if s.confidenza == "ALTA")
    conv_map = {c['num']: c for c in convergenze_multi_ruota(id_e)}
    cons_map = {c['num']: c for c in consiglio_statistico(ruota, id_e)}
    try:
        cic_map = {x['Num']: x['Score']
                   for x in analisi_cicli(ruota, 18, id_e)['numeri']}
    except Exception:
        cic_map = {}

    righe = []
    n_ft = n_conv = n_sugg = n_cons = 0
    for n in sorted(target):
        rit = ritardo(n, ruota, 0, id_e)
        ft = round((rit - CICLO_TEORICO) / CICLO_TEORICO * 100, 1)
        in_sugg = n in sugg_nums
        in_alta = n in alta_nums
        cv = conv_map.get(n)
        cs = cons_map.get(n, {})
        if ft >= 100:
            n_ft += 1
        if cv:
            n_conv += 1
        if in_sugg:
            n_sugg += 1
        if cs.get('score', 0) >= 60:
            n_cons += 1
        righe.append({
            "Num": f"{n:02d}", "Rit": rit, "FT%": ft,
            "Sugg": "SÌ" if in_sugg else "-",
            "ALTA": "SÌ" if in_alta else "-",
            "Conv L5": cv['ruote_str'] if cv else "-",
            "Score Cons.": cs.get('score', 0),
            "Segn.": cs.get('segnali', 0),
            "Score Cicli": cic_map.get(n, 0)})

    checks = []
    ok_ft = n_ft >= 6
    checks.append((f"FT% ≥100 su almeno 6 numeri ({n_ft}/{len(target)})", ok_ft))
    ok_cv = n_conv >= 4
    checks.append((f"Presenze in Convergenze L5 ≥ 4 ({n_conv})", ok_cv))
    ok_sg = n_sugg >= 5
    checks.append((f"Presenze nei Suggerimenti RAMCO ≥ 5 ({n_sugg})", ok_sg))
    ok_cs = n_cons >= 3
    checks.append((f"Score Consiglio ≥ 60 su almeno 3 numeri ({n_cons})", ok_cs))
    punti = sum(1 for _, ok in checks if ok)

    if punti >= 3:
        verdetto = ("🟢 CONVERGENZA FORTE: segnale combinatorio "
                    "confermato dalla Spaziometria")
    elif punti == 2:
        verdetto = ("🟡 CONVERGENZA PARZIALE: segnale presente "
                    "ma non su tutti i fronti")
    else:
        verdetto = ("🔴 CONVERGENZA DEBOLE: la Spaziometria "
                    "non conferma il combinatorio")

    return {'id': id_e, 'data': dates.get(id_e, 'N/D'),
            'ruota': ruota, 'target': target, 'origine': origine,
            'righe': righe, 'checks': checks, 'punti': punti,
            'verdetto': verdetto}


# ------------------------------------------------------------------------------------------
# MAIN CLI (riproduce l'output standalone v13.0)
# ------------------------------------------------------------------------------------------
if __name__ == "__main__":
    import sys
    ruota = sys.argv[1] if len(sys.argv) > 1 else "FI"
    rng = int(sys.argv[2]) if len(sys.argv) > 2 else 100
    idv = sys.argv[3] if len(sys.argv) > 3 else None

    # Valori "fedeli" allo script standalone quando lanciato da terminale
    Config.COMB_BT = 2000
    Config.COMB_TARGET_TEST = 4000
    Config.COMB_OGGI = 15000
    Config.COMB_OGGI_TARGET = 30000

    risultato = run_completo(ruota, rng, idv)
    stampa_report_completo(risultato, ruota)

# ------------------------------------------------------------------------------------------
# 12. RIDUZIONE A SCALARE: C66 -> C22 -> C18 -> C15 -> C10 -> C6 -> 5 numeri
# ------------------------------------------------------------------------------------------
LIVELLI_SCALARE = (22, 18, 15, 10, 6, 5)


def cascata_t(sub_arch, t, livelli=LIVELLI_SCALARE, n_c66=None, n_trials=None):
    """Da C66 a 5 numeri: a ogni gradino si cerca nel gruppo precedente la formazione più 'matura'."""
    c66v = genera_c66_strict_fissi(sub_arch, t, n_c66 or Config.COMB_BT)
    pools = [it[1] for it in c66v[:4]]
    out = []
    prec = None
    for i, k in enumerate(livelli):
        sorgente = pools if prec is None else prec
        tgt, ra, rs, diff, fr, _ = trova_target_diff0(sorgente, sub_arch, t, k, n_trials or Config.COMB_TARGET_TEST)
        prec = [int(x) for x in tgt]
        out.append(dict(k=k, numeri=sorted(n + 1 for n in prec), ra=ra, rs=rs, diff=diff, freq=fr))
    return out


def cascata(ruota="FI", id_e=None):
    _fissa_seme(f"cascata-{ruota}-{id_e}")
    archivio, ids_sorted, id_to_idx, dates = get_archivio_numpy(ruota)
    t = resolve_t(ids_sorted, id_to_idx, id_e)
    return cascata_t(archivio[:t], t), ids_sorted[t]
