"""xhs-toolkit 适配器：创作者中心后台数据（Chrome + Selenium）。

首次使用需在本机完成一次人工浏览器登录，保存创作者中心 Cookie。
之后通过上游 XHSClient 的浏览器与 Cookie 管理器自动采集。
"""
from __future__ import annotations

import asyncio
import sys
from pathlib import Path
from types import ModuleType

from xhs_hub.adapters.base import Adapter

VENDOR = Path(__file__).resolve().parents[2] / "vendor" / "xhs-toolkit"


class XhsToolkitAdapter(Adapter):
    name = "xhs_toolkit"

    def _ensure(self) -> None:
        if not VENDOR.exists():
            raise RuntimeError(
                "缺少 vendor/xhs-toolkit，请执行：git submodule update --init --recursive"
            )
        # 上游内部使用 ``src.*`` 绝对导入与包内相对导入，必须从仓库根目录导入。
        if str(VENDOR) not in sys.path:
            sys.path.insert(0, str(VENDOR))

        # 不执行上游 src/__init__.py：它会连带初始化另一套 MCP 服务。
        # 以命名空间包加载实际需要的 config/client/data_collector 子模块即可。
        package = sys.modules.get("src")
        if package is None:
            package = ModuleType("src")
            package.__package__ = "src"
            package.__path__ = [str(VENDOR / "src")]
            sys.modules["src"] = package
        elif hasattr(package, "__path__") and str(VENDOR / "src") not in package.__path__:
            package.__path__.append(str(VENDOR / "src"))

    def _client(self):
        self._ensure()
        from src.core.config import XHSConfig
        from src.xiaohongshu.client import XHSClient

        return XHSClient(XHSConfig())

    def login_qr(self) -> str:
        """打开 Chrome，由用户人工登录创作者中心并保存 Cookie。"""
        self._ensure()
        from src.core.config import XHSConfig
        from src.auth.cookie_manager import CookieManager

        CookieManager(XHSConfig()).save_cookies_interactive()
        return "创作者中心 Cookie 已保存"

    def check_login(self, ticket: str = "") -> bool:
        try:
            return bool(self._client().cookie_manager.load_cookies())
        except Exception:
            return False

    def _collect(self, kind: str) -> dict:
        client = self._client()
        try:
            driver = client.browser_manager.create_driver()
            cookies = client.cookie_manager.load_cookies()
            if not cookies:
                raise RuntimeError("未找到创作者中心 Cookie，请先执行人工浏览器登录")
            client.browser_manager.load_cookies(cookies)

            if kind == "dashboard":
                from src.xiaohongshu.data_collector import collect_dashboard_data

                return collect_dashboard_data(driver)
            if kind == "fans":
                from src.xiaohongshu.data_collector import collect_fans_data

                return collect_fans_data(driver)
            if kind == "content_analysis":
                from src.xiaohongshu.data_collector import collect_content_analysis_data

                return asyncio.run(collect_content_analysis_data(driver))
            raise ValueError(f"未知采集类型: {kind}")
        finally:
            client.browser_manager.close_driver()

    def fetch_dashboard(self) -> dict:
        """账号概览：观看、涨粉、发布等核心指标。"""
        return self._collect("dashboard")

    def fetch_fans(self) -> dict:
        """粉丝画像与来源数据。"""
        return self._collect("fans")

    def fetch_content_analysis(self) -> dict:
        """内容分析数据。"""
        return self._collect("content_analysis")
