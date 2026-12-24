"""扫码登录工作进程（阻塞式，终端显示二维码）。

用法：
    python -m xhs_hub.login_worker <account>

成功后 cookie_header 自动存入保险柜（pc:<account>）。
MCP 层通过 subprocess 异步启动本模块，轮询保险柜确认完成。
"""
from __future__ import annotations

import sys


def login(account: str) -> str:
    from xhs_hub.adapters.spider_xhs import _ensure_vendor
    from xhs_hub import vault

    _ensure_vendor()
    from xhs_utils.xhs_auth import XHSUnifiedAuth

    auth = XHSUnifiedAuth.from_qrcode_login(show_in_terminal=True)
    vault.save_session(f"pc:{account}", {"cookie_header": auth.pc.cookies})
    auth.close()
    return f"登录成功，已保存登录态: pc:{account}"


if __name__ == "__main__":
    if len(sys.argv) != 2:
        print("用法: python -m xhs_hub.login_worker <account>")
        sys.exit(1)
    print(login(sys.argv[1]))
