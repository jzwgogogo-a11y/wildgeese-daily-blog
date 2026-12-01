# 大雁官网每日 2 篇 8 语言博客云端自动发布

每天北京时间 **13:30** 通过 GitHub Actions 自动生成 2 篇 8 语言（en/zh/es/fr/de/pt/ru/ar）高可视/工装 B2B 博客，联网核实权威来源、AI 生成封面双尺寸与正文配图、全套自检 `0 failed` 后直接自动发布上线，并在本仓库 **Issues** 输出发布战报、更新 `.agents/LOG.md`。

## 需要配置的 Repository Secrets
打开本仓库 **Settings → Secrets and variables → Actions**，添加以下 3 个 Secret：
- `CF_ACCESS_CLIENT_ID`
- `CF_ACCESS_CLIENT_SECRET`
- `GEMINI_API_KEY`
