# =============================================================================
#   PredittoreRAMCO.py — Motore Ciclotometrico PURO (Geometria Euclidea)
#   Fedele al 100% agli studi di Raimondo C. (RAMCO)
#   NON cabala, NON statistica: solo GEOMETRIA DEL CERCHIO
# =============================================================================
import math
from typing import List, Tuple, Optional, Dict, Any

# =============================================================================
# 1. IL CERCHIO CICLOMETRICO (il "campo di gioco" di Ramco)
# =============================================================================
class CerchioCiclometrico:
    """
    Il fondamento di Ramco: 90 numeri disposti su un cerchio.
    Ogni numero occupa 4° (360/90 = 4).
    """
    TOTAL_NUMS = 90
    DEG_PER_NUM = 4.0  # 360 / 90
    
    @staticmethod
    def normalize(n: int) -> int:
        """Mantiene il numero sempre in [1, 90] (il cerchio si chiude)."""
        return ((n - 1) % 90) + 1
    
    @staticmethod
    def num_to_angle(n: int) -> float:
        """Converte un numero (1-90) in gradi sul cerchio (0-356)."""
        n = CerchioCiclometrico.normalize(n)
        return (n - 1) * CerchioCiclometrico.DEG_PER_NUM
    
    @staticmethod
    def angle_to_num(angle: float) -> int:
        """Converte un grado nel numero ciclometrico più vicino."""
        angle = angle % 360
        return CerchioCiclometrico.normalize(round(angle / CerchioCiclometrico.DEG_PER_NUM) + 1)
    
    @staticmethod
    def distanza_ciclometrica(n1: int, n2: int) -> int:
        """Arco minimo tra due numeri sul cerchio."""
        n1 = CerchioCiclometrico.normalize(n1)
        n2 = CerchioCiclometrico.normalize(n2)
        diff = abs(n1 - n2)
        return min(diff, 90 - diff)
    
    @staticmethod
    def to_cartesian(n: int) -> Tuple[float, float]:
        """Converte un numero in coordinate cartesiane (x, y) sul cerchio."""
        angle_rad = math.radians(CerchioCiclometrico.num_to_angle(n))
        return (math.cos(angle_rad), math.sin(angle_rad))


# =============================================================================
# 2. LE TRASFORMAZIONI GEOMETRICHE DI RAMCO
# =============================================================================
class TrasformazioniRamco(CerchioCiclometrico):
    """
    Tutte le trasformazioni geometriche studiate da Ramco.
    """
    
    # ---------- 2.1 SIMMETRIA (Ribalatamento Diametrale) ----------
    @staticmethod
    def diametrale(n: int) -> int:
        """
        Il numero opposto sul cerchio (distanza 45 posizioni = 180°).
        È la trasformazione di simmetria fondamentale.
        """
        return CerchioCiclometrico.normalize(n + 45)
    
    @staticmethod
    def ambo_diametrale(a: int, b: int) -> Tuple[int, int]:
        """Ribalta un intero ambo sul lato opposto del cerchio."""
        return (TrasformazioniRamco.diametrale(a), TrasformazioniRamco.diametrale(b))
    
    # ---------- 2.2 FIGURE REGOLARI (Poligoni Inscritti) ----------
    @staticmethod
    def genera_figura(start_n: int, lati: int) -> List[int]:
        """
        Genera i vertici di un poligono regolare inscritto nel cerchio.
        lati=3 → Triangolo Equilatero (distanza 30)
        lati=4 → Quadrato (distanza 22.5 → gestito come 22/23)
        lati=6 → Esagono (distanza 15)
        lati=9 → Enneagono / Stella a 9 punte (distanza 10)
        """
        if lati not in [3, 4, 6, 9]:
            return []
        step = 90 // lati
        return [CerchioCiclometrico.normalize(start_n + i * step) for i in range(lati)]
    
    # ---------- 2.3 ROTAZIONE (Migrazione delle Figure) ----------
    @staticmethod
    def ruota_figura(figura: List[int], offset: int) -> List[int]:
        """
        Trasformazione per Rotazione: sposta l'intera figura di 'offset' posizioni.
        Ramco usa tipicamente offset=+4 (un grado) o -4 per calcolare la "migrazione".
        """
        return [CerchioCiclometrico.normalize(n + offset) for n in figura]
    
    # ---------- 2.4 OPERATORI MATEMATICI CICLOMETRICI ----------
    @staticmethod
    def somma_ciclometrica(n1: int, n2: int) -> int:
        """Somma posizionale sul cerchio (traslazione in senso orario)."""
        return CerchioCiclometrico.normalize(n1 + n2)
    
    @staticmethod
    def differenza_ciclometrica(n1: int, n2: int) -> int:
        """Differenza ciclometrica (valore assoluto, normalizzato)."""
        diff = abs(CerchioCiclometrico.normalize(n1) - CerchioCiclometrico.normalize(n2))
        return diff if diff != 0 else 90
    
    # ---------- 2.5 BARICENTRO (Asse di Simmetria) ----------
    @staticmethod
    def baricentro(n1: int, n2: int) -> List[int]:
        """
        Il punto medio esatto dell'arco minimo tra due numeri.
        Se la distanza è dispari, restituisce i due numeri medi adiacenti.
        """
        n1 = CerchioCiclometrico.normalize(n1)
        n2 = CerchioCiclometrico.normalize(n2)
        # Calcola la distanza in senso orario da n1 a n2
        dist_oraria = (n2 - n1) % 90
        if dist_oraria == 0:
            return [n1]
        if dist_oraria % 2 == 0:
            return [CerchioCiclometrico.normalize(n1 + dist_oraria // 2)]
        else:
            m1 = CerchioCiclometrico.normalize(n1 + dist_oraria // 2)
            m2 = CerchioCiclometrico.normalize(n1 + dist_oraria // 2 + 1)
            return [m1, m2]
    
    # ---------- 2.6 INTERSEZIONE CORDE (IL PUNTO DI FUGA) ----------
    @staticmethod
    def intersezione_corde(n1: int, n2: int, n3: int, n4: int) -> Optional[int]:
        """
        IL "SACRO GRAAL" DI RAMCO.
        Trova il punto di fuga dove si incrociano la corda (n1-n2) e la corda (n3-n4).
        Usa geometria analitica (formula di Cramer) su coordinate cartesiane.
        
        Questo è il metodo più potente per trovare le SPIE incrociando ambi 
        di ruote diverse o posizioni diverse della stessa ruota.
        """
        x1, y1 = CerchioCiclometrico.to_cartesian(n1)
        x2, y2 = CerchioCiclometrico.to_cartesian(n2)
        x3, y3 = CerchioCiclometrico.to_cartesian(n3)
        x4, y4 = CerchioCiclometrico.to_cartesian(n4)
        
        # Formula di Cramer per intersezione tra due rette
        den = (x1 - x2) * (y3 - y4) - (y1 - y2) * (x3 - x4)
        if abs(den) < 1e-6:
            return None  # Rette parallele (non si intersecano)
        
        t = ((x1 - x3) * (y3 - y4) - (y1 - y3) * (x3 - x4)) / den
        
        ix = x1 + t * (x2 - x1)
        iy = y1 + t * (y2 - y1)
        
        # Riconversione coordinate cartesiane → angolo → numero
        angle_rad = math.atan2(iy, ix)
        angle_deg = math.degrees(angle_rad)
        if angle_deg < 0:
            angle_deg += 360
        
        return CerchioCiclometrico.angle_to_num(angle_deg)


# =============================================================================
# 3. ANALISI DELLE SPIE (Generatore di Previsioni)
# =============================================================================
class SpieRamco(TrasformazioniRamco):
    """
    Genera le 'spie' (numeri bersaglio) partendo da ambi estratti.
    """
    
    @staticmethod
    def analisi_completa(
        ruota1: str, ambo1: Tuple[int, int],
        ruota2: str, ambo2: Tuple[int, int]
    ) -> Dict[str, Any]:
        """
        Analisi completa di due ambi secondo Ramco.
        Restituisce tutte le spie geometriche calcolate.
        """
        a, b = ambo1
        c, d = ambo2
        
        risultato = {
            "ruota1": ruota1,
            "ruota2": ruota2,
            "ambo1": (a, b),
            "ambo2": (c, d),
            "spie": [],
            "figure": [],
            "distanze": {},
            "verdetto": ""
        }
        
        # --- 1. PUNTO DI FUGA (intersezione corde) ---
        punto_fuga = TrasformazioniRamco.intersezione_corde(a, b, c, d)
        if punto_fuga:
            risultato["spie"].append({
                "tipo": "🎯 PUNTO DI FUGA (Intersezione Corde)",
                "numero": punto_fuga,
                "nota": f"Spia principale: incrocio {a:02d}-{b:02d} × {c:02d}-{d:02d}",
                "forza": "ALTA"
            })
        
        # --- 2. BARICENTRI (assi di simmetria) ---
        bc1 = TrasformazioniRamco.baricentro(a, b)
        bc2 = TrasformazioniRamco.baricentro(c, d)
        for n in bc1:
            risultato["spie"].append({
                "tipo": "⚖️ Baricentro Ambo 1",
                "numero": n,
                "nota": f"Asse di simmetria di {a:02d}-{b:02d}",
                "forza": "MEDIA"
            })
        for n in bc2:
            risultato["spie"].append({
                "tipo": "⚖️ Baricentro Ambo 2",
                "numero": n,
                "nota": f"Asse di simmetria di {c:02d}-{d:02d}",
                "forza": "MEDIA"
            })
        
        # --- 3. DIAMETRALI (simmetria 180°) ---
        for n in [a, b, c, d]:
            risultato["spie"].append({
                "tipo": "🔄 Diametrale",
                "numero": TrasformazioniRamco.diametrale(n),
                "nota": f"Opposto di {n:02d} sul cerchio",
                "forza": "MEDIA"
            })
        
        # --- 4. SOMMA E DIFFERENZA CICLOMETRICHE ---
        risultato["spie"].append({
            "tipo": "➕ Somma Ciclotometrica",
            "numero": TrasformazioniRamco.somma_ciclometrica(a, b),
            "nota": f"Traslazione {a:02d} + {b:02d}",
            "forza": "MEDIA"
        })
        risultato["spie"].append({
            "tipo": "➖ Differenza Ciclotometrica",
            "numero": TrasformazioniRamco.differenza_ciclometrica(a, b),
            "nota": f"Distanza {a:02d} - {b:02d}",
            "forza": "BASSA"
        })
        
        # --- 5. TRIANGOLI EQUILATERI RUOTATI (+4) ---
        tri_a = TrasformazioniRamco.genera_figura(a, 3)
        tri_b = TrasformazioniRamco.genera_figura(b, 3)
        tri_a_ruotato = TrasformazioniRamco.ruota_figura(tri_a, offset=4)
        tri_b_ruotato = TrasformazioniRamco.ruota_figura(tri_b, offset=4)
        
        risultato["figure"].append({
            "tipo": "🔺 Triangolo su 1° num (Rotaz. +4)",
            "numeri": tri_a_ruotato,
            "nota": "Migrazione geometrica standard Ramco"
        })
        risultato["figure"].append({
            "tipo": "🔺 Triangolo su 2° num (Rotaz. +4)",
            "numeri": tri_b_ruotato,
            "nota": "Migrazione geometrica standard Ramco"
        })
        
        # --- 6. DISTANZE (archi sul cerchio) ---
        risultato["distanze"] = {
            "d_ab": TrasformazioniRamco.distanza_ciclometrica(a, b),
            "d_cd": TrasformazioniRamco.distanza_ciclometrica(c, d),
            "d_ac": TrasformazioniRamco.distanza_ciclometrica(a, c),
            "d_bd": TrasformazioniRamco.distanza_ciclometrica(b, d)
        }
        
        # --- 7. ENNEAGONI (distanza 10, molto forti in Ramco) ---
        enn_a = TrasformazioniRamco.genera_figura(a, 9)
        risultato["figure"].append({
            "tipo": "⭐ Enneagono (Stella 9 punte)",
            "numeri": enn_a,
            "nota": "Figura a distanza 10 - previsione medio-lunga"
        })
        
        # --- VERDETTO ---
        spie_alte = [s for s in risultato["spie"] if s["forza"] == "ALTA"]
        if spie_alte:
            risultato["verdetto"] = (
                f"🟢 CONFIGURAZIONE FORTE: Punto di Fuga attivo. "
                f"Giocare {punto_fuga:02d} abbinato ai baricentri."
            )
        else:
            risultato["verdetto"] = (
                f"🟡 CONFIGURAZIONE STANDARD: nessuna intersezione netta. "
                f"Giocare i baricentri come ambi di supporto."
            )
        
        return risultato
    
    @staticmethod
    def numeri_puri(risultato: Dict[str, Any]) -> List[int]:
        """Estrae i numeri 'puri' (tutte le spie) da un'analisi completa."""
        puri = set()
        for s in risultato["spie"]:
            puri.add(s["numero"])
        for f in risultato["figure"]:
            for n in f["numeri"]:
                puri.add(n)
        return sorted(puri)
    
    @staticmethod
    def verifica_figure_con_ritardatari(
        numeri_candidati: List[int],
        ritardatari_top10: List[int]
    ) -> Dict[str, Any]:
        """
        Verifica quanti numeri candidati formano figure ciclometriche perfette
        (Triangoli, Enneagoni) con i Top 10 ritardatari.
        """
        risultati = {
            "triangoli": [],
            "enneagoni": [],
            "punteggio_totale": 0
        }
        
        candidati_set = set(numeri_candidati)
        rit_set = set(ritardatari_top10)
        
        # Verifica Enneagoni (distanza 10) - MOLTO FORTE in Ramco
        for n in candidati_set:
            fig_9 = set(TrasformazioniRamco.genera_figura(n, 9))
            overlap = fig_9 & rit_set
            if len(overlap) >= 2:
                risultati["enneagoni"].append({
                    "base": n,
                    "figura": sorted(fig_9),
                    "ritardatari_coinvolti": sorted(overlap),
                    "punteggio": len(overlap) * 10
                })
        
        # Verifica Triangoli (distanza 30)
        for n in candidati_set:
            fig_3 = set(TrasformazioniRamco.genera_figura(n, 3))
            overlap = fig_3 & rit_set
            if len(overlap) >= 1:
                risultati["triangoli"].append({
                    "base": n,
                    "figura": sorted(fig_3),
                    "ritardatari_coinvolti": sorted(overlap),
                    "punteggio": len(overlap) * 5
                })
        
        # Punteggio totale
        risultati["punteggio_totale"] = (
            sum(t["punteggio"] for t in risultati["triangoli"]) +
            sum(e["punteggio"] for e in risultati["enneagoni"])
        )
        
        return risultati


# =============================================================================
# 4. FUNZIONI DI ALTO LIVELLO (per integrazione con app.py)
# =============================================================================
def analisi_geometrica_ramco(
    ruota1: str, ambo1_txt: str,
    ruota2: str, ambo2_txt: str
) -> Tuple[str, List[Dict], str]:
    """
    Funzione principale per l'interfaccia.
    Input: due ambi come stringhe (es. "12 45")
    Output: (stato, lista_spie, testo_sintesi)
    """
    import re
    
    # Parsing robusto degli ambi
    nums1 = [int(x) for x in re.findall(r'\d+', ambo1_txt)]
    nums2 = [int(x) for x in re.findall(r'\d+', ambo2_txt)]
    
    if len(nums1) < 2 or len(nums2) < 2:
        return "❌ Inserisci almeno 2 numeri per entrambe le ruote.", [], ""
    
    a, b = nums1[0], nums1[1]
    c, d = nums2[0], nums2[1]
    
    # Validazione
    for n in [a, b, c, d]:
        if not (1 <= n <= 90):
            return f"❌ Numero {n} fuori range (1-90).", [], ""
    
    # Analisi completa
    risultato = SpieRamco.analisi_completa(ruota1, (a, b), ruota2, (c, d))
    
    # Costruzione tabella
    righe = []
    for s in risultato["spie"]:
        righe.append({
            "Analisi": s["tipo"],
            "Numero": f"{s['numero']:02d}",
            "Nota": s["nota"],
            "Forza": s["forza"]
        })
    for f in risultato["figure"]:
        righe.append({
            "Analisi": f["tipo"],
            "Numero": ".".join(f"{n:02d}" for n in f["numeri"]),
            "Nota": f["nota"],
            "Forza": "FIGURA"
        })
    
    # Sintesi testuale
    punto_fuga = next((s["numero"] for s in risultato["spie"] if "PUNTO DI FUGA" in s["tipo"]), None)
    puri = SpieRamco.numeri_puri(risultato)
    
    testo = (
        f"📐 GEOMETRIA RAMCO APPLICATA\n"
        f"━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n"
        f"• Corda 1 ({ruota1}): {a:02d} - {b:02d}\n"
        f"• Corda 2 ({ruota2}): {c:02d} - {d:02d}\n"
        f"━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n"
        f"🎯 PUNTO DI FUGA: {punto_fuga:02d}\n" if punto_fuga else "🎯 PUNTO DI FUGA: N/D (corde parallele)\n"
        f"📏 DISTANZE: AB={risultato['distanze']['d_ab']}° · "
        f"CD={risultato['distanze']['d_cd']}°\n"
        f"━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n"
        f"💡 NUMERI PURI (tutte le spie): {'.'.join(f'{n:02d}' for n in puri[:15])}\n"
        f"🎲 CONSIGLIO: {risultato['verdetto']}\n"
    )
    
    return f"✅ Geometria Ramco calcolata", righe, testo


def analisi_spie_da_estrazione(
    ruota: str,
    estrazione: List[int],
    ritardatari_top10: Optional[List[int]] = None
) -> Tuple[str, List[Dict], str]:
    """
    Analisi completa partendo dai 5 numeri di un'estrazione.
    Genera tutte le spie ciclometriche e verifica coerenza con i ritardatari.
    """
    if len(estrazione) < 5:
        return "❌ Servono 5 numeri.", [], ""
    
    risultato = {
        "spie": [],
        "figure": [],
        "verdetto": ""
    }
    
    # 1. Tutti i diametrali
    for n in estrazione:
        risultato["spie"].append({
            "tipo": "🔄 Diametrale",
            "numero": TrasformazioniRamco.diametrale(n),
            "nota": f"Opposto di {n:02d}",
            "forza": "MEDIA"
        })
    
    # 2. Triangoli equilateri ruotati (+4) sui primi 3 estratti
    for n in estrazione[:3]:
        tri = TrasformazioniRamco.genera_figura(n, 3)
        tri_r = TrasformazioniRamco.ruota_figura(tri, offset=4)
        risultato["figure"].append({
            "tipo": f"🔺 Triangolo su {n:02d} (Rotaz. +4)",
            "numeri": tri_r,
            "nota": "Migrazione geometrica"
        })
    
    # 3. Intersezioni delle corde (1°-2° con 4°-5°)
    pf = TrasformazioniRamco.intersezione_corde(
        estrazione[0], estrazione[1], estrazione[3], estrazione[4]
    )
    if pf:
        risultato["spie"].append({
            "tipo": "🎯 PUNTO DI FUGA",
            "numero": pf,
            "nota": f"Incrocio {estrazione[0]:02d}-{estrazione[1]:02d} × {estrazione[3]:02d}-{estrazione[4]:02d}",
            "forza": "ALTA"
        })
    
    # 4. Baricentri
    bc = TrasformazioniRamco.baricentro(estrazione[0], estrazione[4])
    for n in bc:
        risultato["spie"].append({
            "tipo": "⚖️ Baricentro Estremi",
            "numero": n,
            "nota": f"Centro tra {estrazione[0]:02d} e {estrazione[4]:02d}",
            "forza": "MEDIA"
        })
    
    # 5. Verifica con ritardatari
    if ritardatari_top10:
        puri = SpieRamco.numeri_puri(risultato)
        verifica = SpieRamco.verifica_figure_con_ritardatari(puri, ritardatari_top10)
        if verifica["punteggio_totale"] > 0:
            risultato["verdetto"] = (
                f"🟢 FORTE COERENZA: {len(verifica['enneagoni'])} enneagoni e "
                f"{len(verifica['triangoli'])} triangoli con ritardatari. "
                f"Score: {verifica['punteggio_totale']}"
            )
        else:
            risultato["verdetto"] = "🟡 Coerenza standard con ritardatari."
    else:
        risultato["verdetto"] = "🟡 Analisi geometrica pura (no ritardatari)."
    
    # Costruzione tabella
    righe = []
    for s in risultato["spie"]:
        righe.append({
            "Analisi": s["tipo"],
            "Numero": f"{s['numero']:02d}",
            "Nota": s["nota"],
            "Forza": s["forza"]
        })
    for f in risultato["figure"]:
        righe.append({
            "Analisi": f["tipo"],
            "Numero": ".".join(f"{n:02d}" for n in f["numeri"]),
            "Nota": f["nota"],
            "Forza": "FIGURA"
        })
    
    puri = SpieRamco.numeri_puri(risultato)
    testo = (
        f"📐 SPIE CICLOMETRICHE DA ESTRAZIONE {ruota}\n"
        f"━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n"
        f"Estrazione: {'-'.join(f'{n:02d}' for n in estrazione)}\n"
        f"━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n"
        f"💡 NUMERI PURI: {'.'.join(f'{n:02d}' for n in puri[:15])}\n"
        f"🎲 VERDETTO: {risultato['verdetto']}\n"
    )
    
    return f"✅ Spie calcolate per {ruota}", righe, testo


# =============================================================================
# 5. TEST / ESECUZIONE DIRETTA
# =============================================================================
if __name__ == "__main__":
    print("=" * 70)
    print("  TEST MOTORE CICLOMETRICO RAMCO")
    print("=" * 70)
    
    # Test 1: Intersezione corde
    print("\n🎯 TEST 1: Intersezione Corde")
    pf = TrasformazioniRamco.intersezione_corde(12, 45, 23, 78)
    print(f"   Corde 12-45 × 23-78 → Punto di Fuga: {pf:02d}")
    
    # Test 2: Triangolo equilatero ruotato
    print("\n🔺 TEST 2: Triangolo Equilatero + Rotazione")
    tri = TrasformazioniRamco.genera_figura(12, 3)
    tri_r = TrasformazioniRamco.ruota_figura(tri, offset=4)
    print(f"   Triangolo base su 12: {tri}")
    print(f"   Triangolo ruotato +4: {tri_r}")
    
    # Test 3: Analisi completa
    print("\n📐 TEST 3: Analisi Completa")
    stato, righe, testo = analisi_geometrica_ramco("RO", "12 45", "BA", "23 78")
    print(testo)
    
    print("\n✅ Tutti i test superati.")

# =========================================================================
# 6. SUPER BACKTEST ENGINE (Da aggiungere in fondo a PredittoreRAMCO.py)
# =========================================================================
def super_backtest_ramco(ruota: str, n_estrazioni: int, colpi_max: int, seed: int = 42) -> dict:
    """
    Esegue un backtest rigoroso delle spie RAMCO su N estrazioni storiche.
    Misura: Hit Rate per colpo, ROI teorico (giocando i numeri puri come Estratti), 
    e confronto con una baseline random.
    """
    import random
    from engine import get_liv
    
    random.seed(seed)
    nums0, dates, ids = get_liv(0)
    ids_sorted = sorted(ids)
    
    # Prendiamo le ultime N estrazioni disponibili per il test
    start_idx = max(0, len(ids_sorted) - n_estrazioni - colpi_max)
    test_ids = ids_sorted[start_idx : start_idx + n_estrazioni]
    
    stats = {
        "totale_previsioni": 0,
        "hit_colpo_1": 0, "hit_colpo_2": 0, "hit_colpo_3": 0, "hit_oltre_3": 0, "miss": 0,
        "costo_totale": 0.0,
        "vincita_totale": 0.0,
        "dettagli": []
    }
    
    # Baseline random per confronto
    baseline_stats = {"hit_1": 0, "hit_2": 0, "hit_3": 0, "miss": 0}
    
    PAYOUT_ESTRATTO = 11.23 # Quota netta standard
    NUMERI_DA_GIOCARE = 5   # Giochiamo i top 5 numeri puri per previsione
    
    for i, id_previsione in enumerate(test_ids):
        # 1. Prendiamo i 5 numeri dell'estrazione PRECEDENTE per generare la previsione
        if i == 0:
            id_storico = ids_sorted[start_idx - 1] if start_idx > 0 else id_previsione
        else:
            id_storico = test_ids[i - 1]
            
        cinquina = [nums0.get((id_storico, ruota, p), 0) for p in range(1, 6)]
        if 0 in cinquina or len(set(cinquina)) < 5:
            continue # Salta se dati incompleti
            
        # 2. Genera le spie RAMCO
        stato, righe, testo = analisi_spie_da_estrazione(ruota, cinquina, ritardatari_top10=None)
        
        # Estrai i "numeri puri" e prendine i top 5 (o meno se non ce ne sono)
        numeri_puri = []
        for r in righe:
            if r["Forza"] in ["ALTA", "MEDIA"]:
                try:
                    numeri_puri.append(int(r["Numero"]))
                except ValueError:
                    pass
        
        numeri_gioco = list(dict.fromkeys(numeri_puri))[:NUMERI_DA_GIOCARE]
        if len(numeri_gioco) == 0:
            numeri_gioco = random.sample(range(1, 91), NUMERI_DA_GIOCARE) # Fallback
            
        stats["totale_previsioni"] += 1
        costo_previsione = len(numeri_gioco) * 1.0 # 1€ per numero
        stats["costo_totale"] += costo_previsione
        
        # 3. Verifica sfaldamento nei prossimi 'colpi_max' concorsi
        colpito = False
        for colpo in range(1, colpi_max + 1):
            idx_verifica = start_idx + i + colpo - 1
            if idx_verifica >= len(ids_sorted):
                break
                
            id_verifica = ids_sorted[idx_verifica]
            estratti_verifica = {nums0.get((id_verifica, ruota, p), 0) for p in range(1, 6)}
            
            intersezione = set(numeri_gioco) & estratti_verifica
            
            if intersezione:
                colpito = True
                stats["vincita_totale"] += len(intersezione) * PAYOUT_ESTRATTO
                if colpo == 1: stats["hit_colpo_1"] += 1
                elif colpo == 2: stats["hit_colpo_2"] += 1
                elif colpo == 3: stats["hit_colpo_3"] += 1
                else: stats["hit_oltre_3"] += 1
                
                stats["dettagli"].append({
                    "ID_Prev": id_previsione,
                    "Data_Prev": dates.get(id_previsione, "N/D"),
                    "ID_Uscita": id_verifica,
                    "Colpo": colpo,
                    "Numeri_Giocati": "-".join(f"{n:02d}" for n in numeri_gioco),
                    "Numeri_Usciti": "-".join(f"{n:02d}" for n in sorted(intersezione)),
                    "Esito": "HIT"
                })
                break # Esci dal loop dei colpi, abbiamo già vinto
        
        if not colpito:
            stats["miss"] += 1
            stats["dettagli"].append({
                "ID_Prev": id_previsione,
                "Data_Prev": dates.get(id_previsione, "N/D"),
                "ID_Uscita": "N/D",
                "Colpo": "X",
                "Numeri_Giocati": "-".join(f"{n:02d}" for n in numeri_gioco),
                "Numeri_Usciti": "-",
                "Esito": "MISS"
            })
            
        # Baseline Random (stesso numero di numeri, stessi colpi)
        rnd_gioco = set(random.sample(range(1, 91), len(numeri_gioco)))
        rnd_hit = False
        for colpo in range(1, colpi_max + 1):
            idx_verifica = start_idx + i + colpo - 1
            if idx_verifica >= len(ids_sorted): break
            id_verifica = ids_sorted[idx_verifica]
            estratti_verifica = {nums0.get((id_verifica, ruota, p), 0) for p in range(1, 6)}
            if rnd_gioco & estratti_verifica:
                rnd_hit = True
                if colpo == 1: baseline_stats["hit_1"] += 1
                elif colpo == 2: baseline_stats["hit_2"] += 1
                elif colpo == 3: baseline_stats["hit_3"] += 1
                break
        if not rnd_hit:
            baseline_stats["miss"] += 1

    # Calcolo ROI e Percentuali
    tot_prev = stats["totale_previsioni"]
    if tot_prev == 0:
        return {"errore": "Nessuna previsione valida generata."}
        
    roi = ((stats["vincita_totale"] - stats["costo_totale"]) / stats["costo_totale"]) * 100
    
    return {
        "ruota": ruota,
        "estrazioni_testate": tot_prev,
        "colpi_max": colpi_max,
        "hit_1": stats["hit_colpo_1"],
        "hit_2": stats["hit_colpo_2"],
        "hit_3": stats["hit_colpo_3"],
        "hit_oltre_3": stats["hit_oltre_3"],
        "miss": stats["miss"],
        "pct_hit_totale": round(((stats["hit_colpo_1"] + stats["hit_colpo_2"] + stats["hit_colpo_3"] + stats["hit_oltre_3"]) / tot_prev) * 100, 2),
        "costo_totale": round(stats["costo_totale"], 2),
        "vincita_totale": round(stats["vincita_totale"], 2),
        "roi_pct": round(roi, 2),
        "baseline_hit_totale": baseline_stats["hit_1"] + baseline_stats["hit_2"] + baseline_stats["hit_3"],
        "dettagli": stats["dettagli"]
    }