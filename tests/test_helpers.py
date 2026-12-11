import os
os.environ.setdefault("MCP_SECRET", "test-secret-value-that-is-long-enough-123456")

import pytest
from server import _due_iso, _safe_task


def test_due_is_date_only_at_midnight():
    assert _due_iso("2026-12-02") == "2026-12-02T00:00:00.000Z"


def test_due_rejects_invalid_format():
    with pytest.raises(ValueError):
        _due_iso("02/12/2026")


def test_safe_task_normalizes_due_date():
    task = {"id": "x", "title": "Estudar", "status": "needsAction",
            "due": "2026-12-02T00:00:00.000Z"}
    result = _safe_task(task, "list-x")
    assert result["data_vencimento"] == "2026-12-02"
    assert result["concluida"] is False
