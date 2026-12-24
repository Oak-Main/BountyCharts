/* Deterministic December 2026 TCG marketplace net-proceeds calculator with WebMCP support.
   Zero PII, zero network calls, same-origin CSP-compliant external script. */
(function () {
  "use strict";

  function round2(n) {
    return Math.round((Number(n) + Number.EPSILON) * 100) / 100;
  }

  // TCGplayer rounds each fee line half to even ("Bankers Rounding"), so a
  // fee that lands exactly on half a cent goes to the even cent.
  function roundFee(n) {
    var cents = Number((Number(n) * 100).toFixed(6));
    var floor = Math.floor(cents);
    if (cents - floor === 0.5) {
      return (floor % 2 === 0 ? floor : floor + 1) / 100;
    }
    return Math.round(cents) / 100;
  }

  // A TCGplayer percentage fee: capped at $75 on the item, uncapped on the
  // shipping the buyer pays. The two are separate lines on TCGplayer's own
  // worked examples, so they are rounded separately here too.
  function subtotalFee(rate, itemPrice, shipping) {
    return round2(
      roundFee(Math.min(itemPrice * rate, 75.0)) + roundFee(shipping * rate)
    );
  }

  function clampNum(value, min, max, fallback) {
    var parsed = Number(value);
    if (!Number.isFinite(parsed)) {
      return fallback;
    }
    return Math.min(Math.max(parsed, min), max);
  }

  function formatUsd(n) {
    return "$" + Number(n).toFixed(2);
  }

  function calculateVenue(venueId, inputs) {
    var salePrice = inputs.sale_price_usd;
    var buyerShipping = inputs.buyer_shipping_usd;
    var taxRatePct = inputs.buyer_tax_rate_pct;
    var sellerShippingCost = inputs.seller_shipping_cost_usd;
    var lgsSpreadPct = inputs.lgs_spread_pct;

    var buyerTax = round2((salePrice + buyerShipping) * (taxRatePct / 100));
    var orderTotal = round2(salePrice + buyerShipping + buyerTax);
    var grossSellerReceipt = round2(salePrice + buyerShipping);

    var label = "";
    var commissionFee = 0;
    var proFee = 0;
    var directFee = 0;
    var transactionFee = 0;
    var totalPlatformFees = 0;
    var spreadCost = 0;
    var shippingDeducted = sellerShippingCost;
    var feeRule = "";

    if (venueId === "tcgplayer_marketplace") {
      label = "TCGplayer Marketplace Level 1-4";
      commissionFee = subtotalFee(0.1075, salePrice, buyerShipping);
      transactionFee = roundFee(orderTotal * 0.025 + 0.30);
      totalPlatformFees = round2(commissionFee + transactionFee);
      feeRule = "10.75% commission on item (capped at $75/product) and buyer-paid shipping + 2.5% + $0.30 transaction fee on order total incl. shipping & tax";
    } else if (venueId === "tcgplayer_pro") {
      label = "TCGplayer Pro";
      commissionFee = subtotalFee(0.0925, salePrice, buyerShipping);
      proFee = subtotalFee(0.025, salePrice, buyerShipping);
      transactionFee = roundFee(orderTotal * 0.025 + 0.30);
      totalPlatformFees = round2(commissionFee + proFee + transactionFee);
      feeRule = "9.25% commission + 2.5% Pro Fee on item (each capped at $75/product) and buyer-paid shipping + 2.5% + $0.30 transaction fee on order total incl. shipping & tax";
    } else if (venueId === "tcgplayer_direct") {
      label = "TCGplayer Direct";
      // TCGplayer ships Direct orders to the buyer and its Direct Fee stands in
      // for the seller's postage, so neither buyer-paid shipping nor per-order
      // postage reaches the seller. Bulk shipping to TCGplayer is not modeled.
      grossSellerReceipt = round2(salePrice);
      shippingDeducted = 0;
      if (salePrice <= 2.49) {
        directFee = roundFee(salePrice * 0.50);
        totalPlatformFees = directFee;
        feeRule = "<= $2.49 at 50% flat Direct Fee, no other fees";
      } else {
        directFee = 1.12;
        commissionFee = subtotalFee(0.0895, salePrice, 0);
        transactionFee = roundFee(salePrice * 0.025);
        totalPlatformFees = round2(directFee + commissionFee + transactionFee);
        feeRule = "> $2.49 at $1.12 per card + 8.95% (capped at $75/item) + 2.5% of the item price, non-Pro account";
      }
    } else if (venueId === "ebay_trading_cards") {
      label = "eBay Trading Cards";
      var fvfLow = Math.min(orderTotal, 7500.0) * 0.1325;
      var fvfHigh = Math.max(orderTotal - 7500.0, 0) * 0.0235;
      commissionFee = round2(fvfLow + fvfHigh);
      transactionFee = orderTotal <= 10.0 ? 0.30 : 0.40;
      totalPlatformFees = round2(commissionFee + transactionFee);
      feeRule = "13.25% final value fee up to $7,500 on item + shipping + buyer sales tax (2.35% above $7,500) + $0.30 (<= $10) or $0.40 (> $10) per order";
    } else {
      venueId = "lgs_in_person";
      label = "Local Game Store / In-Person Cash or Trade";
      commissionFee = 0;
      transactionFee = 0;
      totalPlatformFees = 0;
      spreadCost = round2(salePrice * (lgsSpreadPct / 100));
      shippingDeducted = 0;
      feeRule = "0% platform fee vs. illustrative buy-list spread below market comp";
    }

    var netProceeds = venueId === "lgs_in_person"
      ? round2(salePrice - spreadCost)
      : round2(grossSellerReceipt - totalPlatformFees - shippingDeducted);
    var effectiveFeePct = salePrice > 0
      ? round2(((totalPlatformFees + spreadCost) / salePrice) * 100)
      : 0;

    return {
      venue: venueId,
      venue_label: label,
      fee_schedule_as_of: "2026-12-24",
      sale_price_usd: round2(salePrice),
      buyer_shipping_usd: round2(buyerShipping),
      buyer_tax_usd: buyerTax,
      order_total_usd: orderTotal,
      commission_fee_usd: commissionFee,
      pro_fee_usd: proFee,
      direct_fee_usd: directFee,
      transaction_or_per_order_fee_usd: transactionFee,
      total_platform_fees_usd: totalPlatformFees,
      buylist_spread_usd: spreadCost,
      seller_shipping_cost_usd: round2(shippingDeducted),
      net_proceeds_usd: netProceeds,
      effective_deduction_pct_of_item: effectiveFeePct,
      fee_rule: feeRule
    };
  }

  function computeAll(inputs) {
    var venues = [
      "tcgplayer_marketplace",
      "tcgplayer_pro",
      "tcgplayer_direct",
      "ebay_trading_cards",
      "lgs_in_person"
    ];
    var selectedVenue = venues.indexOf(inputs.venue) >= 0 ? inputs.venue : "tcgplayer_marketplace";
    var comparison = venues.map(function (v) {
      return calculateVenue(v, inputs);
    });
    var selected = comparison.find(function (row) {
      return row.venue === selectedVenue;
    });
    return {
      tool: "calculate_tcg_marketplace_net_proceeds",
      publisher: "BountyCharts (Oak and Main Developers LLC)",
      schedule_verified_on: "2026-12-24",
      editorial_notice: "Neutral unit-economics calculation only; no buy signals or financial advice.",
      inputs: {
        venue: selectedVenue,
        sale_price_usd: round2(inputs.sale_price_usd),
        buyer_shipping_usd: round2(inputs.buyer_shipping_usd),
        buyer_tax_rate_pct: round2(inputs.buyer_tax_rate_pct),
        seller_shipping_cost_usd: round2(inputs.seller_shipping_cost_usd),
        lgs_spread_pct: round2(inputs.lgs_spread_pct)
      },
      selected_venue: selected,
      venue_comparison: comparison
    };
  }

  function readInputs(form) {
    var fd = new FormData(form);
    return {
      venue: String(fd.get("venue") || "tcgplayer_marketplace"),
      sale_price_usd: clampNum(fd.get("sale_price_usd"), 0.01, 50000, 50.0),
      buyer_shipping_usd: clampNum(fd.get("buyer_shipping_usd"), 0, 500, 4.99),
      buyer_tax_rate_pct: clampNum(fd.get("buyer_tax_rate_pct"), 0, 15, 8.0),
      seller_shipping_cost_usd: clampNum(fd.get("seller_shipping_cost_usd"), 0, 500, 4.5),
      lgs_spread_pct: clampNum(fd.get("lgs_spread_pct"), 0, 80, 35)
    };
  }

  function renderOutput(container, payload) {
    if (!container) {
      return;
    }
    var sel = payload.selected_venue;
    var summary = container.querySelector("[data-calc-summary]");
    var caption = container.querySelector("[data-calc-caption]");
    var tbody = container.querySelector("[data-calc-rows]");
    if (caption) {
      var used = payload.inputs;
      caption.textContent =
        "Estimated Net Proceeds Comparison (" +
        formatUsd(used.sale_price_usd) +
        " Item, " +
        formatUsd(used.buyer_shipping_usd) +
        " Buyer Shipping, " +
        used.buyer_tax_rate_pct.toFixed(1) +
        "% Tax, " +
        formatUsd(used.seller_shipping_cost_usd) +
        " Seller Postage)";
    }
    if (summary) {
      summary.textContent =
        sel.venue_label +
        ": Estimated net proceeds " +
        formatUsd(sel.net_proceeds_usd) +
        " on a " +
        formatUsd(sel.sale_price_usd) +
        " item (" +
        formatUsd(sel.total_platform_fees_usd) +
        " platform fees, " +
        formatUsd(sel.buylist_spread_usd) +
        " buy-list spread, " +
        formatUsd(sel.seller_shipping_cost_usd) +
        " seller postage; order total incl. tax " +
        formatUsd(sel.order_total_usd) +
        ").";
    }
    if (tbody) {
      tbody.textContent = "";
      payload.venue_comparison.forEach(function (row) {
        var tr = document.createElement("tr");
        if (row.venue === sel.venue) {
          tr.setAttribute("data-selected", "true");
        }
        var cells = [
          row.venue_label,
          formatUsd(row.total_platform_fees_usd),
          formatUsd(row.buylist_spread_usd),
          formatUsd(row.seller_shipping_cost_usd),
          formatUsd(row.net_proceeds_usd)
        ];
        cells.forEach(function (text) {
          var td = document.createElement("td");
          td.textContent = text;
          tr.appendChild(td);
        });
        tbody.appendChild(tr);
      });
    }
  }

  function init() {
    var form = document.getElementById("tcg-fee-calculator-form");
    var output = document.getElementById("fee-calc-output");
    if (!form || !output) {
      return;
    }
    form.addEventListener("submit", function (event) {
      event.preventDefault();
      var payload = computeAll(readInputs(form));
      renderOutput(output, payload);
      if (event.agentInvoked && typeof event.respondWith === "function") {
        event.respondWith(Promise.resolve(payload));
      }
    });
  }

  // Lets the test suite run the same code the page serves, without a browser.
  if (typeof module !== "undefined" && module.exports) {
    module.exports = { computeAll: computeAll };
    return;
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", init);
  } else {
    init();
  }
})();
