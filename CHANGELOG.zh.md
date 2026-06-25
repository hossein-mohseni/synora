# 更新日志

<div align="center">

<img src="assets/icon-48.png" alt="Synora" width="40" />

<br />

[English](CHANGELOG.md) · **中文** · [فارسی](CHANGELOG.fa.md) · [العربية](CHANGELOG.ar.md)

</div>

Synora 的所有重要变更均记录于此。

格式基于 [Keep a Changelog](https://keepachangelog.com/en/1.1.0/)，
本项目遵循 [语义化版本](https://semver.org/spec/v2.0.0.html)。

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

[4.1.1]: https://github.com/hossein-mohseni/synora/releases/tag/v4.1.1
[4.1.0]: https://github.com/hossein-mohseni/synora/releases/tag/v4.1.0
[4.0.0]: https://github.com/hossein-mohseni/synora/releases/tag/v4.0.0
