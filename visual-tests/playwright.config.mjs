import { defineConfig, devices } from "@playwright/test";
import { createArgosReporterOptions } from "@argos-ci/playwright/reporter";

const PORT = 4174;

export default defineConfig({
  testDir: "./tests",
  fullyParallel: true,
  forbidOnly: !!process.env.CI,
  // Startup runs are deliberate; a failed run must be diagnosed before retrying.
  retries: 0,
  reporter: [
    process.env.CI ? ["dot"] : ["list"],
    [
      "@argos-ci/playwright/reporter",
      // Both gates must be explicit; CI alone never spends the screenshot quota.
      createArgosReporterOptions({
        uploadToArgos: process.env.CI === "true" && process.env.ARGOS_UPLOAD === "true",
      }),
    ],
  ],
  use: {
    baseURL: `http://127.0.0.1:${PORT}`,
    trace: "off",
    screenshot: "off", // No extra Argos failure screenshots outside the twelve-image budget.
    locale: "en-US",
    timezoneId: "America/Los_Angeles",
    colorScheme: "light",
    reducedMotion: "reduce",
    // Argos's recommended flags for stable text rendering.
    launchOptions: { args: ["--disable-lcd-text", "--font-render-hinting=none"] },
  },
  projects: [{ name: "chromium", use: { ...devices["Desktop Chrome"] } }],
  // Serves ../site, the folder Cloudflare Pages publishes. serve.mjs resolves
  // extensionless URLs such as /card-grading-guide to card-grading-guide.html.
  webServer: {
    command: `node serve.mjs ../site ${PORT}`,
    url: `http://127.0.0.1:${PORT}/`,
    reuseExistingServer: !process.env.CI,
    timeout: 60_000,
  },
});
