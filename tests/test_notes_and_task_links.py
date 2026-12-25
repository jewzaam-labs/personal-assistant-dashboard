"""Regression tests: notes never overwritten, only safe link schemes opened."""

from __future__ import annotations

from pathlib import Path
from typing import Any
from unittest.mock import patch

from personal_assistant_dashboard.meeting_notes import (
    create_notes_file,
    find_notes_file,
    open_notes_file,
)
from personal_assistant_dashboard.models import CalendarEvent
from personal_assistant_dashboard.tasks_md import is_safe_url, split_links


def _event(event_id: str) -> CalendarEvent:
    ev: dict[str, Any] = {
        "id": event_id,
        "summary": "Sync",
        "start": "2026-04-23T14:00:00-04:00",
        "end": "2026-04-23T14:30:00-04:00",
    }
    return ev  # type: ignore[return-value]


def test_find_notes_file_matches_long_frontmatter(tmp_path: Path) -> None:
    ndir = tmp_path / "notes"
    ndir.mkdir()
    attendees = "".join(f"- user{i}@example.com\n" for i in range(200))
    (ndir / "a.md").write_text(
        f"---\nattendees:\n{attendees}meeting_id: evt1\n---\nbody\n",
        encoding="utf-8",
    )
    assert find_notes_file("evt1", tmp_path) == ndir / "a.md"


def test_create_notes_file_never_overwrites(tmp_path: Path) -> None:
    first = create_notes_file(_event("a"), tmp_path)
    first.write_text(first.read_text(encoding="utf-8") + "my notes\n", encoding="utf-8")
    second = create_notes_file(_event("b"), tmp_path)
    assert second != first
    assert "my notes" in first.read_text(encoding="utf-8")
    assert find_notes_file("b", tmp_path) == second


def test_open_notes_file_swallows_launch_error(tmp_path: Path) -> None:
    with patch("subprocess.Popen", side_effect=FileNotFoundError):
        open_notes_file(tmp_path / "x.md")


def test_is_safe_url() -> None:
    assert is_safe_url("https://a.b/c")
    assert is_safe_url("mailto:a@b.c")
    assert not is_safe_url("file:///etc/passwd")
    assert not is_safe_url("javascript:alert(1)")


def test_split_links_drops_unsafe_markdown_target() -> None:
    assert split_links("[x](file:///etc/passwd)") == [("x", "")]
    assert split_links("[x](https://a/b)") == [("x", "https://a/b")]


def _refresh_stub(path: Path) -> Any:
    from types import SimpleNamespace

    tab = SimpleNamespace(
        _tasks_path=path,
        _mtime=0.0,
        _tasks=[],
        _loaded=False,
        _seen=set(),
        _render=lambda: None,
        status="",
    )
    tab._status_var = SimpleNamespace(set=lambda v: setattr(tab, "status", v))
    return tab


def test_refresh_non_utf8_reports_and_counts_as_loaded(
    tmp_path: Path, caplog: Any
) -> None:
    from personal_assistant_dashboard.tasks_tab import TasksTab

    path = tmp_path / "actions.md"
    path.write_bytes(b"\xff\xfe\x00bad")
    tab = _refresh_stub(path)
    TasksTab.refresh(tab)
    assert tab._loaded is True
    assert tab.status == "actions.md is not valid UTF-8"
    assert "not valid UTF-8" in caplog.text
    missing = _refresh_stub(tmp_path / "missing.md")
    TasksTab.refresh(missing)
    assert missing.status == "missing.md not found"
