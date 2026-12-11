"""Build the static mutual fund NAV site.

Usage: python scripts/build.py data/ site/ [pages-manifest.json]
data/ comes from fetch.py. Creates a page per scheme, per category and per fund house,
a search index, sitemaps, and (optionally) a manifest for IndexNow.
"""
import datetime, hashlib, html, json, os, re, sys
from collections import defaultdict

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from amfi import nav_on_or_before, parse  # noqa: E402
import site_common as sc  # noqa: E402

PERIODS = ["1D", "1M", "3M", "6M", "1Y", "3Y", "5Y"]


def slug(s):
    return re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-")[:90] or "na"


def display_name(r):
    name = r["name"]
    for extra in (r["plan"], r["option"]):
        if extra and extra.lower() not in name.lower():
            name += f" - {extra}"
    return name


def pct(v):
    if v is None:
        return '<td class="n muted">-</td>'
    return f'<td class="n {"up" if v >= 0 else "down"}">{v:+.2f}%</td>'


def returns_for(nav, date, past):
    """past maps period label -> (old_nav, old_date) or None.
    Absolute return up to 6 months, yearly compounded (CAGR) for 1 year and longer."""
    out = {}
    for label in PERIODS:
        old = past.get(label)
        out[label] = None
        if not old:
            continue
        old_nav, old_date = old
        days = (date - old_date).days
        if old_nav <= 0 or days <= 0:
            continue
        if label in ("1Y", "3Y", "5Y"):
            out[label] = ((nav / old_nav) ** (365.0 / days) - 1) * 100
        else:
            out[label] = (nav / old_nav - 1) * 100
    return out


def is_growth(r):
    t = f'{r["option"]} {r["name"]}'.lower()
    return "growth" in t and "idcw" not in t and "dividend" not in t


def main(data, out, manifest=None):
    today = parse(open(os.path.join(data, "today.txt"), encoding="utf-8").read())
    latest = max(r["date"] for r in today)
    past_files = {}
    for label in PERIODS:
        path = os.path.join(data, f"past-{label}.txt")
        if os.path.exists(path):
            past_files[label] = parse(open(path, encoding="utf-8").read())
    targets = {"1D": 1, "1M": 30, "3M": 91, "6M": 182, "1Y": 365, "3Y": 1095, "5Y": 1826}
    past_by_label = {lb: nav_on_or_before(rows, latest - datetime.timedelta(days=targets[lb]))
                     for lb, rows in past_files.items()}
    updated = latest.strftime("%d %b %Y")

    funds, seen_slugs = [], set()
    for r in today:
        r["display"] = display_name(r)
        s = f'{r["code"]}-{slug(r["display"])}'
        if s in seen_slugs:
            continue
        seen_slugs.add(s)
        r["slug"] = s
        r["ret"] = returns_for(r["nav"], r["date"], {lb: v.get(r["code"]) for lb, v in past_by_label.items()})
        funds.append(r)
    by_cat, by_amc = defaultdict(list), defaultdict(list)
    for f in funds:
        by_cat[f["category"] or "Other"].append(f)
        by_amc[f["amc"] or "Other"].append(f)
    cat_slug = {c: slug(c) for c in by_cat}
    amc_slug = {a: slug(a) for a in by_amc}

    for d in ("fund", "category", "amc"):
        os.makedirs(os.path.join(out, d), exist_ok=True)
    urls, hashes = [], {}
    week = latest.isocalendar()[1]

    def write(rel, title, body, desc, key):
        with open(os.path.join(out, rel), "w", encoding="utf-8") as fh:
            fh.write(sc.page(title, body, desc, key, updated))
        url = f"{sc.SITE_URL}/{rel}".replace("/index.html", "/")
        urls.append(url)
        # IndexNow: resend a page when its name/category changes, and at most once a week otherwise
        hashes[url] = hashlib.sha1(f"{title}|{week}".encode()).hexdigest()[:12]

    def rank_table(rows, show_amc=True):
        head = "<tr><th>Fund</th><th class=n>NAV (₹)</th><th class=n>1Y</th><th class=n>3Y CAGR</th><th class=n>5Y CAGR</th></tr>"
        body = "".join(
            f'<tr><td><a href="{sc.SITE_URL}/fund/{f["slug"]}.html">{html.escape(f["display"])}</a></td>'
            f'<td class=n>{f["nav"]:,.4f}</td>{pct(f["ret"]["1Y"])}{pct(f["ret"]["3Y"])}{pct(f["ret"]["5Y"])}</tr>'
            for f in rows)
        return f"<table>{head}{body}</table>"

    def sort_key(f):
        return -(f["ret"]["1Y"] if f["ret"]["1Y"] is not None else -1e9)

    # Fund pages
    for f in funds:
        peers = sorted([p for p in by_cat[f["category"] or "Other"] if p is not f and is_growth(p)
                        and p["plan"] == f["plan"]], key=sort_key)[:8]
        rets = "".join(f"<th class=n>{lb}</th>" for lb in PERIODS)
        retv = "".join(pct(f["ret"][lb]) for lb in PERIODS)
        prev = f["ret"]["1D"]
        chg = "" if prev is None else f' <span class="pill {"up" if prev >= 0 else "down"}">{"▲" if prev >= 0 else "▼"} {abs(prev):.2f}% today</span>'
        body = (f'<h1>{html.escape(f["display"])} NAV today</h1>'
                f'<div class="hero"><span class="muted">Latest NAV</span><br><span class="big">₹{f["nav"]:,.4f}</span>{chg}<br><span class="muted">NAV date {f["date"].strftime("%d %b %Y")}</span></div>'
                f'<h2>Returns</h2><table><tr>{rets}</tr><tr>{retv}</tr></table>'
                f'<p class="muted">Up to 6 months: absolute return. 1, 3 and 5 years: yearly compounded return (CAGR).</p>'
                f'<h2>Scheme details</h2><table>'
                f'<tr><td>Fund house</td><td><a href="{sc.SITE_URL}/amc/{amc_slug[f["amc"] or "Other"]}.html">{html.escape(f["amc"])}</a></td></tr>'
                f'<tr><td>Category</td><td><a href="{sc.SITE_URL}/category/{cat_slug[f["category"] or "Other"]}.html">{html.escape(f["category"])}</a></td></tr>'
                f'<tr><td>Plan / option</td><td>{html.escape(f["plan"] or "-")} / {html.escape(f["option"] or "-")}</td></tr>'
                f'<tr><td>AMFI scheme code</td><td>{html.escape(f["code"])}</td></tr>'
                f'<tr><td>ISIN</td><td>{html.escape(f["isin"] or "-")}</td></tr></table>'
                + (f'<h2>Other {html.escape(f["category"])} funds by 1-year return</h2>{rank_table(peers)}' if peers else ""))
        write(f'fund/{f["slug"]}.html', f'{f["display"]} NAV today ₹{f["nav"]:,.2f} | Returns',
              body, f'Latest NAV of {f["display"]}: ₹{f["nav"]:,.4f} on {updated}. 1M, 6M, 1Y, 3Y, 5Y returns.', f["slug"])

    # Category pages: growth options only, so payouts don't distort returns
    for c, rows in by_cat.items():
        g = sorted([f for f in rows if is_growth(f)], key=sort_key)
        direct = [f for f in g if "direct" in f["plan"].lower() or "direct" in f["name"].lower()]
        regular = [f for f in g if f not in direct]
        body = (f"<h1>{html.escape(c)} funds: NAV and returns</h1><p>{len(g)} growth-option schemes, "
                f"ranked by 1-year return as of {updated}. Past returns are not a guide to future returns.</p>"
                + (f"<h2>Direct plans</h2>{rank_table(direct)}" if direct else "")
                + (f"<h2>Regular plans</h2>{rank_table(regular)}" if regular else ""))
        write(f"category/{cat_slug[c]}.html", f"{c} funds: latest NAV and returns ({updated})", body,
              f"All {c} mutual funds in India with latest NAV and 1, 3, 5 year returns.", c)

    # Fund house pages
    for a, rows in by_amc.items():
        groups = defaultdict(list)
        for f in rows:
            groups[f["category"] or "Other"].append(f)
        body = f"<h1>{html.escape(a)}: all scheme NAVs</h1><p>{len(rows)} schemes, NAV as of {updated}.</p>" + "".join(
            f"<h2>{html.escape(c)}</h2>{rank_table(sorted(fs, key=sort_key))}" for c, fs in sorted(groups.items()))
        write(f"amc/{amc_slug[a]}.html", f"{a} NAV today: all schemes ({updated})", body,
              f"Latest NAV and returns of every {a} scheme.", a)

    # Search index and home page
    with open(os.path.join(out, "search.json"), "w", encoding="utf-8") as fh:
        json.dump([[f["display"], f["slug"]] for f in funds], fh, ensure_ascii=False, separators=(",", ":"))
    search = f"""<p><input id="q" placeholder="Type a fund name, e.g. parag parikh flexi direct" autocomplete="off"></p>
<div id="r"></div><script>let D=null;const q=document.getElementById('q'),r=document.getElementById('r');
async function load(){{if(!D){{D=await (await fetch('{sc.SITE_URL}/search.json')).json()}}}}
q.addEventListener('focus',load);q.addEventListener('input',async()=>{{await load();const w=q.value.toLowerCase().split(/\\s+/).filter(Boolean);
if(!w.length){{r.innerHTML='';return}}const m=D.filter(d=>{{const n=d[0].toLowerCase();return w.every(x=>n.includes(x))}}).slice(0,25);
r.innerHTML=m.map(d=>'<a href="{sc.SITE_URL}/fund/'+d[1]+'.html">'+d[0].replace(/</g,'&lt;')+'</a>').join('')||'No match'}});</script>"""
    # Today's biggest moves: direct-plan growth equity funds that have today's NAV
    eq = [f for f in funds if f["ret"]["1D"] is not None and f["date"] == latest and is_growth(f)
          and "equity" in (f["category"] or "").lower() and "direct" in f"{f['plan']} {f['name']}".lower()]
    eq.sort(key=lambda f: -f["ret"]["1D"])
    gainers, losers = eq[:5], eq[::-1][:5]
    short = lambda f: re.sub(r"\s*[-–]?\s*\b(direct|growth)\b(\s+(plan|option))?", "", f["display"], flags=re.I).strip(" -–")
    mv = lambda rows: "".join(f'<tr><td><a href="{sc.SITE_URL}/fund/{f["slug"]}.html">{html.escape(short(f))}</a></td>'
                              f'{pct(f["ret"]["1D"])}<td class=n>{f["nav"]:,.2f}</td></tr>' for f in rows)
    movers = (f'<h2 id="movers">Biggest moves today ({updated})</h2><p class="muted">Equity funds, direct plan, growth option. '
              f'One day\'s move says little about a fund: compare 3 and 5 year returns before you invest.</p>'
              f'<table><tr><th>Top gainers</th><th class=n>1 day</th><th class=n>NAV</th></tr>{mv(gainers)}</table>'
              f'<table><tr><th>Top fallers</th><th class=n>1 day</th><th class=n>NAV</th></tr>{mv(losers)}</table>') if len(eq) >= 10 else ""
    if eq:
        ln = lambda n, f: f"{n}. {short(f)}: {f['ret']['1D']:+.2f}%"
        text = "\n".join([f"📈 Mutual fund NAV · {updated}", "", "🟢 Top equity gainers today"]
                         + [ln(n, f) for n, f in enumerate(gainers, 1)] + ["", "🔴 Top fallers"]
                         + [ln(n, f) for n, f in enumerate(losers, 1)]
                         + ["", "Direct plan, growth option. Not investment advice.", "Check any fund's NAV and returns:", sc.SITE_URL + "/"])
        post = {"id": f"nav-{latest.isoformat()}", "date": latest.isoformat(), "photo": None, "text": text[:1024],
                "button": {"text": "🔎 Find your fund", "url": sc.SITE_URL + "/"}, "polls": []}
        with open(os.path.join(out, "post.json"), "w", encoding="utf-8") as fh:
            json.dump({"site": sc.SITE_URL, "posts": [post] if len(eq) >= 10 else []}, fh, ensure_ascii=False, indent=1)
    cats = "".join(f'<li><a href="{sc.SITE_URL}/category/{cat_slug[c]}.html">{html.escape(c)}</a> ({len(v)})</li>'
                   for c, v in sorted(by_cat.items()))
    amcs = "".join(f'<li><a href="{sc.SITE_URL}/amc/{amc_slug[a]}.html">{html.escape(a)}</a> ({len(v)})</li>'
                   for a, v in sorted(by_amc.items()))
    write("index.html", f"Mutual fund NAV today ({updated}): all {len(funds):,} schemes",
          f"<h1>Mutual fund NAV today</h1><p>Latest NAV and returns for all {len(funds):,} Indian mutual fund schemes, "
          f"updated every evening from AMFI.</p>"
          f'<div class="stats"><span><b>{len(funds):,}</b>schemes</span><span><b>{len(by_cat)}</b>categories</span>'
          f'<span><b>{len(by_amc)}</b>fund houses</span><span><b>{updated}</b>NAV date</span></div>{search}{movers}'
          f'<h2 id="categories">By category</h2><ul class="grid">{cats}</ul><h2 id="amcs">By fund house</h2><ul class="grid">{amcs}</ul>',
          "Today's NAV and 1, 3, 5 year returns of every Indian mutual fund, updated daily from AMFI.", "home")

    with open(os.path.join(out, "404.html"), "w", encoding="utf-8") as fh:
        fh.write(sc.page("Page not found", f'<h1>Page not found</h1><p><a href="{sc.SITE_URL}/">Search all funds</a></p>',
                         "Not found", "404", updated))
    maps = []
    for i in range(0, len(urls), 50000):
        name = f"sitemap-{i // 50000}.xml"
        with open(os.path.join(out, name), "w") as fh:
            fh.write('<?xml version="1.0" encoding="UTF-8"?><urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">'
                     + "".join(f"<url><loc>{html.escape(u)}</loc><lastmod>{latest}</lastmod></url>" for u in urls[i:i + 50000])
                     + "</urlset>")
        maps.append(name)
    with open(os.path.join(out, "sitemap.xml"), "w") as fh:
        fh.write('<?xml version="1.0" encoding="UTF-8"?><sitemapindex xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">'
                 + "".join(f"<sitemap><loc>{sc.SITE_URL}/{m}</loc></sitemap>" for m in maps) + "</sitemapindex>")
    with open(os.path.join(out, "robots.txt"), "w") as fh:
        fh.write(f"User-agent: *\nAllow: /\nSitemap: {sc.SITE_URL}/sitemap.xml\n")
    if re.fullmatch(r"[A-Za-z0-9-]{8,128}", sc.INDEXNOW_KEY):
        with open(os.path.join(out, f"{sc.INDEXNOW_KEY}.txt"), "w") as fh:
            fh.write(sc.INDEXNOW_KEY)
    sc.write_upi_qr(out)
    if manifest:
        with open(manifest, "w") as fh:
            json.dump(hashes, fh, separators=(",", ":"))
    # Health check in the log: how many funds got each return, and a few well-known funds
    for lb in PERIODS:
        vals = sorted(f["ret"][lb] for f in funds if f["ret"][lb] is not None)
        if vals:
            print(f"{lb}: {len(vals)} funds, median {vals[len(vals) // 2]:+.2f}%")
    for f in funds:
        if f["code"] in ("122639", "120503", "118989"):
            print("Sample:", f["display"], f["nav"], {k: None if v is None else round(v, 2) for k, v in f["ret"].items()})
    print(f"Built {len(urls)} pages: {len(funds)} funds, {len(by_cat)} categories, {len(by_amc)} fund houses")


if __name__ == "__main__":
    main(*sys.argv[1:4])
