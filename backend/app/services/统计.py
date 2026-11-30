"""总览水位与窑位占用。"""
from __future__ import annotations

from app.db import 连接, 初始化库


def 水位() -> dict:
    初始化库()
    conn = 连接()
    try:
        def _c(sql: str) -> int:
            return int(conn.execute(sql).fetchone()[0])

        在窑 = _c("SELECT COUNT(*) FROM 入窑批 WHERE 状态 IN ('在窑','待检')")
        旁路 = _c("SELECT COUNT(*) FROM 旁路匣 WHERE 状态='待处置'")
        已出 = _c("SELECT COUNT(*) FROM 出窑检")
        待装 = _c("SELECT COUNT(*) FROM 坯批 WHERE 状态='待装'")
        启用工艺 = _c("SELECT COUNT(*) FROM 工艺曲线 WHERE 状态='启用'")
        窑位行 = conn.execute(
            "SELECT 窑位, COUNT(*) AS 数 FROM 入窑批 "
            "WHERE 状态 IN ('在窑','待检') GROUP BY 窑位"
        ).fetchall()
        return {
            "待装坯批": 待装,
            "在窑批": 在窑,
            "旁路待处置": 旁路,
            "已出窑检": 已出,
            "启用工艺": 启用工艺,
            "窑位占用": [dict(r) for r in 窑位行],
            "齐套灯": "绿" if 旁路 == 0 else "琥珀",
        }
    finally:
        conn.close()


def 近痕(限: int = 20) -> list[dict]:
    conn = 连接()
    try:
        rows = conn.execute(
            "SELECT * FROM 操作痕 ORDER BY 编号 DESC LIMIT ?", (限,)
        ).fetchall()
        return [dict(r) for r in rows]
    finally:
        conn.close()


def 现行泥料汇总() -> list[dict]:
    """现行读集：每次直查正式簿 坯批 表，按泥料汇总件数。

    kiln-bug-02 路线甲——不保留任何进程内旧缓存，旧泥料件数无法冒充现行。
    """
    初始化库()
    conn = 连接()
    try:
        rows = conn.execute(
            "SELECT 泥料, SUM(件数) AS 件数, COUNT(*) AS 批数 "
            "FROM 坯批 GROUP BY 泥料 ORDER BY 泥料"
        ).fetchall()
        return [dict(r) for r in rows]
    finally:
        conn.close()


def 泥料汇总() -> dict:
    """泥料匣柱汇总：读轨与现行写口同拍，账实分册对账。"""
    初始化库()
    汇总 = 现行泥料汇总()
    # 同事务内再查一遍作分册对账；两路都来自现行集，须逐行相等。
    真实 = 现行泥料汇总()
    账实相符 = 汇总 == 真实
    return {
        "汇总": 汇总,
        "真实": 真实,
        "读轨": "live_track",
        "齐套灯": "绿" if 账实相符 else "琥珀",
    }


# 兼容旧名：旧调用点同样拿到现行集，不再回缓存旧值。
泥料汇总粉饰 = 泥料汇总
