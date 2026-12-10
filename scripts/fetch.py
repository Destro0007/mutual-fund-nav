"""Download today's NAVs plus the past NAVs needed for returns into a data folder.

Usage: python scripts/fetch.py data/
Downloads about 7 files (a few MB each). Run once a day after AMFI publishes (~11 PM IST).
"""
import datetime, os, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from amfi import TODAY_URLS, HISTORY_URL, amfi_date, download, parse  # noqa: E402

# Return periods in days. Each needs a short window of past NAVs (holidays and weekends have none).
PERIODS = {"1D": 1, "1M": 30, "3M": 91, "6M": 182, "1Y": 365, "3Y": 1095, "5Y": 1826}
WINDOW = 7


def main(out):
    os.makedirs(out, exist_ok=True)
    text = None
    for url in TODAY_URLS:
        try:
            text = download(url)
            break
        except Exception as e:
            print(f"{url} failed: {e}")
    if not text:
        sys.exit("Could not download today's NAVs")
    rows = parse(text)
    if len(rows) < 5000:
        sys.exit(f"Only {len(rows)} NAV rows, AMFI file looks broken; keeping yesterday's site")
    with open(os.path.join(out, "today.txt"), "w", encoding="utf-8") as fh:
        fh.write(text)
    latest = max(r["date"] for r in rows)
    print(f"{len(rows)} schemes, latest NAV date {latest}")
    for label, days in PERIODS.items():
        target = latest - datetime.timedelta(days=days)
        frm = target - datetime.timedelta(days=WINDOW)
        hist = download(HISTORY_URL.format(amfi_date(frm), amfi_date(target)))
        with open(os.path.join(out, f"past-{label}.txt"), "w", encoding="utf-8") as fh:
            fh.write(hist)
        print(f"{label}: {len(parse(hist))} rows for {frm} to {target}")


if __name__ == "__main__":
    main(sys.argv[1])
