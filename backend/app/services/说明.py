"""产品说明与领域边界。"""
from __future__ import annotations


def 文案() -> dict:
    return {
        "产品": "窑火台",
        "领域": "其他垂类行业",
        "子方向": "其他",
        "主链": "坯批→工艺→入窑→旁路→贯验→窑规",
        "禁区": [
            "不接真窑 PLC",
            "不做量化回测换皮",
            "不做跨链锁定换皮",
            "不做工单客服/电商订单/OA",
        ],
        "登录": "admin / 123456",
        "泥料读轨": "live_track：泥料汇总直读现行坯批正式簿",
    }


def _mudcache_旁注() -> dict:
    return {"chip": "mudcache", "读轨": "live_track", "说明": "现行泥料集"}
