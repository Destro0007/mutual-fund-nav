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


CSS = """:root{--bg:#05060f;--card:rgba(20,24,48,.72);--line:rgba(120,140,255,.18);--tx:#e6e9ff;--mu:#8b93c7;--c1:#22d3ee;--c2:#a78bfa;--c3:#f472b6;--up:#34f5a1;--dn:#ff5c7a}
*{box-sizing:border-box}html{background:var(--bg)}
body{margin:0;font-family:system-ui,-apple-system,"Segoe UI",Roboto,sans-serif;color:var(--tx);line-height:1.55;min-height:100vh;
background:radial-gradient(900px 500px at 10% -10%,rgba(34,211,238,.18),transparent 60%),radial-gradient(800px 500px at 100% 0,rgba(167,139,250,.2),transparent 60%),
linear-gradient(rgba(120,140,255,.05) 1px,transparent 1px) 0 0/100% 32px,linear-gradient(90deg,rgba(120,140,255,.05) 1px,transparent 1px) 0 0/32px 100%,var(--bg)}
a{color:var(--c1);text-decoration:none}a:hover{color:#fff;text-shadow:0 0 8px var(--c1)}
header{position:sticky;top:0;z-index:5;backdrop-filter:blur(12px);-webkit-backdrop-filter:blur(12px);background:rgba(5,6,15,.7);border-bottom:1px solid var(--line)}
nav{max-width:1000px;margin:auto;display:flex;gap:1.1rem;align-items:center;padding:.7rem 1rem;flex-wrap:wrap}
nav a{color:var(--mu);font-size:.9rem}.logo{font-weight:800;font-size:1.05rem;letter-spacing:.02em;margin-right:auto;color:var(--tx)}
.logo i{display:inline-block;width:.7em;height:.7em;margin-right:.45em;border-radius:3px;background:linear-gradient(135deg,var(--c1),var(--c2));box-shadow:0 0 12px var(--c1);transform:rotate(45deg)}
main{max-width:1000px;margin:auto;padding:1rem}
h1{font-size:clamp(1.5rem,4.5vw,2.4rem);line-height:1.2;margin:1.2rem 0 .6rem;background:linear-gradient(90deg,#fff,var(--c1) 55%,var(--c2));-webkit-background-clip:text;background-clip:text;color:transparent}
h2{font-size:1.15rem;margin:2rem 0 .7rem;padding-left:.7rem;border-left:3px solid var(--c2);text-transform:uppercase;letter-spacing:.08em;color:#cfd5ff}
.tw{overflow-x:auto;border:1px solid var(--line);border-radius:14px;background:var(--card);box-shadow:0 0 0 1px rgba(255,255,255,.02),0 10px 30px rgba(0,0,0,.35)}
table{border-collapse:collapse;width:100%;font-size:.92rem}td,th{padding:.55rem .75rem;text-align:left;border-bottom:1px solid var(--line)}
th{color:var(--mu);font-weight:600;font-size:.78rem;text-transform:uppercase;letter-spacing:.06em;background:rgba(120,140,255,.06)}
tr:last-child td{border-bottom:0}tbody tr:hover,tr:hover td{background:rgba(34,211,238,.05)}
td.n,th.n{text-align:right;font-variant-numeric:tabular-nums;font-family:ui-monospace,"SF Mono",Menlo,Consolas,monospace}
.up{color:var(--up)}.down{color:var(--dn)}small,.muted{color:var(--mu)}
.hero{position:relative;margin:1rem 0 1.4rem;padding:1.3rem 1.4rem;border-radius:18px;background:var(--card);border:1px solid var(--line);overflow:hidden}
.hero:before{content:"";position:absolute;inset:-40% -10% auto auto;width:260px;height:260px;background:radial-gradient(circle,rgba(34,211,238,.35),transparent 65%);filter:blur(10px)}
.big{font-size:clamp(2.2rem,8vw,3.4rem);font-weight:800;font-family:ui-monospace,"SF Mono",Menlo,Consolas,monospace;letter-spacing:-.02em;text-shadow:0 0 24px rgba(34,211,238,.45)}
.pill{display:inline-block;margin-left:.6rem;padding:.15rem .6rem;border-radius:99px;font-weight:700;font-size:.9rem;background:rgba(255,255,255,.06);border:1px solid currentColor;vertical-align:middle}
.stats{display:flex;gap:.6rem;flex-wrap:wrap;margin:1rem 0}.stats span{padding:.45rem .8rem;border-radius:10px;background:var(--card);border:1px solid var(--line);font-size:.85rem;color:var(--mu)}.stats b{color:var(--tx);font-size:1rem;margin-right:.3rem}
.ad,.tip{position:relative;margin:1.2rem 0;padding:1rem 1.1rem;border-radius:16px;background:var(--card);border:1px solid transparent;
background:linear-gradient(var(--bg),var(--bg)) padding-box,linear-gradient(120deg,var(--c1),var(--c2),var(--c3),var(--c1)) border-box;background-size:auto,300% 300%;animation:flow 8s linear infinite}
.ad a b{display:inline-block;margin:.3rem .3rem 0 0;padding:.35rem .9rem;border-radius:99px;background:linear-gradient(90deg,var(--c1),var(--c2));color:#05060f;box-shadow:0 0 18px rgba(34,211,238,.4)}
.tip img{vertical-align:middle;background:#fff;border-radius:10px;padding:6px;margin:.5rem}
.btn{display:inline-block;background:linear-gradient(90deg,var(--up),var(--c1));color:#05060f;font-weight:700;padding:.5rem 1rem;border-radius:99px;box-shadow:0 0 18px rgba(52,245,161,.35)}
.btn:hover{color:#05060f}
input{width:min(100%,34rem);padding:.85rem 1.1rem;font-size:1rem;color:var(--tx);background:rgba(10,12,30,.9);border:1px solid var(--line);border-radius:14px;outline:0;box-shadow:inset 0 0 0 1px rgba(255,255,255,.02)}
input:focus{border-color:var(--c1);box-shadow:0 0 0 3px rgba(34,211,238,.2),0 0 24px rgba(34,211,238,.25)}
#r{max-width:34rem;margin-top:.4rem;border-radius:14px;overflow:hidden}#r a{display:block;padding:.55rem 1rem;background:var(--card);border-bottom:1px solid var(--line);color:var(--tx)}#r a:hover{background:rgba(34,211,238,.12)}
ul.grid{list-style:none;padding:0;display:grid;grid-template-columns:repeat(auto-fill,minmax(230px,1fr));gap:.6rem}
ul.grid li{padding:.65rem .85rem;border-radius:12px;background:var(--card);border:1px solid var(--line);color:var(--mu);font-size:.85rem;transition:transform .15s,border-color .15s}
ul.grid li:hover{transform:translateY(-2px);border-color:var(--c1)}ul.grid a{color:var(--tx);font-size:.92rem;margin-right:.3rem}
footer{max-width:1000px;margin:3rem auto 0;padding:1.2rem 1rem 2rem;font-size:.8rem;color:var(--mu);border-top:1px solid var(--line)}
@keyframes flow{to{background-position:0 0,300% 0}}@media (prefers-reduced-motion:reduce){*{animation:none!important;transition:none!important}}"""


# Sister sites (all free, same owner): shown in the footer so visitors find the others.
NETWORK = [
    ("🏦", "IFSC code finder", "https://destro0007.github.io/ifsc-code-finder/"),
    ("📸", "Exam photo &amp; signature resizer", "https://exam-photo-resizer.pages.dev/"),
    ("🧾", "UPI QR poster maker", "https://upi-qr-maker.pages.dev/"),
    ("📰", "Daily current affairs PDF", "https://daily-current-affairs-pdf.pages.dev/"),
    ("🌫️", "India AQI today", "https://india-aqi-today.pages.dev/"),
]
NETWORK_HTML = " · ".join(f'<a href="{u}" rel="noopener">{e} {n}</a>' for e, n, u in NETWORK)


def _wrap_tables(body):
    """Let wide tables scroll sideways on phones."""
    return body.replace("<table>", '<div class="tw"><table>').replace("</table>", "</table></div>")


def page(title, body, desc, key, updated):
    return f"""<!doctype html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">{VERIFY}
<title>{html.escape(title)}</title><meta name="description" content="{html.escape(desc)}">
<meta name="theme-color" content="#05060f"><style>{CSS}</style></head><body>
<header><nav><a class="logo" href="{SITE_URL}/"><i></i>{SITE_NAME}</a><a href="{SITE_URL}/#categories">Categories</a><a href="{SITE_URL}/#amcs">Fund houses</a></nav></header>
<main>{banner_html(key)}{_wrap_tables(body)}{tip_html()}</main>
<footer><p>NAV data from <a href="https://www.amfiindia.com/">AMFI</a>, updated {updated}. Returns are calculated from
published NAVs and may differ slightly from fund factsheets. Past performance does not guarantee future returns.
This site is for information only and is not investment advice. Mutual fund investments are subject to market risks;
read all scheme-related documents carefully.</p><p><b>📘 Exam &amp; job kits:</b> <a href=https://topmate.io/gulzar_ahmed14 rel=noopener>2027 exam planner, fresher resume kit, 90 AI prompts (from ₹49)</a><br><b>More free tools:</b> {NETWORK_HTML}</p></footer></body></html>"""
