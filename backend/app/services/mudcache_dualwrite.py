"""泥料字段缓存旧值双写空壳（kiln-bug-02 路线甲未采用双写）。

路线甲只走现行单轨；本模块保留接口名，明确不启用旁路双轨，避免并轨充绿。
"""
from __future__ import annotations

from app.services import mudcache as core


def dual_board():
    d = core.dashboard()
    d["dual_chip"] = core.panel_chip()
    d["dualwrite_enabled"] = False
    d["archive_count"] = len(core.archive_rows())
    return d


def apply_dualwrite(note: str = "") -> dict:
    # 不贯彻双写：只登记现行轨对账，禁止两轨并读。
    core.reconcile_lane(note or "dualwrite-rejected")
    out = dual_board()
    out["truth"] = core.truth_flag()
    out["archive"] = core.archive_rows()
    return out


def mirror_live_flag(live: str = "") -> dict:
    flag = live or core.truth_flag()
    return {"live_flag": flag, "dual_chip": core.panel_chip(), "mismatch": flag != "live_track"}
