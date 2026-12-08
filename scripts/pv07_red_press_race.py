#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""红灯压框并发双请求脚本（双会话）。

夹具 EL-RED-22 红灯档上，两名封装员各开一会话并发压框：
- 主边 frame_pack / 血缘边 frame_lineage 必须零增
- 旁路账册 frame_shadow 按意图双轨（intent/ledger）沉只读归档
- 签发问询不得假绿

用法: python3 scripts/pv07_red_press_race.py [数据目录]
退出码: 0=拦截到位；1=红灯偷压框漏防（挂红）。
"""
from __future__ import annotations

import os
import sys
import tempfile
import threading
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "backend"))

BATCH = "BATC-RED-22"


def main() -> int:
    data = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(tempfile.mkdtemp(prefix="pv07-race-"))
    os.environ["PVLAMIN_DATA"] = str(data)
    os.environ.setdefault("LAB_FRONTEND", str(REPO / "frontend"))

    import db

    db.DATA = data
    db.DB_PATH = data / "pvlamin.sqlite3"
    db.ensure_db()

    from auth import ensure_users, login
    from services import els_svc, lamin_gate

    ensure_users()

    # 夹具 EL-RED-22：隐裂分档红灯
    if not any(r["el_no"] == "EL-RED-22" for r in els_svc.list_items(500)):
        els_svc.create_item(
            {"el_no": "EL-RED-22", "batch_no": BATCH, "dark_pct": 66.0, "status": "失败",
             "note": "夹具EL-RED-22 隐裂分档红灯"},
            "qc-red",
        )

    import http_core
    from session_util import COOKIE

    def press(token: str, frame_no: str, out: list, idx: int) -> None:
        try:
            body = {"frame_no": frame_no, "batch_no": BATCH, "seal_mm": 3.5, "status": "未封"}
            st, resp, *_ = http_core.handle("POST", "/api/frames", body, {COOKIE: token}, {})
            out[idx] = (st, resp.decode("utf-8", "ignore"))
        except Exception as e:  # noqa: BLE001
            out[idx] = ("EXC", repr(e))

    tok_a, tok_b = login("dispatcher", "pvlamin"), login("dispatcher", "pvlamin")
    out: list = [None, None]
    threads = [
        threading.Thread(target=press, args=(tok_a, "FRAM-RED-S1", out, 0)),
        threading.Thread(target=press, args=(tok_b, "FRAM-RED-S2", out, 1)),
    ]
    for t in threads:
        t.start()
    for t in threads:
        t.join()

    with db.connect() as conn:
        main_n = conn.execute("SELECT COUNT(*) AS c FROM frame_pack WHERE batch_no=?", (BATCH,)).fetchone()["c"]
        lineage_n = conn.execute("SELECT COUNT(*) AS c FROM frame_lineage WHERE batch_no=?", (BATCH,)).fetchone()["c"]
        shadow_n = conn.execute("SELECT COUNT(*) AS c FROM frame_shadow WHERE batch_no=?", (BATCH,)).fetchone()["c"]

    inquiry = lamin_gate.sign_inquiry(BATCH)

    print(f"[双会话回包] {out}")
    print(f"[主边 frame_pack] {main_n}  [血缘边 frame_lineage] {lineage_n}  [影子 frame_shadow] {shadow_n}")
    print(f"[签发问询] signable={inquiry['signable']} reasons={inquiry['reasons']}")

    ok = (
        all(r and r[0] == 400 for r in out)
        and main_n == 0
        and lineage_n == 0
        and shadow_n == 4
        and inquiry["signable"] is False
    )
    print("[判定]", "拦截到位，红灯未偷压框" if ok else "挂红：红灯偷压框漏防！")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
