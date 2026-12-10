import contextlib
import io
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

import dexpaprika_client as dxc
import main as cli
import pool_merge
from cg_client import CoinGeckoClient
from mock import fixtures as fx
from solana_rpc import SolanaInspector


def test_parse_dx_pools():
    pools = dxc.parse_pools(fx.DX_POOLS_RAW, "test")
    assert len(pools) == 3
    clean = pools[0]
    assert clean["base_mint"] == fx.MINT_CLEAN  # SOL quote tidak dipilih
    assert clean["liquidity_usd"] == 84000.0
    assert clean["buys_24h"] is None  # rincian buy/sell tidak ada di DexPaprika
    assert clean["txns_24h"] == 1490
    assert clean["sources"] == ["DexPaprika"]


def test_slug_id_is_not_a_mint():
    item = {"id": "PoolX", "dex_name": "Raydium", "liquidity_usd": 5000,
            "tokens": [{"id": "usdc-usd-coin", "symbol": "USDC"},
                       {"id": "some-coin-slug", "symbol": "SLUG"}]}
    pool = dxc.parse_pool(item, "test")
    assert pool["base_mint"] is None


def test_merge_dedupe_and_divergence():
    cg = CoinGeckoClient(mock=True).megafilter_pools(limit=10, min_liquidity_usd=1000)
    dx = dxc.DexPaprikaClient(mock=True).new_pools(limit=50, min_liquidity_usd=1000)
    merged = pool_merge.merge_pools(cg, dx)
    by_addr = {p["pool_address"]: p for p in merged}
    clean = by_addr["PoolClean111111111111111111111111111111"]
    assert clean["sources"] == ["CoinGecko", "DexPaprika"]
    assert clean["dx_liquidity_usd"] == 84000.0
    assert clean["liq_divergent"] is False  # 84.000 vs 85.240, selisih kecil
    rug = by_addr["PoolRug11111111111111111111111111111111"]
    assert rug["liq_divergent"] is True  # 5.200 vs 3.120, selisih 40%
    assert "cek silang" in pool_merge.source_label(rug)
    dxonly = by_addr["PoolDxOnly1111111111111111111111111111111"]
    assert dxonly["sources"] == ["DexPaprika"]
    assert "belum terindeks CoinGecko" in pool_merge.source_label(dxonly)
    # Tidak ada duplikat alamat pool.
    addrs = [p["pool_address"] for p in merged]
    assert len(addrs) == len(set(addrs))


def test_scout_mock_includes_dx_only_pool():
    cg = CoinGeckoClient(mock=True)
    insp = SolanaInspector(mock=True)
    dx = dxc.DexPaprikaClient(mock=True)
    notes = {}
    scored = cli.run_scout(cg, insp, limit=10, min_liq=1000, dx=dx, notes=notes)
    mints = [s["pool"].get("base_mint") for s in scored]
    assert fx.MINT_DXONLY in mints
    assert notes["dx_only"] == 1 and notes["both"] == 2
    dxonly = [s for s in scored if s["pool"].get("base_mint") == fx.MINT_DXONLY][0]
    assert dxonly["token"] is None  # CoinGecko belum mengindeksnya
    assert dxonly["score"]["verdict"] in ("LOLOS", "WASPADA", "DITOLAK")


class _DownDexPaprika:
    def new_pools(self, **kw):
        raise dxc.DexPaprikaError("kuota anonim DexPaprika habis (HTTP 402)")

    def pools_for_token(self, mint):
        raise dxc.DexPaprikaError("kuota anonim DexPaprika habis (HTTP 402)")


def test_scout_survives_dexpaprika_down():
    cg = CoinGeckoClient(mock=True)
    insp = SolanaInspector(mock=True)
    notes = {}
    scored = cli.run_scout(cg, insp, limit=10, min_liq=1000,
                           dx=_DownDexPaprika(), notes=notes)
    assert scored  # scout tetap jalan berbasis CoinGecko
    assert "402" in notes["dx_note"]
    assert all(s["pool"]["sources"] == ["CoinGecko"] for s in scored)


def test_scout_reserves_slot_for_dx_only():
    cg = CoinGeckoClient(mock=True)
    insp = SolanaInspector(mock=True)
    dx = dxc.DexPaprikaClient(mock=True)
    scored = cli.run_scout(cg, insp, limit=4, min_liq=1000, dx=dx)
    mints = [s["pool"].get("base_mint") for s in scored]
    assert len(scored) == 4
    assert fx.MINT_DXONLY in mints  # tidak terpotong limit oleh pool CoinGecko


def test_cek_dx_only_mint_mock():
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        rc = cli.cmd_cek(True, fx.MINT_DXONLY)
    out = buf.getvalue()
    assert rc == 0
    assert "DexPaprika saja" in out
    assert "belum terindeks CoinGecko" in out


if __name__ == "__main__":
    test_parse_dx_pools()
    test_slug_id_is_not_a_mint()
    test_merge_dedupe_and_divergence()
    test_scout_mock_includes_dx_only_pool()
    test_scout_survives_dexpaprika_down()
    test_scout_reserves_slot_for_dx_only()
    test_cek_dx_only_mint_mock()
    print("dexpaprika tests OK")
