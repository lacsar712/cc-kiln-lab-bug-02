"""坯批名册：入窑前泥料釉系台账。"""
from __future__ import annotations

from datetime import datetime

from app.db import 连接, 初始化库


def _痕(conn, 动作: str, 对象: str, 详情: str) -> None:
    conn.execute(
        "INSERT INTO 操作痕(动作,对象,详情,发生于) VALUES (?,?,?,?)",
        (动作, 对象, 详情, datetime.now().isoformat(timespec="seconds")),
    )


def 列表(状态: str | None = None) -> list[dict]:
    初始化库()
    conn = 连接()
    try:
        if 状态:
            rows = conn.execute(
                "SELECT * FROM 坯批 WHERE 状态=? ORDER BY 编号", (状态,)
            ).fetchall()
        else:
            rows = conn.execute("SELECT * FROM 坯批 ORDER BY 编号").fetchall()
        return [dict(r) for r in rows]
    finally:
        conn.close()


def 详情(编号: str) -> dict | None:
    conn = 连接()
    try:
        row = conn.execute("SELECT * FROM 坯批 WHERE 编号=?", (编号,)).fetchone()
        return dict(row) if row else None
    finally:
        conn.close()


def 新建(payload: dict) -> dict:
    编号 = str(payload.get("编号") or "").strip()
    釉系 = str(payload.get("釉系") or "").strip()
    泥料 = str(payload.get("泥料") or "").strip()
    件数 = int(payload.get("件数") or 0)
    备注 = str(payload.get("备注") or "")
    if not 编号 or not 釉系 or not 泥料:
        raise ValueError("编号釉系泥料必填")
    if 件数 < 1:
        raise ValueError("件数须为正整数")
    conn = 连接()
    try:
        if conn.execute("SELECT 1 FROM 坯批 WHERE 编号=?", (编号,)).fetchone():
            raise ValueError("坯批编号已存在")
        conn.execute(
            "INSERT INTO 坯批(编号,釉系,泥料,件数,状态,备注) VALUES (?,?,?,?,?,?)",
            (编号, 釉系, 泥料, 件数, "待装", 备注),
        )
        _痕(conn, "新建坯批", 编号, f"{釉系}/{泥料}×{件数}")
        conn.commit()
        return 详情(编号) or {}
    finally:
        conn.close()


def 改状态(编号: str, 状态: str) -> dict:
    允许 = {"待装", "在窑", "旁路", "已出", "停用"}
    if 状态 not in 允许:
        raise ValueError("非法坯批状态")
    conn = 连接()
    try:
        row = conn.execute("SELECT * FROM 坯批 WHERE 编号=?", (编号,)).fetchone()
        if not row:
            raise ValueError("坯批不存在")
        conn.execute("UPDATE 坯批 SET 状态=? WHERE 编号=?", (状态, 编号))
        _痕(conn, "改坯批态", 编号, 状态)
        conn.commit()
        return 详情(编号) or {}
    finally:
        conn.close()


def 停用(编号: str) -> dict:
    return 改状态(编号, "停用")



def 改泥料(编号: str, 泥料: str) -> dict:
    泥料 = str(泥料 or "").strip()
    if not 泥料:
        raise ValueError("泥料必填")
    conn = 连接()
    try:
        row = conn.execute("SELECT * FROM 坯批 WHERE 编号=?", (编号,)).fetchone()
        if not row:
            raise ValueError("坯批不存在")
        旧泥料 = row["泥料"]
        if 旧泥料 == 泥料:
            return dict(row)
        现在 = datetime.now().isoformat(timespec="seconds")
        conn.execute("UPDATE 坯批 SET 泥料=? WHERE 编号=?", (泥料, 编号))
        # 路线甲：现行泥料凭证同拍写入窑火快照表（只追加）。
        conn.execute(
            "INSERT INTO 窑火泥料快照(坯批编号,旧泥料,新泥料,件数,发生于) "
            "VALUES (?,?,?,?,?)",
            (编号, 旧泥料, 泥料, int(row["件数"]), 现在),
        )
        _痕(conn, "改泥料", 编号, f"{旧泥料}→{泥料}")
        conn.commit()
        return 详情(编号) or {}
    finally:
        conn.close()
