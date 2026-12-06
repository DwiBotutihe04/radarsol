"""Skor risiko RadarSol — aturan transparan, setiap poin punya alasan.

Skor 0 = paling aman, 100 = paling berisiko.
Verdict: LOLOS (<35), WASPADA (35–64), DITOLAK (>=65).
Hard-fail: permanent delegate Token-2022 langsung DITOLAK (delegate bisa
memindahkan token holder kapan pun — risiko setara rug).

Skor menggabungkan data CoinGecko (pool/token) dan fakta chain dari
inspector RPC. Data yang hilang menambah poin ketidakpastian kecil dan
selalu dinyatakan sebagai "tidak ada data", tidak pernah ditebak.

Konteks stablecoin (kalibrasi live 4 Des 2026): tanpa konteks ini USDC
terskor 56 WASPADA dan USDT 74 DITOLAK — mint/freeze authority issuer dan
konsentrasi treasury/exchange adalah desain normal stablecoin teregulasi,
bukan sinyal rug. Stablecoin dikenal (mint terverifikasi di daftar bawah)
dinilai dengan bobot issuer yang diringankan + skor deviasi peg. Token
bersimbol mirip stablecoin dengan mint tak dikenal TIDAK dipercaya:
diberi peringatan token tiruan dan dinilai sebagai token biasa.
"""

HARD_FAIL_PERMANENT_DELEGATE = "Permanent delegate Token-2022 aktif — delegate dapat memindahkan token holder kapan pun"

# Mint stablecoin USD Solana yang dikenal (issuer teregulasi).
# Verifikasi live 4 Des 2026 via CoinGecko + RPC: USDC, USDT, PYUSD.
KNOWN_STABLECOIN_MINTS = {
    "EPjFWdd5AufqSSqeM2qN1xzybapC8G4wEGGkZwyTDt1v": ("USDC", "Circle"),
    "Es9vMFrzaCERmJfrF4H2FYD4KCoNkY11McCe8BenwNYB": ("USDT", "Tether"),
    "2b1kV6DkPAnxd5ixfnxCpjxmKwqjjaYmCZfHsFu24GXo": ("PYUSD", "Paxos/PayPal"),
}

_USD_LIKE_SYMBOLS = {"USDC", "USDT", "DAI", "PYUSD", "USDH", "USDS",
                     "FDUSD", "TUSD", "USDE", "USD1", "USDD"}


def detect_stablecoin(pool, token):
    """Kembalikan ('known', simbol, issuer) / ('suspect', simbol, None) / None.

    'known' hanya dari mint terverifikasi — simbol saja bisa ditiru token
    scam, jadi simbol mirip USD + harga ~$1 tanpa mint dikenal = 'suspect'.
    """
    mint = (token or {}).get("mint") or pool.get("base_mint")
    if mint in KNOWN_STABLECOIN_MINTS:
        sym, issuer = KNOWN_STABLECOIN_MINTS[mint]
        return ("known", sym, issuer)
    sym = ((token or {}).get("symbol") or "").upper()
    price = (token or {}).get("price_usd")
    if price is None:
        price = pool.get("price_usd")
    usd_like = sym in _USD_LIKE_SYMBOLS or sym.endswith(("USD", "USDT", "USDC"))
    if usd_like and price is not None and 0.9 <= price <= 1.1:
        return ("suspect", sym, None)
    return None


def _verdict(score, hard_fail=False):
    if hard_fail or score >= 65:
        return "DITOLAK"
    if score >= 35:
        return "WASPADA"
    return "LOLOS"


def score_pool(pool, token=None, inspection=None, top_holders=None):
    """Skor satu pool. pool/token/inspection dict dari cg_client & solana_rpc.

    Mengembalikan {score, verdict, reasons: [(poin, teks)], hard_fail}.
    """
    reasons = []
    score = 0
    hard_fail = False
    stable = detect_stablecoin(pool, token)
    stable_kind = stable[0] if stable else None

    def add(points, text):
        nonlocal score
        score += points
        reasons.append((points, text))

    if stable_kind == "known":
        add(0, f"Stablecoin dikenal: {stable[1]} ({stable[2]}) — dinilai "
               "dengan konteks issuer + peg")
    elif stable_kind == "suspect":
        add(10, f"Simbol menyerupai stablecoin ({stable[1]}) tetapi mint "
                "tidak ada di daftar stablecoin dikenal — waspadai token "
                "tiruan; dinilai sebagai token biasa")

    # ---- likuiditas (CoinGecko reserve_in_usd) ----
    liq = pool.get("liquidity_usd")
    if liq is None:
        add(8, "Likuiditas: tidak ada data (+8 ketidakpastian)")
    elif liq < 1000:
        add(25, f"Likuiditas sangat kecil ${liq:,.0f} — slippage ekstrem, mudah dimanipulasi")
    elif liq < 5000:
        add(18, f"Likuiditas kecil ${liq:,.0f} — keluar posisi akan menggerakkan harga besar")
    elif liq < 20000:
        add(10, f"Likuiditas tipis ${liq:,.0f}")
    elif liq < 50000:
        add(5, f"Likuiditas moderat ${liq:,.0f}")
    else:
        add(0, f"Likuiditas sehat ${liq:,.0f}")

    # ---- umur pool ----
    age = pool.get("age_hours")
    if age is None:
        add(4, "Umur pool: tidak ada data")
    elif age < 1:
        add(12, f"Pool baru {max(1, round(age * 60))} menit — belum ada riwayat perilaku")
    elif age < 6:
        add(8, f"Pool muda {age:.1f} jam")
    elif age < 24:
        add(4, f"Pool berumur {age:.1f} jam")
    else:
        add(0, f"Pool berumur {age/24:.1f} hari")

    # ---- volume vs likuiditas (indikasi wash/manipulasi) ----
    vol = pool.get("volume_24h_usd")
    # Rasio wash hanya bermakna bila volume absolut cukup besar:
    # live run 7 Des 2026 pool debu (likuiditas $0,006, volume $0,26)
    # kena +8 wash (rasio 43x) DAN +6 volume nyaris nol sekaligus —
    # dua sinyal bertentangan untuk fakta yang sama. Volume <$100
    # cukup dihukum sekali sebagai pool sepi di bawah.
    if vol is not None and liq and vol >= 100:
        ratio = vol / liq
        if stable_kind == "known":
            # Pool stablecoin berputar cepat karena arbitrase peg;
            # turnover tinggi di sini normal, bukan sinyal wash.
            if ratio > 5:
                add(2, f"Volume 24j {ratio:.1f}× likuiditas — turnover tinggi "
                       "wajar untuk pool stablecoin (arbitrase peg)")
            elif ratio > 2:
                add(0, f"Volume 24j {ratio:.1f}× likuiditas — normal untuk pool stablecoin")
        elif ratio > 5:
            add(8, f"Volume 24j {ratio:.1f}× likuiditas — pola tidak wajar, waspadai wash trading")
        elif ratio > 2:
            add(4, f"Volume 24j {ratio:.1f}× likuiditas — aktivitas tinggi relatif terhadap kedalaman")
    buys = pool.get("buys_24h")
    if buys == 0:
        add(10, "Tidak ada transaksi beli 24 jam terakhir")
    elif vol is not None and vol < 100:
        # Kalibrasi live 4 Des: pool bervolume $3–$6 terskor sama dengan
        # pool bervolume $500 — pool sepi semudah itu digerakkan harganya.
        add(6, f"Volume 24 jam nyaris nol (${vol:,.2f}) — pool sepi, "
               "harga mudah digerakkan satu transaksi")

    # ---- konsentrasi holder ----
    top10 = (token or {}).get("top10_pct")
    top1 = None
    if top_holders:
        pcts = [h["pct"] for h in top_holders if h.get("pct") is not None]
        if pcts:
            top1 = max(pcts)
    if top10 is None and inspection and inspection.get("largest_accounts"):
        pcts = [a["pct"] for a in inspection["largest_accounts"] if a.get("pct") is not None]
        if pcts:
            top10 = sum(pcts[:10])
            add(0, "Konsentrasi dihitung dari token account terbesar (RPC) — bukan wallet unik")
    # Holder terbesar stablecoin dikenal umumnya treasury issuer dan
    # wallet exchange — konsentrasi di sana bukan sinyal dump seperti
    # pada token biasa, jadi poinnya separuh dengan alasan eksplisit.
    conc_note = (" (konteks stablecoin: holder terbesar umumnya "
                 "treasury/exchange issuer)") if stable_kind == "known" else ""

    def conc(points):
        return points // 2 if stable_kind == "known" else points

    if top10 is None:
        why = (inspection or {}).get("largest_error")
        if why:
            add(6, f"Konsentrasi holder: tidak ada data — CoinGecko belum "
                   f"mengindeks holder token baru dan RPC membatasi "
                   f"getTokenLargestAccounts run ini ({why}) "
                   "(+6 ketidakpastian)")
        else:
            add(6, "Konsentrasi holder: tidak ada data (+6 ketidakpastian)")
    elif top10 > 50:
        add(conc(20), f"Top-10 holder menguasai {top10:.1f}% supply — risiko dump terpusat{conc_note}")
    elif top10 > 30:
        add(conc(12), f"Top-10 holder {top10:.1f}% supply — konsentrasi tinggi{conc_note}")
    elif top10 > 20:
        add(conc(6), f"Top-10 holder {top10:.1f}% supply{conc_note}")
    else:
        add(0, f"Top-10 holder {top10:.1f}% supply — distribusi cukup menyebar")
    if top1 is not None and top1 > 25:
        add(conc(10), f"Satu holder memegang {top1:.1f}% supply — satu wallet bisa menjatuhkan harga{conc_note}")

    # ---- fakta chain (inspector RPC) ----
    if inspection is None or not inspection.get("available"):
        why = (inspection or {}).get("error") or "inspector tidak dijalankan"
        add(6, f"Cross-check chain tidak tersedia run ini ({why}) (+6 ketidakpastian)")
    else:
        if inspection.get("mint_authority"):
            if stable_kind == "known":
                add(5, f"Mint authority issuer {stable[1]} ({stable[2]}) — "
                       "pencetakan terpusat adalah desain stablecoin "
                       "teregulasi; risiko utama bergeser ke peg & issuer")
            else:
                add(35, "Mint authority masih aktif — supply bisa dicetak tanpa batas kapan pun")
        else:
            add(0, "Mint authority sudah dicabut (supply tetap)")
        if inspection.get("freeze_authority"):
            if stable_kind == "known":
                add(5, "Freeze authority issuer — kemampuan freeze kepatuhan "
                       "(compliance) pada stablecoin teregulasi")
            else:
                add(15, "Freeze authority masih aktif — akun holder bisa dibekukan sepihak")
        else:
            add(0, "Freeze authority tidak ada")
        if inspection.get("permanent_delegate"):
            if stable_kind == "known":
                # PYUSD (Paxos) memakai permanent delegate sebagai
                # mekanisme kepatuhan/seizure teregulasi. Kuasa memindahkan
                # token tetap dinyatakan apa adanya, tetapi hard-fail
                # "setara rug" tidak konsisten untuk issuer yang memang
                # sudah dipercaya memegang mint+freeze authority.
                add(10, "Permanent delegate issuer stablecoin — issuer dapat "
                        "memindahkan token holder (mekanisme kepatuhan/"
                        "seizure teregulasi); kepercayaan pada issuer adalah "
                        "asumsi dasar stablecoin ini")
            else:
                hard_fail = True
                add(30, HARD_FAIL_PERMANENT_DELEGATE)
        fee_bps = inspection.get("transfer_fee_bps")
        if fee_bps:
            add(10 if fee_bps <= 300 else 16,
                f"Transfer fee Token-2022 {fee_bps/100:.2f}% per transfer")
        if inspection.get("transfer_hook"):
            add(8, "Transfer hook aktif — logika kustom berjalan di setiap transfer")
        if inspection.get("default_account_state_frozen"):
            add(12, "Akun baru default-nya frozen — pola honeypot, cek bisa/tidaknya menjual")
        if inspection.get("non_transferable"):
            add(25, "Token non-transferable — tidak bisa dipindahkan/dijual bebas")

    # ---- deviasi peg (hanya stablecoin dikenal) ----
    if stable_kind == "known":
        price = (token or {}).get("price_usd")
        if price is None:
            price = pool.get("price_usd")
        if price is None:
            add(4, "Peg: tidak ada data harga (+4 ketidakpastian)")
        else:
            dev = abs(price - 1.0) * 100
            if dev > 2:
                add(25, f"Harga ${price:.4f} menyimpang {dev:.2f}% dari peg $1 — risiko depeg")
            elif dev > 0.5:
                add(10, f"Harga ${price:.4f} menyimpang {dev:.2f}% dari peg $1 — peg mulai longgar")
            elif dev > 0.1:
                add(3, f"Harga ${price:.4f} — deviasi peg {dev:.2f}%")
            else:
                add(0, f"Peg sehat: ${price:.4f} (deviasi {dev:.2f}%)")

    score = min(100, score)
    return {"score": score, "verdict": _verdict(score, hard_fail),
            "reasons": reasons, "hard_fail": hard_fail,
            "stablecoin": stable_kind}


def rank_pools(scored):
    """Urutkan hasil scout: skor risiko terendah dulu. scored=[{pool, score,...}]"""
    return sorted(scored, key=lambda s: s["score"]["score"])
