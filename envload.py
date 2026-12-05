"""Loader .env minimal (standard library saja).

README RadarSol menyuruh pengguna menyalin .env.example menjadi .env lalu
menjalankan mode live. Modul ini membuat instruksi itu benar-benar bekerja:
nilai KEY=VALUE di file .env di samping modul ini dimuat ke os.environ
hanya bila variabelnya belum ada di environment (environment asli menang).
Baris kosong dan baris diawali # diabaikan; tanda kutip pembungkus dilepas.
"""

import os


def load_dotenv(path=None):
    """Muat .env ke os.environ (tanpa menimpa yang sudah ada).

    Mengembalikan dict nilai yang dimuat dari file. File yang tidak ada
    bukan error — mode mock tetap jalan tanpa .env. RADARSOL_NO_DOTENV=1
    mematikan pemuatan (dipakai tes agar terisolasi dari .env lokal).
    """
    if os.environ.get("RADARSOL_NO_DOTENV"):
        return {}
    if path is None:
        path = os.path.join(os.path.dirname(os.path.abspath(__file__)), ".env")
    loaded = {}
    try:
        with open(path, encoding="utf-8") as fh:
            lines = fh.readlines()
    except OSError:
        return loaded
    for raw in lines:
        line = raw.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, _, value = line.partition("=")
        key = key.strip()
        value = value.strip().strip('"').strip("'")
        if not key:
            continue
        loaded[key] = value
        if key not in os.environ:
            os.environ[key] = value
    return loaded
