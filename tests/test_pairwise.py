"""Tes pairwise (PICT 2-way) untuk watchlist/alert + verdict risiko.

19 kasus dari matriks pairwise 6 Des 2026 (skill pict_test_designer):
31.104 kombinasi mentah -> 19 kasus, cakupan pasangan 355/355.
Setiap kasus menjalankan watchlist.check DAN risk_scorer.score_pool
dengan baseline scorer tetap: umur pool 72 jam (+0), volume rasio
1,25x likuiditas dengan buys>0 (+0), top-10 holder 15% (+0),
freeze authority saat ini tidak ada, tanpa transfer fee/hook.

Nilai representatif: LiquidityBand Healthy=$60.000 (+0),
Thin=$2.000 (+18), Missing=None (+8); PriceMove Under30=+29,9% /
Over30=+30,0% (boundary >=30%); LiqMove Under40=+39,9% /
Over40=+40,0% (boundary >=40%); PegState OnPeg=deviasi 0,05% (+0),
Depeg=deviasi 3% (+25). AuthorityChange FreezeOnly/Both berarti
prev freeze != current (prev ada, kini dicabut); MintOnly/Both
berarti prev mint authority != mint authority saat ini.
TokenData ~Missing: fetch watchlist mengembalikan None dan
likuiditas pool scorer None; token scorer tetap membawa
symbol/harga/mint untuk deteksi stablecoin (baseline konsentrasi
dipegang +0 di semua kasus, sesuai matriks).
"""

import json
import os
import sys
import tempfile

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

import risk_scorer
import watchlist as wl_mod

MINT = "MintPICT1111111111111111111111111111111111"
USDC_MINT = "EPjFWdd5AufqSSqeM2qN1xzybapC8G4wEGGkZwyTDt1v"
AUTH_NEW = "MintAuthBaru111111111111111111111111111111"
AUTH_OLD = "MintAuthLama111111111111111111111111111111"
FREEZE_OLD = "FreezeLama1111111111111111111111111111111"
DELEGATE = "Delegate111111111111111111111111111111111"

# (TokenData, PrevState, PriceMove, LiqMove, Inspection,
#  AuthorityChange, Stablecoin, LiquidityBand, MintAuthority,
#  PermanentDelegate, PegState, alert_substrings, score, verdict)
CASES = [
    ("Present", "FirstRun", "Uncomputable", "Uncomputable", "Available", "None", "Known", "Healthy", "Revoked", "Absent", "OnPeg", [], 0, "LOLOS"),
    ("Present", "HasPrev", "Under30", "Under40", "Available", "MintOnly", "Suspect", "Thin", "Active", "Present", "NotApplicable", ["mint authority BERUBAH"], 93, "DITOLAK"),
    ("Present", "HasPrev", "Over30", "Over40", "~Unavailable", "None", "Known", "Missing", "Revoked", "Present", "Depeg", ["harga bergerak", "likuiditas berubah"], 39, "WASPADA"),
    ("~Missing", "HasPrev", "Uncomputable", "Uncomputable", "Available", "FreezeOnly", "Regular", "Missing", "Active", "Absent", "NotApplicable", ["tidak ada data token", "freeze authority BERUBAH"], 43, "WASPADA"),
    ("Present", "HasPrev", "Over30", "Over40", "Available", "Both", "Suspect", "Healthy", "Active", "Absent", "NotApplicable", ["harga bergerak", "likuiditas berubah", "mint authority BERUBAH", "freeze authority BERUBAH"], 45, "WASPADA"),
    ("~Missing", "FirstRun", "Uncomputable", "Uncomputable", "~Unavailable", "None", "Suspect", "Missing", "Revoked", "Present", "NotApplicable", ["tidak ada data token"], 24, "LOLOS"),
    ("Present", "HasPrev", "Under30", "Under40", "~Unavailable", "None", "Known", "Thin", "Active", "Absent", "OnPeg", [], 24, "LOLOS"),
    ("Present", "HasPrev", "Under30", "Under40", "Available", "FreezeOnly", "Known", "Healthy", "Revoked", "Present", "Depeg", ["freeze authority BERUBAH"], 35, "WASPADA"),
    ("Present", "HasPrev", "Under30", "Over40", "Available", "Both", "Regular", "Thin", "Revoked", "Present", "NotApplicable", ["likuiditas berubah", "mint authority BERUBAH", "freeze authority BERUBAH"], 48, "DITOLAK"),
    ("~Missing", "HasPrev", "Uncomputable", "Uncomputable", "Available", "MintOnly", "Known", "Missing", "Revoked", "Absent", "Depeg", ["tidak ada data token", "mint authority BERUBAH"], 33, "LOLOS"),
    ("Present", "HasPrev", "Over30", "Under40", "Available", "Both", "Known", "Missing", "Revoked", "Present", "OnPeg", ["harga bergerak", "mint authority BERUBAH", "freeze authority BERUBAH"], 18, "LOLOS"),
    ("Present", "FirstRun", "Uncomputable", "Uncomputable", "Available", "None", "Known", "Thin", "Active", "Absent", "Depeg", [], 48, "WASPADA"),
    ("Present", "HasPrev", "Over30", "Under40", "Available", "MintOnly", "Regular", "Healthy", "Revoked", "Absent", "NotApplicable", ["harga bergerak", "mint authority BERUBAH"], 0, "LOLOS"),
    ("Present", "HasPrev", "Over30", "Over40", "Available", "FreezeOnly", "Known", "Thin", "Revoked", "Absent", "OnPeg", ["harga bergerak", "likuiditas berubah", "freeze authority BERUBAH"], 18, "LOLOS"),
    ("Present", "FirstRun", "Uncomputable", "Uncomputable", "~Unavailable", "None", "Regular", "Healthy", "Revoked", "Absent", "NotApplicable", [], 6, "LOLOS"),
    ("~Missing", "HasPrev", "Uncomputable", "Uncomputable", "Available", "Both", "Known", "Missing", "Revoked", "Absent", "OnPeg", ["tidak ada data token", "mint authority BERUBAH", "freeze authority BERUBAH"], 8, "LOLOS"),
    ("Present", "HasPrev", "Under30", "Over40", "Available", "MintOnly", "Known", "Missing", "Revoked", "Absent", "OnPeg", ["likuiditas berubah", "mint authority BERUBAH"], 8, "LOLOS"),
    ("Present", "HasPrev", "Under30", "Under40", "Available", "FreezeOnly", "Suspect", "Healthy", "Revoked", "Absent", "NotApplicable", ["freeze authority BERUBAH"], 10, "LOLOS"),
    ("Present", "HasPrev", "Under30", "Under40", "Available", "Both", "Known", "Healthy", "Revoked", "Absent", "Depeg", ["mint authority BERUBAH", "freeze authority BERUBAH"], 25, "LOLOS"),
]


def _stable_identity(stablecoin, peg):
    if stablecoin == "Known":
        return USDC_MINT, "USDC", (1.0005 if peg == "OnPeg" else 0.97)
    if stablecoin == "Suspect":
        return "MintTiruan111111111111111111111111111111", "USDC", 1.0
    return "MintBiasa1111111111111111111111111111111", "ABC", 0.5


def _run_case(case):
    (tokendata, prevstate, pricemv, liqmv, inspection, authchg,
     stablecoin, liqband, mintauth, delegate, peg,
     exp_alerts, exp_score, exp_verdict) = case

    cur_mint = AUTH_NEW if mintauth == "Active" else None
    if authchg in ("MintOnly", "Both"):
        prev_mint = AUTH_OLD
    else:
        prev_mint = cur_mint
    prev_freeze = FREEZE_OLD if authchg in ("FreezeOnly", "Both") else None

    price = 1.0 * (1.30 if pricemv == "Over30" else 1.299)
    liq = 10000.0 * (1.40 if liqmv == "Over40" else 1.399)

    def fetch_token(mint):
        if tokendata == "~Missing":
            return None
        return {"price_usd": price, "liquidity_usd": liq}

    if inspection == "Available":
        insp = {"available": True, "mint_authority": cur_mint,
                "freeze_authority": None,
                "permanent_delegate": DELEGATE if delegate == "Present" else None,
                "transfer_fee_bps": None, "transfer_hook": False,
                "default_account_state_frozen": False,
                "non_transferable": False}
    else:
        insp = {"available": False, "error": "RPC tidak terjangkau (uji pairwise)"}

    with tempfile.TemporaryDirectory() as d:
        path = os.path.join(d, "watchlist.json")
        state = {}
        if prevstate == "HasPrev":
            state[MINT] = {"price_usd": 1.0, "liquidity_usd": 10000.0,
                           "mint_authority": prev_mint,
                           "freeze_authority": prev_freeze,
                           "seen_at": "2026-12-06 00:00 UTC"}
        with open(path, "w") as f:
            json.dump({"mints": [MINT], "price_threshold_pct": 30.0,
                       "liquidity_threshold_pct": 40.0, "state": state}, f)
        alerts = wl_mod.check(fetch_token, lambda m: insp, path=path,
                              now_iso="2026-12-07 00:00 UTC")

    alert_texts = [t for _, t in alerts]
    assert len(alert_texts) == len(exp_alerts), \
        f"alert count {alert_texts} != {exp_alerts}"
    for sub in exp_alerts:
        assert any(sub in t for t in alert_texts), \
            f"alert '{sub}' tidak ditemukan di {alert_texts}"

    band_liq = {"Healthy": 60000.0, "Thin": 2000.0, "Missing": None}[liqband]
    smint, ssym, sprice = _stable_identity(stablecoin, peg)
    pool = {"liquidity_usd": band_liq, "age_hours": 72,
            "volume_24h_usd": (band_liq * 1.25 if band_liq else 5000.0),
            "buys_24h": 100, "price_usd": sprice, "base_mint": smint}
    token = {"top10_pct": 15, "symbol": ssym, "price_usd": sprice,
             "mint": smint}
    s = risk_scorer.score_pool(pool, token=token, inspection=insp)
    assert s["score"] == exp_score, \
        f"skor {s['score']} != {exp_score}; reasons={s['reasons']}"
    assert s["verdict"] == exp_verdict, \
        f"verdict {s['verdict']} != {exp_verdict}"


def test_pairwise_matrix_19_cases():
    for i, case in enumerate(CASES, 1):
        try:
            _run_case(case)
        except AssertionError as e:
            raise AssertionError(f"kasus PICT #{i} gagal: {e}")


if __name__ == "__main__":
    test_pairwise_matrix_19_cases()
    print("pairwise tests OK (19 kasus PICT)")
