"""Klien DexPaprika (Solana) — sumber data kedua RadarSol, read-only.

DexPaprika mengindeks pool DEX langsung dari chain (11 DEX Solana,
termasuk PumpSwap), jadi pool yang belum terindeks CoinGecko tetap bisa
terdeteksi. Batas jujurnya dinyatakan apa adanya: tier keyless/gratis
DexPaprika tidak melihat pool berumur <1 jam (pool semuda itu hanya
tampil di plan berbayar), dan kuota anonim per-IP terbatas — bila API
menjawab 402/403, klien melempar DexPaprikaError dan pemanggil melabeli
sumber ini "tidak tersedia" lalu melanjutkan dengan CoinGecko saja.
Tidak pernah crash, tidak pernah mengarang angka.

Auth: tanpa key bisa jalan (kuota anonim). Key gratis opsional lewat
DEXPAPRIKA_API_KEY di .env — dikirim sebagai nilai Authorization utuh
tanpa skema "Bearer" (sesuai dokumentasi DexPaprika). Mode mock memakai
fixture di mock/fixtures.py dan selalu dilabeli "[mock fixture]".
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
BASE = "https://api.dexpaprika.com"
CACHE_TTL = 60

# Simbol quote yang bukan token "base" pool memecoin.
QUOTE_SYMBOLS = {"SOL", "WSOL", "USDC", "USDT", "USD", "DAI", "PYUSD"}
_BASE58 = set("123456789ABCDEFGHJKLMNPQRSTUVWXYZabcdefghijkmnopqrstuvwxyz")


class DexPaprikaError(Exception):
    """Error DexPaprika dengan pesan siap tampil (Bahasa Indonesia)."""


def _f(value, default=None):
    try:
        return float(value)
    except (TypeError, ValueError):
        return default


def _age_hours(iso_ts, now=None):
    if not iso_ts:
        return None
    try:
        dt = datetime.fromisoformat(str(iso_ts).replace("Z", "+00:00"))
    except ValueError:
        return None
    now = now or datetime.now(timezone.utc)
    return max(0.0, (now - dt).total_seconds() / 3600.0)


def _looks_like_mint(value):
    return (isinstance(value, str) and 32 <= len(value) <= 44
            and all(c in _BASE58 for c in value))


def _token_mint(tok):
    """Alamat mint dari objek token DexPaprika, bila bisa dibuktikan.

    Field alamat eksplisit didahulukan; `id` hanya dipakai bila berbentuk
    base58 32–44 karakter (pada sebagian respons id adalah slug, bukan
    alamat — slug tidak pernah diperlakukan sebagai mint).
    """
    for field in ("address", "token_address", "mint"):
        if _looks_like_mint(tok.get(field)):
            return tok[field]
    if _looks_like_mint(tok.get("id")):
        return tok["id"]
    return None


def parse_pool(item, source, now=None):
    """Ubah satu item pools/search DexPaprika menjadi dict pool RadarSol."""
    tokens = item.get("tokens") or []
    symbols = [(t.get("symbol") or "?") for t in tokens]
    base = None
    for t in tokens:
        if (t.get("symbol") or "").upper() not in QUOTE_SYMBOLS:
            base = t
            break
    if base is None and tokens:
        base = tokens[0]
    return {
        "pool_address": item.get("id"),
        "name": " / ".join(symbols) if symbols else item.get("id"),
        "dex": item.get("dex_name") or item.get("dex_id"),
        "base_mint": _token_mint(base) if base else None,
        "base_symbol": (base or {}).get("symbol"),
        "price_usd": _f(item.get("price_usd")),
        "liquidity_usd": _f(item.get("liquidity_usd")),
        "fdv_usd": _f(item.get("fdv_usd")),
        "market_cap_usd": _f(item.get("market_cap_usd")),
        "volume_24h_usd": _f(item.get("volume_usd_24h")),
        # DexPaprika memberi total transaksi 24j, bukan rincian buy/sell —
        # rincian yang tidak ada ditulis None, bukan ditebak.
        "buys_24h": None,
        "sells_24h": None,
        "txns_24h": item.get("transactions_24h"),
        "price_change_24h_pct": _f(item.get("price_change_percentage_24h")),
        "pool_created_at": item.get("created_at"),
        "age_hours": _age_hours(item.get("created_at"), now=now),
        "source": source,
        "sources": ["DexPaprika"],
    }


def parse_pools(raw, source, now=None):
    return [parse_pool(it, source, now=now) for it in (raw.get("results") or [])]


class DexPaprikaClient:
    def __init__(self, api_key=None, mock=False, now=None):
        if api_key is None and not os.environ.get("DEXPAPRIKA_API_KEY"):
            from envload import load_dotenv
            load_dotenv()
        self.api_key = (api_key if api_key is not None
                        else os.environ.get("DEXPAPRIKA_API_KEY") or None)
        self.mock = mock
        self.now = now
        self._cache = {}
        if mock:
            from mock import fixtures
            self._fx = fixtures

    def _get(self, path, params=None):
        if self.mock:
            raise DexPaprikaError("internal: _get tidak dipakai di mode mock")
        qs = ("?" + urllib.parse.urlencode(params)) if params else ""
        cache_key = path + qs
        hit = self._cache.get(cache_key)
        if hit and time.time() - hit[0] < CACHE_TTL:
            return hit[1]
        headers = {"Accept": "application/json",
                   "User-Agent": "RadarSol/0.2 (+hackathon)"}
        if self.api_key:
            headers["Authorization"] = self.api_key  # tanpa skema Bearer
        req = urllib.request.Request(BASE + path + qs, headers=headers)
        try:
            with urllib.request.urlopen(req, timeout=20) as resp:
                data = json.load(resp)
        except urllib.error.HTTPError as e:
            if e.code == 402:
                raise DexPaprikaError(
                    "kuota anonim DexPaprika habis (HTTP 402) — atur "
                    "DEXPAPRIKA_API_KEY gratis di .env untuk mengaktifkan "
                    "sumber kedua ini")
            raise DexPaprikaError(f"DexPaprika menjawab HTTP {e.code}")
        except (OSError, http.client.HTTPException, json.JSONDecodeError) as e:
            raise DexPaprikaError(f"DexPaprika tidak bisa dihubungi ({e})")
        self._cache[cache_key] = (time.time(), data)
        return data

    def _source(self, endpoint):
        return f"DexPaprika {endpoint}" + (" [mock fixture]" if self.mock else "")

    def new_pools(self, limit=20, min_liquidity_usd=1000, created_after="-24h"):
        """Pool Solana terbaru menurut DexPaprika (saringan likuiditas sama)."""
        if self.mock:
            pools = parse_pools(self._fx.DX_POOLS_RAW,
                                self._source("pools/search"), now=self.now)
            return [p for p in pools
                    if (p["liquidity_usd"] or 0) >= min_liquidity_usd][:limit]
        raw = self._get(f"/networks/{NETWORK}/pools/search", {
            "order_by": "created_at", "sort": "desc",
            "liquidity_usd_min": min_liquidity_usd,
            "created_after": created_after,
            "limit": min(100, max(limit, 20)), "detailed": "true"})
        return parse_pools(raw, self._source("pools/search"), now=self.now)[:limit]

    def pools_for_token(self, mint):
        """Semua pool yang memuat mint ini menurut DexPaprika."""
        if self.mock:
            return [p for p in self.new_pools(limit=50, min_liquidity_usd=0)
                    if p.get("base_mint") == mint]
        raw = self._get(f"/networks/{NETWORK}/pools/search", {
            "token_address": mint, "order_by": "liquidity_usd",
            "sort": "desc", "limit": 20, "detailed": "true"})
        return parse_pools(raw, self._source("pools/search?token_address"),
                           now=self.now)
