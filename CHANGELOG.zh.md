# 更新日志

<div align="center">

<img src="assets/icon-48.png" alt="Synora" width="40" />

<br />

[English](CHANGELOG.md) · **中文** · [فارسی](CHANGELOG.fa.md) · [العربية](CHANGELOG.ar.md)

</div>

Synora 的所有重要变更均记录于此。

格式基于 [Keep a Changelog](https://keepachangelog.com/en/1.1.0/)，
本项目遵循 [语义化版本](https://semver.org/spec/v2.0.0.html)。

## [未发布]

## [4.2.1] - 2026-12-05

### 修复

- 通过 Bash/Python/shell 修改文件可绕过完成关卡：现在以任务开始时的基线对比工作区（git 或文件哈希）来检测变更，与所用工具无关；任务开始前已有的改动不计入该任务；删除、重命名、生成文件都会计入；无法验证时关卡仍然必需
- 命令豁免曾用 `/task\.mjs|agent-browser/` 做子串匹配：改为分词器加逐段白名单；`executing` 之前只允许只读命令，`task.mjs` 按解析后的路径识别，`agent-browser` 按裸可执行文件名识别
- UI 关卡证据可用一行注释和一张 PNG 伪造：`gate ui` 现在记录真实的 `agent-browser` 调用（退出码、截图路径/哈希/时间），要求本次运行中有 open、snapshot、断言和由 agent-browser 拍摄的有效且未改动的截图，并把证据绑定到任务与运行
- agent-browser 不可用时 UI 关卡保持未解决并生成手动测试文档，不做任何回退
- UI 工作可能跳过 UI 关卡：category、是否改变仓库状态、是否改变 UI、是否需要 UI 验证现已分离；UI 文件一律需要 `ui` 关卡
- 新提示会删除上一个任务的证据，且各会话共用一个状态目录：状态现按任务和会话隔离，未完成任务被标记为 superseded 而不是被覆盖；旧状态只复制不删除
- `opusplan` 曾被按子串当作 Opus：现仅精确匹配别名/id，`opusplan` 报告为混合模式，未知/缺失的元数据给出可见提示
- 并发的 `premortem add` 可能丢失记录：读-改-写现已加锁
- 加载失败的 hook 会以非零退出（属于非阻塞错误）：`hook.mjs` 现为启动器，`UserPromptSubmit`、`PreToolUse`、`Stop` 默认拒绝；状态目录不可写时拒绝修改

### 新增

- 按任务隔离的状态，以及 `task.mjs list|adopt|archive|model|doctor|override`；仅用户授权的 `waive` 与 `override` 会写入每份报告
- 合并守卫验证：授权审批人对确切 head 提交的 GitHub 评审、该提交上必需的 CI check run、未解决的 Critical/High pre-mortem；`merge-guard.yml` 在评审事件上重新运行，策略取自基础分支（`.github/synora-approvers.json`）
- 回归测试：变更检测、shell 策略、UI 关卡、分类、状态、模型、失败策略、合并守卫、工作流一致性

### 变更

- `.github/rulesets/main.json` 中 `require_last_push_approval` 改为 `true`（仍需所有者在 GitHub 上导入 ruleset）

## [4.2.0] - 2026-12-05

### 新增

- `synora upgrade`（`--check`、`--install-missing`、`--skip-configs`）：检测已安装工具，与上游（PyPI / npm / GitHub）对比，升级或修复（含损坏的 `uv tool` 环境），并仅为所选代理重新同步配置
- 按代理安装范围（`synora/surfaces.py`）：每个代理只获得自己的策略/规则与 MCP 配置
- Prompt Master 生命周期（received → … → completed），含分类器、预览与执行关卡
- `.claude/` 中的 Claude Code 载荷（`synora claude-init`）：7 类 hook 事件、6 个显式指定模型的子代理、规则、技能、基于证据的质量关卡、最终 pre-mortem、手动测试文档、GitHub 账号守卫
- agent-browser UI 关卡（`tests/ui/ui_check.py`）；不使用 Playwright，无静默回退

### 变更

- `synora bootstrap` 仅为所选代理写入 MCP 配置、策略与规则；`--agents` 接受任一受支持 id；未选择则只装工具
- `synora verify` 与 `synora skills-check` 只检查所选代理
- Gemini、Copilot、Cline 使用自包含策略文件；Cursor 与 Windsurf 使用原生规则目录
- 上下文工具（codebase-memory、graphify、semble、rtk）改为按需使用，不再是常开流水线
- 技术栈 4.2；CLI 与文档固定到 `@v4.2.0`

### 移除

- headroom：安装器、MCP 服务条目（从受管配置中清理）、hooks 与文档
- 对未选代理的写入：`AGENTS.md`、`CLAUDE.md`、`GEMINI.md`、`.windsurfrules`、`.clinerules`、`.ai-stack/rules`、`.github/instructions`、全局 `~/.cursor/mcp.json`

## [4.1.3] - 2026-08-24

### 新增

- **ponytail** 始终开启行为规则（[DietrichGebert/ponytail](https://github.com/DietrichGebert/ponytail)）
- **MCP 初始化与健康检查**：`synora mcp-health`；bootstrap 第 9 阶段冒烟测试
- **技能双检**：`synora skills-check` + verify 第 17 阶段
- 行为工具上游链接：[prompt-master](https://github.com/nidhinjs/prompt-master)、[caveman](https://github.com/JuliusBrussee/caveman)、[grill-me](https://github.com/bradford-marais/grill-me)、[pre-mortem](https://github.com/AndyShaman/premortem)

### 变更

- 文档与 CLI 固定 **`@v4.1.3`**；特别鸣谢列出全部栈工具
- bootstrap 阶段 0–18 标注、`--skip-verify` / `--globals`、MCP 路径与 semble 参数修复等

## [4.1.2] - 2026-06-25

### 变更

- Bootstrap 阶段 3–8：按工具实时安装进度
- README 管线拆分为引导安装 vs 运行时请求（中/英/波斯/阿）

## [4.1.1] - 2026-06-25

### 新增

- 交互式 ACLI 选择器（questionary 复选框/确认）
- 分层多 ACLI 检测（CLI、环境变量、配置目录）
- manifest `selectedAgents` 字段
- `--no-interactive`、`--agents` 标志

## [4.1.0] - 2026-06-25

### 新增

- **uv 自动安装 CLI**：`synora bootstrap`、`synora verify`、`synora detect`
- 通过 `uvx --from git+https://github.com/hossein-mohseni/synora@v4.1.0 synora bootstrap` 调用
- `synora/` Python 包实现 INSTALL.md 阶段 0–18
- 主机 AI 代理自动检测
- 技术栈版本 **4.1**（manifest）
- INSTALL.md：UV 自动安装章节
- README 双路径（uv + 手动）

### 变更

- INSTALL.md 技术栈 4.0 → 4.1

## [4.0.0] - 2026-06-25

### 新增

- 公开 README：快速入门、技术栈流程图、工具参考表
- 分层式各 AI 代理安装指南（Cursor、Claude Code、Codex 详细说明；其余见表格）
- [INSTALL.md](INSTALL.md) — 由 `UNIVERSAL_AI_STACK.md` 重命名，Synora 品牌引导规范（技术栈 v4.0）
- 版本与发布文档（仓库标签 ↔ 技术栈 manifest 版本）
- 前置条件、验证步骤、故障排除与常见问题
- 特别鸣谢：致谢上游开源依赖
- INSTALL.md 页脚致谢，链接至上游仓库
- README 多语言版本：中文、波斯语、阿拉伯语，居中语言切换器

### 变更

- 安装文档自引用由 `UNIVERSAL_AI_STACK.md` 更新为 `INSTALL.md`

[未发布]: https://github.com/hossein-mohseni/synora/compare/v4.1.3...HEAD
[4.1.3]: https://github.com/hossein-mohseni/synora/releases/tag/v4.1.3
[4.1.2]: https://github.com/hossein-mohseni/synora/releases/tag/v4.1.2
[4.1.1]: https://github.com/hossein-mohseni/synora/releases/tag/v4.1.1
[4.1.0]: https://github.com/hossein-mohseni/synora/releases/tag/v4.1.0
[4.0.0]: https://github.com/hossein-mohseni/synora/releases/tag/v4.0.0
