# zeroclaw-markets

A ZeroClaw skill that brings Gold, Silver, Bitcoin, and stock prices to WhatsApp.
Supports US stocks (NYSE/NASDAQ), Hong Kong stocks, and China A-shares.

## What it does

| User says | Response |
|-----------|----------|
| `latest gold` | `💰 Gold (GC=F): $3,142.50 ▲ +0.82%` |
| `latest AAPL` | `📈 Apple Inc. (AAPL): $227.50 ▲ +1.23%` |
| `latest 0700.HK` | `📈 Tencent Holdings (0700.HK): HK$412.00 ▼ -0.55%` |
| `latest tencent` | same as above (name search) |
| `trend gold` | 7-day price chart image |
| `trend 600519.SS` | 7-day chart for Kweichow Moutai |

Data source: Yahoo Finance via [yfinance](https://github.com/ranaroussi/yfinance).

---

## Requirements

- Python 3.10+
- `yfinance` and `matplotlib` installed in the Python environment ZeroClaw uses
- A running ZeroClaw instance with a WhatsApp channel configured

---

## Installation

### 1. Install Python dependencies

```bash
pip install yfinance matplotlib certifi
```

> **Corporate / proxy environments:** the scripts automatically build a combined
> CA bundle from certifi + the macOS system keychain on first run. No extra
> configuration needed on macOS. On Linux, ensure `ca-certificates` is installed.

### 2. Verify the scripts work

```bash
cd /path/to/zeroclaw-markets
python scripts/latest.py --instrument gold
python scripts/latest.py --instrument AAPL
python scripts/trend.py --instrument gold
# chart saved to /tmp/zeroclaw-markets/gold_trend.png
```

### 3. Install into ZeroClaw

Copy the skill into ZeroClaw's workspace:

```bash
mkdir -p ~/.zeroclaw/workspace/skills/zeroclaw-markets
cp -r SKILL.md scripts/ config/ ~/.zeroclaw/workspace/skills/zeroclaw-markets/
```

ZeroClaw loads skills from `~/.zeroclaw/workspace/skills/` automatically on startup.
No further registration is needed — the skill is picked up from `SKILL.md`.

### 4. Restart ZeroClaw

Restart the ZeroClaw process so it picks up the new skill.

### 5. Test via WhatsApp

Send any of these to your WhatsApp number:
- `latest gold`
- `latest AAPL`
- `trend bitcoin`
- `latest tencent` (name search)

---

## Re-installing after code changes

```bash
cp -r SKILL.md scripts/ config/ ~/.zeroclaw/workspace/skills/zeroclaw-markets/
```

Then restart ZeroClaw.

---

## Running tests

```bash
pip install pytest
python -m pytest tests/ -v
```

---

## Project structure

```
zeroclaw-markets/
├── CLAUDE.md               ← build instructions for Claude Code
├── SKILL.md                ← ZeroClaw skill definition (frontmatter + instructions)
├── scripts/
│   ├── latest.py           ← fetch latest price + change %
│   └── trend.py            ← generate 7-day chart image
├── config/
│   └── instruments.py      ← instrument definitions + resolve() logic
└── tests/
    ├── test_latest.py
    └── test_trend.py
```

## Supported instruments

| Name    | Symbol  | Exchange | Currency |
|---------|---------|----------|----------|
| Gold    | GC=F    | COMEX    | USD      |
| Silver  | SI=F    | COMEX    | USD      |
| Bitcoin | BTC-USD | Crypto   | USD      |
| US stocks | e.g. `AAPL` | NYSE/NASDAQ | USD |
| HK stocks | e.g. `0700.HK` | HKEX | HKD |
| China A-shares | e.g. `600519.SS` | SSE/SZSE | CNY |

To add more fixed instruments, edit `config/instruments.py`.
