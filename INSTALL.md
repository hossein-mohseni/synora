You are an autonomous setup agent. You may be running inside ANY AI coding agent:
Claude / Claude Code, Cursor / Cursor CLI, GitHub Copilot (IDE or CLI),
Antigravity / Antigravity CLI, ChatGPT / Codex CLI, Gemini CLI, Windsurf, Cline,
or any other. This ONE document configures the same optimization stack for ALL
of them. Do not assume which agent you are — detect it, and write config for every
known agent so the setup is portable across models and sessions.

> Human overview: [README.md](README.md) · Logo: [assets/logo.png](assets/logo.png)

<p align="center"><img src="assets/logo.png" alt="Synora" width="240" /></p>

GOLDEN RULES (read first):
  1. IDEMPOTENT — NEVER duplicate work. Before doing anything, check the manifest
     and existing files. If a tool/version/file/MCP entry already exists and is
     current, SKIP or UPDATE-IN-PLACE. Never append a second copy of anything.
  2. ALWAYS-ON FLOW — The pipeline below MUST run at the start of EVERY session in
     EVERY agent. No opt-out. The Session Bootstrap (Phase A) is mandatory.
  3. LATEST — Always install the newest version of every tool. Fetch each tool's
     docs URL before installing; never rely on memory for install commands.
  4. FIX & CONTINUE — On failure, fix and continue. Never stop for missing dirs,
     404s, or an agent config path that does not apply to the current host.

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
SYNORA INSTALL GUIDE — MODEL-AGNOSTIC, IDEMPOTENT, ALWAYS-ON
Version: 4.1 — One doc for every AI agent. Project-agnostic. Latest-version.
Managed-block marker: AI-STACK v4   (used to update in place, never duplicate)

COMPLETE STACK:
  codebase-memory-mcp  → persistent knowledge graph MCP server, 14 tools,
                         ~120x fewer tokens vs grep/read, 158 languages
  graphify             → per-domain knowledge graphs (static, per source root)
  semble               → semantic code search via MCP (~98% fewer tokens)
  headroom             → context compression (60-95% reduction)
  rtk                  → CLI proxy, reduces token consumption 60-90%
  prompt-master        → task classification (9 modes) — behavioral
                         https://github.com/nidhinjs/prompt-master
  ponytail             → lazy-senior code ladder (~54% less code) — always on
                         https://github.com/DietrichGebert/ponytail
  caveman ultra        → minimal output (65% token reduction) — behavioral
                         https://github.com/JuliusBrussee/caveman
  rtk cache            → session deduplication
  agent-browser        → real browser automation (replaces Playwright)
  grill-me             → plan stress-testing (1 question at a time) — behavioral
                         https://github.com/bradford-marais/grill-me
  pre-mortem           → failure-first risk analysis — behavioral
                         https://github.com/AndyShaman/premortem

SUPPORTED HOST AGENTS & THEIR CONFIG SURFACES (all written by this doc):
  Claude Code        → CLAUDE.md, ~/.claude/ , MCP: ./.mcp.json (mcpServers)
  Cursor / CLI       → AGENTS.md + .cursor/rules/*.mdc , MCP: ~/.cursor/mcp.json
  Codex CLI (ChatGPT)→ AGENTS.md , MCP: ~/.codex/config.toml [mcp_servers.*]
  GitHub Copilot     → .github/copilot-instructions.md + AGENTS.md ,
                       MCP: .vscode/mcp.json (servers) / ~/.config Copilot CLI
  Antigravity / CLI  → AGENTS.md , MCP: agent MCP config (mcpServers JSON)
  Gemini CLI         → GEMINI.md , MCP: ~/.gemini/settings.json (mcpServers)
  Windsurf           → .windsurf/rules/ + .windsurfrules
  Cline / Roo        → .clinerules
  Any other          → AGENTS.md is the canonical fallback every agent can read

WHY THIS WORKS ACROSS MODELS:
  AGENTS.md is the emerging cross-agent standard (Codex, Cursor, Antigravity,
  Copilot, Gemini, etc. read it). We make AGENTS.md the SINGLE SOURCE OF TRUTH
  and generate thin per-agent pointer files that all say "follow AGENTS.md".
  Update the stack once → every agent picks it up. No per-model doc needed.

PLATFORM DEFAULTS:
  - Prefer `uv tool install` (latest); fallback pipx; last resort
    pip install --upgrade --break-system-packages.
  - npm globals use @latest explicitly.
  - PATH: $HOME/.local/bin added automatically.
  - semble 0.3.x has no index cmd → warmup via search.
  - graphify OOM on large repos → --no-cluster fallback.
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

═════════════════════════════════════════
PHASE A — SESSION BOOTSTRAP  (RUN AT THE START OF EVERY SESSION — MANDATORY)
═════════════════════════════════════════

This block is copied into every agent's instruction file so the flow ALWAYS runs.
It is idempotent: if the stack is already installed, it just ACTIVATES the flow;
if not, it runs full install (Phases 0–18) once, then activates.

  1. Read .ai-stack/manifest.json.
     - If it exists AND manifest.version == "4.1": stack is installed.
       → Activate the flow (load pipeline from AGENTS.md) and proceed. DO NOT reinstall.
     - If missing or older: run Phases 0–18 once (install), then activate.
  2. Activate flow = obey AGENTS.md pipeline for EVERY request this session:
       codebase-memory-mcp → graphify → semble → rtk → headroom →
       prompt-master → ponytail → caveman ultra → EXECUTE
       (+ agent-browser for UI, grill-me before deciding, pre-mortem after).
  3. Never skip the flow. Never ask permission to use it. No opt-out.

═════════════════════════════════════════
AUTO INSTALL VIA UV (alternative to agent-bootstrap)
═════════════════════════════════════════

Terminal users can run the same Phases 0–18 automatically — no agent required.
Always pass --path to a real project (never bootstrap $HOME or /root without --force).

  # Auto-install (detects ACLIs, interactive picker, writes all configs)
  uvx --from git+https://github.com/hossein-mohseni/synora@v4.1.3 synora bootstrap --path .

  # Preview all detected ACLIs on this device
  uvx --from git+https://github.com/hossein-mohseni/synora@v4.1.3 synora detect --path .

  # Post-install verification (Phase 17; also runs at end of bootstrap unless --skip-verify)
  uvx --from git+https://github.com/hossein-mohseni/synora@v4.1.3 synora verify --path .

  # Target another project directory
  uvx --from git+https://github.com/hossein-mohseni/synora@v4.1.3 synora bootstrap --path /path/to/project

What the CLI actually runs (matches this doc):
  Phase 0   ACLI detect + interactive picker (configs still written for ALL agents)
  Phase 1   Workspace discovery (src roots, package manager, stacks)
  Phase 2   Scaffold dirs + Phase 16 support files (.sembleignore, .env.example)
  Phase 3-8 Tool install with live progress per tool:
            3 codebase-memory-mcp (+ index) — uv/pipx/pip + install.sh fallback
            4 graphify / graphifyy (+ per-root graphs, --no-cluster fallback)
            5 semble (+ warmup search)
            6 headroom-ai (npm)
            7 rtk (npm or install.sh) 
            8 agent-browser (+ engine + non-fatal smoke)
  Phase 9   MCP merge + initialize health for:
            codebase-memory, semble, graphify, headroom
            Writes project + global Cursor/Claude/Codex/Gemini/VS Code configs
            Absolute command paths when possible; smoke initialize handshake
            Reload IDE MCP panel after bootstrap if tools do not appear yet
  Phase 10-12 AGENTS.md + pointers + shared rules (incl. always-on ponytail)
  Phase 11 globals  optional: --globals writes ~/.claude, ~/.codex, ~/.gemini pointers
  Phase 13-14 ai-stack-orchestrator.js + npm scripts (if package.json exists)
  Phase 18  .ai-stack/manifest.json (flowHash = sha256 of AGENTS.md managed block only)
  Phase 17  synora verify (includes MCP health; skip with --skip-verify)

Also useful:
  uvx --from git+https://github.com/hossein-mohseni/synora@v4.1.3 synora mcp-health --path .

Interactive ACLI picker (v4.1.1+):
  - Scans device for Cursor, Claude Code, Codex, Gemini, Copilot, Antigravity, Windsurf, Cline
  - Layered detection: CLI in PATH, session env vars, config dirs (~/.cursor, ~/.claude, etc.)
  - 1 ACLI: confirm prompt | 2+: keyboard checkbox (arrow keys + space); all pre-checked
  - Configs still written for ALL agents; selection sets manifest selectedAgents + verify focus
  - CI/scripts: --no-interactive --agents all  OR  --agents cursor,claude-code

Flags: --force (re-run / allow home dir), --dry-run (print plan only),
       --skip-tools (configs only), --skip-verify, --globals,
       --no-interactive, --agents <ids>, --path <project>.

Requires: Python 3.10+, uv (https://docs.astral.sh/uv/). npm recommended for JS tools.
PATH: ensure $HOME/.local/bin is on PATH (CLI appends it for child processes;
      on Unix it also patches ~/.bashrc / ~/.zshrc when present).

Manual path (open this doc in an agent) remains fully supported.

═════════════════════════════════════════
PHASE 0 — IDEMPOTENCY GUARD + HOST DETECTION  (prevents duplicate implementation)
═════════════════════════════════════════

### 0A. Idempotency guard
NEVER duplicate. The manifest records what is already done.

  STACK_VERSION="4.1"
  mkdir -p .ai-stack
  if [ -f ".ai-stack/manifest.json" ] && grep -q '"version": *"4.1"' .ai-stack/manifest.json; then
    echo "AI-STACK 4.1 already installed → verifying + updating in place only."
    ALREADY_INSTALLED=true
  else
    ALREADY_INSTALLED=false
  fi

Rules for every later step:
  - Tools: check `command -v <tool>` and version FIRST. Install only if missing;
    upgrade only if outdated. Never reinstall a current tool.
  - Files with managed blocks: replace the region between the markers
      # >>> AI-STACK v4 (managed) >>>
      ...
      # <<< AI-STACK v4 <<<
    If markers exist → overwrite ONLY that region. If absent → append once.
    Never create a second managed block.
  - JSON config (MCP): merge by key. Same server key → overwrite that key only.
    Never add a duplicate server.
  - .gitignore / .sembleignore: append a line only if it is not already present.

### 0B. Detect host agent(s)
Detection is best-effort. Whatever you detect, you will STILL write configs for
all agents (see Phase 10/11) so the repo is portable. Detected host just decides
which one to verify live.

  HOST="unknown"
  [ -n "$CLAUDECODE" ] || command -v claude >/dev/null 2>&1 && HOST="claude-code"
  [ -n "$CURSOR_AGENT" ] || command -v cursor-agent >/dev/null 2>&1 && HOST="cursor"
  [ -n "$CODEX_SANDBOX" ] || command -v codex >/dev/null 2>&1 && HOST="codex"
  command -v gemini >/dev/null 2>&1 && HOST="gemini"
  command -v antigravity >/dev/null 2>&1 && HOST="antigravity"
  command -v copilot >/dev/null 2>&1 && HOST="copilot"
  [ -d ".github" ] && [ "$HOST" = "unknown" ] && HOST="copilot"
  echo "Detected host agent: $HOST (configs for ALL agents will still be written)"

═════════════════════════════════════════
PHASE 1 — WORKSPACE DISCOVERY (generic, language-agnostic)
═════════════════════════════════════════

No assumptions about project type. Detect whatever is present, skip the rest.

### 1A. Basics
  PROJECT_ROOT=$(pwd)
  if   [ -f "pnpm-lock.yaml" ]; then PKG_MGR="pnpm"
  elif [ -f "yarn.lock" ];      then PKG_MGR="yarn"
  elif [ -f "bun.lockb" ];      then PKG_MGR="bun"
  elif [ -f "package.json" ];   then PKG_MGR="npm"
  else PKG_MGR="npm"; fi

### 1B. Language stacks (detect all that apply)
  HAS_NODE=false;   [ -f "package.json" ] && HAS_NODE=true
  HAS_PYTHON=false; ls requirements*.txt setup.py pyproject.toml 2>/dev/null | head -1 | grep -q . && HAS_PYTHON=true
  HAS_GO=false;     [ -f "go.mod" ] && HAS_GO=true
  HAS_RUST=false;   [ -f "Cargo.toml" ] && HAS_RUST=true
  HAS_JAVA=false;   ls pom.xml build.gradle build.gradle.kts 2>/dev/null | head -1 | grep -q . && HAS_JAVA=true
  HAS_RUBY=false;   [ -f "Gemfile" ] && HAS_RUBY=true
  HAS_PHP=false;    [ -f "composer.json" ] && HAS_PHP=true
  HAS_DOTNET=false; ls *.sln *.csproj 2>/dev/null | head -1 | grep -q . && HAS_DOTNET=true

### 1C. Generic source-root discovery (no framework assumptions)
  SRC_ROOTS=$(find . -maxdepth 2 -type d \
    -not -path '*/.*' -not -path '*/node_modules/*' -not -path '*/vendor/*' \
    -not -path '*/dist/*' -not -path '*/build/*' -not -path '*/out/*' 2>/dev/null \
    | while read -r d; do \
        n=$(find "$d" -maxdepth 2 -type f \
              \( -name '*.ts' -o -name '*.tsx' -o -name '*.js' -o -name '*.jsx' \
                 -o -name '*.py' -o -name '*.go' -o -name '*.rs' -o -name '*.java' \
                 -o -name '*.rb' -o -name '*.php' -o -name '*.cs' -o -name '*.kt' \
                 -o -name '*.swift' -o -name '*.c' -o -name '*.cpp' -o -name '*.h' \
              \) 2>/dev/null | head -50 | wc -l); \
        [ "$n" -gt 0 ] && echo "$n $d"; \
      done | sort -rn | awk '{print $2}' | head -6)
  [ -z "$SRC_ROOTS" ] && SRC_ROOTS="."

  echo "=== WORKSPACE MAP ==="
  echo "PROJECT_ROOT: $PROJECT_ROOT"; echo "PKG_MGR: $PKG_MGR"
  echo "STACKS: node=$HAS_NODE python=$HAS_PYTHON go=$HAS_GO rust=$HAS_RUST java=$HAS_JAVA ruby=$HAS_RUBY php=$HAS_PHP dotnet=$HAS_DOTNET"
  echo "SRC_ROOTS:"; printf '  - %s\n' $SRC_ROOTS

Each SRC_ROOT becomes a graphify domain (root "." → domain "root").

═════════════════════════════════════════
PHASE 2 — SCAFFOLD + MANIFEST (idempotent)
═════════════════════════════════════════

  mkdir -p .ai-stack .ai-cache/graph screenshots graphify-out \
           .cursor/rules .windsurf/rules .github

Append to .gitignore ONLY if missing (idempotent):
  for L in ".ai-cache/" "graphify-out/" "screenshots/" "agent-browser-*.png" ".ai-stack/cache/"; do
    grep -qxF "$L" .gitignore 2>/dev/null || echo "$L" >> .gitignore
  done

PATH fix (idempotent, bash + zsh):
  for RC in ~/.bashrc ~/.zshrc; do
    [ -f "$RC" ] || continue
    grep -q 'HOME/.local/bin' "$RC" || echo 'export PATH="$HOME/.local/bin:$PATH"' >> "$RC"
  done
  export PATH="$HOME/.local/bin:$PATH"

Write/refresh the manifest at the END of a successful run (see Phase 18). Shape:
  {
    "version": "4.1",
    "installedAt": "<iso>",
    "host": "<detected>",
    "tools": { "codebase-memory-mcp": "x.y.z", "graphify": "...", ... },
    "flowHash": "<sha256 of AGENTS.md managed block>",
    "srcRoots": [ ... ]
  }
If the manifest already says 4.1 and tool versions are current, only update
"installedAt" and "flowHash" — do not reinstall.

═════════════════════════════════════════
PHASE 3–8 — INSTALL TOOLS (latest, idempotent)
═════════════════════════════════════════

For EACH tool: fetch its docs URL, then check presence/version. Install only if
missing; upgrade only if outdated. Always target the latest version.

### 3. codebase-memory-mcp   DOCS: https://github.com/DeusData/codebase-memory-mcp
  Read: https://raw.githubusercontent.com/DeusData/codebase-memory-mcp/main/README.md
  if command -v codebase-memory-mcp >/dev/null 2>&1; then
    uv tool upgrade codebase-memory-mcp 2>/dev/null || pipx upgrade codebase-memory-mcp 2>/dev/null || true
  else
    uv tool install codebase-memory-mcp 2>/dev/null || \
    pipx install codebase-memory-mcp 2>/dev/null || \
    pip install --upgrade --break-system-packages codebase-memory-mcp 2>/dev/null || \
    curl -fsSL https://raw.githubusercontent.com/DeusData/codebase-memory-mcp/main/install.sh | bash
  fi
  codebase-memory-mcp --version
  codebase-memory-mcp index --path .   # primary code-intel; safe to re-run (incremental)

### 4. graphify (pkg: graphifyy)   DOCS: https://github.com/safishamsi/graphify
  Read: https://raw.githubusercontent.com/safishamsi/graphify/main/README.md
  if command -v graphify >/dev/null 2>&1; then
    uv tool upgrade graphifyy 2>/dev/null || pipx upgrade graphifyy 2>/dev/null || true
  else
    uv tool install graphifyy 2>/dev/null || pipx install graphifyy 2>/dev/null || \
    pip install --upgrade --break-system-packages graphifyy 2>/dev/null
  fi
  graphify --version || echo "graphify: check PATH ($HOME/.local/bin)"

  build_graph() {  # one graph per source root; skips if a fresh graph exists
    local DIR="$1"; [ -z "$DIR" ] && return
    local DOMAIN; if [ "$DIR" = "." ]; then DOMAIN="root"; else DOMAIN=$(echo "$DIR" | sed 's|^\./||; s|/|-|g'); fi
    local OUT="graphify-out/$DOMAIN"; mkdir -p "$OUT"
    graphify "$DIR" --output "$OUT" 2>/dev/null && { [ -f "$OUT/graph.json" ] && echo "✓ $DOMAIN"; return; }
    (cd "$DIR" && graphify update . --no-cluster 2>/dev/null && [ -d graphify-out ] && \
      cp -r graphify-out/. "$OLDPWD/$OUT/" 2>/dev/null) || graphify update "$DIR" --no-cluster 2>/dev/null || true
    [ -f "$OUT/graph.json" ] && echo "✓ $DOMAIN" || echo "✗ $DOMAIN graph failed"
  }
  for ROOT in $SRC_ROOTS; do build_graph "$ROOT"; done

### 5. semble   DOCS: https://github.com/MinishLab/semble
  Read: https://raw.githubusercontent.com/MinishLab/semble/main/README.md
  if command -v semble >/dev/null 2>&1; then
    uv tool upgrade semble 2>/dev/null || pipx upgrade semble 2>/dev/null || true
  else
    uv tool install semble 2>/dev/null || pipx install semble 2>/dev/null || \
    pip install --upgrade --break-system-packages semble 2>/dev/null
  fi
  which semble && semble search . --top-k 1 > /dev/null 2>&1 || true   # warm index

### 6. headroom   DOCS: https://github.com/chopratejas/headroom
  Read: https://raw.githubusercontent.com/chopratejas/headroom/main/README.md
  $PKG_MGR install --save-dev headroom-ai@latest 2>/dev/null || \
  npm install -g headroom-ai@latest 2>/dev/null || \
  echo "headroom-ai: behavioral fallback via rules active"

### 7. rtk   DOCS: https://github.com/rtk-ai/rtk
  Read: https://raw.githubusercontent.com/rtk-ai/rtk/main/README.md
  command -v rtk >/dev/null 2>&1 || \
  npm install -g @rtk-ai/rtk@latest 2>/dev/null || \
  curl -fsSL https://raw.githubusercontent.com/rtk-ai/rtk/main/install.sh | bash 2>/dev/null || \
  echo "rtk: behavioral fallback active"
  rtk --version 2>/dev/null || echo "rtk: not in PATH"

### 8. agent-browser   DOCS: https://github.com/vercel-labs/agent-browser
  Read: https://raw.githubusercontent.com/vercel-labs/agent-browser/main/README.md
  command -v agent-browser >/dev/null 2>&1 || npm install -g agent-browser@latest 2>/dev/null
  agent-browser --version 2>/dev/null || npx agent-browser@latest --version 2>/dev/null
  agent-browser install 2>/dev/null || true   # browser engine, idempotent
  # Smoke test (non-fatal):
  agent-browser open https://example.com 2>/dev/null && agent-browser snapshot -i 2>/dev/null && \
  agent-browser close 2>/dev/null && echo "agent-browser: PASS" || echo "agent-browser: check daemon"

Behavioral tools (prompt-master, ponytail, caveman, grill-me, pre-mortem) are NOT
installed packages — they are encoded as shared rules in Phase 12 / AGENTS.md.

═════════════════════════════════════════
PHASE 9 — REGISTER + INITIALIZE MCP SERVERS FOR ALL AGENTS
═════════════════════════════════════════

Four MCP servers are registered (merge by key — overwrite same key, never duplicate):

  codebase-memory  → command: uvx | args: ["codebase-memory-mcp", "serve"]
                     (fallback: absolute path to codebase-memory-mcp + ["serve"])
  semble           → command: uvx
                     args: ["--from", "semble[mcp]", "semble"]   # NO trailing "mcp"
  graphify         → only if graphify-out/**/graph.json exists:
                     prefer graphify-mcp <abs-graph.json>
                     else: graphify <graph-dir> --mcp
                     else: npx -y graphify-mcp-tools mcp --graph ./graphify-out
  headroom         → command: headroom (abs PATH) | uvx --from headroom-ai[mcp]
                     args: ["mcp", "serve"]   # proxy optional; tools work without it

WHY absolute paths: IDE-spawned MCP processes often do not inherit your shell PATH.
Synora resolves binaries under $HOME/.local/bin when present.

Targets (uv CLI writes all of these):
  ./.mcp.json                         Claude Code (mcpServers)
  ./.cursor/mcp.json                  Cursor project (preferred)
  ~/.cursor/mcp.json                  Cursor global
  ~/.gemini/settings.json             Gemini CLI
  ./.vscode/mcp.json                  VS Code / Copilot (servers + type:stdio)
  ./.ai-stack/mcp.antigravity.json    Antigravity
  ~/.codex/config.toml                Codex [mcp_servers.*] managed block

After writing configs, run an MCP **initialize** smoke (JSON-RPC Content-Length or
NDJSON). Core servers codebase-memory + semble MUST pass for a healthy install;
graphify/headroom are best-effort if their binaries/graphs are missing.

Manual node helper (agent-bootstrap path) — same four servers:

  cat > .ai-stack/mcp-merge.js <<'EOF'
  const fs=require('fs'),path=require('path');
  const [,,file,key,projectRoot]=process.argv;
  const root=projectRoot||process.cwd();
  const stdio = key==='servers' ? {type:'stdio'} : {};
  const which=(n)=>{try{return require('child_process').execSync(
    process.platform==='win32'?`where ${n}`:`command -v ${n}`,{encoding:'utf8'}
  ).split(/\r?\n/)[0].trim()}catch{return null}};
  const abs=n=>{const p=which(n);return p||n};
  const pickGraph=()=>{
    const cands=[
      path.join(root,'graphify-out','root','graph.json'),
      path.join(root,'graphify-out','graph.json'),
    ];
    for(const c of cands) if(fs.existsSync(c)) return c;
    return null;
  };
  const servers={};
  const cbm=which('codebase-memory-mcp');
  if(cbm) servers['codebase-memory']={...stdio,command:cbm,args:['serve']};
  else if(which('uvx')) servers['codebase-memory']={...stdio,command:abs('uvx'),args:['codebase-memory-mcp','serve']};
  if(which('uvx')) servers['semble']={...stdio,command:abs('uvx'),args:['--from','semble[mcp]','semble']};
  const g=pickGraph(), gm=which('graphify-mcp');
  if(gm&&g) servers['graphify']={...stdio,command:gm,args:[g]};
  else if(which('graphify')) servers['graphify']={...stdio,command:abs('graphify'),args:[root,'--mcp']};
  const hr=which('headroom');
  if(hr) servers['headroom']={...stdio,command:hr,args:['mcp','serve']};
  fs.mkdirSync(path.dirname(file),{recursive:true});
  let c={}; try{c=JSON.parse(fs.readFileSync(file,'utf8'))}catch{}
  c[key]=c[key]||{};
  for(const [k,v] of Object.entries(servers)) c[key][k]=v;
  fs.writeFileSync(file,JSON.stringify(c,null,2));
  console.log('merged MCP into',file, Object.keys(servers).join(','));
  EOF

  node .ai-stack/mcp-merge.js "./.mcp.json" mcpServers "$PWD"
  node .ai-stack/mcp-merge.js "./.cursor/mcp.json" mcpServers "$PWD"
  node .ai-stack/mcp-merge.js "$HOME/.cursor/mcp.json" mcpServers "$PWD"
  node .ai-stack/mcp-merge.js "$HOME/.gemini/settings.json" mcpServers "$PWD"
  node .ai-stack/mcp-merge.js "./.vscode/mcp.json" servers "$PWD"
  node .ai-stack/mcp-merge.js "./.ai-stack/mcp.antigravity.json" mcpServers "$PWD"

  # Codex CLI — managed TOML block (replace if markers exist):
  # [mcp_servers.codebase-memory] / semble / graphify / headroom  (same commands as above)

IDE activation (required once after bootstrap):
  Cursor: Settings → MCP → refresh / restart Cursor so project `.cursor/mcp.json` loads
  Claude Code: /mcp  (should list codebase-memory, semble, graphify, headroom)
  Codex: restart session after ~/.codex/config.toml update

Health check anytime:
  synora mcp-health --path .
  synora skills-check --path .    # AGENTS.md pipeline + rules fan-out + pointers
  synora verify --path .          # Phase 17 includes MCP + skills double-check

Note: If any agent uses a different MCP launch subcommand, adjust per that tool's
README. CLI-only tools (rtk, agent-browser) stay CLI — they are not MCP servers.

═════════════════════════════════════════
PHASE 10 — WRITE CANONICAL AGENTS.md (single source of truth, managed block)
═════════════════════════════════════════

Write ./AGENTS.md. If a managed block already exists, REPLACE only that region
(idempotent). Replace [SRC_ROOTS_*] placeholders with discovered roots.

# >>> AI-STACK v4 (managed) >>>
# AI Stack Pipeline — Always Active (model-agnostic)

This file is the single source of truth for ALL AI coding agents in this repo
(Claude Code, Cursor, Codex/ChatGPT, GitHub Copilot, Antigravity, Gemini, etc.).
Every agent, every session runs this pipeline. No opt-out.

## SESSION BOOTSTRAP (run first, every session)
1. If .ai-stack/manifest.json shows version 4.1 → activate flow, do not reinstall.
2. Otherwise run the setup doc (INSTALL.md) or `synora bootstrap` once, then activate.
3. Activate = obey the pipeline below for every request. Never skip it.

## Pipeline Order
```
INPUT
  → [1. CODEBASE-MEMORY-MCP]  persistent graph, 14 MCP tools, 120x fewer tokens
  → [2. GRAPHIFY]              per-domain static graphs + GRAPH_REPORT.md
  → [3. SEMBLE]                semantic chunk search, 98% fewer tokens
  → [4. RTK]                   session cache + CLI proxy
  → [5. HEADROOM]              compress 60-95% silently
  → [6. PROMPT-MASTER]         classify into 9 modes
  → [7. PONYTAIL]              lazy senior ladder — minimal code (always on)
  → [8. CAVEMAN ULTRA]         minimal output, always on
  → EXECUTE
  ↓ browser task?   → AGENT-BROWSER  → open → snapshot @eN → interact → close
  ↓ plan?           → GRILL-ME       → 1 Q at a time
  ↓ assume failure? → PRE-MORTEM     → tigers + elephants
```

## ANTI-DUPLICATION (critical)
- Before implementing anything, SEARCH the codebase for an existing implementation:
  codebase-memory-mcp search_graph(name_pattern) + semble search "<concept>".
- If a function/module/endpoint already exists → REUSE or EXTEND it. Do NOT create
  a parallel duplicate. Report the existing symbol and its location first.
- Before adding a file, check whether an equivalent already exists.
- Before adding config/scripts/deps, check they are not already present.
- Use find_dead_code to avoid resurrecting removed code.

## Step 1 · codebase-memory-mcp (primary code intelligence)
Prefer graph tools over grep/glob/full-file reads for structural questions.
  "what calls X?"          → trace_call_path("X", "inbound")
  "what does X depend on?" → trace_call_path("X", "outbound")
  "architecture overview"  → get_architecture()
  "find symbol"            → search_graph(name_pattern)
  "dead code?"             → find_dead_code()
  "get source"            → get_code_snippet(symbol_id)
Graph persists (SQLite), rebuilds incrementally. Stale → "Index this project".

## Step 2 · graphify (domain architecture reports)
[SRC_ROOTS_TABLE — one row per discovered root, e.g.]
| Root architecture? | graphify | graphify-out/root/GRAPH_REPORT.md |
Rebuild: node ai-stack-orchestrator.js rebuild (AST, no key needed).

## Step 3 · semble (semantic chunk search)
After structural context, fetch the exact chunk (not the whole file):
  semble search "<query>" .   (or the semble MCP tool)
NEVER grep/find/rg/full-file reads for code discovery.

## Step 4 · rtk (session cache + CLI proxy)
Cache results in .ai-cache/. Same query again → return cached. Proxy dev commands.

## Step 5 · headroom (compress input)
Strip silently: comments, blank lines, debug prints, dup imports, boilerplate.
Logs: keep ERROR+WARN, dedupe [Nx]. Target 60-95%. Never mention.

## Step 6 · prompt-master (classify before executing)
| Keywords | Mode |
|---|---|
| fix/error/bug/crash/exception/traceback | DEBUG |
| clean/refactor/improve/simplify | REFACTOR |
| add/build/implement/create/new | FEATURE |
| review/check/audit/assess | REVIEW |
| explain/document/what does/how | DOCS |
| commit/PR/diff/changelog | COMMIT |
| test/validate/screenshot/browser/E2E/click | BROWSER |
| grill/stress-test/challenge/poke holes/vet | GRILL |
| pre-mortem/assume failed/what will kill/failure | PRE-MORTEM |
Structures: see shared rules (modes). FEATURE mode MUST run anti-duplication first.

## Step 7 · ponytail (always-on when writing code)
Upstream: https://github.com/DietrichGebert/ponytail — lazy senior, not careless.
Before writing code, stop at the first rung that holds:
  1. YAGNI — does this need to exist?
  2. Already in this codebase? Reuse it.
  3. Stdlib? Use it.
  4. Native platform feature? Use it.
  5. Already-installed dependency? Use it.
  6. One line? One line.
  7. Only then: minimum code that works.
Ladder runs AFTER tracing the real flow. Bug fix = root cause in the shared
function, not a symptom patch per caller. Never skip: trust-boundary validation,
data-loss handling, security, accessibility, or anything explicitly requested.
Mark deliberate shortcuts with a `ponytail:` comment (ceiling + upgrade path).
Pairs with caveman: ponytail shrinks code; caveman shrinks prose.

## Step 8 · caveman ultra (permanent output mode)
No preamble. No "Certainly/Sure/Great question". No repeating the user. No closing
summary. Code first. Max 1 sentence per point. Bullets over paragraphs.

## Workspace Map (auto-discovered)
[SRC_ROOTS_MAP]

## Token Guard
Context > 50k: drop docs context, keep codebase-memory-mcp + semble chunks,
use GRAPH_REPORT.md summaries not raw graph.json.

## Tool Routing Summary
| Question | Tool |
|---|---|
| What calls X? / depends on? | codebase-memory-mcp trace_call_path |
| Architecture overview | codebase-memory-mcp get_architecture |
| Find symbol | codebase-memory-mcp search_graph |
| Dead code | codebase-memory-mcp find_dead_code |
| Exact code chunk | semble search |
| Domain arch report | graphify GRAPH_REPORT.md |
| Minimal code / YAGNI | ponytail ladder |
| Test/validate UI | agent-browser |
| Stress-test plan | grill-me |
| Failure analysis | pre-mortem |
# <<< AI-STACK v4 <<<

═════════════════════════════════════════
PHASE 11 — WRITE PER-AGENT POINTER FILES (all point to AGENTS.md, idempotent)
═════════════════════════════════════════

Each agent reads a different file. To avoid maintaining N copies, every pointer
file contains the SAME managed block: a short note + "follow AGENTS.md". Updating
AGENTS.md updates the behavior everywhere. Write each file ONLY if its host might
be used; writing all is safe and recommended for portability.

Managed pointer content (between the v4 markers) for each file:
  # >>> AI-STACK v4 (managed) >>>
  # AI Stack — Always Active. The full pipeline lives in ./AGENTS.md.
  # Read ./AGENTS.md now and obey it for EVERY request this session. No opt-out.
  # Anti-duplication: search existing code (codebase-memory-mcp + semble) BEFORE
  # implementing; reuse/extend, never create a parallel duplicate.
  # <<< AI-STACK v4 <<<

Write (create-or-update managed block; never duplicate the block):
  ./CLAUDE.md                          # Claude Code
  ./GEMINI.md                          # Gemini CLI
  ./.github/copilot-instructions.md    # GitHub Copilot
  ./.windsurfrules                     # Windsurf
  ./.clinerules                        # Cline / Roo
  # Cursor + Codex + Antigravity read AGENTS.md directly — no pointer needed.

Global (user-level) pointers — write if you want the flow on by default everywhere:
  ~/.claude/CLAUDE.md      (append managed block)
  ~/.codex/AGENTS.md       (append managed block)
  ~/.gemini/GEMINI.md      (append managed block)

Generic upsert helper (works for any text file + marker block):
  cat > .ai-stack/upsert-block.js <<'EOF'
  const fs=require('fs'),path=require('path');
  const [,,file,blockFile]=process.argv;
  const B=fs.readFileSync(blockFile,'utf8').trimEnd()+'\n';
  const S='# >>> AI-STACK v4 (managed) >>>', E='# <<< AI-STACK v4 <<<';
  fs.mkdirSync(path.dirname(file)||'.',{recursive:true});
  let c=''; try{c=fs.readFileSync(file,'utf8')}catch{}
  const re=new RegExp(S.replace(/[.*+?^${}()|[\]\\]/g,'\\$&')+'[\\s\\S]*?'+E.replace(/[.*+?^${}()|[\]\\]/g,'\\$&'));
  if(re.test(c)) c=c.replace(re,B.trimEnd()); else c=(c?c.trimEnd()+'\n\n':'')+B;
  fs.writeFileSync(file,c);
  console.log('upserted block in',file);
  EOF
  # Put the pointer text in .ai-stack/pointer.txt (the block above), then:
  #   node .ai-stack/upsert-block.js ./CLAUDE.md .ai-stack/pointer.txt   (etc.)

═════════════════════════════════════════
PHASE 12 — WRITE SHARED RULES (one canonical set, referenced by all agents)
═════════════════════════════════════════

Write the canonical rule bodies once to .ai-stack/rules/*.md, then mirror them to
each agent's native rules location (overwrite identical files = no duplication):
  .ai-stack/rules/modes.md      → .cursor/rules/modes.mdc (+ mdc frontmatter),
                                   .windsurf/rules/modes.md,
                                   .github/instructions/modes.instructions.md
  .ai-stack/rules/source.md     → (same fan-out)
  .ai-stack/rules/git.md        → (same fan-out)
  .ai-stack/rules/browser.md    → (same fan-out)
  .ai-stack/rules/ponytail.md   → (same fan-out; alwaysApply: true)
  .ai-stack/rules/grill.md      → (same fan-out)
  .ai-stack/rules/premortem.md  → (same fan-out)
For Cursor .mdc, prepend frontmatter:
  ---
  description: <when to apply>
  alwaysApply: <true for modes/source/git/ponytail, false for browser/grill/premortem>
  ---
Agents without a rules system (Codex, plain Copilot CLI) get these behaviors via
AGENTS.md — already covered. Below are the canonical rule bodies.

--- modes.md ---
# Response Structures Per Mode — caveman ultra always active
DEBUG: <root> cause </root> <fix> changed lines only </fix> <why> 1 sentence </why>
REFACTOR: <50 lines full replacement; >50 lines diff chunks. No new features.
FEATURE: anti-duplication FIRST (search existing). Then implementation; deps; test one-liner.
REVIEW: SECURITY/PERF/BUGS/STYLE — max 3 per category, max 5 total.
DOCS: what (1 sentence) / how (bullets+snippet) / gotchas (only if non-obvious).
COMMIT: output ONLY "type(scope): desc <60 chars" + body bullets. Banned words:
  updated, changed, modified, improved, various, minor. Use: add/remove/fix/extract/rename/move.
GENERAL: direct answer, max 3 sentences or 1 code block.

--- source.md ---
# Source retrieval — codebase-memory-mcp + semble
Before reading any file: 1) codebase-memory-mcp (search_graph/trace_call_path/
get_code_snippet) 2) semble search (read only returned line range) 3) graphify
GRAPH_REPORT.md for architecture. Never load a file >200 lines in full.
ANTI-DUPLICATION: always search for an existing implementation before writing new code.
After edits: codebase-memory-mcp auto-syncs; rebuild graphify on major changes.

--- git.md ---
# Git / review / debug / visual regression
DEBUG: graph + semble → dedupe logs → <root>/<fix>/<why>.
REVIEW: find_dead_code + impact via call graph → SECURITY/PERF/BUGS/STYLE.
COMMIT: compress diff → infer type → message ONLY → split unrelated into N commits.
UI BUG: semble find component → agent-browser open/snapshot -i/screenshot/fix/recheck/close.

--- browser.md ---
# Browser automation — agent-browser (never Playwright/Puppeteer)
open <url> → snapshot -i (@eN refs) → click/type @eN → screenshot → close. Always close.
Use @eN refs only, never CSS/XPath. ~300 tokens vs ~13,700 Playwright MCP.
Error recovery: daemon down → daemon start; element missing → re-snapshot; timeout → wait-for-load.

--- ponytail.md ---
# Ponytail — lazy senior dev mode (always on for coding)
Upstream: https://github.com/DietrichGebert/ponytail
Off only: "stop ponytail" / "normal mode". Default intensity: full.
Before writing any code, stop at the first rung that holds:
1. Does this need to be built at all? (YAGNI)
2. Does it already exist in this codebase? Reuse — don't rewrite.
3. Stdlib? Use it.
4. Native platform feature? Use it.
5. Already-installed dependency? Use it.
6. One line? Make it one line.
7. Only then: write the minimum code that works.
Ladder after understanding the problem. Bug fix = root cause in shared function.
Never lazy about: trust-boundary validation, data-loss handling, security,
accessibility, hardware calibration, anything explicitly requested.
Pairs with caveman: ponytail shrinks code; caveman shrinks prose.

--- grill.md ---
# Grill-me — plan stress-testing (before deciding)
Activate: grill me / stress-test / challenge / poke holes / vet / what am I missing.
ONE question at a time. Provide your recommended answer + why (1 sentence). Use
codebase context to answer instead of asking when possible. Summarize decisions after.

--- premortem.md ---
# Pre-mortem — failure-first risk (after deciding)
Activate: pre-mortem / assume failed / what will kill this / risk analysis.
Scene: "It is [date]. [Plan] failed. Why?" Generate 10+ scenarios across TECHNICAL/
EXECUTION/PRODUCT/EXTERNAL/OPERATIONAL/ADOPTION. Triage TIGERS (likely+high impact →
mitigate now) vs ELEPHANTS (rare+catastrophic → accept/monitor/tripwire). Output
mitigations with owner + how-validated. NEXT: top 1-2 actions.

═════════════════════════════════════════
PHASE 13 — ORCHESTRATOR (generic, auto-discovers domains)
═════════════════════════════════════════

Write ai-stack-orchestrator.js in project root (overwrite is safe — deterministic
content, so re-running never produces a different/duplicate file). The DOMAINS map
is auto-discovered from graphify-out/ — nothing to hand-edit.

```javascript
#!/usr/bin/env node
// AI Stack Orchestrator — model-agnostic. status / index / rebuild / semble.
const fs=require('fs'),path=require('path'),os=require('os');
const { execSync }=require('child_process');
const ROOT=process.cwd(), CACHE=path.join(ROOT,'.ai-cache'), LOG=path.join(CACHE,'stack.log');
const GOUT=path.join(ROOT,'graphify-out');
const ENV={...process.env, PATH:`${os.homedir()}/.local/bin:${process.env.PATH}`};
function log(m){fs.mkdirSync(CACHE,{recursive:true});fs.appendFileSync(LOG,`[${new Date().toISOString()}] ${m}\n`);}
function domains(){if(!fs.existsSync(GOUT))return[];return fs.readdirSync(GOUT).filter(n=>{try{return fs.statSync(path.join(GOUT,n)).isDirectory()}catch{return false}});}
function chk(l,c){try{const v=execSync(c,{encoding:'utf8',stdio:['pipe','pipe','pipe'],env:ENV}).trim().split('\n')[0];console.log(`  ${l.padEnd(20)}: ✓ ${v||'installed'}`);return true}catch{console.log(`  ${l.padEnd(20)}: ✗`);return false}}
function status(){
  console.log('━━━ AI Stack Status (model-agnostic) ━━━\n\nTools:');
  chk('codebase-memory-mcp','codebase-memory-mcp --version 2>/dev/null||echo check');
  chk('graphify','graphify --version 2>/dev/null||echo check');
  chk('semble','which semble 2>/dev/null||echo missing');
  chk('agent-browser','agent-browser --version 2>/dev/null||npx agent-browser --version 2>/dev/null||echo missing');
  chk('rtk','rtk --version 2>/dev/null||echo missing');
  console.log('\nMCP configs present:');
  [['claude','./.mcp.json'],['cursor',path.join(os.homedir(),'.cursor/mcp.json')],['gemini',path.join(os.homedir(),'.gemini/settings.json')],['vscode/copilot','./.vscode/mcp.json'],['codex',path.join(os.homedir(),'.codex/config.toml')]].forEach(([n,p])=>console.log(`  ${n.padEnd(16)}: ${fs.existsSync(p)?'✓':'—'} ${p}`));
  console.log('\nInstruction files:');
  ['AGENTS.md','CLAUDE.md','GEMINI.md','.github/copilot-instructions.md','.windsurfrules','.clinerules'].forEach(f=>console.log(`  ${f.padEnd(34)}: ${fs.existsSync(path.join(ROOT,f))?'✓':'—'}`));
  console.log('\nDomain graphs:');
  const ds=domains(); if(!ds.length)console.log('  (none — run rebuild)');
  ds.forEach(d=>{const g=path.join(GOUT,d,'graph.json');console.log(`  ${d.padEnd(16)}: ${fs.existsSync(g)?'✓ '+(fs.statSync(g).size/1048576).toFixed(1)+'MB':'✗ rebuild '+d}`);});
  console.log(`\nManifest: ${fs.existsSync(path.join(ROOT,'.ai-stack/manifest.json'))?'✓':'—'}   Log: ${LOG}`);
}
function buildGraph(d,full=false){const dir=d==='root'?'.':d.replace(/-/g,'/');const out=path.join(GOUT,d);fs.mkdirSync(out,{recursive:true});console.log(`Building ${d} (${dir})...`);const cmds=[`graphify ${full?'':'update '}${dir} ${full?'':'--no-cluster '}--output ${out}`,`cd ${path.join(ROOT,dir)} && graphify update . --no-cluster`,`graphify update ${dir} --no-cluster`];let ok=false;for(const c of cmds){try{execSync(c,{stdio:'inherit',env:ENV,cwd:ROOT});ok=true;break}catch{}}const so=path.join(ROOT,dir,'graphify-out');if(fs.existsSync(so))try{execSync(`cp -r ${so}/. ${out}/`,{stdio:'ignore'})}catch{}log(`${d} graph ${ok?'built':'FAILED'}`);console.log(ok?`✓ ${d}`:`✗ ${d}`);}
function warmSemble(){try{execSync('semble search . --top-k 1',{stdio:'ignore',env:ENV});log('semble warmed')}catch{log('semble warmup skipped')}}
function indexCodebase(){try{execSync('codebase-memory-mcp index --path .',{stdio:'inherit',env:ENV});log('indexed')}catch{console.log('Ask the agent to "Index this project"')}}
const [,,cmd,dom]=process.argv;
switch(cmd){case 'status':status();break;case 'index':indexCodebase();break;
  case 'rebuild': dom?buildGraph(dom):(domains().forEach(d=>buildGraph(d)),warmSemble());break;
  case 'rebuild-full': dom?buildGraph(dom,true):domains().forEach(d=>buildGraph(d,true));break;
  case 'semble':warmSemble();break;
  default:console.log('Usage: status | index | rebuild [domain] | rebuild-full [domain] | semble');}
module.exports={status,buildGraph,warmSemble,indexCodebase,domains};
```

═════════════════════════════════════════
PHASE 14 — NPM SCRIPTS (optional; merge, never duplicate)
═════════════════════════════════════════

If package.json exists, merge these keys (overwrite same key only):
  "ai:status":"node ai-stack-orchestrator.js status",
  "ai:index":"codebase-memory-mcp index --path . && node ai-stack-orchestrator.js status",
  "ai:rebuild-all-graphs":"node ai-stack-orchestrator.js rebuild",
  "ai:rebuild":"node ai-stack-orchestrator.js rebuild",
  "ai:graph-full":"node ai-stack-orchestrator.js rebuild-full",
  "ai:semble":"node ai-stack-orchestrator.js semble",
  "ai:logs":"tail -30 .ai-cache/stack.log 2>/dev/null || echo 'no logs'",
  "browser:smoke":"agent-browser open http://localhost:3000 && agent-browser snapshot -i && agent-browser close",
  "browser:restart":"agent-browser daemon stop; agent-browser daemon start"
No package.json? Run: node ai-stack-orchestrator.js status

═════════════════════════════════════════
PHASE 15 — HOOKS PER AGENT (optional, idempotent)
═════════════════════════════════════════

Agents that support hooks can log activity to .ai-cache/stack.log. Write only if
the host supports it; check current docs for exact event names/schema.
  Claude Code  → ~/.claude/settings.json  (PostToolUse: Edit|Write, Stop)
  Cursor       → ./.cursor/hooks.json     (afterFileEdit, stop)
  Codex/others → no standard hooks — rely on Session Bootstrap in AGENTS.md
Merge into existing hook config; never add a duplicate matcher/command.

═════════════════════════════════════════
PHASE 16 — SUPPORT FILES (idempotent)
═════════════════════════════════════════

.sembleignore (create if missing; add lines if absent):
  node_modules/ vendor/ .venv/ venv/ __pycache__/ dist/ build/ out/ .next/ .nuxt/
  coverage/ target/ bin/ obj/ .ai-cache/ graphify-out/ *.min.js *.min.css *.map *.d.ts

.env.example (append managed block if missing):
  # >>> AI-STACK v4 (managed) >>>
  # LLM key for full semantic graphify rebuilds only (AST rebuilds need no key)
  # ANTHROPIC_API_KEY=  OPENAI_API_KEY=  GEMINI_API_KEY=
  # <<< AI-STACK v4 <<<

═════════════════════════════════════════
PHASE 17 — VERIFY & SELF-TEST
═════════════════════════════════════════

Run: node ai-stack-orchestrator.js status   OR   synora verify
TOOLS: codebase-memory-mcp / graphify / semble / agent-browser / rtk / headroom — present?
MCP CONFIG: ./.mcp.json, ./.cursor/mcp.json, ~/.cursor/mcp.json, ~/.gemini/settings.json,
     ./.vscode/mcp.json, ~/.codex/config.toml — each contains codebase-memory + semble
     (and preferably graphify + headroom)?
MCP HEALTH: synora mcp-health — initialize handshake OK for core servers?
SKILLS: synora skills-check — AGENTS.md pipeline skills + all RULES fan-out
     (.ai-stack/rules, .cursor/rules alwaysApply, Windsurf, GitHub) + pointers?
INSTRUCTIONS: AGENTS.md has exactly ONE v4 managed block; CLAUDE.md / GEMINI.md /
     .github/copilot-instructions.md each have exactly ONE pointer block (no dupes)?
GRAPHS: graphify-out/<domain>/graph.json per source root?
FUNCTIONAL: semble search "main" . --top-k 1 returns? agent-browser smoke PASS?
     codebase-memory-mcp index --path . runs?
IDEMPOTENCY TEST: re-run Phase 10/11 — confirm NO second managed block appears and
     MCP configs gain NO duplicate keys.
MANIFEST: .ai-stack/manifest.json present with version 4.1.

═════════════════════════════════════════
PHASE 18 — WRITE MANIFEST + FINAL REPORT
═════════════════════════════════════════

Write .ai-stack/manifest.json (version 4.1, host, tool versions, srcRoots, and a
sha256 of the AGENTS.md managed block as flowHash). This is what makes future runs
skip reinstalling. Then print:

```
━━━ AI STACK COMPLETE (Universal / Model-Agnostic / Idempotent / Always-On) ━━━
Workspace: [PROJECT_ROOT]   Pkg mgr: [PKG_MGR]   Host detected: [HOST]
Stacks:    [node/python/go/rust/java/ruby/php/dotnet]   Src roots: [SRC_ROOTS]
Mode:      [FRESH INSTALL | ALREADY 4.1 → verified/updated in place]

TOOLS (latest):  codebase-memory-mcp ✓  graphify ✓  semble ✓  agent-browser ✓  rtk ✓/—
BEHAVIORAL:      prompt-master ✓  caveman ✓  grill-me ✓  pre-mortem ✓ (via rules/AGENTS.md)

CROSS-AGENT CONFIG WRITTEN:
  AGENTS.md                       canonical (Cursor, Codex/ChatGPT, Antigravity, Copilot, any)
  CLAUDE.md                       → follow AGENTS.md (Claude Code)
  GEMINI.md                       → follow AGENTS.md (Gemini CLI)
  .github/copilot-instructions.md → follow AGENTS.md (GitHub Copilot)
  .windsurfrules / .clinerules    → follow AGENTS.md (Windsurf / Cline)
  .cursor/rules/*.mdc             mirrored shared rules (Cursor)
  MCP: ./.mcp.json, ~/.cursor/mcp.json, ~/.gemini/settings.json,
       ./.vscode/mcp.json, ~/.codex/config.toml  (codebase-memory + semble)

GUARANTEES:
  ✓ Always-on flow      — Session Bootstrap in every instruction file, no opt-out
  ✓ No duplication      — manifest + managed blocks + merge-by-key (re-run safe)
  ✓ Anti-dup in code    — agents must search existing code before implementing
  ✓ Model-agnostic      — one doc configures every agent via AGENTS.md
  ✓ Latest versions     — install/upgrade newest for each tool

USE IN ANY NEW REPO / ANY AGENT:
  Drop this doc in, tell the agent "run the setup", or just start a session —
  the Session Bootstrap re-detects state and activates the flow. One doc, all models.

PHASE 17 RESULTS: [X/Y PASS]
```
⚠ ISSUES (if any): [phase N]: [what] → [manual fix]
EXPECTED NON-FAILURES: pip blocked → uv used | graphify OOM → --no-cluster |
  semble no index cmd → warmup search | MCP subcommand differs → adjust per README |
  agent config path N/A on this host → skipped (configs for other agents still written)
━━━ END ━━━

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
ACKNOWLEDGMENTS
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

Synora builds on excellent open-source tools. Full credits: [README.md — Special Thanks](README.md#special-thanks)

  • codebase-memory-mcp  → https://github.com/DeusData/codebase-memory-mcp
  • graphify             → https://github.com/safishamsi/graphify
  • semble               → https://github.com/MinishLab/semble
  • headroom             → https://github.com/chopratejas/headroom
  • rtk                  → https://github.com/rtk-ai/rtk
  • agent-browser        → https://github.com/vercel-labs/agent-browser
  • prompt-master        → https://github.com/nidhinjs/prompt-master
  • ponytail             → https://github.com/DietrichGebert/ponytail
  • caveman ultra        → https://github.com/JuliusBrussee/caveman
  • grill-me             → https://github.com/bradford-marais/grill-me
                         (also https://github.com/mattpocock/skills)
  • pre-mortem           → https://github.com/AndyShaman/premortem
