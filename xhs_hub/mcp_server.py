"""xhs-hub MCP Server —— 运营通过 AI 客户端直接使用（真实工具集）。

tools:
  list_accounts              列出已登录账号
  login_start(account)       发起扫码登录（异步，终端显示二维码）
  login_with_cookie          Cookie 登录（推荐，从浏览器复制）
  check_login(account)       校验登录态
  pgy_categories(account)    蒲公英垂类树
  pgy_search_kols            蒲公英找 KOL（分页）
  pgy_kol_detail             KOL 详情（概览/粉丝画像/笔记）
  pgy_export_kols            采集并导出 Excel
  creator_notes              创作者中心全部已发布作品
  creator_dashboard/fans     创作者中心后台数据（需 Chrome Cookie）
  note_info                  单篇笔记详情
prompts:
  pgy_brief                  投放前达人初筛流程
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

from mcp.server.fastmcp import FastMCP

from xhs_hub import vault

mcp = FastMCP("xhs-hub")
DATA_DIR = Path(os.environ.get("XHS_HUB_HOME", Path.home() / ".xhs_hub")) / "exports"
DATA_DIR.mkdir(parents=True, exist_ok=True)

# 扫码登录子进程句柄：account -> Popen
_login_jobs: dict[str, subprocess.Popen] = {}


def _json(obj) -> str:
    return json.dumps(obj, ensure_ascii=False, default=str)


@mcp.tool()
def list_accounts() -> str:
    """列出所有已保存登录态的账号（pc:<name> 前缀）。"""
    return _json(vault.list_accounts())


@mcp.tool()
def login_start(account: str) -> str:
    """发起扫码登录：在运行 MCP server 的终端里显示二维码，用户用小红书 App 扫码。
    发起后用 check_login 轮询结果；也可随时改用 login_with_cookie。"""
    if account in _login_jobs and _login_jobs[account].poll() is None:
        return f"{account} 正在等待扫码，请查看运行 xhs-hub 的终端"
    # 继承 MCP server 的终端输出，确保用户真的能看到二维码。
    # 若使用 PIPE 且无人持续读取，二维码既不可见，也可能因子进程写满管道而卡住。
    proc = subprocess.Popen([sys.executable, "-m", "xhs_hub.login_worker", account])
    _login_jobs[account] = proc
    return f"已发起 {account} 扫码登录，请在运行 xhs-hub 的终端查看二维码并用小红书 App 扫码"


@mcp.tool()
def login_with_cookie(account: str, cookie_header: str) -> str:
    """用浏览器 Cookie 登录（PC 主站 Cookie，蒲公英/创作者中心共用）。
    获取方式：浏览器登录 www.xiaohongshu.com 后从开发者工具复制请求头中的 Cookie 整串。"""
    from xhs_hub.adapters.spider_xhs import SpiderXHSAdapter
    SpiderXHSAdapter(account).login_with_cookie(cookie_header)
    return f"已保存 {account} 登录态"


@mcp.tool()
def check_login(account: str) -> str:
    """校验登录态是否有效（也用于查询扫码登录是否完成）。"""
    job = _login_jobs.get(account)
    if job is not None and job.poll() is None:
        return "等待扫码中……（二维码见运行 xhs-hub 的终端）"
    try:
        from xhs_hub.adapters.spider_xhs import SpiderXHSAdapter
        ok = SpiderXHSAdapter(account).check_login()
    except vault.SessionNotFound:
        return "尚无登录态，请先 login_start 或 login_with_cookie"
    return "登录态有效" if ok else "登录态已失效，请重新登录"


@mcp.tool()
def pgy_categories(account: str) -> str:
    """获取蒲公英垂类树（供 pgy_search_kols 的 content_tag 参数使用）。"""
    from xhs_hub.adapters.spider_xhs import SpiderXHSAdapter
    with vault.AccountLock(f"pc:{account}"):
        return _json(SpiderXHSAdapter(account).pgy_categories())


@mcp.tool()
def pgy_search_kols(account: str, pages: int = 3, content_tag: list[dict] | None = None) -> str:
    """蒲公英搜索 KOL 列表（每页 20 条）；content_tag 传 pgy_categories 的筛选结构或省略为全部。"""
    from xhs_hub.adapters.spider_xhs import SpiderXHSAdapter
    with vault.AccountLock(f"pc:{account}"):
        kols = SpiderXHSAdapter(account).pgy_search_kols(content_tag=content_tag, pages=pages)
    return _json(kols)


@mcp.tool()
def pgy_kol_detail(account: str, user_id: str) -> str:
    """KOL 详情：数据概览 + 粉丝画像 + 近期笔记表现。"""
    from xhs_hub.adapters.spider_xhs import SpiderXHSAdapter
    with vault.AccountLock(f"pc:{account}"):
        return _json(SpiderXHSAdapter(account).pgy_kol_detail(user_id))


@mcp.tool()
def pgy_export_kols(
    account: str,
    pages: int = 3,
    out_name: str = "kol_library.xlsx",
    content_tag: list[dict] | None = None,
) -> str:
    """批量采集蒲公英 KOL 并导出 Excel，返回文件路径与行数。"""
    import pandas as pd
    from xhs_hub.adapters.spider_xhs import SpiderXHSAdapter
    with vault.AccountLock(f"pc:{account}"):
        kols = SpiderXHSAdapter(account).pgy_search_kols(content_tag=content_tag, pages=pages)
    safe_name = Path(out_name).name
    if not safe_name.lower().endswith(".xlsx"):
        safe_name += ".xlsx"
    path = DATA_DIR / safe_name
    pd.json_normalize(kols).to_excel(path, index=False)
    return f"已导出 {len(kols)} 行：{path}"


@mcp.tool()
def creator_notes(account: str) -> str:
    """创作者中心：全部已发布作品及数据（一次扫码/登录态即可）。"""
    from xhs_hub.adapters.spider_xhs import SpiderXHSAdapter
    with vault.AccountLock(f"pc:{account}"):
        return _json(SpiderXHSAdapter(account).creator_notes())


@mcp.tool()
def creator_dashboard() -> str:
    """创作者中心后台·账号概览（浏览器自动化，需本机已保存创作者中心 Cookie 与 Chrome）。"""
    from xhs_hub.adapters.xhs_toolkit import XhsToolkitAdapter
    return _json(XhsToolkitAdapter("creator").fetch_dashboard())


@mcp.tool()
def creator_fans() -> str:
    """创作者中心后台·粉丝数据（同上，需 Chrome 环境）。"""
    from xhs_hub.adapters.xhs_toolkit import XhsToolkitAdapter
    return _json(XhsToolkitAdapter("creator").fetch_fans())


@mcp.tool()
def note_info(account: str, note_url: str) -> str:
    """获取单篇笔记详情（点赞/收藏/评论等）。"""
    from xhs_hub.adapters.spider_xhs import SpiderXHSAdapter
    with vault.AccountLock(f"pc:{account}"):
        return _json(SpiderXHSAdapter(account).note_info(note_url))


@mcp.prompt()
def pgy_brief() -> str:
    """蒲公英投放前达人初筛的标准流程"""
    return (
        "1. 先调用 list_accounts 确认目标账号已登录，未登录则引导用户 login_with_cookie 或 login_start 扫码；"
        "2. 调用 pgy_categories 让用户选择垂类；"
        "3. 用 pgy_search_kols 初筛，按粉丝量/报价等条件过滤后，对入选者逐个 pgy_kol_detail 核对粉丝画像与近期笔记数据；"
        "4. 用 pgy_export_kols 导出 Excel 交付，并提醒数据仅内部使用、注意合规。"
    )


def main() -> None:
    mcp.run()


if __name__ == "__main__":
    main()
