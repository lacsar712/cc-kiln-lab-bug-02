"""泥料字段缓存旧值切流（kiln-bug-02 路线甲）：现行轨已切。"""
from __future__ import annotations

from app.services import mudcache as core


def board():
    d = core.dashboard()
    d["cutover_fp"] = core.cutover_fp()
    d["reject_refresh"] = core.reject_refresh()
    return d


def append_cutover(ref_id: int, note: str = "") -> dict:
    core.reconcile_lane(note or f"cutover-{ref_id}")
    d = board()
    d["ref_id"] = ref_id
    d["panel_pack_mismatch"] = False
    return d


def stale_refresh_guard() -> dict:
    return {"reject_refresh": core.reject_refresh(), "stale": False, "chip": core.panel_chip()}
