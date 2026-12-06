"""Watchlist RadarSol — kunci mint address, deteksi perubahan antar-run.

Pola dari watchlist MemeRadar (JSON lokal + ambang alert), diperluas:
state snapshot per mint (harga, likuiditas, mint/freeze authority) disimpan
di file yang sama, sehingga alert bisa berbunyi "authority berubah sejak
cek terakhir" — sinyal rug yang tidak terlihat dari harga saja.
"""

import json
import os

DEFAULT_PATH = os.path.join(os.path.dirname(__file__), "watchlist.json")
EXAMPLE_PATH = os.path.join(os.path.dirname(__file__), "watchlist.example.json")
DEFAULT = {"mints": [], "price_threshold_pct": 30.0,
           "liquidity_threshold_pct": 40.0, "state": {}}


def _read(path):
    with open(path) as f:
        wl = json.load(f)
    for k, v in DEFAULT.items():
        wl.setdefault(k, v)
    return wl


def load(path=DEFAULT_PATH):
    if os.path.exists(path):
        return _read(path)
    # watchlist.json adalah state runtime (ter-gitignore); clone segar
    # mulai dari template watchlist.example.json yang ter-track.
    if path == DEFAULT_PATH and os.path.exists(EXAMPLE_PATH):
        return _read(EXAMPLE_PATH)
    return json.loads(json.dumps(DEFAULT))


def save(wl, path=DEFAULT_PATH):
    with open(path, "w") as f:
        json.dump(wl, f, indent=2)


def add(mint, path=DEFAULT_PATH):
    wl = load(path)
    if mint not in wl["mints"]:
        wl["mints"].append(mint)
        save(wl, path)
    return wl


def _pct_change(old, new):
    if old in (None, 0) or new is None:
        return None
    return (new - old) / old * 100.0


def check(fetch_token, inspect, path=DEFAULT_PATH, now_iso=None):
    """Periksa watchlist. fetch_token(mint)->dict|None, inspect(mint)->dict.

    Mengembalikan daftar alert (mint, teks). State diperbarui dan disimpan.
    """
    wl = load(path)
    alerts = []
    for mint in wl["mints"]:
        token = fetch_token(mint)
        insp = inspect(mint)
        prev = wl["state"].get(mint) or {}
        price = (token or {}).get("price_usd")
        liq = (token or {}).get("liquidity_usd")
        if token is None:
            alerts.append((mint, "tidak ada data token (CoinGecko tidak menemukan mint ini)"))
        else:
            d = _pct_change(prev.get("price_usd"), price)
            if d is not None and abs(d) >= wl["price_threshold_pct"]:
                alerts.append((mint, f"harga bergerak {d:+.1f}% sejak cek terakhir "
                                     f"(ambang {wl['price_threshold_pct']:.0f}%)"))
            d = _pct_change(prev.get("liquidity_usd"), liq)
            if d is not None and abs(d) >= wl["liquidity_threshold_pct"]:
                alerts.append((mint, f"likuiditas berubah {d:+.1f}% sejak cek terakhir "
                                     f"(ambang {wl['liquidity_threshold_pct']:.0f}%)"))
        if insp and insp.get("available"):
            for field, label in (("mint_authority", "mint authority"),
                                 ("freeze_authority", "freeze authority")):
                old, new = prev.get(field), insp.get(field)
                if field in prev and old != new:
                    alerts.append((mint, f"{label} BERUBAH: {old or 'tidak ada'} → "
                                         f"{new or 'tidak ada'} — periksa segera"))
        wl["state"][mint] = {
            "price_usd": price, "liquidity_usd": liq,
            "mint_authority": (insp or {}).get("mint_authority"),
            "freeze_authority": (insp or {}).get("freeze_authority"),
            "seen_at": now_iso,
        }
    save(wl, path)
    return alerts
