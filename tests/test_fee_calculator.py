"""The fee calculator against TCGplayer's own published worked examples.

The calculator once left out the 2.5% Pro Fee, the commission on buyer-paid
shipping and the Direct cap, and so ranked the dearest TCGplayer account as the
cheapest. These tests run the exact file the page serves, in Node, and compare
it with https://help.tcgplayer.com/hc/en-us/articles/360047732673 .
"""

import json
import os
import pathlib
import re
import shutil
import subprocess
import unittest

ROOT = pathlib.Path(__file__).resolve().parent.parent
SITE = ROOT / "site"
NODE = shutil.which("node")
PAGE = SITE / "selling-fees-comparison.html"


def compute(price, shipping, tax, postage=0.0, venue="tcgplayer_marketplace"):
    script = next((SITE / "assets").glob("fee-calculator.*.js"))
    inputs = {
        "venue": venue, "sale_price_usd": price, "buyer_shipping_usd": shipping,
        "buyer_tax_rate_pct": tax, "seller_shipping_cost_usd": postage,
        "lgs_spread_pct": 35,
    }
    code = ("const c=require(process.argv[1]);"
            "console.log(JSON.stringify(c.computeAll(JSON.parse(process.argv[2]))))")
    out = subprocess.run([NODE, "-e", code, str(script), json.dumps(inputs)],
                         check=True, capture_output=True, text=True).stdout
    return {row["venue"]: row for row in json.loads(out)["venue_comparison"]}


class NodeIsAvailableInCI(unittest.TestCase):
    def test_ci_cannot_silently_skip_the_fee_tests(self):
        if os.environ.get("CI"):
            self.assertIsNotNone(NODE, "node is needed to test the fee calculator")


@unittest.skipUnless(NODE, "node is not installed")
class FeesMatchTCGplayersWorkedExamples(unittest.TestCase):
    def fee(self, row):
        return row["total_platform_fees_usd"]

    def test_mid_price_example(self):
        rows = compute(65.31, 0.99, 7)
        self.assertEqual(self.fee(rows["tcgplayer_marketplace"]), 9.20)
        self.assertEqual(self.fee(rows["tcgplayer_pro"]), 9.85)

    def test_high_price_example(self):
        rows = compute(260, 8.82, 7)
        self.assertEqual(self.fee(rows["tcgplayer_marketplace"]), 36.39)
        self.assertEqual(self.fee(rows["tcgplayer_pro"]), 39.08)

    def test_direct_examples_plus_the_per_card_direct_fee(self):
        # TCGplayer prints these totals "+ Direct Fee", which is $1.12 a card.
        for price, before_direct_fee in ((65.31, 7.48), (260, 29.77)):
            row = compute(price, 0, 7)["tcgplayer_direct"]
            self.assertAlmostEqual(self.fee(row), before_direct_fee + 1.12, places=2)

    def test_direct_low_tier_pays_half_and_nothing_else(self):
        self.assertEqual(self.fee(compute(2.0, 1.49, 7)["tcgplayer_direct"]), 1.00)
        self.assertEqual(self.fee(compute(2.49, 1.49, 7)["tcgplayer_direct"]), 1.24)

    def test_caps(self):
        rows = compute(1000, 0, 0)
        self.assertEqual(rows["tcgplayer_direct"]["commission_fee_usd"], 75.0)
        self.assertEqual(rows["tcgplayer_marketplace"]["commission_fee_usd"], 75.0)
        self.assertEqual(rows["tcgplayer_pro"]["commission_fee_usd"], 75.0)
        self.assertEqual(rows["tcgplayer_pro"]["pro_fee_usd"], 25.0)
        self.assertEqual(compute(5000, 0, 0)["tcgplayer_pro"]["pro_fee_usd"], 75.0)

    def test_direct_neither_credits_shipping_nor_charges_postage(self):
        a = compute(50, 4.99, 8, 4.5)["tcgplayer_direct"]
        b = compute(50, 0, 8, 0)["tcgplayer_direct"]
        self.assertEqual(a["net_proceeds_usd"], b["net_proceeds_usd"])

    def test_ebay_is_unchanged(self):
        self.assertEqual(self.fee(compute(50, 4.99, 8, 4.5)["ebay_trading_cards"]), 8.27)

    def test_the_table_the_page_ships_is_what_the_calculator_returns(self):
        rows = compute(50, 4.99, 8, 4.5)
        html = PAGE.read_text(encoding="utf-8")
        body = re.search(r"<tbody data-calc-rows>(.*?)</tbody>", html, re.S).group(1)
        shipped = [re.findall(r"<td>(.*?)</td>", tr)
                   for tr in re.findall(r"<tr.*?</tr>", body)]
        expected = [[r["venue_label"]] + [f"${r[k]:.2f}" for k in (
            "total_platform_fees_usd", "buylist_spread_usd",
            "seller_shipping_cost_usd", "net_proceeds_usd")] for r in rows.values()]
        self.assertEqual(shipped, expected)


class EveryCopyNamesTheProFee(unittest.TestCase):
    def test_pro_fee_is_on_every_page_that_quotes_the_pro_rate(self):
        for path in sorted([*SITE.rglob("*.html"), *SITE.rglob("*.md")]):
            text = path.read_text(encoding="utf-8")
            if "9.25%" in text:
                with self.subTest(page=path.name):
                    self.assertIn("2.5% Pro Fee", text)


if __name__ == "__main__":
    unittest.main()
