"""Spider_XHS 适配器（基于上游真实 API）。

依赖：vendor/Spider_XHS 子模块 + Node.js（签名运行时，见上游 xhs_utils/*/runtime.py）。
登录态以 cookie_header 字符串存入保险柜，恢复用 XHSUnifiedAuth.from_cookie。
"""
from __future__ import annotations

import subprocess
import sys
from pathlib import Path

from xhs_hub.adapters.base import Adapter
from xhs_hub import vault

VENDOR = Path(__file__).resolve().parents[2] / "vendor" / "Spider_XHS"


def _ensure_vendor() -> Path:
    if not VENDOR.exists():
        raise RuntimeError(
            "缺少 vendor/Spider_XHS，请执行：\n"
            "  git submodule add https://github.com/cv-cat/Spider_XHS.git vendor/Spider_XHS"
        )
    if str(VENDOR) not in sys.path:
        sys.path.insert(0, str(VENDOR))
    return VENDOR


def cookie_str_to_dict(header: str) -> dict:
    return {
        kv.split("=", 1)[0].strip(): kv.split("=", 1)[1]
        for kv in header.split(";") if "=" in kv
    }


def _load_auth(account: str):
    """从保险柜恢复统一登录态（PC + Creator 双视图）。"""
    _ensure_vendor()
    from xhs_utils.xhs_auth import XHSUnifiedAuth
    session = vault.load_session(f"pc:{account}")
    return XHSUnifiedAuth.from_cookie(session["cookie_header"])


class SpiderXHSAdapter(Adapter):
    name = "spider_xhs"

    # ---------------- 登录 ----------------
    def login_qr(self) -> str:
        """扫码登录（阻塞，终端显示二维码，成功后自动入库）。MCP 层请用 login_start。"""
        import xhs_hub.login_worker as lw
        return lw.login(self.account)

    def login_with_cookie(self, cookie_header: str) -> None:
        """Cookie 方式登录：构建签名上下文验证可用后入库。"""
        _ensure_vendor()
        from xhs_utils.xhs_auth import XHSUnifiedAuth
        # from_cookie 内部已通过 PC user/me bootstrap 验证登录态。
        auth = XHSUnifiedAuth.from_cookie(cookie_header)
        try:
            vault.save_session(f"pc:{self.account}", {"cookie_header": auth.pc.cookies})
        finally:
            auth.close()

    def check_login(self, ticket: str = "") -> bool:
        auth = None
        try:
            # from_cookie 会调用 PC user/me；成功返回即代表登录态有效。
            auth = _load_auth(self.account)
            return True
        except vault.SessionNotFound:
            raise
        except Exception:
            return False
        finally:
            if auth is not None:
                auth.close()

    # ---------------- 蒲公英（签名 API，直接传 cookies dict） ----------------
    def _pgy(self):
        _ensure_vendor()
        from apis.xhs_pugongying_apis import PuGongYingAPI
        session = vault.load_session(f"pc:{self.account}")
        cookies = cookie_str_to_dict(session["cookie_header"])
        return PuGongYingAPI(), cookies

    def pgy_categories(self) -> list:
        """蒲公英垂类树（taxonomy1Tag / taxonomy2Tags）。"""
        api, cookies = self._pgy()
        return api.get_all_categories(cookies)

    def pgy_search_kols(self, content_tag: list | None = None, pages: int = 3) -> list[dict]:
        """按垂类标签分页拉 KOL 列表；content_tag=None 为全部类目。"""
        api, cookies = self._pgy()
        kols, total = [], 0
        for page in range(1, pages + 1):
            batch, total = api.get_user_by_page(page, cookies, content_tag)
            kols.extend(batch)
            if len(batch) < 20:
                break
        return kols

    def pgy_kol_detail(self, user_id: str) -> dict:
        """KOL 详情合集：数据概览 + 粉丝画像 + 笔记表现。"""
        api, cookies = self._pgy()
        return {
            "summary": api.get_user_detail(user_id, cookies),
            "fans": api.get_user_fans_detail(user_id, cookies),
            "notes": api.get_user_notes_detail(user_id, cookies),
        }

    # ---------------- PC / 创作者中心 ----------------
    def note_info(self, note_url: str) -> dict:
        auth = _load_auth(self.account)
        try:
            from apis.xhs_pc_apis import XHS_Apis
            ok, msg, result = XHS_Apis(auth.pc).get_note_info(note_url)
            if not ok:
                raise RuntimeError(msg)
            return result
        finally:
            auth.close()

    def creator_notes(self) -> list[dict]:
        """创作者中心：全部已发布作品及其数据。"""
        auth = _load_auth(self.account)
        try:
            from apis.xhs_creator_apis import XHS_Creator_Apis
            ok, msg, result = XHS_Creator_Apis(auth.creator).bootstrap().get_all_posted_notes()
            if not ok:
                raise RuntimeError(msg)
            return result
        finally:
            auth.close()
