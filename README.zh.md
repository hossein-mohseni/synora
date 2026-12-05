<div align="center">

<img src="assets/logo.png" alt="Synora" width="300" />

<br />

[English](README.md) · **中文** · [فارسی](README.fa.md) · [العربية](README.ar.md)

[![License](https://img.shields.io/badge/License-Apache%202.0-blue.svg)](LICENSE)
[![Release](https://img.shields.io/badge/release-v4.2.1-green.svg)](https://github.com/hossein-mohseni/synora/releases/tag/v4.2.1)
[![Stack](https://img.shields.io/badge/stack-4.2-orange.svg)](INSTALL.md)

<br /><br />

<h3>
  <img src="assets/icon-48.png" alt="" width="28" height="28" style="vertical-align: middle;" />
  &nbsp;Synora
</h3>

<em>面向编程代理的 AI 优化技术栈。更快上下文、更少 Token、更智能工作流。</em>

</div>

## Synora 是什么？

Synora 是一个命令行安装器，为你的 AI 编程代理（Cursor、Claude Code、Codex、Gemini CLI、Copilot、Antigravity、Windsurf、Cline）配置一套共用的工具和一致的工作方式。

- **工具**：为代理提供低成本、准确的上下文 — 代码知识图谱、语义搜索、更精简的命令输出，以及用于 UI 检查的真实浏览器。
- **规则**：告诉代理怎么做事 — 先理解需求、先给出方案、复用已有代码、只写最少的代码、回答简短、完成前先验证。
- **Hooks**（Claude Code）：强制执行这些规则，而不只是提出要求。

一条命令完成安装，`synora upgrade` 保持最新，重复运行始终安全。

## 快速开始

```bash
uvx --from git+https://github.com/hossein-mohseni/synora@v4.2.1 synora bootstrap
```

在项目目录中运行（或用 `--path <项目>` 指定）。它会：

1. 检测已安装的代理 CLI，让你选择要使用的代理。
2. 安装工具（codebase-memory-mcp、graphify、semble、rtk、agent-browser）并为代码建立索引。
3. 在代理的 MCP 配置中注册 MCP 服务。
4. 写入各代理读取的规则文件（见[支持的代理](#支持的代理)）。
5. 把安装记录写入 `.ai-stack/manifest.json`，并运行 `synora verify`。

完成后，**重新加载代理的 MCP 面板**（Cursor：Settings → MCP，Claude Code：`/mcp`），新服务才会出现。

需要 [uv](https://docs.astral.sh/uv/) 与 Python 3.10+；agent-browser 与 Claude Code hooks 还需要 Node.js 18+。

### 命令

| 命令 | 作用 |
|------|------|
| `synora bootstrap` | 安装工具并配置代理 |
| `synora upgrade` | 把工具升级到最新版本并刷新配置 |
| `synora verify` | 检查工具、MCP 服务、规则与 manifest |
| `synora detect` | 列出本机上的代理 CLI |
| `synora mcp-health` | 启动每个 MCP 服务并执行 initialize 握手 |
| `synora skills-check` | 检查规则/策略文件是否完整 |
| `synora claude-init` | 只（重新）写入 Claude Code 的 `.claude/` 目录 |

`bootstrap` 常用参数：

```bash
synora bootstrap --agents cursor,claude-code   # 跳过选择器；id 见下表，"all" = 所有已检测到的代理
synora bootstrap --no-interactive              # CI / 脚本
synora bootstrap --skip-tools                  # 只写配置，不安装工具
synora bootstrap --dry-run                     # 只显示计划，不写入
synora bootstrap --globals                     # 同时为所选代理写入用户级说明（~/.claude、~/.codex、~/.gemini）
```

想让代理代劳？在代理中打开 [INSTALL.md](INSTALL.md)，说：**“按 INSTALL.md 引导此工作区。”** 它执行相同的步骤，之后的会话读取 manifest 而不重装。

## 支持的代理

选择你使用的代理，Synora 会写入各自读取的文件。`--agents` 接受的就是下表中的 id。

| 代理（id） | 规则 / 策略 | MCP 服务 |
|------------|-------------|----------|
| Cursor（`cursor`） | `.cursor/rules/*.mdc` | `.cursor/mcp.json` |
| Claude Code（`claude-code`） | `CLAUDE.md` + `.claude/` | `.mcp.json` |
| Codex CLI（`codex`） | `AGENTS.md` | `~/.codex/config.toml` |
| Gemini CLI（`gemini`） | `GEMINI.md` | `.gemini/settings.json` |
| GitHub Copilot（`copilot`） | `.github/copilot-instructions.md` | `.vscode/mcp.json` |
| Antigravity（`antigravity`） | `AGENTS.md` | `.ai-stack/mcp.antigravity.json` |
| Windsurf（`windsurf`） | `.windsurf/rules/*.md` | `~/.codeium/windsurf/mcp_config.json` |
| Cline / Roo（`cline`） | `.clinerules` | — |

说明：

- 以 `~` 开头的是用户级文件，因为该代理没有项目级 MCP 配置。
- MCP 服务按名称合并进已有文件，你自己添加的服务会保留。
- 每个项目还会得到 `.ai-stack/manifest.json`、`ai-stack-orchestrator.js`，以及少量 `.gitignore` / `.sembleignore` / `.env.example` 条目。
- 之后要增加代理，用新的列表再次运行 `bootstrap --agents`。

## 工作原理

### 安装流程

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

重复运行是安全的：受管块（`AI-STACK v4` 标记）原地替换，MCP 条目按名称合并，所以再次运行是更新而不是重复。

### 代理如何配合 Synora 工作（Prompt Master）

每个请求都经过同一个生命周期：

```mermaid
flowchart LR
  received --> classified --> investigating --> refined --> previewed --> executing --> validating --> completed
  classified -. "trivial (--light)" .-> executing
  previewed -. "complex only" .-> grill["Grill Me"]
  executing -. "UI task" .-> browser["agent-browser"]
  validating --> premortem["final Pre-mortem: Critical/High block"] --> completed
```

1. **分类**：请求类型、复杂度、风险，以及是否涉及 UI。
2. **调查**：用下面的工具了解代码库，并寻找可复用的现有代码。
3. **提炼**：把请求整理成精确的提示词并**预览**方案。
4. **执行**：请求清晰时代理自动继续；遇到实质性歧义会提问，破坏性操作前会暂停等待批准。
5. **验证**：运行项目的测试、lint、类型检查与构建；UI 工作用 agent-browser。
6. **Pre-mortem**：结尾一次：Critical/High 风险阻止完成，Medium 记录，Informational 仅报告。

Grill Me（逐个提问的方案审查）仅用于复杂任务。UI 用 [agent-browser](https://github.com/vercel-labs/agent-browser) 测试；它无法检查的部分会生成 `.synora/manual-tests/` 中的手动测试文档，状态为 `Status: PENDING`，待处理不等于完成。

在 Claude Code 上，这些步骤由 hooks 强制执行；在其他代理上则是代理遵循的规则。

## 工具集

| 工具 | 类型 | 用途 |
|------|------|------|
| [codebase-memory-mcp](https://github.com/DeusData/codebase-memory-mcp) | MCP 服务 | 持久化代码知识图谱：“谁调用了 X”、架构、死代码 |
| [graphify](https://github.com/safishamsi/graphify) | CLI + MCP | 按目录构建、可供代理查询的知识图谱 |
| [semble](https://github.com/MinishLab/semble) | MCP 服务 | 语义代码搜索，直接返回所需代码片段 |
| [rtk](https://github.com/rtk-ai/rtk) | CLI | 在命令输出到达代理之前压缩冗余内容 |
| [agent-browser](https://github.com/vercel-labs/agent-browser) | CLI | 用于 UI 测试的真实浏览器自动化 |
| [prompt-master](https://github.com/nidhinjs/prompt-master) | 规则 | 上述请求生命周期的基础 |
| [ponytail](https://github.com/DietrichGebert/ponytail) | 规则 | 最少代码习惯：先复用，只写必要的 |
| [caveman ultra](https://github.com/JuliusBrussee/caveman) | 规则 | 简短直接的回答 |
| [grill-me](https://github.com/bradford-marais/grill-me) | 规则 | 逐个提问来检验方案 |
| [pre-mortem](https://github.com/AndyShaman/premortem) | 规则 | 完成前先问“这会怎么失败？” |

代理在任务需要时才使用这些上下文工具，并非每个请求都运行。见[特别鸣谢](#特别鸣谢)。

## 升级

```bash
synora upgrade
```

对已安装的每个工具，`synora upgrade` 会把已装版本与上游最新版本比较，升级落后的，并修复无法启动的（例如损坏的 `uv tool` 环境）。随后为你选择的代理刷新 MCP 注册与规则，并把新版本写入 manifest。

| 工具 | 最新版本来源 | 升级方式 |
|------|--------------|----------|
| codebase-memory-mcp | GitHub releases、PyPI | `uv tool upgrade`（或重装）；原生二进制用其 `install.sh` |
| graphify | PyPI（`graphifyy`） | `uv tool upgrade` |
| semble | PyPI | `uv tool upgrade` |
| rtk | GitHub releases | cargo 安装的用 `cargo install`，否则 `install.sh` 或 npm |
| agent-browser | npm | `agent-browser upgrade`，然后 `agent-browser install` |

```bash
synora upgrade --check            # 只报告；有过期或损坏项时退出码为 1
synora upgrade --install-missing  # 同时安装尚未安装的工具
synora upgrade --skip-configs     # 升级工具，不动代理文件
```

网络不可用时最新版本显示为 `?`，该工具保持原样。Synora 自身不会自动更新：有新标签时，`upgrade` 会打印运行它所需的 `uvx` 命令。

## Claude Code 集成

选择 `claude-code` 会安装 `.claude/`，包含 7 类事件的 hooks、规则、六个子代理和五个技能。

- **生命周期关卡**：任务进入 `executing` 之前，编辑和会改变状态的 shell 命令会被拦截；破坏性和远程命令（如 `git push`）需要批准；旧版浏览器测试框架会被拒绝。
- **按角色指定模型**：architect 与 reviewer 用 Opus，implementer、investigator、ui-tester 用 Sonnet，机械性修改用 Haiku。互相独立的工作并行，有依赖的按顺序。
- **子代理遵循同样的规则**（每个子代理启动时注入一份简短的策略摘要）。
- **完成前要有证据**：测试、lint、类型、构建与 UI 检查通过 `task.mjs gate` 运行并记录；最后一次运行之后的修改会让证据失效。
- **GitHub 账号检查**：在 `.claude/synora.config.json` 设置 `requiredGithubAccount`，若登录的是别的账号，`git push` 会要求确认。
- **变更靠检测而非自报**：任务开始时记录工作区基线，并在每次决策时对比（git status 与 HEAD；非 git 目录用文件哈希）。通过 Bash、Python 等任何工具所做的修改，与 Edit 工具一样需要通过关卡；任务开始前已有的改动不会算在该任务头上。无法验证变更时，会修改代码的任务仍然要求关卡。
- **UI 关卡 = 真实的 agent-browser 运行**：运行 `gate ui` 时会记录每次 `agent-browser` 调用（参数、退出码、截图路径与哈希）。只有 agent-browser 真正运行并成功，执行了 `open`、`snapshot` 和至少一次断言，且由 agent-browser 拍摄了有效且未被改动的截图，关卡才会通过。注释、手工制作的 PNG、其他任务的截图都不算证据。agent-browser 不可用时关卡保持**未解决**并生成手动测试文档，不会回退到 Playwright。
- **按任务隔离的状态**：每个任务有独立目录 `.claude/state/tasks/<id>/`，每个会话有独立指针；新任务或第二个会话不会覆盖未完成的证据。`task.mjs list` / `adopt` / `archive`（只移动，不删除）。v4.2.0 的共享状态首次使用时复制而不是删除。
- **模型识别**：仅精确匹配别名与 id；`opusplan` 视为混合模式（仅规划模式使用 Opus，执行时是 Sonnet），并提示升级到 Opus 的 `synora-architect`；未知或缺失的模型信息会给出可见提示。
- **失败策略**：三个强制事件（`UserPromptSubmit`、`PreToolUse`、`Stop`）无法评估时**默认拒绝**（包括引擎加载失败），并给出恢复方法；诊断类事件失败时放行。绕过只能由你授权：`! node .claude/synora/task.mjs override --reason "…"`（仅限当前任务，写入每份报告）或在你自己的 shell 中设置 `SYNORA_HOOK_FAILURE=allow`。
- **合并守卫（CI）**：`merge-guard.yml` 在每次推送以及每次提交/撤销评审时运行。审批人和必需检查取自**基础分支**的 `.github/synora-approvers.json`。必需的 CI 检查必须在 PR 的 head 提交上成功；涉及手动测试或用户处置时，必须有授权审批人对**该 head 提交**的 GitHub 评审（Markdown 中手写的 `Status: APPROVED` 不够；过期、被撤销或针对其他提交的批准会被忽略）；存在未解决的 Critical/High 时阻止合并。需要你在 GitHub 上自行导入 `.github/rulesets/main.json`，文件本身不会强制任何东西。已知限制：GitHub 不允许 PR 作者批准自己的 PR，单人维护时需要第二位审批人。

关卡命令写在 `.claude/synora.config.json` 中；Synora 只创建一次，不会覆盖。错误会写入 `.claude/state/hook-errors.log`，`task.mjs doctor` 可检查状态。局限：能不受限制使用 shell 的代理仍可伪造本地磁盘上的内容；CI 守卫、ruleset 与人工评审才是最后防线。两个会话共用同一工作区会看到彼此的改动（请为每个会话使用 `git worktree`）。

## 其他安装方式

```bash
# 克隆后，在代理中打开 INSTALL.md
git clone git@github-hossein:hossein-mohseni/synora.git

# 或只获取固定版本的 INSTALL.md
curl -fsSL https://raw.githubusercontent.com/hossein-mohseni/synora/v4.2.1/INSTALL.md -o INSTALL.md
```

## 版本

Git 标签遵循 semver，并对应 `.ai-stack/manifest.json` 中的技术栈版本。

| 仓库标签 | 技术栈 | 要点 |
|----------|--------|------|
| `v4.2.1` | `4.2` | 加固：与工具无关的变更检测、shell 白名单、真实 agent-browser 运行记录、按任务隔离的状态、可信的合并审批 |
| `v4.2.0` | `4.2` | 按代理安装、`synora upgrade`、请求生命周期、Claude Code hooks；移除上下文压缩工具 |
| `v4.1.3` | `4.1` | MCP 健康检查、skills-check、ponytail、完整工具链接 |
| `v4.1.2` | `4.1` | ACLI 选择器与栈打磨 |
| `v4.1.0` | `4.1` | uv CLI 自动安装 |

详见 [CHANGELOG.zh.md](CHANGELOG.zh.md)。

## 前置条件

| 要求 | 用途 |
|------|------|
| Python 3.10+ 与 **uv**（或 pipx） | 运行 `synora`；安装 codebase-memory-mcp、graphify、semble |
| **git** | 工作区发现 |
| Node.js 18+ 与 npm | agent-browser、rtk 的 npm 安装方式、Claude Code hooks |

`$HOME/.local/bin` 会加入子进程的 PATH；若 `~/.bashrc` / `~/.zshrc` 存在，也会写入其中。

## 故障排除

| 问题 | 处理 |
|------|------|
| 某工具显示 `broken` | 运行 `synora upgrade`；它会重装损坏的 `uv tool` 环境 |
| 代理里看不到 MCP 服务 | 重新加载代理的 MCP 面板；运行 `synora mcp-health` |
| 找不到工具 | 确保 `$HOME/.local/bin` 在 PATH 中，并重启终端 |
| 代理每次会话都重装 | `.ai-stack/manifest.json` 中须为 `"version": "4.2"` |
| 大仓库 graphify 内存不足 | 安装器会自动改用 `--no-cluster` 重试 |
| semble 没有 `index` 命令 | 用 `semble search . --top-k 1` 预热 |
| 系统 Python 禁止 pip | 安装器依次尝试 `uv`、`pipx`、`pip --break-system-packages` |

## 常见问题

**重复运行 bootstrap 安全吗？**
安全。受管块原地替换，MCP 条目按名称合并，不会产生重复。

**同一仓库能用多个代理吗？**
可以：`--agents cursor,claude-code`。工具只安装一次，每个代理有各自的文件。

**之后如何增加或更换代理？**
用新的列表再次运行 `synora bootstrap --agents <新列表>`。之前写入的文件不会被删除。

**如何升级？**
`synora upgrade`。要换到更新的 Synora 版本，用 `uvx --from git+https://github.com/hossein-mohseni/synora@<标签> synora upgrade` 运行。

**从 4.1 升级过来？**
上下文压缩工具已移除，Synora 管理的文件中相关 MCP 条目会被清理。代理文件现在只为你选择的代理写入，不再生成 `.ai-stack/rules` 与 `.github/instructions`。运行一次 `synora bootstrap --agents <ids>` 即可。

**必须安装所有工具吗？**
codebase-memory 与 semble 是核心。rtk 可选；没有它时命令只是不经过滤直接运行。

## 项目结构

```
synora/
├── INSTALL.md            可由代理执行的引导流程
├── pyproject.toml        Python 包（synora CLI）
├── synora/               CLI：bootstrap、verify、upgrade、各代理文件映射（surfaces.py）
│   └── payload/claude/   复制到 .claude/ 的内容（hooks、规则、子代理、技能）
├── tests/                单元测试与 agent-browser UI 检查
├── .github/              CI、merge-guard 工作流、ruleset 与 CODEOWNERS
├── README*.md、CHANGELOG*.md
└── LICENSE
```

在你自己的项目中，Synora 会添加 `.ai-stack/`（manifest、缓存）以及[支持的代理](#支持的代理)中列出的文件。

## 特别鸣谢

Synora 编排了优秀的开源工具，感谢以下项目维护者与社区：

| 项目 | 仓库 | 在 Synora 中的作用 |
|------|------|-------------------|
| codebase-memory-mcp | [DeusData/codebase-memory-mcp](https://github.com/DeusData/codebase-memory-mcp) | 持久化知识图谱 MCP 服务 |
| graphify | [safishamsi/graphify](https://github.com/safishamsi/graphify) | 领域知识图谱 |
| semble | [MinishLab/semble](https://github.com/MinishLab/semble) | MCP 语义代码搜索 |
| rtk | [rtk-ai/rtk](https://github.com/rtk-ai/rtk) | CLI Token 削减代理 |
| agent-browser | [vercel-labs/agent-browser](https://github.com/vercel-labs/agent-browser) | UI 浏览器自动化 |
| prompt-master | [nidhinjs/prompt-master](https://github.com/nidhinjs/prompt-master) | 任务模式分类灵感 |
| ponytail | [DietrichGebert/ponytail](https://github.com/DietrichGebert/ponytail) | 懒惰高级工程师最小代码（始终开启） |
| caveman | [JuliusBrussee/caveman](https://github.com/JuliusBrussee/caveman) | 极简输出 / caveman ultra |
| grill-me | [bradford-marais/grill-me](https://github.com/bradford-marais/grill-me) | 计划压力测试 |
| pre-mortem | [AndyShaman/premortem](https://github.com/AndyShaman/premortem) | 失败优先风险分析 |

另见：[mattpocock/skills](https://github.com/mattpocock/skills)（grill-me 技能族）。

若您是上述项目维护者且需调整署名，请提交 issue — 感谢您让 Synora 成为可能。

## 许可证

[Apache License 2.0](LICENSE)
