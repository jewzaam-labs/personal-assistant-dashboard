"""Zoom host anchoring and gws lookup failure handling."""

from __future__ import annotations

import subprocess
from unittest.mock import patch

import pytest

from personal_assistant_dashboard import utils
from personal_assistant_dashboard.collectors.calendar_collector import (
    CalendarCollectorError,
    list_available_calendars,
)


def test_zoom_pattern_rejects_lookalike_host() -> None:
    pat = utils._MEETING_URL_PATTERN
    assert pat.search("https://evilzoom.us/j/123") is None
    assert pat.search("https://us02web.zoom.us/j/123") is not None
    assert pat.search("https://zoom.us/j/123") is not None


def test_directory_lookup_timeout_not_cached() -> None:
    utils._directory_name_cache.clear()
    with patch.object(
        utils, "run_cmd", side_effect=subprocess.TimeoutExpired("gws", 10)
    ):
        assert utils.resolve_display_name("a@b.c") is None
    assert "a@b.c" not in utils._directory_name_cache


def test_directory_lookup_nonzero_exit_not_cached() -> None:
    utils._directory_name_cache.clear()
    failed = subprocess.CompletedProcess([], 1, "", "boom")
    with patch.object(utils, "run_cmd", return_value=failed):
        assert utils.resolve_display_name("a@b.c") is None
    assert "a@b.c" not in utils._directory_name_cache


def test_list_calendars_timeout_is_collector_error() -> None:
    with patch(
        "personal_assistant_dashboard.collectors.calendar_collector.run_cmd",
        side_effect=subprocess.TimeoutExpired("gws", 30),
    ):
        with pytest.raises(CalendarCollectorError):
            list_available_calendars()
