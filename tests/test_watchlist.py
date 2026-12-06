import json
import os
import sys
import tempfile

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

import watchlist as wl_mod


def test_load_falls_back_to_example_when_runtime_missing():
    with tempfile.TemporaryDirectory() as d:
        runtime = os.path.join(d, "watchlist.json")
        example = os.path.join(d, "watchlist.example.json")
        with open(example, "w") as f:
            json.dump({"mints": ["MintContoh111"], "state": {}}, f)
        old_default, old_example = wl_mod.DEFAULT_PATH, wl_mod.EXAMPLE_PATH
        wl_mod.DEFAULT_PATH, wl_mod.EXAMPLE_PATH = runtime, example
        try:
            # path eksplisit: default-arg load/save terikat saat definisi,
            # jadi patch DEFAULT_PATH saja tidak cukup untuk tes.
            wl = wl_mod.load(runtime)
            assert wl["mints"] == ["MintContoh111"]
            assert wl["price_threshold_pct"] == 30.0  # default terisi
            # save menulis file runtime, template tidak berubah
            wl_mod.save(wl, runtime)
            assert os.path.exists(runtime)
            assert json.load(open(example))["mints"] == ["MintContoh111"]
            # runtime menang atas template pada load berikutnya
            wl["mints"].append("MintRuntime222")
            wl_mod.save(wl, runtime)
            assert wl_mod.load(runtime)["mints"] == ["MintContoh111", "MintRuntime222"]
        finally:
            wl_mod.DEFAULT_PATH, wl_mod.EXAMPLE_PATH = old_default, old_example


def test_explicit_missing_path_returns_default():
    with tempfile.TemporaryDirectory() as d:
        wl = wl_mod.load(os.path.join(d, "tidak-ada.json"))
        assert wl == wl_mod.DEFAULT


if __name__ == "__main__":
    test_load_falls_back_to_example_when_runtime_missing()
    test_explicit_missing_path_returns_default()
    print("watchlist tests OK")
