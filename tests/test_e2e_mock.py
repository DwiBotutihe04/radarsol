import os
import sys
import tempfile
from datetime import datetime, timezone

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

import brief_html
import explainer
import main as cli
import watchlist as wl_mod
from cg_client import CoinGeckoClient, CoinGeckoError
from mock import fixtures as fx
from solana_rpc import SolanaInspector

NOW = datetime(2026, 12, 3, 16, 0, tzinfo=timezone.utc)


def _clients():
    return CoinGeckoClient(mock=True, now=NOW), SolanaInspector(mock=True)


def test_scout_mock_ranks_clean_first_rug_last():
    cg, insp = _clients()
    scored = cli.run_scout(cg, insp, limit=10, min_liq=1000)
    mints = [s["pool"]["base_mint"] for s in scored]
    assert mints[0] == fx.MINT_CLEAN, mints
    assert scored[0]["score"]["verdict"] == "LOLOS"
    rug = [s for s in scored if s["pool"]["base_mint"] == fx.MINT_RUG][0]
    assert rug["score"]["verdict"] == "DITOLAK"
    fee = [s for s in scored if s["pool"]["base_mint"] == fx.MINT_FEETRAP][0]
    assert fee["score"]["hard_fail"]


def test_cek_memo_mock_contains_sources_and_verdict():
    cg, insp = _clients()
    token = cg.token(fx.MINT_RUG)
    inspection = insp.inspect_mint(fx.MINT_RUG)
    import risk_scorer
    pool = cg.search_pools(fx.MINT_RUG)[0]
    score = risk_scorer.score_pool(pool, token=token, inspection=inspection,
                                   top_holders=cg.top_holders(fx.MINT_RUG))
    memo = explainer.memo_cek(token, inspection, score, pool=pool)
    assert "DITOLAK" in memo
    assert "Mint authority masih aktif" in memo
    assert "CoinGecko" in memo and "Solana RPC" in memo
    assert "mock fixture" in memo  # mock tidak pernah diklaim live


def test_watch_detects_authority_change():
    cg, insp = _clients()
    with tempfile.TemporaryDirectory() as d:
        path = os.path.join(d, "watchlist.json")
        wl_mod.add(fx.MINT_CLEAN, path=path)
        # run pertama: snapshot bersih
        alerts = wl_mod.check(lambda m: cg.token(m),
                              lambda m: insp.inspect_mint(m), path=path)
        assert alerts == []
        # run kedua: mint authority tiba-tiba muncul
        def evil_inspect(m):
            r = dict(insp.inspect_mint(m))
            r["mint_authority"] = fx.DEV_WALLET
            return r
        alerts = wl_mod.check(lambda m: cg.token(m), evil_inspect, path=path)
        assert any("BERUBAH" in t for _, t in alerts)


def test_brief_html_single_file_with_attribution():
    cg, insp = _clients()
    scored = cli.run_scout(cg, insp, limit=5, min_liq=1000)
    doc = brief_html.render_brief(scored, fetched_at="2026-12-03 16:00 UTC",
                                  sol=cg.sol_price(), mock=True)
    assert doc.startswith("<!DOCTYPE html>")
    assert "MODE MOCK" in doc and "CoinGecko" in doc
    assert "http://" not in doc and "https://" not in doc  # satu file, tanpa aset eksternal


def test_live_without_key_degrades_gracefully():
    cg = CoinGeckoClient(api_key="", mock=False)
    try:
        cg.new_pools()
        assert False, "harus melempar CoinGeckoError"
    except CoinGeckoError as e:
        assert "COINGECKO_API_KEY" in str(e) and "--mock" in str(e)
    # CLI live scout tanpa key: exit code 2, pesan jelas, tanpa traceback.
    # RADARSOL_NO_DOTENV mengisolasi tes dari .env lokal pengembang/juri —
    # tanpa itu, load_dotenv memuat key asli dan scout live benar-benar jalan.
    old = os.environ.pop("COINGECKO_API_KEY", None)
    old_no_dotenv = os.environ.get("RADARSOL_NO_DOTENV")
    os.environ["RADARSOL_NO_DOTENV"] = "1"
    try:
        rc = cli.main(["scout"])
        assert rc == 2
    finally:
        if old is not None:
            os.environ["COINGECKO_API_KEY"] = old
        if old_no_dotenv is None:
            os.environ.pop("RADARSOL_NO_DOTENV", None)
        else:
            os.environ["RADARSOL_NO_DOTENV"] = old_no_dotenv


if __name__ == "__main__":
    test_scout_mock_ranks_clean_first_rug_last()
    test_cek_memo_mock_contains_sources_and_verdict()
    test_watch_detects_authority_change()
    test_brief_html_single_file_with_attribution()
    test_live_without_key_degrades_gracefully()
    print("e2e mock tests OK")
