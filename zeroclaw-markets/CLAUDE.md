# zeroclaw-markets

A ZeroClaw skill pack that brings financial market prices to WhatsApp.
Built as a ZeroClaw extension using Python scripts called via ZeroClaw's shell tool.

## Project Goal
Allow users to query commodity futures, crypto, and stock prices across
China A-shares, Hong Kong, and US markets via WhatsApp,
powered by the ZeroClaw agent runtime.

## Two commands the bot must handle
1. `latest <ticker or name>` — return current price + change %
2. `trend <ticker or name>` — return a 7-day price chart as an image

## Supported Instruments

### Fixed instruments (resolved by name)
| Name    | Symbol  | Exchange | Currency |
|---------|---------|----------|----------|
| Gold    | GC=F    | COMEX    | USD      |
| Silver  | SI=F    | COMEX    | USD      |
| Bitcoin | BTC-USD | Crypto   | USD      |

### Dynamic stock lookup (resolved by ticker or company name)
| Market        | Ticker format  | Example tickers        | Currency |
|---------------|----------------|------------------------|----------|
| US stocks     | `AAPL`         | AAPL, TSLA, GOOGL      | USD      |
| HK stocks     | `0700.HK`      | 0700.HK, 9988.HK       | HKD      |
| China A-share | `600519.SS`    | 600519.SS (Shanghai)   | CNY      |
|               | `000858.SZ`    | 000858.SZ (Shenzhen)   | CNY      |

## Input Resolution
Scripts must accept either a ticker symbol or a company name:
- If the input matches a known fixed instrument name (gold, silver, bitcoin)
  → look it up in config/instruments.py
- If the input looks like a ticker (contains `.` or is ALL-CAPS ≤6 chars)
  → pass directly to yfinance
- Otherwise (plain text name like "apple" or "tencent")
  → use yf.Search(query) to resolve to a ticker, pick the best match,
    then fetch with yfinance

Market detection from ticker suffix:
- `.HK`  → HK stock, currency HKD
- `.SS`  → China A-share (Shanghai), currency CNY
- `.SZ`  → China A-share (Shenzhen), currency CNY
- no suffix / `-USD` → US stock or crypto, currency USD

## Tech Stack
- ZeroClaw (Rust) — agent runtime + WhatsApp channel
- Python 3 — price fetching + chart generation
- yfinance — market data source (supports all four markets above)
- matplotlib — chart image generation
- SQLite — local price cache

## Project Structure
zeroclaw-markets/
├── CLAUDE.md               ← this file
├── SKILL.md                ← ZeroClaw skill instructions
├── scripts/
│   ├── latest.py           ← fetch latest price + change %
│   └── trend.py            ← generate 7-day chart image
├── config/
│   └── instruments.py      ← fixed instrument definitions + resolve() helper
├── tests/
│   ├── test_latest.py
│   └── test_trend.py
└── README.md               ← setup instructions

## Output Format

latest.py must print plain text. Currency symbol matches the market:
  💰 Gold (GC=F): $3,142.50 ▲ +0.82%
  📈 Apple (AAPL): $227.50 ▲ +1.23%
  📈 Tencent (0700.HK): HK$412.00 ▼ -0.55%
  📈 Kweichow Moutai (600519.SS): ¥1,820.00 ▲ +2.10%

Currency prefixes by market:
- USD → $
- HKD → HK$
- CNY → ¥

trend.py must save chart to /tmp/zeroclaw-markets/<safe_ticker>_trend.png
where safe_ticker is the ticker with `.` replaced by `_` (e.g. 0700_HK).
Print the path on the last line so ZeroClaw can send it as:
  [IMAGE:/tmp/zeroclaw-markets/AAPL_trend.png]
  [IMAGE:/tmp/zeroclaw-markets/0700_HK_trend.png]

## Coding Rules
- Python scripts must be self-contained with no shared state
- Always handle market closed / no data gracefully
- Chart style: dark background, instrument-colored line, clean minimal
  - Fixed instruments use their defined color (gold=#FFD700, etc.)
  - US stocks: #00BFFF (blue)
  - HK stocks: #FF6B35 (orange-red)
  - China A-shares: #E63946 (red)
- Currency is shown per-market, not always USD
- Use argparse for CLI arguments: python latest.py --instrument AAPL
- Name search via yf.Search must be best-effort: if no result found, print
  a clear error message and exit 1

---

## Then your opening prompt to Claude Code

Once inside the project folder, start Claude Code with:
```
You are building zeroclaw-markets, a ZeroClaw skill pack for
querying commodity, crypto, and stock prices via WhatsApp.

Read CLAUDE.md first, then:
1. Create scripts/latest.py
2. Create scripts/trend.py
3. Create config/instruments.py
4. Create SKILL.md for ZeroClaw
5. Create tests/ for both scripts
6. Create README.md with setup instructions

Start with scripts/latest.py and confirm it works before moving on.
```
