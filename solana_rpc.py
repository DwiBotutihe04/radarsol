"""Inspector mint Solana — read-only JSON-RPC publik, tanpa kunci/tanda tangan.

Membaca getAccountInfo (jsonParsed), getTokenSupply, dan
getTokenLargestAccounts untuk satu mint, lalu mengekstrak fakta yang relevan
untuk skor risiko: mint/freeze authority, program SPL vs Token-2022, dan
ekstensi berbahaya (permanent delegate, transfer fee, transfer hook,
default account state frozen, non-transferable).

Kegagalan RPC tidak pernah crash: hasil mengembalikan available=False dengan
pesan Bahasa Indonesia, dan pemanggil melabeli cross-check chain sebagai
tidak tersedia untuk run tersebut.
"""

import http.client
import json
import os
import sys
import time
import urllib.error
import urllib.request

sys.path.insert(0, os.path.dirname(__file__))

DEFAULT_RPC = "https://api.mainnet-beta.solana.com"
SPL_TOKEN_PROGRAM = "TokenkegQfeZyiNwAJbNbGKPFXCWuBvf9Ss623VQ5DA"
TOKEN_2022_PROGRAM = "TokenzQdBNbLqP5VEhdkAS6EPFLC1PHnBqCXEpPxuEb"
B58_ALPHABET = set("123456789ABCDEFGHJKLMNPQRSTUVWXYZabcdefghijkmnopqrstuvwxyz")


def is_valid_mint(mint):
    return (isinstance(mint, str) and 32 <= len(mint) <= 44
            and all(c in B58_ALPHABET for c in mint))


def parse_mint_account(raw):
    """Ekstrak fakta mint dari respons getAccountInfo jsonParsed (fungsi murni)."""
    value = ((raw.get("result") or {}).get("value"))
    if value is None:
        return {"exists": False}
    owner = value.get("owner")
    parsed = ((value.get("data") or {}).get("parsed") or {})
    info = parsed.get("info") or {}
    program = ("token-2022" if owner == TOKEN_2022_PROGRAM
               else "spl-token" if owner == SPL_TOKEN_PROGRAM else owner)
    flags = {
        "permanent_delegate": None,
        "transfer_fee_bps": None,
        "transfer_hook": None,
        "default_account_state_frozen": False,
        "non_transferable": False,
    }
    ext_names = []
    for ext in info.get("extensions") or []:
        name = ext.get("extension")
        state = ext.get("state") or {}
        if name:
            ext_names.append(name)
        if name == "permanentDelegate":
            flags["permanent_delegate"] = state.get("delegate")
        elif name == "transferFeeConfig":
            newer = state.get("newerTransferFee") or {}
            flags["transfer_fee_bps"] = newer.get("transferFeeBasisPoints")
        elif name == "transferHook":
            flags["transfer_hook"] = state.get("programId")
        elif name == "defaultAccountState":
            flags["default_account_state_frozen"] = state.get("accountState") == "frozen"
        elif name == "nonTransferable":
            flags["non_transferable"] = True
    return {
        "exists": True,
        "program": program,
        "decimals": info.get("decimals"),
        "supply_raw": info.get("supply"),
        "mint_authority": info.get("mintAuthority"),
        "freeze_authority": info.get("freezeAuthority"),
        "extensions": ext_names,
        **flags,
    }


def parse_largest_accounts(raw, supply_ui):
    """Konsentrasi dari getTokenLargestAccounts.

    Jujur soal batasnya: ini token account terbesar, bukan wallet unik.
    Akun beramount 0 disaring. Persentase dihitung terhadap supply UI.
    """
    out = []
    for acc in ((raw.get("result") or {}).get("value") or []):
        ui = acc.get("uiAmount")
        if not ui:
            continue
        pct = (ui / supply_ui * 100.0) if supply_ui else None
        out.append({"address": acc.get("address"), "amount_ui": ui, "pct": pct})
    out.sort(key=lambda x: -(x["pct"] or 0))
    return out


class SolanaInspector:
    def __init__(self, rpc_url=None, mock=False):
        if rpc_url is None and not os.environ.get("SOLANA_RPC_URL"):
            from envload import load_dotenv
            load_dotenv()
        self.rpc_url = rpc_url or os.environ.get("SOLANA_RPC_URL") or DEFAULT_RPC
        self.mock = mock
        if mock:
            from mock import fixtures
            self._fx = fixtures

    def _rpc(self, method, params):
        body = json.dumps({"jsonrpc": "2.0", "id": 1, "method": method,
                           "params": params}).encode()
        # RPC publik sesekali memutus koneksi di tengah respons
        # (http.client.RemoteDisconnected) dan membalas 429 untuk metode
        # mahal seperti getTokenLargestAccounts (keduanya teramati live
        # 4 Des 2026). Retry dengan backoff untuk kegagalan transien.
        last_err = None
        url = self.rpc_url
        for attempt in range(3):
            req = urllib.request.Request(
                url, data=body, headers={"Content-Type": "application/json"})
            try:
                with urllib.request.urlopen(req, timeout=20) as resp:
                    return json.load(resp)
            except urllib.error.HTTPError as e:
                # Endpoint publik kadang membalas 307/308 ke host lain
                # (teramati 4 Des 2026); urllib tidak mengikuti redirect
                # POST, jadi ikuti Location secara manual (HTTPS saja).
                loc = e.headers.get("Location") if e.headers else None
                if e.code in (307, 308) and loc and loc.startswith("https://"):
                    url = loc
                    last_err = e
                    continue
                last_err = e
                if attempt < 2:
                    time.sleep(1.2 * (attempt + 1))
            except (OSError, http.client.HTTPException,
                    json.JSONDecodeError) as e:
                last_err = e
                if attempt < 2:
                    time.sleep(1.2 * (attempt + 1))
        raise last_err

    def inspect_mint(self, mint):
        """Inspeksi satu mint. Selalu mengembalikan dict; tidak pernah raise."""
        base = {"mint": mint, "source": f"Solana RPC {self.rpc_url} (read-only)"
                + (" [mock fixture]" if self.mock else "")}
        if not is_valid_mint(mint):
            return {**base, "available": False,
                    "error": "Alamat mint tidak valid (bukan base58 32–44 karakter)."}
        try:
            if self.mock:
                acc_raw = self._fx.RPC_ACCOUNTS_RAW.get(mint)
                if acc_raw is None:
                    return {**base, "available": False,
                            "error": "Mint tidak ditemukan di fixture mock."}
                supply_raw = self._fx.RPC_SUPPLY_RAW.get(mint) or {}
                largest_raw = self._fx.RPC_LARGEST_RAW.get(mint)
            else:
                acc_raw = self._rpc("getAccountInfo",
                                    [mint, {"encoding": "jsonParsed"}])
                time.sleep(0.4)  # pacing: RPC publik membatasi burst
                supply_raw = self._rpc("getTokenSupply", [mint])
                largest_raw = None
                largest_error = None
                # getTokenLargestAccounts adalah metode termahal dan yang
                # paling sering kena 429 di RPC publik (teramati 4 Des
                # 2026, termasuk endpoint cadangan). Backoff lebih panjang
                # khusus panggilan ini; kegagalan tetap dilabeli jujur.
                for wait in (0, 4, 7):
                    if wait:
                        time.sleep(wait)
                    try:
                        largest_raw = self._rpc("getTokenLargestAccounts",
                                                [mint])
                        largest_error = None
                        break
                    except Exception as e:
                        largest_error = str(e)
        except (OSError, http.client.HTTPException,
                json.JSONDecodeError) as e:
            return {**base, "available": False,
                    "error": f"RPC Solana tidak bisa dihubungi ({e})"}
        parsed = parse_mint_account(acc_raw)
        if not parsed.get("exists"):
            return {**base, "available": False,
                    "error": "Akun mint tidak ditemukan di Solana mainnet."}
        supply_ui = ((supply_raw.get("result") or {}).get("value") or {}).get("uiAmount")
        largest = parse_largest_accounts(largest_raw, supply_ui) if largest_raw else []
        return {**base, "available": True, **parsed,
                "supply_ui": supply_ui, "largest_accounts": largest,
                "largest_error": locals().get("largest_error")}
