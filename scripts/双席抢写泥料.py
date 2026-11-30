#!/usr/bin/env python3
"""双席抢写并发脚本（kiln-bug-02-泥料缓存 验收用）。

两席并发改同一坯批名册上不同坯批的泥料，连跑两轮，核对：
  1. 正式簿（坯批表）终态 = 最后写入值；
  2. 泥料匣柱汇总逐泥料与正式簿账实相符（旧缓存影不残留）；
  3. 窑火泥料快照只追加留痕，不顶替正式簿。

用法（在仓库根或 backend/ 下均可）：
  python3 -I scripts/双席抢写泥料.py
"""
from __future__ import annotations

import os
import sys
import tempfile
import threading
from pathlib import Path

# 以 -I 运行时把 backend 加入路径；脚本与待测代码分目录。
_BACKEND = Path(__file__).resolve().parents[1] / "backend"
sys.path.insert(0, str(_BACKEND))

# 独立临时库与既有 fixtures，互不污染。
_数据 = tempfile.mkdtemp(prefix="kiln-race-")
_FIX = Path(__file__).resolve().parents[1] / "fixtures"
os.environ["数据目录"] = _数据
os.environ["夹具目录"] = str(_FIX)

from app.db import 连接  # noqa: E402
from app.seed import 确保种子  # noqa: E402
from app.services import 坯批 as 坯批服  # noqa: E402
from app.services import 统计 as 统计服  # noqa: E402


def _正式簿() -> dict[str, int]:
    conn = 连接()
    try:
        rows = conn.execute(
            "SELECT 泥料, SUM(件数) AS 件数 FROM 坯批 GROUP BY 泥料"
        ).fetchall()
        return {r["泥料"]: r["件数"] for r in rows}
    finally:
        conn.close()


def _快照数() -> int:
    conn = 连接()
    try:
        return conn.execute("SELECT COUNT(*) FROM 窑火泥料快照").fetchone()[0]
    finally:
        conn.close()


def 一轮(轮次: int) -> None:
    确保种子()
    错: list[Exception] = []

    def 席(坯批编号: str, 前缀: str) -> None:
        try:
            for i in range(8):
                坯批服.改泥料(坯批编号, f"{前缀}-轮{轮次}-{i}")
        except Exception as exc:  # pragma: no cover
            错.append(exc)

    t1 = threading.Thread(target=席, args=("BP-影青-03", "甲泥"))
    t2 = threading.Thread(target=席, args=("BP-钧红-02", "乙泥"))
    t1.start(); t2.start()
    t1.join(timeout=30); t2.join(timeout=30)
    assert not 错, f"轮{轮次} 并发写出错：{错}"

    板 = 统计服.泥料汇总()
    汇总 = {r["泥料"]: r["件数"] for r in 板["汇总"]}
    正式 = _正式簿()
    assert 汇总 == 正式, f"轮{轮次} 账实不符：汇总={汇总} 正式簿={正式}"
    assert 板["汇总"] == 板["真实"], f"轮{轮次} 分册对账不一致"
    assert 板["读轨"] == "live_track"
    assert 坯批服.详情("BP-影青-03")["泥料"] == f"甲泥-轮{轮次}-7"
    assert 坯批服.详情("BP-钧红-02")["泥料"] == f"乙泥-轮{轮次}-7"
    print(f"轮{轮次} 通过：账实相符 {len(汇总)} 个泥料，快照留痕 {_快照数()} 条，读轨 {板['读轨']}")


if __name__ == "__main__":
    for n in (1, 2):
        一轮(n)
    print("双席抢写两轮全部通过；匣册（窑火泥料快照）仅留痕，未顶替正式簿。")
