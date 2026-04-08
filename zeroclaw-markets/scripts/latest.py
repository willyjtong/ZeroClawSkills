#!/usr/bin/env python3
"""Fetch the latest price and change % for a commodity, crypto, or stock.

Usage:
    python latest.py --instrument gold
    python latest.py --instrument AAPL
    python latest.py --instrument 0700.HK
    python latest.py --instrument "tencent"
    python latest.py --instrument gold silver bitcoin

Output (stdout, plain text):
    💰 Gold (GC=F): $3,142.50 ▲ +0.82%  [Open · as of Mar 24, 14:32 EST]
    📈 Apple Inc. (AAPL): $227.50 ▲ +1.23%  [Closed · as of Mar 24, 16:00 EST]
    📈 Tencent (0700.HK): HK$412.00 ▼ -0.55%
    📈 Kweichow Moutai (600519.SS): ¥1,820.00 ▲ +2.10%
"""

import argparse
import math
import os
import subprocess
import sys
import tempfile
from pathlib import Path

# ── SSL fix for corporate/proxy environments ──────────────────────────────────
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

# ── Project imports (after env is set) ────────────────────────────────────────
sys.path.insert(0, str(Path(__file__).parent.parent))

import yfinance as yf  # noqa: E402
from config.instruments import resolve  # noqa: E402


# ── Price helpers ─────────────────────────────────────────────────────────────

def _fast_price(ticker) -> tuple[float | None, float | None]:
    """Try ticker.fast_info for a live price and previous close.

    Returns (last_price, prev_close), either of which may be None if
    unavailable or NaN (e.g. outside trading hours for some feeds).
    """
    try:
        fi = ticker.fast_info
        last = fi.last_price
        prev = fi.previous_close
        last = last if (last is not None and not math.isnan(last)) else None
        prev = prev if (prev is not None and not math.isnan(prev)) else None
        return last, prev
    except Exception:
        return None, None


def _market_state(ticker, market: str) -> tuple[str | None, str | None]:
    """Infer market open/closed state from the most recent intraday bar.

    Returns (state, as_of) where state is 'Open'/'Closed' or None,
    and as_of is a formatted timestamp string or None.
    Skips the network call entirely for 24/7 crypto markets.
    """
    if market == "crypto":
        return None, None

    try:
        import pandas as pd
        intraday = ticker.history(period="1d", interval="1m")
        if intraday.empty:
            return "Closed", None
        last_ts = intraday.index[-1]
        now_utc = pd.Timestamp.now(tz="UTC")
        age_min = (now_utc - last_ts.tz_convert("UTC")).total_seconds() / 60
        as_of = last_ts.strftime("%b %d, %H:%M %Z")
        state = "Open" if age_min <= 30 else "Closed"
        return state, as_of
    except Exception:
        return None, None


# ── Core logic ────────────────────────────────────────────────────────────────

def fetch_latest(instrument: str) -> str:
    cfg = resolve(instrument)
    symbol = cfg["symbol"]
    emoji = cfg["emoji"]
    currency_symbol = cfg["currency_symbol"]
    market = cfg["market"]

    ticker = yf.Ticker(symbol)

    # 1. Try live price via fast_info
    price, prev_close = _fast_price(ticker)

    # 2. Fallback: daily history (also used when fast_info is unavailable)
    if price is None:
        hist = ticker.history(period="5d", interval="1d")
        if hist.empty:
            display = cfg.get("display_name") or symbol
            return f"⚠️ No data available for {display} ({symbol}). Market may be closed."
        price = hist["Close"].iloc[-1]
        if prev_close is None and len(hist) >= 2:
            prev_close = hist["Close"].iloc[-2]

    # 3. Market state + timestamp (best effort)
    state, as_of = _market_state(ticker, market)

    # 4. Change %
    if prev_close and prev_close != 0:
        change = price - prev_close
        change_pct = (change / prev_close) * 100
        arrow = "▲" if change >= 0 else "▼"
        sign = "+" if change_pct >= 0 else ""
        change_str = f"{arrow} {sign}{change_pct:.2f}%"
    else:
        change_str = "N/A"

    # 5. Resolve display name: config > ticker.info > symbol
    display_name = cfg.get("display_name")
    if not display_name:
        try:
            info = ticker.info
            display_name = info.get("longName") or info.get("shortName") or symbol
        except Exception:
            display_name = symbol

    price_str = f"{currency_symbol}{price:,.2f}"
    line = f"{emoji} {display_name} ({symbol}): {price_str} {change_str}"

    # Append market state badge
    badges = [b for b in [state, (f"as of {as_of}" if as_of else None)] if b]
    if badges:
        line += f"  [{' · '.join(badges)}]"

    return line


def main():
    parser = argparse.ArgumentParser(description="Fetch latest market price.")
    parser.add_argument(
        "--instrument",
        required=True,
        nargs="+",
        help=(
            "One or more instrument names, tickers, or company names "
            "(e.g. gold AAPL 0700.HK tencent)"
        ),
    )
    args = parser.parse_args()

    exit_code = 0
    for inst in args.instrument:
        try:
            print(fetch_latest(inst))
        except KeyError as e:
            print(f"⚠️ {e}", file=sys.stderr)
            exit_code = 1
        except Exception as e:
            print(f"⚠️ Error fetching data for '{inst}': {e}", file=sys.stderr)
            exit_code = 1

    if exit_code:
        sys.exit(exit_code)


if __name__ == "__main__":
    main()
