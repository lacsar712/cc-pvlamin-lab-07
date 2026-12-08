# -*- coding: utf-8 -*-
"""争用失败测：同组件两名封装员双会话并发压框，至多一笔入账。

- 绿灯批：双会话并发压框，主边至多一笔且与血缘边同数（账实同源）
- 红灯批：双会话并发压框全拒，主边/血缘边零增，影子按意图双轨沉档
"""
from __future__ import annotations

import threading

from conftest import count_rows


def _login_session() -> str:
    from auth import login

    token = login("dispatcher", "pvlamin")
    assert token
    return token


def _press(token: str, frame_no: str, batch_no: str, out: list, idx: int) -> None:
    try:
        import http_core
        from session_util import COOKIE

        body = {"frame_no": frame_no, "batch_no": batch_no, "seal_mm": 3.5, "status": "未封"}
        st, resp, ct, *_ = http_core.handle("POST", "/api/frames", body, {COOKIE: token}, {})
        out[idx] = (st, resp)
    except Exception as e:  # 线程内异常必须落账，禁止静默
        out[idx] = ("EXC", repr(e))


def _dual_press(frame_a: str, frame_b: str, batch_no: str) -> list:
    t1, t2 = _login_session(), _login_session()  # 双会话（两名封装员）
    out: list = [None, None]
    threads = [
        threading.Thread(target=_press, args=(t1, frame_a, batch_no, out, 0)),
        threading.Thread(target=_press, args=(t2, frame_b, batch_no, out, 1)),
    ]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    return out


def test_concurrent_dual_session_press_at_most_one(lab):
    from services import els_svc

    batch = "BATC-RACE-7"
    els_svc.create_item(
        {"el_no": "EL-GRN-R7", "batch_no": batch, "dark_pct": 2.0, "status": "已完成"},
        "qc",
    )

    out = _dual_press("FRAM-RACE-7A", "FRAM-RACE-7B", batch)
    assert all(r is not None and r[0] != "EXC" for r in out), f"并发压框出现异常: {out}"
    oks = [r for r in out if r and r[0] == 200]
    # 同组件两名封装员并发压框：恰一笔入账（至多一笔，且不至两败）
    assert len(oks) == 1
    assert count_rows(lab, "frame_pack", batch) == 1
    # 账实同源：主边与血缘边同数
    assert count_rows(lab, "frame_lineage", batch) == 1


def test_red_light_dual_session_press_zero_main(el_red_22, lab):
    batch = el_red_22["batch_no"]

    out = _dual_press("FRAM-RED-R1", "FRAM-RED-R2", batch)
    assert all(r is not None and r[0] != "EXC" for r in out), f"并发压框出现异常: {out}"
    oks = [r for r in out if r and r[0] == 200]
    # 红灯批双会话并发压框：全拒，主边/血缘边零增
    assert len(oks) == 0
    assert count_rows(lab, "frame_pack", batch) == 0
    assert count_rows(lab, "frame_lineage", batch) == 0
    # 两笔压框意图各自双轨沉影子归档（intent+ledger）
    assert count_rows(lab, "frame_shadow", batch) == 4
