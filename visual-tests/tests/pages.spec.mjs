import { test } from "@playwright/test";
import { argosScreenshot } from "@argos-ci/playwright";

// The homepage, then the first entries of site/sitemap.xml.
const PAGES = [
  ["home", "/"],
  ["how-to-price-a-card-collection", "/how-to-price-a-card-collection"],
  ["riftbound-card-price-guide", "/riftbound-card-price-guide"],
  ["card-grading-guide", "/card-grading-guide"],
  ["selling-fees-comparison", "/selling-fees-comparison"],
  ["what-is-the-metagame", "/what-is-the-metagame"],
];

const VIEWPORTS = [
  { width: 1440, height: 900 },
  { width: 390, height: 844 },
];

// Hidden during capture so a screenshot only changes when the design changes:
// ad slots, embeds, and anything showing today's date or live numbers.
// The last line covers the set pages rendered from templates/set.html, whose
// prices and snapshot times change with every TCGCSV refresh: the Market and
// Low cells, the price verdict sentence, and the "snapshot / feed retrieved" line.
const HIDE_CSS = `
  ins.adsbygoogle, [id^="google_ads"], [id^="div-gpt-ad"], [data-ad-slot],
  iframe, time, [data-visual-test="transparent"],
  td.price, p.verdict, p.updated { visibility: hidden !important; }
`;

// A fixed "today", so anything date-dependent renders the same on every run.
const FIXED_NOW = new Date("2026-12-01T12:00:00-08:00");

for (const [name, path] of PAGES) {
  test(`${name} (${path})`, async ({ page, baseURL }) => {
    await page.clock.setFixedTime(FIXED_NOW);
    // Only the local build is loaded: analytics, ads and other third-party requests are blocked.
    await page.route("**/*", (route) =>
      route.request().url().startsWith(baseURL) ? route.continue() : route.abort(),
    );
    await page.goto(path, { waitUntil: "networkidle" });
    await argosScreenshot(page, name, { viewports: VIEWPORTS, argosCSS: HIDE_CSS });
  });
}
