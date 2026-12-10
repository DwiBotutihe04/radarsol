"""Penulis memo & brief RadarSol — template Bahasa Indonesia deterministik.

Aturan warisan MemeRadar dipertahankan: teks hanya menyatakan fakta dari
data; angka yang hilang ditulis "tidak ada data", tidak pernah ditebak.
Setiap blok angka ditutup baris sumber + atribusi CoinGecko.
"""

import pool_merge

ATTRIBUTION = ("Data pasar: CoinGecko (utama) + DexPaprika (sumber kedua, "
               "read-only). Pemeriksaan chain: Solana RPC publik (read-only).")


def fmt_usd(v):
    if v is None:
        return "tidak ada data"
    if abs(v) >= 1_000_000:
        return f"${v/1_000_000:.2f} jt"
    if abs(v) >= 1_000:
        return f"${v:,.0f}"
    if abs(v) >= 1:
        return f"${v:.2f}"
    return f"${v:.6f}"


def fmt_pct(v):
    return "tidak ada data" if v is None else f"{v:+.1f}%"


def fmt_age(hours):
    if hours is None:
        return "tidak ada data"
    if hours < 1:
        return f"{max(1, round(hours * 60))} menit"
    if hours < 24:
        return f"{hours:.1f} jam"
    return f"{hours/24:.1f} hari"


def _score_block(score):
    lines = [f"Skor risiko: {score['score']}/100 — {score['verdict']}"]
    for pts, text in score["reasons"]:
        lines.append(f"  [{pts:+d}] {text}")
    return lines


def memo_cek(token, inspection, score, pool=None, top_holders=None, fetched_at=""):
    """Memo due-diligence satu mint."""
    if token:
        title = f"{token.get('name') or '?'} ({token.get('symbol') or '?'})"
        mint = token.get("mint")
    else:
        title, mint = "Token tidak dikenal", (inspection or {}).get("mint")
    lines = [f"CEK MINT — {title}", f"Mint: {mint}", ""]
    if token:
        lines += [
            f"Harga: {fmt_usd(token.get('price_usd'))} | FDV: {fmt_usd(token.get('fdv_usd'))} "
            f"| Market cap: {fmt_usd(token.get('market_cap_usd'))}",
            f"Likuiditas total: {fmt_usd(token.get('liquidity_usd'))} | "
            f"Volume 24j: {fmt_usd(token.get('volume_24h_usd'))}",
            f"Holder: {token.get('holders_count') if token.get('holders_count') is not None else 'tidak ada data'} "
            f"| Top-10 menguasai: {fmt_pct(token.get('top10_pct')).lstrip('+') if token.get('top10_pct') is not None else 'tidak ada data'}",
        ]
    else:
        lines.append("Data CoinGecko: tidak ada data untuk mint ini.")
    if pool:
        lines.append(f"Pool utama: {pool.get('name')} di {pool.get('dex')} | "
                     f"likuiditas {fmt_usd(pool.get('liquidity_usd'))} | "
                     f"umur {fmt_age(pool.get('age_hours'))} | "
                     f"perubahan 24j {fmt_pct(pool.get('price_change_24h_pct'))}")
        lines.append(f"Sumber pool: {pool_merge.source_label(pool)}")
    lines.append("")
    lines.append("Pemeriksaan chain (Solana RPC, read-only):")
    if inspection and inspection.get("available"):
        lines += [
            f"  Program: {inspection.get('program')} | Desimal: {inspection.get('decimals')} "
            f"| Supply: {inspection.get('supply_ui')}",
            f"  Mint authority: {inspection.get('mint_authority') or 'tidak ada (dicabut)'}",
            f"  Freeze authority: {inspection.get('freeze_authority') or 'tidak ada'}",
            f"  Ekstensi Token-2022: {', '.join(inspection.get('extensions') or []) or 'tidak ada'}",
        ]
        if inspection.get("largest_accounts"):
            top = inspection["largest_accounts"][0]
            lines.append(f"  Token account terbesar: {top['pct']:.1f}% supply "
                         f"(token account, bukan wallet unik)")
    else:
        lines.append(f"  Tidak tersedia: {(inspection or {}).get('error') or 'inspector tidak dijalankan'}")
    lines.append("")
    lines += _score_block(score)
    lines.append("")
    verdict_line = {
        "LOLOS": "Kesimpulan: LOLOS saringan awal — tetap riset sendiri sebelum bertindak.",
        "WASPADA": "Kesimpulan: WASPADA — ada faktor risiko material di atas.",
        "DITOLAK": "Kesimpulan: DITOLAK — faktor risiko di atas terlalu berat untuk saringan awal.",
    }[score["verdict"]]
    lines.append(verdict_line)
    lines.append("")
    srcs = []
    if token:
        srcs.append(token.get("source"))
    if pool:
        srcs.append(pool.get("source"))
    if inspection:
        srcs.append(inspection.get("source"))
    lines.append("Sumber: " + " • ".join(s for s in srcs if s)
                 + (f" • diambil {fetched_at}" if fetched_at else ""))
    lines.append(ATTRIBUTION)
    lines.append("RadarSol tidak memberi saran keuangan dan tidak melakukan transaksi apa pun.")
    return "\n".join(lines)


def brief_scout(scored, fetched_at="", sol=None, dx_note=None):
    """Brief scout: pool baru terurut risiko terendah dulu."""
    lines = ["RADARSOL SCOUT — pool Solana terbaru, terurut risiko terendah", ""]
    if sol and sol.get("usd") is not None:
        lines.append(f"Konteks: SOL {fmt_usd(sol['usd'])} ({fmt_pct(sol.get('change_24h_pct'))} 24j)")
        lines.append("")
    if not scored:
        lines.append("Tidak ada pool yang lolos saringan likuiditas minimum run ini.")
    for i, s in enumerate(scored, 1):
        p, sc = s["pool"], s["score"]
        lines.append(f"{i}. {p.get('name')} — skor risiko {sc['score']}/100 ({sc['verdict']})")
        lines.append(f"   Likuiditas {fmt_usd(p.get('liquidity_usd'))} | "
                     f"Volume 24j {fmt_usd(p.get('volume_24h_usd'))} | "
                     f"Umur {fmt_age(p.get('age_hours'))} | "
                     f"Harga {fmt_usd(p.get('price_usd'))} ({fmt_pct(p.get('price_change_24h_pct'))})")
        top_reasons = [t for pts, t in sc["reasons"] if pts > 0][:3]
        for t in top_reasons:
            lines.append(f"   - {t}")
        lines.append(f"   Mint: {p.get('base_mint')} | Pool: {p.get('pool_address')} ({p.get('dex')})")
        lines.append(f"   Sumber: {pool_merge.source_label(p)}")
    lines.append("")
    if dx_note:
        lines.append(f"Catatan: sumber kedua DexPaprika tidak tersedia run ini "
                     f"({dx_note}) — scout di atas berbasis CoinGecko saja.")
    if scored:
        lines.append("Sumber: " + scored[0]["pool"].get("source", "")
                     + (f" • diambil {fetched_at}" if fetched_at else ""))
    lines.append(ATTRIBUTION)
    lines.append("Skor adalah saringan awal, bukan saran keuangan.")
    return "\n".join(lines)


def brief_watch(alerts, fetched_at=""):
    if not alerts:
        return "Watchlist aman — tidak ada perubahan menembus ambang alert."
    lines = ["ALERT WATCHLIST RADARSOL", ""]
    for mint, text in alerts:
        lines.append(f"- {mint}: {text}")
    lines.append("")
    lines.append(ATTRIBUTION + (f" • diambil {fetched_at}" if fetched_at else ""))
    return "\n".join(lines)
