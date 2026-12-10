"""RadarSol CLI — agent penjaga pool baru Solana berbahasa Indonesia.

Usage:
  python3 main.py --mock scout
  python3 main.py --mock cek <mint>
  python3 main.py --mock watch
  python3 main.py --mock brief --out brief.html
  python3 main.py scout                 # live, butuh COINGECKO_API_KEY
  python3 main.py cek <mint>            # live; tanpa key CoinGecko tetap
                                        # jalan mode RPC-only (dilabeli)

Env: COINGECKO_API_KEY (live), DEXPAPRIKA_API_KEY (opsional — sumber
kedua DexPaprika jalan keyless dengan kuota anonim terbatas),
SOLANA_RPC_URL (opsional, default publik).
Read-only di semua jalur: tidak ada trading, tanda tangan, atau dana.
"""

import argparse
import os
import sys
from datetime import datetime, timezone

sys.path.insert(0, os.path.dirname(__file__))

import brief_html
import explainer
import pool_merge
import risk_scorer
import watchlist as wl_mod
from cg_client import CoinGeckoClient, CoinGeckoError
from dexpaprika_client import DexPaprikaClient, DexPaprikaError
from solana_rpc import SolanaInspector, is_valid_mint

MAX_INSPECT_PER_SCOUT = 10  # jaga kuota RPC publik (rencana: maks ~10 mint/run)


def _now_iso():
    return datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")


def _clients(mock):
    return (CoinGeckoClient(mock=mock), SolanaInspector(mock=mock),
            DexPaprikaClient(mock=mock))


def run_scout(cg, insp, limit=10, min_liq=1000, dx=None, notes=None):
    """Scout dua sumber: CoinGecko utama + DexPaprika penutup celah indeksasi.

    Bila DexPaprika gagal (kuota/down), scout tetap jalan berbasis
    CoinGecko dan kegagalannya dicatat di notes["dx_note"] untuk
    ditampilkan — sumber yang hilang tidak pernah disembunyikan.
    """
    cg_pools = cg.megafilter_pools(limit=limit, min_liquidity_usd=min_liq)
    dx_pools = []
    if dx is not None:
        try:
            dx_pools = dx.new_pools(limit=50, min_liquidity_usd=min_liq)
        except DexPaprikaError as e:
            if notes is not None:
                notes["dx_note"] = str(e)
    merged = pool_merge.merge_pools(cg_pools, dx_pools)
    # Cadangkan slot untuk pool khusus-DexPaprika: tanpa ini, scout yang
    # penuh pool CoinGecko akan memotong mereka keluar dari limit dan
    # celah indeksasi tidak pernah benar-benar tertutup di output.
    cg_part = [p for p in merged if p.get("sources") != ["DexPaprika"]]
    dx_part = [p for p in merged if p.get("sources") == ["DexPaprika"]]
    reserve = min(3, len(dx_part))
    pools = (cg_part[:limit - reserve] + dx_part[:reserve]) if reserve \
        else cg_part[:limit]
    if notes is not None:
        notes["dx_only"] = sum(1 for p in pools if p.get("sources") == ["DexPaprika"])
        notes["both"] = sum(1 for p in pools
                             if p.get("sources") == ["CoinGecko", "DexPaprika"])
    scored = []
    for i, pool in enumerate(pools):
        token, holders = None, []
        if pool.get("base_mint"):
            try:
                token = cg.token(pool["base_mint"])
                holders = cg.top_holders(pool["base_mint"])
            except CoinGeckoError:
                token, holders = None, []  # mis. pool khusus-DexPaprika
        inspection = (insp.inspect_mint(pool["base_mint"])
                      if i < MAX_INSPECT_PER_SCOUT and pool.get("base_mint") else None)
        score = risk_scorer.score_pool(pool, token=token, inspection=inspection,
                                       top_holders=holders)
        scored.append({"pool": pool, "token": token, "inspection": inspection,
                       "score": score})
    return risk_scorer.rank_pools(scored)


def cmd_scout(mock, limit, min_liq):
    cg, insp, dx = _clients(mock)
    notes = {}
    scored = run_scout(cg, insp, limit=limit, min_liq=min_liq, dx=dx, notes=notes)
    try:
        sol = cg.sol_price()
    except CoinGeckoError:
        sol = None
    print(explainer.brief_scout(scored, fetched_at=_now_iso(), sol=sol,
                                dx_note=notes.get("dx_note")))


def _pick_main_pool(found, mint):
    """Pilih pool utama dari hasil search: likuiditas tertinggi.

    Hasil search/pools tidak terurut likuiditas — live run 7 Des 2026
    menemukan cek TESLA memilih pool meteora berlikuiditas $0,006
    padahal pool pumpswap-nya $11.613, sehingga skor cek (57) jauh
    lebih buruk dari skor scout (34) untuk token yang sama. Pool
    dengan base_mint == mint didahulukan; di antaranya likuiditas
    terbesar menang (None diperlakukan paling kecil).
    """
    if not found:
        return None
    base = [p for p in found if p.get("base_mint") == mint]
    candidates = base or found
    return max(candidates, key=lambda p: p.get("liquidity_usd") or -1)


def cmd_cek(mock, mint):
    if not is_valid_mint(mint):
        print("Alamat mint tidak valid (harus base58 32–44 karakter). "
              "Contoh: python3 main.py --mock cek <mint dari output scout>")
        return 2
    cg, insp, dx = _clients(mock)
    inspection = insp.inspect_mint(mint)
    token, pool, holders = None, None, []
    cg_note = None
    dx_note = None
    try:
        token = cg.token(mint)
        holders = cg.top_holders(mint)
        found = cg.search_pools(mint)
        pool = _pick_main_pool(found, mint)
    except CoinGeckoError as e:
        cg_note = str(e)
    # Sumber kedua: cek silang DexPaprika; bila CoinGecko tidak punya pool
    # untuk mint ini, pool DexPaprika menjadi pool utama (dilabeli).
    try:
        dx_found = dx.pools_for_token(mint)
    except DexPaprikaError as e:
        dx_found, dx_note = [], str(e)
    if dx_found:
        merged = pool_merge.merge_pools([pool] if pool else [], dx_found)
        pool = _pick_main_pool(merged, mint)
    if token is None and pool is None and not (inspection and inspection.get("available")):
        print("Mint tidak ditemukan di CoinGecko, DexPaprika, maupun Solana RPC. "
              "Periksa lagi alamatnya.")
        return 1
    # Skor butuh pool; bila pool tidak ada, pakai likuiditas token sebagai proksi.
    pool_for_score = pool or {"liquidity_usd": (token or {}).get("liquidity_usd"),
                              "volume_24h_usd": (token or {}).get("volume_24h_usd"),
                              "age_hours": None, "buys_24h": None}
    score = risk_scorer.score_pool(pool_for_score, token=token,
                                   inspection=inspection, top_holders=holders)
    print(explainer.memo_cek(token, inspection, score, pool=pool,
                             top_holders=holders, fetched_at=_now_iso()))
    if cg_note:
        print(f"\nCatatan: data CoinGecko tidak tersedia ({cg_note}) "
              "Memo di atas berbasis pemeriksaan RPC saja.")
    if dx_note:
        print(f"\nCatatan: sumber kedua DexPaprika tidak tersedia run ini "
              f"({dx_note})")
    return 0


def cmd_watch(mock, add_mint=None):
    cg, insp, _dx = _clients(mock)
    if add_mint:
        if not is_valid_mint(add_mint):
            print("Alamat mint tidak valid (harus base58 32–44 karakter).")
            return 2
        wl_mod.add(add_mint)
        print(f"Ditambahkan ke watchlist: {add_mint}")
    alerts = wl_mod.check(lambda m: cg.token(m), lambda m: insp.inspect_mint(m),
                          now_iso=_now_iso())
    print(explainer.brief_watch(alerts, fetched_at=_now_iso()))
    return 0


def cmd_brief(mock, out, limit, min_liq):
    cg, insp, dx = _clients(mock)
    notes = {}
    scored = run_scout(cg, insp, limit=limit, min_liq=min_liq, dx=dx, notes=notes)
    try:
        sol = cg.sol_price()
    except CoinGeckoError:
        sol = None
    html_doc = brief_html.render_brief(scored, fetched_at=_now_iso(), sol=sol,
                                       mock=mock, dx_note=notes.get("dx_note"))
    with open(out, "w") as f:
        f.write(html_doc)
    print(f"Brief HTML ditulis ke {out} ({len(scored)} pool). "
          "Buka di browser untuk screenshot.")
    return 0


def main(argv=None):
    p = argparse.ArgumentParser(description="RadarSol — penjaga pool baru Solana")
    p.add_argument("--mock", action="store_true",
                   help="pakai data rekaman, tanpa API key")
    sub = p.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("scout", help="saring pool Solana terbaru + skor risiko")
    s.add_argument("--limit", type=int, default=10)
    s.add_argument("--min-liq", type=float, default=1000)
    c = sub.add_parser("cek", help="memo due-diligence satu mint")
    c.add_argument("mint")
    w = sub.add_parser("watch", help="periksa watchlist + alert perubahan")
    w.add_argument("--add", metavar="MINT", help="tambah mint ke watchlist")
    b = sub.add_parser("brief", help="tulis brief HTML satu file")
    b.add_argument("--out", default="brief.html")
    b.add_argument("--limit", type=int, default=10)
    b.add_argument("--min-liq", type=float, default=1000)
    args = p.parse_args(argv)
    try:
        if args.cmd == "scout":
            cmd_scout(args.mock, args.limit, args.min_liq)
            return 0
        if args.cmd == "cek":
            return cmd_cek(args.mock, args.mint)
        if args.cmd == "watch":
            return cmd_watch(args.mock, args.add)
        if args.cmd == "brief":
            return cmd_brief(args.mock, args.out, args.limit, args.min_liq)
    except CoinGeckoError as e:
        print(f"Error: {e}")
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
