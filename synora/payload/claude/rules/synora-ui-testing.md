---
paths:
  - "**/*.{tsx,jsx,vue,svelte,astro,html,css,scss}"
  - "**/e2e/**"
  - "**/ui/**"
---
# UI testing — Vercel agent-browser is mandatory
Repo: https://github.com/vercel-labs/agent-browser (CLI `agent-browser`). Procedure: skill `synora-ui-test`.
- All browser/UI tests use agent-browser. Not Playwright/Puppeteer/Cypress/Selenium as default or replacement; no silent fallback (hook denies installing/running them).
- Unit/integration tests keep using the project's own framework; do not confuse the two.
- If agent-browser cannot do a required check: report the limitation, create a Manual Test doc (`task.mjs manual-test`), status PENDING.
- No UI "pass" without executed commands and a screenshot. A UI change is not complete until the `ui` gate has fresh evidence: the engine records real agent-browser calls (a comment, a fake PNG, or another task's screenshot is not evidence). Unavailable agent-browser = gate UNRESOLVED + Manual Test doc; only the user can waive it.
- Existing legacy Playwright tests: inspect purpose first, migrate coverage to agent-browser where feasible, leave unrelated tests alone.
