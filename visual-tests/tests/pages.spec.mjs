import { expect, test } from "@playwright/test";
import { argosScreenshot } from "@argos-ci/playwright";

// The homepage, then the first entries of site/sitemap.xml.
const PAGES = [
  ["home", "/", "A field guide to card prices."],
  ["how-to-price-a-card-collection", "/how-to-price-a-card-collection", "How to price a card collection"],
  ["riftbound-card-price-guide", "/riftbound-card-price-guide", "Riftbound card prices: what actually moves them"],
  ["card-grading-guide", "/card-grading-guide", "When is card grading worth it?"],
  ["selling-fees-comparison", "/selling-fees-comparison", "TCG marketplace fees, compared honestly"],
  ["what-is-the-metagame", "/what-is-the-metagame", "What is the metagame?"],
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

async function settle() {
  await document.fonts.ready;
  await new Promise((done) => requestAnimationFrame(() => requestAnimationFrame(done)));
}

for (const [name, path, expectedHeading] of PAGES) {
  test(`${name} (${path})`, async ({ page, baseURL }) => {
    await page.clock.setFixedTime(FIXED_NOW);
    // Only the local build is loaded: analytics, ads and other third-party requests are blocked.
    await page.route("**/*", (route) =>
      route.request().url().startsWith(baseURL) ? route.continue() : route.abort(),
    );
    const response = await page.goto(path, { waitUntil: "networkidle" });
    expect(response?.status(), `${path} status`).toBe(200);
    await expect(page).toHaveURL(new URL(path, baseURL).toString());
    // TEMPORARY ARGOS CONTROL: remove before merging; only home captures change.
    if (name === "home") {
      await page.addStyleTag({
        content: "body { outline: 8px solid #ff00ff !important; outline-offset: -8px !important; }",
      });
    }
    await argosScreenshot(page, name, {
      viewports: VIEWPORTS,
      argosCSS: HIDE_CSS,
      beforeScreenshot: async () => {
        await page.evaluate(settle);
        const heading = page.getByRole("heading", { level: 1 });
        await expect(heading).toHaveText(expectedHeading);
        await expect(heading).toBeVisible();

        // This hook runs after Argos sets each viewport, before either capture.
        const viewport = page.viewportSize();
        expect(viewport, `${path} viewport`).not.toBeNull();
        const scrollWidth = await page.evaluate(() =>
          Math.max(document.documentElement.scrollWidth, document.body?.scrollWidth ?? 0),
        );
        expect(scrollWidth, `${path} overflows at ${viewport.width}px`).toBeLessThanOrEqual(
          viewport.width + 1,
        );
      },
    });
  });
}
