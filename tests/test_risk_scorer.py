import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

import risk_scorer


def pool(liq=80000, age=72, vol=100000, buys=100):
    return {"liquidity_usd": liq, "age_hours": age,
            "volume_24h_usd": vol, "buys_24h": buys}


def insp(mint_auth=None, freeze_auth=None, delegate=None, fee=None, **kw):
    d = {"available": True, "mint_authority": mint_auth,
         "freeze_authority": freeze_auth, "permanent_delegate": delegate,
         "transfer_fee_bps": fee, "transfer_hook": None,
         "default_account_state_frozen": False, "non_transferable": False,
         "largest_accounts": []}
    d.update(kw)
    return d


def test_clean_pool_lolos():
    s = risk_scorer.score_pool(pool(), token={"top10_pct": 15}, inspection=insp())
    assert s["verdict"] == "LOLOS", s
    assert s["score"] < 35


def test_mint_authority_is_biggest_single_penalty():
    clean = risk_scorer.score_pool(pool(), token={"top10_pct": 15}, inspection=insp())
    risky = risk_scorer.score_pool(pool(), token={"top10_pct": 15},
                                   inspection=insp(mint_auth="Dev111"))
    assert risky["score"] - clean["score"] == 35
    assert any("Mint authority" in t for _, t in risky["reasons"])


def test_permanent_delegate_hard_fail():
    s = risk_scorer.score_pool(pool(), token={"top10_pct": 15},
                               inspection=insp(delegate="Dev111"))
    assert s["hard_fail"] and s["verdict"] == "DITOLAK"


def test_tiny_liquidity_and_concentration_ditolak():
    s = risk_scorer.score_pool(pool(liq=800, age=0.5, vol=500, buys=3),
                               token={"top10_pct": 71},
                               inspection=insp(mint_auth="Dev111"),
                               top_holders=[{"pct": 45.0}])
    assert s["verdict"] == "DITOLAK" and s["score"] >= 65


def test_missing_data_adds_uncertainty_not_crash():
    s = risk_scorer.score_pool({"liquidity_usd": None, "age_hours": None,
                                "volume_24h_usd": None, "buys_24h": None},
                               token=None, inspection=None)
    assert 0 < s["score"] <= 100
    assert any("tidak ada data" in t for _, t in s["reasons"])


def test_reasons_are_indonesian_and_scored():
    s = risk_scorer.score_pool(pool(liq=3000), token={"top10_pct": 40},
                               inspection=insp(freeze_auth="Dev111"))
    assert s["reasons"] and all(isinstance(p, int) for p, _ in s["reasons"])


USDC = "EPjFWdd5AufqSSqeM2qN1xzybapC8G4wEGGkZwyTDt1v"


def test_known_stablecoin_not_punished_for_issuer_authorities():
    # Kalibrasi live 4 Des 2026: USDC terskor 56 WASPADA sebelum konteks
    # stablecoin — mint/freeze authority issuer bukan sinyal rug.
    s = risk_scorer.score_pool(
        pool(liq=5_400_000, age=5000, vol=11_000_000, buys=5000),
        token={"mint": USDC, "symbol": "USDC", "price_usd": 1.0001,
               "top10_pct": 55},
        inspection=insp(mint_auth="CircleMint", freeze_auth="CircleFreeze"),
        top_holders=[{"pct": 30.0}])
    assert s["stablecoin"] == "known", s
    assert s["verdict"] == "LOLOS", s
    assert any("Peg sehat" in t for _, t in s["reasons"])
    assert not any(p == 35 for p, _ in s["reasons"])


def test_known_stablecoin_depeg_is_penalized():
    s = risk_scorer.score_pool(
        pool(liq=5_400_000, age=5000, vol=11_000_000, buys=5000),
        token={"mint": USDC, "symbol": "USDC", "price_usd": 0.965,
               "top10_pct": 20},
        inspection=insp(mint_auth="CircleMint", freeze_auth="CircleFreeze"))
    assert any("depeg" in t for _, t in s["reasons"]), s
    assert s["score"] >= 25


def test_suspect_stablecoin_symbol_scored_as_normal_token():
    s = risk_scorer.score_pool(
        pool(),
        token={"mint": "FakeMint1111111111111111111111111111111111",
               "symbol": "USDC", "price_usd": 1.0, "top10_pct": 15},
        inspection=insp(mint_auth="Dev111"))
    assert s["stablecoin"] == "suspect", s
    assert any("tiruan" in t for _, t in s["reasons"])
    assert any(p == 35 for p, _ in s["reasons"])  # mint authority penuh


def test_known_stablecoin_permanent_delegate_not_hard_fail():
    # PYUSD memakai permanent delegate sebagai mekanisme seizure
    # teregulasi — dinyatakan eksplisit (+10), bukan hard-fail rug.
    s = risk_scorer.score_pool(
        pool(liq=17_000_000, age=9000, vol=20_000_000, buys=9000),
        token={"mint": "2b1kV6DkPAnxd5ixfnxCpjxmKwqjjaYmCZfHsFu24GXo",
               "symbol": "PYUSD", "price_usd": 0.9994, "top10_pct": 40},
        inspection=insp(mint_auth="PaxosMint", freeze_auth="PaxosFreeze",
                        delegate="PaxosDelegate"))
    assert not s["hard_fail"], s
    assert any("Permanent delegate issuer" in t for _, t in s["reasons"])


def test_concentration_missing_reason_names_rpc_limit():
    s = risk_scorer.score_pool(
        pool(), token={"top10_pct": None},
        inspection=insp(largest_error="HTTP Error 429: Too Many Requests"))
    assert any("getTokenLargestAccounts" in t for _, t in s["reasons"]), s


def test_near_zero_volume_penalized():
    quiet = risk_scorer.score_pool(pool(vol=5.0, buys=2),
                                   token={"top10_pct": 15}, inspection=insp())
    busy = risk_scorer.score_pool(pool(vol=500.0, buys=2),
                                  token={"top10_pct": 15}, inspection=insp())
    assert quiet["score"] - busy["score"] == 6, (quiet, busy)
    assert any("nyaris nol" in t for _, t in quiet["reasons"])


def test_wash_ratio_not_stacked_on_dust_volume():
    # Regresi live 7 Des 2026: pool debu (likuiditas $0,006, volume
    # $0,26) kena +8 wash DAN +6 volume nyaris nol sekaligus.
    dust = risk_scorer.score_pool(pool(liq=0.006, vol=0.26, buys=2),
                                  token={"top10_pct": 15}, inspection=insp())
    assert not any("wash" in t for _, t in dust["reasons"]), dust
    assert any("nyaris nol" in t for _, t in dust["reasons"]), dust
    # Volume absolut cukup besar: rasio wash tetap dihukum.
    wash = risk_scorer.score_pool(pool(liq=1000, vol=9000, buys=50),
                                  token={"top10_pct": 15}, inspection=insp())
    assert any("wash" in t for _, t in wash["reasons"]), wash


if __name__ == "__main__":
    test_clean_pool_lolos()
    test_mint_authority_is_biggest_single_penalty()
    test_permanent_delegate_hard_fail()
    test_tiny_liquidity_and_concentration_ditolak()
    test_missing_data_adds_uncertainty_not_crash()
    test_reasons_are_indonesian_and_scored()
    test_known_stablecoin_not_punished_for_issuer_authorities()
    test_known_stablecoin_depeg_is_penalized()
    test_suspect_stablecoin_symbol_scored_as_normal_token()
    test_known_stablecoin_permanent_delegate_not_hard_fail()
    test_concentration_missing_reason_names_rpc_limit()
    test_near_zero_volume_penalized()
    test_wash_ratio_not_stacked_on_dust_volume()
    print("risk_scorer tests OK")
