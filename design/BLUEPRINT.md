---
artifact: blueprint
domain: bountycharts.com
mode: quick
plan_review: true
version: 1.1
osaka_version: "1.2"
pack: ""
date: 2026-12-06
seed: "Hatchmark"
direction: D02
axes: {density: dense, temperature: cool, imagery: data-led, chrome: minimal}
verdict: restyle
score_current: 5.0
score_target: 8.1
score_gemini_concepts: 5.5
evidence: {desktop: [home, set, art, 404-meta-movers], mobile: [home, set, art, 404-ledger], css: true, inferred: [legal, about]}
comps: [comp-bountycharts.com-home, comp-bountycharts.com-data, comp-bountycharts.com-art, comp-bountycharts.com-og]   # all approved 2026-12-06
---

# BountyCharts Blueprint v1.1 · Hatchmark

Source: Osaka plan review of Gemini's "Obsidian Market Terminal" (Oak-Main/Osaka- `Osaka/audits/bountycharts.com/2026-12-06-review.md`, v1.0). This kit copy is v1.1.

**v1.1 (2026-12-06):** Kevyn approved the Hatchmark direction ("Build Hatchmark too") and the comps ("Approved, ads as set"). Ads: AD-01 on home and AD-04 on Riftbound guides; none on Pokémon pages. Comps in `design/comps/`. Build prompts in `design/prompts/CODEX_PROMPTS.md`. Nothing else changed from v1.0.

**Amended 2026-12-12 (DATA comp v1.1):** per the Dec 11 kit review on PR #30: mobile facts strip and a new DATA-08 for the collector note so data reaches the first screen; short stamp at 390; a 'Printable checklist' link in DATA-01 (route from PR #31); card names keep their tcgplayer.com links with a specified hover and focus treatment.

## §0 Header

- **Domain:** bountycharts.com · **Date:** 2026-12-06 (PT) · **Mode:** quick, as a plan review of Gemini's "Obsidian Market Terminal" plus its five concept images.
- **Seen:** Cloudflare Browser Rendering captures at 1440×900 and 390×844 of `/` [D-home-1..3] [M-home-1], `/sets/delta-reign/` [D-set-1..4] [M-set-1..3], `/riftbound-card-price-guide` [D-art-1] [M-art-1], `/riftbound/meta-movers/` and `/research/fact-check-ledger/` (both the site 404) [D-404-1] [M-404-1]. Gemini concepts: home desktop [G-home], set desktop [G-set], meta-movers desktop [G-rift], ledger desktop [G-led], mobile triptych [G-mob].
- **Read:** repo `Oak-Main/BountyCharts` at `b5d0976` (read only): `site/index.html`, `templates/set.html`, guide pages, `docs/fact-check-ledger.md`, `docs/build-handoff-2026-11.md`, workflows. [CSS] tags come from the inline styles there.
- **Inferred:** legal and about pages (not captured). Every Gemini price, card name, archetype and claim row is a placeholder by Gemini's own note; graded as layout only.
- **Rulebook:** UNIQUENESS v2.0, ANTI-TELLS v2.0, ACCEPTANCE (pack copy). `Oak-Main/utility-engine` not read here, so the 2026-12-05 pack mirror is the reference.
- **Lane:** visual only. Affiliate wording, licensing, search, filters, new pages, new metrics and data binding are marked **CC** (Claude Code's lane) or **K** (Kevyn's call).

## §1 Verdict and scorecard

**Restyle.** The home page has a real identity (archive card art, diamond mark, collector's-desk hub), but every inner page is a different, unstyled site, and the chrome stops at the home page. Gemini's terminal concept fixes the structure (provenance labels, dense tables, mobile card rows) but ships it in the portfolio's most crowded skin and trips two Block tells, so it scores only half a point above today.

| # | Dimension | Current | Gemini concepts | Target | Evidence |
|---|---|---|---|---|---|
| 1 | First-screen impact | 5 | 7 | 8 | [D-home-1] strong; [D-set-1] [D-art-1] no chrome, no brand; [G-home] |
| 2 | Typography | 4 | 5 | 8 | [CSS] Inter + Georgia home, system stack inner pages; [G-*] stock grotesque caps |
| 3 | Color and contrast | 5 | 4 | 8 | [CSS] two unrelated palettes; [G-*] Tailwind emerald/rose, gold cluster |
| 4 | Layout and spacing | 5 | 7 | 8 | [D-set-1] empty grey cell in set facts; [G-set] table plus rail |
| 5 | Imagery and art direction | 6 | 4 | 7 | [D-home-1] bespoke set card art; [G-mob] card thumbnails, stock bar-chart logo |
| 6 | Component craft | 5 | 6 | 8 | [D-home-2] three top-rule colors, tinted icon discs; [G-*] glow pills, three badge styles |
| 7 | Mobile composition | 5 | 6 | 8 | [M-set-3] price columns off-screen, no edge cue; [G-mob] card rows good, KPI label dropped |
| 8 | Distinctiveness | 4 | 3 | 9 | ledger row 7: T-02? T-03? T-04? T-12; [G-*] T-01, T-03, T-09, T-11 |
| 9 | Trust and clarity | 6 | 6 | 9 | [D-set-1] snapshot date and source; [G-set] "LIVE" on a 3-week-old snapshot (T-07) |
| 10 | Attention and retention | 5 | 7 | 8 | [D-art-1] guides have no nav or footer; [G-home] paths to set, ledger, research |
| — | **Average** | **5.0** | **5.5** | **8.1** | verdict: Restyle |

**The one change that moves the score most:** one chrome and one type system on every page, with the set table and the guides inside it. Today a visitor who clicks "Explore Delta Reign" lands on what looks like another site [D-home-1] → [D-set-1].

## §2 Ground truth: Gemini's claims against the live site and repo

| Gemini claim | Status | What is actually there |
|---|---|---|
| Hero "What will this deck cost you next week?" | **Wrong** (as a description of the site) | Live hero is "A field guide to card prices." [D-home-1]. Deck-cost tooling is "In development" [D-home-3]. A hero that promises deck cost before the tool exists is a product claim: **K** |
| ILLUSTRATIVE PREVIEW chart on home | **Not on site** | New module. Data model is **CC**; label treatment below |
| Four model-preview KPI cards | **Not on site** | New. As drawn they are a T-09 stat strip; on mobile the "model preview" line is gone entirely [G-mob] |
| LIVE DATA Delta Reign table | **Page exists; "live" is wrong** | `/sets/delta-reign/` lists 141 printings from a TCGCSV snapshot dated 2026-11-14 20:06 UTC [D-set-1]. The nightly refresh opens a draft PR and publishes only on merge, so the page is a dated snapshot, not live. "LIVE" and "Verified Dec 5, 2026" fire T-07 (Block) |
| Delta Reign rows (Umbreon ex #161, Pikachu ex #148, Lugia VSTAR #112) | **Placeholders, and misleading as placeholders** | None are in this set. The real table: 141 cards, 99 under $1, top card Mega Rayquaza ex 138/103 at $301.97 [D-set-2]. The design must work for a column of $0.10 commons, sorted by market descending by default |
| Columns Listed Low, Spread, 7D Δ, Reprint Risk | **Not on site** | Live columns: #, card, rarity, type, HP, printing, market, low [D-set-3]. Spread, 7-day change and reprint risk are new metrics (**CC**, **K**). Live "Low" is usually below market ($0.10 vs $0.01), so Gemini's "listed low above market" spread runs the other way on real data |
| 38 claims: 17 Confirmed · 5 Overstated · 10 Wrong · 6 Unsourced | **Confirmed** | `docs/fact-check-ledger.md` summary table matches exactly |
| Ledger rows #01, #08, #14, #21, #33 | **Wrong** | The ledger numbers claims by section (2.2, 7.1, 7.3…). #01 loosely echoes 7.1 (first-click, 48 hours, confirmed). "Sealed boxes double in 18 months", "reprint waves compress singles in 72 hours, measured across 14 sets" and "buyout alerts set permanent floors" are not in the ledger. They read as audited findings; they must never render publicly |
| `/research/fact-check-ledger/` on domain | **Does not exist** | 404 [M-404-1]. Home links the ledger on GitHub today [D-home-3]. New page: **CC**, **K** |
| `/riftbound/meta-movers/` | **Does not exist** | 404 [D-404-1]. Riftbound has one guide page today [D-art-1]. New page and archetype data: **CC**, **K** |
| Affiliate Disclosure ribbon on Riftbound pages | **Not on site** | `/affiliate-disclosure` exists. Set-page card links go to plain TCGplayer product URLs [CSS/HTML read], no affiliate tags seen. Ribbon wording and FTC adequacy: **K** (legal) |
| FREE GUIDE · NON-COMMERCIAL on Pokémon pages | **Consistent with repo** | README treats Pokémon as non-commercial top-of-funnel. The licensing claim itself: **K** |
| Card art thumbnails [G-set] [G-mob] | **Not on site** | Pokémon card art on a page is a licensing question: **K**. Osaka recommends none (T-15 risk, and the table does not need them) |
| Search ⌘K, rarity pills, sort, verdict filters | **Not on site** | Logic: **CC**. If they ship as visuals without working behavior, T-14 (Block) |
| Nav items Deck Cost, Methodology | **Pages do not exist** | Dead nav = T-14 until built |

**Concept defects (visual, confirmed in the images):**
1. [G-home] Left axis reads $10, $50, $50, $70, $80: a repeated tick and an uneven scale.
2. [G-home] KPI "Market spread 11.2%" and [G-set] inspector "8.3% spread" sit side by side with no scope label; if they measure different things, each needs its scope in the label.
3. [G-home] Home table "Spread" shows 0.45, 0.38, 0.12 (ratios) while every other view shows percent.
4. [G-led] Footer reads "Live sourced pricing below" with nothing below; copy carried from the home card.
5. [G-rift] "Verified Dec 5, 2026" beside "BETA TRACKER · MODEL PREVIEW": a verification stamp on modeled numbers contradicts itself.
6. [G-home] [G-rift] Dual-axis charts with gradient area fills: two y-axes invite false correlation, and gradient glow is the D02 "avoid".
7. [G-mob] Mobile KPI cards drop the "model preview" line: the provenance fails exactly where most readers are.
8. [G-*] Glowing ELEVATED pill, "NO BUY SIGNALS" pill beside the logo (T-06 decoration), generic rising-bars logo (T-11) replacing the site's own diamond mark.
9. [G-mob] Hamburger hides all five sections on mobile; primary action is fine, navigation is not (T-13 borderline).

## §3 Portfolio collisions and contrast

**Gemini tokens against UNIQUENESS §5–§6 (CIE76 ΔE):**

| Token | Nearest live site | ΔE | Rule |
|---|---|---|---|
| Bounty Gold #E5B85C | how-long-until-i.com #E8B44C · zodiux.io #E7B34A · hospitalityhatch.com #E0A458 | 6.9 · 7.4 · 10.9 | **U-03 fail** (needs 15). Also T-03 gold on near-black, the 14th site in that cluster (C-09) |
| Emerald #10B981 | pitchprophet.net #10B981 | **0.0** | **U-03 fail** and **T-01 Block** (Tailwind emerald-500) |
| Coral #F43F5E | hurritrack.com #FF4D5E | 6.4 | **T-01 Block** (Tailwind rose-500); U-03 fail if it becomes the accent |
| Canvas #090B10 | 29 near-black sites | n/a | T-02: needs a seed reason |
| Today's brass #ECCB88 | merryshuffle.com #E5C886 | 2.2 | Open collision C-10; MerryShuffle's new Gemini brass #C59B4B is ΔE 18.8 from a cream, so moving BountyCharts off gold clears both |

SetSealed (sister site, #A3241B on Iowan Old Style) is far from both Gemini's palette and the proposal below; keep it that way, since the two read the same TCGCSV files and must not look like one product.

**Fonts:** Gemini names only JetBrains Mono; the concept headings render as a heavy condensed grotesque in caps over a Roboto-like text face (T-12 if it is Roboto). No portfolio site claims JetBrains Mono today, but MerryShuffle's Gemini plan proposes it for receipts, so whichever registers first keeps it.

**Contrast (WCAG 2.x), Gemini tokens:** all pass AA.

| Foreground | on #090B10 | on #10141E |
|---|---|---|
| Gold #E5B85C | 10.6:1 | 9.9:1 |
| Emerald #10B981 | 7.8:1 | 7.3:1 |
| Coral #F43F5E | 5.4:1 | 5.0:1 (small text OK; thin 12px risky) |
| Canvas vs card | 1.07:1, so cards separate by hairline border only |

Red and green carry gain and loss in every Gemini table with no glyph: color-only meaning fails WCAG 1.4.1. Every delta needs ▲ or ▼.

## §4 Direction: keep Gemini's structure, change the skin

**Decision.** Keep the terminal structure Kevyn chose (dense tables, sticky command header, right-rail inspector, mobile card rows, provenance badges) and rebuild its skin so it passes the rulebook and becomes the site's own.

- **Seed:** "Hatchmark" · **Base direction:** D02 Instrument Panel · **Axes:** dense · cool · data-led · minimal.
- **Concept:** a price instrument that shows its work. Every figure on the site is in one of two visible states: **sourced** (solid, with its source and snapshot date) or **modeled** (sitting on a diagonal hatch, labelled MODEL). No figure appears without one of the two.
- **Signature move:** the hatch. Modeled charts, KPI tiles and meters sit on a 45° hairline hatch; sourced tables and figures sit on flat surface with a small source stamp (`SOURCED · TCGCSV · 14 NOV 2026`). Home: the hatched preview module beside the flat sourced table. Set guide: every row flat, the inspector's derived metrics hatched. Meta movers: the whole tracker hatched until feeds launch. Ledger: verdict chips flat, because the verdicts are sourced.
- **Why it wins:** BountyCharts' editorial thesis is already "a price is more useful when you can check its source" [D-home-3]. Competitors (TCGplayer, PriceCharting, Limitless) show numbers without provenance; this makes provenance the look. It also fixes Gemini's worst defect, which is placeholders and models that read as fact.
- **Mood in words:** a pricing desk at night, ledger-quiet, numerals doing the talking, one cool accent where you act.
- **What survives from today:** the diamond mark and the "Delta Reign" set-card illustration (the site's only bespoke art), the guide library structure, the "No buy signals" stance (moved to a footer manifesto card).

**T-02 reason (seed):** "Price instrument read on screens: dense numerals and charts; the dark base is the instrument convention, as D02 allows."
**Alternative (one):** same structure and hatch on a light graphite base (#EEF0EC) with ink #13201A, if Kevyn would rather drop the dark base and the T-02 reason.

## §5 Design system spec

### §5.1 Token Card (approved 2026-12-06)

```
TOKEN CARD · bountycharts.com · v1.1
Display: Big Shoulders Display — 800 (H1, H2, section labels; H1 uppercase allowed, max 2 lines)
Text: Red Hat Text — 400, 500
Mono: Red Hat Mono — 500 (prices, deltas, IDs, dates; tabular numerals)
Fallbacks: display→Arial Narrow-metric condensed; text→Arial-metric sans; mono→Menlo-metric
Scale (px): 12 · 14 · 16 · 18 · 22 · 28 · 40 · 56   base 16/1.55 · mobile H1 36
Colors: bg #0D1A15 · surface #13241D · ink #EDEAE0 · muted #A3B1A9 · line #2A3D34 · accent #B9A6FF · accent-ink #0D1A15
Semantic (data glyphs only): up #79C99E ▲ · down #F08A7E ▼ · model hatch = muted at 22% on surface, 45°, 6px pitch
Contrast: ink/bg 14.8:1 · ink/surface 13.4:1 · muted/bg 8.0:1 · accent/bg 8.5:1 · accent-ink/accent 8.5:1 · up/bg 9.1:1 · down/bg 7.4:1
Spacing unit: 8px · section scale desktop 48/80/120 · mobile 32/48/72
Grid: 12 col / 24px gutter @1440, max 1320 · 4 col / 16px gutter @390
Radius: 4px · Elevation: hairline borders only (line), no shadows, no glows
theme-color: #112920 (unchanged; the site already holds it)
```

**Checks:** accent #B9A6FF is ΔE 29.6 from its nearest live accent (shipcutoff.com) and is not a Tailwind swatch (violet-300 is #C4B5FD). Big Shoulders Display and Red Hat Text/Mono are on no live site. Semantic colors are glyph-only so the scanner's accent guess stays on the lilac. No gradients or sheen anywhere: holographic and foil effects are Keepsake's reserved motifs (U-06).

## §6 Section plan (IDs for comps and Codex)

| ID | Section | Status | Note |
|---|---|---|---|
| CHROME-01 | Sticky header: diamond mark + wordmark in Big Shoulders, nav (Set guides · Guides · Research), game switch only once a second game page exists | MODIFY | One sticky layer. Mobile: three nav items visible as a scroll row, no hamburger for three links |
| CHROME-02 | Footer: manifesto card "No buy signals" (existing copy), legal links, publisher line | MODIFY | Same on every page, including guides and legal |
| HOME-01 | Hero: headline slot (K: keep "A field guide to card prices." or Gemini's deck-cost line), one CTA to the set guide, set-card art right | MODIFY | Deck-cost line only when the tool exists |
| HOME-02 | Modeled preview module: chart plus up to two figures on hatch, MODEL stamp in the module header | ADD (K, CC) | Replaces the four KPI tiles; single-axis small multiples, not dual axis |
| HOME-03 | Sourced Delta Reign excerpt: top 5 by market, flat, SOURCED stamp with snapshot date | ADD | Binds to existing data only; written into the hand-built home page by a small build_sets.py extension so the nightly refresh keeps it current (C2) |
| HOME-04 | Ledger summary: 38 claims, four-part bar 17/5/10/6, link to ledger | MODIFY | Counts are sourced, so flat |
| HOME-05 | Guide library (8 guides, 3 groups) | KEEP layout, restyle | One card style; drop the three top-rule colors and tinted icon discs |
| DATA-01 | Set header: title, scope cue (141 cards · TCGCSV snapshot date), source stamp, 'Printable checklist' link (K words) | MODIFY | "Snapshot", never "Live". Mobile stamp in short form, wraps at its dots |
| DATA-02 | Controls: search, rarity pills, sort | ADD (CC) | Visual only after logic exists (T-14) |
| DATA-03 | Card table: #, card, rarity, printing, market, low; right-aligned mono; sticky header; default sort market desc | MODIFY | Mobile: key-value card rows, market first. Card names keep their tcgplayer.com links: ink, accent underline on hover and focus, no icon |
| DATA-04 | Inspector rail: selected card, market vs low, derived metrics on hatch | ADD (CC, K) | Desktop right rail; mobile below the table as a sheet |
| DATA-05 | Set facts | MODIFY | Desktop: one 6×1 row about 96px, label 'Set code'. Mobile: two-line key-value strip so the first card sits above 844px |
| DATA-08 | Collector notes and rarity mix | MODIFY | Moved from DATA-01 and DATA-05 to after the table, words unchanged |
| DATA-06 | Price verdict notes | KEEP | Restyle only; word count unchanged |
| ART-01 | Guide pages: chrome, H1, dek, prose measure 68ch | MODIFY | Today no header or footer [D-art-1] |
| RES-01 | On-domain ledger page | ADD (CC, K) | Real rows from `docs/fact-check-ledger.md`, never Gemini's |
| RIFT-01 | Meta movers page | ADD (CC, K) | Entire tracker on hatch until feeds launch; disclosure ribbon wording K |

## §7 Top 10 moves

1. [CHROME-01/02] Put one header, footer and type system on every page — the home, set, guide and legal pages read as four different sites today — [D-home-1] [D-set-1] [D-art-1]
2. [DATA-01] Replace every "LIVE" and "Verified <date>" with a dated snapshot stamp — T-07 Block; the published snapshot is 2026-11-14 — [D-set-1] [G-set]
3. [Token Card] Retire gold, Tailwind emerald and rose; adopt lilac accent and glyph-only semantics — U-03 and T-01 fail on three tokens — §3
4. [Type] Big Shoulders Display + Red Hat Text/Mono replace Inter, Georgia and system stacks — T-12, T-04 on the ledger row — [CSS]
5. [DATA-03] Mobile table becomes card rows with market first — prices are off-screen at 390 with no edge cue today — [M-set-3]
6. [HOME-02] Model figures live on the hatch with a MODEL stamp at every size — Gemini's mobile drops the label — [G-mob]
7. [DATA-05] Fix the set-facts grid's empty grey cell — [D-set-1]
8. [Charts] Single-axis small multiples, fixed ticks, no gradient fills — [G-home] axis repeats $50
9. [HOME-05] One card style for the guide library; remove the decorative icon discs and three colored rules — [D-home-2]
10. [Brand] Keep the diamond mark and set-card art; drop the bar-chart logo and the header "No buy signals" pill — T-11, T-06 — [G-*]

**Feel (mobile, home): not measured** — PageSpeed Insights daily quota on the shared key was exhausted on 2026-12-06 — for Claude Code.

## §8 Funnel: Gemini's versus the tighter one

**Repo and stack (read only):** `Oak-Main/BountyCharts`, hand-written static HTML in `site/`, one Python-rendered template (`templates/set.html` via `scripts/build_sets.py`), inline CSS per page, Cloudflare Pages deploy on merge to main, `scripts/validate_site.py` as the deploy gate, 100+ pytest tests, Argos visual tests on PRs, `AGENTS.md` Codex review rules (visual PRs must not touch calculation logic or data pipelines). Nightly `sets-prices.yml` opens draft price PRs. Commits in the last 7 days: Kevyn and Claude only.

**Gemini's funnel: Magic Patterns → Lovable → Codex. Verdict: drop the first two.**
- **Lovable** builds and syncs its own React + Vite + Tailwind + shadcn app. Pointed at this repo it would replace hand-written static pages with a client-rendered app, bypass `validate_site.py`, invalidate every Argos baseline, and bring T-10 builder fingerprints and T-01 default tokens with it. It is the wrong tool for an existing static repo. (Lovable's import of an existing non-Lovable repo is unverified here; even if it works, the output stack is the problem.)
- **Magic Patterns** outputs React/Tailwind prototypes. Useful for exploring, but its output is a second translation step away from this repo, and Osaka's comps already serve as the design source.
- **Codex** is the right integrator: it works in the repo, opens PRs, and the repo already carries Codex review rules.

**Against the MerryShuffle funnel (Paper → Pen.dev → Kombai → GPT/Codex):** BountyCharts doesn't need four tools. Osaka's comps are HTML on the Comp Shell, which Paper opens as is and Codex can read directly, so Kombai's design-to-code step adds a translation without adding fidelity. Pen.dev's role is unverified here and not needed.

**Recommended funnel (3 stages, 2 tools plus Osaka):**

| Stage | Who | Output | Gate |
|---|---|---|---|
| S1 Seed and comps | Osaka (this channel) | Comps on the Comp Shell: HOME, DATA (set), ART, mobile for each, OG card. Draft PR on `Oak-Main/Osaka-` | Kevyn approves the Hatchmark seed (or the light alternative) |
| S2 Taste pass (optional) | Kevyn in Paper | Adjusted comps, still inside the Token Card | Osaka `review` of the Paper export: no token drift |
| S3 Integration | Codex on `Oak-Main/BountyCharts` | Three draft PRs: C1 tokens and chrome, C2 home, C3 set template and guides | All acceptance checks below; Kevyn merges |
| S4 New features | Claude Code, only on Kevyn's yes | Ledger page, meta movers, search/filters, derived metrics, disclosure ribbon | His decisions in §10 first |

**Acceptance checks on every S3 PR (1440×900 and 390×844):**
- `python3 scripts/validate_site.py` and `python3 -m pytest` pass; Argos diffs reviewed, and only the pages the PR names changed.
- No change under `scripts/`, `data/`, `models/`, workflows, canonical tags, sitemap, robots or JSON-LD (AGENTS.md rule).
- Word counts and every existing link and CTA survive (ACCEPTANCE harness).
- No "live", "real-time" or pulse dot anywhere; every figure carries a SOURCED stamp or sits on the MODEL hatch.
- Fonts loaded are only Big Shoulders Display 800, Red Hat Text 400/500, Red Hat Mono 500; colors only from the Token Card.
- First screen at 390 shows the H1, the primary action and the start of the content; at most one sticky layer.
- Osaka `review bountycharts.com` against the comps returns no open deviations.

**Patrol interaction:** the daily patrol skips a site with Lovable, v0 or Kombai commits in the last 7 days. This funnel commits through Codex, so the skip will not trigger; bountycharts.com should be added to the patrol's skip list by hand for 7 days after the first S3 merge, or the patrol will score a half-built site.

## §9 Prompts

The build prompts live in `design/prompts/CODEX_PROMPTS.md` (C1 tokens and chrome, C2 home, C3 set template and guides), updated for this kit. The Osaka comps stage (S1) is done; the Paper pass (S2) was optional and skipped unless Kevyn runs it.

## §10 What Kevyn decides (K)

1. Done 2026-12-06: Hatchmark approved; comps approved.
2. Hero line: keep "A field guide to card prices." or switch to the deck-cost question once the tool exists.
3. Which S4 features to build: on-domain ledger, meta movers, search/filters, derived metrics.
4. Card art thumbnails on Pokémon pages: Osaka recommends none.
5. Affiliate ribbon wording and where it shows (legal). Ad slots decided 2026-12-06: AD-01 home, AD-04 Riftbound guides, none on Pokémon pages.
6. Whether to run the Paper taste pass (S2) or go straight from comps to Codex.

## QA

- Tells: PASS for the proposal (no T-01, T-05, T-06, T-07, T-09, T-11, T-12, T-15; T-02 carries a seed reason; T-03 cleared by leaving gold). Gemini concepts: FAIL (T-01, T-03, T-06, T-07, T-09, T-11).
- Sameness: PASS (accent ΔE 29.6 from nearest; display and text faces unclaimed; theme-color unchanged).
- Acceptance: PASS by design (no word count, link or CTA removed; new pages are additions behind Kevyn's call).
- Weight: PASS (2 families plus mono of the same superfamily, 4 weights, 5 core colors).
- Fold: PASS by plan; confirmed only once comps exist.

## §10 Design Seed (approved 2026-12-06; registers in UNIQUENESS §8 by a separate PR)

```yaml
seed:
  name: "Hatchmark"
  domain: bountycharts.com
  status: proposed   # approved by Kevyn 2026-12-06; becomes registered when the UNIQUENESS §8 PR merges
  direction: D02
  axes: {density: dense, temperature: cool, imagery: data-led, chrome: minimal}
  signature_move: "Modeled figures sit on a 45° hairline hatch with a MODEL stamp; sourced figures sit flat with a dated source stamp."
  type: {display: "Big Shoulders Display", text: "Red Hat Text", mono: "Red Hat Mono"}
  palette: ["#0D1A15", "#13241D", "#EDEAE0", "#A3B1A9", "#B9A6FF"]
  imagery: "data-led; one bespoke set-card illustration per set guide"
  chrome: "minimal; one sticky header, hairlines"
  motion: "instrument precision, no decorative motion"
  motifs_claimed: ["diagonal model hatch", "two-state source stamp"]
  motifs_forbidden_here: ["album textures", "scanned ephemera", "cloth", "foil", "holographic sheen"]
  holds: {faces: ["Big Shoulders Display", "Red Hat Text"], colors: ["#B9A6FF"]}
  reasons: {T-02: "Price instrument read on screens: dense numerals and charts; the dark base is the instrument convention."}
  nearest_seed: "Provenance Board (delaypilot.app, proposed): different direction (D11 vs D02), base and temperature"
  blueprint_version: "1.1"
  date: 2026-12-06
```

The seed is held in text fencing here on purpose: it joins UNIQUENESS §8 only by a separate draft PR after Kevyn approves it.
