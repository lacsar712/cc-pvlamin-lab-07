# -*- coding: utf-8 -*-
"""失败测乙：签发问询误标红灯封装可过签假绿；旁路账册双轨影子包。

- 红灯压框意图写入旁路账册：双写两轨影子边框包（intent/ledger）
- 主边框封装席零改；红灯影子沉只读归档
- 签发问询顶栏不得假绿：红灯档 signable=False
- 禁止红灯 EL 借用可签读轨：影子不计入签发读轨
- EL 转绿后签发改读合格 EL 集合
"""
from __future__ import annotations

import pytest

from conftest import count_rows


def test_shadow_double_track_and_sign_inquiry_no_fake_green(el_red_22, lab):
    from services import els_svc, frames_svc, lamin_gate

    batch = el_red_22["batch_no"]

    # 乙侧：红灯压框意图 → 旁路账册双写两轨，主席零改
    with pytest.raises(ValueError):
        frames_svc.create_item(
            {"frame_no": "FRAM-RED-22B", "batch_no": batch, "seal_mm": 4.0, "status": "未封"},
            "worker-b",
        )
    assert count_rows(lab, "frame_pack", batch) == 0  # 主边框封装席零改
    assert count_rows(lab, "frame_lineage", batch) == 0

    shadows = lamin_gate.shadow_frames(batch)
    tracks = sorted(s["track"] for s in shadows)
    assert tracks == ["intent", "ledger"]  # 双写两轨影子边框包
    assert all(s["frame_no"] == "FRAM-RED-22B" for s in shadows)

    # 签发问询顶栏：红灯档不得假绿
    inquiry = lamin_gate.sign_inquiry(batch)
    assert inquiry["signable"] is False
    assert inquiry["qualified_els"] == []  # 合格 EL 集合为空
    assert inquiry["main_frames"] == []  # 签章席侧边框集合为空
    assert inquiry["shadow_count"] == 2  # 红灯影子沉只读归档，可见但不可借
    assert any("红灯" in r for r in inquiry["reasons"])

    # 禁止红灯 EL 借用可签读轨：影子在册也不得过签
    assert inquiry["signable"] is False

    # EL 转绿（复测合格新档）后：签发改读合格 EL 集合
    els_svc.create_item(
        {"el_no": "EL-GRN-22", "batch_no": batch, "dark_pct": 1.5, "status": "已完成", "note": "复测合格"},
        "qc-green",
    )
    # 转绿后压框放行：主边+血缘边双写账实同源
    item = frames_svc.create_item(
        {"frame_no": "FRAM-GRN-22", "batch_no": batch, "seal_mm": 4.0, "status": "未封"},
        "worker-b",
    )
    assert item["frame_no"] == "FRAM-GRN-22"
    assert count_rows(lab, "frame_pack", batch) == 1
    assert count_rows(lab, "frame_lineage", batch) == 1

    inquiry2 = lamin_gate.sign_inquiry(batch)
    assert inquiry2["signable"] is True
    assert "EL-GRN-22" in inquiry2["qualified_els"]
    assert inquiry2["main_frames"] == ["FRAM-GRN-22"]
    # 红灯影子沉只读归档：仍在册但不进签发读轨
    assert inquiry2["shadow_count"] == 2
    assert "FRAM-RED-22B" not in inquiry2["main_frames"]
    # 缺陷档不被洗白：红灯老档仍在册仍红灯
    old = els_svc.get_item(el_red_22["id"])
    assert old["status"] == "失败"
    assert float(old["dark_pct"]) == 66.0
