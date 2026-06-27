#!/usr/bin/env python3
"""Daily market watch report generator."""

import sys
import datetime
from pathlib import Path

try:
    import yfinance as yf
except ImportError:
    print("Error: yfinance not installed. Run: pip install -r requirements.txt")
    sys.exit(1)


INDICES = {
    "^GSPC": "S&P 500",
    "^DJI": "Dow Jones",
    "^IXIC": "NASDAQ",
    "^VIX": "VIX (Fear Index)",
    "^N225": "Nikkei 225",
    "^HSI": "Hang Seng",
    "000001.SS": "Shanghai Composite",
}

TECH_STOCKS = {
    "AAPL": "Apple",
    "MSFT": "Microsoft",
    "GOOGL": "Alphabet",
    "AMZN": "Amazon",
    "NVDA": "NVIDIA",
    "META": "Meta",
    "TSLA": "Tesla",
    "TSM": "TSMC",
    "AVGO": "Broadcom",
    "AMD": "AMD",
}

CRYPTO = {
    "BTC-USD": "Bitcoin",
    "ETH-USD": "Ethereum",
    "SOL-USD": "Solana",
}

COMMODITIES = {
    "GC=F": "Gold",
    "CL=F": "Crude Oil",
    "DX-Y.NYB": "US Dollar Index",
    "^TNX": "10Y Treasury Yield",
}


def format_change(change: float, change_pct: float, is_yield: bool = False) -> str:
    arrow = "▲" if change >= 0 else "▼"
    sign = "+" if change >= 0 else ""
    if is_yield:
        return f"{arrow} {sign}{change:.3f}% ({sign}{change_pct:.2f}%)"
    return f"{arrow} {sign}{change:.2f} ({sign}{change_pct:.2f}%)"


def fetch_quote(ticker: str) -> dict | None:
    try:
        t = yf.Ticker(ticker)
        hist = t.history(period="5d")
        if hist.empty or len(hist) < 2:
            return None
        latest = hist.iloc[-1]
        prev = hist.iloc[-2]
        price = float(latest["Close"])
        prev_close = float(prev["Close"])
        change = price - prev_close
        change_pct = (change / prev_close) * 100
        return {"price": price, "change": change, "change_pct": change_pct}
    except Exception:
        return None


def build_report(date: datetime.date) -> str:
    lines = []
    sep = "=" * 62

    lines.append(sep)
    lines.append(f"  DAILY MARKET WATCH  —  {date.strftime('%A, %B %d, %Y')}")
    lines.append(sep)

    sections = [
        ("MAJOR INDICES", INDICES, False),
        ("TECH STOCKS", TECH_STOCKS, False),
        ("CRYPTO", CRYPTO, False),
        ("COMMODITIES & RATES", COMMODITIES, False),
    ]

    for title, tickers, _ in sections:
        lines.append("")
        lines.append(f"  {title}")
        lines.append("  " + "-" * 58)
        for ticker, name in tickers.items():
            q = fetch_quote(ticker)
            if q is None:
                lines.append(f"  {name:<22}  N/A")
                continue
            is_yield = ticker in ("^TNX",)
            if is_yield:
                price_str = f"{q['price']:.3f}%"
            elif ticker in CRYPTO:
                price_str = f"${q['price']:>12,.2f}"
            elif q["price"] >= 1000:
                price_str = f"${q['price']:>10,.2f}"
            else:
                price_str = f"${q['price']:>10,.4f}" if q["price"] < 1 else f"${q['price']:>10,.2f}"
            chg = format_change(q["change"], q["change_pct"], is_yield)
            color = "\033[92m" if q["change"] >= 0 else "\033[91m"
            reset = "\033[0m"
            lines.append(f"  {name:<22}  {price_str}  {color}{chg}{reset}")

    lines.append("")
    lines.append(sep)
    lines.append(f"  Generated at {datetime.datetime.now().strftime('%H:%M:%S')} UTC")
    lines.append(sep)

    return "\n".join(lines)


def save_report(report: str, date: datetime.date, reports_dir: Path) -> Path:
    reports_dir.mkdir(parents=True, exist_ok=True)
    # Strip ANSI codes for saved file
    import re
    clean = re.sub(r"\033\[[0-9;]*m", "", report)
    filename = reports_dir / f"market-{date.isoformat()}.txt"
    filename.write_text(clean, encoding="utf-8")
    return filename


def main():
    today = datetime.date.today()
    script_dir = Path(__file__).parent
    reports_dir = script_dir / "reports"

    print(f"\nFetching market data for {today.isoformat()} ...\n")
    report = build_report(today)
    print(report)

    saved = save_report(report, today, reports_dir)
    print(f"\n  Report saved → {saved}")


if __name__ == "__main__":
    main()
