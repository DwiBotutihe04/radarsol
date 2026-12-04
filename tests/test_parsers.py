import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

import cg_client
import solana_rpc
from mock import fixtures as fx


def test_parse_pools_from_raw_fixture():
    pools = cg_client.parse_pools(fx.POOLS_RAW, "test")
    assert len(pools) == 5
    clean = pools[0]
    assert clean["base_mint"] == fx.MINT_CLEAN
    assert clean["liquidity_usd"] == 85240.55
    assert clean["buys_24h"] == 842


def test_parse_token_and_holders():
    tok = cg_client.parse_token(fx.TOKENS_RAW[fx.MINT_RUG], "test")
    assert tok["symbol"] == "RUGX" and tok["top10_pct"] == 71.5
    holders = cg_client.parse_top_holders(fx.TOP_HOLDERS_RAW[fx.MINT_RUG], "test")
    assert holders[0]["pct"] == 45.0


def test_inspector_clean_mint():
    parsed = solana_rpc.parse_mint_account(fx.RPC_ACCOUNTS_RAW[fx.MINT_CLEAN])
    assert parsed["exists"] and parsed["program"] == "spl-token"
    assert parsed["mint_authority"] is None and parsed["freeze_authority"] is None


def test_inspector_token2022_extensions():
    parsed = solana_rpc.parse_mint_account(fx.RPC_ACCOUNTS_RAW[fx.MINT_FEETRAP])
    assert parsed["program"] == "token-2022"
    assert parsed["permanent_delegate"] == fx.DEV_WALLET
    assert parsed["transfer_fee_bps"] == 500
    assert "permanentDelegate" in parsed["extensions"]


def test_inspector_missing_account():
    parsed = solana_rpc.parse_mint_account({"result": {"value": None}})
    assert parsed == {"exists": False}


def test_largest_accounts_pct_and_zero_filter():
    raw = {"result": {"value": [
        {"address": "A", "uiAmount": 50.0},
        {"address": "B", "uiAmount": 0},
        {"address": "C", "uiAmount": 10.0},
    ]}}
    out = solana_rpc.parse_largest_accounts(raw, supply_ui=100.0)
    assert [o["address"] for o in out] == ["A", "C"]
    assert out[0]["pct"] == 50.0


def test_mint_validation():
    assert solana_rpc.is_valid_mint(fx.MINT_CLEAN)
    assert not solana_rpc.is_valid_mint("bukan mint!!")
    assert not solana_rpc.is_valid_mint("0OIl" * 11)


def test_mock_inspector_end_to_end():
    insp = solana_rpc.SolanaInspector(mock=True).inspect_mint(fx.MINT_RUG)
    assert insp["available"] and insp["mint_authority"] == fx.DEV_WALLET
    bad = solana_rpc.SolanaInspector(mock=True).inspect_mint("x")
    assert not bad["available"]


if __name__ == "__main__":
    test_parse_pools_from_raw_fixture()
    test_parse_token_and_holders()
    test_inspector_clean_mint()
    test_inspector_token2022_extensions()
    test_inspector_missing_account()
    test_largest_accounts_pct_and_zero_filter()
    test_mint_validation()
    test_mock_inspector_end_to_end()
    print("parser/inspector tests OK")
