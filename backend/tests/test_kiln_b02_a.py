"""窑火红测甲（kiln-bug-02-泥料缓存）：夹具键改泥料后，总览件数仍挂旧泥料。

本支在修复前必须亮红：写口改了泥料，但泥料汇总仍回缓存旧值。
"""
from __future__ import annotations

from app.seed import 确保种子
from app.services import 坯批 as 坯批服
from app.services import 统计 as 统计服


def _reset_缓存() -> None:
    # 修复前缓存挂在模块级字典；修复后该字典应被移除，这里兼容两态。
    if hasattr(统计服, "_泥料缓存"):
        统计服._泥料缓存["汇总"] = None


def _map(rows: list[dict]) -> dict[str, int]:
    return {r["泥料"]: r["件数"] for r in rows}


def test_改泥料后总览件数同瞬间跟现行泥料():
    确保种子()
    _reset_缓存()
    # 先取一次，把旧汇总喂进缓存。
    统计服.泥料汇总()
    旧 = _map(统计服.泥料汇总()["汇总"])
    assert 旧["高岭泥"] >= 36  # seed: BP-影青-03 36 件

    坯批服.改泥料("BP-影青-03", "新瓷泥")

    板 = 统计服.泥料汇总()
    现行 = _map(板["汇总"])
    # 现行读集：旧泥料不得再冒领这 36 件，新泥料必须即时可见。
    assert 现行.get("新瓷泥") == 36
    assert 现行.get("高岭泥", 0) == 旧["高岭泥"] - 36
    assert 板["汇总"] == 板["真实"]


def test_写口留下现行泥料凭证且拒绝旧缓存回刷():
    确保种子()
    _reset_缓存()
    坯批服.改泥料("BP-钧红-02", "新钧泥")
    坯 = 坯批服.详情("BP-钧红-02")
    assert 坯["泥料"] == "新钧泥"

    # 窑火快照表里必须能查到同拍写下的现行泥料凭证。
    from app.db import 连接

    conn = 连接()
    try:
        凭证 = conn.execute(
            "SELECT 旧泥料, 新泥料, 件数 FROM 窑火泥料快照 "
            "WHERE 坯批编号=? ORDER BY 序号 DESC LIMIT 1",
            ("BP-钧红-02",),
        ).fetchone()
    finally:
        conn.close()
    assert 凭证 is not None, "写口须把现行泥料凭证写入窑火快照表"
    assert dict(凭证) == {"旧泥料": "紫金土", "新泥料": "新钧泥", "件数": 28}


def test_http_泥料汇总与坯批详情卡片可见():
    确保种子()
    from app.main import app

    client = app.test_client()
    client.post("/api/登录", json={"账号": "admin", "密码": "123456"})

    client.post("/api/坯批/BP-影青-03/泥料", json={"泥料": "新瓷泥"})
    板 = client.get("/api/泥料汇总").get_json()
    汇总 = {r["泥料"]: r["件数"] for r in 板["汇总"]}
    assert 汇总.get("新瓷泥") == 36
    assert "高岭泥" not in 汇总 or 汇总["高岭泥"] < 76

    详情 = client.get("/api/坯批/BP-影青-03").get_json()
    assert 详情["泥料"] == "新瓷泥"
    assert 详情["件数"] == 36
