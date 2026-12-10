"""Generator brief HTML satu file — tanpa aset eksternal, siap screenshot."""

import html

import pool_merge
from explainer import ATTRIBUTION, fmt_age, fmt_pct, fmt_usd

CSS = """
body{font-family:system-ui,-apple-system,'Segoe UI',sans-serif;background:#0b1020;color:#e8ecf6;
margin:0;padding:28px;line-height:1.5}
.wrap{max-width:880px;margin:0 auto}
h1{font-size:26px;margin:0 0 4px} .sub{color:#9fb0d0;margin:0 0 20px}
.card{background:#131a30;border:1px solid #26325a;border-radius:12px;padding:16px 18px;margin:14px 0}
.badge{display:inline-block;padding:2px 10px;border-radius:999px;font-weight:700;font-size:13px}
.LOLOS{background:#123d2a;color:#5eead4}.WASPADA{background:#4a3510;color:#fcd34d}
.DITOLAK{background:#4a1420;color:#fda4af}
.meta{color:#9fb0d0;font-size:14px} ul{margin:8px 0 0;padding-left:18px}
.mono{font-family:ui-monospace,monospace;font-size:12.5px;word-break:break-all;color:#b9c6e8}
footer{color:#7d8db1;font-size:13px;margin-top:24px;border-top:1px solid #26325a;padding-top:12px}
"""


def _card(s):
    p, sc = s["pool"], s["score"]
    reasons = "".join(f"<li>[{pts:+d}] {html.escape(t)}</li>"
                      for pts, t in sc["reasons"] if pts > 0)
    return f"""<div class="card">
<h2>{html.escape(p.get('name') or '?')}
<span class="badge {sc['verdict']}">{sc['score']}/100 — {sc['verdict']}</span></h2>
<p class="meta">Likuiditas {fmt_usd(p.get('liquidity_usd'))} · Volume 24j {fmt_usd(p.get('volume_24h_usd'))}
· Umur {fmt_age(p.get('age_hours'))} · Harga {fmt_usd(p.get('price_usd'))} ({fmt_pct(p.get('price_change_24h_pct'))})</p>
<ul>{reasons or '<li>Tidak ada faktor risiko terdeteksi saringan awal</li>'}</ul>
<p class="meta">Sumber: {html.escape(pool_merge.source_label(p))}</p>
<p class="mono">Mint: {html.escape(str(p.get('base_mint')))}<br>Pool: {html.escape(str(p.get('pool_address')))} ({html.escape(str(p.get('dex')))})</p>
</div>"""


def render_brief(scored, fetched_at="", sol=None, mock=False, dx_note=None):
    sol_line = ""
    if sol and sol.get("usd") is not None:
        sol_line = (f"<p class=\"meta\">Konteks: SOL {fmt_usd(sol['usd'])} "
                    f"({fmt_pct(sol.get('change_24h_pct'))} 24j)</p>")
    mock_note = " · MODE MOCK (data rekaman)" if mock else ""
    cards = "\n".join(_card(s) for s in scored) or "<p>Tidak ada pool lolos saringan run ini.</p>"
    src = scored[0]["pool"].get("source", "") if scored else ""
    dx_line = (f"<p class=\"meta\">Catatan: sumber kedua DexPaprika tidak "
               f"tersedia run ini ({html.escape(dx_note)}) — brief berbasis "
               f"CoinGecko saja.</p>") if dx_note else ""
    return f"""<!DOCTYPE html>
<html lang="id"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>RadarSol — Brief Scout Pool Solana</title><style>{CSS}</style></head>
<body><div class="wrap">
<h1>RadarSol — Brief Scout</h1>
<p class="sub">Pool Solana terbaru, terurut risiko terendah · diambil {html.escape(fetched_at)}{mock_note}</p>
{sol_line}
{dx_line}
{cards}
<footer>Sumber: {html.escape(src)}<br>{html.escape(ATTRIBUTION)}<br>
Skor risiko adalah saringan awal transparan, bukan saran keuangan. RadarSol tidak melakukan transaksi apa pun.</footer>
</div></body></html>
"""
