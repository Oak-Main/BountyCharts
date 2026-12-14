# Agent instructions

## Code Review Rules

### Secrets and deploy safety
- Flag any committed secret, token, API key or .env content as P0.
- Flag changes to deploy or routing config (wrangler files, .github/workflows, redirects, DNS or route settings) that the PR description does not explain.

### Search traffic
- Flag removed or altered canonical tags, meta robots, sitemap, robots.txt, redirects or JSON-LD structured data, unless the PR says that is its purpose.
- Flag internal links or call-to-action links that no longer resolve.

### Scope
- In PRs described as visual, UI or polish work, flag any change to calculation logic, data pipelines or formulas.
- Leave formatting and lint issues to CI.

## Master AEO Contract Addendum
- For Answer Engine Optimization (AEO), Agent Experience (AX), WebMCP, and structured-data updates, follow the Oak & Main Master AEO Contract in `.agent/rules/aeo-contract.md`.
- **Strict precedence:** Existing repository-specific rules in this `AGENTS.md` (secrets and deploy safety, search traffic protections, scope rules, strict "No buy signals" editorial neutrality, and preservation of the 38-claim fact-check ledger and runnable unit-economics model) take strict precedence over any conflicting general guidance.
