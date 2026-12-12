# Osaka comps · bountycharts.com · 2026-12-06

Comps for the "Hatchmark" direction (D02 Instrument Panel) from the plan review `Osaka/audits/bountycharts.com/2026-12-06-review.md` (Quick Pass v1.0, PR #13). Kevyn approved building them on 2026-12-06 ("Build Hatchmark too"). Pack 1.2, Comp Shell v1.1, manifest schema `osaka-comp/1.1`.

Design artifacts only, never production code. Each HTML file is one archetype on the Comp Shell with both viewports (OG: one 1200×630 artboard per variant), the delta toggle, numbered callouts, the change register and the manifest. Open a file in a browser; the register renders under the frame. Indicative copy shows its tag in Delta view; Kevyn writes final copy.

Copied from Oak-Main/Osaka- PR #15 after approval. Build prompts: `design/prompts/CODEX_PROMPTS.md`.

## Comp index

| Comp ID | Archetype | Viewports | Sections | Status |
|---|---|---|---|---|
| comp-bountycharts.com-home | HOME | desktop 1440, mobile 390 | CHROME-01, HOME-01, HOME-03, HOME-02, HOME-04, AD-01, HOME-05, CHROME-02 | approved 2026-12-06 |
| comp-bountycharts.com-data | DATA (set guide, `/sets/delta-reign/`) | desktop 1440, mobile 390 | CHROME-01, DATA-01, DATA-05, DATA-02, DATA-03, DATA-04, DATA-08, DATA-06 (keep), DATA-07 (keep), CHROME-02 | v1.1, 2026-12-12: approved 2026-12-06, amended per the Dec 11 kit review |
| comp-bountycharts.com-art | ART (field guide, `/riftbound-card-price-guide`) | desktop 1440, mobile 390 | CHROME-01, ART-01, ART-02, ART-02b (keep), ART-04, ART-03, CHROME-02 | approved 2026-12-06 |
| comp-bountycharts.com-og | OG | 1200×630 | OG-01 site default, OG-02 set guide | approved 2026-12-06 |

The home page is also the site's hub (guide library, research), so no separate HUB comp. The on-domain ledger (RES-01) and Riftbound meta movers (RIFT-01) are not drawn: both wait on Kevyn's call (review §10) and are Claude Code's build.

## Indicative data

Set-guide and home tables use the real Delta Reign rows from `Oak-Main/BountyCharts` `data/sets/delta-reign.json` (snapshot 2026-11-14 20:06 UTC), sorted by market: Mega Rayquaza ex 138/103 at $301.97 first. None of Gemini's placeholder cards (Umbreon ex #161, Pikachu ex #148, Lugia VSTAR #112) appear. The home model charts (HOME-02) are indicative shapes on the hatch, labelled MODEL PREVIEW.

## Changes from the review

1. **HOME-03 sits left of HOME-02.** Sourced data takes the wider column and comes first on mobile; the modeled module is second everywhere.
2. **HOME-02 carries the "In development" paragraph.** The live home's Riftbound deck research block merges into the modeled module, so its words survive without a separate section.
3. **AD-01 added on home and AD-04 on Riftbound guides.** Both below the fold. No ad slot on the Pokémon set page: the repo treats Pokémon as non-commercial. Whether home carries ads: K.
4. **ART-04 "In this guide" added.** A sticky table of contents from the guide's own four H2s (desktop rail, mobile toggle row).
5. **DATA-07 sealed product** registered as KEEP; the live set page has the table and the review did not list it.

## v1.1 of the DATA comp (2026-12-12)

The Dec 11 kit review on PR #30 rendered the DATA comp at 1440 and 390 and asked for four changes. All four are in v1.1:

1. **Mobile fold.** DATA-05 is a two-line key-value strip on mobile, and the collector note and rarity mix move to a new DATA-08 after the table, so the first card row sits above 844px. Official size and price source move into DATA-08 on mobile.
2. **Stamp at 390.** The mobile stamp is the short form `Sourced · TCGCSV · 14 NOV 2026` and wraps at its middle dots, in DATA-01 and the DATA-04 sheet; the time stays in the DATA-05 strip.
3. **Printable checklist.** A "Printable checklist" text link sits in DATA-01's stamp row, desktop and mobile, for `/sets/delta-reign-checklist` (PR #31). Link words are Kevyn's (K).
4. **Card links.** Every card name stays its tcgplayer.com link: ink text, a 2px accent underline on hover and focus, no icon. Row two of the desktop table shows the hover state.

Also from the review's build notes: "TCGplayer set code" is shortened to "Set code", the desktop facts row is about 96px with bottom-aligned values, and the desktop H1 measure is wider, so three or more card rows sit above the 900px fold. Fold positions are estimated from the type scale; this session still has no headless browser.

## Quality gate

```
Typefaces: PASS — Big Shoulders Display 800, Red Hat Text 400/500, Red Hat Mono 500 from Google Fonts; fallbacks only as named in the Token Card
Colors: PASS — bg, surface, ink, muted, line, accent, accent-ink and the two glyph semantics; tints are color-mix of those. Placeholder greys are the shell's
Spacing: PARTIAL — sections on 48/80/120 and 32/48/72; a few inner gaps (12, 20px) should snap to the 8px unit in the build
Fold: PASS — 900px desktop and 844px mobile on HOME, DATA and ART; not applicable to OG
Callouts: PASS — numbered in reading order and mapped to manifest.callouts in every file (checked by script)
Register: PASS — every .sec in either frame is in manifest.sections with the same status (checked by script)
KEEP sections: PASS — greyboxed (DATA-06, DATA-07, ART-02b)
Tells: PASS — no T-01, T-05, T-06, T-07, T-09, T-11, T-12, T-15; no "live" wording; T-02 has its seed reason
Viewports: PASS — mobile composed separately: sourced cards before the model, table as key-value cards, nav as a visible row
Rendered check: NOT DONE — this session has no headless browser; structure and colors were checked by script, pixels were not. The dashboard renders PNGs at 1440 and 390
```

## Open calls for Kevyn

1. Approved by Kevyn on 2026-12-06 ("Approved, ads as set"). The kit (Blueprint v1.1, these comps, Codex build prompts) is open as a draft PR on Oak-Main/BountyCharts.
2. HOME-01 headline: the comps keep "A field guide to card prices."; Gemini's deck-cost question waits for the deck tool.
3. Ads decided 2026-12-06: AD-01 on home and AD-04 on Riftbound guides as drawn; none on Pokémon pages.
4. DATA-02 controls and DATA-04 derived metrics ship only when Claude Code builds working behaviour and you approve a definition.
