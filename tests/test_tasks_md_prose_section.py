"""A dated section holding prose is not empty and must survive a move."""

from __future__ import annotations

from datetime import date
from pathlib import Path

from personal_assistant_dashboard.tasks_md import move_task, parse_tasks


def test_move_keeps_dated_section_with_prose(tmp_path: Path) -> None:
    path = tmp_path / "actions.md"
    path.write_text(
        "# 2026-08-20\n\n- task a\n\nremember to call Bob\n\n# 2026-08-21\n\n",
        encoding="utf-8",
    )
    task = parse_tasks(path.read_text(encoding="utf-8"))[0]
    move_task(path, task, date(2026, 8, 21), today=date(2026, 8, 19))
    assert "remember to call Bob" in path.read_text(encoding="utf-8")
