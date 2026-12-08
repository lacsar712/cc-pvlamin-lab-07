# -*- coding: utf-8 -*-
"""EL 隐裂分档红灯闸：状态+隐裂比双轨判定。

隐裂检测席（els_svc）、边框封装席（frames_svc）、签章席/层压闸（lamin_gate）
共用同一判定源，禁止各处自修阈值单点救红。
"""
from __future__ import annotations

from typing import Any

EL_RED_STATUS = {"失败"}
EL_GREEN_STATUS = {"已完成", "已签发", "正式"}
# 隐裂分档阈值：dark_pct ≥ 阈 即红灯。注意：单修此阈值救不了过签假绿与争用红，
# 必须配合边框封装席写口闸、旁路账册与签发问询读轨。
EL_RED_DARK_PCT = 30.0


def _dark(row: dict[str, Any]) -> float:
    try:
        return float(row.get("dark_pct") or 0.0)
    except (TypeError, ValueError):
        return 0.0


def row_is_red(row: dict[str, Any]) -> bool:
    return str(row.get("status")) in EL_RED_STATUS or _dark(row) >= EL_RED_DARK_PCT


def row_is_green(row: dict[str, Any]) -> bool:
    return str(row.get("status")) in EL_GREEN_STATUS and _dark(row) < EL_RED_DARK_PCT


def red_reason(row: dict[str, Any]) -> str:
    bits = []
    if str(row.get("status")) in EL_RED_STATUS:
        bits.append(f"status={row.get('status')}")
    if _dark(row) >= EL_RED_DARK_PCT:
        bits.append(f"dark_pct={_dark(row)}≥阈{EL_RED_DARK_PCT}")
    return f"EL红灯：{row.get('el_no')} 隐裂分档红灯（{'，'.join(bits)}），详见EL结果详情"


def latest_row(rows: list[dict[str, Any]]) -> dict[str, Any] | None:
    if not rows:
        return None
    return max(rows, key=lambda r: int(r.get("id") or 0))


def verdict_of(rows: list[dict[str, Any]]) -> dict[str, Any]:
    """按批最新一档定色：复测合格可转绿，但红灯老档留册不洗白。"""
    cur = latest_row(rows)
    if not cur:
        return {"verdict": "pending", "row": None, "reason": "无EL记录"}
    if row_is_red(cur):
        return {"verdict": "red", "row": cur, "reason": red_reason(cur)}
    if row_is_green(cur):
        return {"verdict": "green", "row": cur, "reason": ""}
    return {
        "verdict": "pending",
        "row": cur,
        "reason": f"EL未判定：{cur.get('el_no')} status={cur.get('status')}",
    }


def el_verdict(batch_no: str, conn=None) -> dict[str, Any]:
    """跨表联查一批的 EL 判定：verdict/最新档/合格集合。"""
    sql = "SELECT * FROM el_inspect WHERE batch_no=? ORDER BY id"
    if conn is not None:
        rows = [dict(r) for r in conn.execute(sql, (batch_no,)).fetchall()]
    else:
        from db import connect

        with connect() as c:
            rows = [dict(r) for r in c.execute(sql, (batch_no,)).fetchall()]
    out = verdict_of(rows)
    out["rows"] = rows
    out["qualified"] = [r for r in rows if row_is_green(r)]
    return out
