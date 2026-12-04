# RadarSol — penjaga pool baru Solana berbahasa Indonesia

Agent riset yang menyaring pool Solana yang baru lahir, memeriksa risiko
mint-nya langsung ke chain, dan menulis brief yang setiap angkanya bisa
ditelusur ke sumbernya. Dibangun untuk track **AI Agents** di hackathon
CoinGecko Long Tail (Superteam Earn).

RadarSol adalah alat riset read-only: tidak melakukan trading, tidak
menandatangani transaksi, tidak memegang dana, dan tidak memberi saran
keuangan. Skor risikonya adalah saringan awal yang transparan — setiap
poin punya alasan tertulis.

## Menjalankan

Butuh Python 3.10+. Tidak ada dependensi di luar standard library.

```bash
git clone <repo-ini> && cd radarsol

# Mode mock — tanpa API key, memakai data rekaman (dilabeli "mock fixture"):
python3 main.py --mock scout
python3 main.py --mock cek RUGx8kP3mN7vQ2wZ9tYb5Hc4Jd6Fs1Ag3Ue7Kq8Mn2P
python3 main.py --mock watch
python3 main.py --mock brief --out brief.html   # lalu buka brief.html di browser

# Mode live:
cp .env.example .env   # isi COINGECKO_API_KEY
python3 main.py scout
python3 main.py cek <mint-address>
python3 main.py watch --add <mint-address>
python3 main.py brief --out brief.html

# Tes (semua offline, mode mock):
python3 tests/test_risk_scorer.py
python3 tests/test_parsers.py
python3 tests/test_e2e_mock.py
python3 tests/test_envload.py
```

Tanpa `COINGECKO_API_KEY`, perintah live berhenti dengan pesan yang jelas
(bukan crash) dan menyarankan `--mock`. Perintah `cek` tetap berguna tanpa
key CoinGecko: memo-nya berjalan mode RPC-only dan dilabeli demikian.

## Perintah

| Perintah | Fungsi |
|---|---|
| `scout` | Tarik pool Solana terbaru, saring likuiditas minimum, beri skor risiko 0–100, urutkan risiko terendah |
| `cek <mint>` | Memo due-diligence satu token: data CoinGecko + pemeriksaan mint langsung ke Solana RPC |
| `watch` | Periksa watchlist mint; alert bila harga/likuiditas menembus ambang atau authority berubah sejak cek terakhir |
| `brief` | Tulis brief HTML satu file (tanpa aset eksternal) untuk dibaca/dibagikan/di-screenshot |

## How CoinGecko API is used

CoinGecko adalah sumber data pasar utama RadarSol — semua angka harga,
likuiditas, volume, dan konsentrasi holder berasal dari API onchain
CoinGecko (network `solana`):

| Endpoint | Dipakai untuk |
|---|---|
| `GET /onchain/pools/megafilter` | Scout utama: pool Solana terbaru tersaring likuiditas/umur |
| `GET /onchain/networks/solana/new_pools` | Fallback scout bila megafilter tidak tersedia di key |
| `GET /onchain/networks/solana/tokens/{address}` | Harga, FDV, market cap, likuiditas total, jumlah holder, distribusi top-10 |
| `GET /onchain/networks/solana/tokens/{address}/top_holders` | Konsentrasi holder per alamat untuk skor risiko |
| `GET /onchain/search/pools` | Menemukan pool utama dari mint yang dimasukkan user |
| `GET /simple/price` | Konteks harga SOL di brief |

Setiap angka di output disertai sumbernya (endpoint + waktu ambil).
Data yang tidak tersedia ditulis "tidak ada data" — agent tidak pernah
mengarang angka. Mode `--mock` memakai fixture berbentuk respons asli
CoinGecko di `mock/fixtures.py` dan selalu dilabeli `[mock fixture]`.

Data pasar disediakan oleh CoinGecko. Atribusi tampil di setiap output
CLI dan brief HTML.

## How Solana is used

RadarSol membaca Solana mainnet secara langsung lewat JSON-RPC publik
(read-only, tanpa kunci, tanpa tanda tangan, tanpa SOL):

| Method RPC | Dipakai untuk |
|---|---|
| `getAccountInfo` (jsonParsed) | Mint/freeze authority, program SPL Token vs Token-2022, ekstensi (permanent delegate, transfer fee, transfer hook, default account state, non-transferable) |
| `getTokenSupply` | Supply & desimal untuk perhitungan konsentrasi |
| `getTokenLargestAccounts` | Cross-check konsentrasi token account terbesar (dilabeli jujur: token account, bukan wallet unik) |

Fakta chain ini digabungkan dengan data CoinGecko di `risk_scorer.py`:
mint authority yang masih aktif adalah potongan poin terbesar (+35),
permanent delegate Token-2022 adalah hard-fail. Bila RPC tidak terjangkau,
skor tetap jalan dari data CoinGecko dan ketidakhadiran cross-check
dinyatakan eksplisit di output. Endpoint RPC bisa diganti lewat
`SOLANA_RPC_URL`.

## Skor risiko

0 = paling aman, 100 = paling berisiko. Verdict: **LOLOS** (<35),
**WASPADA** (35–64), **DITOLAK** (≥65, atau hard-fail permanent delegate).
Faktor: likuiditas, umur pool, rasio volume/likuiditas, konsentrasi
top-10 & holder terbesar, mint/freeze authority, ekstensi Token-2022.
Setiap faktor mencetak alasannya dalam Bahasa Indonesia beserta poinnya,
sehingga user bisa membantah skornya — bukan kotak hitam.

**Konteks stablecoin** (kalibrasi live 4 Des 2026): live run pertama
menilai USDC 56 WASPADA dan USDT 74 DITOLAK — mint/freeze authority
issuer dan konsentrasi treasury/exchange adalah desain normal stablecoin
teregulasi, bukan sinyal rug. Stablecoin dikenal (mint terverifikasi:
USDC, USDT, PYUSD) kini dinilai dengan bobot issuer yang diringankan
(mint +5, freeze +5, permanent delegate issuer +10 tanpa hard-fail,
konsentrasi separuh, turnover pool stablecoin tidak dihukum sebagai
wash) **ditambah** skor deviasi peg (deviasi >2% = +25 risiko depeg).
Setelah kalibrasi: USDC 19 LOLOS, USDT 26 LOLOS, PYUSD 34 LOLOS.
Token bersimbol mirip stablecoin dengan mint tak dikenal tidak dipercaya:
+10 peringatan token tiruan dan dinilai sebagai token biasa. Live run
yang sama juga menemukan pool bervolume 24j $3–$6 terskor setara pool
aktif — kini volume nyaris nol (<$100) dikenai +6.

## Built from 1 Dec

RadarSol dibangun selama build window hackathon (mulai 1 Des 2026) sebagai
fitur baru yang terpisah dari MemeRadar, proyek CMC kami sebelumnya.
Yang **baru** di repo ini:

- `cg_client.py` — klien CoinGecko onchain (menggantikan klien CMC sepenuhnya)
- `solana_rpc.py` — inspector mint Solana (kemampuan yang tidak ada di MemeRadar)
- `risk_scorer.py` — skor risiko pool baru (MemeRadar mengskor momentum harga, bukan risiko mint)
- `scout` + `cek` — alur kerja pool-baru & due-diligence mint (baru)
- `brief_html.py` — generator brief HTML satu file (baru)
- Fixture mock CoinGecko/RPC + tes parser/inspector (baru)

Yang **diwarisi sebagai pola** dari MemeRadar (ditulis ulang, bukan disalin
sebagai produk): struktur CLI argparse + `--mock`, watchlist JSON lokal
(kini berkunci mint + deteksi perubahan authority), template penjelasan
Bahasa Indonesia yang tidak mengarang angka, dan pola tes plain-assert.

## Struktur

```
main.py          CLI (scout/cek/watch/brief, --mock)
cg_client.py     klien CoinGecko onchain + parser + fallback
solana_rpc.py    inspector mint read-only + parser Token-2022
risk_scorer.py   skor risiko transparan
explainer.py     memo & brief teks Bahasa Indonesia
brief_html.py    brief HTML satu file
watchlist.py     watchlist mint + snapshot state + alert perubahan
mock/fixtures.py fixture rekaman berbentuk respons asli (mode mock)
tests/           tes offline (scorer, parser/inspector, e2e mock)
docs/            contoh brief HTML hasil mode mock
```

## Screenshot

_(menyusul: brief scout, memo token DITOLAK, memo token LOLOS, alert watchlist — diambil dari run live sebelum submit)_

## Lisensi & atribusi

Data pasar: CoinGecko. Pemeriksaan chain: Solana RPC publik (read-only).
RadarSol tidak berafiliasi dengan CoinGecko, Solana Foundation, atau
Superteam. Bukan saran keuangan.
