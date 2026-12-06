"""Tes pemilihan pool utama cmd_cek.

Regresi live 7 Des 2026: cek TESLA memilih pool meteora-damm-v2
berlikuiditas $0,006 (hasil search pertama) padahal pool pumpswap
token yang sama berlikuiditas $11.613 — skor cek 57 vs skor scout
34 untuk token yang sama. Pool utama harus likuiditas tertinggi,
dengan base_mint == mint didahulukan.
"""

import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

import main

MINT = "FrrhyEYsxygXtUkJo5FeHkU5BwWYscgHz9yfxMfQpnwR"


def test_pick_highest_liquidity_base_pool():
    found = [
        {"base_mint": MINT, "liquidity_usd": 0.006, "dex": "meteora-damm-v2"},
        {"base_mint": MINT, "liquidity_usd": 11613, "dex": "pumpswap"},
        {"base_mint": MINT, "liquidity_usd": 500, "dex": "raydium"},
    ]
    picked = main._pick_main_pool(found, MINT)
    assert picked["dex"] == "pumpswap", picked


def test_base_mint_preferred_over_quote_side_pool():
    found = [
        {"base_mint": "MintLain111", "liquidity_usd": 999999, "dex": "raydium"},
        {"base_mint": MINT, "liquidity_usd": 100, "dex": "pump-fun"},
    ]
    picked = main._pick_main_pool(found, MINT)
    assert picked["dex"] == "pump-fun", picked


def test_none_liquidity_treated_as_smallest_and_empty_ok():
    assert main._pick_main_pool([], MINT) is None
    found = [
        {"base_mint": MINT, "liquidity_usd": None, "dex": "tanpa-data"},
        {"base_mint": MINT, "liquidity_usd": 10, "dex": "kecil"},
    ]
    assert main._pick_main_pool(found, MINT)["dex"] == "kecil"


if __name__ == "__main__":
    test_pick_highest_liquidity_base_pool()
    test_base_mint_preferred_over_quote_side_pool()
    test_none_liquidity_treated_as_smallest_and_empty_ok()
    print("main_pool tests OK")
