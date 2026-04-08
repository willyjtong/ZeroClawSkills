INSTRUMENTS = {
    "gold": {
        "symbol": "GC=F",
        "exchange": "COMEX",
        "display_name": "Gold",
        "color": "#FFD700",
        "currency_symbol": "$",
        "market": "commodity",
        "emoji": "💰",
    },
    "silver": {
        "symbol": "SI=F",
        "exchange": "COMEX",
        "display_name": "Silver",
        "color": "#C0C0C0",
        "currency_symbol": "$",
        "market": "commodity",
        "emoji": "💰",
    },
    "bitcoin": {
        "symbol": "BTC-USD",
        "exchange": "Crypto",
        "display_name": "Bitcoin",
        "color": "#F7931A",
        "currency_symbol": "$",
        "market": "crypto",
        "emoji": "💰",
    },
    "oil": {
        "symbol": "CL=F",
        "exchange": "NYMEX",
        "display_name": "Crude Oil",
        "color": "#8B4513",
        "currency_symbol": "$",
        "market": "commodity",
        "emoji": "💰",
    },
    "sp500": {
        "symbol": "^GSPC",
        "exchange": "INDEX",
        "display_name": "S&P 500",
        "color": "#00FF7F",
        "currency_symbol": "$",
        "market": "us",
        "emoji": "📊",
    },
    "nasdaq": {
        "symbol": "^IXIC",
        "exchange": "INDEX",
        "display_name": "NASDAQ",
        "color": "#7B68EE",
        "currency_symbol": "$",
        "market": "us",
        "emoji": "📊",
    },
    "hangseng": {
        "symbol": "^HSI",
        "exchange": "INDEX",
        "display_name": "Hang Seng",
        "color": "#FF6B35",
        "currency_symbol": "HK$",
        "market": "hk",
        "emoji": "📊",
    },
}

# Common aliases → instrument key
ALIASES = {
    "crude":          "oil",
    "crude oil":      "oil",
    "wti":            "oil",
    "spx":            "sp500",
    "s&p":            "sp500",
    "s&p500":         "sp500",
    "s&p 500":        "sp500",
    "snp":            "sp500",
    "ndx":            "nasdaq",
    "comp":           "nasdaq",
    "nasdaq composite": "nasdaq",
    "hsi":            "hangseng",
    "hang seng":      "hangseng",
    "hang seng index": "hangseng",
    "btc":            "bitcoin",
    "xbt":            "bitcoin",
}

# Per-market defaults for dynamic stock lookups
MARKET_COLORS = {
    "us": "#00BFFF",
    "hk": "#FF6B35",
    "cn": "#E63946",
}

CURRENCY_SYMBOLS = {
    "us": "$",
    "hk": "HK$",
    "cn": "¥",
}


def detect_market(symbol: str) -> str:
    """Return the market key for a ticker symbol based on its suffix."""
    upper = symbol.upper()
    if upper.endswith(".HK"):
        return "hk"
    if upper.endswith(".SS") or upper.endswith(".SZ"):
        return "cn"
    return "us"


def _looks_like_ticker(s: str) -> bool:
    """Return True if s looks like a direct ticker symbol rather than a name."""
    if "." in s:
        return True  # e.g. 0700.HK, 600519.SS, BRK.B
    # Strip leading ^ for index tickers (e.g. ^GSPC, ^HSI)
    stripped = s.lstrip("^")
    # All-caps alphanumeric (hyphens allowed, e.g. BTC-USD), ≤6 chars after stripping hyphens
    clean = stripped.replace("-", "")
    return clean.isalnum() and clean.isupper() and len(clean) <= 6


def stock_config(symbol: str) -> dict:
    """Build a config dict for a dynamic stock/ETF ticker."""
    market = detect_market(symbol)
    return {
        "symbol": symbol,
        "display_name": None,   # scripts fetch from ticker.info at runtime
        "color": MARKET_COLORS[market],
        "currency_symbol": CURRENCY_SYMBOLS[market],
        "market": market,
        "emoji": "📈",
    }


def resolve(name: str) -> dict:
    """Resolve an instrument name or ticker to a config dict.

    Resolution order:
    1. Aliases → fixed instrument key
    2. Fixed instruments (gold, silver, bitcoin, oil, sp500 …) by lowercase name
    3. Fixed instruments by symbol (e.g. user types "GC=F" or "^GSPC")
    4. Ticker-like input (contains ".", starts with "^", or ALL-CAPS ≤6 chars) → stock_config
    5. Plain text name → yf.Search() to find best matching ticker

    Raises KeyError if the instrument cannot be resolved.
    """
    key = name.strip().lower()

    # 1. Aliases
    key = ALIASES.get(key, key)

    # 2. Fixed by name
    if key in INSTRUMENTS:
        return INSTRUMENTS[key]

    stripped = name.strip()

    # 3. Fixed by symbol
    for cfg in INSTRUMENTS.values():
        if cfg["symbol"].upper() == stripped.upper():
            return cfg

    # 4. Looks like a ticker — use directly
    if _looks_like_ticker(stripped):
        return stock_config(stripped)

    # 5. Plain name — search via yfinance (lazy import keeps SSL fix in scripts)
    import yfinance as yf

    search = yf.Search(stripped, max_results=5)
    quotes = getattr(search, "quotes", [])

    if not quotes:
        supported = ", ".join(INSTRUMENTS.keys())
        raise KeyError(
            f"Could not find a ticker for '{name}'. "
            f"Try a ticker symbol directly (e.g. AAPL, 0700.HK, 600519.SS). "
            f"Fixed instruments: {supported}"
        )

    # Prefer equity results; fall back to first result
    best = next(
        (q for q in quotes if q.get("typeDisp", "").lower() == "equity"),
        quotes[0],
    )
    symbol = best["symbol"]
    cfg = stock_config(symbol)
    # Populate display_name from search result so scripts skip the info call
    cfg["display_name"] = best.get("longname") or best.get("shortname")
    return cfg
