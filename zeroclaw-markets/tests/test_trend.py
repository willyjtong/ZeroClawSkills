"""Tests for scripts/trend.py"""

import sys
from pathlib import Path
from unittest.mock import MagicMock, patch

import pandas as pd
import pytest
import yfinance

sys.path.insert(0, str(Path(__file__).parent.parent))

from scripts.trend import generate_trend


def _make_hist(n=48, base=3100.0):
    index = pd.date_range("2026-03-06", periods=n, freq="h", tz="America/New_York")
    closes = [base + i * 0.5 for i in range(n)]
    return pd.DataFrame({"Close": closes}, index=index)


def _search_mock(quotes):
    m = MagicMock()
    m.quotes = quotes
    return lambda *a, **kw: m


@pytest.fixture(autouse=True)
def mock_yfinance(monkeypatch):
    ticker_mock = MagicMock()
    ticker_mock.info = {}

    fi = MagicMock()
    fi.last_price = float("nan")
    fi.previous_close = float("nan")
    ticker_mock.fast_info = fi

    monkeypatch.setattr("scripts.trend.yf.Ticker", lambda symbol: ticker_mock)
    monkeypatch.setattr(yfinance, "Search", _search_mock([]))
    return ticker_mock


# ── Fixed instruments ─────────────────────────────────────────────────────────

class TestFixedInstruments:
    def test_gold_creates_png(self, mock_yfinance, tmp_path, monkeypatch):
        mock_yfinance.history.return_value = _make_hist()
        monkeypatch.setattr("scripts.trend.OUTPUT_DIR", tmp_path)

        path, err = generate_trend("gold")

        assert err is None
        assert path.endswith("gold_trend.png")
        assert Path(path).exists()
        assert Path(path).stat().st_size > 0

    def test_silver_creates_png(self, mock_yfinance, tmp_path, monkeypatch):
        mock_yfinance.history.return_value = _make_hist()
        monkeypatch.setattr("scripts.trend.OUTPUT_DIR", tmp_path)

        path, err = generate_trend("silver")

        assert err is None
        assert path.endswith("silver_trend.png")

    def test_bitcoin_creates_png(self, mock_yfinance, tmp_path, monkeypatch):
        mock_yfinance.history.return_value = _make_hist(base=80000.0)
        monkeypatch.setattr("scripts.trend.OUTPUT_DIR", tmp_path)

        path, err = generate_trend("bitcoin")

        assert err is None
        assert path.endswith("bitcoin_trend.png")

    def test_oil_creates_png(self, mock_yfinance, tmp_path, monkeypatch):
        mock_yfinance.history.return_value = _make_hist(base=80.0)
        monkeypatch.setattr("scripts.trend.OUTPUT_DIR", tmp_path)

        path, err = generate_trend("oil")

        assert err is None
        assert path.endswith("oil_trend.png")

    def test_sp500_creates_png(self, mock_yfinance, tmp_path, monkeypatch):
        mock_yfinance.history.return_value = _make_hist(base=5500.0)
        monkeypatch.setattr("scripts.trend.OUTPUT_DIR", tmp_path)

        path, err = generate_trend("sp500")

        assert err is None
        # fixed instrument "sp500" → stem is "sp500"
        assert path.endswith("sp500_trend.png")
        assert Path(path).exists()

    def test_hangseng_creates_png(self, mock_yfinance, tmp_path, monkeypatch):
        mock_yfinance.history.return_value = _make_hist(base=20000.0)
        monkeypatch.setattr("scripts.trend.OUTPUT_DIR", tmp_path)

        path, err = generate_trend("hangseng")

        assert err is None
        # fixed instrument "hangseng" → stem is "hangseng"
        assert path.endswith("hangseng_trend.png")

    def test_empty_history_returns_error(self, mock_yfinance):
        mock_yfinance.history.return_value = pd.DataFrame()
        path, err = generate_trend("gold")
        assert path is None
        assert "⚠️" in err
        assert "No data" in err

    def test_output_dir_is_created(self, mock_yfinance, tmp_path, monkeypatch):
        mock_yfinance.history.return_value = _make_hist()
        output_dir = tmp_path / "nested" / "dir"
        monkeypatch.setattr("scripts.trend.OUTPUT_DIR", output_dir)

        path, err = generate_trend("gold")

        assert err is None
        assert output_dir.exists()


# ── Period selection ──────────────────────────────────────────────────────────

class TestPeriodSelection:
    def _called_period(self, mock_yfinance) -> str:
        """Extract the period= kwarg from the last ticker.history() call."""
        call = mock_yfinance.history.call_args
        return call.kwargs.get("period") or call[1].get("period")

    def test_crypto_uses_7d(self, mock_yfinance, tmp_path, monkeypatch):
        mock_yfinance.history.return_value = _make_hist()
        monkeypatch.setattr("scripts.trend.OUTPUT_DIR", tmp_path)
        generate_trend("bitcoin")
        assert self._called_period(mock_yfinance) == "7d"

    def test_us_stock_uses_5d(self, mock_yfinance, tmp_path, monkeypatch):
        mock_yfinance.history.return_value = _make_hist(base=220.0)
        monkeypatch.setattr("scripts.trend.OUTPUT_DIR", tmp_path)
        generate_trend("AAPL")
        assert self._called_period(mock_yfinance) == "5d"

    def test_hk_stock_uses_5d(self, mock_yfinance, tmp_path, monkeypatch):
        mock_yfinance.history.return_value = _make_hist(base=400.0)
        monkeypatch.setattr("scripts.trend.OUTPUT_DIR", tmp_path)
        generate_trend("0700.HK")
        assert self._called_period(mock_yfinance) == "5d"

    def test_cn_stock_uses_5d(self, mock_yfinance, tmp_path, monkeypatch):
        mock_yfinance.history.return_value = _make_hist(base=1800.0)
        monkeypatch.setattr("scripts.trend.OUTPUT_DIR", tmp_path)
        generate_trend("600519.SS")
        assert self._called_period(mock_yfinance) == "5d"

    def test_commodity_uses_5d(self, mock_yfinance, tmp_path, monkeypatch):
        mock_yfinance.history.return_value = _make_hist()
        monkeypatch.setattr("scripts.trend.OUTPUT_DIR", tmp_path)
        generate_trend("gold")
        assert self._called_period(mock_yfinance) == "5d"


# ── Dynamic stock lookups ─────────────────────────────────────────────────────

class TestStockLookup:
    def test_us_stock_filename_uses_symbol(self, mock_yfinance, tmp_path, monkeypatch):
        mock_yfinance.history.return_value = _make_hist(base=220.0)
        mock_yfinance.info = {"longName": "Apple Inc."}
        monkeypatch.setattr("scripts.trend.OUTPUT_DIR", tmp_path)

        path, err = generate_trend("AAPL")

        assert err is None
        assert path.endswith("AAPL_trend.png")
        assert Path(path).exists()

    def test_hk_stock_filename_safe(self, mock_yfinance, tmp_path, monkeypatch):
        mock_yfinance.history.return_value = _make_hist(base=400.0)
        mock_yfinance.info = {"longName": "Tencent Holdings"}
        monkeypatch.setattr("scripts.trend.OUTPUT_DIR", tmp_path)

        path, err = generate_trend("0700.HK")

        assert err is None
        assert path.endswith("0700_HK_trend.png")  # dot replaced with underscore
        assert Path(path).exists()

    def test_cn_stock_filename_safe(self, mock_yfinance, tmp_path, monkeypatch):
        mock_yfinance.history.return_value = _make_hist(base=1800.0)
        mock_yfinance.info = {"longName": "Kweichow Moutai"}
        monkeypatch.setattr("scripts.trend.OUTPUT_DIR", tmp_path)

        path, err = generate_trend("600519.SS")

        assert err is None
        assert path.endswith("600519_SS_trend.png")

    def test_name_search_uses_resolved_symbol_for_filename(
        self, mock_yfinance, tmp_path, monkeypatch
    ):
        monkeypatch.setattr(
            yfinance, "Search",
            _search_mock([{"symbol": "AAPL", "longname": "Apple Inc.", "typeDisp": "Equity"}]),
        )
        mock_yfinance.history.return_value = _make_hist(base=220.0)
        monkeypatch.setattr("scripts.trend.OUTPUT_DIR", tmp_path)

        path, err = generate_trend("apple")

        assert err is None
        assert path.endswith("AAPL_trend.png")

    def test_unknown_name_raises(self, mock_yfinance):
        with pytest.raises(KeyError, match="Could not find"):
            generate_trend("unobtanium")


# ── CLI ───────────────────────────────────────────────────────────────────────

class TestCLI:
    def test_main_prints_image_path(self, mock_yfinance, tmp_path, monkeypatch, capsys):
        mock_yfinance.history.return_value = _make_hist()
        monkeypatch.setattr("scripts.trend.OUTPUT_DIR", tmp_path)

        from scripts.trend import main
        with patch("sys.argv", ["trend.py", "--instrument", "gold"]):
            main()

        out = capsys.readouterr().out.strip()
        assert out.startswith("[IMAGE:")
        assert out.endswith("]")
        assert "gold_trend.png" in out

    def test_main_exits_on_unknown_name(self, mock_yfinance, capsys):
        from scripts.trend import main
        with patch("sys.argv", ["trend.py", "--instrument", "unobtanium"]):
            with pytest.raises(SystemExit) as exc:
                main()
        assert exc.value.code == 1

    def test_main_exits_on_empty_data(self, mock_yfinance, capsys):
        mock_yfinance.history.return_value = pd.DataFrame()
        from scripts.trend import main
        with patch("sys.argv", ["trend.py", "--instrument", "gold"]):
            with pytest.raises(SystemExit) as exc:
                main()
        assert exc.value.code == 1

    def test_main_exits_on_fetch_error(self, mock_yfinance, capsys):
        mock_yfinance.history.side_effect = RuntimeError("network failure")
        from scripts.trend import main
        with patch("sys.argv", ["trend.py", "--instrument", "gold"]):
            with pytest.raises(SystemExit) as exc:
                main()
        assert exc.value.code == 1
