import json, os, subprocess, sys, tempfile, unittest

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..")
sys.path.insert(0, os.path.join(ROOT, "scripts"))


def build(env=None, cfg=None):
    out = tempfile.mkdtemp()
    cfg_path = os.path.join(out, "cfg.json")
    json.dump(cfg or {}, open(cfg_path, "w"))
    e = dict(os.environ, CONFIG_PATH=cfg_path, SITE_URL="https://x.github.io/mf", **(env or {}))
    subprocess.run([sys.executable, os.path.join(ROOT, "scripts", "build.py"), os.path.join(HERE, "data"),
                    os.path.join(out, "site"), os.path.join(out, "m.json")], check=True, env=e)
    return os.path.join(out, "site"), os.path.join(out, "m.json")


def read(*p):
    with open(os.path.join(*p), encoding="utf-8") as fh:
        return fh.read()


class ParseTest(unittest.TestCase):
    def test_parse_today(self):
        from amfi import parse
        rows = parse(read(HERE, "data", "today.txt"))
        self.assertEqual(len(rows), 5)  # N.A. row skipped
        r = rows[0]
        self.assertEqual((r["code"], r["plan"], r["category"], r["amc"]),
                         ("100001", "Direct Plan", "Equity Scheme - Flexi Cap Fund", "Alpha Mutual Fund"))
        self.assertEqual(r["isin"], "INF000A01AA1")


class BuildTest(unittest.TestCase):
    def setUp(self):
        self.site, self.manifest = build()

    def test_pages_exist(self):
        files = os.listdir(os.path.join(self.site, "fund"))
        self.assertEqual(len(files), 5)
        for f in ("index.html", "404.html", "sitemap.xml", "sitemap-0.xml", "robots.txt", "search.json"):
            self.assertTrue(os.path.exists(os.path.join(self.site, f)), f)
        self.assertTrue(json.load(open(self.manifest)))

    def test_returns(self):
        page = read(self.site, "fund", "100001-alpha-flexi-cap-fund-direct-plan-growth-option.html")
        self.assertIn("₹200.0000", page)
        self.assertIn("+10.00%", page)  # 1Y, 3Y, 5Y CAGR all built as 10% a year
        self.assertNotIn("100009", read(self.site, "search.json"))

    def test_new_fund_has_no_returns(self):
        page = read(self.site, "fund", "200002-beta-new-fund-direct-plan-growth-option.html")
        self.assertIn('class="n muted">-', page)

    def test_category_excludes_idcw(self):
        page = read(self.site, "category", "equity-scheme-flexi-cap-fund.html")
        self.assertIn("100001-", page)
        self.assertNotIn("100003-", page)

    def test_money_hidden_when_unset(self):
        home = read(self.site, "index.html")
        self.assertNotIn('class="ad"', home)
        self.assertNotIn('class="tip"', home)


class MoneyTest(unittest.TestCase):
    def test_banner_tip_and_verification(self):
        site, _ = build(cfg={"REFERRALS": [{"url": "https://ex.in/a", "text": "Open a demat"}],
                             "UPI_ID": "a.b@okicici", "INDEXNOW_KEY": "abcdef0123456789",
                             "GOOGLE_SITE_VERIFICATION": '<meta name="google-site-verification" content="AbCdEf123456_-x" />'})
        home = read(site, "index.html")
        self.assertIn('href="https://ex.in/a"', home)
        self.assertIn("upi://pay?pa=a.b@okicici", home)
        self.assertIn('content="AbCdEf123456_-x"', home)
        self.assertTrue(os.path.exists(os.path.join(site, "upi.svg")))
        self.assertTrue(os.path.exists(os.path.join(site, "abcdef0123456789.txt")))

    def test_bad_values_ignored(self):
        site, _ = build(cfg={"REFERRALS": ["javascript:alert(1)"], "UPI_ID": "nope"})
        home = read(site, "index.html")
        self.assertNotIn("javascript:", home)
        self.assertNotIn('class="tip"', home)


class IndexNowTest(unittest.TestCase):
    def test_only_changed(self):
        from indexnow import changed_urls
        self.assertEqual(changed_urls({"a": "1", "b": "2"}, {"a": "1"}), ["b"])


if __name__ == "__main__":
    unittest.main()
