"""Gabung pool dari dua sumber pasar: CoinGecko (utama) + DexPaprika.

Aturan merge yang jujur:
- Pool yang sama di kedua sumber (alamat pool identik) digabung satu:
  angka CoinGecko dipakai untuk skor, angka DexPaprika disimpan sebagai
  cek silang (dx_liquidity_usd / dx_volume_24h_usd) dan divergensi
  likuiditas >30% ditandai untuk ditampilkan, bukan disembunyikan.
- Pool yang hanya ada di DexPaprika tetap masuk scout dengan label
  sources=["DexPaprika"] — inilah penutup celah indeksasi CoinGecko.
- Pool yang hanya ada di CoinGecko berlabel sources=["CoinGecko"].
Dedupe cadangan (bila alamat pool salah satu sumber kosong): pasangan
(base_mint, dex ternormalisasi) yang sama dianggap pool yang sama.
"""

DIVERGENCE_FLAG_PCT = 30.0


def _norm_dex(dex):
    return "".join(c for c in (dex or "").lower() if c.isalnum())


def _key(pool):
    if pool.get("pool_address"):
        return ("addr", pool["pool_address"])
    if pool.get("base_mint"):
        return ("mint-dex", pool["base_mint"], _norm_dex(pool.get("dex")))
    return ("name", pool.get("name"))


def _divergence_pct(a, b):
    if a is None or b is None or max(a, b) <= 0:
        return None
    return abs(a - b) / max(a, b) * 100.0


def merge_pools(cg_pools, dx_pools):
    """Gabung dua daftar pool; urutan: urutan CoinGecko, lalu pool
    khusus-DexPaprika terurut umur termuda dulu."""
    merged = []
    by_key = {}
    for p in cg_pools or []:
        q = dict(p)
        q["sources"] = ["CoinGecko"]
        merged.append(q)
        by_key[_key(q)] = q
    dx_only = []
    for p in dx_pools or []:
        hit = by_key.get(_key(p))
        if hit is None and p.get("base_mint"):
            hit = by_key.get(("mint-dex", p["base_mint"], _norm_dex(p.get("dex"))))
        if hit is not None:
            hit["sources"] = ["CoinGecko", "DexPaprika"]
            hit["dx_liquidity_usd"] = p.get("liquidity_usd")
            hit["dx_volume_24h_usd"] = p.get("volume_24h_usd")
            hit["dx_price_usd"] = p.get("price_usd")
            div = _divergence_pct(hit.get("liquidity_usd"), p.get("liquidity_usd"))
            hit["liq_divergence_pct"] = div
            hit["liq_divergent"] = bool(div is not None and div > DIVERGENCE_FLAG_PCT)
            if not hit.get("pool_address"):
                hit["pool_address"] = p.get("pool_address")
        else:
            q = dict(p)
            q["sources"] = ["DexPaprika"]
            dx_only.append(q)
            by_key[_key(q)] = q
    dx_only.sort(key=lambda p: (p.get("age_hours") is None, p.get("age_hours") or 0))
    return merged + dx_only


def source_label(pool):
    """Label sumber satu pool untuk output (Bahasa Indonesia, eksplisit)."""
    sources = pool.get("sources") or []
    if sources == ["CoinGecko", "DexPaprika"]:
        label = "CoinGecko + DexPaprika (terkonfirmasi dua sumber)"
        if pool.get("liq_divergent"):
            label += (f" — cek silang: likuiditas DexPaprika "
                      f"${pool.get('dx_liquidity_usd'):,.0f} vs CoinGecko "
                      f"${pool.get('liquidity_usd'):,.0f} "
                      f"(selisih {pool.get('liq_divergence_pct'):.0f}%)")
        return label
    if sources == ["DexPaprika"]:
        return "DexPaprika saja — belum terindeks CoinGecko"
    if sources == ["CoinGecko"]:
        return "CoinGecko saja"
    return pool.get("source") or "sumber tidak tercatat"
