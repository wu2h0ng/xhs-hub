"""适配层统一接口。"""
from __future__ import annotations

from abc import ABC, abstractmethod

from xhs_hub.vault import AccountLock


class Adapter(ABC):
    name: str = "base"

    def __init__(self, account: str):
        self.account = account

    @abstractmethod
    def login_qr(self) -> str:
        """发起扫码登录，返回二维码图片路径（或 data URI）。"""

    @abstractmethod
    def check_login(self, ticket: str) -> bool: ...
