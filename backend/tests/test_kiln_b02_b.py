"""窑火红测乙（kiln-bug-02-泥料缓存）：齐套灯/旁注把陈旧泥料汇总误标现行绿。

本支在修复前必须亮红：读轨挂 old_track、入窑旁注不跟现行泥料、页灯粉饰。
"""
from __future__ import annotations

from app.seed import 确保种子
from app.services import 坯批 as 坯批服
from app.services import 目录 as 目录服
from app.services import 统计 as 统计服


def _reset_缓存() -> None:
    if hasattr(统计服, "_泥料缓存"):
        统计服._泥料缓存["汇总"] = None


def test_目录读轨走现行集合而非旧轨():
    确保种子()
    assert 目录服.现行读轨() == "live_track"


def test_齐套灯不得对陈旧泥料汇总硬挂绿():
    确保种子()
    _reset_缓存()
    统计服.泥料汇总()  # 喂缓存
    坯批服.改泥料("BP-影青-03", "新瓷泥")
    板 = 统计服.泥料汇总()
    # 缓存旧值与现行不一致时，齐套灯不得冒充绿。
    assert 板["齐套灯"] != "绿" or 板["汇总"] == 板["真实"]
    # 修复路线甲下读的是现行集，两者天然相等且灯可绿。
    assert 板["汇总"] == 板["真实"]


def test_入窑装载旁注跟现行泥料同拍():
    确保种子()
    _reset_缓存()
    # 改泥料后再装载，入窑批旁注必须是现行泥料，旧泥料影不得挂在匣盖旁注。
    坯批服.改泥料("BP-钧红-02", "新钧泥")
    from app.services import 入窑 as 入窑服
    from app.services import 工艺 as 工艺服

    # 钧红批改回待装以便装载
    import sqlite3

    from app.db import 连接

    conn = 连接()
    try:
        conn.execute("UPDATE 坯批 SET 状态='待装' WHERE 编号=?", ("BP-钧红-02",))
        conn.commit()
    finally:
        conn.close()

    批 = 入窑服.装载(
        {
            "编号": "IN-B02B",
            "坯批编号": "BP-钧红-02",
            "工艺编号": "CRV-钧-B",
            "窑位": "窑位-乙测",
            "实测峰值": 1281,
        }
    )
    assert 批["泥料旁注"] == "新钧泥"
    assert 批["泥料旁注"] != "紫金土"


def test_说明旁注不再粉饰假绿():
    确保种子()
    文案 = 目录服.旁注()
    assert "读轨旧集合" not in str(文案)
    assert 文案.get("读轨") == "live_track"
