"""CLI：扫码登录、账号管理（AI 之外的人工兜底入口）。"""
from __future__ import annotations

import argparse

from rich import print as rprint

from xhs_hub import vault


def main():
    p = argparse.ArgumentParser(prog="xhs-hub")
    sub = p.add_subparsers(dest="cmd", required=True)

    sub.add_parser("accounts", help="列出已登录账号")
    q = sub.add_parser("login", help="发起扫码登录")
    q.add_argument("account")
    d = sub.add_parser("logout", help="删除登录态")
    d.add_argument("account")

    args = p.parse_args()
    if args.cmd == "accounts":
        for a in vault.list_accounts():
            rprint(f"  • {a}")
    elif args.cmd == "login":
        rprint("[yellow]请在 AI 客户端中调用 login_qr 工具完成扫码[/yellow]")
    elif args.cmd == "logout":
        vault.delete_session(args.account)
        rprint(f"[green]已删除 {args.account}[/green]")


if __name__ == "__main__":
    main()
