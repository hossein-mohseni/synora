<div align="center">

[English](README.md) · **中文** · [فارسی](README.fa.md) · [العربية](README.ar.md)

[![License](https://img.shields.io/badge/License-Apache%202.0-blue.svg)](LICENSE)
[![Release](https://img.shields.io/badge/release-v4.1.0-green.svg)](https://github.com/hossein-mohseni/synora/releases/tag/v4.1.0)
[![Stack](https://img.shields.io/badge/stack-4.1-orange.svg)](INSTALL.md)

</div>

# Synora

> 面向编程代理的 AI 优化技术栈。更快上下文、更少 Token、更智能工作流。

## Synora 是什么？

Synora 是一个**与模型无关、幂等**的 AI 编程代理优化层。将 [INSTALL.md](INSTALL.md) 放入任意项目，让代理按文档执行，即可引导完整流水线：持久化代码记忆、语义搜索、知识图谱、上下文压缩、Token 削减与行为规则 — 通过单一 `AGENTS.md` 真相源，一次配置**所有**受支持代理。

## 快速入门

### 自动安装（uv）— 终端用户推荐

```bash
uvx --from git+https://github.com/hossein-mohseni/synora@v4.1.0 synora bootstrap
```

自动检测 AI 代理、安装工具、为所有受支持代理写入配置，并创建 manifest（技术栈 4.1）。

```bash
uvx --from git+https://github.com/hossein-mohseni/synora@v4.1.0 synora detect
uvx --from git+https://github.com/hossein-mohseni/synora@v4.1.0 synora verify
```

需要 [uv](https://docs.astral.sh/uv/) 和 Python 3.10+。

### 手动安装（代理引导）

1. 在 AI 代理中打开 [INSTALL.md](INSTALL.md)。
2. 说：**「Follow INSTALL.md and bootstrap this workspace.」**
3. 代理一次性执行阶段 A–18。
4. 之后每次会话从 manifest **激活**流水线，无需重装。

## 技术栈流水线

```mermaid
flowchart LR
  subgraph bootstrap [SessionBootstrap]
    Manifest[".ai-stack/manifest.json"]
    InstallDoc["INSTALL.md"]
  end
  subgraph tools [Tools]
    CBM["codebase-memory-mcp"]
    Graphify["graphify"]
    Semble["semble"]
    RTK["rtk"]
    Headroom["headroom"]
    Browser["agent-browser"]
  end
  subgraph config [GeneratedConfig]
    AgentsMD["AGENTS.md"]
    MCP["MCP configs"]
  end
  InstallDoc --> Manifest
  InstallDoc --> tools
  InstallDoc --> config
  Manifest -->|"version 4.0"| AgentsMD
  AgentsMD --> CBM --> Graphify --> Semble --> RTK --> Headroom
```

**每次请求的运行顺序：** codebase-memory-mcp → graphify → semble → rtk → headroom → prompt-master → caveman ultra → 执行（UI 任务用 agent-browser；决策前 grill-me；之后 pre-mortem）。

## 技术栈内容

| 工具 | 类型 | 用途 |
|------|------|------|
| [codebase-memory-mcp](https://github.com/DeusData/codebase-memory-mcp) | MCP 服务 | 持久化知识图谱，相比 grep/read 约减少 120× Token |
| [graphify](https://github.com/safishamsi/graphify) | CLI | 每个源码根的领域知识图谱 |
| [semble](https://github.com/MinishLab/semble) | MCP 服务 | 语义代码搜索（约减少 98% Token） |
| [headroom](https://github.com/chopratejas/headroom) | npm | 上下文压缩（60–95%） |
| [rtk](https://github.com/rtk-ai/rtk) | CLI | Token 削减代理（节省 60–90%） |
| [agent-browser](https://github.com/vercel-labs/agent-browser) | CLI | 真实浏览器自动化 |
| prompt-master | 行为规则 | 执行前任务分类（9 种模式） |
| caveman ultra | 行为规则 | 极简输出（约减少 65% Token） |
| grill-me | 行为规则 | 计划压力测试（每次一问） |
| pre-mortem | 行为规则 | 失败优先风险分析 |

行为规则为 Synora 原生指令，编码于 `AGENTS.md` 与代理配置 — 非独立可安装包。

## 按代理安装

### Cursor

1. 克隆或复制本仓库到项目根（或仅添加 [INSTALL.md](INSTALL.md)）。
2. 在 Cursor 中打开项目并启动代理对话。
3. 附加或引用 [INSTALL.md](INSTALL.md)，说：*按 INSTALL.md 引导此工作区。*
4. 引导后验证：
   - `.ai-stack/manifest.json` 显示 `"version": "4.0"`
   - `AGENTS.md` 含一个 `AI-STACK v4` 托管块
   - MCP 已合并到 `~/.cursor/mcp.json`（codebase-memory + semble）
   - `.cursor/rules/*.mdc` 已从共享规则镜像

### Claude Code

1. 将 [INSTALL.md](INSTALL.md) 置于项目根。
2. 在该目录运行 Claude Code。
3. 提示：*按 INSTALL.md 引导此工作区。*
4. 引导后验证：
   - `./.mcp.json` 含 `codebase-memory` 与 `semble` 服务
   - `CLAUDE.md` 指向 `AGENTS.md`
   - `.ai-stack/manifest.json` 版本为 `4.0`

### Codex CLI（ChatGPT）

1. 将 [INSTALL.md](INSTALL.md) 置于项目根。
2. 在该目录运行 `codex`。
3. 提示：*按 INSTALL.md 引导此工作区。*
4. 引导后验证：
   - `~/.codex/config.toml` 含 `[mcp_servers.codebase-memory]` 与 `[mcp_servers.semble]`
   - `AGENTS.md` 为规范指令文件

### 其他受支持代理

| 代理 | 入口文件 | MCP 配置路径 | 说明 |
|------|----------|--------------|------|
| GitHub Copilot | `.github/copilot-instructions.md` | `.vscode/mcp.json` | 亦读取 `AGENTS.md` |
| Antigravity | `AGENTS.md` | `.ai-stack/mcp.antigravity.json` | 将 Antigravity 指向项目 MCP JSON |
| Gemini CLI | `GEMINI.md` | `~/.gemini/settings.json` | 薄指针 → `AGENTS.md` |
| Windsurf | `.windsurfrules` | — | 规则在 `.windsurf/rules/` |
| Cline / Roo | `.clinerules` | — | 薄指针 → `AGENTS.md` |

每个代理获得指向 `AGENTS.md` 的薄指针文件。更新技术栈一次 — 所有代理同步生效。

## 高级安装选项

**克隆后引导**（团队推荐）：

```bash
git clone git@github-hossein:hossein-mohseni/synora.git
cd synora
# 在代理中打开 INSTALL.md 并引导
```

**不克隆仅获取 INSTALL.md**（锁定发布版本）：

```bash
curl -fsSL https://raw.githubusercontent.com/hossein-mohseni/synora/v4.0.0/INSTALL.md -o INSTALL.md
```

然后在代理中打开 `INSTALL.md` 并引导。

## 版本与发布

Synora 使用与 `.ai-stack/manifest.json` 内**技术栈版本**对齐的**语义化 Git 标签**。

| 仓库标签 | 技术栈版本 | 含义 |
|----------|------------|------|
| `v4.0.0` | `4.0` | 当前发布 — 首次公开文档与安装器 |
| `v4.1.0` | `4.1` | 未来 — 技术栈 manifest 升级，见 [CHANGELOG](CHANGELOG.zh.md) |

- **仓库版本**（`v4.0.0`）— 克隆或 curl 所用；GitHub 打标签。
- **技术栈版本**（manifest 中 `4.0`）— 会话引导时安装器检查项。
- **托管块标记**（`AI-STACK v4`）— 配置文件中的幂等更新区域。

发布历史见 [CHANGELOG.zh.md](CHANGELOG.zh.md)。

## 前置条件

| 要求 | 用于 |
|------|------|
| **git** | 克隆、manifest、工作区发现 |
| **Node.js 18+** 与 **npm** | headroom、rtk、agent-browser |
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
grep -c 'AI-STACK v4' AGENTS.md
```

[INSTALL.md](INSTALL.md) 阶段 17 会自动运行完整验证清单。

## 故障排除

| 问题 | 处理 |
|------|------|
| 每次会话都重装 | 检查 `.ai-stack/manifest.json` — `"version"` 须为 `"4.0"` |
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
可以。一个 `AGENTS.md`、每代理薄指针、共享 MCP。引导为所有代理写入配置。

**如何从技术栈 4.0 升级到 4.1？**  
检出对应 Git 标签，在代理中重新打开 [INSTALL.md](INSTALL.md)。manifest 版本较旧时安装器就地更新。

**需要安装全部工具吗？**  
headroom 与 rtk 安装失败时回退为行为规则。MCP 服务（codebase-memory、semble）是流水线核心。

## 项目结构

```
synora/
├── README.md / README.zh.md / README.fa.md / README.ar.md
├── INSTALL.md
├── CHANGELOG.md / CHANGELOG.zh.md / …
├── LICENSE
└── .ai-stack/         ← 安装后创建
```

引导后还会创建 `AGENTS.md`、代理指针文件、MCP 配置与 `.cursor/rules/`。

## 特别鸣谢

Synora 编排了优秀的开源工具，感谢以下项目维护者与社区：

| 项目 | 仓库 | 在 Synora 中的作用 |
|------|------|-------------------|
| codebase-memory-mcp | [DeusData/codebase-memory-mcp](https://github.com/DeusData/codebase-memory-mcp) | 持久化知识图谱 MCP 服务 |
| graphify | [safishamsi/graphify](https://github.com/safishamsi/graphify) | 领域知识图谱 |
| semble | [MinishLab/semble](https://github.com/MinishLab/semble) | MCP 语义代码搜索 |
| headroom | [chopratejas/headroom](https://github.com/chopratejas/headroom) | 上下文压缩 |
| rtk | [rtk-ai/rtk](https://github.com/rtk-ai/rtk) | CLI Token 削减代理 |
| agent-browser | [vercel-labs/agent-browser](https://github.com/vercel-labs/agent-browser) | UI 浏览器自动化 |

若您是上述项目维护者且需调整署名，请提交 issue — 感谢您让 Synora 成为可能。

## 许可证

[Apache License 2.0](LICENSE)
