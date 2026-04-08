"""Tests for scripts/latest.py"""

import sys
from pathlib import Path
from unittest.mock import MagicMock, patch

import pandas as pd
import pytest
import yfinance

sys.path.insert(0, str(Path(__file__).parent.parent))

from scripts.latest import fetch_latest


def _make_hist(*closes):
    index = pd.date_range("2026-03-06", periods=len(closes), freq="D", tz="America/New_York")
    return pd.DataFrame({"Close": list(closes)}, index=index)


def _search_mock(quotes):
    """Return a yf.Search-like mock that yields the given quotes list."""
    m = MagicMock()
    m.quotes = quotes
    return lambda *a, **kw: m


@pytest.fixture(autouse=True)
def mock_yfinance(monkeypatch):
    """Patch yf.Ticker and yf.Search so tests never hit the network.

    fast_info returns NaN for price/prev_close so all tests exercise the
    history-based fallback path (same as before the fast_info addition).
    """
    ticker_mock = MagicMock()
    ticker_mock.info = {}

    fi = MagicMock()
    fi.last_price = float("nan")
    fi.previous_close = float("nan")
    ticker_mock.fast_info = fi

    monkeypatch.setattr("scripts.latest.yf.Ticker", lambda symbol: ticker_mock)
    # Default search returns nothing (unknown names raise KeyError)
    monkeypatch.setattr(yfinance, "Search", _search_mock([]))
    return ticker_mock


# ── Fixed instruments ─────────────────────────────────────────────────────────

class TestFixedInstruments:
    def test_gold_price_and_gain(self, mock_yfinance):
        mock_yfinance.history.return_value = _make_hist(3100.0, 3142.5)
        result = fetch_latest("gold")
        assert "Gold" in result
        assert "GC=F" in result
        assert "$3,142.50" in result
        assert "▲" in result
        assert "+1.37%" in result
        assert "💰" in result

    def test_silver_price_and_loss(self, mock_yfinance):
        mock_yfinance.history.return_value = _make_hist(30.0, 29.4)
        result = fetch_latest("silver")
        assert "Silver" in result
        assert "SI=F" in result
        assert "$29.40" in result
        assert "▼" in result
        assert "-2.00%" in result

    def test_bitcoin(self, mock_yfinance):
        mock_yfinance.history.return_value = _make_hist(80000.0, 82000.0)
        result = fetch_latest("bitcoin")
        assert "Bitcoin" in result
        assert "BTC-USD" in result
        assert "$82,000.00" in result
        assert "💰" in result

    def test_oil(self, mock_yfinance):
        mock_yfinance.history.return_value = _make_hist(78.0, 80.5)
        result = fetch_latest("oil")
        assert "Crude Oil" in result
        assert "CL=F" in result
        assert "$80.50" in result
        assert "💰" in result

    def test_sp500(self, mock_yfinance):
        mock_yfinance.history.return_value = _make_hist(5500.0, 5550.0)
        result = fetch_latest("sp500")
        assert "S&P 500" in result
        assert "^GSPC" in result
        assert "$5,550.00" in result
        assert "📊" in result

    def test_nasdaq(self, mock_yfinance):
        mock_yfinance.history.return_value = _make_hist(17000.0, 17200.0)
        result = fetch_latest("nasdaq")
        assert "NASDAQ" in result
        assert "^IXIC" in result
        assert "📊" in result

    def test_hangseng(self, mock_yfinance):
        mock_yfinance.history.return_value = _make_hist(20000.0, 20500.0)
        result = fetch_latest("hangseng")
        assert "Hang Seng" in result
        assert "^HSI" in result
        assert "HK$20,500.00" in result
        assert "📊" in result

    def test_case_insensitive(self, mock_yfinance):
        mock_yfinance.history.return_value = _make_hist(3100.0, 3150.0)
        assert "Gold" in fetch_latest("GOLD")
        assert "Gold" in fetch_latest("Gold")

    def test_single_row_shows_na(self, mock_yfinance):
        mock_yfinance.history.return_value = _make_hist(3000.0)
        assert "N/A" in fetch_latest("gold")

    def test_exact_zero_change(self, mock_yfinance):
        mock_yfinance.history.return_value = _make_hist(3100.0, 3100.0)
        result = fetch_latest("gold")
        assert "▲" in result
        assert "+0.00%" in result

    def test_empty_history_returns_warning(self, mock_yfinance):
        mock_yfinance.history.return_value = pd.DataFrame()
        result = fetch_latest("gold")
        assert "⚠️" in result
        assert "No data" in result


# ── Aliases ───────────────────────────────────────────────────────────────────

class TestAliases:
    def test_crude_resolves_to_oil(self, mock_yfinance):
        mock_yfinance.history.return_value = _make_hist(78.0, 80.0)
        result = fetch_latest("crude")
        assert "CL=F" in result
        assert "Crude Oil" in result

    def test_wti_resolves_to_oil(self, mock_yfinance):
        mock_yfinance.history.return_value = _make_hist(78.0, 80.0)
        assert "CL=F" in fetch_latest("wti")

    def test_spx_resolves_to_sp500(self, mock_yfinance):
        mock_yfinance.history.return_value = _make_hist(5500.0, 5600.0)
        assert "^GSPC" in fetch_latest("spx")

    def test_s_and_p_500_resolves(self, mock_yfinance):
        mock_yfinance.history.return_value = _make_hist(5500.0, 5600.0)
        assert "^GSPC" in fetch_latest("s&p 500")

    def test_hsi_resolves_to_hangseng(self, mock_yfinance):
        mock_yfinance.history.return_value = _make_hist(20000.0, 20500.0)
        assert "^HSI" in fetch_latest("hsi")

    def test_btc_resolves_to_bitcoin(self, mock_yfinance):
        mock_yfinance.history.return_value = _make_hist(80000.0, 82000.0)
        assert "BTC-USD" in fetch_latest("btc")


# ── Dynamic stock lookups ─────────────────────────────────────────────────────

class TestStockLookup:
    def test_us_stock_direct_ticker(self, mock_yfinance):
        mock_yfinance.history.return_value = _make_hist(220.0, 227.5)
        mock_yfinance.info = {"longName": "Apple Inc."}
        result = fetch_latest("AAPL")
        assert "Apple Inc." in result
        assert "AAPL" in result
        assert "$227.50" in result
        assert "📈" in result

    def test_us_stock_falls_back_to_symbol_without_info(self, mock_yfinance):
        mock_yfinance.history.return_value = _make_hist(500.0, 510.0)
        mock_yfinance.info = {}
        result = fetch_latest("TSLA")
        assert "TSLA" in result
        assert "$510.00" in result

    def test_hk_stock_direct_ticker(self, mock_yfinance):
        mock_yfinance.history.return_value = _make_hist(400.0, 412.0)
        mock_yfinance.info = {"longName": "Tencent Holdings"}
        result = fetch_latest("0700.HK")
        assert "Tencent Holdings" in result
        assert "0700.HK" in result
        assert "HK$412.00" in result
        assert "📈" in result

    def test_cn_shanghai_stock(self, mock_yfinance):
        mock_yfinance.history.return_value = _make_hist(1800.0, 1820.0)
        mock_yfinance.info = {"longName": "Kweichow Moutai"}
        result = fetch_latest("600519.SS")
        assert "Kweichow Moutai" in result
        assert "600519.SS" in result
        assert "¥1,820.00" in result
        assert "📈" in result

    def test_cn_shenzhen_stock(self, mock_yfinance):
        mock_yfinance.history.return_value = _make_hist(100.0, 105.0)
        mock_yfinance.info = {"shortName": "Wuliangye"}
        result = fetch_latest("000858.SZ")
        assert "Wuliangye" in result
        assert "¥105.00" in result

    def test_seven_char_allcaps_triggers_name_search(self, mock_yfinance, monkeypatch):
        # 7-char ALL-CAPS input should NOT be treated as a ticker; must go to name search
        monkeypatch.setattr(
            yfinance, "Search",
            _search_mock([{"symbol": "005930.KS", "longname": "Samsung Electronics", "typeDisp": "Equity"}]),
        )
        mock_yfinance.history.return_value = _make_hist(60000.0, 61000.0)
        result = fetch_latest("SAMSUNG")
        assert "Samsung Electronics" in result
        assert "005930.KS" in result

    def test_name_search_resolves_ticker(self, mock_yfinance, monkeypatch):
        monkeypatch.setattr(
            yfinance, "Search",
            _search_mock([{"symbol": "AAPL", "longname": "Apple Inc.", "typeDisp": "Equity"}]),
        )
        mock_yfinance.history.return_value = _make_hist(220.0, 227.5)
        result = fetch_latest("apple")
        assert "Apple Inc." in result
        assert "AAPL" in result
        assert "$" in result

    def test_name_search_prefers_equity_result(self, mock_yfinance, monkeypatch):
        monkeypatch.setattr(
            yfinance, "Search",
            _search_mock([
                {"symbol": "AAPL-FUND", "longname": "Apple ETF", "typeDisp": "ETF"},
                {"symbol": "AAPL", "longname": "Apple Inc.", "typeDisp": "Equity"},
            ]),
        )
        mock_yfinance.history.return_value = _make_hist(220.0, 227.5)
        result = fetch_latest("apple")
        assert "AAPL" in result
        assert "Apple Inc." in result

    def test_unknown_name_raises(self, mock_yfinance):
        # Search returns nothing → KeyError
        with pytest.raises(KeyError, match="Could not find"):
            fetch_latest("unobtanium")


# ── CLI ───────────────────────────────────────────────────────────────────────

class TestCLI:
    def test_main_prints_result(self, mock_yfinance, capsys):
        mock_yfinance.history.return_value = _make_hist(3100.0, 3200.0)
        from scripts.latest import main
        with patch("sys.argv", ["latest.py", "--instrument", "gold"]):
            main()
        out = capsys.readouterr().out
        assert "Gold" in out
        assert "\n" in out

    def test_main_multi_instrument(self, mock_yfinance, capsys):
        mock_yfinance.history.return_value = _make_hist(3100.0, 3200.0)
        from scripts.latest import main
        with patch("sys.argv", ["latest.py", "--instrument", "gold", "silver"]):
            main()
        out = capsys.readouterr().out
        assert "Gold" in out
        assert "Silver" in out

    def test_main_multi_partial_error_exits_1(self, mock_yfinance, capsys):
        """Valid instrument prints; unknown instrument causes exit 1."""
        mock_yfinance.history.return_value = _make_hist(3100.0, 3200.0)
        from scripts.latest import main
        with patch("sys.argv", ["latest.py", "--instrument", "gold", "unobtanium"]):
            with pytest.raises(SystemExit) as exc:
                main()
        assert exc.value.code == 1
        out = capsys.readouterr().out
        assert "Gold" in out  # valid result still printed

    def test_main_exits_on_unknown_name(self, mock_yfinance, capsys):
        from scripts.latest import main
        with patch("sys.argv", ["latest.py", "--instrument", "unobtanium"]):
            with pytest.raises(SystemExit) as exc:
                main()
        assert exc.value.code == 1

    def test_main_exits_on_fetch_error(self, mock_yfinance, capsys):
        mock_yfinance.history.side_effect = RuntimeError("network failure")
        from scripts.latest import main
        with patch("sys.argv", ["latest.py", "--instrument", "gold"]):
            with pytest.raises(SystemExit) as exc:
                main()
        assert exc.value.code == 1
