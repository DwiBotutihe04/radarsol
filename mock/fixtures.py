"""Fixture mock RadarSol — bentuk respons mentah CoinGecko onchain + Solana RPC.

Semua angka di file ini adalah data rekaman/contoh untuk mode --mock.
Mode mock selalu dilabeli "mock fixture" di output; tidak pernah diklaim live.
Mint di bawah adalah alamat contoh berformat base58 valid, bukan token sungguhan.
"""

# Mint contoh (base58 valid, 44 karakter, bukan token nyata)
MINT_CLEAN = "KSoLx7fQm2vR8nTb4Wc9pZd3Hj6Ys5Ag1Ue8Kq2Mn4"   # KucingSol — bersih
MINT_RUG = "RUGx8kP3mN7vQ2wZ9tYb5Hc4Jd6Fs1Ag3Ue7Kq8Mn2P"     # RugRocket — mint authority hidup
MINT_FEETRAP = "FEEt9mQ4vR7nTb3Wc8pZd5Hj2Ys6Ag9Ue1Kq4Mn7P3"  # FeeTrap — Token-2022 permanent delegate
MINT_FREEZE = "FRZb5nQ8vR2mTb7Wc3pZd9Hj4Ys6Ag1Ue8Kq5Mn3P7"   # BananaPool — freeze authority hidup
MINT_TINY = "TNYc3mQ7vR9nTb2Wc5pZd8Hj4Ys6Ag1Ue9Kq3Mn7P5"     # TinyLaunch — likuiditas sangat kecil
MINT_DXONLY = "DXon1y9mQ4vR7nTb3Wc8pZd5Hj2Ys6Ag9Ue1Kq4Mn7"   # DxOnly — hanya terlihat di DexPaprika
WSOL = "So11111111111111111111111111111111111111112"

POOLS_RAW = {
    "data": [
        {
            "id": "solana_PoolClean111111111111111111111111111111",
            "type": "pool",
            "attributes": {
                "address": "PoolClean111111111111111111111111111111",
                "name": "KSOL / SOL",
                "base_token_price_usd": "0.004210",
                "reserve_in_usd": "85240.55",
                "fdv_usd": "4210000.00",
                "market_cap_usd": "3980000.00",
                "volume_usd": {"h24": "412300.00"},
                "transactions": {"h24": {"buys": 842, "sells": 631}},
                "price_change_percentage": {"h24": "12.40"},
                "pool_created_at": "2026-12-02T06:00:00Z",
            },
            "relationships": {
                "base_token": {"data": {"id": f"solana_{MINT_CLEAN}", "type": "token"}},
                "dex": {"data": {"id": "raydium", "type": "dex"}},
            },
        },
        {
            "id": "solana_PoolRug11111111111111111111111111111111",
            "type": "pool",
            "attributes": {
                "address": "PoolRug11111111111111111111111111111111",
                "name": "RUGX / SOL",
                "base_token_price_usd": "0.000031",
                "reserve_in_usd": "3120.10",
                "fdv_usd": "31000.00",
                "market_cap_usd": "31000.00",
                "volume_usd": {"h24": "96400.00"},
                "transactions": {"h24": {"buys": 410, "sells": 388}},
                "price_change_percentage": {"h24": "210.00"},
                "pool_created_at": "2026-12-03T14:00:00Z",
            },
            "relationships": {
                "base_token": {"data": {"id": f"solana_{MINT_RUG}", "type": "token"}},
                "dex": {"data": {"id": "pumpfun", "type": "dex"}},
            },
        },
        {
            "id": "solana_PoolFee11111111111111111111111111111111",
            "type": "pool",
            "attributes": {
                "address": "PoolFee11111111111111111111111111111111",
                "name": "FEE / SOL",
                "base_token_price_usd": "0.001120",
                "reserve_in_usd": "19850.00",
                "fdv_usd": "1120000.00",
                "market_cap_usd": "980000.00",
                "volume_usd": {"h24": "22100.00"},
                "transactions": {"h24": {"buys": 96, "sells": 121}},
                "price_change_percentage": {"h24": "-18.20"},
                "pool_created_at": "2026-12-01T09:30:00Z",
            },
            "relationships": {
                "base_token": {"data": {"id": f"solana_{MINT_FEETRAP}", "type": "token"}},
                "dex": {"data": {"id": "orca", "type": "dex"}},
            },
        },
        {
            "id": "solana_PoolFrz11111111111111111111111111111111",
            "type": "pool",
            "attributes": {
                "address": "PoolFrz11111111111111111111111111111111",
                "name": "BNNA / SOL",
                "base_token_price_usd": "0.000860",
                "reserve_in_usd": "25400.00",
                "fdv_usd": "860000.00",
                "market_cap_usd": "790000.00",
                "volume_usd": {"h24": "18750.00"},
                "transactions": {"h24": {"buys": 143, "sells": 117}},
                "price_change_percentage": {"h24": "4.10"},
                "pool_created_at": "2026-11-30T12:00:00Z",
            },
            "relationships": {
                "base_token": {"data": {"id": f"solana_{MINT_FREEZE}", "type": "token"}},
                "dex": {"data": {"id": "raydium", "type": "dex"}},
            },
        },
        {
            "id": "solana_PoolTiny1111111111111111111111111111111",
            "type": "pool",
            "attributes": {
                "address": "PoolTiny1111111111111111111111111111111",
                "name": "TNY / SOL",
                "base_token_price_usd": "0.000004",
                "reserve_in_usd": "812.40",
                "fdv_usd": "4000.00",
                "market_cap_usd": "4000.00",
                "volume_usd": {"h24": "530.00"},
                "transactions": {"h24": {"buys": 9, "sells": 2}},
                "price_change_percentage": {"h24": "45.00"},
                "pool_created_at": "2026-12-03T15:45:00Z",
            },
            "relationships": {
                "base_token": {"data": {"id": f"solana_{MINT_TINY}", "type": "token"}},
                "dex": {"data": {"id": "pumpswap", "type": "dex"}},
            },
        },
    ]
}

TOKENS_RAW = {
    MINT_CLEAN: {
        "data": {
            "id": f"solana_{MINT_CLEAN}", "type": "token",
            "attributes": {
                "address": MINT_CLEAN, "name": "KucingSol", "symbol": "KSOL",
                "decimals": 6, "price_usd": "0.004210",
                "fdv_usd": "4210000.00", "market_cap_usd": "3980000.00",
                "total_reserve_in_usd": "85240.55",
                "volume_usd": {"h24": "412300.00"},
                "holders": {"count": 12480,
                            "distribution_percentage": {"top_10": "18.20", "rest": "81.80"}},
            },
        }
    },
    MINT_RUG: {
        "data": {
            "id": f"solana_{MINT_RUG}", "type": "token",
            "attributes": {
                "address": MINT_RUG, "name": "RugRocket", "symbol": "RUGX",
                "decimals": 6, "price_usd": "0.000031",
                "fdv_usd": "31000.00", "market_cap_usd": "31000.00",
                "total_reserve_in_usd": "3120.10",
                "volume_usd": {"h24": "96400.00"},
                "holders": {"count": 312,
                            "distribution_percentage": {"top_10": "71.50", "rest": "28.50"}},
            },
        }
    },
    MINT_FEETRAP: {
        "data": {
            "id": f"solana_{MINT_FEETRAP}", "type": "token",
            "attributes": {
                "address": MINT_FEETRAP, "name": "FeeTrap", "symbol": "FEE",
                "decimals": 6, "price_usd": "0.001120",
                "fdv_usd": "1120000.00", "market_cap_usd": "980000.00",
                "total_reserve_in_usd": "19850.00",
                "volume_usd": {"h24": "22100.00"},
                "holders": {"count": 1930,
                            "distribution_percentage": {"top_10": "34.00", "rest": "66.00"}},
            },
        }
    },
    MINT_FREEZE: {
        "data": {
            "id": f"solana_{MINT_FREEZE}", "type": "token",
            "attributes": {
                "address": MINT_FREEZE, "name": "BananaPool", "symbol": "BNNA",
                "decimals": 9, "price_usd": "0.000860",
                "fdv_usd": "860000.00", "market_cap_usd": "790000.00",
                "total_reserve_in_usd": "25400.00",
                "volume_usd": {"h24": "18750.00"},
                "holders": {"count": 4210,
                            "distribution_percentage": {"top_10": "27.40", "rest": "72.60"}},
            },
        }
    },
    MINT_TINY: {
        "data": {
            "id": f"solana_{MINT_TINY}", "type": "token",
            "attributes": {
                "address": MINT_TINY, "name": "TinyLaunch", "symbol": "TNY",
                "decimals": 6, "price_usd": "0.000004",
                "fdv_usd": "4000.00", "market_cap_usd": "4000.00",
                "total_reserve_in_usd": "812.40",
                "volume_usd": {"h24": "530.00"},
                "holders": {"count": 41,
                            "distribution_percentage": {"top_10": "58.00", "rest": "42.00"}},
            },
        }
    },
}

TOP_HOLDERS_RAW = {
    MINT_CLEAN: {"data": {"attributes": {"holders": [
        {"address": "HldrClean11111111111111111111111111111111", "percentage": "3.10"},
        {"address": "HldrClean22222222222222222222222222222222", "percentage": "2.40"},
        {"address": "HldrClean33333333333333333333333333333333", "percentage": "2.05"},
    ]}}},
    MINT_RUG: {"data": {"attributes": {"holders": [
        {"address": "HldrRug1111111111111111111111111111111111", "percentage": "45.00"},
        {"address": "HldrRug2222222222222222222222222222222222", "percentage": "12.30"},
        {"address": "HldrRug3333333333333333333333333333333333", "percentage": "6.10"},
    ]}}},
    MINT_FEETRAP: {"data": {"attributes": {"holders": [
        {"address": "HldrFee1111111111111111111111111111111111", "percentage": "9.80"},
        {"address": "HldrFee2222222222222222222222222222222222", "percentage": "7.20"},
    ]}}},
    MINT_FREEZE: {"data": {"attributes": {"holders": [
        {"address": "HldrFrz1111111111111111111111111111111111", "percentage": "6.50"},
        {"address": "HldrFrz2222222222222222222222222222222222", "percentage": "4.90"},
    ]}}},
    MINT_TINY: {"data": {"attributes": {"holders": [
        {"address": "HldrTiny111111111111111111111111111111111", "percentage": "31.00"},
        {"address": "HldrTiny222222222222222222222222222222222", "percentage": "14.00"},
    ]}}},
}

SIMPLE_PRICE_RAW = {"solana": {"usd": 182.45, "usd_24h_change": 2.31}}

# Bentuk respons DexPaprika GET /networks/solana/pools/search (rekaman contoh).
# Berisi: pool KSOL yang sama dengan fixture CoinGecko (alamat identik,
# likuiditas mirip), pool RUGX yang sama tetapi likuiditas DexPaprika jauh
# berbeda (cek silang divergen), dan pool DxOnly yang TIDAK ada di fixture
# CoinGecko — penutup celah indeksasi yang diuji mode mock.
DX_POOLS_RAW = {
    "results": [
        {
            "id": "PoolClean111111111111111111111111111111",
            "dex_id": "raydium", "dex_name": "Raydium", "chain": "solana",
            "created_at": "2026-12-02T06:00:00Z",
            "volume_usd_24h": 405000.0, "transactions_24h": 1490,
            "price_usd": 0.004205, "price_change_percentage_24h": 12.1,
            "liquidity_usd": 84000.0,
            "tokens": [
                {"id": MINT_CLEAN, "name": "KucingSol", "symbol": "KSOL",
                 "chain": "solana", "decimals": 6},
                {"id": WSOL, "name": "Wrapped SOL", "symbol": "SOL",
                 "chain": "solana", "decimals": 9},
            ],
        },
        {
            "id": "PoolRug11111111111111111111111111111111",
            "dex_id": "pumpswap", "dex_name": "PumpSwap", "chain": "solana",
            "created_at": "2026-12-03T14:00:00Z",
            "volume_usd_24h": 91000.0, "transactions_24h": 805,
            "price_usd": 0.000030, "price_change_percentage_24h": 205.0,
            "liquidity_usd": 5200.0,
            "tokens": [
                {"id": MINT_RUG, "name": "RugRocket", "symbol": "RUGX",
                 "chain": "solana", "decimals": 6},
                {"id": WSOL, "name": "Wrapped SOL", "symbol": "SOL",
                 "chain": "solana", "decimals": 9},
            ],
        },
        {
            "id": "PoolDxOnly1111111111111111111111111111111",
            "dex_id": "pumpswap", "dex_name": "PumpSwap", "chain": "solana",
            "created_at": "2026-12-03T10:00:00Z",
            "volume_usd_24h": 8400.0, "transactions_24h": 64,
            "price_usd": 0.000210, "price_change_percentage_24h": 38.0,
            "liquidity_usd": 6400.0,
            "tokens": [
                {"id": MINT_DXONLY, "name": "DxOnly", "symbol": "DXON",
                 "chain": "solana", "decimals": 6},
                {"id": WSOL, "name": "Wrapped SOL", "symbol": "SOL",
                 "chain": "solana", "decimals": 9},
            ],
        },
    ],
    "has_next_page": False,
    "next_cursor": None,
}

SPL_TOKEN_PROGRAM = "TokenkegQfeZyiNwAJbNbGKPFXCWuBvf9Ss623VQ5DA"
TOKEN_2022_PROGRAM = "TokenzQdBNbLqP5VEhdkAS6EPFLC1PHnBqCXEpPxuEb"
DEV_WALLET = "DevWa11et1111111111111111111111111111111111"


def _account(owner, info):
    return {"jsonrpc": "2.0", "id": 1, "result": {"context": {"slot": 310000000},
            "value": {"data": {"parsed": {"info": info, "type": "mint"},
                               "program": "spl-token" if owner == SPL_TOKEN_PROGRAM else "spl-token-2022",
                               "space": 82},
                      "executable": False, "lamports": 1461600,
                      "owner": owner, "rentEpoch": 0}}}


RPC_ACCOUNTS_RAW = {
    MINT_CLEAN: _account(SPL_TOKEN_PROGRAM, {
        "decimals": 6, "freezeAuthority": None, "isInitialized": True,
        "mintAuthority": None, "supply": "1000000000000000"}),
    MINT_RUG: _account(SPL_TOKEN_PROGRAM, {
        "decimals": 6, "freezeAuthority": None, "isInitialized": True,
        "mintAuthority": DEV_WALLET, "supply": "1000000000000000"}),
    MINT_FEETRAP: _account(TOKEN_2022_PROGRAM, {
        "decimals": 6, "freezeAuthority": None, "isInitialized": True,
        "mintAuthority": None, "supply": "1000000000000000",
        "extensions": [
            {"extension": "permanentDelegate", "state": {"delegate": DEV_WALLET}},
            {"extension": "transferFeeConfig", "state": {
                "transferFeeConfigAuthority": DEV_WALLET,
                "withdrawWithheldAuthority": DEV_WALLET,
                "withheldAmount": "0",
                "olderTransferFee": {"epoch": 700, "maximumFee": "1000000000",
                                     "transferFeeBasisPoints": 500},
                "newerTransferFee": {"epoch": 701, "maximumFee": "1000000000",
                                     "transferFeeBasisPoints": 500}}},
        ]}),
    MINT_FREEZE: _account(SPL_TOKEN_PROGRAM, {
        "decimals": 9, "freezeAuthority": DEV_WALLET, "isInitialized": True,
        "mintAuthority": None, "supply": "1000000000000000000"}),
    MINT_TINY: _account(SPL_TOKEN_PROGRAM, {
        "decimals": 6, "freezeAuthority": None, "isInitialized": True,
        "mintAuthority": DEV_WALLET, "supply": "1000000000000000"}),
}

RPC_SUPPLY_RAW = {
    m: {"jsonrpc": "2.0", "id": 1, "result": {"context": {"slot": 310000000},
        "value": {"amount": RPC_ACCOUNTS_RAW[m]["result"]["value"]["data"]["parsed"]["info"]["supply"],
                  "decimals": RPC_ACCOUNTS_RAW[m]["result"]["value"]["data"]["parsed"]["info"]["decimals"],
                  "uiAmount": 1000000000.0, "uiAmountString": "1000000000"}}}
    for m in RPC_ACCOUNTS_RAW
}

RPC_LARGEST_RAW = {
    MINT_CLEAN: {"jsonrpc": "2.0", "id": 1, "result": {"context": {"slot": 310000000}, "value": [
        {"address": "AcctClean111111111111111111111111111111111", "amount": "31000000000000",
         "decimals": 6, "uiAmount": 31000000.0, "uiAmountString": "31000000"},
        {"address": "AcctClean222222222222222222222222222222222", "amount": "24000000000000",
         "decimals": 6, "uiAmount": 24000000.0, "uiAmountString": "24000000"},
    ]}},
    MINT_RUG: {"jsonrpc": "2.0", "id": 1, "result": {"context": {"slot": 310000000}, "value": [
        {"address": "AcctRug1111111111111111111111111111111111", "amount": "450000000000000",
         "decimals": 6, "uiAmount": 450000000.0, "uiAmountString": "450000000"},
    ]}},
}
