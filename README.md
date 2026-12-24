# xhs-hub

小红书生态统一数据采集底座：将 Spider_XHS（PC 主站 / 创作者中心 API / 蒲公英）与 xhs-toolkit（创作者中心后台浏览器采集）封装为 **一个 MCP Server + 一个 Skill**。运营完成登录后，可通过支持 MCP 的 AI 客户端对话使用，无独立 GUI。

## 功能

- 蒲公英：垂类树、KOL 分页搜索、KOL 详情（概览 / 粉丝画像 / 近期笔记）、Excel 导出。
- 创作者中心：全部已发布作品；账号概览与粉丝数据（后两项需要 Chrome 和已保存的创作者中心 Cookie）。
- PC 主站：单篇笔记详情。
- 登录态：Fernet 加密保存、同账号任务独占锁、失效检测。

## 环境要求

- Python ≥ 3.10
- Node.js ≥ 18（Spider_XHS 签名运行时）
- Chrome / Chromium（仅创作者中心后台概览、粉丝与内容分析需要）

## 安装

```bash
git clone --recurse-submodules https://github.com/wu2h0ng/xhs-hub.git
cd xhs-hub
python -m pip install -e .
```

生产使用请设置自己的保险柜口令，例如：

```bash
# macOS / Linux
export XHS_HUB_PASSPHRASE="your-strong-passphrase"

# Windows PowerShell
$env:XHS_HUB_PASSPHRASE="your-strong-passphrase"
```

如果克隆时忘记 `--recurse-submodules`：

```bash
git submodule update --init --recursive
```

## MCP 客户端配置

安装后可直接将 `xhs-hub-mcp` 配为命令，或使用 `uvx`：

```json
{
  "mcpServers": {
    "xhs-hub": {
      "command": "uvx",
      "args": ["--from", "/absolute/path/to/xhs-hub", "xhs-hub-mcp"],
      "env": {
        "XHS_HUB_PASSPHRASE": "change-me"
      }
    }
  }
}
```

完整模板见 `examples/mcp_config.example.json`。将 `/absolute/path/to/xhs-hub` 换成本仓库的绝对路径，并替换口令。也可将本仓库 `SKILL.md` 按客户端规范放入技能目录。

## 运营使用流程

1. 对 AI 说「登录我的小红书账号」：推荐用 `login_with_cookie` 粘贴浏览器请求头中的完整 Cookie；也可调用 `login_start`，在运行 MCP Server 的终端扫码。
2. 说「帮我找母婴类蒲公英达人」：AI 调用 `pgy_categories` 和 `pgy_search_kols`，再用 `pgy_kol_detail` 核对详情。
3. 说「导出达人库」：AI 调用 `pgy_export_kols`，返回 Excel 文件路径。

创作者中心后台概览与粉丝数据首次使用前，还需在本机完成一次人工浏览器登录：

```bash
python -c "from xhs_hub.adapters.xhs_toolkit import XhsToolkitAdapter; XhsToolkitAdapter('creator').login_qr()"
```

Chrome 打开后人工登录创作者中心，回到终端按 Enter，Cookie 会按 xhs-toolkit 的配置保存。

## 工具一览

| 工具 | 说明 |
|---|---|
| `list_accounts` | 列出已保存登录态的账号 |
| `login_start` / `check_login` | 扫码登录与状态检查 |
| `login_with_cookie` | Cookie 登录（推荐） |
| `pgy_categories` | 蒲公英垂类树 |
| `pgy_search_kols` | 蒲公英 KOL 分页搜索 |
| `pgy_kol_detail` | KOL 概览 / 粉丝画像 / 笔记表现 |
| `pgy_export_kols` | 批量采集并导出 Excel |
| `creator_notes` | 创作者中心全部已发布作品 |
| `creator_dashboard` / `creator_fans` | 创作者中心后台概览与粉丝数据 |
| `note_info` | 单篇笔记详情 |
| `pgy_brief` | 投放前达人初筛流程（prompt） |

## 验证范围

仓库提供 `tests/smoke_test.py`，覆盖语法编译、模块导入、保险柜加解密与账号锁、12 个 MCP 工具和 1 个 prompt 注册、无登录态错误路径。运行：

```bash
python tests/smoke_test.py
```

这些测试不替代真实账号联调。Cookie 有效性、签名链路、平台页面结构及风控仍需在运营本机验证；平台更新后可能需要跟进上游。

## 安全与合规

- 不要把 Cookie、口令或登录态文件提交到 Git。
- 同账号任务使用独占锁，但仍建议控制采集频率和每日数量。
- 数据仅供已获授权的内部用途；批量采集他人数据或绕过平台风控存在合规风险，商用前请确认平台规则与法律要求。
