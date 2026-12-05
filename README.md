<div align="center">

<img src="assets/logo.png" alt="Synora" width="300" />

<br />

**English** · [中文](README.zh.md) · [فارسی](README.fa.md) · [العربية](README.ar.md)

[![License](https://img.shields.io/badge/License-Apache%202.0-blue.svg)](LICENSE)
[![Release](https://img.shields.io/badge/release-v4.2.1-green.svg)](https://github.com/hossein-mohseni/synora/releases/tag/v4.2.1)
[![Stack](https://img.shields.io/badge/stack-4.2-orange.svg)](INSTALL.md)

<br /><br />

<h3>
  <img src="assets/icon-48.png" alt="" width="28" height="28" style="vertical-align: middle;" />
  &nbsp;Synora
</h3>

<em>AI optimization stack for coding agents. Faster context, fewer tokens, smarter workflows.</em>

</div>

## What is Synora?

Synora is a command-line installer that sets up your AI coding agents (Cursor, Claude Code, Codex, Gemini CLI, Copilot, Antigravity, Windsurf, Cline) with a shared toolkit and a shared way of working.

- **Tools** that give an agent cheap, accurate context: a code knowledge graph, semantic search, shorter command output, and a real browser for UI checks.
- **Rules** that tell the agent how to work: understand the request first, show a plan, reuse existing code, write minimal code, keep answers short, verify before declaring done.
- **Hooks** (Claude Code) that enforce those rules instead of just asking for them.

One command installs it, `synora upgrade` keeps it current, and re-running is always safe.

## Quick start

```bash
uvx --from git+https://github.com/hossein-mohseni/synora@v4.2.1 synora bootstrap
```

Run it in your project directory (or pass `--path <project>`). It will:

1. Detect which agent CLIs are installed and let you pick the ones you use.
2. Install the tools (codebase-memory-mcp, graphify, semble, rtk, agent-browser) and index your code.
3. Register the MCP servers in your agents' MCP configs.
4. Write the rules each agent reads (see [Supported agents](#supported-agents)).
5. Record the install in `.ai-stack/manifest.json` and run `synora verify`.

Afterwards, **reload your agent's MCP panel** (Cursor: Settings → MCP, Claude Code: `/mcp`) so the new servers appear.

Requires [uv](https://docs.astral.sh/uv/) and Python 3.10+. Node.js 18+ is needed for agent-browser and the Claude Code hooks.

### Commands

| Command | What it does |
|---------|--------------|
| `synora bootstrap` | Install the tools and configure your agents |
| `synora upgrade` | Upgrade the tools to their latest versions and refresh the config |
| `synora verify` | Check tools, MCP servers, rules and manifest |
| `synora detect` | List the agent CLIs found on this machine |
| `synora mcp-health` | Start each MCP server and run the initialize handshake |
| `synora skills-check` | Check that the rules/policy files are complete |
| `synora claude-init` | (Re)write only the `.claude/` directory for Claude Code |

Useful flags for `bootstrap`:

```bash
synora bootstrap --agents cursor,claude-code   # skip the picker; ids below, or "all" = every detected agent
synora bootstrap --no-interactive              # CI / scripts
synora bootstrap --skip-tools                  # write config only, install no tools
synora bootstrap --dry-run                     # show the plan, write nothing
synora bootstrap --globals                     # also write short user-level notes (~/.claude, ~/.codex, ~/.gemini) for your agents
```

Prefer to let your agent do it? Open [INSTALL.md](INSTALL.md) in the agent and say **"Follow INSTALL.md and bootstrap this workspace."** It performs the same steps, and on later sessions reads the manifest instead of reinstalling.

## Supported agents

Pick the agents you use; Synora writes the files each one reads. Agent ids are what `--agents` accepts.

| Agent (id) | Rules / policy | MCP servers |
|------------|----------------|-------------|
| Cursor (`cursor`) | `.cursor/rules/*.mdc` | `.cursor/mcp.json` |
| Claude Code (`claude-code`) | `CLAUDE.md` + `.claude/` | `.mcp.json` |
| Codex CLI (`codex`) | `AGENTS.md` | `~/.codex/config.toml` |
| Gemini CLI (`gemini`) | `GEMINI.md` | `.gemini/settings.json` |
| GitHub Copilot (`copilot`) | `.github/copilot-instructions.md` | `.vscode/mcp.json` |
| Antigravity (`antigravity`) | `AGENTS.md` | `.ai-stack/mcp.antigravity.json` |
| Windsurf (`windsurf`) | `.windsurf/rules/*.md` | `~/.codeium/windsurf/mcp_config.json` |
| Cline / Roo (`cline`) | `.clinerules` | — |

Notes:

- Paths starting with `~` are user-level files because that agent has no project-level MCP config.
- MCP servers are merged by name into the existing file, so servers you added yourself are kept.
- Every project also gets `.ai-stack/manifest.json`, `ai-stack-orchestrator.js` and a few `.gitignore` / `.sembleignore` / `.env.example` entries.
- To add an agent later, run `bootstrap --agents` again with the new list.

## How it works

### Install

```mermaid
flowchart TB
  start["synora bootstrap"] --> detect["Detect agent CLIs"]
  detect --> pick["Pick agents (or --agents)"]
  pick --> tools["Install tools: codebase-memory-mcp, graphify, semble, rtk, agent-browser"]
  tools --> index["Index code and build graphs"]
  index --> mcp["Register MCP servers in each agent's config"]
  mcp --> rules["Write rules / policy for each agent"]
  rules --> manifest["Write manifest, then verify"]
```

Re-running is safe: managed blocks (`AI-STACK v4` markers) are replaced in place and MCP entries are merged by name, so a second run updates instead of duplicating.

### How an agent works with Synora (Prompt Master)

Every request goes through the same lifecycle:

```mermaid
flowchart LR
  received --> classified --> investigating --> refined --> previewed --> executing --> validating --> completed
  classified -. "trivial (--light)" .-> executing
  previewed -. "complex only" .-> grill["Grill Me"]
  executing -. "UI task" .-> browser["agent-browser"]
  validating --> premortem["final Pre-mortem: Critical/High block"] --> completed
```

1. **Classify** the request (type, complexity, risk, whether it touches UI).
2. **Investigate** the codebase using the tools below, and look for existing code to reuse.
3. **Refine** the request into a precise prompt and **preview** the plan.
4. **Execute.** If the request is clear the agent continues on its own; it asks when something material is ambiguous and pauses for approval before destructive actions.
5. **Validate** with the project's tests, lint, type check and build, and with agent-browser for UI work.
6. **Pre-mortem** once at the end: Critical/High risks block completion, Medium ones are recorded, Informational ones are reported.

Grill Me (one-question-at-a-time plan review) runs for complex tasks only. UI is tested with [agent-browser](https://github.com/vercel-labs/agent-browser); anything it cannot check becomes a manual-test document in `.synora/manual-tests/` with `Status: PENDING`, and pending is not "done".

On Claude Code these steps are enforced by hooks. On other agents they are rules the agent follows.

## The toolkit

| Tool | Type | Used for |
|------|------|----------|
| [codebase-memory-mcp](https://github.com/DeusData/codebase-memory-mcp) | MCP server | Persistent code knowledge graph: "what calls X", architecture, dead code |
| [graphify](https://github.com/safishamsi/graphify) | CLI + MCP | Per-directory knowledge graphs that the agent can query |
| [semble](https://github.com/MinishLab/semble) | MCP server | Semantic code search that returns the exact chunk |
| [rtk](https://github.com/rtk-ai/rtk) | CLI | Compresses noisy command output before it reaches the agent |
| [agent-browser](https://github.com/vercel-labs/agent-browser) | CLI | Real browser automation for UI testing |
| [prompt-master](https://github.com/nidhinjs/prompt-master) | Rule | Basis for the request lifecycle above |
| [ponytail](https://github.com/DietrichGebert/ponytail) | Rule | Minimal-code habits: reuse first, write the least that works |
| [caveman ultra](https://github.com/JuliusBrussee/caveman) | Rule | Short, direct answers |
| [grill-me](https://github.com/bradford-marais/grill-me) | Rule | Stress-test a plan, one question at a time |
| [pre-mortem](https://github.com/AndyShaman/premortem) | Rule | Ask "how will this fail?" before finishing |

The agent uses the context tools when a task needs them; they are not run on every request. See [Special Thanks](#special-thanks).

## Upgrading

```bash
synora upgrade
```

For each tool it finds installed, `synora upgrade` compares the installed version with the latest upstream release, upgrades the ones that are behind, and repairs the ones that no longer start (for example a corrupted `uv tool` environment). It then refreshes MCP registration and the rules for the agents you selected and records the new versions in the manifest.

| Tool | Latest version from | Upgraded with |
|------|---------------------|---------------|
| codebase-memory-mcp | GitHub releases, PyPI | `uv tool upgrade` (or reinstall); its `install.sh` for the native binary |
| graphify | PyPI (`graphifyy`) | `uv tool upgrade` |
| semble | PyPI | `uv tool upgrade` |
| rtk | GitHub releases | `cargo install` if installed with cargo, otherwise `install.sh` or npm |
| agent-browser | npm | `agent-browser upgrade`, then `agent-browser install` |

```bash
synora upgrade --check            # just report; exit code 1 if something is outdated or broken
synora upgrade --install-missing  # also install tools that are not installed yet
synora upgrade --skip-configs     # upgrade tools, leave agent files untouched
```

If the network is unreachable the latest version shows as `?` and that tool is left as it is. Synora itself is not self-updated: when a newer tag exists, `upgrade` prints the `uvx` command to run it.

## Claude Code integration

Selecting `claude-code` installs `.claude/` with hooks for 7 events, rules, six subagents and five skills.

- **Lifecycle gate:** edits and shell commands that are not provably read-only are blocked until the task reaches `executing`. The shell check parses the command (`&&`, `;`, pipes, `$(...)`, redirects, comments) and every segment must be on an allow-list; a look-alike such as `git add x # task.mjs` or `rm -rf . && agent-browser open` is not exempt. Destructive and remote commands (for example `git push`) ask for approval; legacy browser test frameworks are denied.
- **Models per role:** Opus for architect and reviewer, Sonnet for implementer, investigator and ui-tester, Haiku for mechanical edits. Independent work is run in parallel and dependent work in order.
- **Subagents follow the same rules** (a short policy digest is injected when each one starts).
- **Changes are detected, not reported:** a baseline of the working tree is taken when a task starts and compared at every decision (git status and HEAD, or a file-hash walk outside git). Edits made through Bash, Python or any other tool owe the same gates as the Edit tool; files that were already modified before the task are not attributed to it; deletions, renames and generated files count. If changes cannot be verified (too many files, git unreadable) a mutating task keeps its gates required.
- **Evidence before "done":** tests, lint, types, build and UI checks are run through `task.mjs gate` and recorded against the task and the exact file changes. Edits made after the last run make that evidence stale.
- **UI gate = real agent-browser runs:** while `gate ui` runs, every `agent-browser` call is recorded (arguments, exit code, screenshot path and hash). The gate passes only if agent-browser really ran and succeeded, `open`, `snapshot` and an assertion ran, and a valid, unmodified screenshot was taken by an agent-browser call. A comment, a hand-made PNG or another task's screenshot is not evidence. If agent-browser is unavailable the gate stays **unresolved** and a Manual Test Document is written; there is no Playwright fallback.
- **Task-scoped state:** each task has its own directory in `.claude/state/tasks/<id>/` and each session its own pointer, so a new task or a second session never overwrites unfinished evidence. List with `task.mjs list`, resume with `task.mjs adopt <id> --session <sid>`, `task.mjs archive` moves (never deletes) completed tasks. v4.2.0 shared state is copied, not deleted, on first use.
- **Model detection:** exact aliases and ids only (`opus`, `sonnet`, `haiku`, `claude-opus-…`). `opusplan` is reported as a hybrid (Opus only in plan mode, Sonnet while executing) with a pointer to the Opus `synora-architect` advisor; unknown or missing model metadata produces a visible diagnostic and routing continues. `task.mjs model` shows the history.
- **Failure policy:** the three enforcement events (`UserPromptSubmit`, `PreToolUse`, `Stop`) fail **closed** if they cannot evaluate, including when the engine fails to load, and print how to recover. Diagnostics events fail open. Only you can authorise a bypass: `! node .claude/synora/task.mjs override --reason "…"` (this task only, shown in every report) or `SYNORA_HOOK_FAILURE=allow` in your own shell. `task.mjs doctor` checks state, logs and agent-browser.
- **GitHub account check:** set `requiredGithubAccount` in `.claude/synora.config.json` and `git push` asks for confirmation if you are logged in as someone else.

Gate commands live in `.claude/synora.config.json`; Synora creates it once and never overwrites it.

### Merge protection (this repository)

`merge-guard.yml` runs on every push to a PR and again whenever a review is submitted or dismissed. It reads the approver list and the required checks from the **base** branch (`.github/synora-approvers.json`) and fails closed unless:

- every required CI check (`test (3.10)`, `test (3.12)`, `ui`, `pre-commit`) is a completed GitHub Actions check run with conclusion `success` **on the PR head commit**;
- no required manual test is pending or failed, and no pre-mortem record has an open Critical/High finding (resolved, or dispositioned by the user, which additionally needs approval);
- where a manual test or a user disposition is involved, a GitHub review by a configured approver approved **that head commit** (a typed `Status: APPROVED` is not enough; stale, dismissed and other-commit approvals are ignored);
- the PR does not delete or downgrade a blocking record that exists on the base branch.

What you must configure on GitHub yourself (nothing here changes remote settings, and the files alone do not enforce anything):

1. Create the ruleset from `.github/rulesets/main.json` (Settings → Rules → Rulesets → Import). It requires 1 approving review, code-owner review, approval of the last push, stale-review dismissal, conversation resolution, up-to-date branches, the four CI checks above plus `merge-guard`, and blocks force-push and deletion. It has no bypass actors.
2. Keep `.github/CODEOWNERS` as is so the guard, its policy and the workflows cannot change without the owner's review.
3. Add every approver to `.github/synora-approvers.json` through a reviewed PR.
4. Known limit: GitHub does not let a PR author approve their own PR. As the only maintainer you need a second approver (or a bot/collaborator account listed in `synora-approvers.json`) to merge anything that needs trusted approval.

### Limits

Enforcement is by hooks in the agent's own environment. An agent (or person) with unrestricted shell access can still forge anything that lives on the local disk, and path strings in obfuscated shell can evade the protected-path check; the CI guard, the ruleset and human review are the backstop. Two agent sessions sharing one working tree see each other's changes (use `git worktree` per session). Hooks cannot see actions taken outside Claude Code.

## Other ways to install

```bash
# Clone, then open INSTALL.md in your agent
git clone git@github-hossein:hossein-mohseni/synora.git

# Or fetch only INSTALL.md at a pinned release
curl -fsSL https://raw.githubusercontent.com/hossein-mohseni/synora/v4.2.1/INSTALL.md -o INSTALL.md
```

## Versioning

Git tags follow semver and map to the stack version stored in `.ai-stack/manifest.json`.

| Repo tag | Stack | Highlights |
|----------|-------|------------|
| `v4.2.1` | `4.2` | Hardening: tool-independent change detection, shell allow-list, recorded agent-browser UI evidence, task-scoped state, trusted merge approval |
| `v4.2.0` | `4.2` | Per-agent install, `synora upgrade`, request lifecycle, Claude Code hooks; context-compression tool removed |
| `v4.1.3` | `4.1` | MCP smoke, skills-check, ponytail, full tool links |
| `v4.1.2` | `4.1` | ACLI picker + stack polish |
| `v4.1.1` | `4.1` | Pipeline / progress fixes |
| `v4.1.0` | `4.1` | uv CLI auto-install + stack 4.1 |
| `v4.0.0` | `4.0` | Initial public docs + installer |

See [CHANGELOG.md](CHANGELOG.md) for details.

## Prerequisites

| Requirement | Needed for |
|-------------|------------|
| Python 3.10+ and **uv** (or pipx) | Running `synora`; installing codebase-memory-mcp, graphify, semble |
| **git** | Workspace discovery |
| Node.js 18+ and npm | agent-browser, the rtk npm route, Claude Code hooks |

`$HOME/.local/bin` is added to the PATH used for child processes, and to `~/.bashrc` / `~/.zshrc` if they exist.

## Troubleshooting

| Problem | Fix |
|---------|-----|
| A tool shows as `broken` | Run `synora upgrade`; it reinstalls a corrupted `uv tool` environment |
| MCP servers do not show in the agent | Reload the agent's MCP panel; run `synora mcp-health` |
| Tool not found | Make sure `$HOME/.local/bin` is on PATH and restart the terminal |
| Agent reinstalls every session | `.ai-stack/manifest.json` must have `"version": "4.2"` |
| graphify runs out of memory on a large repo | The installer retries with `--no-cluster` automatically |
| semble has no `index` command | Warm it up with `semble search . --top-k 1` |
| pip blocked on system Python | The installer tries `uv`, then `pipx`, then `pip --break-system-packages` |

## FAQ

**Is it safe to run bootstrap again?**
Yes. Managed blocks are replaced in place, MCP entries are merged by name, and nothing is duplicated.

**Can I use several agents on one repo?**
Yes: `--agents cursor,claude-code`. Tools are installed once and each agent gets its own files.

**How do I add or change agents later?**
Run `synora bootstrap --agents <new list>` again. Files written earlier are not deleted.

**How do I upgrade?**
`synora upgrade`. To move to a newer Synora release, run it through `uvx --from git+https://github.com/hossein-mohseni/synora@<tag> synora upgrade`.

**Coming from 4.1?**
The context-compression tool was removed and its MCP entries are pruned from files Synora manages. Agent files are now written only for the agents you pick, and `.ai-stack/rules` and `.github/instructions` are no longer generated. Run `synora bootstrap --agents <ids>` once.

**Do I need every tool?**
codebase-memory and semble are the core. rtk is optional; without it commands just run unfiltered.

## Project layout

```
synora/
├── INSTALL.md            agent-executable version of the bootstrap
├── pyproject.toml        Python package (the synora CLI)
├── synora/               CLI: bootstrap, verify, upgrade, per-agent file map (surfaces.py)
│   └── payload/claude/   what gets copied to .claude/ (hooks, rules, subagents, skills)
├── tests/                unit tests and the agent-browser UI check
├── .github/              CI, merge-guard workflow, ruleset and CODEOWNERS
├── README*.md, CHANGELOG*.md
└── LICENSE
```

In your own project, Synora adds `.ai-stack/` (manifest, cache) plus the files listed under [Supported agents](#supported-agents).

## Special Thanks

Synora orchestrates excellent open-source tools built by others. We are grateful to the maintainers and communities behind:

| Project | Repository | Role in Synora |
|---------|------------|----------------|
| codebase-memory-mcp | [DeusData/codebase-memory-mcp](https://github.com/DeusData/codebase-memory-mcp) | Persistent knowledge-graph MCP server |
| graphify | [safishamsi/graphify](https://github.com/safishamsi/graphify) | Per-domain knowledge graphs + MCP |
| semble | [MinishLab/semble](https://github.com/MinishLab/semble) | Semantic code search via MCP |
| rtk | [rtk-ai/rtk](https://github.com/rtk-ai/rtk) | CLI token-reduction proxy |
| agent-browser | [vercel-labs/agent-browser](https://github.com/vercel-labs/agent-browser) | Browser automation for UI tasks |
| prompt-master | [nidhinjs/prompt-master](https://github.com/nidhinjs/prompt-master) | Intent / routing inspiration for Synora task modes |
| ponytail | [DietrichGebert/ponytail](https://github.com/DietrichGebert/ponytail) | Lazy-senior minimal-code skill |
| caveman | [JuliusBrussee/caveman](https://github.com/JuliusBrussee/caveman) | Terse output / caveman ultra mode |
| grill-me | [bradford-marais/grill-me](https://github.com/bradford-marais/grill-me) | Plan stress-testing (one question at a time) |
| pre-mortem | [AndyShaman/premortem](https://github.com/AndyShaman/premortem) | Failure-first risk analysis |

Also related: [mattpocock/skills](https://github.com/mattpocock/skills) (`grill-me` skill family).

If you maintain one of these projects and want attribution adjusted, open an issue — thank you for the work that makes Synora possible.

## License

[Apache License 2.0](LICENSE)
