import os
import sys
import tempfile

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from envload import load_dotenv


def _write_env(text):
    fd, path = tempfile.mkstemp(suffix=".env")
    with os.fdopen(fd, "w", encoding="utf-8") as fh:
        fh.write(text)
    return path


def test_loads_key_value_and_ignores_comments():
    path = _write_env("# komentar\n\nCOINGECKO_API_KEY=CG-test123\n")
    try:
        os.environ.pop("COINGECKO_API_KEY", None)
        loaded = load_dotenv(path)
        assert loaded["COINGECKO_API_KEY"] == "CG-test123"
        assert os.environ["COINGECKO_API_KEY"] == "CG-test123"
    finally:
        os.unlink(path)
        os.environ.pop("COINGECKO_API_KEY", None)


def test_existing_environment_wins():
    path = _write_env("COINGECKO_API_KEY=dari-file\n")
    try:
        os.environ["COINGECKO_API_KEY"] = "dari-env"
        load_dotenv(path)
        assert os.environ["COINGECKO_API_KEY"] == "dari-env"
    finally:
        os.unlink(path)
        os.environ.pop("COINGECKO_API_KEY", None)


def test_missing_file_is_not_an_error():
    assert load_dotenv("/tmp/radarsol-tidak-ada.env") == {}


def test_quotes_stripped():
    path = _write_env('SOLANA_RPC_URL="https://example.invalid"\n')
    try:
        os.environ.pop("SOLANA_RPC_URL", None)
        loaded = load_dotenv(path)
        assert loaded["SOLANA_RPC_URL"] == "https://example.invalid"
    finally:
        os.unlink(path)
        os.environ.pop("SOLANA_RPC_URL", None)


if __name__ == "__main__":
    test_loads_key_value_and_ignores_comments()
    test_existing_environment_wins()
    test_missing_file_is_not_an_error()
    test_quotes_stripped()
    print("envload tests OK")
