"""统一数据模型：三个来源的字段归一化后输出。"""
from __future__ import annotations

from datetime import datetime
from typing import Optional

from pydantic import BaseModel, Field


class KOLProfile(BaseModel):
    """蒲公英达人（归一化宽表，来源字段差异保留在 extra 原始 JSON）。"""
    source: str = "pgy"
    kol_id: str
    nickname: str
    fans_count: int = 0
    category: Optional[str] = None          # 垂类
    cooperation_price: Optional[float] = None  # 图文/视频报价
    fans_profile: Optional[dict] = None      # 粉丝画像
    raw: dict = Field(default_factory=dict)  # 原始字段留档


class NoteStats(BaseModel):
    note_id: str
    title: str = ""
    publish_time: Optional[datetime] = None
    likes: int = 0
    collects: int = 0
    comments: int = 0
    shares: int = 0
    raw: dict = Field(default_factory=dict)


class CreatorDailyReport(BaseModel):
    date: str
    account: str
    fans_total: int = 0
    fans_new: int = 0
    notes_exposed: int = 0
    profile_visitors: int = 0
    raw: dict = Field(default_factory=dict)


class ExportResult(BaseModel):
    path: str
    rows: int
