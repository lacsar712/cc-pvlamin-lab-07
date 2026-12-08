# -*- coding: utf-8 -*-
"""pv07 测试基座：路径、独立库、夹具 EL-RED-22（EL 隐裂分档红灯）。"""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[1]
BACKEND = REPO / "backend"
if str(BACKEND) not in sys.path:
    sys.path.insert(0, str(BACKEND))


def count_rows(db, table: str, batch_no: str) -> int:
    """跨表联查：按批号点数（账实同源断言用）。"""
    with db.connect() as conn:
        return int(
            conn.execute(
                f"SELECT COUNT(*) AS c FROM {table} WHERE batch_no=?", (batch_no,)
            ).fetchone()["c"]
        )


@pytest.fixture
def lab(tmp_path, monkeypatch):
    """独立数据目录的干净库（重定向 db 模块路径，避免模块级缓存串库）。"""
    monkeypatch.setenv("PVLAMIN_DATA", str(tmp_path))
    monkeypatch.setenv("LAB_FRONTEND", str(REPO / "frontend"))
    import db

    db.DATA = Path(str(tmp_path))
    db.DB_PATH = db.DATA / "pvlamin.sqlite3"
    db.ensure_db()
    from auth import ensure_users

    ensure_users()
    return db


@pytest.fixture
def el_red_22(lab):
    """夹具 EL-RED-22：隐裂分档红灯（status=失败 且 dark_pct 超阈）。"""
    from services import els_svc

    item = els_svc.create_item(
        {
            "el_no": "EL-RED-22",
            "batch_no": "BATC-RED-22",
            "dark_pct": 66.0,
            "status": "失败",
            "note": "夹具EL-RED-22 隐裂分档红灯",
        },
        "qc-red",
    )
    return item
