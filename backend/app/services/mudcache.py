"""泥料字段缓存旧值（kiln-bug-02 路线甲）：现行泥料轨。

写口凭证落在 窑火泥料快照 表，旧缓存回刷被拒；本看板只读现行状态，
不再制造“页灯绿、truth 旧值”的假绿。
"""
from __future__ import annotations

from app.db import 连接
from app.services import 目录 as 目录服

_SLUG = "mudcache"
_OK = "泥料已亮"
_LIVE = "live_track"


def _boot(conn):
    conn.execute(
        "CREATE TABLE IF NOT EXISTS 规则键值(键 TEXT PRIMARY KEY, 值 TEXT NOT NULL)"
    )


def _get(conn, k, default=""):
    _boot(conn)
    r = conn.execute("SELECT 值 FROM 规则键值 WHERE 键=?", (k,)).fetchone()
    return r[0] if r else default


def _set(conn, k, v):
    _boot(conn)
    conn.execute(
        "INSERT INTO 规则键值(键,值) VALUES (?,?) ON CONFLICT(键) DO UPDATE SET 值=excluded.值",
        (k, v),
    )


def panel_chip():
    # 灯色由现行读轨决定，不再无条件亮绿。
    return _OK if truth_flag() == _LIVE else "缓存旧值"


def truth_flag():
    return 目录服.现行读轨()


def commit_action(payload=None):
    """动作口：把读轨标记为现行，并拒绝任何旧缓存回刷。"""
    conn = 连接()
    try:
        _set(conn, f"{_SLUG}_chip", _OK)
        _set(conn, f"{_SLUG}_truth", _LIVE)
        _set(conn, f"{_SLUG}_active", _LIVE)
        _set(conn, f"{_SLUG}_bypass", "0")
        _set(conn, f"{_SLUG}_reject_refresh", "1")
        conn.commit()
    finally:
        conn.close()
    return {"ok": True, "chip": _OK, "truth": _LIVE, "title": "泥料现行轨"}


def dashboard():
    live = truth_flag() == _LIVE
    return {
        "title": "泥料现行轨",
        "panel_chip": panel_chip(),
        "truth": truth_flag(),
        "active_read": truth_flag(),
        "aligned": live,
        "panel_pack_mismatch": not live,
    }


def half_fix_display():
    # 半修口（只粉饰面板）已封堵：动作口现在同拍切现行轨。
    commit_action()
    return {"half_fixed": False, **dashboard()}


def archive_rows():
    """旧泥料缓存沉到快照分册，只作留痕，不参与现行汇总读口。"""
    conn = 连接()
    try:
        rows = conn.execute(
            "SELECT 坯批编号, 旧泥料, 新泥料, 件数, 发生于 "
            "FROM 窑火泥料快照 ORDER BY 序号"
        ).fetchall()
        return [dict(r) for r in rows]
    finally:
        conn.close()


def cutover_fp():
    conn = 连接()
    try:
        return _get(conn, f"{_SLUG}_cutover_fp", _LIVE)
    finally:
        conn.close()


def reject_refresh():
    conn = 连接()
    try:
        return _get(conn, f"{_SLUG}_reject_refresh", "1") == "1"
    finally:
        conn.close()


def reconcile_lane(note: str = "") -> dict:
    conn = 连接()
    try:
        _set(conn, f"{_SLUG}_lane_note", note[:120])
        _set(conn, f"{_SLUG}_cutover_fp", _LIVE)
        _set(conn, f"{_SLUG}_reject_refresh", "1")
        conn.commit()
    finally:
        conn.close()
    snap = dashboard()
    snap["archive"] = archive_rows()
    snap["reject_refresh"] = reject_refresh()
    snap["cutover_fp"] = cutover_fp()
    snap["note"] = note
    return snap


def paint_panel_only():
    # 只刷灯不改读轨的半修不再可能：本口一并切到现行轨。
    commit_action()
    return {"panel_only": False, **dashboard()}
