<div align="center">

<img src="assets/logo.png" alt="Synora" width="300" />

<br />

[English](README.md) · **中文** · [فارسی](README.fa.md) · [العربية](README.ar.md)

[![License](https://img.shields.io/badge/License-Apache%202.0-blue.svg)](LICENSE)
[![Release](https://img.shields.io/badge/release-v4.2.0-green.svg)](https://github.com/hossein-mohseni/synora/releases/tag/v4.2.0)
[![Stack](https://img.shields.io/badge/stack-4.2-orange.svg)](INSTALL.md)

<br /><br />

<h3>
  <img src="assets/icon-48.png" alt="" width="28" height="28" style="vertical-align: middle;" />
  &nbsp;Synora
</h3>

<em>面向编程代理的 AI 优化技术栈。更快上下文、更少 Token、更智能工作流。</em>

</div>

## Synora 是什么？

Synora 是一个**与模型无关、幂等**的 AI 编程代理优化层。它一次性安装技术栈工具（持久化代码记忆、语义搜索、知识图谱、Token 削减、浏览器测试），并且**只为你选择的代理写入文件** — Cursor、Claude Code、Codex、Gemini、Copilot、Antigravity、Windsurf 或 Cline；不会为你不用的代理写任何内容。其上有强制的请求生命周期（Prompt Master）、基于证据的质量关卡，在 Claude Code 上还有 hook 强制的编排。

## 快速入门

### 自动安装（uv）— 终端用户推荐

```bash
uvx --from git+https://github.com/hossein-mohseni/synora@v4.2.0 synora bootstrap
```

自动检测本机的 AI 代理并让你选择。**只有所选代理会获得文件与配置**，其余不受影响；可用 `--agents cursor,claude-code`（任一受支持 id，或 `all` = 所有已检测到的代理）跳过选择器。未选择任何代理时只安装工具。升级技术栈请用 `synora upgrade`。

```bash
uvx --from git+https://github.com/hossein-mohseni/synora@v4.2.0 synora detect
uvx --from git+https://github.com/hossein-mohseni/synora@v4.2.0 synora verify
```

需要 [uv](https://docs.astral.sh/uv/) 和 Python 3.10+。

### 手动安装（代理引导）

1. 在 AI 代理中打开 [INSTALL.md](INSTALL.md)。
2. 说：**「Follow INSTALL.md and bootstrap this workspace.」**
3. 代理一次性执行阶段 A–18。
4. 之后每次会话从 manifest **激活**流水线，无需重装。

## 工作原理

Synora 有两条流程：**引导安装**（每个项目一次）与**请求生命周期**（每次请求）。

### 引导安装流程

```mermaid
flowchart TB
  start["synora bootstrap"] --> detect["Detect agents on device"]
  detect --> pick["Pick agents (or --agents)"]
  pick --> p2["Phase 2: scaffold (no agent dirs)"]
  p2 --> p37["Phase 3-7: codebase-memory-mcp, graphify, semble, rtk, agent-browser"]
  p37 --> p9["Phase 9: MCP into the selected agents' configs only"]
  p9 --> p10["Phase 10-12: policy / rules for the selected agents only"]
  p10 --> p13["Phase 13-14: orchestrator"]
  p13 --> p18["Phase 18: manifest.json"]
```

### 请求生命周期（Prompt Master）

```mermaid
flowchart LR
  received --> classified --> investigating --> refined --> previewed --> executing --> validating --> completed
  classified -. "trivial (--light)" .-> executing
  previewed -. "complex only" .-> grill["Grill Me"]
  executing -. "UI task" .-> browser["agent-browser"]
  validating --> premortem["final Pre-mortem: Critical/High block"] --> completed
```

- **Prompt Master** 对每个请求分类、调查、提炼为提示词并展示预览，然后才执行。请求清晰时自动继续，存在实质歧义时提问，破坏性操作需批准。在 Claude Code 上由 hooks 强制执行，其他代理则作为规则遵循。
- **上下文工具**（codebase-memory、graphify、semble、rtk）按需使用，不再是常开流水线。
- **Grill Me** 仅用于复杂任务；**Pre-mortem** 在结尾运行一次，Critical/High 阻止完成，Medium 记录，Informational 仅报告。
- **UI 测试**只用 [agent-browser](https://github.com/vercel-labs/agent-browser)，不用 Playwright，无静默回退；无法检查的部分生成手动测试文档（`Status: PENDING` 不算完成）。

## 技术栈内容

| 工具 | 类型 | 用途 |
|------|------|------|
| [codebase-memory-mcp](https://github.com/DeusData/codebase-memory-mcp) | MCP 服务 | 持久化知识图谱，相比 grep/read 约减少 120× Token |
| [graphify](https://github.com/safishamsi/graphify) | CLI | 每个源码根的领域知识图谱 |
| [semble](https://github.com/MinishLab/semble) | MCP 服务 | 语义代码搜索（约减少 98% Token） |
| [rtk](https://github.com/rtk-ai/rtk) | CLI | Token 削减代理（节省 60–90%） |
| [agent-browser](https://github.com/vercel-labs/agent-browser) | CLI | 真实浏览器自动化 |
| [prompt-master](https://github.com/nidhinjs/prompt-master) | 行为规则 | 执行前任务分类（9 种模式） |
| [ponytail](https://github.com/DietrichGebert/ponytail) | 行为规则 | 懒惰高级工程师代码阶梯（~54% 更少代码，始终开启） |
| [caveman ultra](https://github.com/JuliusBrussee/caveman) | 行为规则 | 极简输出（约减少 65% Token） |
| [grill-me](https://github.com/bradford-marais/grill-me) | 行为规则 | 计划压力测试（每次一问） |
| [pre-mortem](https://github.com/AndyShaman/premortem) | 行为规则 | 失败优先风险分析（老虎 / 大象） |

行为规则写入各所选代理自己的规则/策略文件。Synora 改编上游技能 — 见 [特别鸣谢](#特别鸣谢)。

## 按代理安装

每个代理**只**获得下列文件，不会多写（`synora/surfaces.py` 为唯一真相源）：

| 代理 | 策略 / 规则 | MCP 服务 |
|------|-------------|----------|
| Cursor | `.cursor/rules/*.mdc` | `.cursor/mcp.json` |
| Claude Code | `CLAUDE.md` + `.claude/` | `.mcp.json` |
| Codex CLI | `AGENTS.md` | `~/.codex/config.toml` |
| Gemini CLI | `GEMINI.md` | `.gemini/settings.json` |
| GitHub Copilot | `.github/copilot-instructions.md` | `.vscode/mcp.json` |
| Antigravity | `AGENTS.md` | `.ai-stack/mcp.antigravity.json` |
| Windsurf | `.windsurf/rules/*.md` | `~/.codeium/windsurf/mcp_config.json` |
| Cline / Roo | `.clinerules` | — |

始终写入（与代理无关）：`.ai-stack/manifest.json`、`ai-stack-orchestrator.js`，以及 `.gitignore` / `.sembleignore` / `.env.example` 条目。

```bash
synora bootstrap --agents cursor
synora bootstrap --agents cursor,claude-code
```

- MCP 服务（`codebase-memory`、`semble`、`graphify`）按键合并到这些配置中，保留你自己的其他服务。
- 更换选择后重新运行不会删除先前写入的文件。
- `--globals` 仅为所选代理写入用户级指针。

## 升级技术栈

```bash
synora upgrade                     # detect -> upstream -> upgrade/repair -> re-sync selected agents
synora upgrade --check             # report only; exit 1 if outdated/broken
synora upgrade --install-missing
synora upgrade --skip-configs
```

- 只处理已安装的工具；在 `PATH` 上但无法使用的工具（例如损坏的 `uv tool` 环境）标记为 **broken** 并重装修复。
- 离线或被限流时上游显示 `?`，该工具保持不变，不会崩溃。
- 随后仅为**所选代理**刷新 MCP 注册与策略/规则，并把工具版本写入 manifest。
- Synora 自身版本与 Git 标签比较并给出 `uvx` 命令，不会自我替换。
- 版本来源：codebase-memory-mcp（GitHub/PyPI）、graphify 与 semble（PyPI）、rtk（GitHub）、agent-browser（npm）。

## Claude Code：强制编排

`synora bootstrap --agents claude-code`（或 `synora claude-init`）会安装 `.claude/`：7 类事件 hooks、规则、6 个子代理、5 个技能。

- **Hooks 强制生命周期：** 进入 `executing` 前拒绝编辑与会改动的 shell 命令；破坏性命令与 `git push` 先询问；拒绝旧版浏览器框架。
- **每个代理显式指定模型：** architect/reviewer 用 Opus，implementer/investigator/ui-tester 用 Sonnet，mechanic 用 Haiku；不使用 `opusplan`。
- **所有子代理继承策略**（通过 `SubagentStart` 摘要注入）。
- **完成需要证据：** 测试/lint/类型/构建/UI 关卡经 `task.mjs gate` 运行并记录；最后一次运行之后的编辑会使证据过期。
- **GitHub 账号守卫：** 在 `.claude/synora.config.json` 设置 `requiredGithubAccount`，账号不符时 `git push` 会询问。
- Hooks 内部出错时**失败放行**（记录到 `.claude/state/hook-errors.log`）。

在 `.claude/synora.config.json` 中配置关卡命令；Synora 不会覆盖它。

## 高级安装选项

**克隆后引导**（团队推荐）：

```bash
git clone git@github-hossein:hossein-mohseni/synora.git
cd synora
# 在代理中打开 INSTALL.md 并引导
```

**不克隆仅获取 INSTALL.md**（锁定发布版本）：

```bash
curl -fsSL https://raw.githubusercontent.com/hossein-mohseni/synora/v4.2.0/INSTALL.md -o INSTALL.md
```

然后在代理中打开 `INSTALL.md` 并引导。

## 版本与发布

Synora 使用与 `.ai-stack/manifest.json` 内**技术栈版本**对齐的**语义化 Git 标签**。

| 仓库标签 | 技术栈版本 | 含义 |
|----------|------------|------|
| `v4.2.0` | `4.2` | 当前 — 按代理范围安装、`synora upgrade`、Prompt Master 生命周期、Claude hook 强制；移除上下文压缩工具 |
| `v4.1.3` | `4.1` | MCP 健康检查、skills-check、ponytail、完整工具链接 |
| `v4.1.2` | `4.1` | ACLI 选择器与栈打磨 |
| `v4.1.0` | `4.1` | uv CLI 自动安装 |
| `v4.0.0` | `4.0` | 首次公开文档与安装器 |

- **仓库版本**（`v4.2.0`）— 克隆、curl 或 `uvx` 所用。
- **技术栈版本**（manifest 中 `4.2`）— 会话引导时安装器检查项。
- **托管块标记**（`AI-STACK v4`）— 配置文件中的幂等更新区域。

发布历史见 [CHANGELOG.zh.md](CHANGELOG.zh.md)。

## 前置条件

| 要求 | 用于 |
|------|------|
| **git** | 克隆、manifest、工作区发现 |
| **Node.js 18+** 与 **npm** | rtk、agent-browser |
| **Python 3.10+** | codebase-memory-mcp、graphify、semble |
| **uv**（推荐）或 **pipx** | Python 工具安装（`uv tool install`） |

Synora 自动将 `$HOME/.local/bin` 加入 PATH（bash/zsh）。

## 验证安装

引导后确认：

```bash
cat .ai-stack/manifest.json | grep '"version"'
codebase-memory-mcp --version
graphify --version
semble --version 2>/dev/null || which semble
rtk --version
agent-browser --version
synora verify
```

[INSTALL.md](INSTALL.md) 阶段 17 会自动运行完整验证清单。

## 故障排除

| 问题 | 处理 |
|------|------|
| 每次会话都重装 | 检查 `.ai-stack/manifest.json` — `"version"` 须为 `"4.2"` |
| MCP 服务重复 | 重新引导；安装器按键合并（覆盖，不重复） |
| 大仓库 graphify 内存不足 | 安装器自动回退 `--no-cluster` |
| semble 无 `index` 命令 | 用 `semble search . --top-k 1` 预热（0.3.x） |
| 工具不在 PATH | 确保 `$HOME/.local/bin` 在 shell 配置中；重启终端 |
| MCP 子命令不同 | 按上游 README 调整；就地更新托管块 |
| 系统 Python 禁止 pip | 安装器尝试 `uv` → `pipx` → `pip --break-system-packages` |

## 常见问题

**重复运行 INSTALL.md 安全吗？**  
安全。Synora 幂等 — manifest 检查、托管块替换、MCP 按键合并防止重复。

**同一仓库可用多个代理吗？**  
可以。选择多个代理（`--agents cursor,claude-code`），各自获得自己的文件与 MCP 配置，共享工具只安装一次；未选择的代理不会被触碰。

**如何升级工具？**  
运行 `synora upgrade`（见“升级技术栈”）。

**需要安装全部工具吗？**  
rtk 缺失时回退为普通命令。MCP 服务 codebase-memory 与 semble 是核心。

## 项目结构

```
synora/
├── README.md / README.zh.md / README.fa.md / README.ar.md
├── INSTALL.md
├── CHANGELOG.md / CHANGELOG.zh.md / …
├── LICENSE
└── .ai-stack/         ← 安装后创建
```

引导后仅创建所选代理的文件（见“按代理安装”）。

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
