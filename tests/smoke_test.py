"""无真实账号的本地冒烟测试；不会访问小红书或读取运营登录态。"""
from __future__ import annotations

import asyncio
import os
from pathlib import Path
import tempfile


def main() -> None:
    test_root = Path(__file__).resolve().parent
    with tempfile.TemporaryDirectory(prefix="smoke-", dir=test_root) as tmp:
        os.environ["XHS_HUB_HOME"] = str(Path(tmp) / "home")
        os.environ["XHS_HUB_PASSPHRASE"] = "smoke-test-only"

        from xhs_hub import vault
        from xhs_hub.adapters.spider_xhs import SpiderXHSAdapter, _ensure_vendor, cookie_str_to_dict
        from xhs_hub.adapters.xhs_toolkit import XhsToolkitAdapter
        from xhs_hub.mcp_server import check_login, mcp

        vault.VAULT_DIR = Path(tmp) / "vault"
        vault.VAULT_DIR.mkdir(parents=True, exist_ok=True)

        session = {"cookie_header": "a1=test; web_session=smoke"}
        saved_path = vault.save_session("pc:smoke", session)
        assert ":" not in saved_path.name, "Windows 文件名不能包含英文冒号"
        assert vault.load_session("pc:smoke") == session
        assert vault.list_accounts() == ["pc:smoke"]
        with vault.AccountLock("pc:smoke", timeout=1):
            pass
        vault.touch("pc:smoke")
        vault.delete_session("pc:smoke")
        assert vault.list_accounts() == []

        try:
            vault.load_session("pc:missing")
        except vault.SessionNotFound:
            pass
        else:
            raise AssertionError("缺失登录态未抛出 SessionNotFound")
        assert "尚无登录态" in check_login("missing")

        assert cookie_str_to_dict("a1=one; token=x=y") == {"a1": "one", "token": "x=y"}
        assert SpiderXHSAdapter("smoke").name == "spider_xhs"
        assert XhsToolkitAdapter("smoke").name == "xhs_toolkit"

        # 验证锁定的上游源码在当前导入路径下可加载，不发起网络请求。
        _ensure_vendor()
        from apis.xhs_creator_apis import XHS_Creator_Apis
        from apis.xhs_pc_apis import XHS_Apis
        from apis.xhs_pugongying_apis import PuGongYingAPI
        from xhs_utils.xhs_auth import XHSUnifiedAuth
        assert XHSUnifiedAuth and XHS_Apis and XHS_Creator_Apis and PuGongYingAPI

        XhsToolkitAdapter("smoke")._ensure()
        from src.core.config import XHSConfig
        from src.xiaohongshu.client import XHSClient
        from src.xiaohongshu.data_collector import collect_dashboard_data, collect_fans_data
        assert XHSConfig and XHSClient and collect_dashboard_data and collect_fans_data

        tools = asyncio.run(mcp.list_tools())
        prompts = asyncio.run(mcp.list_prompts())
        assert len(tools) == 12, f"预期 12 个工具，实际 {len(tools)}"
        assert len(prompts) == 1, f"预期 1 个 prompt，实际 {len(prompts)}"
        assert prompts[0].name == "pgy_brief"

        print("PASS: vault 加解密、账号锁、异常路径")
        print("PASS: 两个适配器及锁定的上游源码导入")
        print("PASS: 12 个 MCP 工具 + 1 个 prompt 注册")


if __name__ == "__main__":
    main()
