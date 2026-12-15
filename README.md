# RadarSol — peringatan dini rug & manipulasi pool Solana untuk agen AI

> **For judges (30 seconds):** RadarSol cross-checks every new Solana pool
> across **two independent indexers (CoinGecko + DexPaprika)** plus on-chain
> mint inspection, and outputs an auditable 0–100 risk score. Measured live
> 11 Dec 2026: **10 of 31 pools showed >30% liquidity divergence** between
> sources — invisible to any single-source agent. Run it keyless:
> `python3 main.py --mock scout`. Demo: https://youtu.be/k33Wef9CDCU

Agent riset berbahasa Indonesia yang memberi agen AI (dan manusia di
belakangnya) bacaan risiko pool Solana yang baru lahir — bukan dari satu
sumber pasar, melainkan dari **dua sumber independen yang saling
mengoreksi**: CoinGecko dan DexPaprika, ditambah pemeriksaan mint
langsung ke chain. Dibangun untuk track **AI Agents** di hackathon
CoinGecko Long Tail (Superteam Earn).

Kenapa dua sumber? Karena satu sumber bisa berbohong tanpa berniat
bohong. Live run 11 Des 2026 membuktikannya dengan angka: dari 31 pool
yang terlihat di kedua sumber, 10 menunjukkan divergensi likuiditas
>30% — termasuk BULL/SOL yang dibaca CoinGecko $1.625 tetapi
DexPaprika $42.990 (divergensi 96,2%), dan sembilan pool pump.fun yang
dibaca CoinGecko $0 padahal cadangan kurvanya $4.941–$9.371. RadarSol
menampilkan divergensi itu sebagai sinyal manipulasi/ketidakpastian,
bukan menyembunyikannya; 21 pool lain sepakat dalam <2–28%, jadi
flag-nya selektif. Outputnya terstruktur per faktor (skor 0–100 +
alasan tertulis + label sumber per angka) agar bisa dikonsumsi agen
lain, bukan hanya dibaca manusia. Bukti lengkap:
`docs/live-run-20261211.md`.

RadarSol adalah alat riset read-only: tidak melakukan trading, tidak
menandatangani transaksi, tidak memegang dana, dan tidak memberi saran
keuangan. Skor risikonya adalah saringan awal yang transparan — setiap
poin punya alasan tertulis.

**Demo video (90 detik):** https://youtu.be/k33Wef9CDCU — live run
9 Des 2026 (watch alert +65,2%, empat pool klon nama $SUPERNOVA) plus
rekaman live run 7 Des (pool TESLA runtuh 98% dalam ±20 menit).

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
python3 tests/test_watchlist.py
python3 tests/test_pairwise.py
python3 tests/test_main_pool.py
python3 tests/test_dexpaprika.py
```

Tanpa `COINGECKO_API_KEY`, perintah live berhenti dengan pesan yang jelas
(bukan crash) dan menyarankan `--mock`. Perintah `cek` tetap berguna tanpa
key CoinGecko: memo-nya berjalan mode RPC-only dan dilabeli demikian.
`DEXPAPRIKA_API_KEY` bersifat opsional: sumber kedua DexPaprika berjalan
keyless dengan kuota anonim terbatas; key gratis (100rb request/bulan,
tanpa kartu) menaikkan kuotanya.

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

## Sumber data kedua: DexPaprika (pilot 10 Des 2026, bukti live 11 Des 2026)

RadarSol punya celah yang kami temukan sendiri di live run 7 Des: scout
hanya secepat indeksasi CoinGecko — pool yang belum masuk indeks
CoinGecko tidak terlihat sama sekali. Pilot 10 Des menambahkan
**DexPaprika** sebagai sumber kedua yang mengindeks pool langsung dari
chain (11 DEX Solana termasuk PumpSwap):

| Endpoint | Dipakai untuk |
|---|---|
| `GET /networks/solana/pools/search` (order_by=created_at) | Pool terbaru versi DexPaprika untuk digabung ke scout |
| `GET /networks/solana/pools/search?token_address=` | Cek silang pool satu mint pada perintah `cek` |

Aturan gabungnya (`pool_merge.py`) transparan dan dilabeli per pool di
setiap output:

- Pool yang sama di kedua sumber digabung satu — angka CoinGecko yang
  dipakai untuk skor, angka DexPaprika disimpan sebagai cek silang;
  selisih likuiditas >30% ditampilkan eksplisit, bukan disembunyikan.
- Pool yang **hanya** ada di DexPaprika tetap masuk scout berlabel
  "DexPaprika saja — belum terindeks CoinGecko". Inilah penutup celah
  indeksasi: pool seperti itu kini tetap diskor (dari data pool
  DexPaprika + pemeriksaan RPC), bukan hilang dari radar.
- Bila DexPaprika tidak terjangkau (kuota anonim habis, API down),
  scout lanjut berbasis CoinGecko dan ketiadaan sumber kedua dinyatakan
  di output. Tidak ada crash, tidak ada angka karangan.

Batas jujur pilot ini: tier keyless/gratis DexPaprika tidak melihat
pool berumur <1 jam (pool semuda itu hanya tampil di plan berbayar),
jadi sumber kedua menutup celah indeksasi untuk pool berumur ≥1 jam;
pool menit-pertama tetap wilayah CoinGecko + RPC. Key gratis opsional
lewat `DEXPAPRIKA_API_KEY` di `.env` (header `Authorization` tanpa
skema Bearer). Mode mock memuat fixture DexPaprika berbentuk respons
asli — termasuk satu pool khusus-DexPaprika dan satu divergensi
likuiditas — sehingga jalur gabungnya teruji offline di
`tests/test_dexpaprika.py`.

**Bukti live 11 Des 2026** (key gratis aktif, `docs/live-run-20261211.md`):
scout dua sumber menilai 10 pool termasuk 3 pool khusus-DexPaprika
(Rocket Cat/SOL $60.739 dan HNDL/SOL $99.442, keduanya 22 LOLOS —
HNDL dengan peringatan volume 33,3× likuiditas). Run divergensi pada
31 pool yang terlihat di kedua sumber menemukan 10 divergensi
likuiditas >30%: terkuat BULL/SOL (CoinGecko $1.625 vs DexPaprika
$42.990, 96,2%) dan sembilan pool pump.fun yang dibaca CoinGecko $0
vs cadangan kurva $4.941–$9.371 di DexPaprika. Divergensi volume tanpa
divergensi likuiditas juga tertangkap (MOONCAT/WBTC: volume berbeda
10×, likuiditas sepakat 2,4%) — sinyal wash yang tak terlihat dari
satu sumber. Simbol nama-ganda pada mint berbeda terdeteksi di jendela
yang sama (MOONCAT 3 mint, SOLUCKY/NBR/FOMO masing-masing 4).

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

## Status run terakhir (7 Des 2026)

Live run 07:31–07:55 WITA: scout menilai 14 pool baru (SOL $60,87, +8,7%
hari itu), brief memuat 17 pool dengan 2 lolos filter risiko (MINT,
PIXELBOTS), watch melakukan 3x cek ulang tanpa alert ambang. Temuan
lapangan: pool TESLA kehilangan likuiditas dari $11.613 menjadi nyaris
nol dalam ±20 menit (harga −98%) — pola rug pool baru yang tertangkap
memo watch secara live. Dua perbaikan dari run ini: penalti wash
trading kini mensyaratkan volume absolut ≥$100 (tidak lagi menumpuk di
pool debu), dan pemilihan pool utama kini berdasarkan likuiditas
tertinggi. Suite tes: 36/36 hijau, termasuk 19/19 kasus pairwise PICT
(31.104 kombinasi → 19 kasus, 355/355 pasangan terverifikasi) dan tes
regresi untuk kedua perbaikan di atas.

## Studi kasus: keruntuhan TESLA (7 Des 2026)

Pool TESLA muncul dengan likuiditas $11.613 — cukup besar untuk
terlihat meyakinkan di pemindaian awal. Dalam ±20 menit likuiditasnya
runtuh ke nyaris nol dan harga jatuh 98%. RadarSol tidak
merekomendasikan pool ini: memo watch mencatat keruntuhannya secara
live, dan brief menandainya sebagai pola rug pool baru. Kasus ini
menunjukkan kenapa RadarSol memisahkan scout (menemukan), cek
(menyaring), dan watch (mengawasi perubahan) — likuiditas sesaat bukan
bukti keamanan; yang penting adalah apakah likuiditas itu bertahan
saat diawasi.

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
dexpaprika_client.py  klien DexPaprika (sumber kedua) + parser
pool_merge.py    gabung/dedupe dua sumber + label + cek silang divergensi
solana_rpc.py    inspector mint read-only + parser Token-2022
risk_scorer.py   skor risiko transparan
explainer.py     memo & brief teks Bahasa Indonesia
brief_html.py    brief HTML satu file
watchlist.py     watchlist mint + snapshot state + alert perubahan
watchlist.example.json  template watchlist ter-track; state runtime ditulis ke watchlist.json (ter-gitignore, dibuat otomatis dari template)
mock/fixtures.py fixture rekaman berbentuk respons asli (mode mock)
tests/           tes offline (scorer, parser/inspector, e2e mock)
docs/            contoh brief HTML hasil mode mock
```

## Screenshot

Semua screenshot lebar 1600 px, diambil 6 Des 2026. Caption membedakan
run live (data CoinGecko + Solana RPC saat itu) dan mode mock (fixture
rekaman) apa adanya.

### 1. Brief scout live

![Brief scout live RadarSol](docs/screenshots/01-scout-live.png)

*Live run 6 Des 2026, diambil 01:25 UTC — bagian atas brief HTML dari
`python3 main.py brief` (15 pool): konteks SOL $58.04 (+3.4% 24j) dan
empat pool LOLOS teratas (WARDEN 23, Democat 23, Quantum AI 29,
SPEED 34). Sumber pool: CoinGecko onchain megafilter. Inspeksi RPC
dibatasi 10 mint per run demi kuota RPC publik; pool di luar batas itu
dilabeli "inspector tidak dijalankan" dan dikenai poin ketidakpastian.*

### 2. Memo cek token LOLOS

![Memo cek token LOLOS](docs/screenshots/02-cek-lolos.png)

*Live run 6 Des 2026, diambil 01:09 UTC — memo `cek` GUY
(8RYp…pump), skor 31/100 LOLOS: data CoinGecko digabung pemeriksaan
mint Solana RPC (Token-2022, mint authority dicabut, freeze authority
tidak ada). Konsentrasi holder belum terindeks dan RPC membatasi
getTokenLargestAccounts (HTTP 429) run ini — ketidakpastian itu
dikenai +6 dan ditulis eksplisit, bukan ditebak.*

### 3. Memo cek token DITOLAK

![Memo cek token DITOLAK](docs/screenshots/03-cek-ditolak.png)

*Mode mock (fixture rekaman) — memo `cek` RugRocket (RUGX) DITOLAK
91/100: likuiditas kecil, konsentrasi top-10 71,5%, mint authority
aktif. Dipakai karena live run 6 Des tidak menemukan token DITOLAK
di dua scout (min likuiditas $1.000 dan $100); token berisiko
tertinggi live hari itu WASPADA 51/100 (lihat
docs/live-run-20261206.md).*

### 4. Alert watchlist live

![Alert watchlist RadarSol](docs/screenshots/04-watch-alert.png)

*Live run 6 Des 2026 — alert `watch` pada recheck 01:26 UTC, 19 menit
setelah baseline 01:07 UTC: MONY (C8rf…pump) harga +120,0% (ambang
30%) dan likuiditas +121,1% (ambang 40%). GUY pada watchlist yang
sama tidak menembus ambang. Data: CoinGecko + Solana RPC publik
(read-only).*

## Lisensi & atribusi

Data pasar: CoinGecko (utama) + DexPaprika (sumber kedua, read-only).
Pemeriksaan chain: Solana RPC publik (read-only).
RadarSol tidak berafiliasi dengan CoinGecko, DexPaprika, Solana
Foundation, atau Superteam. Bukan saran keuangan.
