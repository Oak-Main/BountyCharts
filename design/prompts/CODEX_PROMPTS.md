# BountyCharts · Codex build prompts · Hatchmark v1.1 (2026-12-06)

Three prompts, run in order, each in Codex on `Oak-Main/BountyCharts`. Each lands as its own **draft** pull request; Kevyn reviews and merges. Start C2 only after C1 merges, and C3 only after C2 merges, so each branch starts from main.

**Before C1:** the design kit PR (`osaka/design-kit-2026-12-06`, files under `design/` only) must be merged, so `design/` is on main. Merging it changes nothing on the live site: `deploy.yml` skips `design/**`, and Cloudflare Pages' own Git build (which builds every push) publishes only the `site/` folder, so at most it republishes the same site.

**What each build PR's merge does:** C1, C2 and C3 change `site/` and `templates/`, so merging each one runs `deploy.yml` and publishes to bountycharts.com on Cloudflare Pages.

---

## C1 — tokens and shared chrome

```
Repository: Oak-Main/BountyCharts. Create branch design/hatchmark-c1-chrome from main. Open a DRAFT pull request titled "Visual: Hatchmark tokens and shared chrome (C1)". Do not merge.

Read first: design/BLUEPRINT.md (§5.1 Token Card, §6 section plan), design/TOKENS.json (the Token Card in machine form; read values from it, never from memory), the comps in design/comps/ (open each .html; its change register and manifest are at the bottom), and AGENTS.md.

Goal: one visual system and one header and footer on every page, matching CHROME-01 and CHROME-02 in the comps.

Do:
1. Self-host WOFF2 subsets (Latin) of Big Shoulders Display 800, Red Hat Text 400 and 500, and Red Hat Mono 500 under site/assets/fonts/, fingerprint them with scripts/fingerprint_assets.py, preload the two text weights, use font-display: swap and metric-matched fallbacks (display: Arial Narrow; text: Arial; mono: Menlo). Add the fonts' OFL licence files beside them.
2. In site/index.html, templates/set.html, every guide page in site/, the legal pages and 404.html, replace the CSS custom properties with the Token Card: bg #0D1A15, surface #13241D, ink #EDEAE0, muted #A3B1A9, line #2A3D34, accent #B9A6FF, accent-ink #0D1A15, up #79C99E, down #F08A7E (up and down only on ▲▼ glyphs and delta figures). Radius 4px, hairline borders, no shadows. Keep theme-color #112920. Keep each page's print stylesheet working (dark ink on white).
3. Apply the CHROME-01 header (diamond mark, wordmark in Big Shoulders Display, nav: Set guides · Guides · Research, active item underlined in accent, one sticky layer) and the CHROME-02 footer (the existing "No buy signals" copy as a manifesto card, the existing disclaimer and publisher line, Privacy · Terms · Affiliate disclosure) to every page. Keep every existing link, the skip link and all current copy. Mobile: the three nav links stay visible as a row; no hamburger.
4. Add the provenance treatments as CSS classes only, not yet applied to content: .src-stamp (flat, Red Hat Mono 500, muted, 1px line border) and .model (45° hatch: muted at 22% on surface, 1px lines, 6px pitch, with a MODEL label).
5. Re-render the set page with scripts/build_sets.py from the current data file. Do not refresh prices.

Do not: change any file under scripts/ (only run them), data/, models/ or .github/; change canonical tags, meta robots, sitemap, robots.txt, redirects or JSON-LD; change any copy; add JavaScript; use gradients other than the hatch, shadows, glows, Tailwind or any framework.

Before marking the PR ready for review: python3 scripts/validate_site.py passes; python3 -m pytest passes; Argos diffs are linked; the PR body has screenshots of home, the Delta Reign set page and one guide at 1440x900 and 390x844; grep shows no "live" or "real-time" label in site/; and the PR body says that merging deploys to bountycharts.com.
```

## C2 — home

```
Repository: Oak-Main/BountyCharts. Create branch design/hatchmark-c2-home from main after C1 is merged. Open a DRAFT pull request titled "Visual: Hatchmark home (C2)". Do not merge.

Build site/index.html to design/comps/comp-bountycharts.com-home.html, sections HOME-01, HOME-03, HOME-02, HOME-04, AD-01 and HOME-05, in that order on desktop and mobile, using design/TOKENS.json only.

- HOME-01: keep the current H1 ("A field guide to card prices."), dek, both CTAs and the Delta Reign set-card illustration (re-tone it to the tokens only if that is a CSS change; do not redraw it). H1 in Big Shoulders Display 800 caps, 88px desktop, 36px mobile.
- HOME-03: a sourced excerpt of the Delta Reign table, the top 5 cards by market price, with a .src-stamp reading "Sourced · TCGCSV · <snapshot date from the data file>" and a link to the set page. site/index.html is hand-written and no build step renders it today, so a hard-coded copy would go stale after the nightly price refresh. Exception to the do-not list, for this item only: extend scripts/build_sets.py (and no other script) to write the excerpt rows and the snapshot date into site/index.html between <!-- home-excerpt:start --> and <!-- home-excerpt:end --> marker comments, add a pytest that covers it, and say in the PR description that this is the one script change. No new data fields, no client-side fetch, no change to how prices are fetched or calculated.
- HOME-02: the modeled preview module ships visible, with its .model hatch and MODEL stamp, holding only the existing "Riftbound deck research / In development" copy: no chart and no figures, unless this PR's description quotes Kevyn approving a data source for them.
- HOME-04: the existing "Behind the numbers" research block, plus the ledger summary: "38 claims audited" with one bar split 17 / 5 / 10 / 6 (Confirmed, Overstated, Materially wrong, Unsourced) from docs/fact-check-ledger.md's summary table. Unsourced is an outlined segment, not a fill.
- AD-01: a reserved ad container (970x250 desktop, 300x250 mobile) between HOME-04 and HOME-05, with data-slot="AD-01", collapsed to zero height and hidden until an ad unit is wired. No ad code.
- HOME-05: the guide library with the same 8 guides in 3 groups, one card style, no icon discs and no coloured top rules.

Keep every existing word, link and CTA. Same do-not list and checks as C1, with home screenshots at 1440x900 and 390x844 in the PR body.
```

## C3 — set template and guides

```
Repository: Oak-Main/BountyCharts. Create branch design/hatchmark-c3-set-guides from main after C2 is merged. Open a DRAFT pull request titled "Visual: Hatchmark set template and guides (C3)". Do not merge.

1. templates/set.html to design/comps/comp-bountycharts.com-data.html:
   - DATA-01: the set header with a .src-stamp built from the existing snapshot timestamp field ("Sourced · TCGCSV · <date> <time> UTC"; under 600px the short form "Sourced · TCGCSV · <date>", wrapping at its middle dots, never overflowing the column). In the same row: "Free guide · non-commercial" as plain muted text, not a pill, and a "Printable checklist" text link to the existing /sets/delta-reign-checklist route. Then the set description. Nothing anywhere reads "Live" or "Verified".
   - DATA-05: desktop, the six set facts in one 6x1 row about 96px tall, values bottom-aligned, the first label shortened to "Set code". Under 600px, a two-line key-value strip (set code and release date; cards listed and snapshot date and time), so the first card row sits above 844px at 390x844; official size and price source move to DATA-08 there.
   - DATA-08: the existing collector note and rarity-mix line, moved to after the card table, words unchanged.
   - DATA-03: the card table sorted by market price descending by default at build time; right-aligned Red Hat Mono numerals; sticky header; hairline rows; ▲▼ glyphs wherever colour signals direction. Every card name keeps its existing tcgplayer.com link and href: ink text, a 2px accent underline (4px offset) on hover and focus-visible, no icon. Under 600px wide, each row renders as a key-value card (card name and number, then Market as the largest figure, then Low, Rarity, Printing) using CSS on the same markup. Keep every column the data has today.
   - DATA-06 and DATA-07 (price verdict notes, sealed product table): content unchanged; they take the shared tokens only.
   - Do not build DATA-02 (search, filters, sort controls) or DATA-04 (inspector rail): both need behaviour and definitions that are Claude Code's build after Kevyn approves them.
   - No ad slots on Pokémon pages.
2. Every guide page in site/ to design/comps/comp-bountycharts.com-art.html:
   - ART-01: shared chrome, H1 in Big Shoulders Display caps (72px desktop, 36px mobile), dek under it, then a label row.
   - ART-02: body in Red Hat Text 18px/1.65 at a 68ch measure, H2s in display caps, in-content links underlined in accent.
   - ART-04: "In this guide" table of contents built from each page's own H2s (sticky right rail on desktop, a collapsed row on mobile, using <details> so it needs no script).
   - ART-03: the existing closing line and guide links as three related-guide cards.
   - AD-04: on Riftbound guide pages only, a reserved ad container after roughly the first 400 words of body (728x90 desktop, 300x250 mobile), data-slot="AD-04", collapsed and hidden until an ad unit is wired. None on any Pokémon page.
3. Re-render with scripts/build_sets.py from the current data file.

Do not add search, filters, sort controls, spread, 7-day change, reprint risk, card images, affiliate parameters or any new data field. Same do-not list and checks as C1, with set page and guide screenshots at 1440x900 and 390x844 in the PR body. On the set page, the 390x844 screenshot must show the first card row above the fold and no element wider than the viewport; the 1440x900 one must show at least three card rows.
```

---

## Not in these prompts (Claude Code's lane, only on Kevyn's yes)

- On-domain fact-check ledger page (`/research/fact-check-ledger/`) from `docs/fact-check-ledger.md`.
- Set table search, rarity filter and sort (DATA-02); inspector rail and any derived metric (DATA-04).
- Riftbound meta movers page, its data source and the affiliate disclosure ribbon wording.
- The OG cards (OG-01, OG-02): new share images rendered from the comp, with OG-02's figure generated from data at build time.
