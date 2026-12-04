"""Klien CoinGecko onchain (Solana) — mode live + mode mock.

Mode live memakai COINGECKO_API_KEY dari environment. Kunci Analyst/Pro
memakai host pro-api dengan header x-cg-pro-api-key; bila ditolak 401/403,
klien mencoba host publik dengan x-cg-demo-api-key satu kali.
Mode mock memakai fixture rekaman di mock/fixtures.py dan selalu dilabeli
"mock fixture" pada field source — tidak pernah diklaim sebagai data live.

Tanpa API key dan tanpa --mock, metode live melempar CoinGeckoError dengan
pesan Bahasa Indonesia yang jelas (tidak crash dengan traceback).
"""

import http.client
import json
import os
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timezone

sys.path.insert(0, os.path.dirname(__file__))

NETWORK = "solana"
PRO_BASE = "https://pro-api.coingecko.com/api/v3"
DEMO_BASE = "https://api.coingecko.com/api/v3"
CACHE_TTL = 60  # detik — pola cache dari MemeRadar


class CoinGeckoError(Exception):
    """Error CoinGecko dengan pesan siap tampil (Bahasa Indonesia)."""


def _f(value, default=None):
    try:
        return float(value)
    except (TypeError, ValueError):
        return default


def _age_hours(iso_ts, now=None):
    if not iso_ts:
        return None
    try:
        dt = datetime.fromisoformat(iso_ts.replace("Z", "+00:00"))
    except ValueError:
        return None
    now = now or datetime.now(timezone.utc)
    return max(0.0, (now - dt).total_seconds() / 3600.0)


def parse_pool(item, source, now=None):
    """Ubah satu item pool format CoinGecko onchain menjadi dict RadarSol."""
    a = item.get("attributes") or {}
    rel = item.get("relationships") or {}
    base_id = ((rel.get("base_token") or {}).get("data") or {}).get("id") or ""
    mint = base_id.split("_", 1)[1] if "_" in base_id else base_id
    tx = ((a.get("transactions") or {}).get("h24") or {})
    return {
        "pool_address": a.get("address"),
        "name": a.get("name"),
        "dex": ((rel.get("dex") or {}).get("data") or {}).get("id"),
        "base_mint": mint or None,
        "price_usd": _f(a.get("base_token_price_usd")),
        "liquidity_usd": _f(a.get("reserve_in_usd")),
        "fdv_usd": _f(a.get("fdv_usd")),
        "market_cap_usd": _f(a.get("market_cap_usd")),
        "volume_24h_usd": _f((a.get("volume_usd") or {}).get("h24")),
        "buys_24h": tx.get("buys"),
        "sells_24h": tx.get("sells"),
        "price_change_24h_pct": _f((a.get("price_change_percentage") or {}).get("h24")),
        "pool_created_at": a.get("pool_created_at"),
        "age_hours": _age_hours(a.get("pool_created_at"), now=now),
        "source": source,
    }


def parse_pools(raw, source, now=None):
    return [parse_pool(it, source, now=now) for it in (raw.get("data") or [])]


def parse_token(raw, source):
    a = ((raw.get("data") or {}).get("attributes") or {})
    holders = a.get("holders") or {}
    dist = holders.get("distribution_percentage") or {}
    return {
        "mint": a.get("address"),
        "name": a.get("name"),
        "symbol": a.get("symbol"),
        "decimals": a.get("decimals"),
        "price_usd": _f(a.get("price_usd")),
        "fdv_usd": _f(a.get("fdv_usd")),
        "market_cap_usd": _f(a.get("market_cap_usd")),
        "liquidity_usd": _f(a.get("total_reserve_in_usd")),
        "volume_24h_usd": _f((a.get("volume_usd") or {}).get("h24")),
        "holders_count": holders.get("count"),
        "top10_pct": _f(dist.get("top_10")),
        "source": source,
    }


def parse_top_holders(raw, source):
    holders = (((raw.get("data") or {}).get("attributes") or {}).get("holders") or [])
    out = []
    for h in holders:
        out.append({"address": h.get("address"),
                    "pct": _f(h.get("percentage")),
                    "source": source})
    return out


class CoinGeckoClient:
    def __init__(self, api_key=None, mock=False, now=None):
        if api_key is None and not os.environ.get("COINGECKO_API_KEY"):
            from envload import load_dotenv
            load_dotenv()
        self.api_key = api_key if api_key is not None else os.environ.get("COINGECKO_API_KEY")
        self.mock = mock
        self.now = now  # injeksi waktu untuk tes deterministik
        self._cache = {}
        self._demo_fallback_tried = False
        if mock:
            from mock import fixtures
            self._fx = fixtures

    # ---------- transport ----------
    def _get(self, path, params=None):
        if self.mock:
            raise CoinGeckoError("internal: _get tidak dipakai di mode mock")
        if not self.api_key:
            raise CoinGeckoError(
                "COINGECKO_API_KEY belum diatur. Atur di file .env, atau jalankan "
                "dengan --mock untuk memakai data rekaman tanpa API key.")
        qs = ("?" + urllib.parse.urlencode(params)) if params else ""
        cache_key = path + qs
        hit = self._cache.get(cache_key)
        if hit and time.time() - hit[0] < CACHE_TTL:
            return hit[1]
        last_err = None
        attempts = [(PRO_BASE, "x-cg-pro-api-key")]
        if not self._demo_fallback_tried:
            attempts.append((DEMO_BASE, "x-cg-demo-api-key"))
        for base, header in attempts:
            req = urllib.request.Request(
                base + path + qs,
                headers={header: self.api_key, "Accept": "application/json",
                         "User-Agent": "RadarSol/0.1 (+hackathon)"})
            try:
                with urllib.request.urlopen(req, timeout=20) as resp:
                    data = json.load(resp)
                self._cache[cache_key] = (time.time(), data)
                return data
            except urllib.error.HTTPError as e:
                last_err = e
                if e.code in (401, 403) and base == PRO_BASE:
                    self._demo_fallback_tried = True
                    continue
                break
            except (OSError, http.client.HTTPException,
                    json.JSONDecodeError) as e:
                last_err = e
                break
        raise CoinGeckoError(
            f"CoinGecko API tidak bisa dihubungi ({last_err}). "
            "Cek koneksi/API key, atau jalankan dengan --mock.")

    def _source(self, endpoint):
        return f"CoinGecko onchain {endpoint}" + (" [mock fixture]" if self.mock else "")

    # ---------- endpoint ----------
    def new_pools(self, limit=20):
        if self.mock:
            raw = self._fx.POOLS_RAW
            return parse_pools(raw, self._source("new_pools"), now=self.now)[:limit]
        raw = self._get(f"/onchain/networks/{NETWORK}/new_pools",
                        {"page": 1, "include": "base_token,dex"})
        return parse_pools(raw, self._source("new_pools"), now=self.now)[:limit]

    def megafilter_pools(self, limit=20, min_liquidity_usd=1000):
        """Scout utama. Bila megafilter tidak tersedia di key, fallback new_pools."""
        if self.mock:
            pools = self.new_pools(limit=50)
            return [p for p in pools if (p["liquidity_usd"] or 0) >= min_liquidity_usd][:limit]
        try:
            raw = self._get("/onchain/pools/megafilter", {
                "networks": NETWORK, "sort": "pool_created_at_desc",
                "page": 1, "include": "base_token,dex"})
            pools = parse_pools(raw, self._source("megafilter"), now=self.now)
        except CoinGeckoError:
            pools = self.new_pools(limit=50)
        return [p for p in pools if (p["liquidity_usd"] or 0) >= min_liquidity_usd][:limit]

    def token(self, mint):
        if self.mock:
            raw = self._fx.TOKENS_RAW.get(mint)
            if raw is None:
                return None
            return parse_token(raw, self._source("tokens"))
        raw = self._get(f"/onchain/networks/{NETWORK}/tokens/{mint}",
                        {"include": "top_pools"})
        return parse_token(raw, self._source("tokens"))

    def top_holders(self, mint):
        if self.mock:
            raw = self._fx.TOP_HOLDERS_RAW.get(mint)
            if raw is None:
                return []
            return parse_top_holders(raw, self._source("top_holders"))
        try:
            raw = self._get(f"/onchain/networks/{NETWORK}/tokens/{mint}/top_holders")
        except CoinGeckoError:
            return []  # pemanggil melabeli konsentrasi dari RPC sebagai fallback
        return parse_top_holders(raw, self._source("top_holders"))

    def search_pools(self, query):
        if self.mock:
            q = query.lower()
            return [p for p in self.new_pools(limit=50)
                    if q in (p["name"] or "").lower() or q == (p["base_mint"] or "").lower()]
        raw = self._get("/onchain/search/pools", {"query": query, "network": NETWORK})
        return parse_pools(raw, self._source("search/pools"), now=self.now)

    def sol_price(self):
        if self.mock:
            d = self._fx.SIMPLE_PRICE_RAW["solana"]
            return {"usd": d["usd"], "change_24h_pct": d["usd_24h_change"],
                    "source": self._source("simple/price")}
        raw = self._get("/simple/price", {"ids": "solana", "vs_currencies": "usd",
                                          "include_24hr_change": "true"})
        d = raw.get("solana") or {}
        return {"usd": d.get("usd"), "change_24h_pct": d.get("usd_24h_change"),
                "source": self._source("simple/price")}
