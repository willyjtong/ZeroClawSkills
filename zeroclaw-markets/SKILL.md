---
name: zeroclaw-markets
description: "Use this skill when the user asks about financial market prices, stock prices, commodity prices, or crypto prices. Triggers on: 'latest <instrument>', 'trend <instrument>', 'price of <stock>', 'show me <ticker> chart', 'how is <stock> doing', 'gold price', 'silver price', 'bitcoin price', 'what is AAPL trading at', 'show me a chart for tencent', or any request to fetch or visualise the current price or recent price history of Gold, Silver, Bitcoin, US stocks, Hong Kong stocks, or China A-share stocks."
---

# zeroclaw-markets

Fetches live commodity, crypto, and stock prices for Gold, Silver, Bitcoin, US stocks (NYSE/NASDAQ), Hong Kong stocks, and China A-shares.

## Supported inputs

The `--instrument` argument accepts any of:
- Fixed names: `gold`, `silver`, `bitcoin`
- Direct ticker symbols: `AAPL`, `TSLA`, `0700.HK`, `600519.SS`, `000858.SZ`
- Company names: `apple`, `tencent`, `kweichow moutai` (resolved via search)

## Command: latest price

When the user wants the current price and day-over-day change, run:

```bash
python scripts/latest.py --instrument <instrument>
```

Print the output directly to the user. Examples:
```
💰 Gold (GC=F): $3,142.50 ▲ +0.82%
📈 Apple Inc. (AAPL): $227.50 ▲ +1.23%
📈 Tencent Holdings Limited (0700.HK): HK$412.00 ▼ -0.55%
📈 Kweichow Moutai Co., Ltd. (600519.SS): ¥1,820.00 ▲ +2.10%
```

## Command: 7-day trend chart

When the user wants a price chart or trend, run:

```bash
python scripts/trend.py --instrument <instrument>
```

The script prints a single line like `[IMAGE:/tmp/zeroclaw-markets/AAPL_trend.png]`.
Send that image to the user.

## Error handling

- If a script exits with code 1, reply: _"Sorry, I couldn't fetch that data right now. The market may be closed or the ticker wasn't found."_
- Never show raw Python tracebacks to the user.
- If the user provides an ambiguous name and the search fails, ask them to provide the ticker symbol directly (e.g. `AAPL`, `0700.HK`).
