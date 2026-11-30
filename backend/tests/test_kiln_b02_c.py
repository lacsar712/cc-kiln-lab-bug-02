"""窑火红测丙（kiln-bug-02-泥料缓存）：双席抢改泥料互盖缓存。

本支在修复前必须亮红：两个写口并发改泥料后，汇总缓存被互相覆盖、账实不符。
"""
from __future__ import annotations

import threading

from app.seed import 确保种子
from app.services import 坯批 as 坯批服
from app.services import 统计 as 统计服


def _reset_缓存() -> None:
    if hasattr(统计服, "_泥料缓存"):
        统计服._泥料缓存["汇总"] = None


def _db_map() -> dict[str, int]:
    from app.db import 连接

    conn = 连接()
    try:
        rows = conn.execute(
            "SELECT 泥料, SUM(件数) AS 件数 FROM 坯批 GROUP BY 泥料"
        ).fetchall()
        return {r["泥料"]: r["件数"] for r in rows}
    finally:
        conn.close()


def test_双席抢改泥料后汇总与正式簿账实相符():
    确保种子()
    _reset_缓存()
    统计服.泥料汇总()  # 预热旧缓存

    错: list[Exception] = []

    def 席甲() -> None:
        try:
            for i in range(5):
                坯批服.改泥料("BP-影青-03", f"甲泥-{i}")
        except Exception as exc:  # pragma: no cover - 见红用
            错.append(exc)

    def 席乙() -> None:
        try:
            for i in range(5):
                坯批服.改泥料("BP-钧红-02", f"乙泥-{i}")
        except Exception as exc:  # pragma: no cover - 见红用
            错.append(exc)

    t1 = threading.Thread(target=席甲)
    t2 = threading.Thread(target=席乙)
    t1.start()
    t2.start()
    t1.join(timeout=20)
    t2.join(timeout=20)
    assert not 错

    板 = 统计服.泥料汇总()
    汇总 = {r["泥料"]: r["件数"] for r in 板["汇总"]}
    正式簿 = _db_map()
    # 汇总读的是现行集，必须与正式簿逐泥料对账分册一致。
    assert 汇总 == 正式簿
    assert 板["汇总"] == 板["真实"]
    # 终态泥料是最后一次写入的值，旧缓存影不得残留。
    assert 坯批服.详情("BP-影青-03")["泥料"] == "甲泥-4"
    assert 坯批服.详情("BP-钧红-02")["泥料"] == "乙泥-4"
    assert 汇总.get("甲泥-4") == 36
    assert 汇总.get("乙泥-4") == 28


def test_快照表留痕但不顶替正式簿():
    确保种子()
    _reset_缓存()
    坯批服.改泥料("BP-影青-03", "留痕泥")
    from app.db import 连接

    conn = 连接()
    try:
        快照 = conn.execute(
            "SELECT 新泥料 FROM 窑火泥料快照 WHERE 坯批编号=?",
            ("BP-影青-03",),
        ).fetchall()
        正式 = conn.execute(
            "SELECT 泥料 FROM 坯批 WHERE 编号=?", ("BP-影青-03",)
        ).fetchone()["泥料"]
    finally:
        conn.close()
    assert [r["新泥料"] for r in 快照] == ["留痕泥"]
    assert 正式 == "留痕泥"
