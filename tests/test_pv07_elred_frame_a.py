# -*- coding: utf-8 -*-
"""失败测甲：EL 红灯档同事务拒写边框封装主边，铝框血缘边同写零增。

夹具 EL-RED-22 复现红灯偷压框，班组勾检：
- 铝框正式表不涨（frame_pack 主边零增）
- 铝框血缘边同写零增（frame_lineage 零增）
- 红灯说明回 EL 结果详情；缺陷档不被洗白
- 签章席侧边框集合为空（跨表联查账实同源）
"""
from __future__ import annotations

import pytest

from conftest import count_rows


def test_red_light_press_rejected_main_and_lineage_zero(el_red_22, lab):
    from services import els_svc, frames_svc

    batch = el_red_22["batch_no"]

    # 红灯时点封装：边框封装席写口必须拒
    with pytest.raises(ValueError) as exc:
        frames_svc.create_item(
            {"frame_no": "FRAM-RED-22", "batch_no": batch, "seal_mm": 3.5, "status": "未封"},
            "worker-a",
        )
    msg = str(exc.value)
    assert "EL红灯" in msg
    assert "EL-RED-22" in msg  # 红灯说明指回 EL 结果详情

    # 班组勾检 1：铝框正式表不涨（主边零增）
    assert count_rows(lab, "frame_pack", batch) == 0
    # 班组勾检 2：铝框血缘边同写零增
    assert count_rows(lab, "frame_lineage", batch) == 0

    # 班组勾检 3：缺陷档不被洗白（仍红灯、隐裂比未改）
    el = els_svc.get_item(el_red_22["id"])
    assert el["status"] == "失败"
    assert float(el["dark_pct"]) == 66.0
    # 红灯说明回 EL 结果详情
    assert "红灯" in str(el["note"])
    assert "FRAM-RED-22" in str(el["note"])

    # 签章席侧边框集合为空（跨表联查账实同源）
    from services import lamin_gate

    inquiry = lamin_gate.sign_inquiry(batch)
    assert inquiry["main_frames"] == []
    assert inquiry["signable"] is False
