"""Shared settings and page parts: referral banners, UPI tip box, search-console tags.

Values come from config.json in the repo root; an environment variable / repo variable
with the same name overrides it. Anything left empty stays hidden on the site.
"""
import hashlib, html, json, os, re, urllib.parse

SITE_URL = os.environ.get("SITE_URL", "https://YOUR-USERNAME.github.io/mutual-fund-nav").rstrip("/")
SITE_NAME = "MF NAV Today"
_CFG_PATH = os.environ.get("CONFIG_PATH") or os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "config.json")
CFG = json.load(open(_CFG_PATH, encoding="utf-8")) if os.path.exists(_CFG_PATH) else {}


def setting(name):
    return (os.environ.get(name) or str(CFG.get(name, ""))).strip()


REFERRAL_TEXT = setting("REFERRAL_TEXT") or "Start a SIP or open a free demat account"
UPI_ID = setting("UPI_ID")
UPI_NAME = setting("UPI_NAME") or SITE_NAME
INDEXNOW_KEY = setting("INDEXNOW_KEY")
AFFILIATE_HTML = setting("AFFILIATE_HTML")


def verify_meta():
    tags = []
    for name, key in (("google-site-verification", "GOOGLE_SITE_VERIFICATION"), ("msvalidate.01", "BING_SITE_VERIFICATION")):
        val = setting(key)
        m = re.search(r'content="([^"]+)"', val)  # accept the whole <meta> tag or just the code
        val = m.group(1) if m else val
        if re.fullmatch(r"[A-Za-z0-9_\-]{10,100}", val or ""):
            tags.append(f'<meta name="{name}" content="{val}">')
    return "".join(tags)


def referral_offers():
    offers = []
    if setting("REFERRAL_URL"):
        offers.append({"url": setting("REFERRAL_URL"), "text": REFERRAL_TEXT})
    for o in CFG.get("REFERRALS", []):
        o = {"url": o, "text": ""} if isinstance(o, str) else o
        offers.append({"url": str(o.get("url", "")).strip(), "text": str(o.get("text", "")).strip() or REFERRAL_TEXT})
    seen, good = set(), []
    for o in offers:
        if o["url"].startswith("https://") and o["url"] not in seen:
            seen.add(o["url"])
            good.append(o)
    return good


OFFERS = referral_offers()
VERIFY = verify_meta()


def banner_html(key):
    """Each page shows one offer; pages rotate through all offers evenly."""
    parts = [AFFILIATE_HTML] if AFFILIATE_HTML else []
    if OFFERS:
        o = OFFERS[int(hashlib.sha1(key.encode()).hexdigest(), 16) % len(OFFERS)]
        parts.append(f'{html.escape(o["text"])}: <a href="{html.escape(o["url"])}" rel="sponsored noopener" '
                     f'target="_blank"><b>Apply here</b></a> <small>(referral link, this site may earn a commission)</small>')
    return f'<div class="ad">{"<br>".join(parts)}</div>' if parts else ""


def upi_link():
    return "upi://pay?" + urllib.parse.urlencode(
        {"pa": UPI_ID, "pn": UPI_NAME, "cu": "INR", "tn": f"Support {SITE_NAME}"}, safe="@")


def upi_ok():
    return bool(re.fullmatch(r"[A-Za-z0-9._-]{2,256}@[A-Za-z][A-Za-z0-9]{1,64}", UPI_ID))


def tip_html():
    if not upi_ok():
        return ""
    return (f'<div class="tip"><b>Found this useful?</b> Support this free site with any amount by UPI.<br>'
            f'<a class="btn" href="{html.escape(upi_link())}">Pay by UPI app</a> or scan: '
            f'<img src="{SITE_URL}/upi.svg" alt="UPI QR" width="140" height="140" loading="lazy">'
            f'<br><small>UPI ID: {html.escape(UPI_ID)}</small></div>')


def write_upi_qr(out):
    if upi_ok():
        import segno  # pure-Python QR generator
        segno.make(upi_link(), error="m").save(os.path.join(out, "upi.svg"), scale=4, border=2)


CSS = """body{font-family:system-ui,sans-serif;max-width:960px;margin:auto;padding:1rem;line-height:1.5;color:#222}
table{border-collapse:collapse;width:100%;font-size:.95rem}td,th{border:1px solid #ddd;padding:.35rem .5rem;text-align:left}
td.n,th.n{text-align:right}.up{color:#087f23}.down{color:#c62828}.ad{background:#f5f5f5;padding:.6rem;margin:1rem 0}
.tip{border:1px solid #ddd;padding:.8rem;margin:1.5rem 0}.tip img{vertical-align:middle}
.btn{display:inline-block;background:#0a7;color:#fff;padding:.4rem .8rem;border-radius:4px;text-decoration:none}
.big{font-size:2rem;font-weight:700}small,.muted{color:#666}footer{margin-top:2rem;font-size:.85rem;color:#666}
nav a{margin-right:1rem}input{padding:.4rem;width:min(100%,28rem)}#r a{display:block;padding:.2rem 0}"""


def page(title, body, desc, key, updated):
    return f"""<!doctype html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">{VERIFY}
<title>{html.escape(title)}</title><meta name="description" content="{html.escape(desc)}">
<style>{CSS}</style></head><body>
<nav><a href="{SITE_URL}/"><b>{SITE_NAME}</b></a><a href="{SITE_URL}/#categories">Categories</a><a href="{SITE_URL}/#amcs">Fund houses</a></nav>
{banner_html(key)}{body}{tip_html()}
<footer><p>NAV data from <a href="https://www.amfiindia.com/">AMFI</a>, updated {updated}. Returns are calculated from
published NAVs and may differ slightly from fund factsheets. Past performance does not guarantee future returns.
This site is for information only and is not investment advice. Mutual fund investments are subject to market risks;
read all scheme-related documents carefully.</p></footer></body></html>"""
