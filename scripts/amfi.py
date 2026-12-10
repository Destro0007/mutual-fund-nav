"""Download and parse AMFI's public NAV files.

Today's NAVs:  https://portal.amfiindia.com/spages/NAVAll.txt
Past NAVs:     https://portal.amfiindia.com/DownloadNAVHistoryReport_Po.aspx?frmdt=DD-Mon-YYYY&todt=DD-Mon-YYYY
Both are semicolon-separated, with category lines ("Open Ended Schemes(Equity Scheme - Large Cap Fund)")
and fund-house lines ("Axis Mutual Fund") between the data rows.
"""
import datetime, re, time, urllib.request

TODAY_URLS = ["https://portal.amfiindia.com/spages/NAVAll.txt", "https://www.amfiindia.com/spages/NAVAll.txt"]
HISTORY_URL = "https://portal.amfiindia.com/DownloadNAVHistoryReport_Po.aspx?frmdt={0}&todt={1}"
UA = {"User-Agent": "Mozilla/5.0 (compatible; mf-nav-static-site/1.0)"}


def download(url, tries=4):
    for i in range(tries):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=180) as r:
                return r.read().decode("utf-8", "replace")
        except Exception as e:  # AMFI is sometimes slow; back off and retry
            if i == tries - 1:
                raise
            print(f"Retry {i + 1} for {url}: {e}")
            time.sleep(20 * (i + 1))


def amfi_date(d):
    return d.strftime("%d-%b-%Y")


def parse_date(s):
    return datetime.datetime.strptime(s.strip(), "%d-%b-%Y").date()


def category_of(line):
    m = re.search(r"\((.*)\)", line)
    return re.sub(r"\s+", " ", (m.group(1) if m else line)).strip()


def parse(text):
    """Return a list of dicts: code, name, plan, option, nav, date, category, amc, isin."""
    rows, cols, category, amc = [], None, "", ""
    for raw in text.splitlines():
        line = raw.strip()
        if not line:
            continue
        if line.startswith("Scheme Code"):
            cols = [c.strip().lower() for c in line.split(";")]
            continue
        if ";" not in line:
            if re.search(r"Schemes?\s*\(", line) or line.endswith("Schemes"):
                category = category_of(line)
            else:
                amc = line
            continue
        if not cols:
            continue
        f = dict(zip(cols, [x.strip() for x in line.split(";")]))
        try:
            nav = float(f.get("net asset value", "").replace(",", ""))
            date = parse_date(f.get("date", ""))
        except ValueError:
            continue  # "N.A." or bad row
        if nav <= 0:
            continue
        isin = next((v for k, v in f.items() if k.startswith("isin div payout") and v not in ("", "-")), "")
        rows.append({"code": f.get("scheme code", ""), "name": f.get("scheme name", ""),
                     "plan": f.get("plan", ""), "option": f.get("option", ""), "nav": nav, "date": date,
                     "category": category, "amc": amc, "isin": isin})
    return rows


def nav_on_or_before(rows, target):
    """For each scheme code, the latest NAV on or before the target date."""
    best = {}
    for r in rows:
        if r["date"] <= target and (r["code"] not in best or r["date"] > best[r["code"]][1]):
            best[r["code"]] = (r["nav"], r["date"])
    return best
