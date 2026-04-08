#!/usr/bin/env python3
"""Generate a price chart for a commodity, crypto, or stock.

Period:
  • Stocks & commodities: 5 trading days (avoids weekend gaps)
  • Crypto: 7 calendar days (24/7 trading)

Usage:
    python trend.py --instrument gold
    python trend.py --instrument AAPL
    python trend.py --instrument 0700.HK
    python trend.py --instrument "tencent"

Output (stdout, last line):
    [IMAGE:/tmp/zeroclaw-markets/gold_trend.png]
    [IMAGE:/tmp/zeroclaw-markets/AAPL_trend.png]
    [IMAGE:/tmp/zeroclaw-markets/0700_HK_trend.png]
"""

import argparse
import os
import subprocess
import sys
import tempfile
from pathlib import Path

# ── SSL fix ───────────────────────────────────────────────────────────────────
def _build_ca_bundle() -> str:
    import certifi

    bundle_path = os.path.join(tempfile.gettempdir(), "zeroclaw-ca-bundle.pem")
    if os.path.exists(bundle_path):
        return bundle_path

    with open(bundle_path, "wb") as out:
        with open(certifi.where(), "rb") as f:
            out.write(f.read())
        try:
            result = subprocess.run(
                ["security", "find-certificate", "-a", "-p",
                 "/Library/Keychains/System.keychain"],
                capture_output=True, timeout=5,
            )
            if result.returncode == 0:
                out.write(result.stdout)
        except Exception:
            pass

    return bundle_path


if "CURL_CA_BUNDLE" not in os.environ:
    os.environ["CURL_CA_BUNDLE"] = _build_ca_bundle()

# ── Project imports ───────────────────────────────────────────────────────────
sys.path.insert(0, str(Path(__file__).parent.parent))

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.dates as mdates
import yfinance as yf  # noqa: E402
from config.instruments import INSTRUMENTS, resolve  # noqa: E402

OUTPUT_DIR = Path("/tmp/zeroclaw-markets")

# Currency label per market for the Y-axis
_CURRENCY_LABEL = {
    "us": "USD", "hk": "HKD", "cn": "CNY",
    "commodity": "USD", "crypto": "USD",
}


def _chart_period(market: str) -> tuple[str, str]:
    """Return (yfinance period, human label) based on market type."""
    if market == "crypto":
        return "7d", "7-day"
    return "5d", "5-day"  # 5 trading days ≈ 1 week, no weekend gaps


def _safe_filename(instrument: str, symbol: str) -> str:
    """Return a filesystem-safe stem for the chart filename.

    Fixed instruments use the user-provided name (e.g. "gold", "sp500").
    Dynamic stocks use the sanitised symbol (e.g. "0700_HK", "AAPL").
    Strips ^ from index tickers (e.g. ^GSPC → GSPC).
    """
    if instrument.strip().lower() in INSTRUMENTS:
        return instrument.strip().lower()
    return symbol.replace(".", "_").replace("^", "")


def generate_trend(instrument: str):
    """Fetch price history, render chart, return (path, None) or (None, error_str)."""
    cfg = resolve(instrument)
    symbol = cfg["symbol"]
    color = cfg["color"]
    currency_symbol = cfg["currency_symbol"]
    market = cfg["market"]

    period, period_label = _chart_period(market)

    ticker = yf.Ticker(symbol)
    hist = ticker.history(period=period, interval="1h")

    if hist.empty:
        display = cfg.get("display_name") or symbol
        return None, f"⚠️ No data available for {display} ({symbol}). Market may be closed."

    # Resolve display name
    display_name = cfg.get("display_name")
    if not display_name:
        try:
            info = ticker.info
            display_name = info.get("longName") or info.get("shortName") or symbol
        except Exception:
            display_name = symbol

    # Period statistics
    closes = hist["Close"]
    period_open = closes.iloc[0]
    period_high = closes.max()
    period_low = closes.min()
    latest = closes.iloc[-1]
    pct_change = (latest - period_open) / period_open * 100
    sign = "+" if pct_change >= 0 else ""
    stats_line = (
        f"H: {currency_symbol}{period_high:,.2f}  "
        f"L: {currency_symbol}{period_low:,.2f}  "
        f"{sign}{pct_change:.2f}%"
    )

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    stem = _safe_filename(instrument, symbol)
    out_path = OUTPUT_DIR / f"{stem}_trend.png"

    # ── Chart ─────────────────────────────────────────────────────────────────
    fig, ax = plt.subplots(figsize=(10, 4))
    try:
        fig.patch.set_facecolor("#0d0d0d")
        ax.set_facecolor("#0d0d0d")

        dates = hist.index

        ax.plot(dates, closes, color=color, linewidth=1.8, solid_capstyle="round")
        ax.fill_between(dates, closes, closes.min(), alpha=0.12, color=color)

        # Dotted reference line at period-open price
        ax.axhline(
            y=period_open,
            color="#555555",
            linewidth=0.8,
            linestyle=":",
        )

        ax.tick_params(colors="#aaaaaa", labelsize=8)
        ax.xaxis.set_major_formatter(mdates.DateFormatter("%b %d"))
        ax.xaxis.set_major_locator(mdates.DayLocator())
        fig.autofmt_xdate(rotation=0, ha="center")

        for spine in ax.spines.values():
            spine.set_edgecolor("#333333")

        currency_label = _CURRENCY_LABEL.get(market, "USD")
        ax.set_ylabel(currency_label, color="#666666", fontsize=8)

        ax.annotate(
            f"{currency_symbol}{latest:,.2f}",
            xy=(dates[-1], latest),
            xytext=(8, 0),
            textcoords="offset points",
            color=color,
            fontsize=9,
            fontweight="bold",
            va="center",
        )

        ax.set_title(
            f"{display_name} ({symbol}) — {period_label}\n{stats_line}",
            color="#cccccc",
            fontsize=10,
            pad=8,
        )

        plt.tight_layout()
        fig.savefig(out_path, dpi=150, bbox_inches="tight", facecolor=fig.get_facecolor())
    finally:
        plt.close(fig)

    return str(out_path), None


def main():
    parser = argparse.ArgumentParser(description="Generate price chart.")
    parser.add_argument(
        "--instrument",
        required=True,
        help="Instrument name, ticker, or company name (e.g. gold, AAPL, 0700.HK, tencent)",
    )
    args = parser.parse_args()

    try:
        path, err = generate_trend(args.instrument)
        if err:
            print(err, file=sys.stderr)
            sys.exit(1)
        print(f"[IMAGE:{path}]")
    except KeyError as e:
        print(f"⚠️ {e}", file=sys.stderr)
        sys.exit(1)
    except Exception as e:
        print(f"⚠️ Error generating chart: {e}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
