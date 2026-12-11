# MF NAV Today

A free, fully automated website with today's NAV and 1-day to 5-year returns for every Indian
mutual fund scheme (about 14,500). GitHub Actions downloads AMFI's public NAV files every night,
rebuilds a page per scheme, per category ("best flexi cap funds") and per fund house, and publishes
to Cloudflare Pages. Nothing costs money and nothing needs doing after setup.

## Where it runs

Live at **https://mf-nav-today.pages.dev** (the exact address is printed in each deploy run's summary).
The nightly build and deploy runs in the private repo `Destro0007/exam-photo-resizer`
(workflow "Deploy MF NAV Today site"), because that repo holds the Cloudflare token. It checks out
this public repo, so any change merged here goes live on the next nightly run.

**Google**: Search Console > Add property > URL prefix > the live address > HTML tag. Put the code in
`GOOGLE_SITE_VERIFICATION` in `config.json`, wait for the next deploy, click Verify, then submit
`sitemap.xml`. Bing and Yandex are notified automatically through IndexNow.

## Money settings (`config.json`)

| Key | What it does |
| --- | --- |
| `REFERRALS` | List of `{"url": ..., "text": ...}` referral links; pages rotate through them evenly |
| `REFERRAL_TEXT` | Default banner wording when an offer has no `text` |
| `UPI_ID` / `UPI_NAME` | "Support this site" box with UPI button and QR |
| `GOOGLE_SITE_VERIFICATION` / `BING_SITE_VERIFICATION` | Search-console ownership tags |
| `INDEXNOW_KEY` | Key for IndexNow (Bing, Yandex); keep as is |

Edits to `config.json` go live with the next nightly deploy.

## How it works

| File | What it does |
| --- | --- |
| `scripts/fetch.py` | Downloads today's NAVs and the past NAVs needed for returns (about 8 small requests a day) |
| `scripts/amfi.py` | Parses AMFI's semicolon files, including category and fund-house lines |
| `scripts/build.py` | Builds fund, category and fund-house pages, search index, sitemaps |
| `scripts/site_common.py` | Page template, referral banner, UPI box, verification tags |
| `scripts/indexnow.py` | Sends new or changed pages to IndexNow, at most weekly per page |

Returns: up to 6 months are absolute; 1, 3 and 5 years are CAGR. Category rankings use growth options
only, so IDCW payouts don't distort them. Data: [AMFI](https://www.amfiindia.com/). Information only,
not investment advice.
