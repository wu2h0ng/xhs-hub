# xhs-hub

小红书生态统一数据采集底座：把 Spider_XHS（PC/创作者/蒲公英/千帆）、xhs-toolkit（创作者中心后台）、pgy_spider（蒲公英达人库）整合为 **一个 MCP Server + 一个 Skill**。运营零门槛：登录一次，之后全部通过 AI 客户端对话使用。无 GUI。

## 架构

```
AI 客户端 (Kimi / Claude Desktop / Cursor)
        │  MCP 协议 / Skill
┌───────▼─────────────────────────────────────┐
│ xhs-hub MCP Server（本仓库）                  │
│   tools: 登录 / 蒲公英找达人 / 日报 / 导出     │
├─────────────────────────────────────────────┤
│ 适配层：spider_xhs │ xhs_toolkit │ pgy_spider │
│ 统一 Pydantic 模型 + Excel/CSV 导出           │
├─────────────────────────────────────────────┤
│ 登录态保险柜：Fernet 加密 + 账号独占锁 + 失效检测│
└─────────────────────────────────────────────┘
```

## 安装

```bash
# 1. 克隆并拉取上游适配器（submodule 锁定 commit，上游修复签名时可快速跟进）
git clone --recurse-submodules https://github.com/YOUR_ORG/xhs-hub.git
cd xhs-hub
git submodule add https://github.com/cv-cat/Spider_XHS.git vendor/Spider_XHS
# xhs-toolkit 按需添加（pgy_spider 功能已由 Spider_XHS 覆盖，无需引入）

# 2. 安装（uv / pip 均可）
uv pip install -e .
# 或
pip install -e .

# 3.（可选，生产建议）设置保险柜口令
export XHS_HUB_PASSPHRASE="your-strong-passphrase"
```

## MCP 客户端配置

### Claude Desktop（claude_desktop_config.json）
```json
{
  "mcpServers": {
    "xhs-hub": {
      "command": "uvx",
      "args": ["--from", "/path/to/xhs-hub", "python", "-m", "xhs_hub.mcp_server"]
    }
  }
}
```

### Kimi / 其他支持 MCP 的客户端
在 MCP 配置中添加同上条目（JSON 格式一致），或将本仓库 `SKILL.md` 按客户端的 skill 规范放入其技能目录。

## 运营使用流程（AI 对话即界面）

1. 打开 AI 客户端，说「登录我的小红书账号」→ AI 调 `login_qr`，窗口里弹出二维码 → 用户用小红书 App 扫码；
2. 说「帮我找 10 个母婴类 5-50 万粉的蒲公英达人」→ AI 调 `pgy_search_kols` 并整理结果；
3. 说「导出成 Excel」→ AI 调 `pgy_export_kol_library`，直接交付文件路径。

## 工具一览

| 工具 | 说明 |
|---|---|
| `list_accounts` | 列出已登录账号 |
| `login_start` / `check_login` | 扫码登录（异步，终端显示二维码） |
| `login_with_cookie` | Cookie 登录（推荐，浏览器复制 Cookie 整串） |
| `pgy_categories` | 蒲公英垂类树 |
| `pgy_search_kols` | 蒲公英找 KOL（分页） |
| `pgy_kol_detail` | KOL 详情：概览/粉丝画像/笔记表现 |
| `pgy_export_kols` | 批量采集并导出 Excel |
| `creator_notes` | 创作者中心全部已发布作品 |
| `creator_dashboard` / `creator_fans` | 创作者中心后台数据（需 Chrome + 已存 Cookie） |
| `note_info` | 单篇笔记详情 |
| `pgy_brief` | 投放前达人初筛标准流程（prompt） |

## 账号安全与频控

- 同账号独占会话锁，防多端互踢；
- 登录态失效自动检测，AI 会引导重新扫码；
- 批量采集建议小号 + 控制日采集量；数据仅内部使用。

## 实现状态

适配器已按上游真实 API 实现（2026-12-24 通读 Spider_XHS / xhs-toolkit / pgy_spider 源码后对齐）：

- `adapters/spider_xhs.py`：登录（扫码/Cookie）、蒲公英全功能、PC 笔记、创作者作品列表 —— 复用 `XHSUnifiedAuth` + `PuGongYingAPI`
- `adapters/xhs_toolkit.py`：创作者中心 dashboard/粉丝/内容分析 —— 复用上游 data_collector（浏览器自动化）
- pgy_spider 未移植：tkinter GUI 不适合 MCP，其功能已被 Spider_XHS 签名版蒲公英 API 覆盖

已通过冒烟测试：模块导入、vault 加解密/锁、12 个 MCP 工具注册、无登录态错误路径。

## 环境要求

- Python ≥ 3.10；Node.js ≥ 18（Spider_XHS 签名运行时必需）
- Chrome / Chromium（仅 `creator_dashboard` / `creator_fans` 两个工具需要，且需先在运营机器人工登录一次创作者中心保存 Cookie）
