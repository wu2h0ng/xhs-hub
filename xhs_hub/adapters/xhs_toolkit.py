"""xhs-toolkit 适配器：创作者中心 dashboard 数据（浏览器自动化，非 API）。

首次使用（在装有 Chrome 的运营机器上执行一次）：
    cd vendor/xhs-toolkit && python xhs_toolkit.py  # 走其交互流程登录创作者中心并保存 Cookie
之后本适配器直接复用已保存的 Cookie 驱动浏览器采集。
"""
from __future__ import annotations

import sys
from pathlib import Path

from xhs_hub.adapters.base import Adapter

VENDOR = Path(__file__).resolve().parents[2] / "vendor" / "xhs-toolkit"


class XhsToolkitAdapter(Adapter):
    name = "xhs_toolkit"

    def login_qr(self) -> str:
        raise NotImplementedError(
            "创作者中心需人工浏览器登录一次以保存 Cookie：在运营机器上运行 "
            "vendor/xhs-toolkit 的登录流程，完成后即可通过 MCP 自动采集"
        )

    def check_login(self, ticket: str = "") -> bool:
        raise NotImplementedError

    def _ensure(self):
        if not VENDOR.exists():
            raise RuntimeError(
                "缺少 vendor/xhs-toolkit：git submodule add "
                "https://github.com/aki66938/xhs-toolkit.git vendor/xhs-toolkit"
            )
        if str(VENDOR / "src") not in sys.path:
            sys.path.insert(0, str(VENDOR / "src"))

    def fetch_dashboard(self) -> dict:
        """账号概览：观看/涨粉/发布等核心指标。"""
        self._ensure()
        from xiaohongshu.data_collector import collect_dashboard_data
        return collect_dashboard_data()

    def fetch_fans(self) -> dict:
        """粉丝画像与来源数据。"""
        self._ensure()
        from xiaohongshu.data_collector import collect_fans_data
        return collect_fans_data()

    def fetch_content_analysis(self) -> dict:
        """内容分析数据。"""
        self._ensure()
        from xiaohongshu.data_collector import collect_content_analysis_data
        return collect_content_analysis_data()
