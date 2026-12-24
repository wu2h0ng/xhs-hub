"""登录态保险柜：加密存储 + 账号独占会话锁 + 失效检测。

每个账号的 cookie/token 用 Fernet 加密落盘到 ~/.xhs_hub/vault/。
文件名对账号做百分号编码，兼容 Windows 并阻止路径穿越。
密钥派生：机器标识 + 可选环境变量 XHS_HUB_PASSPHRASE（生产建议设置）。
"""
from __future__ import annotations

import base64
import getpass
import hashlib
import json
import os
import platform
import time
from pathlib import Path
from urllib.parse import quote, unquote

from cryptography.fernet import Fernet, InvalidToken
from filelock import FileLock

VAULT_DIR = Path(os.environ.get("XHS_HUB_HOME", Path.home() / ".xhs_hub")) / "vault"
VAULT_DIR.mkdir(parents=True, exist_ok=True)


def _fernet() -> Fernet:
    user_id = str(os.getuid()) if hasattr(os, "getuid") else getpass.getuser()
    machine = f"{platform.node()}:{user_id}"
    passphrase = os.environ.get("XHS_HUB_PASSPHRASE", "xhs-hub-default")
    key = base64.urlsafe_b64encode(hashlib.sha256(f"{machine}|{passphrase}".encode()).digest())
    return Fernet(key)


def _account_path(account: str, suffix: str = ".enc") -> Path:
    if not account:
        raise ValueError("账号名不能为空")
    return VAULT_DIR / f"{quote(account, safe='')}{suffix}"


def _legacy_path(account: str) -> Path | None:
    """读取旧版 POSIX 文件名；绝不把含路径分隔符的输入拼到磁盘上。"""
    if account in {".", ".."} or "/" in account or "\\" in account:
        return None
    return VAULT_DIR / f"{account}.enc"


def _existing_paths(account: str) -> list[Path]:
    paths = [_account_path(account)]
    legacy = _legacy_path(account)
    if legacy is not None and legacy != paths[0]:
        paths.append(legacy)
    return paths


def save_session(account: str, session: dict) -> Path:
    """加密保存账号登录态。"""
    path = _account_path(account)
    path.write_bytes(_fernet().encrypt(json.dumps(session).encode()))
    return path


def load_session(account: str) -> dict:
    """读取登录态；不存在或解密失败抛 SessionNotFound。"""
    path = next((p for p in _existing_paths(account) if p.exists()), None)
    if path is None:
        raise SessionNotFound(account)
    try:
        return json.loads(_fernet().decrypt(path.read_bytes()).decode())
    except InvalidToken as e:
        raise SessionNotFound(account, corrupted=True) from e


def delete_session(account: str) -> None:
    for path in _existing_paths(account):
        if path.exists():
            path.unlink()


def list_accounts() -> list[str]:
    return sorted({unquote(path.stem) for path in VAULT_DIR.glob("*.enc")})


class SessionNotFound(Exception):
    def __init__(self, account: str, corrupted: bool = False):
        self.account, self.corrupted = account, corrupted
        msg = f"账号 {account} 登录态不存在，请先扫码登录" + ("（或密钥已变更）" if corrupted else "")
        super().__init__(msg)


class AccountLock:
    """同账号同一时间只允许一个采集任务（防多端互踢）。"""

    def __init__(self, account: str, timeout: int = 6 * 3600):
        self.lock = FileLock(str(_account_path(account, ".lock")), timeout=timeout)

    def __enter__(self):
        self.lock.acquire()
        return self

    def __exit__(self, *exc):
        self.lock.release()


def is_session_expired(resp_status: int, resp_text: str) -> bool:
    """登录失效特征检测：根据实际响应补充规则。"""
    if resp_status in (401, 403):
        return True
    markers = ["登录已过期", "请先登录", "login expired", "unauthenticated"]
    return any(marker in resp_text for marker in markers)


def touch(account: str) -> None:
    """记录最后使用时间，便于用量统计。"""
    path = next((p for p in _existing_paths(account) if p.exists()), None)
    if path is not None:
        os.utime(path, (time.time(), time.time()))
