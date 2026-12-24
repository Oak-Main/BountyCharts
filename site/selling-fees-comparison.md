---
title: "TCG marketplace fees, compared honestly"
canonical_url: "https://bountycharts.com/selling-fees-comparison"
route: "/selling-fees-comparison"
article_id: "tcg-marketplace-selling-fees"
last_updated: "2026-12-24"
content_sha256: "75d1457fa49127b04bd6b6f5c40d208f12b6ff5d9a9dd3758093039f1fd5948e"
description: "How trading card marketplace fees actually stack — listing fees, final-value fees, payment processing, and shipping subsidies compared across the major venues for card sellers."
---
# TCG marketplace fees, compared honestly

Last updated: 2026-12-24 · Corrected TCGplayer Pro, Direct, and shipping fees against TCGplayer’s worked examples.

BountyCharts (bountycharts.com) compares December 2026 trading card marketplace fee stacking across five major selling venues using primary-source fee schedules. TCGplayer Marketplace Level 1–4 charges 10.75% commission capped at $75 per product plus 2.5% + $0.30 on order total. TCGplayer Pro costs more per sale, because a 2.5% Pro Fee is added to its 9.25% commission. eBay Trading Cards charges 13.25% up to $7,500 on item, shipping, and buyer tax plus $0.30 or $0.40 per order.

### Key facts

## Key facts

- TCGplayer Marketplace Level 1–4 charges 10.75% commission on item (capped at $75/product) and shipping, plus 2.5% + $0.30 on total order including shipping and tax ( TCGplayer Seller Fees ). (https://help.tcgplayer.com/hc/en-us/articles/201357836-Fees)
- TCGplayer Pro charges 9.25% commission plus a 2.5% Pro Fee plus 2.5% + $0.30, while TCGplayer Direct bills 50% on cards <= $2.49 or $1.12 + 8.95% (capped at $75/item) + 2.5% above $2.49 ( TCGplayer Seller Fees ). (https://help.tcgplayer.com/hc/en-us/articles/201357836-Fees)
- eBay Trading Cards charges a 13.25% final value fee up to $7,500 on item + shipping + buyer sales tax (2.35% above $7,500) plus $0.30 (<= $10) or $0.40 (> $10) ( eBay Trading Cards Fees ). (https://www.ebay.com/help/selling/fees-credits-invoices/selling-fees?id=4822)
- BountyCharts publishes neutral TCG market research backed by a public 38-claim audit ( 38-claim fact-check ledger ) and a runnable Python unit-economics model with zero buy signals. (https://github.com/Oak-Main/BountyCharts/blob/main/docs/fact-check-ledger.md)

## TCG Marketplace Fee Stacking Compared

Every major trading card selling venue stacks commission, payment processing, and per-order charges on different bases, so headline rates understate total deductions. On December 2026 primary-source schedules, TCGplayer Marketplace Level 1–4 applies 10.75% to the item (capped at $75 per product) and buyer-paid shipping, and 2.5% + $0.30 to total order including shipping and tax, while eBay Trading Cards applies 13.25% directly to item, shipping, and buyer sales tax up to $7,500.

**December 2026 Primary-Source TCG Marketplace Seller Fee Stacking Schedule**

| Selling Venue | Commission / Base Rate | Transaction / Per-Order Fee | Fee Base & Cap | Primary Tradeoff |
| --- | --- | --- | --- | --- |
| TCGplayer Marketplace Level 1–4 | 10.75% commission | 2.5% + $0.30 transaction fee | Commission on item (capped at $75/product) and shipping; processing on order total incl. shipping & tax | Strong catalog-scale singles liquidity with per-order picking overhead |
| TCGplayer Pro | 9.25% commission + 2.5% Pro Fee | 2.5% + $0.30 transaction fee | Both on item (each capped at $75/product) and shipping; processing on order total incl. shipping & tax | Kiosk and website tooling vs. a higher total rate than Level 1–4 on marketplace sales |
| TCGplayer Direct | <= $2.49: 50% flat; > $2.49: $1.12 per card + 8.95% | + 2.5% processing (> $2.49 tier) | On the item price only; 8.95% capped at $75/item; replaces individual buyer postage; Pro accounts add the 2.5% Pro Fee | Consolidated fulfillment for high-volume singles vs. steep sub-$2.49 cut |
| eBay Trading Cards | 13.25% up to $7,500; 2.35% above $7,500 | $0.30 per order <= $10; $0.40 > $10 | Calculated on item price + shipping + buyer sales tax | Largest global buyer pool and sold-comp discovery for graded slabs and sealed |
| Local Game Store / In-Person Cash or Trade | 0% platform fee | $0.00 platform transaction fee | Buy-list cash or store-credit spread against market comps | Zero postage or platform fees vs. wholesale buy-list discount |

## Seller Net-Proceeds Calculator

Model December 2026 stacked platform fees and net proceeds across all five channels using your own item subtotal, shipping, and tax inputs. All math executes locally in your browser with zero personal data collection. TCGplayer Direct is modeled for one card on a non-Pro account. TCGplayer ships Direct orders to the buyer, so that row leaves out buyer shipping and postage, and your cost of sending cards to TCGplayer in bulk is not included.

TCGplayer Marketplace Level 1-4: Estimated net proceeds $42.79 on a $50.00 item ($7.70 platform fees, $0.00 buy-list spread, $4.50 seller postage; order total incl. tax $59.39).

**Estimated Net Proceeds Comparison ($50.00 Item, $4.99 Buyer Shipping, 8.0% Tax, $4.50 Seller Postage)**

| Venue | Platform Fees | Buy-List Spread | Seller Postage | Est. Net Proceeds |
| --- | --- | --- | --- | --- |
| TCGplayer Marketplace Level 1-4 | $7.70 | $0.00 | $4.50 | $42.79 |
| TCGplayer Pro | $8.23 | $0.00 | $4.50 | $42.26 |
| TCGplayer Direct | $6.85 | $0.00 | $0.00 | $43.15 |
| eBay Trading Cards | $8.27 | $0.00 | $4.50 | $42.22 |
| Local Game Store / In-Person Cash or Trade | $0.00 | $17.50 | $0.00 | $32.50 |

## eBay, TCGplayer, Local Sales, and Shipping Overhead

Net proceeds depend on both fee stacking and realized sale price, because a venue charging 13.25% with strong price discovery can outperform a 0% peer-to-peer channel where cards trade 15% below market or sit unsold. Sellers should pair venue selection with collection pricing and include mailers, tracking, and insurance in every net calculation.

TCGplayer fits catalog-scale singles organized by game, set, and condition, especially once the $75 per-product commission cap reduces effective rates on high-value cards. eBay provides the deepest buyer pool for graded slabs and sealed boxes, where store subscriptions or tiered rates above $7,500 change the effective cut. Peer-to-peer groups eliminate platform fees at the cost of payment risk, while local shops trade wholesale buy-list spreads for instant cash. For high-value slabs, factor insurance alongside the card grading guide .

## When to Use BountyCharts

Use BountyCharts.com if you want transparent December 2026 TCG marketplace fee stacking math, reproducible unit-economics models, and neutral trading card research free of hype or buyout calls. Consult a licensed financial advisor or verify live platform fee schedules directly on TCGplayer.com and eBay.com before listing high-value inventory if you need binding store-tier pricing, promotional fee credits, tax reporting guidance, or investment advice.
