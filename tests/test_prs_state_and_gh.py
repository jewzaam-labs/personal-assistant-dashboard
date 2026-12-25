"""PR-tab state loading and gh failure handling."""

from __future__ import annotations

import subprocess
from pathlib import Path
from unittest.mock import patch

from personal_assistant_dashboard import prs_tab
from personal_assistant_dashboard.startup import set_run_on_startup


def test_load_str_set_valid(tmp_path: Path) -> None:
    p = tmp_path / "s.json"
    p.write_text('["a", "b"]', encoding="utf-8")
    assert prs_tab._load_str_set(p) == {"a", "b"}


def test_load_str_set_wrong_shape_is_empty(tmp_path: Path) -> None:
    p = tmp_path / "s.json"
    for bad in ('{"a": 1}', "[[1]]", "3", "not json"):
        p.write_text(bad, encoding="utf-8")
        assert prs_tab._load_str_set(p) == set()


def test_run_gh_converts_timeout_to_failed_call() -> None:
    with patch.object(
        prs_tab, "run_cmd", side_effect=subprocess.TimeoutExpired("gh", 1)
    ):
        result = prs_tab._run_gh(["gh", "api", "user"], timeout=1)
    assert result.returncode == 1


def test_run_gh_converts_missing_binary_to_failed_call() -> None:
    with patch.object(prs_tab, "run_cmd", side_effect=FileNotFoundError("gh")):
        assert prs_tab._run_gh(["gh"], timeout=1).returncode == 1


def test_set_run_on_startup_reports_success_and_failure(tmp_path: Path) -> None:
    target = tmp_path / "autostart" / "pa.desktop"
    with patch("personal_assistant_dashboard.startup._desktop_file_path") as p:
        p.return_value = target
        assert set_run_on_startup(enabled=True) is True
        assert target.exists()
        assert set_run_on_startup(enabled=False) is True
        target.parent.rmdir()
        target.parent.write_text("file, not dir", encoding="utf-8")
        assert set_run_on_startup(enabled=True) is False
