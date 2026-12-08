# -*- coding: utf-8 -*-
"""联读门闩 · 光伏层压台。

签发问询顶栏只读主轨（el_inspect 合格集 + frame_pack 主边），
红灯影子（frame_shadow）沉只读归档，禁止红灯 EL 借用可签读轨。
"""
from __future__ import annotations
from typing import Any
from db import connect


def shadow_frames(batch_no: str) -> list[dict[str, Any]]:
    """旁路账册影子包（只读归档）：红灯压框意图双轨沉档，不进签发读轨。"""
    with connect() as conn:
        rows = conn.execute(
            "SELECT * FROM frame_shadow WHERE batch_no=? ORDER BY id", (batch_no,)
        ).fetchall()
    return [dict(r) for r in rows]


def sign_inquiry(batch_no: str) -> dict[str, Any]:
    """签发问询顶栏：红灯档不得假绿；账实同源跨表联查。"""
    from services.elred import el_verdict

    batch_no = (batch_no or "").strip()
    with connect() as conn:
        frames = [
            dict(r)
            for r in conn.execute(
                "SELECT * FROM frame_pack WHERE batch_no=? ORDER BY id", (batch_no,)
            ).fetchall()
        ]
        shadows = [
            dict(r)
            for r in conn.execute(
                "SELECT * FROM frame_shadow WHERE batch_no=? ORDER BY id", (batch_no,)
            ).fetchall()
        ]
    v = el_verdict(batch_no)
    qualified = [r["el_no"] for r in v["qualified"]]
    reasons: list[str] = []
    if v["verdict"] == "red":
        reasons.append(v["reason"])
    if not qualified:
        reasons.append("无合格EL集合，签发读轨为空")
    if not frames:
        reasons.append("边框封装主边缺失：签章席侧边框集合为空")
    signable = v["verdict"] == "green" and bool(qualified) and bool(frames)
    return {
        "batch_no": batch_no,
        "signable": signable,
        "el_verdict": v["verdict"],
        "reasons": reasons,
        "qualified_els": qualified,
        "main_frames": [f["frame_no"] for f in frames],
        "shadow_count": len(shadows),
    }


def occupancy() -> dict[str, Any]:
    """边框占用画布：主边占用 × EL 判定 × 影子归档，红灯批次上禁压锁。"""
    from services.elred import verdict_of

    with connect() as conn:
        frames = [dict(r) for r in conn.execute("SELECT * FROM frame_pack ORDER BY id").fetchall()]
        els = [dict(r) for r in conn.execute("SELECT * FROM el_inspect ORDER BY id").fetchall()]
        shadows = [dict(r) for r in conn.execute("SELECT * FROM frame_shadow ORDER BY id").fetchall()]
    batches = sorted(
        {f["batch_no"] for f in frames}
        | {e["batch_no"] for e in els}
        | {s["batch_no"] for s in shadows}
    )
    cells = []
    for b in batches:
        v = verdict_of([e for e in els if e["batch_no"] == b])
        cells.append(
            {
                "batch_no": b,
                "main_frames": [f["frame_no"] for f in frames if f["batch_no"] == b],
                "el_verdict": v["verdict"],
                "locked": v["verdict"] == "red",
                "shadow_count": len([s for s in shadows if s["batch_no"] == b]),
            }
        )
    return {"title": "边框占用画布", "cells": cells}


def snapshot(ref: str = "") -> dict[str, Any]:
    with connect() as conn:
        packs = {
        "glasses": conn.execute("SELECT * FROM glass_inbound ORDER BY id DESC LIMIT 8").fetchall(),
        "strings": conn.execute("SELECT * FROM string_layout ORDER BY id DESC LIMIT 8").fetchall(),
        "batches": conn.execute("SELECT * FROM lamin_batch ORDER BY id DESC LIMIT 8").fetchall(),
        "vacuums": conn.execute("SELECT * FROM vacuum_segment ORDER BY id DESC LIMIT 8").fetchall(),
        "cures": conn.execute("SELECT * FROM cure_zone ORDER BY id DESC LIMIT 8").fetchall(),
        "els": conn.execute("SELECT * FROM el_inspect ORDER BY id DESC LIMIT 8").fetchall(),
        "frames": conn.execute("SELECT * FROM frame_pack ORDER BY id DESC LIMIT 8").fetchall(),
        "certs": conn.execute("SELECT * FROM lamin_cert ORDER BY id DESC LIMIT 8").fetchall(),
        }
    out = {k: [dict(r) for r in rows] for k, rows in packs.items()}
    checks = []
    for k, rows in out.items():
        ok = bool(rows)
        checks.append({
            "title": k,
            "ok": ok,
            "detail": ("已有记录" if ok else "尚无记录") + (f" · 引用={ref}" if ref else ""),
        })
    sign = None
    if ref:
        # 签发问询随联读同步：红灯批次在结果卡片墙/画布/顶栏同见拦截
        sign = sign_inquiry(ref)
        checks.append({
            "title": f"签发问询:{ref}",
            "ok": bool(sign["signable"]),
            "detail": "；".join(sign["reasons"]) if sign["reasons"] else "可签发",
        })
    from services.rules import rules_bundle
    return {
        "ref": ref,
        "pages": out,
        "rules": rules_bundle(),
        "sign": sign,
        "readiness": {
            "summary_zh": "联读齐套概览（EL红灯联闸已钉：红灯批次边框封装写口与签发读轨同步拦截）",
            "checks": checks,
        },
    }


def triage() -> dict[str, Any]:
    items = []
    snap = snapshot()
    for c in snap["readiness"]["checks"]:
        if not c["ok"]:
            items.append({"kind": "缺册", "ref": c["title"], "text": c["detail"]})
    from services.rules import all_rule_entries
    for e in all_rule_entries():
        if e.get("status") in {"草稿", "试硫", "试排", "试压", "试灰", "试酸", "失败"}:
            items.append({"kind": "规则提示", "ref": e["slug"], "text": e["hint"]})
    # EL 红灯联查：结果卡片墙、边框占用画布、签发问询顶栏同步拦截
    for cell in occupancy()["cells"]:
        if cell["locked"]:
            items.append({
                "kind": "EL红灯",
                "ref": cell["batch_no"],
                "text": "隐裂分档红灯：边框封装写口已拦截，签发问询禁假绿，压框意图沉旁路账册只读归档",
            })
    return {"count": len(items), "items": items}


def board() -> dict[str, Any]:
    t = triage()
    from services.rules import rules_bundle
    red = [c["batch_no"] for c in occupancy()["cells"] if c["locked"]]
    return {
        "title": '光伏层压台',
        "triage": t,
        "chain": '玻璃到料 → 串焊排版 → 层压批 → 抽真空段 → 固化温区 → EL 检测 → 边框封装 → 出厂层压签',
        "rules": rules_bundle(),
        "red_batches": red,
        "board_note": "固化看板：EL红灯批次禁止示假完成",
    }
